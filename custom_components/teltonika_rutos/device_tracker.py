"""Device tracker platform for RutOS GPS location (Map integration)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import build_device_info, extract_valid_gps, get_device_prefix, has_gps_support


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RutOS GPS device tracker when the router exposes GPS support."""
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    if not has_gps_support(runtime):
        return

    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)
    async_add_entities([RutOSGpsTracker(runtime.fast, dev_info, prefix)])


class RutOSGpsTracker(CoordinatorEntity, TrackerEntity):
    """Tracks the router's GPS coordinates on the Home Assistant Map."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:rv-truck"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "GPS Location"
        self._attr_unique_id = f"{prefix}_tracker_gps_location"
        self._last_valid: dict[str, Any] | None = None

    def _valid(self) -> dict[str, Any] | None:
        gps = (self.coordinator.data or {}).get("gps", {})
        fresh = extract_valid_gps(gps)
        if fresh is not None:
            self._last_valid = fresh
            return fresh
        return self._last_valid

    @property
    def source_type(self) -> SourceType:
        return SourceType.GPS

    @property
    def latitude(self) -> float | None:
        pos = self._valid()
        return pos["latitude"] if pos else None

    @property
    def longitude(self) -> float | None:
        pos = self._valid()
        return pos["longitude"] if pos else None

    @property
    def location_accuracy(self) -> int:
        pos = self._valid()
        acc = pos.get("accuracy") if pos else None
        if acc is not None:
            try:
                return max(1, int(round(float(acc))))
            except (ValueError, TypeError):
                pass
        return 10

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        pos = self._valid()
        if not pos:
            return {"fix_live": False}
        gps = (self.coordinator.data or {}).get("gps", {})
        is_live = extract_valid_gps(gps) is not None
        attrs: dict[str, Any] = {"fix_live": is_live}
        if pos.get("altitude") is not None:
            attrs["altitude_m"] = pos["altitude"]
        if pos.get("satellites") is not None:
            attrs["satellites"] = pos["satellites"]
        return attrs
