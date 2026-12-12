"""Switch platform for RutOS WAN, Wi-Fi APs, Roaming, and WireGuard tunnels."""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import (
    build_device_info,
    detect_failover_interfaces,
    detect_vpn_instances,
    detect_wan_interfaces,
    get_device_prefix,
    has_gps_support,
    resolve_live_iface_id,
    resolve_sim_label,
)


class _OptimisticSwitchMixin:
    """Prevents switches from snapping back while RutOS applies UCI changes."""

    _attr_has_entity_name = True
    _optimistic_state: bool | None = None
    _optimistic_until: float = 0.0

    def _set_optimistic(self, state: bool, hold_seconds: float = 12.0) -> None:
        self._optimistic_state = state
        self._optimistic_until = time.monotonic() + hold_seconds
        self.async_write_ha_state()

    def _resolve_state(self, real_state: bool) -> bool:
        if self._optimistic_state is not None:
            if real_state == self._optimistic_state or time.monotonic() >= self._optimistic_until:
                self._optimistic_state = None
                return real_state
            return self._optimistic_state
        return real_state

    def _schedule_delayed_refresh(self, coordinator, delay: float = 3.5) -> None:
        async def _refresh() -> None:
            await asyncio.sleep(delay)
            await coordinator.async_request_refresh()

        if hasattr(self, "hass") and self.hass:
            self.hass.async_create_task(_refresh())


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)
    entities: list[SwitchEntity] = []

    med = runtime.medium.data or {}
    fast = runtime.fast.data or {}

    # 1. WAN Interfaces (named by their RutOS WebUI interface name or Wi-Fi band)
    for wan in detect_wan_interfaces(runtime):
        iface_id = wan["id"]
        label = wan["label"]
        entities.append(
            RutOSWanSwitch(
                runtime,
                dev_info,
                prefix,
                iface_id,
                label,
                wan.get("wifi_band"),
                wan.get("uid_slug"),
            )
        )

    # 1b. Multi-WAN Failover (mwan3) interface enable/disable switches sorted by RutOS priority
    for fo in detect_failover_interfaces(runtime):
        entities.append(
            RutOSFailoverSwitch(
                runtime,
                dev_info,
                prefix,
                fo["id"],
                fo["label"],
                fo["priority"],
                fo["metric"],
                fo["network_type"],
                fo.get("wifi_band"),
                fo.get("uid_slug"),
            )
        )

    # 2. SIM Roaming Switches (configured per SIM card via /api/sim_cards/config)
    sim_cfgs = med.get("sim_cards_config", [])
    added_sim_switches: set[str] = set()

    def _sim_sort_key(item: dict[str, Any]) -> tuple[str, int]:
        pos_raw = item.get("position") or item.get("slot") or 0
        try:
            pos_int = int(pos_raw)
        except (ValueError, TypeError):
            pos_int = 0
        return (str(item.get("modem") or ""), pos_int)

    for sim in sorted(sim_cfgs, key=_sim_sort_key):
        sim_id = str(sim.get("id") or "")
        if not sim_id or sim_id in added_sim_switches or sim.get("deny_roaming") is None:
            continue
        added_sim_switches.add(sim_id)

        sim_label = resolve_sim_label(runtime, sim)
        entities.append(RutOSDenyRoamingSwitch(runtime, dev_info, prefix, sim_id, sim_label))

    # 3. Wireless APs (individual per-interface switches with clean readable names showing band)
    wifi_cfgs = med.get("wifi_config", [])
    wifi_devs = {
        str(d.get("id") or d.get("name")): d
        for d in (fast.get("wifi_devices", []) + med.get("wifi_devices_config", []))
    }

    for wcfg in wifi_cfgs:
        if str(wcfg.get("mode", "ap")).lower() != "ap":
            continue
        wifi_id = str(wcfg.get("id") or "")
        if not wifi_id:
            continue
        ssid = str(wcfg.get("ssid") or wifi_id).strip()
        raw_dev = wcfg.get("device")
        radio = str(raw_dev[0] if isinstance(raw_dev, list) and raw_dev else (raw_dev or ""))
        band_info = wifi_devs.get(radio, {})
        freq = (
            "5 GHz"
            if "5" in str(band_info.get("band") or radio) or radio == "radio1"
            else "2.4 GHz"
        )
        entities.append(RutOSWifiApSwitch(runtime, dev_info, prefix, wifi_id, ssid, freq))

    # 4. WireGuard & Other VPN Tunnels (OpenVPN, Tailscale, IPsec, SSTP, ZeroTier)
    for wg in med.get("wg_config", []):
        wg_id = str(wg.get("id") or wg.get("name") or "")
        if wg_id:
            entities.append(RutOSWireGuardSwitch(runtime, dev_info, prefix, wg_id))

    for vpn in detect_vpn_instances(runtime):
        entities.append(
            RutOSVpnSwitch(
                runtime,
                dev_info,
                prefix,
                vpn["family"],
                vpn["id"],
                vpn["label"],
                vpn["enable_key"],
            )
        )

    # 5. GPS Switches (only on routers with GPS support)
    if med.get("gps_config"):
        entities.append(RutOSGpsEnabledSwitch(runtime, dev_info, prefix))
    if has_gps_support(runtime):
        entities.append(RutOSGpsAutoHomeSwitch(runtime, dev_info, prefix))

    # 6. Firewall Port Forwards
    for pf in med.get("port_forwards", []) or []:
        if not isinstance(pf, dict) or not pf.get("id"):
            continue
        pf_id = str(pf["id"])
        pf_name = str(pf.get("name") or pf.get("src_dport") or pf_id).strip()
        entities.append(RutOSPortForwardSwitch(runtime, dev_info, prefix, pf_id, pf_name))

    # 7. Firewall Traffic Rules (built-in OpenWrt Allow-* rules disabled by default to avoid clutter)
    for tr in med.get("traffic_rules", []) or []:
        if not isinstance(tr, dict) or not tr.get("id"):
            continue
        tr_id = str(tr["id"])
        tr_name = str(tr.get("name") or tr_id).strip()
        is_system_rule = tr_name.startswith("Allow-")
        entities.append(
            RutOSTrafficRuleSwitch(
                runtime,
                dev_info,
                prefix,
                tr_id,
                tr_name,
                enabled_default=not is_system_rule,
            )
        )

    async_add_entities(entities)


class RutOSWanSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable a WAN or mobile SIM interface."""

    _attr_icon = "mdi:wan"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        iface_id: str,
        label: str,
        wifi_band: str | None = None,
        uid_slug: str | None = None,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._iface_id = iface_id
        self._wifi_band = wifi_band
        self._attr_device_info = dev_info
        self._attr_name = f"WAN {label}"
        self._attr_unique_id = f"{prefix}_switch_wan_{uid_slug or iface_id}"

    def _live_id(self) -> str | None:
        return resolve_live_iface_id(self._runtime, self._iface_id, self._wifi_band)

    def _get_cfg(self) -> dict[str, Any]:
        live_id = self._live_id()
        if not live_id:
            return {}
        for cfg in self.coordinator.data.get("interfaces_config", []):
            if str(cfg.get("id") or cfg.get("name")) == live_id:
                return cfg
        return {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        if not cfg:
            return self._resolve_state(False)
        if "enabled" in cfg:
            real = str(cfg.get("enabled", "1")) == "1"
        elif "disabled" in cfg:
            real = str(cfg.get("disabled", "0")) != "1"
        else:
            real = str(cfg.get("enabled", "1")) == "1"
        return self._resolve_state(real)

    async def async_turn_on(self, **kwargs: Any) -> None:
        live_id = self._live_id()
        if not live_id:
            raise HomeAssistantError(f"{self._attr_name} is not currently configured on the router.")
        self._set_optimistic(True)
        cfg = self._get_cfg()
        await self._runtime.client.set_interface_enabled(live_id, True, cfg)
        self._runtime.trigger_fast_boost(include_medium=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        live_id = self._live_id()
        if not live_id:
            raise HomeAssistantError(f"{self._attr_name} is not currently configured on the router.")
        self._set_optimistic(False)
        cfg = self._get_cfg()
        await self._runtime.client.set_interface_enabled(live_id, False, cfg)
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSFailoverSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable a WAN interface inside Multi-WAN Failover (mwan3)."""

    _attr_icon = "mdi:swap-horizontal-circle-outline"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        iface_id: str,
        label: str,
        priority: int,
        metric: int | None,
        network_type: str,
        wifi_band: str | None = None,
        uid_slug: str | None = None,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._iface_id = iface_id
        self._wifi_band = wifi_band
        self._priority = priority
        self._metric = metric
        self._network_type = network_type
        self._attr_device_info = dev_info
        self._attr_name = f"Failover {priority} - {label}"
        self._attr_unique_id = f"{prefix}_switch_failover_{uid_slug or iface_id}"

    def _live_id(self) -> str | None:
        return resolve_live_iface_id(self._runtime, self._iface_id, self._wifi_band)

    def _get_cfg(self) -> dict[str, Any]:
        live_id = self._live_id()
        if not live_id:
            return {}
        for cfg in self.coordinator.data.get("failover_interfaces", []) or []:
            if isinstance(cfg, dict) and str(cfg.get("id") or "") == live_id:
                return cfg
        return {}

    @property
    def is_on(self) -> bool:
        live_id = self._live_id()
        if not live_id:
            return self._resolve_state(False)
        cfg = self._get_cfg()
        if cfg:
            raw = cfg.get("enabled") if "enabled" in cfg else cfg.get("enable")
            if raw is not None:
                real = raw is True or str(raw).strip().lower() in ("1", "true", "yes", "on")
                return self._resolve_state(real)
        # Fallback to live failover_status if config entry isn't present
        fo_status = (self._runtime.fast.data or {}).get("failover_status", {})
        if isinstance(fo_status, dict) and isinstance(fo_status.get(live_id), dict):
            raw_st = fo_status[live_id].get("enabled")
            if raw_st is not None:
                real = raw_st is True or str(raw_st).strip().lower() in ("1", "true", "yes", "on")
                return self._resolve_state(real)
        return self._resolve_state(False)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        live_id = self._live_id()
        live_priority = self._priority
        live_metric = self._metric
        if live_id:
            for fo in detect_failover_interfaces(self._runtime):
                if fo["id"] == live_id:
                    live_priority = fo["priority"]
                    live_metric = fo["metric"]
                    break
        attrs: dict[str, Any] = {
            "priority": live_priority,
            "interface": live_id or self._iface_id,
        }
        if self._wifi_band:
            attrs["band"] = self._wifi_band
        if live_metric is not None:
            attrs["metric"] = live_metric
        if self._network_type:
            attrs["network_type"] = self._network_type
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        live_id = self._live_id()
        if not live_id:
            raise HomeAssistantError(f"{self._attr_name} is not currently configured on the router.")
        self._set_optimistic(True)
        cfg = self._get_cfg()
        await self._runtime.client.set_failover_interface_enabled(live_id, True, cfg)
        self._runtime.trigger_fast_boost(include_medium=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        live_id = self._live_id()
        if not live_id:
            raise HomeAssistantError(f"{self._attr_name} is not currently configured on the router.")
        self._set_optimistic(False)
        cfg = self._get_cfg()
        await self._runtime.client.set_failover_interface_enabled(live_id, False, cfg)
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSDenyRoamingSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Deny Data Roaming switch per SIM card (matches RutOS Web UI 'Deny data roaming')."""

    _attr_icon = "mdi:earth-off"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        sim_id: str,
        label: str,
        fallback_iface: str | None = None,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._sim_id = sim_id
        self._label = label
        self._fallback_iface = fallback_iface
        self._attr_device_info = dev_info
        self._attr_name = f"Cellular Deny Roaming {label}"
        self._attr_unique_id = f"{prefix}_switch_cellular_deny_roaming_{sim_id}"

    def _get_cfg(self) -> dict[str, Any]:
        med = self.coordinator.data or {}
        for c in med.get("sim_cards_config", []):
            if str(c.get("id")) == self._sim_id:
                return c
        if self._fallback_iface:
            for c in med.get("interfaces_config", []):
                if str(c.get("id")) == self._fallback_iface:
                    return c
        return {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        if not cfg:
            return self._resolve_state(False)
        deny = cfg.get("deny_roaming")
        real = str(deny).strip().lower() in ("1", "true", "yes", "on") if deny is not None else False
        return self._resolve_state(real)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"sim_id": self._sim_id}

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True)
        cfg = self._get_cfg()
        await self._runtime.client.set_sim_deny_roaming(self._sim_id, True, cfg)
        self._schedule_delayed_refresh(self.coordinator)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False)
        cfg = self._get_cfg()
        await self._runtime.client.set_sim_deny_roaming(self._sim_id, False, cfg)
        self._schedule_delayed_refresh(self.coordinator)


class RutOSWifiApSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable an individual Wi-Fi AP interface."""

    _attr_icon = "mdi:wifi"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        wifi_id: str,
        ssid: str,
        band: str,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._wifi_id = wifi_id
        self._ssid = ssid
        self._band = band
        self._attr_device_info = dev_info
        self._attr_name = f"Wi-Fi AP {ssid} ({band})" if band else f"Wi-Fi AP {ssid}"
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", wifi_id)
        self._attr_unique_id = f"{prefix}_switch_wifi_ap_{clean_id}"

    def _get_cfg(self) -> dict[str, Any]:
        for c in self.coordinator.data.get("wifi_config", []):
            if str(c.get("id")) == self._wifi_id:
                return c
        return {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        if not cfg:
            return self._resolve_state(False)
        if cfg.get("enabled") is not None:
            real = str(cfg.get("enabled")).strip().lower() in ("1", "true", "yes", "on")
        else:
            real = str(cfg.get("disabled", "0")).strip().lower() not in ("1", "true", "yes", "on")
        return self._resolve_state(real)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"ssid": self._ssid, "band": self._band, "interface": self._wifi_id}

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True)
        cfg = self._get_cfg()
        await self._runtime.client.set_wireless_ap_enabled(self._wifi_id, True, cfg)
        self._schedule_delayed_refresh(self.coordinator)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False)
        cfg = self._get_cfg()
        await self._runtime.client.set_wireless_ap_enabled(self._wifi_id, False, cfg)
        self._schedule_delayed_refresh(self.coordinator)


class RutOSWireGuardSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable a WireGuard VPN tunnel."""

    _attr_icon = "mdi:vpn"

    def __init__(
        self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str, wg_id: str
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._wg_id = wg_id
        self._attr_device_info = dev_info
        self._attr_name = f"WireGuard {wg_id}"
        self._attr_unique_id = f"{prefix}_switch_wireguard_{wg_id}"

    @property
    def is_on(self) -> bool:
        real = False
        for cfg in self.coordinator.data.get("wg_config", []):
            if str(cfg.get("id") or cfg.get("name")) == self._wg_id:
                real = str(cfg.get("enabled", "0")) == "1"
                break
        return self._resolve_state(real)

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True)
        await self._runtime.client.set_wireguard_enabled(self._wg_id, True)
        self._schedule_delayed_refresh(self.coordinator)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False)
        await self._runtime.client.set_wireguard_enabled(self._wg_id, False)
        self._schedule_delayed_refresh(self.coordinator)


class RutOSVpnSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable an OpenVPN, Tailscale, IPsec, SSTP, or ZeroTier VPN instance."""

    _attr_icon = "mdi:vpn"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        family: str,
        instance_id: str,
        label: str,
        enable_key: str,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._family = family
        self._instance_id = instance_id
        self._enable_key = enable_key
        self._attr_device_info = dev_info
        self._attr_name = label
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", instance_id)
        self._attr_unique_id = f"{prefix}_switch_{family}_{clean_id}"

    def _get_cfg(self) -> dict[str, Any]:
        cfgs = ((self.coordinator.data or {}).get("vpn_configs") or {}).get(self._family) or []
        for cfg in cfgs:
            if isinstance(cfg, dict) and str(cfg.get("id") or "") == self._instance_id:
                return cfg
        return {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        if not cfg:
            return self._resolve_state(False)
        raw = cfg.get(self._enable_key)
        if raw is None:
            raw = cfg.get("enabled") if "enabled" in cfg else cfg.get("enable")
        real = str(raw if raw is not None else "0").strip().lower() in ("1", "true", "yes", "on")
        return self._resolve_state(real)

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True)
        await self._runtime.client.set_vpn_enabled(
            self._family, self._instance_id, True, self._get_cfg()
        )
        self._runtime.trigger_fast_boost(include_medium=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False)
        await self._runtime.client.set_vpn_enabled(
            self._family, self._instance_id, False, self._get_cfg()
        )
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSGpsEnabledSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable the router's GNSS/GPS service (Services -> GPS -> General)."""

    _attr_icon = "mdi:satellite-variant"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "GPS Enabled"
        self._attr_unique_id = f"{prefix}_switch_gps_enabled"

    def _get_cfg(self) -> dict[str, Any]:
        cfg = (self.coordinator.data or {}).get("gps_config", {})
        return cfg if isinstance(cfg, dict) else {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        real_state = False
        for key in ("enabled", "enable", "gps_enabled", "gnss_enabled"):
            if key in cfg:
                val = cfg.get(key)
                if isinstance(val, bool):
                    real_state = val
                else:
                    real_state = str(val).strip().lower() in ("1", "true", "yes", "on")
                break
        return self._resolve_state(real_state)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        cfg = self._get_cfg()
        attrs: dict[str, Any] = {}
        for k in ("dpo_enabled", "dpo", "glonass_sup", "galileo_sup", "beidou_sup"):
            if k in cfg and cfg[k] not in (None, ""):
                attrs[k] = cfg[k]
        return attrs

    def _update_cached_enabled(self, enabled: bool) -> None:
        """Keep cached gps_config in sync immediately so GPS Fix Status updates without waiting for medium poll."""
        med_data = self.coordinator.data
        if isinstance(med_data, dict) and isinstance(med_data.get("gps_config"), dict):
            cfg = dict(med_data["gps_config"])
            key = "enabled"
            for cand in ("enabled", "enable", "gps_enabled", "gnss_enabled"):
                if cand in cfg:
                    key = cand
                    break
            cfg[key] = "1" if enabled else "0"
            med_data["gps_config"] = cfg
        self._runtime.fast.async_update_listeners()

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True, hold_seconds=20.0)
        try:
            await self._runtime.client.set_gps_enabled(True, self._get_cfg())
        except Exception as err:
            self._optimistic_state = None
            self.async_write_ha_state()
            raise HomeAssistantError(f"Failed to enable GPS: {err}") from err
        self._update_cached_enabled(True)
        self._runtime.trigger_fast_boost(include_medium=True)
        self._schedule_delayed_refresh(self.coordinator, delay=3.0)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False, hold_seconds=20.0)
        try:
            await self._runtime.client.set_gps_enabled(False, self._get_cfg())
        except Exception as err:
            self._optimistic_state = None
            self.async_write_ha_state()
            raise HomeAssistantError(f"Failed to disable GPS: {err}") from err
        self._update_cached_enabled(False)
        self._runtime.trigger_fast_boost(include_medium=True)
        self._schedule_delayed_refresh(self.coordinator, delay=3.0)


