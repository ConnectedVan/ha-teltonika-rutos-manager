"""Multi-interval DataUpdateCoordinators with transient glitch protection."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import RutOSApiClient, RutOSApiError, RutOSAuthError
from .const import DOMAIN, EVENT_SMS_RECEIVED, VPN_FAMILIES

_LOGGER = logging.getLogger(__name__)


def _get_enabled_unique_ids(
    hass: HomeAssistant, entry_id: str | None, filtering_enabled: bool
) -> set[str] | None:
    """Return enabled entity unique_ids for this config entry, or None before setup finishes."""
    if not filtering_enabled or not entry_id:
        return None
    ent_reg = er.async_get(hass)
    entries = er.async_entries_for_config_entry(ent_reg, entry_id)
    if not entries:
        return None
    return {e.unique_id for e in entries if e.disabled_by is None and e.unique_id}


def _needs(enabled_ids: set[str] | None, *patterns: str) -> bool:
    """Return True if filtering is not yet active or at least one enabled entity matches."""
    if enabled_ids is None:
        return True
    return any(any(p in uid for p in patterns) for uid in enabled_ids)


class RutOSFastCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Lightweight fast polling coordinator (WAN status, Failover, CPU, GPS, Wi-Fi status)."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: RutOSApiClient,
        interval: int,
        entry_id: str | None = None,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{client.host}_fast",
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self.entry_id = entry_id
        self.filtering_enabled = False
        self._consecutive_errors = 0
        self._empty_counts: dict[str, int] = {}
        self._last_gps_fix_sig: str | None = None
        self._gps_same_fix_polls: int = 0
        self._gps_had_prev_sig: bool = False

    @staticmethod
    def _gps_fix_signature(gps: dict[str, Any]) -> str | None:
        """Return a stable string signature of the GPS fix timestamp for repeat detection."""
        for key in ("utc_timestamp", "timestamp", "fix_time", "date_iso_8601", "date"):
            val = gps.get(key)
            if val not in (None, "", 0, "0"):
                text = str(val).strip()
                if text:
                    return text
        return None

    def _filter_glitch(self, key: str, new_val: Any, old_val: Any) -> Any:
        """Suppress single-poll empty results, but update if empty for >= 2 polls."""
        is_empty = (isinstance(new_val, (list, dict)) and not new_val) or new_val is None
        was_not_empty = isinstance(old_val, (list, dict)) and bool(old_val)
        if is_empty and was_not_empty:
            count = self._empty_counts.get(key, 0) + 1
            self._empty_counts[key] = count
            if count < 2:
                return old_val
        else:
            self._empty_counts[key] = 0
        return new_val

    async def _async_update_data(self) -> dict[str, Any]:
        prev = self.data or {}
        enabled = _get_enabled_unique_ids(self.hass, self.entry_id, self.filtering_enabled)
        skipped: list[str] = []
        try:
            need_ifaces = _needs(
                enabled,
                "_wan_",
                "_failover_active_wan",
                "_cellular_download_speed",
                "_cellular_upload_speed",
                "_sensor_wireguard_",
                "_network_clients_count",
            )
            if not need_ifaces:
                skipped.append("interfaces_status")
            interfaces_status = (
                await self.client.get_interfaces_status()
                if need_ifaces
                else prev.get("interfaces_status", [])
            )
            interfaces_ts = time.monotonic() if need_ifaces else prev.get("interfaces_ts", 0.0)
            need_fo = _needs(enabled, "_failover_")
            if not need_fo:
                skipped.append("failover_status")
            failover_status = (
                await self.client.get_failover_status()
                if need_fo
                else prev.get("failover_status", {})
            )
            need_usage = _needs(
                enabled,
                "_system_cpu_usage",
                "_system_memory_usage",
                "_system_flash_usage",
                "_system_uptime",
            )
            if not need_usage:
                skipped.append("device_usage")
            device_usage = (
                await self.client.get_device_usage()
                if need_usage
                else prev.get("device_usage", {})
            )
            need_gps = _needs(enabled, "_gps_")
            if not need_gps:
                skipped.append("gps")
            gps = (
                await self.client.get_gps_position()
                if need_gps
                else prev.get("gps", {})
            )
            need_wifi = _needs(
                enabled,
                "_wifi_client_",
                "_wifi_ap_",
                "_select_wifi_",
                "_button_wifi_",
                "_wan_wifi_",
                "_failover_wifi_",
                "_failover_active_wan",
                "_network_clients_count",
            )
            if not need_wifi:
                skipped.append("wifi_status")
            wifi_status = (
                await self.client.get_wireless_interfaces_status()
                if need_wifi
                else prev.get("wifi_status", [])
            )
            wifi_devices = (
                await self.client.get_wireless_devices_status()
                if need_wifi
                else prev.get("wifi_devices", [])
            )
            if skipped:
                _LOGGER.debug("Fast poll on %s skipped unused endpoints: %s", self.client.host, ", ".join(skipped))
            gps_filtered = self._filter_glitch("gps", gps, prev.get("gps", {}))
            gps_out: dict[str, Any] = dict(gps_filtered) if isinstance(gps_filtered, dict) and gps_filtered else {}
            if need_gps:
                if gps_out:
                    sig = self._gps_fix_signature(gps_out)
                    fix_advanced = False
                    if sig:
                        if sig == self._last_gps_fix_sig:
                            self._gps_same_fix_polls += 1
                        else:
                            fix_advanced = self._gps_had_prev_sig
                            self._last_gps_fix_sig = sig
                            self._gps_same_fix_polls = 1
                            self._gps_had_prev_sig = True
                    else:
                        self._last_gps_fix_sig = None
                        self._gps_same_fix_polls = 0
                    gps_out["_stale_by_polls"] = self._gps_same_fix_polls >= 3
                    gps_out["_same_fix_polls"] = self._gps_same_fix_polls
                    gps_out["_fix_advanced"] = fix_advanced
                else:
                    self._last_gps_fix_sig = None
                    self._gps_same_fix_polls = 0
            self._consecutive_errors = 0
            return {
                "interfaces_status": self._filter_glitch(
                    "interfaces_status", interfaces_status, prev.get("interfaces_status", [])
                ),
                "interfaces_ts": interfaces_ts,
                "failover_status": self._filter_glitch(
                    "failover_status", failover_status, prev.get("failover_status", {})
                ),
                "device_usage": self._filter_glitch(
                    "device_usage", device_usage, prev.get("device_usage", {})
                ),
                "gps": gps_out,
                "wifi_status": self._filter_glitch(
                    "wifi_status", wifi_status, prev.get("wifi_status", [])
                ),
                "wifi_devices": self._filter_glitch(
                    "wifi_devices", wifi_devices, prev.get("wifi_devices", [])
                ),
            }
        except RutOSAuthError as err:
            raise ConfigEntryAuthFailed(f"Authentication failed on {self.client.host}: {err}") from err
        except RutOSApiError as err:
            self._consecutive_errors += 1
            if prev and self._consecutive_errors <= 2:
                _LOGGER.debug("Transient fast poll glitch on %s: %s", self.client.host, err)
                return prev
            raise UpdateFailed(f"Fast poll failed on {self.client.host}: {err}") from err


class RutOSMediumCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Medium polling coordinator (Configs, Modem, SIMs, Data Limits/Usage, WireGuard, DHCP)."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: RutOSApiClient,
        interval: int,
        captive_url: str,
        entry_id: str | None = None,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{client.host}_medium",
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self.captive_url = captive_url
        self.entry_id = entry_id
        self.filtering_enabled = False
        self._consecutive_errors = 0
        self._empty_counts: dict[str, int] = {}
        self._last_gps_fix_sig: str | None = None
        self._gps_same_fix_polls: int = 0
        self._gps_had_prev_sig: bool = False

    @staticmethod
    def _gps_fix_signature(gps: dict[str, Any]) -> str | None:
        """Return a stable string signature of the GPS fix timestamp for repeat detection."""
        for key in ("utc_timestamp", "timestamp", "fix_time", "date_iso_8601", "date"):
            val = gps.get(key)
            if val not in (None, "", 0, "0"):
                text = str(val).strip()
                if text:
                    return text
        return None

    def _filter_glitch(self, key: str, new_val: Any, old_val: Any) -> Any:
        is_empty = (isinstance(new_val, (list, dict)) and not new_val) or new_val is None
        was_not_empty = isinstance(old_val, (list, dict)) and bool(old_val)
        if is_empty and was_not_empty:
            count = self._empty_counts.get(key, 0) + 1
            self._empty_counts[key] = count
            if count < 2:
                return old_val
        else:
            self._empty_counts[key] = 0
        return new_val

    async def _async_update_data(self) -> dict[str, Any]:
        prev = self.data or {}
        enabled = _get_enabled_unique_ids(self.hass, self.entry_id, self.filtering_enabled)
        try:
            need_ifaces_cfg = _needs(
                enabled,
                "_wan_",
                "_failover_",
                "_cellular_active_sim",
                "_cellular_primary_sim",
                "_cellular_deny_roaming_",
            )
            interfaces_config = (
                await self.client.get_interfaces_config()
                if need_ifaces_cfg
                else prev.get("interfaces_config", [])
            )
            need_failover = _needs(enabled, "_failover_")
            failover_ifaces = (
                await self.client.get_failover_interfaces()
                if need_failover
                else prev.get("failover_interfaces", [])
            )
            failover_members = (
                await self.client.get_failover_members()
                if need_failover
                else prev.get("failover_members", [])
            )
            failover_policies = (
                await self.client.get_failover_policies()
                if (need_failover and failover_members)
                else prev.get("failover_policies", [])
            )
            failover_rules = (
                await self.client.get_failover_rules()
                if (need_failover and failover_members)
                else prev.get("failover_rules", [])
            )
            need_wifi_cfg = _needs(
                enabled,
                "_wifi_ap_",
                "_wifi_client_",
                "_button_wifi_",
                "_wan_wifi_",
                "_failover_wifi_",
                "_failover_active_wan",
                "_failover_primary_wan",
                "_network_clients_count",
            )
            wifi_config = (
                await self.client.get_wireless_interfaces_config()
                if need_wifi_cfg
                else prev.get("wifi_config", [])
            )
            wifi_devices_cfg = (
                await self.client.get_wireless_devices_config()
                if need_wifi_cfg
                else prev.get("wifi_devices_config", [])
            )
            need_modems = _needs(
                enabled,
                "_cellular_active_sim",
                "_cellular_network_",
                "_cellular_operator",
                "_cellular_band",
                "_cellular_signal_",
                "_cellular_rsrp",
                "_cellular_rsrq",
                "_cellular_rssi",
                "_cellular_sinr",
                "_cellular_modem_",
                "_cellular_roaming",
                "_cellular_mobile_data_",
                "_sms_outgoing_modem",
            )
            modems = (
                await self.client.get_modems_status()
                if need_modems
                else prev.get("modems", [])
            )
            need_sim_cfg = _needs(
                enabled,
                "_cellular_deny_roaming_",
                "_cellular_primary_sim",
                "_cellular_active_sim",
            )
            sim_cards_config = (
                await self.client.get_sim_cards_config()
                if need_sim_cfg
                else prev.get("sim_cards_config", [])
            )
            need_esim = bool(modems) and _needs(enabled, "_cellular_esim_profile")
            esim_profiles = (
                await self.client.get_esim_profiles()
                if need_esim
                else prev.get("esim_profiles", [])
            )
            data_limits = (
                await self.client.get_data_limits()
                if _needs(enabled, "_datalimit_")
                else prev.get("data_limits", [])
            )
            need_du_day = _needs(enabled, "_cellular_data_used_today")
            need_du_month = _needs(enabled, "_cellular_data_used_month")
            need_du_week = _needs(enabled, "_cellular_data_used_yesterday")
            need_du_year = _needs(enabled, "_cellular_data_used_last_month")
            if need_du_day or need_du_month or need_du_week or need_du_year:
                fetched_du = await self.client.get_data_usage(
                    include_day=need_du_day,
                    include_month=need_du_month,
                    include_week=need_du_week,
                    include_year=need_du_year,
                )
                prev_du = prev.get("data_usage") if isinstance(prev.get("data_usage"), dict) else {}
                data_usage = {
                    "day": fetched_du["day"] if need_du_day else prev_du.get("day"),
                    "month": fetched_du["month"] if need_du_month else prev_du.get("month"),
                    "week": fetched_du["week"] if need_du_week else prev_du.get("week"),
                    "year": fetched_du["year"] if need_du_year else prev_du.get("year"),
                }
            else:
                data_usage = prev.get("data_usage", {})
            need_clients = _needs(enabled, "_network_clients_count", "_sensor_wifi_ap_")
            dhcp_leases = (
                await self.client.get_dhcp_leases()
                if need_clients
                else prev.get("dhcp_leases", [])
            )
            ip_neighbors = (
                await self.client.get_ip_neighbors()
                if need_clients
                else prev.get("ip_neighbors", [])
            )
            need_wg = _needs(enabled, "_wireguard_")
            wg_config = (
                await self.client.get_wireguard_config()
                if need_wg
                else prev.get("wg_config", [])
            )
            wg_status = (
                await self.client.get_wireguard_status()
                if need_wg
                else prev.get("wg_status", [])
            )
            prev_vpn_cfgs = prev.get("vpn_configs") if isinstance(prev.get("vpn_configs"), dict) else {}
            prev_vpn_sts = prev.get("vpn_statuses") if isinstance(prev.get("vpn_statuses"), dict) else {}
            vpn_configs: dict[str, list[dict[str, Any]]] = {}
            vpn_statuses: dict[str, Any] = {}
            vpn_needed: dict[str, bool] = {}
            for fam in VPN_FAMILIES:
                need_fam = _needs(enabled, f"_{fam.key}_")
                vpn_needed[fam.key] = need_fam
                if need_fam:
                    fam_cfg = await self.client.get_vpn_config(fam.key)
                    fam_cfg = self._filter_glitch(
                        f"vpn_cfg_{fam.key}", fam_cfg, prev_vpn_cfgs.get(fam.key, [])
                    )
                    vpn_configs[fam.key] = fam_cfg
                    vpn_statuses[fam.key] = (
                        await self.client.get_vpn_status(fam.key) if fam_cfg else []
                    )
                else:
                    vpn_configs[fam.key] = prev_vpn_cfgs.get(fam.key, [])
                    vpn_statuses[fam.key] = prev_vpn_sts.get(fam.key, [])
            need_fw_pf = _needs(enabled, "_firewall_port_forward_")
            port_forwards = (
                await self.client.get_port_forwards_config()
                if need_fw_pf
                else prev.get("port_forwards", [])
            )
            need_fw_rules = _needs(enabled, "_firewall_rule_")
            traffic_rules = (
                await self.client.get_traffic_rules_config()
                if need_fw_rules
                else prev.get("traffic_rules", [])
            )
            need_gps_cfg = _needs(enabled, "_gps_")
            gps_config = (
                await self.client.get_gps_config()
                if need_gps_cfg
                else prev.get("gps_config", {})
            )
            if _needs(enabled, "_captive_portal_"):
                (
                    captive_detected,
                    captive_portal_url,
                    captive_reachable,
                ) = await self.client.check_captive_portal(self.captive_url)
            else:
                captive_detected = prev.get("captive_detected", False)
                captive_portal_url = prev.get("captive_url")
                captive_reachable = prev.get("captive_reachable", True)

            med_skipped = [
                name
                for name, needed in (
                    ("interfaces_config", need_ifaces_cfg),
                    ("failover", need_failover),
                    ("wifi_config", need_wifi_cfg),
                    ("modems", need_modems),
                    ("sim_cards", need_sim_cfg),
                    ("esim_profiles", need_esim),
                    ("data_limits", _needs(enabled, "_datalimit_")),
                    ("data_usage_day", need_du_day),
                    ("data_usage_month", need_du_month),
                    ("data_usage_week", need_du_week),
                    ("data_usage_year", need_du_year),
                    ("dhcp", need_clients),
                    ("ip_neighbors", _needs(enabled, "_network_clients_count")),
                    ("wireguard", need_wg),
                    *((f"vpn_{k}", v) for k, v in vpn_needed.items()),
                    ("port_forwards", need_fw_pf),
                    ("traffic_rules", need_fw_rules),
                    ("gps_config", need_gps_cfg),
                    ("captive_portal", _needs(enabled, "_captive_portal_")),
                )
                if not needed
            ]
            if med_skipped:
                _LOGGER.debug(
                    "Medium poll on %s skipped unused endpoints: %s",
                    self.client.host,
                    ", ".join(med_skipped),
                )
            self._consecutive_errors = 0
            return {
                "interfaces_config": self._filter_glitch(
                    "interfaces_config", interfaces_config, prev.get("interfaces_config", [])
                ),
                "failover_interfaces": self._filter_glitch(
                    "failover_interfaces", failover_ifaces, prev.get("failover_interfaces", [])
                ),
                "failover_members": self._filter_glitch(
                    "failover_members", failover_members, prev.get("failover_members", [])
                ),
                "failover_policies": self._filter_glitch(
                    "failover_policies", failover_policies, prev.get("failover_policies", [])
                ),
                "failover_rules": self._filter_glitch(
                    "failover_rules", failover_rules, prev.get("failover_rules", [])
                ),
                "wifi_config": self._filter_glitch(
                    "wifi_config", wifi_config, prev.get("wifi_config", [])
                ),
                "wifi_devices_config": self._filter_glitch(
                    "wifi_devices_config", wifi_devices_cfg, prev.get("wifi_devices_config", [])
                ),
                "modems": self._filter_glitch("modems", modems, prev.get("modems", [])),
                "sim_cards_config": self._filter_glitch(
                    "sim_cards_config", sim_cards_config, prev.get("sim_cards_config", [])
                ),
                "esim_profiles": self._filter_glitch(
                    "esim_profiles", esim_profiles, prev.get("esim_profiles", [])
                ),
                "data_limits": self._filter_glitch(
                    "data_limits", data_limits, prev.get("data_limits", [])
                ),
                "data_usage": data_usage,
                "dhcp_leases": dhcp_leases,
                "ip_neighbors": ip_neighbors,
                "wg_config": self._filter_glitch(
                    "wg_config", wg_config, prev.get("wg_config", [])
                ),
                "wg_status": wg_status,
                "vpn_configs": vpn_configs,
                "vpn_statuses": vpn_statuses,
                "port_forwards": self._filter_glitch(
                    "port_forwards", port_forwards, prev.get("port_forwards", [])
                ),
                "traffic_rules": self._filter_glitch(
                    "traffic_rules", traffic_rules, prev.get("traffic_rules", [])
                ),
                "gps_config": self._filter_glitch(
                    "gps_config", gps_config, prev.get("gps_config", {})
                ),
                "captive_detected": captive_detected,
                "captive_url": captive_portal_url,
                "captive_reachable": captive_reachable,
            }
        except RutOSAuthError as err:
            raise ConfigEntryAuthFailed(f"Authentication failed on {self.client.host}: {err}") from err
        except RutOSApiError as err:
            self._consecutive_errors += 1
            if prev and self._consecutive_errors <= 2:
                _LOGGER.debug("Transient medium poll glitch on %s: %s", self.client.host, err)
                return prev
            raise UpdateFailed(f"Medium poll failed on {self.client.host}: {err}") from err


class RutOSSlowCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Slow polling coordinator (Device static info, Uptime & SMS inbox)."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: RutOSApiClient,
        interval: int,
        entry_id: str | None = None,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{client.host}_slow",
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self.entry_id = entry_id
        self.filtering_enabled = False
        self._seen_sms_ids: set[str] | None = None
        self._consecutive_errors = 0
        self._last_fw_poll: float = 0.0

    async def _async_update_data(self) -> dict[str, Any]:
        prev = self.data or {}
        enabled = _get_enabled_unique_ids(self.hass, self.entry_id, self.filtering_enabled)
        recovered = self._consecutive_errors > 0
        try:
            need_dev = (not self.filtering_enabled) or recovered
            device_status = (
                await self.client.get_device_status()
                if need_dev
                else prev.get("device_status", {})
            )
            need_sms = _needs(enabled, "_sms_count")
            if need_sms:
                messages = await self.client.get_messages()
                self._process_new_sms(messages)
            else:
                messages = prev.get("messages", [])

            # Firmware FOTA status: fetch on startup, immediately after a router reboot/recovery,
            # or at most every 30 min during normal operation.
            need_fw = _needs(enabled, "_update_system_firmware")
            now_mono = time.monotonic()
            if need_fw and (
                not self.filtering_enabled
                or recovered
                or self._last_fw_poll == 0.0
                or (now_mono - self._last_fw_poll) >= 1800
            ):
                firmware_device = await self.client.get_firmware_device()
                firmware_updates = await self.client.get_firmware_updates()
                self._last_fw_poll = now_mono
            else:
                firmware_device = prev.get("firmware_device", {})
                firmware_updates = prev.get("firmware_updates", {})

            slow_skipped = [
                name
                for name, needed in (
                    ("device_status", need_dev),
                    ("messages", need_sms),
                    ("firmware", need_fw),
                )
                if not needed
            ]
            if slow_skipped:
                _LOGGER.debug(
                    "Slow poll on %s skipped unused endpoints: %s",
                    self.client.host,
                    ", ".join(slow_skipped),
                )
            self._consecutive_errors = 0
            return {
                "device_status": device_status or prev.get("device_status", {}),
                "messages": messages,
                "firmware_device": firmware_device or prev.get("firmware_device", {}),
                "firmware_updates": firmware_updates or prev.get("firmware_updates", {}),
            }
        except RutOSAuthError as err:
            raise ConfigEntryAuthFailed(f"Authentication failed on {self.client.host}: {err}") from err
        except RutOSApiError as err:
            self._consecutive_errors += 1
            if prev and self._consecutive_errors <= 2:
                return prev
            raise UpdateFailed(f"Slow poll failed on {self.client.host}: {err}") from err

    def _process_new_sms(self, messages: list[dict[str, Any]]) -> None:
        current_ids = {
            str(m.get("id") or m.get("index") or idx) for idx, m in enumerate(messages)
        }
        if self._seen_sms_ids is None:
            self._seen_sms_ids = current_ids
            return

        new_ids = current_ids - self._seen_sms_ids
        if new_ids:
            for idx, msg in enumerate(messages):
                msg_id = str(msg.get("id") or msg.get("index") or idx)
                if msg_id in new_ids:
                    self.hass.bus.async_fire(
                        EVENT_SMS_RECEIVED,
                        {
                            "host": self.client.host,
                            "id": msg_id,
                            "sender": msg.get("sender") or msg.get("number") or "Unknown",
                            "message": msg.get("message") or msg.get("text") or "",
                            "date": msg.get("date") or msg.get("timestamp") or "",
                            "modem": msg.get("modem") or "",
                        },
                    )
        self._seen_sms_ids = current_ids


class RutOSRuntimeData:
    """Container holding client, coordinators, and interactive UI state."""

    def __init__(
        self,
        client: RutOSApiClient,
        fast: RutOSFastCoordinator,
        medium: RutOSMediumCoordinator,
        slow: RutOSSlowCoordinator,
    ) -> None:
        self.client = client
        self.fast = fast
        self.medium = medium
        self.slow = slow
        self.scanned_networks: list[dict[str, Any]] = []
        self.selected_ssid: str | None = None
        self.wifi_password: str = ""
        self.wifi_password_clear_cb: Any = None
        self.selected_sms_modem: str | None = None
        self.gps_auto_home_zone: bool = False
        self.last_home_zone_coords: tuple[float, float] | None = None
        self.last_home_zone_elevation: int | None = None
        self.known_wifi_macs: set[str] = set()
        self.fw_update_in_progress: bool = False
        self.fw_update_percentage: int | None = None
        self.fw_progress_cb: Any = None
        self._fw_reboot_task: asyncio.Task[None] | None = None
        self._boost_task: asyncio.Task[None] | None = None

    def clear_wifi_password(self) -> None:
        """Wipe the Wi-Fi password from RAM and reset the masked text entity state."""
        self.wifi_password = ""
        if callable(self.wifi_password_clear_cb):
            self.wifi_password_clear_cb()

    def trigger_fast_boost(self, include_medium: bool = False) -> None:
        """Temporarily poll faster (~25s burst) after an action so HA UI updates rapidly."""
        self.cancel_boost()

        async def _boost_loop() -> None:
            try:
                schedule = (
                    (3.0, True),
                    (5.0, False),
                    (5.0, True),
                    (6.0, False),
                    (6.0, True),
                )
                for step_idx, (delay, do_medium) in enumerate(schedule, start=1):
                    await asyncio.sleep(delay)
                    _LOGGER.debug(
                        "Fast-boost poll %d/%d on %s (medium=%s)",
                        step_idx,
                        len(schedule),
                        self.client.host,
                        include_medium and do_medium,
                    )
                    await self.fast.async_request_refresh()
                    if include_medium and do_medium:
                        await self.medium.async_request_refresh()
            except asyncio.CancelledError:
                return

        self._boost_task = self.fast.hass.async_create_task(_boost_loop())

    def cancel_boost(self) -> None:
        """Cancel any active post-action fast-polling or firmware reboot tasks."""
        if self._boost_task and not self._boost_task.done():
            self._boost_task.cancel()
        self._boost_task = None
        if self._fw_reboot_task and not self._fw_reboot_task.done():
            self._fw_reboot_task.cancel()
        self._fw_reboot_task = None
