"""Notify platform for sending SMS to configured recipients via RutOS modem."""

from __future__ import annotations

import re

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_SMS_RECIPIENTS, DEFAULT_SMS_RECIPIENTS, DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import build_device_info, get_device_prefix


def parse_sms_recipients(entry: ConfigEntry) -> list[tuple[str, str]]:
    """Parse 'Name: +15551234567' pairs separated by newlines, commas, or semicolons."""
    raw = str(entry.options.get(CONF_SMS_RECIPIENTS, DEFAULT_SMS_RECIPIENTS) or "")
    results: list[tuple[str, str]] = []
    seen_slugs: set[str] = set()
    for part in raw.replace("\n", ",").replace(";", ",").split(","):
        item = part.strip()
        if not item:
            continue
        if ":" in item:
            name_raw, phone_raw = item.split(":", 1)
            name = name_raw.strip()
            phone = phone_raw.strip()
        else:
            phone = item
            name = item
        if not phone:
            continue
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "recipient"
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        results.append((name, phone))
    return results


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create one SMS Notify entity per configured recipient on cellular routers."""
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    modems = runtime.medium.data.get("modems", []) if runtime.medium.data else []
    if not modems:
        return

    recipients = parse_sms_recipients(entry)
    if not recipients:
        return

    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)
    entities = [
        RutOSSmsNotifyEntity(runtime, dev_info, prefix, name, phone)
        for name, phone in recipients
    ]
    async_add_entities(entities)


class RutOSSmsNotifyEntity(NotifyEntity):
    """Standard Home Assistant notify entity sending SMS through the router modem."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:message-arrow-right-outline"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        recipient_name: str,
        phone_number: str,
    ) -> None:
        self._runtime = runtime
        self._phone_number = phone_number
        slug = re.sub(r"[^a-z0-9]+", "_", recipient_name.lower()).strip("_") or "recipient"
        self._attr_device_info = dev_info
        self._attr_name = f"SMS Notify {recipient_name}"
        self._attr_unique_id = f"{prefix}_notify_sms_{slug}"

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        text = f"{title}: {message}" if title else message
        modems = self._runtime.medium.data.get("modems", []) if self._runtime.medium.data else []
        modem_id = (
            self._runtime.selected_sms_modem
            or (str(modems[0].get("id") or modems[0].get("modem_id") or "") if modems else "")
            or None
        )
        await self._runtime.client.send_sms(self._phone_number, text, modem_id)