class RutOSGpsAutoHomeSwitch(RestoreEntity, SwitchEntity):
    """Toggle automatic updates of Home Assistant's Home Zone from router GPS."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:home-map-marker"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "GPS Auto-Update Home Zone"
        self._attr_unique_id = f"{prefix}_switch_gps_auto_home_zone"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state == "on":
            self._runtime.gps_auto_home_zone = True
        else:
            self._runtime.gps_auto_home_zone = False

    @property
    def is_on(self) -> bool:
        return self._runtime.gps_auto_home_zone

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.hass:
            return {}
        return {
            "ha_home_latitude": self.hass.config.latitude,
            "ha_home_longitude": self.hass.config.longitude,
            "ha_home_elevation_m": self.hass.config.elevation,
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._runtime.gps_auto_home_zone = True
        self._runtime.last_home_zone_coords = None
        self._runtime.last_home_zone_elevation = None
        self.async_write_ha_state()
        await self._runtime.fast.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._runtime.gps_auto_home_zone = False
        self.async_write_ha_state()


class RutOSPortForwardSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable a RutOS firewall port forwarding rule."""

    _attr_icon = "mdi:lan-connect"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        rule_id: str,
        name: str,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._rule_id = rule_id
        self._attr_device_info = dev_info
        self._attr_name = f"Firewall Port Forward {name}"
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", rule_id)
        self._attr_unique_id = f"{prefix}_switch_firewall_port_forward_{clean_id}"

    def _get_cfg(self) -> dict[str, Any]:
        for cfg in self.coordinator.data.get("port_forwards", []) or []:
            if isinstance(cfg, dict) and str(cfg.get("id") or "") == self._rule_id:
                return cfg
        return {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        if not cfg:
            return self._resolve_state(False)
        real = str(cfg.get("enabled", "1")).strip().lower() in ("1", "true", "yes", "on")
        return self._resolve_state(real)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        cfg = self._get_cfg()
        return {
            k: cfg[k]
            for k in ("proto", "src_dport", "dest_ip", "dest_port")
            if cfg.get(k) is not None
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True)
        await self._runtime.client.set_port_forward_enabled(self._rule_id, True)
        self._schedule_delayed_refresh(self.coordinator)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False)
        await self._runtime.client.set_port_forward_enabled(self._rule_id, False)
        self._schedule_delayed_refresh(self.coordinator)


