"""Constants for Teltonika RutOS Manager."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.const import Platform

DOMAIN = "teltonika_rutos"
FRONTEND_VERSION = "1.1.1"
FRONTEND_CARDS_FILENAME = "teltonika-rutos-cards.js"
FRONTEND_CARDS_URL = f"/{DOMAIN}/{FRONTEND_CARDS_FILENAME}"


@dataclass(frozen=True, slots=True)
class VpnFamily:
    """RutOS VPN protocol with REST config & status endpoints (besides WireGuard)."""

    key: str
    label: str
    config_path: str
    status_path: str
    enable_key: str


VPN_FAMILIES: tuple[VpnFamily, ...] = (
    VpnFamily("openvpn", "OpenVPN", "/openvpn/config", "/openvpn/status", "enable"),
    VpnFamily("tailscale", "Tailscale", "/tailscale/config", "/tailscale/status", "enabled"),
    VpnFamily("ipsec", "IPsec", "/ipsec/config", "/ipsec/status", "enabled"),
    VpnFamily("sstp", "SSTP", "/sstp/config", "/sstp/status", "enabled"),
    VpnFamily("zerotier", "ZeroTier", "/zerotier/config", "/zerotier/status", "enabled"),
)
VPN_FAMILY_MAP: dict[str, VpnFamily] = {f.key: f for f in VPN_FAMILIES}

CONF_USE_SSL = "use_ssl"
CONF_VERIFY_SSL = "verify_ssl"
CONF_FAST_INTERVAL = "fast_interval"
CONF_MEDIUM_INTERVAL = "medium_interval"
CONF_SLOW_INTERVAL = "slow_interval"
CONF_CAPTIVE_CHECK_URL = "captive_check_url"
CONF_WIFI_IGNORE_LIST = "wifi_ignore_list"
CONF_HOME_BASE_LAT = "home_base_lat"
CONF_HOME_BASE_LON = "home_base_lon"
CONF_FIRMWARE_CHANNEL = "firmware_channel"
CONF_SMS_RECIPIENTS = "sms_recipients"

DEFAULT_USE_SSL = True
DEFAULT_VERIFY_SSL = False
DEFAULT_FAST_INTERVAL = 15
DEFAULT_MEDIUM_INTERVAL = 60
DEFAULT_SLOW_INTERVAL = 180
DEFAULT_CAPTIVE_CHECK_URL = "http://connectivitycheck.gstatic.com/generate_204"
DEFAULT_WIFI_IGNORE_LIST = ""
DEFAULT_FIRMWARE_CHANNEL = "stable"
DEFAULT_SMS_RECIPIENTS = ""

EVENT_SMS_RECEIVED = f"{DOMAIN}_sms_received"

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.BUTTON,
    Platform.SELECT,
    Platform.TEXT,
    Platform.DEVICE_TRACKER,
    Platform.UPDATE,
    Platform.NOTIFY,
]
