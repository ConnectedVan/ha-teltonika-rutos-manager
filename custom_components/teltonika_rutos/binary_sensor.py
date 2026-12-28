"""Binary sensor platform for Teltonika RutOS Manager."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import (
    build_device_info,
    get_device_prefix,
    get_enabled_data_limits,
    is_wifi_client_blocked_behind_portal,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)

    entities: list[BinarySensorEntity] = [
        RutOSCaptivePortalBinarySensor(runtime, dev_info, prefix),
    ]

    if runtime.medium.data and runtime.medium.data.get("modems"):
        entities.extend(
            [
                RutOSRoamingBinarySensor(runtime, dev_info, prefix),
                RutOSMobileDataConnectedBinarySensor(runtime.medium, dev_info, prefix),
            ]
        )

    # Add Limit Reached binary sensor for every enabled SIM data limit configured in RutOS WebUI
    for dl_entry in get_enabled_data_limits(runtime):
        entities.append(
            RutOSDataLimitReachedBinarySensor(
                runtime,
                dev_info,
                prefix,
                dl_entry["id"],
                dl_entry["interface"],
                dl_entry["label"],
            )
        )

    async_add_entities(entities)


def _is_roaming_value(val: Any) -> bool:
    """Return True if value represents an active roaming registration state."""
    if val is True:
        return True
    if val is False or val is None or val == "":
        return False
    s = str(val).strip().lower()
    if s in ("5", "roaming", "roam", "national roaming", "international roaming", "true", "yes", "1"):
        return True
    if s in ("0", "false", "no", "home", "unregistered", "not roaming", "not_roaming", "none"):
        return False
    if "roaming" in s and "not" not in s and "no" not in s and "dis" not in s:
        return True
    return False


class RutOSRoamingBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Cellular roaming indicator (Off = Home network, On = Roaming)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:earth"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Roaming"
        self._attr_unique_id = f"{prefix}_binary_sensor_cellular_roaming"

    def _extract_roaming(self) -> tuple[bool, dict[str, Any]]:
        med = self.coordinator.data or {}
        modems = med.get("modems", [])
        sim_status = med.get("sim_cards_status", [])
        details: dict[str, Any] = {}

        # 1. Inspect modem status (RutOS reports "Registered, roaming" in operator_state / netstate)
        if modems:
            m = modems[0]
            op_state = m.get("operator_state") or m.get("netstate")
            details["operator"] = m.get("operator") or m.get("oper")
            details["operator_state"] = op_state
            if op_state is not None and "roaming" in str(op_state).lower():
                return True, details

            for k in ("roaming", "roam", "reg_state", "regstate", "net_reg_state", "registration"):
                if _is_roaming_value(m.get(k)):
                    return True, details

        return False, details

    @property
    def is_on(self) -> bool:
        roaming, _ = self._extract_roaming()
        return roaming

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        _, details = self._extract_roaming()
        return details


class RutOSMobileDataConnectedBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Whether the cellular modem has an active mobile data connection."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_icon = "mdi:cellphone-wireless"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Mobile Data Connected"
        self._attr_unique_id = f"{prefix}_binary_sensor_cellular_mobile_data_connected"

    @property
    def is_on(self) -> bool | None:
        modems = self.coordinator.data.get("modems", []) if self.coordinator.data else []
        if not modems:
            return None
        return str(modems[0].get("data_conn_state", "")).strip().lower() == "connected"


class RutOSCaptivePortalBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """True when upstream Wi-Fi / WAN redirects HTTP traffic or blocks internet pings behind a portal."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:web-check"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Client Captive Portal Detected"
        self._attr_unique_id = f"{prefix}_binary_sensor_wifi_client_captive_portal_detected"

    @property
    def is_on(self) -> bool:
        probe_detected = bool((self.coordinator.data or {}).get("captive_detected", False))
        if probe_detected:
            return True
        return is_wifi_client_blocked_behind_portal(self._runtime)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        med = self.coordinator.data or {}
        return {
            "probe_detected": bool(med.get("captive_detected", False)),
            "probe_reachable": bool(med.get("captive_reachable", True)),
            "wifi_wan_blocked": is_wifi_client_blocked_behind_portal(self._runtime),
        }


class RutOSDataLimitReachedBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """True when mobile SIM data consumption reaches or exceeds the configured limit."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:database-alert"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        limit_id: str,
        iface_id: str,
        label: str,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._limit_id = limit_id
        self._iface_id = iface_id
        self._attr_device_info = dev_info
        self._attr_name = f"Cellular Data Limit Reached {label}"
        self._attr_unique_id = f"{prefix}_binary_sensor_cellular_datalimit_{limit_id}_reached"

    def _entry(self) -> dict[str, Any]:
        dl = self.coordinator.data.get("data_limits") or []
        if isinstance(dl, list):
            for item in dl:
                if isinstance(item, dict):
                    item_id = str(item.get("id") or "")
                    item_iface = str(item.get("interface") or "")
                    if (item_id and item_id == self._limit_id) or (
                        item_iface and item_iface == self._iface_id
                    ):
                        return item
        return {}

    @property
    def is_on(self) -> bool:
        entry = self._entry()
        if not entry:
            return False
        try:
            used = float(entry.get("data_used") or 0)
            limit = float(entry.get("data_limit") or 0)
        except (ValueError, TypeError):
            return False
        return bool(limit > 0 and used >= limit)
