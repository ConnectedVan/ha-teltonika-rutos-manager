"""Text entity platform for Wi-Fi client password entry."""

from __future__ import annotations

from homeassistant.components.text import TextEntity, TextMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import build_device_info, get_device_prefix, has_wireless_support


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)

    if has_wireless_support(runtime):
        async_add_entities([RutOSWifiPasswordText(runtime, dev_info, prefix)])


PASSWORD_MASK = "••••••••"


class RutOSWifiPasswordText(TextEntity):
    """RAM-only masked password box for connecting to a scanned Wi-Fi network.

    The real password is held only in memory and wiped right after connecting;
    Home Assistant state and Recorder history never see or store the plaintext value.
    """

    _attr_has_entity_name = True
    _attr_mode = TextMode.PASSWORD
    _attr_icon = "mdi:form-textbox-password"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Network Password"
        self._attr_unique_id = f"{prefix}_text_wifi_password"

    async def async_added_to_hass(self) -> None:
        self._runtime.wifi_password_clear_cb = self.async_write_ha_state

    async def async_will_remove_from_hass(self) -> None:
        if self._runtime.wifi_password_clear_cb == self.async_write_ha_state:
            self._runtime.wifi_password_clear_cb = None

    @property
    def native_value(self) -> str:
        return PASSWORD_MASK if self._runtime.wifi_password else ""

    async def async_set_value(self, value: str) -> None:
        if value == PASSWORD_MASK and self._runtime.wifi_password:
            # Ignore unchanged mask re-submissions
            return
        self._runtime.wifi_password = value
        self.async_write_ha_state()
