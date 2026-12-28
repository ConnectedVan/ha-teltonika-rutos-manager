"""Async REST API client for Teltonika RutOS (7.x / 7.15+ / 7.25+)."""

from __future__ import annotations

import asyncio
import logging
import re
import time
from typing import Any
from urllib.parse import quote

import aiohttp

from .const import VPN_FAMILY_MAP

_LOGGER = logging.getLogger(__name__)


class RutOSApiError(Exception):
    """Base exception for RutOS API errors."""


class RutOSAuthError(RutOSApiError):
    """Authentication failed."""


def _flatten_dict(obj: Any, out: dict[str, Any]) -> None:
    """Recursively flatten nested dicts while preserving top-level keys."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, dict):
                _flatten_dict(v, out)
            else:
                out.setdefault(k, v)


def find_serial(data: Any) -> str | None:
    """Recursively search for hardware serial number in any API response structure."""
    if isinstance(data, dict):
        for k, v in data.items():
            if k.lower() in ("serial", "serial_number", "sn", "router_serial", "hw_serial") and v:
                if isinstance(v, str) and v.strip() and not v.startswith("192.") and "." not in v:
                    return v.strip()
            if isinstance(v, (dict, list)):
                res = find_serial(v)
                if res:
                    return res
    elif isinstance(data, list):
        for item in data:
            res = find_serial(item)
            if res:
                return res
    return None


class RutOSApiClient:
    """Async client communicating with /api on RutOS routers."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        username: str,
        password: str,
        use_ssl: bool = True,
        verify_ssl: bool = False,
    ) -> None:
        self._session = session
        # Strip scheme and trailing slashes so users can input IP, hostname, or full URL
        self.host = re.sub(r"^https?://", "", host.strip()).rstrip("/")
        self._username = username
        self._password = password
        self.use_ssl = use_ssl
        self.verify_ssl = verify_ssl
        scheme = "https" if use_ssl else "http"
        self.base_url = f"{scheme}://{self.host}/api"
        self._ssl: bool | None = None if (use_ssl and verify_ssl) else False
        self._token: str | None = None
        self._token_time: float = 0.0
        self._auth_lock = asyncio.Lock()
        # RutOS web server can wedge on overlapping requests (ha-rutos-integration #47)
        self._sem = asyncio.Semaphore(1)
        self._neighbors_endpoint: str | None = None
        self._gps_config_endpoint: str | None = None
        self._gps_config_is_list: bool = False

    async def login(self, force: bool = False) -> str:
        """Authenticate via POST /api/login and store Bearer token with 300s cache."""
        async with self._auth_lock:
            now = time.monotonic()
            if not force and self._token and (now - self._token_time) < 300.0:
                return self._token

            url = f"{self.base_url}/login"
            payload = {"username": self._username, "password": self._password}
            try:
                async with self._session.post(
                    url,
                    json=payload,
                    ssl=self._ssl,
                    timeout=aiohttp.ClientTimeout(total=8),
                ) as resp:
                    if resp.status in (401, 403):
                        raise RutOSAuthError("Invalid RutOS credentials")
                    resp.raise_for_status()
                    data = await resp.json()
            except RutOSAuthError:
                raise
            except Exception as err:
                raise RutOSApiError(f"Login failed for {self.host}: {err}") from err

            token = data.get("data", {}).get("token")
            if not token:
                raise RutOSAuthError("No token returned from /api/login")
            self._token = token
            self._token_time = time.monotonic()
            return token

    async def request(
        self,
        method: str,
        endpoint: str,
        json_data: dict[str, Any] | None = None,
        params: dict[str, str] | None = None,
        retry_auth: bool = True,
        optional: bool = False,
        timeout: float | None = None,
    ) -> Any:
        """Send an authenticated request to /api/<endpoint>."""
        if not self._token:
            await self.login()

        ep = endpoint if endpoint.startswith("/") else f"/{endpoint}"
        url = f"{self.base_url}{ep}"
        timeout_sec = timeout if timeout is not None else (12.0 if optional else 20.0)

        try:
            async with self._sem:
                if not self._token:
                    await self.login()
                headers = {"Authorization": f"Bearer {self._token}"}
                async with self._session.request(
                    method,
                    url,
                    headers=headers,
                    json=json_data,
                    params=params,
                    ssl=self._ssl,
                    timeout=aiohttp.ClientTimeout(total=timeout_sec),
                ) as resp:
                    if resp.status in (401, 403) and retry_auth:
                        self._token = None
                        need_reauth = True
                    else:
                        need_reauth = False
                    if not need_reauth:
                        if resp.status in (404, 405) and optional:
                            return None
                        if resp.status >= 400:
                            err_text = await resp.text()
                            if optional:
                                _LOGGER.debug(
                                    "Optional %s %s -> %s: %s", method, ep, resp.status, err_text
                                )
                                return None
                            raise RutOSApiError(
                                f"{method} {ep} failed on {self.host} ({resp.status}): {err_text}"
                            )
                        body = await resp.json(content_type=None)
            if need_reauth:
                await self.login(force=True)
                return await self.request(
                    method,
                    endpoint,
                    json_data=json_data,
                    params=params,
                    retry_auth=False,
                    optional=optional,
                    timeout=timeout,
                )
        except RutOSAuthError:
            raise
        except RutOSApiError:
            raise
        except Exception as err:
            if optional:
                _LOGGER.debug("Optional endpoint %s unavailable on %s: %s", ep, self.host, err)
                return None
            raise RutOSApiError(f"{method} {ep} failed on {self.host}: {err}") from err

        if isinstance(body, dict):
            if body.get("success") is False:
                if optional:
                    return None
                raise RutOSApiError(f"{method} {ep} returned error: {body.get('errors')}")
            return body.get("data", body)
        return body

    # --- System ---
    async def get_device_status(self) -> dict[str, Any]:
        """Fetch static device info (serial, model, fw, hostname) from /system/device/status."""
        dev_raw = await self.request("GET", "/system/device/status", optional=True)
        if not isinstance(dev_raw, dict) or not dev_raw:
            await asyncio.sleep(1.0)
            dev_raw = await self.request("GET", "/system/device/status", optional=True)
        flat: dict[str, Any] = {}
        if isinstance(dev_raw, dict):
            _flatten_dict(dev_raw, flat)
            flat["_raw_device"] = dev_raw
        else:
            flat["_raw_device"] = {}
        return flat

    async def get_device_usage(self) -> dict[str, Any]:
        """Fetch real-time CPU load, RAM, Flash, and uptime from /system/device/usage/status."""
        usage_raw = await self.request("GET", "/system/device/usage/status", optional=True)
        flat: dict[str, Any] = {}
        if isinstance(usage_raw, dict):
            _flatten_dict(usage_raw, flat)
            if isinstance(usage_raw.get("memory"), dict):
                flat["memory"] = usage_raw["memory"]
            flat["_raw_usage"] = usage_raw
        else:
            flat["_raw_usage"] = {}
        return flat

    async def reboot(self) -> None:
        """Trigger router reboot, gracefully handling immediate connection reset."""
        try:
            await self.request("POST", "/system/actions/reboot", json_data={})
        except (RutOSApiError, aiohttp.ClientError, asyncio.TimeoutError) as err:
            _LOGGER.debug("Reboot command sent to %s (connection closed: %s)", self.host, err)

    # --- Interfaces & Failover ---
    async def get_interfaces_status(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/interfaces/status", optional=True)
        return data if isinstance(data, list) else []

    async def get_interfaces_config(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/interfaces/config", optional=True)
        return data if isinstance(data, list) else []

    async def set_interface_enabled(
        self, iface_id: str, enabled: bool, current_cfg: dict[str, Any] | None = None
    ) -> None:
        """Enable or disable a network interface, supporting both enabled and disabled UCI keys."""
        if current_cfg and "disabled" in current_cfg and "enabled" not in current_cfg:
            payload = {"data": {"disabled": "0" if enabled else "1"}}
        else:
            payload = {"data": {"enabled": "1" if enabled else "0"}}
        try:
            await self.request("PUT", f"/interfaces/config/{iface_id}", json_data=payload)
        except RutOSApiError:
            # Fallback if opposite key convention is required by RutOS version
            fallback = (
                {"data": {"disabled": "0" if enabled else "1"}}
                if "enabled" in payload["data"]
                else {"data": {"enabled": "1" if enabled else "0"}}
            )
            await self.request("PUT", f"/interfaces/config/{iface_id}", json_data=fallback)

    # --- SIM Cards Config & Roaming ---
    async def get_sim_cards_config(self) -> list[dict[str, Any]]:
        """Fetch SIM card configurations from /api/sim_cards/config."""
        data = await self.request("GET", "/sim_cards/config", optional=True)
        return data if isinstance(data, list) else []

    async def get_sim_cards_status(self) -> list[dict[str, Any]]:
        """Fetch SIM card dynamic states from /api/sim_cards/status."""
        data = await self.request("GET", "/sim_cards/status", optional=True)
        return data if isinstance(data, list) else []

    async def set_sim_deny_roaming(
        self, sim_id: str, deny: bool, current_cfg: dict[str, Any] | None = None
    ) -> None:
        """Set deny_roaming on a SIM card via PUT /api/sim_cards/config/{id}."""
        await self.request(
            "PUT",
            f"/sim_cards/config/{quote(sim_id, safe='')}",
            json_data={"data": {"deny_roaming": "1" if deny else "0"}},
        )

    async def set_primary_sim(self, sim_id: str) -> None:
        """Select the primary SIM card/eSIM slot via PUT /api/sim_cards/config/{id}."""
        await self.request(
            "PUT",
            f"/sim_cards/config/{quote(sim_id, safe='')}",
            json_data={"data": {"primary": "1"}},
            timeout=20.0,
        )

    async def switch_sim(self, modem_id: str) -> None:
        """Cycle the modem to its next SIM slot via POST /modems/{id}/actions/switch_sim."""
        await self.request(
            "POST",
            f"/modems/{quote(modem_id, safe='')}/actions/switch_sim",
            timeout=30.0,
        )

    async def get_esim_profiles(self) -> list[dict[str, Any]]:
        """Fetch installed eSIM profiles from /esim/config (or /esim/profiles/status fallback)."""
        for path in ("/esim/config", "/esim/profiles/status", "/esim/profiles/config"):
            data = await self.request("GET", path, optional=True)
            if isinstance(data, list) and data:
                return [x for x in data if isinstance(x, dict)]
        return []

    async def set_esim_profile(
        self,
        profile_id: str,
        modem_id: str | None = None,
        esim_index: int | None = None,
        current_cfg: dict[str, Any] | None = None,
    ) -> None:
        """Activate a specific installed eSIM profile."""
        key = (
            "active"
            if current_cfg and "active" in current_cfg and "enabled" not in current_cfg
            else "enabled"
        )
        await self.request(
            "PUT",
            f"/esim/config/{quote(profile_id, safe='')}",
            json_data={"data": {key: "1"}},
            timeout=30.0,
        )

    async def reboot_modem(self, modem_id: str) -> None:
        """Reboot a single cellular modem without rebooting the router."""
        await self.request(
            "POST",
            f"/modems/{quote(modem_id, safe='')}/actions/reboot",
            timeout=30.0,
        )

    async def clear_data_limit(
        self, iface_id: str | None = None, limit_id: str | None = None
    ) -> None:
        """Reset RutOS mobile data limit usage counter for a specific interface/limit."""
        candidates: list[dict[str, Any]] = []
        if iface_id:
            candidates.append({"data": {"interface": iface_id}})
            candidates.append({"data": {"interface": [iface_id]}})
        if limit_id and limit_id != iface_id:
            candidates.append({"data": {"interface": limit_id}})
            candidates.append({"data": {"interface": [limit_id]}})
        if not candidates:
            candidates.append({"data": {}})

        first_err: Exception | None = None
        for payload in candidates:
            try:
                await self.request(
                    "POST",
                    "/data_limit/actions/clear",
                    json_data=payload,
                    timeout=20.0,
                )
                return
            except RutOSApiError as err:
                if first_err is None:
                    first_err = err
        if first_err is not None:
            raise first_err

    async def get_failover_status(self) -> dict[str, Any] | list[Any]:
        res = await self.request("GET", "/failover/status", optional=True)
        return res if isinstance(res, (dict, list)) else {}

    async def get_failover_interfaces(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/failover/interfaces/config", optional=True)
        return data if isinstance(data, list) else []

    async def get_failover_members(self) -> list[dict[str, Any]]:
        """Fetch mwan3 failover member configs (includes interface priority metrics)."""
        data = await self.request("GET", "/failover/members/config", optional=True)
        return data if isinstance(data, list) else []

    async def get_failover_policies(self) -> list[dict[str, Any]]:
        """Fetch mwan3 failover policies (maps policy ID to active member IDs)."""
        data = await self.request("GET", "/failover/policies/config", optional=True)
        return data if isinstance(data, list) else []

    async def get_failover_rules(self) -> list[dict[str, Any]]:
        """Fetch mwan3 failover rules (identifies the active default_rule policy)."""
        data = await self.request("GET", "/failover/rules/config", optional=True)
        return data if isinstance(data, list) else []

    async def set_failover_interface_enabled(
        self,
        iface_id: str,
        enabled: bool,
        current_cfg: dict[str, Any] | None = None,
    ) -> None:
        """Enable or disable a WAN interface inside Multi-WAN Failover (mwan3)."""
        key = (
            "enable"
            if current_cfg and "enable" in current_cfg and "enabled" not in current_cfg
            else "enabled"
        )
        await self.request(
            "PUT",
            f"/failover/interfaces/config/{quote(iface_id, safe='')}",
            json_data={"data": {key: "1" if enabled else "0"}},
            timeout=20.0,
        )

    async def set_failover_order(self, member_ids: list[str]) -> None:
        """Reorder Multi-WAN Failover priority metrics via PUT /failover/members/config."""
        members = [
            {"id": member_id, "metric": str(idx + 1)}
            for idx, member_id in enumerate(member_ids)
        ]
        if not members:
            return
        await self.request(
            "PUT",
            "/failover/members/config",
            json_data={"data": members},
            timeout=20.0,
        )

    # --- Modems, Data Limits & Usage ---
    async def get_modems_status(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/modems/status", optional=True)
        return data if isinstance(data, list) else []

    async def get_data_limits(self) -> list[dict[str, Any]]:
        """Fetch RutOS built-in Data Limit status from /data_limit/status (bytes)."""
        status_data = await self.request("GET", "/data_limit/status", optional=True)
        if isinstance(status_data, list):
            return [item for item in status_data if isinstance(item, dict)]
        return []

    async def get_data_usage(
        self,
        include_day: bool = True,
        include_month: bool = True,
        include_week: bool = True,
        include_year: bool = True,
    ) -> dict[str, Any]:
        """Fetch mobile data traffic rows [timestamp, rx_bytes, tx_bytes]."""
        day_data = (
            await self.request("GET", "/data_usage/day/status", optional=True)
            if include_day
            else None
        )
        month_data = (
            await self.request("GET", "/data_usage/month/status", optional=True)
            if include_month
            else None
        )
        week_data = (
            await self.request("GET", "/data_usage/week/status", optional=True)
            if include_week
            else None
        )
        year_data = (
            await self.request("GET", "/data_usage/year/status", optional=True)
            if include_year
            else None
        )
        return {
            "day": day_data if isinstance(day_data, (dict, list)) else None,
            "month": month_data if isinstance(month_data, (dict, list)) else None,
            "week": week_data if isinstance(week_data, (dict, list)) else None,
            "year": year_data if isinstance(year_data, (dict, list)) else None,
        }

    # --- GPS ---
    async def get_gps_position(self) -> dict[str, Any]:
        data = await self.request("GET", "/gps/position/status", optional=True)
        return data if isinstance(data, dict) else {}

    async def get_gps_config(self) -> dict[str, Any]:
        """Fetch global GPS/GNSS service config (probes once and caches the endpoint)."""
        if self._gps_config_endpoint == "__none__":
            return {}

        def _extract(raw: Any) -> tuple[dict[str, Any] | None, bool]:
            if isinstance(raw, dict):
                if any(k in raw for k in ("enabled", "enable", "gps_enabled", "gnss_enabled")):
                    return raw, False
                return None, False
            if isinstance(raw, list):
                dicts = [x for x in raw if isinstance(x, dict)]
                for item in dicts:
                    if str(item.get("id") or "").lower() in ("gpsd", "general", "global", "gps", "gnss"):
                        return item, True
                for item in dicts:
                    if any(k in item for k in ("enabled", "enable", "gps_enabled", "gnss_enabled")):
                        return item, True
            return None, False

        if self._gps_config_endpoint:
            raw = await self.request("GET", self._gps_config_endpoint, optional=True)
            parsed, _ = _extract(raw)
            return parsed if parsed is not None else {}

        for ep in ("/gps/config", "/gps/global/config", "/gps/global", "/gps/general/config"):
            raw = await self.request("GET", ep, optional=True)
            parsed, is_list = _extract(raw)
            if parsed is not None:
                self._gps_config_endpoint = ep
                self._gps_config_is_list = is_list
                _LOGGER.debug(
                    "GPS config endpoint on %s resolved to %s (list=%s)",
                    self.host,
                    ep,
                    is_list,
                )
                return parsed

        self._gps_config_endpoint = "__none__"
        _LOGGER.debug("No GPS config REST endpoint found on %s", self.host)
        return {}

    async def set_gps_enabled(
        self, enabled: bool, current_cfg: dict[str, Any] | None = None
    ) -> None:
        """Enable or disable the router's GNSS/GPS service."""
        cfg = current_cfg if isinstance(current_cfg, dict) and current_cfg else await self.get_gps_config()
        ep = self._gps_config_endpoint
        if not ep or ep == "__none__":
            raise RutOSApiError(f"GPS configuration endpoint not available on {self.host}")

        key = "enabled"
        for cand in ("enabled", "enable", "gps_enabled", "gnss_enabled"):
            if cand in cfg:
                key = cand
                break
        val = "1" if enabled else "0"
        sec_id = str(cfg.get("id") or "").strip()

        targets: list[str] = []
        if self._gps_config_is_list and sec_id:
            targets.append(f"{ep}/{quote(sec_id, safe='')}")
            targets.append(ep)
        else:
            targets.append(ep)
            if sec_id:
                targets.append(f"{ep}/{quote(sec_id, safe='')}")

        last_err: Exception | None = None
        for target in targets:
            try:
                await self.request("PUT", target, json_data={"data": {key: val}}, timeout=25.0)
                return
            except RutOSApiError as err:
                last_err = err
        if last_err:
            raise last_err

    # --- Wireless (AP & STA Client) ---
    async def get_wireless_interfaces_status(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/wireless/interfaces/status", optional=True)
        return data if isinstance(data, list) else []

    async def get_wireless_interfaces_config(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/wireless/interfaces/config", optional=True)
        return data if isinstance(data, list) else []

    async def get_wireless_devices_status(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/wireless/devices/status", optional=True)
        return data if isinstance(data, list) else []

    async def get_wireless_devices_config(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/wireless/devices/config", optional=True)
        return data if isinstance(data, list) else []

    async def set_wireless_ap_enabled(
        self, wifi_id: str, enabled: bool, current_cfg: dict[str, Any] | None = None
    ) -> None:
        """Enable or disable a Wi-Fi AP interface via PUT /wireless/interfaces/config/{id}."""
        await self.request(
            "PUT",
            f"/wireless/interfaces/config/{quote(wifi_id, safe='')}",
            json_data={"data": {"enabled": "1" if enabled else "0"}},
            timeout=30.0,
        )

    async def set_wireless_captive_redirect(
        self, wifi_id: str, enabled: bool = True
    ) -> None:
        """Enable or disable RutOS 'Redirect captive portal' (trm_enabled) on a Wi-Fi client SSID."""
        await self.request(
            "PUT",
            f"/wireless/interfaces/config/{quote(wifi_id, safe='')}",
            json_data={"data": {"trm_enabled": "1" if enabled else "0"}},
            timeout=25.0,
            optional=True,
        )

    async def scan_wifi(self, devices: list[str] | None = None) -> list[dict[str, Any]]:
        radios = devices or ["radio0", "radio1"]
        results: list[dict[str, Any]] = []
        for radio in radios:
            data = await self.request(
                "POST",
                "/wireless/actions/scan",
                json_data={"data": {"device": radio}},
                optional=True,
                timeout=45.0,
            )
            items: list[dict[str, Any]] = []
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                items = data.get("results") or data.get("networks") or data.get("scan") or []
            for item in items:
                if isinstance(item, dict):
                    item.setdefault("device", radio)
                    results.append(item)
        return results

    async def join_wifi(
        self,
        ssid: str,
        password: str | None = None,
        device: str | None = None,
        bssid: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Connect router's Wi-Fi client to target network using RutOS 7.x schema."""
        # RutOS 7.x expects {"data": {"ssid": ..., "password": ..., "device": ...}}
        body: dict[str, Any] = {"ssid": ssid}
        if password:
            body["password"] = password
        if device:
            body["device"] = device
        if bssid:
            body["bssid"] = bssid

        try:
            await self.request(
                "POST",
                "/wireless/actions/join",
                json_data={"data": body},
                params={"use_cache": "true"},
                timeout=45.0,
            )
        except RutOSApiError as err:
            # Fallback for older legacy firmware that expects 'key' and 'encryption'
            if "Invalid option" in str(err) and "password" in str(err):
                fallback_body: dict[str, Any] = {"ssid": ssid}
                if password:
                    fallback_body["key"] = password
                    fallback_body["encryption"] = kwargs.get("encryption", "psk2")
                if device:
                    fallback_body["device"] = device
                if bssid:
                    fallback_body["bssid"] = bssid
                await self.request(
                    "POST",
                    "/wireless/actions/join",
                    json_data={"data": fallback_body},
                    timeout=45.0,
                )
            else:
                raise

    async def disconnect_wifi(self, sta_id: str) -> None:
        """Disconnect a Wi-Fi client station interface using official sta_id parameter."""
        await self.request(
            "POST",
            "/wireless/actions/disconnect",
            json_data={"data": {"sta_id": str(sta_id)}},
            timeout=30.0,
        )

    async def delete_wireless_interface(self, wifi_id: str) -> None:
        """Delete a saved Wi-Fi client interface from /wireless/interfaces/config/{id}."""
        await self.request(
            "DELETE",
            f"/wireless/interfaces/config/{quote(wifi_id, safe='')}",
            timeout=30.0,
        )

    async def delete_network_interface(self, iface_id: str) -> None:
        """Delete an auto-created Wi-Fi client network interface from /interfaces/config/{id}."""
        await self.request(
            "DELETE",
            f"/interfaces/config/{quote(iface_id, safe='')}",
            optional=True,
            timeout=30.0,
        )

    # --- DHCP & Live IP Neighbors (ARP) ---
    async def get_dhcp_leases(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/dhcp/leases/ipv4/status", optional=True)
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("leases"), list):
            return data["leases"]
        return []

    async def get_ip_neighbors(self) -> list[dict[str, Any]]:
        """Fetch live IP neighbor / ARP table (probes once and caches the supported endpoint)."""
        if self._neighbors_endpoint == "__none__":
            return []

        def _extract(raw: Any) -> list[dict[str, Any]] | None:
            if isinstance(raw, list):
                return [x for x in raw if isinstance(x, dict)]
            if isinstance(raw, dict):
                for k in ("neighbors", "ip_neighbors", "arp", "ipv4", "entries", "data"):
                    if isinstance(raw.get(k), list):
                        return [x for x in raw[k] if isinstance(x, dict)]
            return None

        if self._neighbors_endpoint:
            raw = await self.request("GET", self._neighbors_endpoint, optional=True)
            parsed = _extract(raw)
            return parsed if parsed is not None else []

        for ep in (
            "/ip_neighbors/ipv4/status",
            "/ip_neighbors/status",
            "/arp/ipv4/status",
            "/arp/status",
            "/network/arp/status",
            "/topology/status",
        ):
            raw = await self.request("GET", ep, optional=True)
            parsed = _extract(raw)
            if parsed is not None:
                self._neighbors_endpoint = ep
                _LOGGER.debug(
                    "IP neighbors endpoint on %s resolved to %s (%d entries)",
                    self.host,
                    ep,
                    len(parsed),
                )
                return parsed
        self._neighbors_endpoint = "__none__"
        _LOGGER.debug("No IP neighbors/ARP REST endpoint found on %s", self.host)
        return []

    # --- WireGuard VPN ---
    async def get_wireguard_config(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/wireguard/config", optional=True)
        return data if isinstance(data, list) else []

    async def get_wireguard_status(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/wireguard/status", optional=True)
        return data if isinstance(data, list) else []

    async def set_wireguard_enabled(self, wg_id: str, enabled: bool) -> None:
        await self.request(
            "PUT",
            f"/wireguard/config/{quote(wg_id, safe='')}",
            json_data={"data": {"enabled": "1" if enabled else "0"}},
        )

    # --- Other VPN Protocols (OpenVPN, Tailscale, IPsec, SSTP, ZeroTier) ---
    async def get_vpn_config(self, family: str) -> list[dict[str, Any]]:
        """Fetch configured instances for a RutOS VPN family."""
        fam = VPN_FAMILY_MAP[family]
        data = await self.request("GET", fam.config_path, optional=True)
        if isinstance(data, list):
            return [x for x in data if isinstance(x, dict)]
        if isinstance(data, dict) and data.get("id"):
            return [data]
        return []

    async def get_vpn_status(self, family: str) -> Any:
        """Fetch runtime status for a RutOS VPN family (list or dict)."""
        fam = VPN_FAMILY_MAP[family]
        data = await self.request("GET", fam.status_path, optional=True)
        return data if isinstance(data, (dict, list)) else []

    async def set_vpn_enabled(
        self, family: str, instance_id: str, enabled: bool, current_cfg: dict[str, Any] | None = None
    ) -> None:
        """Enable/disable a specific OpenVPN, Tailscale, IPsec, SSTP, or ZeroTier instance."""
        fam = VPN_FAMILY_MAP[family]
        val = "1" if enabled else "0"
        key = fam.enable_key
        if isinstance(current_cfg, dict):
            if "enable" in current_cfg and "enabled" not in current_cfg:
                key = "enable"
            elif "enabled" in current_cfg and "enable" not in current_cfg:
                key = "enabled"
        alt_key = "enabled" if key == "enable" else "enable"
        ep = f"{fam.config_path}/{quote(instance_id, safe='')}"
        try:
            await self.request("PUT", ep, json_data={"data": {key: val}}, timeout=25.0)
        except RutOSApiError:
            await self.request("PUT", ep, json_data={"data": {alt_key: val}}, timeout=25.0)

    # --- Firewall (Port Forwards & Traffic Rules) ---
    async def get_port_forwards_config(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/firewall/port_forwards/config", optional=True)
        return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []

    async def set_port_forward_enabled(self, rule_id: str, enabled: bool) -> None:
        await self.request(
            "PUT",
            f"/firewall/port_forwards/config/{quote(rule_id, safe='')}",
            json_data={"data": {"enabled": "1" if enabled else "0"}},
            timeout=20.0,
        )

    async def get_traffic_rules_config(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/firewall/traffic_rules/config", optional=True)
        return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []

    async def set_traffic_rule_enabled(self, rule_id: str, enabled: bool) -> None:
        await self.request(
            "PUT",
            f"/firewall/traffic_rules/config/{quote(rule_id, safe='')}",
            json_data={"data": {"enabled": "1" if enabled else "0"}},
            timeout=20.0,
        )

    # --- Firmware FOTA Updates ---
    async def get_firmware_updates(self) -> dict[str, Any]:
        data = await self.request("GET", "/firmware/device/updates/status", optional=True)
        return data if isinstance(data, dict) else {}

    async def get_firmware_device(self) -> dict[str, Any]:
        data = await self.request("GET", "/firmware/device/status", optional=True)
        return data if isinstance(data, dict) else {}

    async def get_firmware_progress(self) -> dict[str, Any]:
        data = await self.request("GET", "/firmware/device/progress/status", optional=True)
        return data if isinstance(data, dict) else {}

    async def verify_firmware(self) -> dict[str, Any]:
        """Verify the downloaded firmware image checksum before upgrading."""
        data = await self.request("POST", "/firmware/actions/verify", timeout=60.0)
        return data if isinstance(data, dict) else {}

    async def download_firmware(self, channel: str = "stable") -> None:
        """Ask the router to download firmware from FOTA ('stable' or 'latest')."""
        payload = {"data": {"type": channel}} if channel else None
        await self.request(
            "POST",
            "/firmware/actions/fota_download",
            json_data=payload,
            timeout=60.0,
        )

    async def install_firmware(self, keep_settings: bool = True) -> None:
        """Install already-downloaded firmware (router will reboot)."""
        payload = {"data": {"keep_settings": "1" if keep_settings else "0"}}
        await self.request(
            "POST",
            "/firmware/actions/upgrade",
            json_data=payload,
            timeout=60.0,
        )

    # --- SMS Messages ---
    async def get_messages(self) -> list[dict[str, Any]]:
        data = await self.request("GET", "/messages/status", optional=True)
        return data if isinstance(data, list) else []

    async def send_sms(self, phone_number: str, message: str, modem_id: str | None = None) -> None:
        payload: dict[str, Any] = {"number": phone_number, "message": message}
        if modem_id:
            payload["modem"] = modem_id
        await self.request(
            "POST",
            "/messages/actions/send",
            json_data={"data": payload},
            timeout=30.0,
        )

    async def delete_sms(
        self,
        sms_ids: list[str | int],
        modem_id: str | None = None,
    ) -> None:
        """Delete one or more SMS messages via POST /messages/actions/remove_messages."""
        if not sms_ids:
            return
        parsed_ids: list[int | str] = []
        for raw in sms_ids:
            s = str(raw).strip()
            if not s:
                continue
            parsed_ids.append(int(s) if s.isdigit() else s)
        if not parsed_ids:
            return

        payload: dict[str, Any] = {"sms_id": parsed_ids}
        if modem_id:
            payload["modem_id"] = modem_id
        try:
            await self.request(
                "POST",
                "/messages/actions/remove_messages",
                json_data={"data": payload},
                timeout=30.0,
            )
        except RutOSApiError:
            # Fallback for firmware variants expecting string IDs in sms_id
            str_ids = [str(i) for i in parsed_ids]
            if str_ids == parsed_ids:
                raise
            payload["sms_id"] = str_ids
            await self.request(
                "POST",
                "/messages/actions/remove_messages",
                json_data={"data": payload},
                timeout=30.0,
            )

    @staticmethod
    def _extract_portal_url_from_html(html: str, fallback_url: str) -> str:
        """Extract actual captive portal URL from an HTTP 200 HTML/JS redirect body."""
        # 1. <meta http-equiv="refresh" content="0;url=https://...">
        m = re.search(
            r"""<meta[^>]+http-equiv\s*=\s*["']?refresh["']?[^>]+content\s*=\s*["'][^"']*url\s*=\s*['"]?([^"'\s>]+)""",
            html,
            re.IGNORECASE,
        )
        if m and m.group(1):
            return m.group(1).strip()
        # 2. window.location / location.href / location.replace("https://...")
        m = re.search(
            r"""(?:window|top|document)?\.?location(?:\.href)?\s*(?:=|\.\s*(?:replace|assign)\s*\()\s*["'](https?://[^"']+)["']""",
            html,
            re.IGNORECASE,
        )
        if m and m.group(1):
            return m.group(1).strip()
        # 3. Direct portal/login anchor link
        m = re.search(
            r"""href\s*=\s*["'](https?://[^"']*(?:portal|login|captive|hotspot|splash|auth|guest)[^"']*)["']""",
            html,
            re.IGNORECASE,
        )
        if m and m.group(1):
            return m.group(1).strip()
        return fallback_url

    async def check_captive_portal(self, check_url: str) -> tuple[bool, str | None, bool]:
        """Probe check_url and return (captive_detected, portal_url, reachable)."""
        try:
            async with self._session.get(
                check_url,
                allow_redirects=False,
                timeout=aiohttp.ClientTimeout(total=4),
            ) as resp:
                if resp.status == 204:
                    return False, None, True
                if resp.status in (301, 302, 303, 307, 308):
                    return True, resp.headers.get("Location") or str(resp.url), True
                if resp.status == 200:
                    text = await resp.text()
                    if len(text.strip()) > 0:
                        portal_url = self._extract_portal_url_from_html(text, str(resp.url))
                        return True, portal_url, True
                    return False, None, True
        except Exception as err:
            _LOGGER.debug("Captive portal probe failed: %s", err)
            return False, None, False
        return False, None, True
