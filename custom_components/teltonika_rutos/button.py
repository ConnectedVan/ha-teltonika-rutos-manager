"""Button platform for Teltonika RutOS Manager."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import RutOSApiError
from .const import DOMAIN
from .coordinator import RutOSRuntimeData
from .select import parse_wifi_ignore_list
from .sensor import (
    build_device_info,
    detect_vpn_instances,
    get_device_prefix,
    get_enabled_data_limits,
    has_wireless_support,
)

PROTECTED_INTERFACE_IDS = frozenset(
    {"lan", "lan1", "lan2", "wan", "wan1", "wan2", "wan6", "loopback"}
)
PROTECTED_INTERFACE_PREFIXES = ("mob", "vpn", "wan", "lan")


def _is_protected_interface(iface_id: str) -> bool:
    low = iface_id.strip().lower()
    return low in PROTECTED_INTERFACE_IDS or low.startswith(PROTECTED_INTERFACE_PREFIXES)


def _entry_radios(cfg: dict[str, Any]) -> list[str]:
    dev = cfg.get("device")
    if isinstance(dev, list):
        return [str(d) for d in dev if d]
    if dev:
        return [str(dev)]
    return []


def get_radio_ids(runtime: RutOSRuntimeData) -> list[str]:
    radios: list[str] = []
    fast = runtime.fast.data or {}
    med = runtime.medium.data or {}
    for item in (
        fast.get("wifi_devices", [])
        + med.get("wifi_devices_config", [])
        + med.get("wifi_config", [])
        + fast.get("wifi_status", [])
    ):
        raw_dev = item.get("device")
        candidates = raw_dev if isinstance(raw_dev, list) else [raw_dev, item.get("id"), item.get("name")]
        for c in candidates:
            rid = str(c or "")
            if rid.startswith("radio") and rid not in radios:
                radios.append(rid)
    return radios or ["radio0", "radio1"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)

    entities: list[ButtonEntity] = [RutOSRebootButton(runtime, dev_info, prefix)]

    if has_wireless_support(runtime):
        entities.extend(
            [
                RutOSWifiScanButton(runtime, entry, dev_info, prefix),
                RutOSWifiConnectButton(runtime, dev_info, prefix),
                RutOSWifiDisconnectButton(runtime, dev_info, prefix),
                RutOSWifiForgetButton(runtime, dev_info, prefix),
            ]
        )

    modems = runtime.medium.data.get("modems", []) if runtime.medium.data else []
    if modems:
        entities.extend(
            [
                RutOSSmsDeleteAllButton(runtime, dev_info, prefix),
                RutOSRebootModemButton(runtime, dev_info, prefix),
            ]
        )

    for dl_entry in get_enabled_data_limits(runtime):
        entities.append(
            RutOSClearDataLimitButton(
                runtime,
                dev_info,
                prefix,
                dl_entry["id"],
                dl_entry["interface"],
                dl_entry["label"],
            )
        )

    for wg in (runtime.medium.data.get("wg_config", []) if runtime.medium.data else []):
        wg_id = str(wg.get("id") or wg.get("name") or "")
        if wg_id:
            entities.append(RutOSWireGuardReconnectButton(runtime, dev_info, prefix, wg_id))

    for vpn in detect_vpn_instances(runtime):
        entities.append(
            RutOSVpnReconnectButton(
                runtime,
                dev_info,
                prefix,
                vpn["family"],
                vpn["id"],
                vpn["label"],
            )
        )

    async_add_entities(entities)


class RutOSRebootButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_icon = "mdi:restart"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "System Reboot Router"
        self._attr_unique_id = f"{prefix}_button_system_reboot"

    async def async_press(self) -> None:
        await self._runtime.client.reboot()


class RutOSWifiScanButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:wifi-sync"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        entry: ConfigEntry,
        dev_info: DeviceInfo,
        prefix: str,
    ) -> None:
        self._runtime = runtime
        self._entry = entry
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Scan Networks"
        self._attr_unique_id = f"{prefix}_button_wifi_scan"

    async def async_press(self) -> None:
        networks = await self._runtime.client.scan_wifi(devices=get_radio_ids(self._runtime))
        ignored = parse_wifi_ignore_list(self._entry)
        filtered = [
            n
            for n in networks
            if n.get("ssid") and str(n["ssid"]).strip().lower() not in ignored
        ]
        self._runtime.scanned_networks = filtered
        if filtered:
            self._runtime.selected_ssid = filtered[0].get("ssid")
        else:
            self._runtime.selected_ssid = None
        await self._runtime.fast.async_request_refresh()
        self._runtime.trigger_fast_boost(include_medium=False)


async def async_wifi_connect(
    runtime: RutOSRuntimeData,
    ssid: str | None = None,
    password: str | None = None,
) -> None:
    """Connect the router in Wi-Fi client (STA) mode on all detected bands (single or dual-band)."""
    target_ssid = (ssid or runtime.selected_ssid or "").strip()
    if not target_ssid or target_ssid == "Press Scan Wi-Fi Networks":
        raise HomeAssistantError("No Wi-Fi network selected. Scan and select a network first.")

    target_password = password if password is not None else runtime.wifi_password

    # Detect all bands (radios) where this SSID was found, keeping strongest signal per radio
    best_by_radio: dict[str, dict[str, Any]] = {}
    for net in runtime.scanned_networks:
        if net.get("ssid") != target_ssid:
            continue
        radio = str(net.get("device") or "radio0")
        try:
            sig = float(net.get("signal", -999))
        except (ValueError, TypeError):
            sig = -999.0
        cur = best_by_radio.get(radio)
        try:
            cur_sig = float(cur.get("signal", -999)) if cur else -1000.0
        except (ValueError, TypeError):
            cur_sig = -1000.0
        if cur is None or sig > cur_sig:
            best_by_radio[radio] = net

    if not best_by_radio:
        best_by_radio["radio0"] = {"ssid": target_ssid, "device": "radio0"}

    wifi_config = await runtime.client.get_wireless_interfaces_config()

    # Remove existing saved Wi-Fi client (STA) entries before joining so switching networks
    # OR correcting a wrong password on the same SSID always starts clean.
    # Only keep & re-enable an existing same-SSID entry when NO password was entered and it is currently disabled.
    def _should_remove_sta(cfg: dict[str, Any]) -> bool:
        if str(cfg.get("mode", "")).lower() not in ("sta", "client") or not cfg.get("id"):
            return False
        if str(cfg.get("ssid") or "") != target_ssid:
            return True
        if target_password:
            return True
        # Same SSID & no password entered: only keep if cleanly disabled (Disconnect -> Connect)
        is_disabled = (
            str(cfg.get("enabled")).strip().lower() in ("0", "false", "no", "off")
            if cfg.get("enabled") is not None
            else str(cfg.get("disabled", "0")).strip().lower() in ("1", "true", "yes", "on")
        )
        return not is_disabled

    stale_entries = [cfg for cfg in wifi_config if _should_remove_sta(cfg)]
    if stale_entries:
        networks_to_delete: list[str] = []
        for cfg in stale_entries:
            await runtime.client.delete_wireless_interface(str(cfg["id"]))
            net = str(cfg.get("network") or "").strip()
            if net and not _is_protected_interface(net) and net not in networks_to_delete:
                networks_to_delete.append(net)
        for net_id in networks_to_delete:
            await runtime.client.delete_network_interface(net_id)
        await asyncio.sleep(1.5)
        wifi_config = await runtime.client.get_wireless_interfaces_config()

    sta_by_radio: dict[str, dict[str, Any]] = {}
    for cfg in wifi_config:
        if str(cfg.get("mode", "")).lower() in ("sta", "client"):
            for r in _entry_radios(cfg):
                sta_by_radio[r] = cfg

    # Prefer 5 GHz (radio1) first so it receives higher priority on dual-band networks
    def _radio_sort_key(item: tuple[str, dict[str, Any]]) -> tuple[int, str]:
        radio, match = item
        band_str = str(match.get("band") or "")
        is_5g = "5" in band_str or radio == "radio1"
        return (0 if is_5g else 1, radio)

    # Join (or re-enable) on every detected band (1 entry for single-band, 2 for dual-band)
    for radio, match in sorted(best_by_radio.items(), key=_radio_sort_key):
        occupant = sta_by_radio.get(radio)
        if occupant and str(occupant.get("ssid") or "") == target_ssid:
            occ_id = str(occupant.get("id") or "")
            if occ_id:
                await runtime.client.set_wireless_ap_enabled(occ_id, True, occupant)
            continue
        encryption = str(
            match.get("encryption") or ("psk2" if target_password else "none")
        )
        await runtime.client.join_wifi(
            ssid=target_ssid,
            password=target_password or None,
            encryption=encryption,
            device=radio,
            bssid=match.get("bssid"),
        )

    # Automatically enable 'Redirect captive portal' (trm_enabled) and Multi-WAN Failover
    # for newly created Wi-Fi client interfaces. RutOS takes a few seconds to register new
    # wifi* interfaces in /failover/interfaces/config and may key them by a WAN id
    # (e.g. id="wan2", name="wifi1"), so match both id and name.
    try:
        enabled_nets: set[str] = set()
        trm_enabled_ids: set[str] = set()
        for _attempt in range(3):
            await asyncio.sleep(2.5)
            fresh_wifi = await runtime.client.get_wireless_interfaces_config()
            for cfg in fresh_wifi:
                if (
                    str(cfg.get("mode", "")).lower() in ("sta", "client")
                    and str(cfg.get("ssid") or "") == target_ssid
                    and cfg.get("id")
                ):
                    wid = str(cfg["id"]).strip()
                    if wid and wid not in trm_enabled_ids:
                        raw_trm = cfg.get("trm_enabled")
                        trm_on = raw_trm is True or str(raw_trm).strip().lower() in ("1", "true", "yes", "on")
                        if not trm_on:
                            await runtime.client.set_wireless_captive_redirect(wid, True)
                        trm_enabled_ids.add(wid)

            fo_ifaces = await runtime.client.get_failover_interfaces()
            if not fo_ifaces:
                break
            fo_lookup: dict[str, dict[str, Any]] = {}
            for item in fo_ifaces:
                if not isinstance(item, dict) or not item.get("id"):
                    continue
                fid = str(item["id"]).strip()
                fo_lookup[fid] = item
                fo_lookup[fid.lower()] = item
                fname = str(item.get("name") or "").strip()
                if fname:
                    fo_lookup[fname] = item
                    fo_lookup[fname.lower()] = item

            target_nets: list[str] = []
            for cfg in fresh_wifi:
                if (
                    str(cfg.get("mode", "")).lower() in ("sta", "client")
                    and str(cfg.get("ssid") or "") == target_ssid
                ):
                    net_id = str(cfg.get("network") or "").strip()
                    if net_id and not _is_protected_interface(net_id) and net_id not in target_nets:
                        target_nets.append(net_id)

            all_found = bool(target_nets)
            for net_id in target_nets:
                if net_id in enabled_nets:
                    continue
                fo_cfg = fo_lookup.get(net_id) or fo_lookup.get(net_id.lower())
                if fo_cfg is None:
                    all_found = False
                    continue
                fo_id = str(fo_cfg["id"]).strip()
                raw_en = fo_cfg.get("enabled") if "enabled" in fo_cfg else fo_cfg.get("enable")
                is_enabled = raw_en is True or str(raw_en).strip().lower() in ("1", "true", "yes", "on")
                if not is_enabled:
                    await runtime.client.set_failover_interface_enabled(fo_id, True, fo_cfg)
                enabled_nets.add(net_id)

            if all_found:
                break
    except RutOSApiError:
        pass

    runtime.clear_wifi_password()
    await runtime.medium.async_request_refresh()
    await runtime.fast.async_request_refresh()
    runtime.trigger_fast_boost(include_medium=True)


class RutOSWifiConnectButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:wifi-plus"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Connect to Selected Network"
        self._attr_unique_id = f"{prefix}_button_wifi_connect"

    async def async_press(self) -> None:
        await async_wifi_connect(self._runtime)


class RutOSWifiDisconnectButton(ButtonEntity):
    """Disable all saved Wi-Fi client (STA) interfaces (both bands if dual-band)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:wifi-off"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Disconnect"
        self._attr_unique_id = f"{prefix}_button_wifi_disconnect"

    async def async_press(self) -> None:
        wifi_config = await self._runtime.client.get_wireless_interfaces_config()
        sta_entries = [
            cfg
            for cfg in wifi_config
            if str(cfg.get("mode", "")).lower() in ("sta", "client") and cfg.get("id")
        ]
        if not sta_entries:
            raise HomeAssistantError("No Wi-Fi client interface found to disconnect.")

        for cfg in sta_entries:
            await self._runtime.client.set_wireless_ap_enabled(str(cfg["id"]), False, cfg)

        await self._runtime.medium.async_request_refresh()
        await self._runtime.fast.async_request_refresh()
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSWifiForgetButton(ButtonEntity):
    """Delete all saved Wi-Fi client (STA) entries and their auto-created interfaces (both bands)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:wifi-remove"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Forget Network"
        self._attr_unique_id = f"{prefix}_button_wifi_forget"

    async def async_press(self) -> None:
        wifi_config = await self._runtime.client.get_wireless_interfaces_config()
        sta_entries = [
            cfg
            for cfg in wifi_config
            if str(cfg.get("mode", "")).lower() in ("sta", "client") and cfg.get("id")
        ]
        if not sta_entries:
            raise HomeAssistantError("No saved Wi-Fi client network found to forget.")

        networks_to_delete: list[str] = []
        for cfg in sta_entries:
            wifi_id = str(cfg["id"])
            await self._runtime.client.delete_wireless_interface(wifi_id)
            net = str(cfg.get("network") or "").strip()
            if net and not _is_protected_interface(net) and net not in networks_to_delete:
                networks_to_delete.append(net)

        for net_id in networks_to_delete:
            await self._runtime.client.delete_network_interface(net_id)

        await self._runtime.medium.async_request_refresh()
        await self._runtime.fast.async_request_refresh()
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSSmsDeleteAllButton(ButtonEntity):
    """Delete all stored SMS messages on the router's cellular modem(s)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:delete-sweep"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "SMS Delete All"
        self._attr_unique_id = f"{prefix}_button_sms_delete_all"

    async def async_press(self) -> None:
        messages = await self._runtime.client.get_messages()
        if not messages:
            await self._runtime.slow.async_request_refresh()
            return

        modems = self._runtime.medium.data.get("modems", []) if self._runtime.medium.data else []
        default_modem = (
            self._runtime.selected_sms_modem
            or (str(modems[0].get("id") or modems[0].get("modem_id") or "") if modems else "")
            or None
        )

        by_modem: dict[str | None, list[str]] = {}
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            mid = msg.get("id") if msg.get("id") is not None else msg.get("index")
            if mid is None or str(mid).strip() == "":
                continue
            modem_id = str(msg.get("modem_id") or msg.get("modem") or "").strip() or default_modem
            by_modem.setdefault(modem_id, []).append(str(mid).strip())

        for modem_id, ids in by_modem.items():
            await self._runtime.client.delete_sms(ids, modem_id=modem_id)

        await self._runtime.slow.async_request_refresh()


