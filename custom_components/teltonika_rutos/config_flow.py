"""Config flow and Options flow for Teltonika RutOS Manager."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

import aiohttp
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import format_mac

try:
    from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo
    from homeassistant.helpers.service_info.ssdp import SsdpServiceInfo
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
except ImportError:
    from homeassistant.components.dhcp import DhcpServiceInfo  # type: ignore[no-redef]
    from homeassistant.components.ssdp import SsdpServiceInfo  # type: ignore[no-redef]
    from homeassistant.components.zeroconf import ZeroconfServiceInfo  # type: ignore[no-redef]

from .api import RutOSApiClient, RutOSApiError, RutOSAuthError
from .sensor import parse_coordinate, find_serial
from .const import (
    CONF_CAPTIVE_CHECK_URL,
    CONF_FAST_INTERVAL,
    CONF_FIRMWARE_CHANNEL,
    CONF_HOME_BASE_LAT,
    CONF_HOME_BASE_LON,
    CONF_MEDIUM_INTERVAL,
    CONF_SLOW_INTERVAL,
    CONF_SMS_RECIPIENTS,
    CONF_USE_SSL,
    CONF_VERIFY_SSL,
    CONF_WIFI_IGNORE_LIST,
    DEFAULT_CAPTIVE_CHECK_URL,
    DEFAULT_FAST_INTERVAL,
    DEFAULT_FIRMWARE_CHANNEL,
    DEFAULT_MEDIUM_INTERVAL,
    DEFAULT_SLOW_INTERVAL,
    DEFAULT_SMS_RECIPIENTS,
    DEFAULT_USE_SSL,
    DEFAULT_VERIFY_SSL,
    DEFAULT_WIFI_IGNORE_LIST,
    DOMAIN,
)


class RutOSConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Teltonika RutOS Manager."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize flow state for discovered routers."""
        self._discovered_host: str | None = None
        self._discovered_name: str | None = None
        self._discovered_use_ssl: bool = DEFAULT_USE_SSL
        self._discovered_mac: str | None = None

    def _host_or_mac_already_configured(self, host: str, mac: str | None = None) -> bool:
        """Return True if an existing config entry already matches this router's host or MAC."""
        host_l = host.strip().lower()
        for entry in self._async_current_entries():
            entry_host = str(entry.data.get(CONF_HOST, "")).strip().lower()
            if entry_host and entry_host == host_l:
                return True
            if mac:
                entry_mac = entry.data.get("mac")
                if entry_mac and format_mac(str(entry_mac)) == mac:
                    return True
                if entry.unique_id and entry.unique_id.lower() == mac.lower():
                    return True
        return False

    async def _async_probe_rutos(self, host: str) -> tuple[bool, bool]:
        """Verify that the discovered host responds like a RutOS 7.x REST API router."""
        session = async_get_clientsession(self.hass, verify_ssl=False)
        timeout = aiohttp.ClientTimeout(total=3.0)
        for use_ssl in (True, False):
            scheme = "https" if use_ssl else "http"
            url = f"{scheme}://{host}/api/system/device/status"
            try:
                async with session.get(url, ssl=False, timeout=timeout) as resp:
                    if resp.status not in (200, 401, 403):
                        continue
                    body = await resp.json(content_type=None)
                    if isinstance(body, dict) and any(
                        k in body for k in ("success", "errors", "data")
                    ):
                        return True, use_ssl
            except Exception:
                continue
        return False, True

    async def _async_start_discovery(
        self,
        host: str,
        name: str | None = None,
        mac: str | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Deduplicate, verify RutOS API support, and open discovery confirmation."""
        clean_host = re.sub(r"^https?://", "", (host or "").strip(), flags=re.IGNORECASE).rstrip("/")
        if not clean_host:
            return self.async_abort(reason="not_rutos_device")

        norm_mac = format_mac(mac) if mac else None
        if self._host_or_mac_already_configured(clean_host, norm_mac):
            return self.async_abort(reason="already_configured")
        self._async_abort_entries_match({CONF_HOST: clean_host})

        unique_hint = norm_mac or clean_host.lower()
        await self.async_set_unique_id(unique_hint)
        self._abort_if_unique_id_configured(updates={CONF_HOST: clean_host})

        is_rutos, use_ssl = await self._async_probe_rutos(clean_host)
        if not is_rutos:
            return self.async_abort(reason="not_rutos_device")

        clean_name = (name or "").strip() or clean_host
        display = (
            f"{clean_name} ({clean_host})"
            if clean_name.lower() != clean_host.lower()
            else clean_host
        )
        self._discovered_host = clean_host
        self._discovered_name = clean_name
        self._discovered_use_ssl = use_ssl
        self._discovered_mac = norm_mac
        self.context["title_placeholders"] = {"name": display}
        return await self.async_step_discovery_confirm()

    async def async_step_dhcp(
        self, discovery_info: DhcpServiceInfo
    ) -> config_entries.ConfigFlowResult:
        """Handle Teltonika router discovered via DHCP."""
        host = str(discovery_info.ip or "").strip()
        mac = str(discovery_info.macaddress or "").strip() or None
        hostname = str(discovery_info.hostname or "").strip() or None
        return await self._async_start_discovery(host, hostname, mac)

    async def async_step_ssdp(
        self, discovery_info: SsdpServiceInfo
    ) -> config_entries.ConfigFlowResult:
        """Handle Teltonika router discovered via SSDP/UPnP."""
        host = urlparse(str(discovery_info.ssdp_location or "")).hostname or ""
        upnp = discovery_info.upnp if isinstance(discovery_info.upnp, dict) else {}
        name = str(upnp.get("friendlyName") or upnp.get("modelName") or "").strip() or None
        return await self._async_start_discovery(host, name)

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> config_entries.ConfigFlowResult:
        """Handle Teltonika router discovered via Zeroconf/mDNS."""
        host = str(discovery_info.host or "").strip()
        raw_name = str(discovery_info.hostname or discovery_info.name or "").strip()
        clean_name = re.sub(
            r"\._https?\._tcp\.local\.?$|\.local\.?$", "", raw_name, flags=re.IGNORECASE
        ).strip()
        return await self._async_start_discovery(host, clean_name or None)

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Confirm credentials for an auto-discovered Teltonika router."""
        errors: dict[str, str] = {}
        default_host = self._discovered_host or "192.168.1.1"
        if not self._discovered_use_ssl and not default_host.lower().startswith("http://"):
            default_host = f"http://{default_host}"

        if user_input is not None:
            raw_host = user_input[CONF_HOST].strip()
            use_ssl = not raw_host.lower().startswith("http://")
            host = re.sub(r"^https?://", "", raw_host, flags=re.IGNORECASE).rstrip("/")
            user_input[CONF_HOST] = host
            user_input[CONF_USE_SSL] = use_ssl
            if self._discovered_mac:
                user_input["mac"] = self._discovered_mac

            session = async_get_clientsession(
                self.hass, verify_ssl=user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
            )
            client = RutOSApiClient(
                session=session,
                host=host,
                username=user_input[CONF_USERNAME],
                password=user_input[CONF_PASSWORD],
                use_ssl=use_ssl,
                verify_ssl=user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
            )

            try:
                await client.login()
                dev_info = await client.get_device_status()
                serial = find_serial(dev_info)
                if serial:
                    await self.async_set_unique_id(str(serial))
                    self._abort_if_unique_id_configured()
                    user_input["serial"] = str(serial)
                else:
                    await self.async_set_unique_id(host)
                    self._abort_if_unique_id_configured()

                title = (
                    dev_info.get("device_name")
                    or dev_info.get("hostname")
                    or self._discovered_name
                    or host
                )
                return self.async_create_entry(title=f"{title} ({host})", data=user_input)
            except RutOSAuthError:
                errors["base"] = "invalid_auth"
            except RutOSApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=default_host): str,
                vol.Required(CONF_USERNAME, default="admin"): str,
                vol.Required(CONF_PASSWORD): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Optional(CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL): bool,
            }
        )
        return self.async_show_form(
            step_id="discovery_confirm",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "name": self._discovered_name or default_host,
                "host": self._discovered_host or default_host,
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            raw_host = user_input[CONF_HOST].strip()
            use_ssl = not raw_host.lower().startswith("http://")
            host = re.sub(r"^https?://", "", raw_host, flags=re.IGNORECASE).rstrip("/")
            user_input[CONF_HOST] = host
            user_input[CONF_USE_SSL] = use_ssl

            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(
                self.hass, verify_ssl=user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL)
            )
            client = RutOSApiClient(
                session=session,
                host=host,
                username=user_input[CONF_USERNAME],
                password=user_input[CONF_PASSWORD],
                use_ssl=use_ssl,
                verify_ssl=user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
            )

            try:
                await client.login()
                dev_info = await client.get_device_status()
                serial = find_serial(dev_info)
                if serial:
                    await self.async_set_unique_id(str(serial))
                    self._abort_if_unique_id_configured()
                    user_input["serial"] = str(serial)

                title = dev_info.get("device_name") or dev_info.get("hostname") or host
                return self.async_create_entry(title=f"{title} ({host})", data=user_input)
            except RutOSAuthError:
                errors["base"] = "invalid_auth"
            except RutOSApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default="192.168.1.1"): str,
                vol.Required(CONF_USERNAME, default="admin"): str,
                vol.Required(CONF_PASSWORD): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Optional(CONF_VERIFY_SSL, default=DEFAULT_VERIFY_SSL): bool,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Allow updating router host, credentials, or SSL verification without losing history."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            raw_host = user_input[CONF_HOST].strip()
            use_ssl = not raw_host.lower().startswith("http://")
            host = re.sub(r"^https?://", "", raw_host, flags=re.IGNORECASE).rstrip("/")
            password = user_input.get(CONF_PASSWORD) or entry.data.get(CONF_PASSWORD, "")
            verify_ssl = bool(user_input.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))

            session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
            client = RutOSApiClient(
                session=session,
                host=host,
                username=user_input[CONF_USERNAME],
                password=password,
                use_ssl=use_ssl,
                verify_ssl=verify_ssl,
            )

            try:
                await client.login()
                dev_info = await client.get_device_status()
                serial = find_serial(dev_info) or entry.data.get("serial")
                new_data = {
                    **entry.data,
                    CONF_HOST: host,
                    CONF_USERNAME: user_input[CONF_USERNAME],
                    CONF_PASSWORD: password,
                    CONF_USE_SSL: use_ssl,
                    CONF_VERIFY_SSL: verify_ssl,
                }
                if serial:
                    new_data["serial"] = str(serial)
                title = dev_info.get("device_name") or dev_info.get("hostname") or host
                return self.async_update_reload_and_abort(
                    entry,
                    title=f"{title} ({host})",
                    data=new_data,
                )
            except RutOSAuthError:
                errors["base"] = "invalid_auth"
            except RutOSApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"

        cur_host = str(entry.data.get(CONF_HOST, "192.168.1.1"))
        if entry.data.get(CONF_USE_SSL, DEFAULT_USE_SSL) is False and not cur_host.startswith("http://"):
            cur_host = f"http://{cur_host}"

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=cur_host): str,
                vol.Required(CONF_USERNAME, default=entry.data.get(CONF_USERNAME, "admin")): str,
                vol.Optional(CONF_PASSWORD, default=""): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Optional(
                    CONF_VERIFY_SSL,
                    default=entry.data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL),
                ): bool,
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        """Handle reauthentication when router credentials expire or change."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Confirm updated username/password for an existing router."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            host = str(entry.data[CONF_HOST])
            use_ssl = bool(entry.data.get(CONF_USE_SSL, DEFAULT_USE_SSL))
            verify_ssl = bool(entry.data.get(CONF_VERIFY_SSL, DEFAULT_VERIFY_SSL))

            session = async_get_clientsession(self.hass, verify_ssl=verify_ssl)
            client = RutOSApiClient(
                session=session,
                host=host,
                username=user_input[CONF_USERNAME],
                password=user_input[CONF_PASSWORD],
                use_ssl=use_ssl,
                verify_ssl=verify_ssl,
            )
            try:
                await client.login()
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_USERNAME: user_input[CONF_USERNAME],
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )
            except RutOSAuthError:
                errors["base"] = "invalid_auth"
            except RutOSApiError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME, default=entry.data.get(CONF_USERNAME, "admin")): str,
                vol.Required(CONF_PASSWORD): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
            }
        )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=schema,
            errors=errors,
            description_placeholders={"host": str(entry.data.get(CONF_HOST, ""))},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        return RutOSOptionsFlow()


class RutOSOptionsFlow(config_entries.OptionsFlow):
    """Handle polling intervals and runtime options from the UI."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            raw_lat = str(user_input.get(CONF_HOME_BASE_LAT, "") or "").strip()
            raw_lon = str(user_input.get(CONF_HOME_BASE_LON, "") or "").strip()
            if raw_lat or raw_lon:
                lat_val = parse_coordinate(raw_lat, is_lat=True)
                lon_val = parse_coordinate(raw_lon, is_lat=False)
                if lat_val is None or lon_val is None:
                    errors["base"] = "invalid_coordinates"
                else:
                    user_input = {
                        **user_input,
                        CONF_HOME_BASE_LAT: str(lat_val),
                        CONF_HOME_BASE_LON: str(lon_val),
                    }
            if not errors:
                return self.async_create_entry(title="", data=user_input)

        opts = user_input if user_input is not None else self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_FAST_INTERVAL,
                    default=opts.get(CONF_FAST_INTERVAL, DEFAULT_FAST_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=5, max=300)),
                vol.Optional(
                    CONF_MEDIUM_INTERVAL,
                    default=opts.get(CONF_MEDIUM_INTERVAL, DEFAULT_MEDIUM_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=10, max=600)),
                vol.Optional(
                    CONF_SLOW_INTERVAL,
                    default=opts.get(CONF_SLOW_INTERVAL, DEFAULT_SLOW_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=30, max=3600)),
                vol.Optional(
                    CONF_CAPTIVE_CHECK_URL,
                    default=opts.get(CONF_CAPTIVE_CHECK_URL, DEFAULT_CAPTIVE_CHECK_URL),
                ): str,
                vol.Optional(
                    CONF_WIFI_IGNORE_LIST,
                    default=opts.get(CONF_WIFI_IGNORE_LIST, DEFAULT_WIFI_IGNORE_LIST),
                ): str,
                vol.Optional(
                    CONF_HOME_BASE_LAT,
                    default=opts.get(CONF_HOME_BASE_LAT, ""),
                ): str,
                vol.Optional(
                    CONF_HOME_BASE_LON,
                    default=opts.get(CONF_HOME_BASE_LON, ""),
                ): str,
                vol.Optional(
                    CONF_FIRMWARE_CHANNEL,
                    default=opts.get(CONF_FIRMWARE_CHANNEL, DEFAULT_FIRMWARE_CHANNEL),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=["stable", "latest"],
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(
                    CONF_SMS_RECIPIENTS,
                    default=opts.get(CONF_SMS_RECIPIENTS, DEFAULT_SMS_RECIPIENTS),
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
