"""Teltonika RutOS Manager integration setup and service registration."""

from __future__ import annotations

import logging
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import homeassistant.helpers.config_validation as cv

from .api import RutOSApiClient
from .const import (
    CONF_CAPTIVE_CHECK_URL,
    CONF_FAST_INTERVAL,
    CONF_MEDIUM_INTERVAL,
    CONF_SLOW_INTERVAL,
    CONF_USE_SSL,
    CONF_VERIFY_SSL,
    DEFAULT_CAPTIVE_CHECK_URL,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_MEDIUM_INTERVAL,
    DEFAULT_SLOW_INTERVAL,
    DEFAULT_USE_SSL,
    DEFAULT_VERIFY_SSL,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import (
    RutOSFastCoordinator,
    RutOSMediumCoordinator,
    RutOSRuntimeData,
    RutOSSlowCoordinator,
)
from .button import async_wifi_connect
from .select import async_reorder_failover
from .sensor import (
    build_device_info,
    extract_valid_gps,
    get_device_info_attr,
    has_wireless_support,
    haversine_km,
    is_gps_config_disabled,
)

_LOGGER = logging.getLogger(__name__)

SERVICE_SEND_SMS = "send_sms"
SERVICE_DELETE_SMS = "delete_sms"
SERVICE_WIFI_CONNECT = "wifi_connect"
SERVICE_SET_FAILOVER_ORDER = "set_failover_order"

SEND_SMS_SCHEMA = vol.Schema(
    {
        vol.Required("phone_number"): cv.string,
        vol.Required("message"): cv.string,
        vol.Optional("device_id"): cv.string,
        vol.Optional("host"): cv.string,
        vol.Optional("modem_id"): cv.string,
    }
)

DELETE_SMS_SCHEMA = vol.Schema(
    {
        vol.Optional("sms_id"): vol.Any(cv.string, int, [vol.Any(cv.string, int)]),
        vol.Optional("delete_all", default=False): cv.boolean,
        vol.Optional("device_id"): cv.string,
        vol.Optional("host"): cv.string,
        vol.Optional("modem_id"): cv.string,
    }
)

WIFI_CONNECT_SCHEMA = vol.Schema(
    {
        vol.Optional("ssid"): cv.string,
        vol.Optional("password"): cv.string,
        vol.Optional("device_id"): cv.string,
        vol.Optional("host"): cv.string,
    }
)

SET_FAILOVER_ORDER_SCHEMA = vol.Schema(
    {
        vol.Required("interfaces"): vol.Any(cv.string, [cv.string]),
        vol.Optional("device_id"): cv.string,
        vol.Optional("host"): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Teltonika RutOS Manager from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    opts = {**entry.data, **entry.options}

    client = RutOSApiClient(
        session=async_get_clientsession(hass),
        host=opts[CONF_HOST],
        username=opts[CONF_USERNAME],
        password=opts[CONF_PASSWORD],
        use_ssl=opts.get(CONF_USE_SSL, DEFAULT_USE_SSL),
        verify_ssl=opts.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
    )

    fast = RutOSFastCoordinator(
        hass,
        client,
        int(opts.get(CONF_FAST_INTERVAL, DEFAULT_FAST_INTERVAL)),
        entry_id=entry.entry_id,
    )
    medium = RutOSMediumCoordinator(
        hass,
        client,
        int(opts.get(CONF_MEDIUM_INTERVAL, DEFAULT_MEDIUM_INTERVAL)),
        opts.get(CONF_CAPTIVE_CHECK_URL, DEFAULT_CAPTIVE_CHECK_URL),
        entry_id=entry.entry_id,
    )
    slow = RutOSSlowCoordinator(
        hass,
        client,
        int(opts.get(CONF_SLOW_INTERVAL, DEFAULT_SLOW_INTERVAL)),
        entry_id=entry.entry_id,
    )

    await slow.async_config_entry_first_refresh()
    await fast.async_config_entry_first_refresh()
    await medium.async_config_entry_first_refresh()

    runtime = RutOSRuntimeData(client, fast, medium, slow)
    hass.data[DOMAIN][entry.entry_id] = runtime
    entry.runtime_data = runtime

    # Ensure Device Registry card is populated with Model, FW, S/N, and all MACs
    dev_info = build_device_info(entry, runtime)
    dev_reg = dr.async_get(hass)
    dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers=get_device_info_attr(dev_info, "identifiers"),
        connections=get_device_info_attr(dev_info, "connections", set()),
        manufacturer=get_device_info_attr(dev_info, "manufacturer"),
        model=get_device_info_attr(dev_info, "model"),
        name=get_device_info_attr(dev_info, "name"),
        sw_version=get_device_info_attr(dev_info, "sw_version"),
        hw_version=get_device_info_attr(dev_info, "hw_version"),
        serial_number=get_device_info_attr(dev_info, "serial_number"),
        configuration_url=get_device_info_attr(dev_info, "configuration_url"),
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Enable smart endpoint-skipping now that all entities are registered in HA
    fast.filtering_enabled = True
    medium.filtering_enabled = True
    slow.filtering_enabled = True

    # Auto-update HA Home Zone (lat, lon, and elevation) from GPS when enabled
    def _on_fast_update() -> None:
        if not runtime.gps_auto_home_zone:
            return
        if is_gps_config_disabled((medium.data or {}).get("gps_config")):
            return
        gps = (fast.data or {}).get("gps", {})
        valid = extract_valid_gps(gps)
        if not valid:
            return
        lat, lon = valid["latitude"], valid["longitude"]
        alt = valid.get("altitude")
        elev: int | None = None
        if alt is not None and -500 <= alt <= 9000:
            elev = int(round(alt / 10.0) * 10)

        prev = runtime.last_home_zone_coords
        moved = prev is None or haversine_km(prev[0], prev[1], lat, lon) >= 0.1
        elev_changed = (
            elev is not None
            and (
                runtime.last_home_zone_elevation is None
                or abs(elev - runtime.last_home_zone_elevation) >= 20
                or abs(elev - int(hass.config.elevation or 0)) >= 20
            )
        )
        if not moved and not elev_changed:
            return

        runtime.last_home_zone_coords = (lat, lon)
        loc_data: dict[str, float | int] = {
            "latitude": round(lat, 6),
            "longitude": round(lon, 6),
        }
        if elev is not None:
            loc_data["elevation"] = elev
            runtime.last_home_zone_elevation = elev

        async def _apply_location() -> None:
            try:
                await hass.services.async_call(
                    "homeassistant", "set_location", loc_data, blocking=True
                )
                _LOGGER.info(
                    "Updated Home Assistant Home Zone from GPS (%s): %s (HA elevation now %s m)",
                    client.host,
                    loc_data,
                    hass.config.elevation,
                )
            except Exception as err:
                _LOGGER.warning("Failed to update Home Assistant location from GPS: %s", err)

        hass.async_create_task(_apply_location())

    entry.async_on_unload(fast.async_add_listener(_on_fast_update))

    if not hass.services.has_service(DOMAIN, SERVICE_SEND_SMS):
        async def _handle_send_sms(call: ServiceCall) -> None:
            target_device_id = call.data.get("device_id")
            target_host = call.data.get("host")
            phone = call.data["phone_number"]
            text = call.data["message"]
            explicit_modem = call.data.get("modem_id")

            target_entry_id: str | None = None
            if target_device_id:
                d_reg = dr.async_get(hass)
                device_entry = d_reg.async_get(target_device_id)
                if device_entry and device_entry.config_entries:
                    target_entry_id = next(iter(device_entry.config_entries))

            runtimes: list[RutOSRuntimeData] = []
            if target_entry_id and target_entry_id in hass.data.get(DOMAIN, {}):
                rt = hass.data[DOMAIN][target_entry_id]
                if isinstance(rt, RutOSRuntimeData):
                    runtimes.append(rt)
            else:
                for rt in hass.data.get(DOMAIN, {}).values():
                    if isinstance(rt, RutOSRuntimeData):
                        if target_host and rt.client.host != target_host:
                            continue
                        runtimes.append(rt)

            for rt in runtimes:
                modems = rt.medium.data.get("modems", []) if rt.medium.data else []
                if not modems and not target_host and not target_device_id:
                    continue
                modem_id = explicit_modem or rt.selected_sms_modem
                if not modem_id and modems:
                    modem_id = str(modems[0].get("id") or modems[0].get("modem_id") or "")
                await rt.client.send_sms(phone, text, modem_id or None)
                _LOGGER.info("SMS sent to %s via %s (modem: %s)", phone, rt.client.host, modem_id)
                return

            _LOGGER.warning("No RutOS router found to send SMS to %s", phone)

        hass.services.async_register(
            DOMAIN, SERVICE_SEND_SMS, _handle_send_sms, schema=SEND_SMS_SCHEMA
        )

    if not hass.services.has_service(DOMAIN, SERVICE_DELETE_SMS):
        async def _handle_delete_sms(call: ServiceCall) -> None:
            target_device_id = call.data.get("device_id")
            target_host = call.data.get("host")
            explicit_modem = call.data.get("modem_id")
            delete_all = bool(call.data.get("delete_all", False))
            raw_sms_id = call.data.get("sms_id")

            sms_ids: list[str] = []
            if isinstance(raw_sms_id, list):
                sms_ids = [str(x).strip() for x in raw_sms_id if str(x).strip()]
            elif raw_sms_id is not None:
                sms_ids = [
                    part.strip()
                    for part in str(raw_sms_id).replace(";", ",").split(",")
                    if part.strip()
                ]

            if not delete_all and not sms_ids:
                _LOGGER.warning("delete_sms called without sms_id or delete_all=true")
                return

            target_entry_id: str | None = None
            if target_device_id:
                d_reg = dr.async_get(hass)
                device_entry = d_reg.async_get(target_device_id)
                if device_entry and device_entry.config_entries:
                    target_entry_id = next(iter(device_entry.config_entries))

            runtimes: list[RutOSRuntimeData] = []
            if target_entry_id and target_entry_id in hass.data.get(DOMAIN, {}):
                rt = hass.data[DOMAIN][target_entry_id]
                if isinstance(rt, RutOSRuntimeData):
                    runtimes.append(rt)
            else:
                for rt in hass.data.get(DOMAIN, {}).values():
                    if isinstance(rt, RutOSRuntimeData):
                        if target_host and rt.client.host != target_host:
                            continue
                        runtimes.append(rt)

            for rt in runtimes:
                modems = rt.medium.data.get("modems", []) if rt.medium.data else []
                if not modems and not target_host and not target_device_id:
                    continue
                default_modem = (
                    explicit_modem
                    or rt.selected_sms_modem
                    or (str(modems[0].get("id") or modems[0].get("modem_id") or "") if modems else "")
                    or None
                )
                if delete_all:
                    messages = await rt.client.get_messages()
                    by_modem: dict[str | None, list[str]] = {}
                    for msg in messages:
                        if not isinstance(msg, dict):
                            continue
                        mid = msg.get("id") if msg.get("id") is not None else msg.get("index")
                        if mid is None or str(mid).strip() == "":
                            continue
                        m_id = str(msg.get("modem_id") or msg.get("modem") or "").strip() or default_modem
                        by_modem.setdefault(m_id, []).append(str(mid).strip())
                    for m_id, ids in by_modem.items():
                        await rt.client.delete_sms(ids, modem_id=m_id)
                else:
                    await rt.client.delete_sms(sms_ids, modem_id=default_modem)

                await rt.slow.async_request_refresh()
                _LOGGER.info("SMS deleted on %s (delete_all=%s, ids=%s)", rt.client.host, delete_all, sms_ids)
                return

            _LOGGER.warning("No RutOS router found to delete SMS")

        hass.services.async_register(
            DOMAIN, SERVICE_DELETE_SMS, _handle_delete_sms, schema=DELETE_SMS_SCHEMA
        )

    if not hass.services.has_service(DOMAIN, SERVICE_WIFI_CONNECT):
        async def _handle_wifi_connect(call: ServiceCall) -> None:
            target_device_id = call.data.get("device_id")
            target_host = call.data.get("host")
            ssid = call.data.get("ssid")
            password = call.data.get("password")

            target_entry_id: str | None = None
            if target_device_id:
                d_reg = dr.async_get(hass)
                device_entry = d_reg.async_get(target_device_id)
                if device_entry and device_entry.config_entries:
                    target_entry_id = next(iter(device_entry.config_entries))

            runtimes: list[RutOSRuntimeData] = []
            if target_entry_id and target_entry_id in hass.data.get(DOMAIN, {}):
                rt = hass.data[DOMAIN][target_entry_id]
                if isinstance(rt, RutOSRuntimeData):
                    runtimes.append(rt)
            else:
                for rt in hass.data.get(DOMAIN, {}).values():
                    if isinstance(rt, RutOSRuntimeData):
                        if target_host and rt.client.host != target_host:
                            continue
                        runtimes.append(rt)

            for rt in runtimes:
                if not has_wireless_support(rt) and not target_host and not target_device_id:
                    continue
                await async_wifi_connect(rt, ssid=ssid, password=password)
                _LOGGER.info(
                    "Wi-Fi client connect triggered on %s (ssid=%s)",
                    rt.client.host,
                    ssid or rt.selected_ssid,
                )
                return

            _LOGGER.warning("No RutOS router found for wifi_connect")

        hass.services.async_register(
            DOMAIN, SERVICE_WIFI_CONNECT, _handle_wifi_connect, schema=WIFI_CONNECT_SCHEMA
        )

    if not hass.services.has_service(DOMAIN, SERVICE_SET_FAILOVER_ORDER):
        async def _handle_set_failover_order(call: ServiceCall) -> None:
            target_device_id = call.data.get("device_id")
            target_host = call.data.get("host")
            raw_ifaces = call.data["interfaces"]
            if isinstance(raw_ifaces, str):
                ifaces = [
                    p.strip() for p in raw_ifaces.replace(";", ",").split(",") if p.strip()
                ]
            else:
                ifaces = [str(p).strip() for p in raw_ifaces if str(p).strip()]

            target_entry_id: str | None = None
            if target_device_id:
                d_reg = dr.async_get(hass)
                device_entry = d_reg.async_get(target_device_id)
                if device_entry and device_entry.config_entries:
                    target_entry_id = next(iter(device_entry.config_entries))

            runtimes: list[RutOSRuntimeData] = []
            if target_entry_id and target_entry_id in hass.data.get(DOMAIN, {}):
                rt = hass.data[DOMAIN][target_entry_id]
                if isinstance(rt, RutOSRuntimeData):
                    runtimes.append(rt)
            else:
                for rt in hass.data.get(DOMAIN, {}).values():
                    if isinstance(rt, RutOSRuntimeData):
                        if target_host and rt.client.host != target_host:
                            continue
                        runtimes.append(rt)

            for rt in runtimes:
                fo_members = rt.medium.data.get("failover_members", []) if rt.medium.data else []
                if not fo_members and not target_host and not target_device_id:
                    continue
                await async_reorder_failover(rt, ifaces)
                _LOGGER.info("Failover order updated on %s: %s", rt.client.host, ifaces)
                return

            _LOGGER.warning("No RutOS router found for set_failover_order")

        hass.services.async_register(
            DOMAIN,
            SERVICE_SET_FAILOVER_ORDER,
            _handle_set_failover_order,
            schema=SET_FAILOVER_ORDER_SCHEMA,
        )

    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        removed = hass.data[DOMAIN].pop(entry.entry_id, None)
        if isinstance(removed, RutOSRuntimeData):
            removed.cancel_boost()
        # If no more entries remain for this domain, clean up registered services
        active_runtimes = [
            v for v in hass.data.get(DOMAIN, {}).values() if isinstance(v, RutOSRuntimeData)
        ]
        if not active_runtimes:
            if hass.services.has_service(DOMAIN, SERVICE_SEND_SMS):
                hass.services.async_remove(DOMAIN, SERVICE_SEND_SMS)
            if hass.services.has_service(DOMAIN, SERVICE_DELETE_SMS):
                hass.services.async_remove(DOMAIN, SERVICE_DELETE_SMS)
            if hass.services.has_service(DOMAIN, SERVICE_WIFI_CONNECT):
                hass.services.async_remove(DOMAIN, SERVICE_WIFI_CONNECT)
            if hass.services.has_service(DOMAIN, SERVICE_SET_FAILOVER_ORDER):
                hass.services.async_remove(DOMAIN, SERVICE_SET_FAILOVER_ORDER)
    return unload_ok