class RutOSTrafficRuleSwitch(_OptimisticSwitchMixin, CoordinatorEntity, SwitchEntity):
    """Enable/disable a RutOS firewall traffic rule."""

    _attr_icon = "mdi:shield-lock-outline"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        rule_id: str,
        name: str,
        enabled_default: bool = True,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._rule_id = rule_id
        self._attr_device_info = dev_info
        self._attr_name = f"Firewall Rule {name}"
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", rule_id)
        self._attr_unique_id = f"{prefix}_switch_firewall_rule_{clean_id}"
        self._attr_entity_registry_enabled_default = enabled_default

    def _get_cfg(self) -> dict[str, Any]:
        for cfg in self.coordinator.data.get("traffic_rules", []) or []:
            if isinstance(cfg, dict) and str(cfg.get("id") or "") == self._rule_id:
                return cfg
        return {}

    @property
    def is_on(self) -> bool:
        cfg = self._get_cfg()
        if not cfg:
            return self._resolve_state(False)
        real = str(cfg.get("enabled", "1")).strip().lower() in ("1", "true", "yes", "on")
        return self._resolve_state(real)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        cfg = self._get_cfg()
        return {
            k: cfg[k]
            for k in ("src", "dest", "proto", "dest_port", "target")
            if cfg.get(k) is not None
        }

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._set_optimistic(True)
        await self._runtime.client.set_traffic_rule_enabled(self._rule_id, True)
        self._schedule_delayed_refresh(self.coordinator)

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._set_optimistic(False)
        await self._runtime.client.set_traffic_rule_enabled(self._rule_id, False)
        self._schedule_delayed_refresh(self.coordinator)