class RutOSRebootModemButton(ButtonEntity):
    """Reboot the cellular modem without rebooting the router."""

    _attr_has_entity_name = True
    _attr_device_class = ButtonDeviceClass.RESTART
    _attr_icon = "mdi:antenna"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Reboot Modem"
        self._attr_unique_id = f"{prefix}_button_cellular_reboot_modem"

    async def async_press(self) -> None:
        modems = self._runtime.medium.data.get("modems", []) if self._runtime.medium.data else []
        modem_id = (
            self._runtime.selected_sms_modem
            or (str(modems[0].get("id") or modems[0].get("modem_id") or "") if modems else "")
        )
        if not modem_id:
            raise HomeAssistantError("No cellular modem found to reboot.")
        await self._runtime.client.reboot_modem(modem_id)
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSClearDataLimitButton(ButtonEntity):
    """Reset the RutOS mobile data limit usage counter for a specific SIM/interface."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:database-refresh-outline"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        limit_id: str,
        iface_id: str,
        label: str,
    ) -> None:
        self._runtime = runtime
        self._limit_id = limit_id
        self._iface_id = iface_id
        self._attr_device_info = dev_info
        self._attr_name = f"Cellular Data Limit Reset {label}"
        self._attr_unique_id = f"{prefix}_button_cellular_datalimit_{limit_id}_reset"

    async def async_press(self) -> None:
        await self._runtime.client.clear_data_limit(
            iface_id=self._iface_id, limit_id=self._limit_id
        )
        await self._runtime.medium.async_request_refresh()


class RutOSWireGuardReconnectButton(ButtonEntity):
    """Restart a WireGuard VPN tunnel (disables then re-enables)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:vpn"

    def __init__(
        self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str, wg_id: str
    ) -> None:
        self._runtime = runtime
        self._wg_id = wg_id
        self._attr_device_info = dev_info
        self._attr_name = f"WireGuard {wg_id} Reconnect"
        self._attr_unique_id = f"{prefix}_button_wireguard_{wg_id}_reconnect"

    async def async_press(self) -> None:
        await self._runtime.client.set_wireguard_enabled(self._wg_id, False)
        await asyncio.sleep(2.0)
        await self._runtime.client.set_wireguard_enabled(self._wg_id, True)
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSVpnReconnectButton(ButtonEntity):
    """Restart an OpenVPN, Tailscale, IPsec, SSTP, or ZeroTier instance."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:vpn"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        family: str,
        instance_id: str,
        label: str,
    ) -> None:
        self._runtime = runtime
        self._family = family
        self._instance_id = instance_id
        self._attr_device_info = dev_info
        self._attr_name = f"{label} Reconnect"
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", instance_id)
        self._attr_unique_id = f"{prefix}_button_{family}_{clean_id}_reconnect"

    def _get_cfg(self) -> dict[str, Any]:
        med = self._runtime.medium.data or {}
        for cfg in (med.get("vpn_configs") or {}).get(self._family) or []:
            if isinstance(cfg, dict) and str(cfg.get("id") or "") == self._instance_id:
                return cfg
        return {}

    async def async_press(self) -> None:
        cfg = self._get_cfg()
        await self._runtime.client.set_vpn_enabled(self._family, self._instance_id, False, cfg)
        await asyncio.sleep(2.0)
        await self._runtime.client.set_vpn_enabled(self._family, self._instance_id, True, cfg)
        self._runtime.trigger_fast_boost(include_medium=True)
