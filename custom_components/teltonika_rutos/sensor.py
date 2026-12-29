"""Sensor platform for Teltonika RutOS Manager."""

from __future__ import annotations

import calendar
from datetime import UTC, datetime, timedelta
import logging
import math
import re
import time
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfDataRate,
    UnitOfInformation,
    UnitOfLength,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .api import find_serial
from .const import CONF_HOME_BASE_LAT, CONF_HOME_BASE_LON, DOMAIN, VPN_FAMILIES, VPN_FAMILY_MAP
from .coordinator import RutOSRuntimeData

_LOGGER = logging.getLogger(__name__)

MAC_REGEX = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")


def get_device_info_attr(dev_info: DeviceInfo, field: str, default: Any = None) -> Any:
    """Read a DeviceInfo field using dataclass attribute access (HA 2026+) with dict fallback."""
    if hasattr(dev_info, field):
        val = getattr(dev_info, field)
        return default if val is None else val
    return dev_info.get(field, default)


def get_device_prefix(dev_info: DeviceInfo) -> str:
    """Extract a guaranteed non-empty identifier string for unique_id creation."""
    identifiers = get_device_info_attr(dev_info, "identifiers")
    if identifiers:
        for _, ident in identifiers:
            if ident:
                return str(ident)
    return str(get_device_info_attr(dev_info, "serial_number") or "rutos_device")


def build_device_info(entry: ConfigEntry, runtime: RutOSRuntimeData) -> DeviceInfo:
    """Populate HA's native Device Info card with Model, Hostname, FW, S/N, and MACs."""
    dev = runtime.slow.data.get("device_status", {}) if runtime.slow.data else {}
    serial_val = find_serial(dev) or entry.data.get("serial")
    # For unique_id prefix, fallback safely
    prefix_ident = str(serial_val or entry.unique_id or entry.entry_id)

    mac_connections: set[tuple[str, str]] = set()
    for v in dev.values():
        if isinstance(v, str) and MAC_REGEX.match(v.strip()):
            mac_connections.add((dr.CONNECTION_NETWORK_MAC, v.strip().upper()))

    model = str(
        dev.get("device_name") or dev.get("model") or dev.get("product_name") or "RutOS Router"
    )
    hostname = dev.get("hostname")
    display_name = f"{hostname} ({model})" if hostname and str(hostname) not in model else model
    fw = dev.get("fw_version") or dev.get("version") or dev.get("firmware") or dev.get("fwver")

    return DeviceInfo(
        identifiers={(DOMAIN, prefix_ident)},
        connections=mac_connections,
        name=display_name,
        manufacturer="Teltonika",
        model=model,
        hw_version=str(dev.get("hwver") or dev.get("batch")) if (dev.get("hwver") or dev.get("batch")) else None,
        sw_version=str(fw) if fw else None,
        serial_number=str(serial_val) if serial_val else None,
        configuration_url=f"{'https' if runtime.client.use_ssl else 'http'}://{runtime.client.host}",
    )


def has_wireless_support(runtime: RutOSRuntimeData) -> bool:
    """Return True for any RutOS router with wireless radios or interfaces."""
    fast = runtime.fast.data or {}
    med = runtime.medium.data or {}
    if (
        fast.get("wifi_devices")
        or fast.get("wifi_status")
        or med.get("wifi_devices_config")
        or med.get("wifi_config")
    ):
        return True
    for iface in fast.get("interfaces_status", []) + med.get("interfaces_config", []):
        text = f"{iface.get('id', '')} {iface.get('name', '')} {iface.get('device', '')}".lower()
        if "wifi" in text or "wlan" in text:
            return True
    return False


def get_wifi_sta_band_map(runtime: RutOSRuntimeData) -> dict[str, str]:
    """Map active Wi-Fi client (STA) interface IDs & names (e.g. wan2, wifi1) to '5 GHz' / '2.4 GHz'."""
    fast = runtime.fast.data or {}
    med = runtime.medium.data or {}

    wifi_devs: dict[str, dict[str, Any]] = {}
    for d in (fast.get("wifi_devices", []) or []) + (med.get("wifi_devices_config", []) or []):
        if isinstance(d, dict):
            did = str(d.get("id") or d.get("name") or "").strip()
            if did and did not in wifi_devs:
                wifi_devs[did] = d

    # Build lookup from RutOS interface display name (e.g. "wifi1") -> underlying IDs (e.g. "wan2")
    # because /wireless/interfaces/config uses network="wifi1" while /interfaces/status uses id="wan2", name="wifi1".
    alias_to_ids: dict[str, set[str]] = {}
    for src in (
        fast.get("interfaces_status", []) or [],
        med.get("interfaces_config", []) or [],
        med.get("failover_interfaces", []) or [],
    ):
        for item in src:
            if not isinstance(item, dict):
                continue
            iid = str(item.get("id") or "").strip()
            iname = str(item.get("name") or item.get("interface") or "").strip()
            if iid:
                alias_to_ids.setdefault(iid, set()).add(iid)
                alias_to_ids.setdefault(iid.lower(), set()).add(iid)
            if iname:
                target = iid or iname
                alias_to_ids.setdefault(iname, set()).add(target)
                alias_to_ids.setdefault(iname.lower(), set()).add(target)
                if iid:
                    alias_to_ids.setdefault(iid, set()).add(iname)
                    alias_to_ids.setdefault(iid.lower(), set()).add(iname)

    # Index wireless status by config id so STA config entries can read live freq/channel
    status_by_id: dict[str, dict[str, Any]] = {}
    for ws in fast.get("wifi_status", []) or []:
        if isinstance(ws, dict) and ws.get("id"):
            status_by_id[str(ws["id"])] = ws

    band_map: dict[str, str] = {}
    for w in (med.get("wifi_config", []) or []) + (fast.get("wifi_status", []) or []):
        if not isinstance(w, dict):
            continue
        if str(w.get("mode") or "").strip().lower() not in ("sta", "client"):
            continue

        raw_net = w.get("network")
        nets = (
            [str(n).strip() for n in raw_net if str(n).strip()]
            if isinstance(raw_net, list)
            else ([str(raw_net).strip()] if raw_net else [])
        )
        if not nets:
            continue

        ws = status_by_id.get(str(w.get("id") or ""), {})
        band: str | None = None
        # 1. Explicit frequency (MHz) - RutOS uses both "freq" and "frequency"
        for freq in (w.get("freq"), w.get("frequency"), ws.get("freq"), ws.get("frequency")):
            if freq is not None:
                try:
                    fval = float(freq)
                    if fval >= 4900:
                        band = "5 GHz"
                        break
                    if fval >= 2400:
                        band = "2.4 GHz"
                        break
                except (ValueError, TypeError):
                    pass
        # 2. Explicit channel number
        if band is None:
            for ch_raw in (w.get("channel"), ws.get("channel")):
                if ch_raw is not None:
                    try:
                        ch = int(float(ch_raw))
                        if ch > 14:
                            band = "5 GHz"
                            break
                        if 1 <= ch <= 14:
                            band = "2.4 GHz"
                            break
                    except (ValueError, TypeError):
                        pass
        # 3. Explicit band field on STA interface
        if band is None:
            for b_raw in (w.get("band"), ws.get("band")):
                if b_raw:
                    bstr = str(b_raw).lower()
                    if "5" in bstr:
                        band = "5 GHz"
                        break
                    if "2" in bstr:
                        band = "2.4 GHz"
                        break
        # 4. Radio device metadata (wifi_devices / wifi_devices_config)
        if band is None:
            raw_dev = w.get("device") or ws.get("device")
            radio = str(
                raw_dev[0] if isinstance(raw_dev, list) and raw_dev else (raw_dev or "")
            ).strip()
            dev_info = wifi_devs.get(radio, {})
            dev_band = str(dev_info.get("band") or "").lower()
            dev_hw = str(dev_info.get("hwmode") or "").lower()
            if "5" in dev_band or "11a" in dev_hw:
                band = "5 GHz"
            elif "2" in dev_band or "11g" in dev_hw or "11b" in dev_hw:
                band = "2.4 GHz"
            elif dev_info.get("frequency") is not None or dev_info.get("freq") is not None:
                try:
                    fval = float(dev_info.get("frequency") or dev_info.get("freq"))
                    band = "5 GHz" if fval >= 4900 else "2.4 GHz"
                except (ValueError, TypeError):
                    pass
            elif dev_info.get("channel") is not None:
                try:
                    ch = int(float(dev_info["channel"]))
                    band = "5 GHz" if ch > 14 else "2.4 GHz"
                except (ValueError, TypeError):
                    pass
            if band is None and radio:
                band = "5 GHz" if ("5" in radio or radio == "radio1") else "2.4 GHz"

        if band:
            for net_id in nets:
                band_map.setdefault(net_id, band)
                for linked_id in alias_to_ids.get(net_id, ()) | alias_to_ids.get(net_id.lower(), ()):
                    band_map.setdefault(linked_id, band)

    return band_map


def wifi_band_slug(band: str) -> str:
    """Stable unique_id slug for a Wi-Fi client band ('5 GHz' -> 'wifi_5ghz', '2.4 GHz' -> 'wifi_2_4ghz')."""
    return "wifi_5ghz" if "5" in band else "wifi_2_4ghz"


def has_dual_band_radios(runtime: RutOSRuntimeData) -> bool:
    """Return True when the router hardware exposes both 2.4 GHz and 5 GHz radios."""
    fast = runtime.fast.data or {}
    med = runtime.medium.data or {}
    radio_ids: set[str] = set()
    bands: set[str] = set()
    for dev in (fast.get("wifi_devices", []) or []) + (med.get("wifi_devices_config", []) or []):
        if not isinstance(dev, dict):
            continue
        rid = str(dev.get("id") or dev.get("name") or "").strip().lower()
        if rid:
            radio_ids.add(rid)
        b = str(dev.get("band") or "").lower()
        if "5" in b:
            bands.add("5")
        elif "2" in b:
            bands.add("2.4")
    return len(bands) >= 2 or len(radio_ids) >= 2


def is_wifi_catcher_candidate(runtime: RutOSRuntimeData) -> bool:
    """Return True on dual-band routers acting as Wi-Fi Client catchers (even with 0 saved Wi-Fi networks)."""
    if not has_dual_band_radios(runtime):
        return False
    if get_wifi_sta_band_map(runtime):
        return True
    med = runtime.medium.data or {}
    # Dedicated non-cellular Wi-Fi catcher router with 0 saved STA networks at boot
    if med.get("modems"):
        return False
    return True


def has_esim_support(runtime: RutOSRuntimeData) -> bool:
    """Return True if the router has eSIM hardware (even when a physical SIM is currently active)."""
    med = runtime.medium.data or {}
    if med.get("esim_profiles"):
        return True
    for sim in med.get("sim_cards_config", []) or []:
        if not isinstance(sim, dict):
            continue
        sid = str(sim.get("id") or "").strip().lower()
        pos = str(sim.get("position") or sim.get("slot") or "").strip()
        stype = str(sim.get("type") or "").strip().lower()
        if (
            pos == "3"
            or "esim" in sid
            or "e1" in sid
            or stype == "esim"
            or sim.get("esim") is True
            or str(sim.get("esim") or "").strip().lower() in ("1", "true", "yes", "on")
        ):
            return True
    for cfg in med.get("interfaces_config", []) or []:
        if not isinstance(cfg, dict):
            continue
        iid = str(cfg.get("id") or "").strip().lower()
        if iid.startswith("mob") and ("esim" in iid or iid.endswith("e1") or "s3" in iid):
            return True
    for m in med.get("modems", []) or []:
        if isinstance(m, dict) and (
            m.get("esim_supported") is True
            or str(m.get("esim_supported") or "").strip().lower() in ("1", "true", "yes", "on")
        ):
            return True
    return False


def is_wifi_client_blocked_behind_portal(runtime: RutOSRuntimeData) -> bool:
    """Return True if a connected Wi-Fi client WAN has an IPv4 address yet Failover marks it offline."""
    fast = runtime.fast.data or {}
    band_map = get_wifi_sta_band_map(runtime)
    if not band_map:
        return False

    statuses = fast.get("interfaces_status", []) or []
    fo_status = fast.get("failover_status", {})
    if not isinstance(fo_status, dict) or not fo_status:
        return False

    wifi_ids = set(band_map.keys())
    has_blocked = False
    for iface in statuses:
        if not isinstance(iface, dict):
            continue
        iid = str(iface.get("id") or iface.get("name") or "").strip()
        iname = str(iface.get("name") or "").strip()
        if iid not in wifi_ids and iname not in wifi_ids:
            continue
        is_up = (
            iface.get("up") is True
            or iface.get("is_up") is True
            or str(iface.get("state") or "").strip().lower() in ("up", "running")
        )
        addrs = iface.get("ipv4-address") or iface.get("ipv4_address") or iface.get("ipaddrs")
        has_ip = bool(addrs)
        if not (is_up and has_ip):
            continue
        fo_entry = fo_status.get(iid) or fo_status.get(iname)
        if not isinstance(fo_entry, dict):
            continue
        st = str(fo_entry.get("status") or "").strip().lower()
        if st == "online":
            return False
        if st in ("offline", "disconnecting"):
            has_blocked = True
    return has_blocked


def resolve_live_iface_id(
    runtime: RutOSRuntimeData, default_iface_id: str, wifi_band: str | None
) -> str | None:
    """Resolve the current RutOS interface ID (follows dynamic wan*/wifi* band assignments)."""
    if not wifi_band:
        return default_iface_id
    band_map = get_wifi_sta_band_map(runtime)
    matched = [iid for iid, band in band_map.items() if band == wifi_band]
    if not matched:
        return None
    # Prefer the exact ID present in interfaces_config / failover_interfaces / interfaces_status
    med = runtime.medium.data or {}
    fast = runtime.fast.data or {}
    known_ids: set[str] = set()
    for src in (
        med.get("interfaces_config", []) or [],
        med.get("failover_interfaces", []) or [],
        fast.get("interfaces_status", []) or [],
    ):
        for item in src:
            if isinstance(item, dict) and item.get("id"):
                known_ids.add(str(item["id"]))
    for cand in matched:
        if cand in known_ids:
            return cand
    return matched[0]


def get_wan_friendly_map(runtime: RutOSRuntimeData) -> dict[str, str]:
    """Map raw interface IDs (e.g. wan, wan1, mob1s1a1, wifi1) to their WebUI or band names."""
    mapping: dict[str, str] = {}
    fast = runtime.fast.data or {}
    med = runtime.medium.data or {}

    for s in fast.get("interfaces_status", []):
        iface_id = str(s.get("id") or "")
        friendly = str(s.get("name") or "").strip()
        if iface_id and friendly and friendly != iface_id:
            mapping[iface_id] = friendly

    for f in med.get("failover_interfaces", []):
        iface_id = str(f.get("interface") or f.get("id") or "")
        friendly = str(f.get("name") or f.get("label") or "").strip()
        if iface_id and friendly and friendly != iface_id and iface_id not in mapping:
            mapping[iface_id] = friendly

    for cfg in med.get("interfaces_config", []):
        iface_id = str(cfg.get("id") or "")
        friendly = str(cfg.get("name") or cfg.get("description") or "").strip()
        if iface_id and friendly and friendly != iface_id and iface_id not in mapping:
            mapping[iface_id] = friendly

    # Name auto-created Wi-Fi client interfaces (wifi1/wifi2, even when id="wan2", name="wifi1")
    # by frequency band ("Wi-Fi 5 GHz" / "Wi-Fi 2.4 GHz"), while still respecting custom WebUI names.
    for net_id, band in get_wifi_sta_band_map(runtime).items():
        cur_name = mapping.get(net_id, "")
        if not cur_name or cur_name == net_id or re.match(r"^wifi\d+$", cur_name, re.I):
            mapping[net_id] = f"Wi-Fi {band}"

    return mapping


def format_wan_label(iface_id: str, friendly_map: dict[str, str]) -> str:
    """Return the exact WebUI interface name, stripping OpenWrt virtual _4/_6 suffixes."""
    friendly = friendly_map.get(iface_id)
    if friendly:
        return friendly
    base_id = re.sub(r"_[46]$", "", iface_id)
    if base_id != iface_id:
        friendly = friendly_map.get(base_id)
        if friendly:
            return friendly
        return base_id
    return iface_id


def detect_wan_interfaces(runtime: RutOSRuntimeData) -> list[dict[str, Any]]:
    """Auto-detect WAN interfaces (wan, wan1, mob1s1a1, mob1s2a1, etc.)."""
    med = runtime.medium.data or {}
    fast = runtime.fast.data or {}
    cfg_list = med.get("interfaces_config", [])
    status_list = fast.get("interfaces_status", [])
    failover_list = med.get("failover_interfaces", [])
    friendly_map = get_wan_friendly_map(runtime)
    band_map = get_wifi_sta_band_map(runtime)

    failover_ids = {
        str(f.get("interface") or f.get("id") or f.get("name")) for f in failover_list
    }
    status_by_id = {str(s.get("id") or s.get("name")): s for s in status_list}

    source_list = cfg_list if cfg_list else status_list
    wans: list[dict[str, Any]] = []
    seen: set[str] = set()

    for item in source_list:
        iface_id = str(item.get("id") or item.get("name") or item.get("interface") or "")
        if not iface_id or iface_id in seen:
            continue
        is_wan = (
            iface_id.startswith("wan")
            or iface_id.startswith("mob")
            or iface_id in failover_ids
            or str(item.get("area_type", "")).lower() == "wan"
        )
        if is_wan:
            seen.add(iface_id)
            wifi_band = band_map.get(iface_id)
            wans.append(
                {
                    "id": iface_id,
                    "label": format_wan_label(iface_id, friendly_map),
                    "wifi_band": wifi_band,
                    "uid_slug": wifi_band_slug(wifi_band) if wifi_band else iface_id,
                    "cfg": item,
                    "status": status_by_id.get(iface_id, {}),
                }
            )

    # On dual-band Wi-Fi Client catcher routers booted with 0 or 1 connected bands,
    # always pre-register both 5 GHz and 2.4 GHz virtual band slots so restarting
    # after "Forget Network" never drops WAN entities or requires reloading HA.
    present_bands = {w["wifi_band"] for w in wans if w.get("wifi_band")}
    if len(present_bands) < 2 and is_wifi_catcher_candidate(runtime):
        for band in ("5 GHz", "2.4 GHz"):
            if band not in present_bands:
                wans.append(
                    {
                        "id": f"__virtual_{wifi_band_slug(band)}__",
                        "label": f"Wi-Fi {band}",
                        "wifi_band": band,
                        "uid_slug": wifi_band_slug(band),
                        "cfg": {},
                        "status": {},
                    }
                )
    return wans


def detect_failover_interfaces(runtime: RutOSRuntimeData) -> list[dict[str, Any]]:
    """Return configured Multi-WAN Failover interfaces sorted by RutOS priority."""
    med = runtime.medium.data or {}
    fast = runtime.fast.data or {}
    friendly_map = get_wan_friendly_map(runtime)
    band_map = get_wifi_sta_band_map(runtime)

    fo_configs = med.get("failover_interfaces", []) or []
    fo_members = med.get("failover_members", []) or []
    fo_policies = med.get("failover_policies", []) or []
    fo_rules = med.get("failover_rules", []) or []
    raw_fo_status = fast.get("failover_status", {})
    fo_status = raw_fo_status if isinstance(raw_fo_status, dict) else {}

    # Build display-name / lowercase-name -> iface_id lookup across failover & interface configs
    name_to_id: dict[str, str] = {}
    cfg_by_id: dict[str, dict[str, Any]] = {}
    for item in fo_configs:
        if not isinstance(item, dict):
            continue
        iid = str(item.get("id") or "").strip()
        if not iid:
            continue
        cfg_by_id[iid] = item
        name_to_id[iid] = iid
        name_to_id[iid.lower()] = iid
        nm = str(item.get("name") or "").strip()
        if nm:
            name_to_id[nm] = iid
            name_to_id[nm.lower()] = iid

    for iid, label in friendly_map.items():
        if iid and label:
            name_to_id.setdefault(label, iid)
            name_to_id.setdefault(label.lower(), iid)

    # Resolve active failover policy member IDs (ignoring balance_default where all metrics are 1)
    active_member_ids: list[str] = []
    active_policy_id: str | None = None
    if fo_rules:
        default_rule = next(
            (r for r in fo_rules if isinstance(r, dict) and r.get("name") == "default_rule"),
            None,
        )
        rule = default_rule or (fo_rules[0] if isinstance(fo_rules[0], dict) else None)
        if rule and isinstance(rule.get("use_policy"), str) and rule["use_policy"]:
            active_policy_id = rule["use_policy"]
    if not active_policy_id and fo_policies:
        mwan_pol = next(
            (
                p
                for p in fo_policies
                if isinstance(p, dict)
                and "balance" not in str(p.get("id") or "").lower()
                and p.get("use_member")
            ),
            None,
        )
        if mwan_pol:
            active_policy_id = str(mwan_pol.get("id") or "")

    if active_policy_id:
        pol = next(
            (p for p in fo_policies if isinstance(p, dict) and p.get("id") == active_policy_id),
            None,
        )
        if pol and isinstance(pol.get("use_member"), list):
            active_member_ids = [str(m) for m in pol["use_member"] if m]

    members_by_id = {
        str(m.get("id")): m for m in fo_members if isinstance(m, dict) and m.get("id")
    }

    def _extract_member_metrics(member_list: list[dict[str, Any]]) -> dict[str, int]:
        out: dict[str, int] = {}
        for mem in member_list:
            if not isinstance(mem, dict):
                continue
            raw_iface = str(mem.get("interface") or "").strip()
            if not raw_iface:
                continue
            target_id = (
                name_to_id.get(raw_iface)
                or name_to_id.get(raw_iface.lower())
                or raw_iface
            )
            try:
                mval = int(mem["metric"])
            except (KeyError, ValueError, TypeError):
                continue
            if target_id not in out or mval < out[target_id]:
                out[target_id] = mval
        return out

    # 1. Try active policy members first (only if they represent distinct failover priorities)
    member_metric: dict[str, int] = {}
    if active_member_ids:
        policy_members = [members_by_id[mid] for mid in active_member_ids if mid in members_by_id]
        cand = _extract_member_metrics(policy_members)
        if len(set(cand.values())) > 1 or len(cand) <= 1:
            member_metric = cand

    # 2. Fallback: non-balance mwan failover members (excludes *_member_balance where metric==1)
    if not member_metric and fo_members:
        non_balance = [
            m
            for m in fo_members
            if isinstance(m, dict) and "balance" not in str(m.get("id") or "").lower()
        ]
        cand = _extract_member_metrics(non_balance)
        if len(set(cand.values())) > 1 or len(cand) <= 1:
            member_metric = cand

    # 3. Fallback: interface metrics from /interfaces/config and /interfaces/status
    iface_metric: dict[str, int] = {}
    for src in (med.get("interfaces_config", []) or [], fast.get("interfaces_status", []) or []):
        for entry in src:
            if not isinstance(entry, dict):
                continue
            iid = str(entry.get("id") or entry.get("name") or "").strip()
            if not iid or iid in iface_metric:
                continue
            try:
                if entry.get("metric") is not None:
                    iface_metric[iid] = int(entry["metric"])
            except (ValueError, TypeError):
                pass

    # Also capture policy order index as a tie-breaker if two members share a metric
    policy_pos: dict[str, int] = {}
    for pos, mid in enumerate(active_member_ids):
        mem = members_by_id.get(mid)
        if not mem:
            continue
        raw_iface = str(mem.get("interface") or "").strip()
        target_id = (
            name_to_id.get(raw_iface)
            or name_to_id.get(raw_iface.lower())
            or raw_iface
        )
        if target_id and target_id not in policy_pos:
            policy_pos[target_id] = pos

    candidate_ids: list[str] = list(cfg_by_id.keys())
    for sid in fo_status:
        sid_str = str(sid).strip()
        if sid_str and sid_str not in cfg_by_id:
            candidate_ids.append(sid_str)

    entries: list[dict[str, Any]] = []
    for iid in candidate_ids:
        cfg = cfg_by_id.get(iid, {})
        st = fo_status.get(iid, {}) if isinstance(fo_status.get(iid), dict) else {}

        enabled_raw = cfg.get("enabled") if "enabled" in cfg else st.get("enabled")
        is_enabled = (
            enabled_raw is True
            or str(enabled_raw).strip().lower() in ("1", "true", "yes", "on")
            if enabled_raw is not None
            else False
        )

        low = iid.lower()
        if (low == "lan" or low.startswith("lan_") or low == "loopback") and not is_enabled:
            continue

        label = format_wan_label(iid, friendly_map)
        wifi_band = band_map.get(iid)
        metric = member_metric.get(iid)
        if metric is None:
            metric = iface_metric.get(iid)
        entries.append(
            {
                "id": iid,
                "label": label,
                "wifi_band": wifi_band,
                "uid_slug": wifi_band_slug(wifi_band) if wifi_band else iid,
                "metric": metric,
                "sort_metric": metric if metric is not None else 9999,
                "iface_metric": iface_metric.get(iid, 9999),
                "policy_pos": policy_pos.get(iid, 9999),
                "network_type": str(cfg.get("network_type") or ""),
            }
        )

    # On dual-band Wi-Fi Client catcher routers booted with 0 or 1 connected bands,
    # always pre-register both 5 GHz and 2.4 GHz Failover slots so restarting with no
    # saved Wi-Fi network keeps entity unique_ids stable and never requires a reload.
    present_fo_bands = {e["wifi_band"]: e for e in entries if e.get("wifi_band")}
    if len(present_fo_bands) < 2 and is_wifi_catcher_candidate(runtime):
        existing_5 = present_fo_bands.get("5 GHz")
        existing_24 = present_fo_bands.get("2.4 GHz")
        for missing_band in ("5 GHz", "2.4 GHz"):
            if missing_band in present_fo_bands:
                continue
            if missing_band == "5 GHz":
                base_metric = (existing_24["sort_metric"] - 1) if existing_24 else 1
                base_pos = existing_24["policy_pos"] if existing_24 else 0
            else:
                base_metric = (existing_5["sort_metric"] + 1) if existing_5 else 2
                base_pos = existing_5["policy_pos"] if existing_5 else 1
            entries.append(
                {
                    "id": f"__virtual_{wifi_band_slug(missing_band)}__",
                    "label": f"Wi-Fi {missing_band}",
                    "wifi_band": missing_band,
                    "uid_slug": wifi_band_slug(missing_band),
                    "metric": None,
                    "sort_metric": base_metric,
                    "iface_metric": base_metric,
                    "policy_pos": base_pos,
                    "network_type": "wifi",
                }
            )

    entries.sort(
        key=lambda x: (
            x["sort_metric"],
            x["iface_metric"],
            x["policy_pos"],
            x["label"].lower(),
            x["id"],
        )
    )
    for idx, entry in enumerate(entries, start=1):
        entry["priority"] = idx
    return entries


def find_interface_status(status_list: list[dict[str, Any]], iface_id: str) -> dict[str, Any]:
    for s in status_list:
        if iface_id in (str(s.get("id", "")), str(s.get("name", "")), str(s.get("interface", ""))):
            return s
    return {}


def resolve_sim_label(runtime: RutOSRuntimeData, sim: dict[str, Any]) -> str:
    """Resolve a /sim_cards/config entry to its friendly WebUI mobile interface name."""
    sim_id = str(sim.get("id") or "").strip()
    pos = str(sim.get("position") or sim.get("slot") or "").strip()
    if not pos:
        m = re.search(r"\d+", sim_id)
        pos = m.group(0) if m else "1"
    is_esim = pos == "3" or "esim" in sim_id.lower() or "e1" in sim_id.lower()

    friendly_map = get_wan_friendly_map(runtime)
    med = runtime.medium.data or {}
    modem_id = str(sim.get("modem") or "").strip()

    # Match against mobile interfaces in /interfaces/config (e.g. mob1s1a1, mob1s3a1e1)
    for cfg in med.get("interfaces_config", []) or []:
        if not isinstance(cfg, dict):
            continue
        iid = str(cfg.get("id") or "").strip()
        if not iid or not iid.lower().startswith("mob"):
            continue
        if modem_id and cfg.get("modem") and str(cfg.get("modem")).strip() != modem_id:
            continue
        cfg_sim = str(cfg.get("sim") or "").strip()
        iid_low = iid.lower()
        matched = False
        if cfg_sim and cfg_sim == pos:
            matched = True
        elif is_esim and ("e1" in iid_low or "esim" in iid_low or f"s{pos}" in iid_low):
            matched = True
        elif not is_esim and f"s{pos}" in iid_low and "e1" not in iid_low:
            matched = True
        if matched:
            return format_wan_label(iid, friendly_map)

    return "eSIM" if is_esim else f"SIM {pos}"


def get_enabled_data_limits(runtime: RutOSRuntimeData) -> list[dict[str, str]]:
    """Return all enabled data limit entries directly from /data_limit/status."""
    med = runtime.medium.data or {}
    dl = med.get("data_limits") or []
    friendly_map = get_wan_friendly_map(runtime)
    results: list[dict[str, str]] = []
    if not isinstance(dl, list):
        return results
    seen: set[str] = set()
    for item in dl:
        if not isinstance(item, dict):
            continue
        enabled = item.get("enabled")
        is_enabled = enabled is True or str(enabled).strip().lower() in ("1", "true", "yes", "on")
        try:
            limit_val = float(item.get("data_limit") or 0)
        except (ValueError, TypeError):
            limit_val = 0.0
        if not is_enabled or limit_val <= 0:
            continue
        limit_id = str(item.get("id") or item.get("interface") or "")
        iface_id = str(item.get("interface") or item.get("id") or "")
        if not limit_id or limit_id in seen:
            continue
        seen.add(limit_id)
        label = format_wan_label(iface_id, friendly_map)
        results.append({"id": limit_id, "interface": iface_id, "label": label})
    return results


def has_configured_data_limit(runtime: RutOSRuntimeData, iface_id: str) -> bool:
    """Return True only if a data limit is actively enabled in /data_limit/status for this interface."""
    return any(
        entry["interface"] == iface_id or entry["id"] == iface_id
        for entry in get_enabled_data_limits(runtime)
    )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RutOS sensors with ordered, clean naming conventions."""
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)
    friendly_map = get_wan_friendly_map(runtime)

    entities: list[SensorEntity] = [
        # System
        RutOSCpuSensor(runtime.fast, dev_info, prefix),
        RutOSMemorySensor(runtime.fast, dev_info, prefix),
        RutOSFlashSensor(runtime.fast, dev_info, prefix),
        RutOSUptimeSensor(runtime.fast, dev_info, prefix, runtime.slow),
        # Network / Failover
        RutOSActiveWanSensor(runtime, dev_info, prefix, friendly_map),
        RutOSDhcpCountSensor(runtime, dev_info, prefix),
    ]

    # Mobile Data Traffic (Today, Yesterday, This Month, Last Month)
    du = runtime.medium.data.get("data_usage", {}) if runtime.medium.data else {}
    if isinstance(du, dict):
        if du.get("day") is not None:
            entities.append(RutOSModemDataUsageSensor(runtime.medium, dev_info, prefix, "day"))
        if du.get("week") is not None or du.get("month") is not None:
            entities.append(RutOSModemDataUsageSensor(runtime.medium, dev_info, prefix, "yesterday"))
        if du.get("month") is not None:
            entities.append(RutOSModemDataUsageSensor(runtime.medium, dev_info, prefix, "month"))
        if du.get("year") is not None:
            entities.append(RutOSModemDataUsageSensor(runtime.medium, dev_info, prefix, "last_month"))

    # Per-WAN sensors
    for wan in detect_wan_interfaces(runtime):
        iface_id = wan["id"]
        label = wan["label"]
        wifi_band = wan.get("wifi_band")
        uid_slug = wan.get("uid_slug")
        entities.extend(
            [
                RutOSWanStatusSensor(runtime, dev_info, prefix, iface_id, label, wifi_band, uid_slug),
                RutOSWanIpSensor(runtime, dev_info, prefix, iface_id, label, wifi_band, uid_slug),
                RutOSWanProtocolSensor(runtime, dev_info, prefix, iface_id, label, wifi_band, uid_slug),
                RutOSWanConnectedSinceSensor(runtime, dev_info, prefix, iface_id, label, wifi_band, uid_slug),
            ]
        )

    # Failover (mwan3) status sensors sorted by RutOS priority
    for fo in detect_failover_interfaces(runtime):
        entities.append(
            RutOSFailoverStatusSensor(
                runtime,
                dev_info,
                prefix,
                fo["id"],
                fo["label"],
                fo["priority"],
                fo["metric"],
                fo.get("wifi_band"),
                fo.get("uid_slug"),
            )
        )

    # Individual SIM Data Limit sensors (for every enabled limit configured in RutOS WebUI)
    for dl_entry in get_enabled_data_limits(runtime):
        limit_id = dl_entry["id"]
        iface_id = dl_entry["interface"]
        label = dl_entry["label"]
        entities.extend(
            [
                RutOSDataLimitMetricSensor(runtime, dev_info, prefix, limit_id, iface_id, label, "limit"),
                RutOSDataLimitMetricSensor(runtime, dev_info, prefix, limit_id, iface_id, label, "used"),
                RutOSDataLimitMetricSensor(runtime, dev_info, prefix, limit_id, iface_id, label, "percent"),
                RutOSDataLimitRenewalSensor(runtime.medium, dev_info, prefix, limit_id, iface_id, label),
            ]
        )

    # Modem, Cellular & SMS sensors (only for routers with cellular modems)
    modems = runtime.medium.data.get("modems", []) if runtime.medium.data else []
    if modems:
        entities.extend(
            [
                RutOSActiveSimSensor(runtime, dev_info, prefix),
                RutOSNetworkRegistrationSensor(runtime.medium, dev_info, prefix),
                RutOSModemFieldSensor(runtime.medium, dev_info, prefix, "network_type", "Cellular Network Type", ["conntype", "network_type", "net_mode"], "mdi:signal-5g"),
                RutOSModemFieldSensor(runtime.medium, dev_info, prefix, "operator", "Cellular Operator", ["operator", "oper"], "mdi:broadcast"),
                RutOSModemFieldSensor(runtime.medium, dev_info, prefix, "band", "Cellular Band", ["band", "lte_band", "ca_band"], "mdi:sine-wave", include_ca=True),
                RutOSModemMetricSensor(runtime.medium, dev_info, prefix, "signal_quality", "Cellular Signal Quality", ["signal_quality", "quality"], PERCENTAGE, None),
                RutOSModemMetricSensor(runtime.medium, dev_info, prefix, "rsrp", "Cellular RSRP", ["rsrp"], SIGNAL_STRENGTH_DECIBELS_MILLIWATT, SensorDeviceClass.SIGNAL_STRENGTH, include_ca=True),
                RutOSModemMetricSensor(runtime.medium, dev_info, prefix, "rsrq", "Cellular RSRQ", ["rsrq"], SIGNAL_STRENGTH_DECIBELS, SensorDeviceClass.SIGNAL_STRENGTH, include_ca=True),
                RutOSModemMetricSensor(runtime.medium, dev_info, prefix, "rssi", "Cellular RSSI", ["rssi"], SIGNAL_STRENGTH_DECIBELS_MILLIWATT, SensorDeviceClass.SIGNAL_STRENGTH, include_ca=True),
                RutOSModemMetricSensor(runtime.medium, dev_info, prefix, "sinr", "Cellular SINR", ["sinr"], SIGNAL_STRENGTH_DECIBELS, None, include_ca=True),
                RutOSModemTemperatureSensor(runtime.medium, dev_info, prefix),
                RutOSMobileThroughputSensor(runtime.fast, dev_info, prefix, "dl"),
                RutOSMobileThroughputSensor(runtime.fast, dev_info, prefix, "ul"),
                RutOSSmsCountSensor(runtime.slow, dev_info, prefix),
            ]
        )

    # WireGuard VPN status sensors (per configured tunnel)
    for wg in (runtime.medium.data.get("wg_config", []) if runtime.medium.data else []):
        wg_id = str(wg.get("id") or wg.get("name") or "")
        if wg_id:
            entities.append(RutOSWireGuardStatusSensor(runtime, dev_info, prefix, wg_id))

    # Other VPN protocols (OpenVPN, Tailscale, IPsec, SSTP, ZeroTier — only when configured)
    for vpn in detect_vpn_instances(runtime):
        entities.append(
            RutOSVpnStatusSensor(
                runtime,
                dev_info,
                prefix,
                vpn["family"],
                vpn["id"],
                vpn["name"],
                vpn["label"],
                vpn["enable_key"],
            )
        )

    # GPS sensors (detect via live GPS status or GPS config so entities persist when GNSS is turned off)
    if has_gps_support(runtime):
        entities.extend(
            [
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "latitude", "GPS Latitude", ["latitude", "lat"], DEGREE, "mdi:latitude"),
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "longitude", "GPS Longitude", ["longitude", "lon", "lng"], DEGREE, "mdi:longitude"),
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "accuracy", "GPS Accuracy", ["accuracy", "hdop"], UnitOfLength.METERS, "mdi:target"),
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "altitude", "GPS Altitude", ["altitude", "alt"], UnitOfLength.METERS, "mdi:altimeter"),
                RutOSGpsFixStatusSensor(runtime, dev_info, prefix),
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "heading", "GPS Heading", ["angle", "heading", "course"], DEGREE, "mdi:compass"),
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "satellites", "GPS Satellites", ["satellites", "sat_count"], None, "mdi:satellite-uplink", state_class=SensorStateClass.MEASUREMENT, as_int=True),
                RutOSGpsSensor(runtime.fast, dev_info, prefix, "speed", "GPS Speed", ["speed"], UnitOfSpeed.KILOMETERS_PER_HOUR, "mdi:speedometer"),
                RutOSGpsDistanceFromHomeSensor(runtime.fast, entry, dev_info, prefix),
            ]
        )

    # Wi-Fi Client mode & per-AP connected client sensors
    if has_wireless_support(runtime):
        entities.extend(
            [
                RutOSWifiClientSensor(runtime.fast, dev_info, prefix, "status", "Wi-Fi Client Status", None, "mdi:wifi-arrow-up-down"),
                RutOSWifiClientSensor(runtime.fast, dev_info, prefix, "ssid", "Wi-Fi Client Network Name", None, "mdi:wifi"),
                RutOSWifiClientSensor(runtime.fast, dev_info, prefix, "signal", "Wi-Fi Client Signal", SIGNAL_STRENGTH_DECIBELS_MILLIWATT, "mdi:wifi-strength-3", SensorDeviceClass.SIGNAL_STRENGTH),
                RutOSWifiClientSensor(runtime.fast, dev_info, prefix, "bitrate", "Wi-Fi Client Link Speed", UnitOfDataRate.MEGABITS_PER_SECOND, "mdi:speedometer", SensorDeviceClass.DATA_RATE),
                RutOSWifiClientSensor(runtime.fast, dev_info, prefix, "band", "Wi-Fi Client Band", None, "mdi:radio-tower"),
                RutOSCaptiveUrlSensor(runtime.medium, dev_info, prefix),
            ]
        )

        # Per-AP live connected client count sensors (matching Wi-Fi AP switches)
        fast_data = runtime.fast.data or {}
        med_data = runtime.medium.data or {}
        wifi_devs = {
            str(d.get("id") or d.get("name")): d
            for d in (
                (fast_data.get("wifi_devices", []) or [])
                + (med_data.get("wifi_devices_config", []) or [])
            )
            if isinstance(d, dict)
        }
        for wcfg in med_data.get("wifi_config", []) or []:
            if not isinstance(wcfg, dict) or str(wcfg.get("mode", "ap")).lower() != "ap":
                continue
            wifi_id = str(wcfg.get("id") or "").strip()
            if not wifi_id:
                continue
            ssid = str(wcfg.get("ssid") or wifi_id).strip()
            raw_dev = wcfg.get("device")
            radio = str(
                raw_dev[0] if isinstance(raw_dev, list) and raw_dev else (raw_dev or "")
            ).strip()
            band_info = wifi_devs.get(radio, {})
            freq = (
                "5 GHz"
                if "5" in str(band_info.get("band") or radio) or radio == "radio1"
                else "2.4 GHz"
            )
            entities.append(
                RutOSWifiApClientsSensor(runtime, dev_info, prefix, wifi_id, ssid, freq)
            )

    async_add_entities(entities)


# ---------------------------------------------------------------------------
# System Sensors
# ---------------------------------------------------------------------------

def parse_cpu_usage(data: Any) -> float | None:
    """Recursively parse CPU percentage from all known RutOS formats."""
    if data is None:
        return None
    if isinstance(data, (int, float)):
        if 0.0 < data < 1.0:
            return round(data * 100.0, 1)
        return round(float(data), 1)
    if isinstance(data, str):
        val_str = data.strip().rstrip("%")
        try:
            val = float(val_str)
            if 0.0 < val < 1.0:
                return round(val * 100.0, 1)
            return round(val, 1)
        except ValueError:
            pass
    if isinstance(data, list) and data:
        nums = [x for x in data if isinstance(x, (int, float))]
        if nums:
            avg = sum(nums) / len(nums)
            return round(avg * 100.0 if avg < 1.0 else avg, 1)
    if isinstance(data, dict):
        for k in ("cpu_usage", "cpu", "usage", "loadpercentage", "loadPercentage", "load", "cpu_load"):
            if k in data and data[k] not in (None, ""):
                res = parse_cpu_usage(data[k])
                if res is not None:
                    return res
        if "idle" in data:
            try:
                idle = float(str(data["idle"]).rstrip("%"))
                return round(max(0.0, 100.0 - idle), 1)
            except (ValueError, TypeError):
                pass
    return None


def parse_uptime_seconds(val: Any) -> float | None:
    """Parse uptime seconds from int, float, or formatted strings (e.g. '2d 4h 12m 30s')."""
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    try:
        return float(s)
    except ValueError:
        pass

    total_seconds = 0.0
    found = False

    d_match = re.search(r"(\d+)\s*(?:d|day|days)", s, re.IGNORECASE)
    if d_match:
        total_seconds += int(d_match.group(1)) * 86400
        found = True

    h_match = re.search(r"(\d+)\s*(?:h|hr|hours?)", s, re.IGNORECASE)
    if h_match:
        total_seconds += int(h_match.group(1)) * 3600
        found = True

    m_match = re.search(r"(\d+)\s*(?:m|min|minutes?)", s, re.IGNORECASE)
    if m_match:
        total_seconds += int(m_match.group(1)) * 60
        found = True

    s_match = re.search(r"(\d+)\s*(?:s|sec|seconds?)", s, re.IGNORECASE)
    if s_match:
        total_seconds += int(s_match.group(1))
        found = True

    clock_match = re.search(r"(\d+):(\d{2}):(\d{2})", s)
    if clock_match:
        total_seconds += (
            int(clock_match.group(1)) * 3600
            + int(clock_match.group(2)) * 60
            + int(clock_match.group(3))
        )
        found = True

    return total_seconds if found else None


class RutOSCpuSensor(CoordinatorEntity, SensorEntity):
    """Fast-polling CPU usage percentage from /system/device/usage/status (loadavg)."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:cpu-64-bit"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "System CPU Usage"
        self._attr_unique_id = f"{prefix}_sensor_system_cpu_usage"

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data or {}
        usage = data.get("device_usage", {})
        raw = usage.get("_raw_usage") if isinstance(usage.get("_raw_usage"), dict) else usage
        loadavg = raw.get("loadavg") if isinstance(raw, dict) else None
        if loadavg is None and isinstance(usage, dict):
            loadavg = usage.get("loadavg")
        if loadavg is not None and not isinstance(loadavg, bool):
            try:
                return round(float(loadavg) * 100.0, 1)
            except (ValueError, TypeError):
                pass
        val = parse_cpu_usage(usage)
        if val is not None:
            return val
        if raw and raw is not usage:
            return parse_cpu_usage(raw)
        return None


class RutOSMemorySensor(CoordinatorEntity, SensorEntity):
    """RAM usage percentage from /system/device/usage/status."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:memory"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "System Memory Usage"
        self._attr_unique_id = f"{prefix}_sensor_system_memory_usage"

    @property
    def native_value(self) -> float | None:
        usage = (self.coordinator.data or {}).get("device_usage", {})
        raw = usage.get("_raw_usage") if isinstance(usage.get("_raw_usage"), dict) else usage
        mem = raw.get("memory") if isinstance(raw.get("memory"), dict) else {}
        pct = mem.get("ram_percentage")
        if pct is None:
            pct = usage.get("ram_percentage")
        if pct is not None and not isinstance(pct, bool):
            try:
                return round(float(pct), 1)
            except (ValueError, TypeError):
                pass
        total = mem.get("ram_total") or usage.get("ram_total")
        used = mem.get("ram_used") or usage.get("ram_used")
        if total and used:
            try:
                return round((float(used) / float(total)) * 100.0, 1)
            except (ValueError, TypeError, ZeroDivisionError):
                pass
        return None


class RutOSFlashSensor(CoordinatorEntity, SensorEntity):
    """Flash storage usage percentage from /system/device/usage/status."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:harddisk"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "System Flash Usage"
        self._attr_unique_id = f"{prefix}_sensor_system_flash_usage"

    @property
    def native_value(self) -> float | None:
        usage = (self.coordinator.data or {}).get("device_usage", {})
        raw = usage.get("_raw_usage") if isinstance(usage.get("_raw_usage"), dict) else usage
        mem = raw.get("memory") if isinstance(raw.get("memory"), dict) else {}
        pct = mem.get("flash_percentage")
        if pct is None:
            pct = usage.get("flash_percentage")
        if pct is not None and not isinstance(pct, bool):
            try:
                return round(float(pct), 1)
            except (ValueError, TypeError):
                pass
        total = mem.get("flash_total") or usage.get("flash_total")
        used = mem.get("flash_used") or usage.get("flash_used")
        if total and used:
            try:
                return round((float(used) / float(total)) * 100.0, 1)
            except (ValueError, TypeError, ZeroDivisionError):
                pass
        return None


class RutOSUptimeSensor(CoordinatorEntity, SensorEntity):
    """Jitter-stabilized router boot timestamp sensor (floored to minute, 90s tolerance)."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:clock-outline"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str, slow_coord=None) -> None:
        super().__init__(coordinator)
        self._slow = slow_coord
        self._attr_device_info = dev_info
        self._attr_name = "System Uptime"
        self._attr_unique_id = f"{prefix}_sensor_system_uptime"
        self._cached_boot: datetime | None = None

    @property
    def native_value(self) -> datetime | None:
        uptime_sec = None
        usage = self.coordinator.data.get("device_usage", {}) if self.coordinator.data else {}
        for key in ("uptime_seconds", "uptime", "up_time", "system_uptime"):
            if key in usage and usage[key] not in (None, ""):
                uptime_sec = parse_uptime_seconds(usage[key])
                if uptime_sec is not None:
                    break

        if uptime_sec is None and self._slow and self._slow.data:
            dev = self._slow.data.get("device_status", {})
            for key in ("uptime_seconds", "uptime", "up_time", "system_uptime"):
                if key in dev and dev[key] not in (None, ""):
                    uptime_sec = parse_uptime_seconds(dev[key])
                    if uptime_sec is not None:
                        break

        if uptime_sec is None:
            return self._cached_boot

        candidate = (dt_util.utcnow() - timedelta(seconds=int(uptime_sec))).replace(
            second=0, microsecond=0
        )
        if self._cached_boot is None or abs((candidate - self._cached_boot).total_seconds()) > 90:
            self._cached_boot = candidate
        return self._cached_boot


# ---------------------------------------------------------------------------
# Network & WAN Sensors
# ---------------------------------------------------------------------------

class RutOSActiveWanSensor(CoordinatorEntity, SensorEntity):
    """Active WAN interface sensor resolved by mwan3 failover priority, default route, and metric."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:wan"

    def __init__(
        self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str, friendly_map: dict[str, str]
    ) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._friendly_map = friendly_map
        self._attr_device_info = dev_info
        self._attr_name = "Failover Active WAN"
        self._attr_unique_id = f"{prefix}_sensor_failover_active_wan"

    @staticmethod
    def _has_default_route(iface: dict[str, Any]) -> bool:
        routes = iface.get("route") or []
        for r in routes:
            if not isinstance(r, dict):
                continue
            if r.get("target") == "0.0.0.0":
                try:
                    if int(r.get("mask", -1)) == 0:
                        return True
                except (ValueError, TypeError):
                    pass
        return False

    @staticmethod
    def _metric_of(iface: dict[str, Any]) -> int:
        val = iface.get("metric")
        try:
            return int(val) if val is not None else 999
        except (ValueError, TypeError):
            return 999

    def _resolve_active(self) -> tuple[str, str | None]:
        data = self.coordinator.data or {}
        failover = data.get("failover_status", {})
        statuses = data.get("interfaces_status", [])

        # Primary (when mwan3 failover is active): pick the highest-priority interface
        # whose failover status is actively "online" (ignoring offline/disabled/notracking/standby)
        if isinstance(failover, dict) and failover:
            online_ids: set[str] = set()
            inactive_ids: set[str] = set()
            for k, v in failover.items():
                if not isinstance(v, dict):
                    continue
                st = str(v.get("status", "")).strip().lower()
                enabled = v.get("enabled")
                is_disabled = enabled is False or str(enabled).strip().lower() in (
                    "0",
                    "false",
                    "no",
                    "off",
                )
                if st == "online" and not is_disabled:
                    online_ids.add(str(k))
                elif is_disabled or st in ("offline", "disabled", "notracking"):
                    inactive_ids.add(str(k))

            if online_ids:
                fo_ordered = detect_failover_interfaces(self._runtime)
                for fo in fo_ordered:
                    fid = fo["id"]
                    if fid in online_ids:
                        return fo["label"], fid
                winner_id = sorted(online_ids)[0]
                return format_wan_label(winner_id, get_wan_friendly_map(self._runtime)), winner_id
        else:
            inactive_ids = set()

        def _is_inactive(iface: dict[str, Any]) -> bool:
            iid = str(iface.get("id") or "")
            base_iid = re.sub(r"_[46]$", "", iid)
            name = str(iface.get("name") or iface.get("interface") or "")
            return iid in inactive_ids or base_iid in inactive_ids or name in inactive_ids

        # Fallback (routers without active mwan3 failover): IPv4 default route (0.0.0.0/0)
        candidates = [s for s in statuses if isinstance(s, dict) and self._has_default_route(s)]
        if not candidates:
            for s in statuses:
                if not isinstance(s, dict):
                    continue
                iface_id = str(s.get("id") or s.get("name") or "")
                is_up = (
                    s.get("up") is True
                    or s.get("is_up") is True
                    or str(s.get("state", "")).lower() in ("up", "running")
                )
                if is_up and (
                    iface_id.startswith("wan")
                    or iface_id.startswith("mob")
                    or str(s.get("area_type", "")).lower() == "wan"
                ):
                    candidates.append(s)

        if not candidates:
            return "Offline", None

        working = [c for c in candidates if not _is_inactive(c)]
        best = min(working or candidates, key=self._metric_of)
        friendly_map = get_wan_friendly_map(self._runtime)
        best_id = str(best.get("id") or best.get("name") or best.get("interface") or "")
        label = format_wan_label(best_id, friendly_map)
        base_id = re.sub(r"_[46]$", "", best_id)
        if label in (best_id, base_id):
            live_name = str(best.get("name") or "").strip()
            if live_name:
                label = format_wan_label(live_name, friendly_map)
        return label, best_id or None

    @property
    def native_value(self) -> str:
        label, _ = self._resolve_active()
        return label

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        _, active_id = self._resolve_active()
        attrs: dict[str, Any] = {}
        if active_id:
            attrs["interface"] = active_id

        failover = (self.coordinator.data or {}).get("failover_status", {})
        if isinstance(failover, dict) and failover:
            med_fo = (self._runtime.medium.data or {}).get("failover_interfaces", []) or []
            cfg_disabled_ids: set[str] = set()
            for item in med_fo:
                if isinstance(item, dict) and item.get("id"):
                    raw_en = item.get("enabled")
                    if raw_en is False or (
                        raw_en is not None
                        and str(raw_en).strip().lower() in ("0", "false", "no", "off")
                    ):
                        cfg_disabled_ids.add(str(item["id"]))

            online_wans: list[str] = []
            standby_wans: list[str] = []
            offline_wans: list[str] = []
            for fo in detect_failover_interfaces(self._runtime):
                fid = fo["id"]
                lbl = fo["label"]
                entry = failover.get(fid)
                if not isinstance(entry, dict):
                    continue
                item_en = entry.get("enabled")
                is_dis = fid in cfg_disabled_ids or item_en is False or (
                    item_en is not None
                    and str(item_en).strip().lower() in ("0", "false", "no", "off")
                )
                st = str(entry.get("status") or "").strip().lower()
                if is_dis:
                    offline_wans.append(lbl)
                elif st == "online":
                    online_wans.append(lbl)
                elif st == "standby":
                    standby_wans.append(lbl)
                else:
                    offline_wans.append(lbl)
            attrs["online_wans"] = online_wans
            attrs["standby_wans"] = standby_wans
            attrs["offline_wans"] = offline_wans
        return attrs


class _BaseWanSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        iface_id: str,
        label: str,
        suffix: str,
        metric_name: str,
        wifi_band: str | None = None,
        uid_slug: str | None = None,
    ) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._iface_id = iface_id
        self._wifi_band = wifi_band
        self._attr_device_info = dev_info
        self._attr_name = f"WAN {label} {metric_name}"
        self._attr_unique_id = f"{prefix}_sensor_wan_{uid_slug or iface_id}_{suffix}"

    def _iface(self) -> dict[str, Any]:
        live_id = resolve_live_iface_id(self._runtime, self._iface_id, self._wifi_band)
        if not live_id:
            return {}
        return find_interface_status(
            self.coordinator.data.get("interfaces_status", []), live_id
        )


class RutOSWanStatusSensor(_BaseWanSensor):
    _attr_icon = "mdi:check-network"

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
        super().__init__(
            runtime, dev_info, prefix, iface_id, label, "status", "Status", wifi_band, uid_slug
        )

    @property
    def native_value(self) -> str:
        iface = self._iface()
        is_up = iface.get("up") is True or str(
            iface.get("state") or iface.get("status") or ""
        ).lower() in ("up", "running")
        return "up" if is_up else "down"


class RutOSWanIpSensor(_BaseWanSensor):
    _attr_icon = "mdi:ip-network"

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
        super().__init__(
            runtime, dev_info, prefix, iface_id, label, "ip", "IP Address", wifi_band, uid_slug
        )

    @property
    def native_value(self) -> str | None:
        iface = self._iface()
        addrs = (
            iface.get("ipv4-address")
            or iface.get("ipv4_address")
            or iface.get("ipaddrs")
            or iface.get("ipv4")
            or []
        )
        if isinstance(addrs, str) and addrs:
            return addrs.split("/")[0]
        if isinstance(addrs, list) and addrs:
            first = addrs[0]
            if isinstance(first, dict):
                addr = first.get("address") or first.get("ip")
                return str(addr).split("/")[0] if addr else None
            return str(first).split("/")[0]
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        live_id = resolve_live_iface_id(self._runtime, self._iface_id, self._wifi_band)
        iface = self._iface()
        attrs: dict[str, Any] = {}
        if live_id:
            attrs["interface"] = live_id
        if not iface:
            return attrs

        gw = iface.get("gateway") or iface.get("nexthop")
        if not gw:
            for r in iface.get("route") or []:
                if isinstance(r, dict) and r.get("target") == "0.0.0.0" and r.get("nexthop"):
                    gw = r["nexthop"]
                    break
        if gw:
            attrs["gateway"] = str(gw).strip()

        raw_dns = iface.get("dns-server") or iface.get("dns_servers") or iface.get("dns")
        if isinstance(raw_dns, list) and raw_dns:
            dns_list = [str(d).strip() for d in raw_dns if d]
            if dns_list:
                attrs["dns_servers"] = dns_list
        elif isinstance(raw_dns, str) and raw_dns.strip():
            attrs["dns_servers"] = [p.strip() for p in raw_dns.replace(",", " ").split() if p.strip()]

        v6 = iface.get("ipv6-address") or iface.get("ipv6_address") or iface.get("ipv6")
        if isinstance(v6, str) and v6.strip():
            attrs["ipv6_address"] = v6.split("/")[0]
        elif isinstance(v6, list) and v6:
            first_v6 = v6[0]
            addr_v6 = first_v6.get("address") if isinstance(first_v6, dict) else str(first_v6)
            if addr_v6:
                attrs["ipv6_address"] = str(addr_v6).split("/")[0]
        return attrs


class RutOSWanProtocolSensor(_BaseWanSensor):
    _attr_icon = "mdi:protocol"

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
        super().__init__(
            runtime, dev_info, prefix, iface_id, label, "protocol", "Protocol", wifi_band, uid_slug
        )

    @property
    def native_value(self) -> str | None:
        iface = self._iface()
        return iface.get("proto") or iface.get("protocol") or iface.get("type")


class RutOSWanConnectedSinceSensor(_BaseWanSensor):
    """Jitter-stabilized WAN connection start timestamp."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:timer-outline"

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
        super().__init__(
            runtime,
            dev_info,
            prefix,
            iface_id,
            label,
            "connected_since",
            "Connected Since",
            wifi_band,
            uid_slug,
        )
        self._cached_since: datetime | None = None

    @property
    def native_value(self) -> datetime | None:
        iface = self._iface()
        is_up = iface.get("up") is True or str(
            iface.get("state") or iface.get("status") or ""
        ).lower() in ("up", "running")
        uptime = iface.get("uptime")
        if not is_up or uptime is None:
            self._cached_since = None
            return None
        try:
            candidate = (dt_util.utcnow() - timedelta(seconds=int(float(uptime)))).replace(
                second=0, microsecond=0
            )
        except (ValueError, TypeError):
            return self._cached_since

        if self._cached_since is None or abs((candidate - self._cached_since).total_seconds()) > 90:
            self._cached_since = candidate
        return self._cached_since


class RutOSFailoverStatusSensor(CoordinatorEntity, SensorEntity):
    """Failover (mwan3) tracking status per WAN interface (online, offline, standby, disabled)."""

    _attr_has_entity_name = True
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
        wifi_band: str | None = None,
        uid_slug: str | None = None,
    ) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._iface_id = iface_id
        self._wifi_band = wifi_band
        self._priority = priority
        self._metric = metric
        self._attr_device_info = dev_info
        self._attr_name = f"Failover {priority} - {label} Status"
        self._attr_unique_id = f"{prefix}_sensor_failover_{uid_slug or iface_id}_status"

    def _live_id(self) -> str | None:
        return resolve_live_iface_id(self._runtime, self._iface_id, self._wifi_band)

    def _entry(self) -> dict[str, Any]:
        live_id = self._live_id()
        if not live_id:
            return {}
        failover = (self.coordinator.data or {}).get("failover_status", {})
        if isinstance(failover, dict):
            item = failover.get(live_id)
            if isinstance(item, dict):
                return item
        return {}

    def _config_entry(self) -> dict[str, Any]:
        live_id = self._live_id()
        if not live_id:
            return {}
        med = self._runtime.medium.data or {}
        for item in med.get("failover_interfaces", []) or []:
            if isinstance(item, dict) and str(item.get("id") or "") == live_id:
                return item
        return {}

    @property
    def native_value(self) -> str | None:
        item = self._entry()
        cfg = self._config_entry()

        # Check if failover is explicitly disabled for this interface (matches WebUI "Disabled")
        cfg_enabled = cfg.get("enabled") if cfg else None
        cfg_disabled = cfg_enabled is not None and str(cfg_enabled).strip().lower() in (
            "0",
            "false",
            "no",
            "off",
        )
        item_enabled = item.get("enabled")
        item_disabled = item_enabled is False or (
            item_enabled is not None
            and str(item_enabled).strip().lower() in ("0", "false", "no", "off")
        )
        if cfg_disabled or item_disabled:
            return "disabled"

        raw_status = str(item.get("status") or "").strip().lower()
        if not raw_status:
            return None
        # When failover IS enabled on an interface whose link is down, mwan3 reports "disabled"
        # while RutOS WebUI displays "Offline" — match WebUI terminology here.
        if raw_status == "disabled":
            return "offline"
        return raw_status

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        live_id = self._live_id()
        item = self._entry()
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
        if item.get("status") is not None:
            attrs["raw_status"] = str(item["status"]).strip()
        for src_key, dst_key in (("score", "score"), ("lost", "lost")):
            if item.get(src_key) is not None:
                attrs[dst_key] = item[src_key]
        return attrs


def _normalize_mac(raw: Any) -> str | None:
    if not raw:
        return None
    mac = str(raw).strip().upper().replace("-", ":")
    if not MAC_REGEX.match(mac) or mac == "00:00:00:00:00:00":
        return None
    return mac


def _dhcp_lookup_by_mac(runtime: RutOSRuntimeData) -> dict[str, dict[str, str | None]]:
    med = runtime.medium.data or {}
    lookup: dict[str, dict[str, str | None]] = {}
    for lease in med.get("dhcp_leases", []) or []:
        if not isinstance(lease, dict):
            continue
        mac = _normalize_mac(lease.get("macaddr") or lease.get("mac"))
        if not mac:
            continue
        hostname = str(lease.get("hostname") or "").strip()
        if hostname in ("", "*"):
            hostname = ""
        ip = str(lease.get("ipaddr") or lease.get("ip") or "").strip() or None
        lookup[mac] = {"hostname": hostname or None, "ip": ip}
    return lookup


def _neighbor_ip_by_mac(runtime: RutOSRuntimeData) -> dict[str, str]:
    """Map MAC -> IPv4 address from /ip_neighbors/ipv4/status (covers static-IP Wi-Fi devices)."""
    med = runtime.medium.data or {}
    ipv4_re = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
    out: dict[str, str] = {}
    for nb in med.get("ip_neighbors", []) or []:
        if not isinstance(nb, dict):
            continue
        mac = _normalize_mac(
            nb.get("lladdr")
            or nb.get("mac")
            or nb.get("macaddr")
            or nb.get("mac_address")
            or nb.get("hwaddr")
        )
        if not mac or mac in out:
            continue
        ip = ""
        for ip_key in ("dst", "ip", "ip_address", "ipv4_address", "ip_addr", "ipaddr", "ipv4", "address"):
            val = nb.get(ip_key)
            if val and isinstance(val, str) and ipv4_re.match(val.strip()):
                ip = val.strip()
                break
        if not ip:
            for val in nb.values():
                if isinstance(val, str) and ipv4_re.match(val.strip()):
                    ip = val.strip()
                    break
        if ip:
            out[mac] = ip
    return out


def _extract_assoclist_clients(
    ap_row: dict[str, Any],
    lease_map: dict[str, dict[str, str | None]],
    neighbor_ips: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Parse live associated Wi-Fi clients from a /wireless/interfaces/status AP row."""
    assoc = ap_row.get("assoclist") or ap_row.get("clients")
    items: list[tuple[str, dict[str, Any]]] = []
    if isinstance(assoc, dict):
        for raw_mac, info in assoc.items():
            mac = _normalize_mac(raw_mac)
            if mac:
                items.append((mac, info if isinstance(info, dict) else {}))
    elif isinstance(assoc, list):
        for entry in assoc:
            if not isinstance(entry, dict):
                continue
            mac = _normalize_mac(entry.get("mac") or entry.get("macaddr") or entry.get("address"))
            if mac:
                items.append((mac, entry))

    clients: list[dict[str, Any]] = []
    seen: set[str] = set()
    for mac, info in items:
        if mac in seen:
            continue
        seen.add(mac)
        lease = lease_map.get(mac, {})
        client: dict[str, Any] = {
            "hostname": lease.get("hostname") or str(info.get("hostname") or "").strip() or "unknown",
            "ip": lease.get("ip")
            or (neighbor_ips or {}).get(mac)
            or info.get("ip")
            or info.get("ipaddr"),
            "mac": mac,
        }
        sig = info.get("signal")
        if sig is not None:
            client["signal"] = sig
        clients.append(client)
    clients.sort(key=lambda c: (str(c.get("hostname") or "").lower(), str(c.get("ip") or "")))
    return clients


def _collect_live_network_clients(
    runtime: RutOSRuntimeData,
) -> tuple[list[dict[str, Any]], int, int, int, bool]:
    """Combine live Wi-Fi AP clients (assoclist) and active wired LAN clients (IP neighbors)."""
    fast = runtime.fast.data or {}
    med = runtime.medium.data or {}
    leases = [l for l in (med.get("dhcp_leases", []) or []) if isinstance(l, dict)]
    lease_map = _dhcp_lookup_by_mac(runtime)
    neighbor_ips = _neighbor_ip_by_mac(runtime)

    ap_meta: dict[str, tuple[str, str]] = {}
    wifi_devs = {
        str(d.get("id") or d.get("name")): d
        for d in (
            (fast.get("wifi_devices", []) or []) + (med.get("wifi_devices_config", []) or [])
        )
        if isinstance(d, dict)
    }
    for wcfg in med.get("wifi_config", []) or []:
        if not isinstance(wcfg, dict) or str(wcfg.get("mode", "ap")).lower() != "ap":
            continue
        wid = str(wcfg.get("id") or "")
        if not wid:
            continue
        ssid = str(wcfg.get("ssid") or wid).strip()
        raw_dev = wcfg.get("device")
        radio = str(
            raw_dev[0] if isinstance(raw_dev, list) and raw_dev else (raw_dev or "")
        ).strip()
        band_info = wifi_devs.get(radio, {})
        band = (
            "5 GHz"
            if "5" in str(band_info.get("band") or radio) or radio == "radio1"
            else "2.4 GHz"
        )
        ap_meta[wid] = (ssid, band)

    has_live_source = False
    wifi_clients: list[dict[str, Any]] = []
    wifi_macs: set[str] = set()
    for row in fast.get("wifi_status", []) or []:
        if not isinstance(row, dict):
            continue
        if str(row.get("mode") or "ap").lower() != "ap":
            continue
        if "assoclist" in row or "clients" in row:
            has_live_source = True
        wid = str(row.get("id") or "")
        ssid, band = ap_meta.get(wid, (str(row.get("ssid") or wid), ""))
        for cl in _extract_assoclist_clients(row, lease_map, neighbor_ips):
            mac = cl["mac"]
            if mac in wifi_macs:
                continue
            wifi_macs.add(mac)
            runtime.known_wifi_macs.add(mac)
            entry = {**cl, "connection": "wifi"}
            if ssid:
                entry["ssid"] = ssid
            if band:
                entry["band"] = band
            wifi_clients.append(entry)

    # Build set of router's own MACs and exact LAN vs WAN Linux device names from interfaces_status
    own_macs: set[str] = set()
    slow_dev = (runtime.slow.data or {}).get("device_status", {}) if runtime.slow.data else {}
    if isinstance(slow_dev, dict):
        for v in slow_dev.values():
            m_own = _normalize_mac(v) if isinstance(v, str) else None
            if m_own:
                own_macs.add(m_own)

    lan_devs: set[str] = {"br-lan", "lan"}
    wan_devs: set[str] = set()
    for iface in fast.get("interfaces_status", []) or []:
        if not isinstance(iface, dict):
            continue
        iid = str(iface.get("id") or "").strip().lower()
        iname = str(iface.get("name") or "").strip().lower()
        area = str(iface.get("area_type") or "").strip().lower()
        devs = {
            str(iface.get(k) or "").strip().lower()
            for k in ("l3_device", "device", "ifname")
            if iface.get(k)
        }
        is_lan = iid == "lan" or iid.startswith("lan") or iname == "lan" or area == "lan"
        if is_lan:
            lan_devs.update(devs)
            if iid:
                lan_devs.add(iid)
        elif iid:
            wan_devs.update(devs)
            wan_devs.add(iid)
    wan_devs -= lan_devs

    # Active wired LAN neighbors (strictly LAN devices only — excludes upstream WAN/Wi-Fi gateways & STALE/FAILED)
    neighbors = [n for n in (med.get("ip_neighbors", []) or []) if isinstance(n, dict)]
    if neighbors:
        has_live_source = True
    wan_prefixes = ("wan", "mob", "wwan", "wlan", "phy", "wg", "tun", "rmnet", "qmimux", "usb", "lo")
    active_states = frozenset({"REACHABLE", "DELAY", "PROBE", "PERMANENT"})
    ipv4_re = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
    wired_clients: list[dict[str, Any]] = []
    wired_macs: set[str] = set()
    for nb in neighbors:
        dev = str(
            nb.get("dev") or nb.get("device") or nb.get("interface") or nb.get("ifname") or ""
        ).strip().lower()
        if dev:
            if dev in wan_devs or any(dev.startswith(p) for p in wan_prefixes):
                continue
            if dev not in lan_devs and not dev.startswith("br-lan") and not dev.startswith("lan"):
                continue
        mac = _normalize_mac(
            nb.get("lladdr")
            or nb.get("mac")
            or nb.get("macaddr")
            or nb.get("mac_address")
            or nb.get("hwaddr")
        )
        if (
            not mac
            or mac in own_macs
            or mac in wifi_macs
            or mac in runtime.known_wifi_macs
            or mac in wired_macs
        ):
            continue
        raw_state_val = nb.get("state") if nb.get("state") is not None else nb.get("status")
        if isinstance(raw_state_val, list):
            tokens = {str(t).strip().upper() for t in raw_state_val if str(t).strip()}
        elif raw_state_val is not None and str(raw_state_val).strip():
            tokens = {
                t.strip().upper()
                for t in re.split(r"[\s,|/]+", str(raw_state_val))
                if t.strip()
            }
        else:
            tokens = set()
        if tokens:
            if not (tokens & active_states):
                continue
        else:
            flags = str(nb.get("flags") or "").strip().lower()
            if flags in ("0x0", "incomplete", "failed"):
                continue
        ip = ""
        for ip_key in ("dst", "ip", "ip_address", "ipv4_address", "ip_addr", "ipaddr", "ipv4", "address"):
            val = nb.get(ip_key)
            if val and isinstance(val, str) and val.strip():
                ip = val.strip()
                break
        if not ip:
            for val in nb.values():
                if isinstance(val, str) and ipv4_re.match(val.strip()):
                    ip = val.strip()
                    break
        if ":" in ip:  # skip IPv6 link-local neighbor duplicates
            continue
        lease = lease_map.get(mac, {})
        resolved_ip = ip or lease.get("ip")
        if not resolved_ip:
            continue
        wired_macs.add(mac)
        wired_clients.append(
            {
                "hostname": lease.get("hostname") or str(nb.get("hostname") or "").strip() or "unknown",
                "ip": resolved_ip,
                "mac": mac,
                "connection": "wired",
            }
        )

    if has_live_source:
        combined = wifi_clients + wired_clients
        combined.sort(key=lambda c: (c.get("connection", ""), str(c.get("hostname") or "").lower(), str(c.get("ip") or "")))
        return combined, len(wifi_clients), len(wired_clients), len(leases), True

    # Fallback when router exposes neither AP assoclist nor IP neighbors
    fallback = [
        {
            "hostname": l.get("hostname", "unknown"),
            "ip": l.get("ipaddr") or l.get("ip"),
            "mac": _normalize_mac(l.get("macaddr") or l.get("mac")) or (l.get("macaddr") or l.get("mac")),
            "connection": "dhcp",
        }
        for l in leases
    ]
    return fallback, 0, 0, len(leases), False


class RutOSDhcpCountSensor(CoordinatorEntity, SensorEntity):
    """Live connected network clients (combines Wi-Fi AP clients + active wired LAN neighbors)."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:devices"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Network Clients Count"
        self._attr_unique_id = f"{prefix}_sensor_network_clients_count"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Also re-evaluate on fast polls so Wi-Fi joins/leaves reflect within 15s (zero extra API calls)
        self.async_on_remove(self._runtime.fast.async_add_listener(self._handle_coordinator_update))

    @property
    def native_value(self) -> int:
        clients, _, _, _, _ = _collect_live_network_clients(self._runtime)
        return len(clients)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        clients, wifi_cnt, wired_cnt, lease_cnt, is_live = _collect_live_network_clients(self._runtime)
        attrs: dict[str, Any] = {
            "wifi_count": wifi_cnt,
            "wired_count": wired_cnt,
            "dhcp_leases_count": lease_cnt,
            "live_detection": is_live,
            "clients": clients,
        }
        return attrs


class RutOSWifiApClientsSensor(CoordinatorEntity, SensorEntity):
    """Live connected client count for an individual Wi-Fi Access Point (from assoclist)."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:wifi-check"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        wifi_id: str,
        ssid: str,
        band: str,
    ) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._wifi_id = wifi_id
        self._ssid = ssid
        self._band = band
        self._attr_device_info = dev_info
        self._attr_name = f"Wi-Fi AP {ssid} ({band}) Clients" if band else f"Wi-Fi AP {ssid} Clients"
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", wifi_id)
        self._attr_unique_id = f"{prefix}_sensor_wifi_ap_{clean_id}_clients"

    def _ap_row(self) -> dict[str, Any]:
        for row in (self.coordinator.data or {}).get("wifi_status", []) or []:
            if isinstance(row, dict) and str(row.get("id") or "") == self._wifi_id:
                return row
        return {}

    def _clients(self) -> list[dict[str, Any]]:
        row = self._ap_row()
        if not row:
            return []
        clients = _extract_assoclist_clients(
            row, _dhcp_lookup_by_mac(self._runtime), _neighbor_ip_by_mac(self._runtime)
        )
        for cl in clients:
            if cl.get("mac"):
                self._runtime.known_wifi_macs.add(cl["mac"])
        return clients

    @property
    def native_value(self) -> int:
        return len(self._clients())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "ssid": self._ssid,
            "band": self._band,
            "interface": self._wifi_id,
            "clients": self._clients(),
        }


# ---------------------------------------------------------------------------
# Data Limit & Usage Sensors
# ---------------------------------------------------------------------------

class RutOSDataLimitMetricSensor(CoordinatorEntity, SensorEntity):
    """RutOS built-in Data Limit quota, usage, and percentage from /data_limit/status (bytes, *1024)."""

    _attr_has_entity_name = True

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        limit_id: str,
        iface_id: str,
        label: str,
        metric: str,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._limit_id = limit_id
        self._iface_id = iface_id
        self._metric = metric
        self._attr_device_info = dev_info
        if metric == "limit":
            self._attr_name = f"Cellular Data Limit {label}"
            self._attr_device_class = SensorDeviceClass.DATA_SIZE
            self._attr_native_unit_of_measurement = UnitOfInformation.MEBIBYTES
            self._attr_suggested_display_precision = 2
            self._attr_icon = "mdi:database-lock"
        elif metric == "used":
            self._attr_name = f"Cellular Data Used {label}"
            self._attr_device_class = SensorDeviceClass.DATA_SIZE
            self._attr_native_unit_of_measurement = UnitOfInformation.MEBIBYTES
            self._attr_suggested_display_precision = 2
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            self._attr_icon = "mdi:database-arrow-up"
        else:
            self._attr_name = f"Cellular Data Limit Used {label}"
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_suggested_display_precision = 1
            self._attr_icon = "mdi:gauge"
        self._attr_unique_id = f"{prefix}_sensor_cellular_datalimit_{limit_id}_{metric}"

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
    def native_value(self) -> float | None:
        entry = self._entry()
        if not entry:
            return None
        try:
            used = float(entry["data_used"]) if entry.get("data_used") is not None else None
        except (ValueError, TypeError):
            used = None
        try:
            limit = float(entry["data_limit"]) if entry.get("data_limit") is not None else None
        except (ValueError, TypeError):
            limit = None

        if self._metric == "used":
            return round(used / 1_048_576, 2) if used is not None else None
        if self._metric == "limit":
            return round(limit / 1_048_576, 2) if limit is not None else None
        if used is not None and limit and limit > 0:
            return round((used / limit) * 100.0, 1)
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if self._metric != "percent":
            return {}
        entry = self._entry()
        if not entry:
            return {}
        attrs: dict[str, Any] = {}
        if entry.get("interface") is not None:
            attrs["interface"] = entry["interface"]
        try:
            used = float(entry["data_used"]) if entry.get("data_used") is not None else None
            limit = float(entry["data_limit"]) if entry.get("data_limit") is not None else None
            if used is not None and limit is not None and limit > 0:
                attrs["remaining_mib"] = round(max(0.0, (limit - used) / 1_048_576), 1)
        except (ValueError, TypeError):
            pass
        period = entry.get("period") or entry.get("time_period")
        if period:
            attrs["period"] = str(period)
        return attrs


class RutOSDataLimitRenewalSensor(CoordinatorEntity, SensorEntity):
    """Next reset date/time timestamp for mobile data limit from /data_limit/status."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:calendar-sync"

    def __init__(
        self,
        coordinator,
        dev_info: DeviceInfo,
        prefix: str,
        limit_id: str,
        iface_id: str,
        label: str,
    ) -> None:
        super().__init__(coordinator)
        self._limit_id = limit_id
        self._iface_id = iface_id
        self._attr_device_info = dev_info
        self._attr_name = f"Cellular Data Limit Renewal {label}"
        self._attr_unique_id = f"{prefix}_sensor_cellular_datalimit_{limit_id}_renewal"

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
    def native_value(self) -> datetime | None:
        entry = self._entry()
        if not entry:
            return None
        reset = entry.get("due_reset_time")
        if reset is not None and reset != "":
            try:
                ts = float(reset)
                if ts > 0:
                    return datetime.fromtimestamp(ts, UTC)
            except (ValueError, TypeError, OSError):
                pass
        return None


def _extract_usage_rows(raw: Any) -> list[list[Any]] | None:
    if isinstance(raw, dict):
        raw = raw.get("usage")
    if not isinstance(raw, list):
        return None
    return [r for r in raw if isinstance(r, (list, tuple)) and len(r) >= 3]


def derive_modem_data_usage(raw: Any) -> tuple[float, float] | None:
    """Read /data_usage/day|month/status rows [timestamp, rx_bytes, tx_bytes]."""
    rows = _extract_usage_rows(raw)
    if rows is None:
        return None
    received = 0.0
    sent = 0.0
    for row in rows:
        try:
            received += float(row[1]) if row[1] is not None else 0.0
        except (ValueError, TypeError):
            pass
        try:
            sent += float(row[2]) if row[2] is not None else 0.0
        except (ValueError, TypeError):
            pass
    return received, sent


def derive_modem_data_usage_filtered(
    raw: Any,
    *,
    target_date: Any | None = None,
    target_year_month: tuple[int, int] | None = None,
) -> tuple[float, float] | None:
    """Sum [timestamp, rx, tx] rows matching a specific local date or (year, month)."""
    rows = _extract_usage_rows(raw)
    if rows is None:
        return None
    received = 0.0
    sent = 0.0
    for row in rows:
        try:
            ts = float(row[0])
            if ts <= 0:
                continue
            local_dt = dt_util.as_local(datetime.fromtimestamp(ts, UTC))
        except (ValueError, TypeError, OSError):
            continue
        if target_date is not None and local_dt.date() != target_date:
            continue
        if target_year_month is not None and (local_dt.year, local_dt.month) != target_year_month:
            continue
        try:
            received += float(row[1]) if row[1] is not None else 0.0
        except (ValueError, TypeError):
            pass
        try:
            sent += float(row[2]) if row[2] is not None else 0.0
        except (ValueError, TypeError):
            pass
    return received, sent


class RutOSModemDataUsageSensor(CoordinatorEntity, SensorEntity):
    """Total cellular modem data (received + sent) for Today, Yesterday, This Month, or Last Month."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_native_unit_of_measurement = UnitOfInformation.BYTES
    _attr_icon = "mdi:chart-timeline-variant"

    def __init__(
        self,
        coordinator,
        dev_info: DeviceInfo,
        prefix: str,
        period: str,
    ) -> None:
        super().__init__(coordinator)
        self._period = period  # "day", "yesterday", "month", "last_month"
        self._attr_device_info = dev_info
        if period == "day":
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            self._attr_name = "Cellular Data Used Today"
            self._attr_unique_id = f"{prefix}_sensor_cellular_data_used_today"
            self._attr_suggested_unit_of_measurement = UnitOfInformation.MEGABYTES
            self._attr_suggested_display_precision = 1
        elif period == "yesterday":
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_name = "Cellular Data Used Yesterday"
            self._attr_unique_id = f"{prefix}_sensor_cellular_data_used_yesterday"
            self._attr_suggested_unit_of_measurement = UnitOfInformation.MEGABYTES
            self._attr_suggested_display_precision = 1
        elif period == "last_month":
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_name = "Cellular Data Used Last Month"
            self._attr_unique_id = f"{prefix}_sensor_cellular_data_used_last_month"
            self._attr_suggested_unit_of_measurement = UnitOfInformation.GIGABYTES
            self._attr_suggested_display_precision = 2
        else:
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
            self._attr_name = "Cellular Data Used This Month"
            self._attr_unique_id = f"{prefix}_sensor_cellular_data_used_month"
            self._attr_suggested_unit_of_measurement = UnitOfInformation.GIGABYTES
            self._attr_suggested_display_precision = 2

    def _parsed(self) -> tuple[float, float] | None:
        du = (self.coordinator.data or {}).get("data_usage") or {}
        if not isinstance(du, dict):
            return None
        if self._period == "yesterday":
            yday = dt_util.now().date() - timedelta(days=1)
            raw = du.get("week") if du.get("week") is not None else du.get("month")
            return derive_modem_data_usage_filtered(raw, target_date=yday)
        if self._period == "last_month":
            now_local = dt_util.now()
            if now_local.month == 1:
                prev_ym = (now_local.year - 1, 12)
            else:
                prev_ym = (now_local.year, now_local.month - 1)
            return derive_modem_data_usage_filtered(du.get("year"), target_year_month=prev_ym)
        return derive_modem_data_usage(du.get(self._period))

    @property
    def native_value(self) -> float | None:
        parsed = self._parsed()
        if parsed is None:
            return None
        received, sent = parsed
        return received + sent

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        parsed = self._parsed()
        if parsed is None:
            return None
        received, sent = parsed
        return {
            "received_mb": round(received / 1_000_000, 1),
            "sent_mb": round(sent / 1_000_000, 1),
        }


# ---------------------------------------------------------------------------
# Modem & Cellular Sensors
# ---------------------------------------------------------------------------

class RutOSMobileThroughputSensor(CoordinatorEntity, SensorEntity):
    """Live cellular download/upload throughput (Mbit/s) derived from mob* interface byte deltas."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.DATA_RATE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfDataRate.MEGABITS_PER_SECOND

    def __init__(
        self, coordinator, dev_info: DeviceInfo, prefix: str, direction: str
    ) -> None:
        super().__init__(coordinator)
        self._direction = direction  # "dl" or "ul"
        self._attr_device_info = dev_info
        if direction == "dl":
            self._attr_name = "Cellular Download Speed"
            self._attr_unique_id = f"{prefix}_sensor_cellular_download_speed"
            self._attr_icon = "mdi:download-network-outline"
        else:
            self._attr_name = "Cellular Upload Speed"
            self._attr_unique_id = f"{prefix}_sensor_cellular_upload_speed"
            self._attr_icon = "mdi:upload-network-outline"
        self._prev_bytes: float | None = None
        self._prev_ts: float | None = None
        self._last_mbps: float = 0.0

    def _sum_mobile_bytes(self) -> float | None:
        statuses = (self.coordinator.data or {}).get("interfaces_status", [])
        key = "rx_bytes" if self._direction == "dl" else "tx_bytes"
        alt_key = "rxbytes" if self._direction == "dl" else "txbytes"
        seen_devs: set[str] = set()
        total = 0.0
        found = False
        for iface in statuses:
            if not isinstance(iface, dict):
                continue
            iid = str(iface.get("id") or iface.get("name") or "").lower()
            if not iid.startswith("mob"):
                continue
            # Avoid double-counting virtual _4/_6 sub-interfaces sharing the same l3_device
            dev_key = str(iface.get("l3_device") or iface.get("device") or re.sub(r"_[46]$", "", iid))
            if dev_key in seen_devs:
                continue
            raw_val = iface.get(key) if iface.get(key) is not None else iface.get(alt_key)
            if raw_val is None and isinstance(iface.get("statistics"), dict):
                raw_val = iface["statistics"].get(key)
            if raw_val is not None:
                try:
                    total += float(raw_val)
                    seen_devs.add(dev_key)
                    found = True
                except (ValueError, TypeError):
                    pass
        return total if found else None

    @property
    def native_value(self) -> float | None:
        cur_bytes = self._sum_mobile_bytes()
        cur_ts = (self.coordinator.data or {}).get("interfaces_ts") or time.monotonic()
        if cur_bytes is None:
            return None
        if self._prev_bytes is None or self._prev_ts is None:
            self._prev_bytes = cur_bytes
            self._prev_ts = cur_ts
            return 0.0
        dt = cur_ts - self._prev_ts
        if dt > 0.5:
            delta = cur_bytes - self._prev_bytes
            if delta >= 0:
                self._last_mbps = round((delta * 8.0) / (dt * 1_000_000.0), 2)
            else:
                self._last_mbps = 0.0
            self._prev_bytes = cur_bytes
            self._prev_ts = cur_ts
        return self._last_mbps


class RutOSWireGuardStatusSensor(CoordinatorEntity, SensorEntity):
    """Live WireGuard tunnel status (up/down) with traffic & handshake attributes."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:vpn"

    def __init__(
        self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str, wg_id: str
    ) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._wg_id = wg_id
        self._attr_device_info = dev_info
        self._attr_name = f"WireGuard {wg_id} Status"
        self._attr_unique_id = f"{prefix}_sensor_wireguard_{wg_id}_status"

    def _iface(self) -> dict[str, Any]:
        return find_interface_status(
            (self.coordinator.data or {}).get("interfaces_status", []), self._wg_id
        )

    def _wg_entry(self) -> dict[str, Any]:
        med = self._runtime.medium.data or {}
        for item in med.get("wg_status", []) or []:
            if isinstance(item, dict) and self._wg_id in (
                str(item.get("id") or ""),
                str(item.get("name") or ""),
                str(item.get("interface") or ""),
            ):
                return item
        return {}

    @property
    def native_value(self) -> str:
        iface = self._iface()
        if iface:
            is_up = iface.get("up") is True or iface.get("is_up") is True or str(
                iface.get("state") or iface.get("status") or ""
            ).lower() in ("up", "running")
            return "up" if is_up else "down"
        wg = self._wg_entry()
        if wg:
            is_up = wg.get("up") is True or str(wg.get("status") or "").lower() in ("up", "running", "connected")
            return "up" if is_up else "down"
        return "down"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        iface = self._iface()
        wg = self._wg_entry()
        attrs: dict[str, Any] = {}
        rx = iface.get("rx_bytes") if iface.get("rx_bytes") is not None else wg.get("rx_bytes")
        tx = iface.get("tx_bytes") if iface.get("tx_bytes") is not None else wg.get("tx_bytes")
        if rx is not None:
            try:
                attrs["rx_mb"] = round(float(rx) / 1_048_576, 1)
            except (ValueError, TypeError):
                pass
        if tx is not None:
            try:
                attrs["tx_mb"] = round(float(tx) / 1_048_576, 1)
            except (ValueError, TypeError):
                pass
        addrs = iface.get("ipaddrs") or iface.get("ipv4-address") or iface.get("ipv4_address")
        if isinstance(addrs, list) and addrs:
            first = addrs[0]
            attrs["ip_address"] = first.get("address") if isinstance(first, dict) else str(first)
        if wg.get("latest_handshake") is not None:
            attrs["latest_handshake"] = wg["latest_handshake"]
        if wg.get("endpoint") is not None:
            attrs["endpoint"] = wg["endpoint"]
        return attrs


def detect_vpn_instances(runtime: RutOSRuntimeData) -> list[dict[str, Any]]:
    """Return configured OpenVPN, Tailscale, IPsec, SSTP, and ZeroTier instances."""
    med = runtime.medium.data or {}
    vpn_configs = med.get("vpn_configs") if isinstance(med.get("vpn_configs"), dict) else {}
    instances: list[dict[str, Any]] = []
    generic_ids = frozenset({"settings", "default", "general", "config", "main", "1"})

    for fam in VPN_FAMILIES:
        raw_cfgs = vpn_configs.get(fam.key) or []
        valid = [c for c in raw_cfgs if isinstance(c, dict) and c.get("id")]
        for cfg in valid:
            inst_id = str(cfg["id"]).strip()
            inst_name = str(cfg.get("name") or "").strip()
            disp = inst_name or inst_id
            if len(valid) == 1 and disp.lower() in (generic_ids | {fam.key}):
                label = fam.label
            else:
                label = f"{fam.label} {disp}"
            instances.append(
                {
                    "family": fam.key,
                    "family_label": fam.label,
                    "id": inst_id,
                    "name": inst_name,
                    "label": label,
                    "enable_key": fam.enable_key,
                }
            )
    return instances


def _extract_vpn_ip(row: dict[str, Any]) -> str | None:
    """Extract an IP address from a RutOS VPN status row across all protocols."""
    for ip_key in (
        "ip",
        "ipaddr",
        "ip_address",
        "tailscale_ip",
        "local_ip",
        "address",
        "assigned_addresses",
        "ip_addresses",
        "ips",
    ):
        val = row.get(ip_key)
        if isinstance(val, list) and val:
            first = val[0]
            if isinstance(first, dict):
                first = first.get("address") or first.get("ip") or ""
            text = str(first).strip()
            if text:
                return text.split("/")[0]
        elif isinstance(val, str) and val.strip():
            return val.strip().split(",")[0].strip().split("/")[0]
    return None


def _resolve_vpn_interface_fallback(
    runtime: RutOSRuntimeData, family: str, instance_id: str, instance_name: str = ""
) -> dict[str, Any]:
    """Fallback to /interfaces/status when a VPN status endpoint omits per-instance details."""
    fast = runtime.fast.data or {}
    statuses = fast.get("interfaces_status") or []
    if not isinstance(statuses, list):
        return {}

    wanted = {
        str(x).strip().lower()
        for x in (instance_id, instance_name)
        if x and str(x).strip()
    }
    for iface in statuses:
        if not isinstance(iface, dict):
            continue
        iid = str(iface.get("id") or "").strip().lower()
        name = str(iface.get("name") or "").strip().lower()
        dev = str(iface.get("device") or iface.get("l3_device") or iface.get("ifname") or "").strip().lower()
        proto = str(iface.get("proto") or "").strip().lower()
        matched = False
        if family == "zerotier":
            matched = (
                dev.startswith("zt")
                or iid.startswith("zt")
                or "zerotier" in iid
                or "zerotier" in proto
                or bool(wanted & {iid, name, dev})
            )
        elif wanted and (wanted & {iid, name, dev}):
            matched = True
        if not matched:
            continue

        is_up = (
            iface.get("up") is True
            or iface.get("is_up") is True
            or str(iface.get("state") or "").strip().lower() in ("up", "running")
        )
        ip = None
        for addr_key in ("ipv4-address", "ipv4_address", "ipv6-address", "ipv6_address"):
            arr = iface.get(addr_key)
            if isinstance(arr, list) and arr:
                first = arr[0]
                if isinstance(first, dict) and first.get("address"):
                    ip = str(first["address"]).split("/")[0]
                    break
                if isinstance(first, str) and first.strip():
                    ip = first.strip().split("/")[0]
                    break
        if is_up or ip:
            res: dict[str, Any] = {"up": True}
            if ip:
                res["ip_address"] = ip
            return res
    return {}


def resolve_vpn_status_row(
    runtime: RutOSRuntimeData, family: str, instance_id: str, instance_name: str = ""
) -> dict[str, Any]:
    """Match a VPN instance to its runtime status row across all RutOS response shapes."""
    med = runtime.medium.data or {}
    vpn_cfgs = (med.get("vpn_configs") or {}).get(family) or []
    status = (med.get("vpn_statuses") or {}).get(family)
    cfg_ids = [str(c["id"]) for c in vpn_cfgs if isinstance(c, dict) and c.get("id")]

    cfg_row: dict[str, Any] = {}
    for c in vpn_cfgs:
        if isinstance(c, dict) and str(c.get("id") or "") == instance_id:
            cfg_row = c
            break

    candidate_keys: list[str] = []
    for k in (
        instance_id,
        instance_name,
        cfg_row.get("network_id"),
        cfg_row.get("nwid"),
        cfg_row.get("network"),
        cfg_row.get("name"),
    ):
        ks = str(k or "").strip()
        if ks and ks not in candidate_keys:
            candidate_keys.append(ks)
    candidate_keys_low = {k.lower() for k in candidate_keys}

    rows: dict[str, dict[str, Any]] = {}
    items: list[dict[str, Any]] = []
    parent_meta: dict[str, Any] = {}

    if isinstance(status, dict):
        # Some RutOS endpoints (e.g. ZeroTier) return {online, version, networks: [...]}
        nested_list = None
        for list_key in ("networks", "instances", "tunnels", "connections"):
            val = status.get(list_key)
            if isinstance(val, list) and any(isinstance(x, dict) for x in val):
                nested_list = [x for x in val if isinstance(x, dict)]
                parent_meta = {
                    k: v for k, v in status.items() if k != list_key and not isinstance(v, (list, dict))
                }
                break

        if nested_list is not None:
            items = [{**parent_meta, **x} for x in nested_list]
        elif status and all(isinstance(v, dict) for v in status.values()):
            rows = {str(k): v for k, v in status.items()}
            items = list(rows.values())
        elif status:
            if len(cfg_ids) == 1:
                rows = {cfg_ids[0]: status}
            items = [status]
    elif isinstance(status, list):
        items = [x for x in status if isinstance(x, dict)]

    if items:
        for item in items:
            for id_key in ("id", "name", "nwid", "network_id", "network", "instance"):
                val = str(item.get(id_key) or "").strip()
                if val and val not in rows:
                    rows[val] = item
        if len(items) == len(cfg_ids):
            for cid, item in zip(cfg_ids, items):
                rows.setdefault(cid, item)

    for k in candidate_keys:
        if k in rows:
            return rows[k]
    for rk, rv in rows.items():
        if rk.lower() in candidate_keys_low:
            return rv
    if len(items) == 1 and len(cfg_ids) == 1:
        return items[0]
    if parent_meta and len(cfg_ids) == 1:
        return parent_meta
    return {}


class RutOSVpnStatusSensor(CoordinatorEntity, SensorEntity):
    """Live tunnel status sensor for OpenVPN, Tailscale, IPsec, SSTP, and ZeroTier."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:vpn"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        dev_info: DeviceInfo,
        prefix: str,
        family: str,
        instance_id: str,
        instance_name: str,
        label: str,
        enable_key: str,
    ) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._family = family
        self._instance_id = instance_id
        self._instance_name = instance_name
        self._enable_key = enable_key
        self._attr_device_info = dev_info
        self._attr_name = f"{label} Status"
        clean_id = re.sub(r"[^a-zA-Z0-9_-]", "_", instance_id)
        self._attr_unique_id = f"{prefix}_sensor_{family}_{clean_id}_status"

    def _cfg(self) -> dict[str, Any]:
        cfgs = ((self.coordinator.data or {}).get("vpn_configs") or {}).get(self._family) or []
        for c in cfgs:
            if isinstance(c, dict) and str(c.get("id") or "") == self._instance_id:
                return c
        return {}

    def _row(self) -> dict[str, Any]:
        row = resolve_vpn_status_row(
            self._runtime, self._family, self._instance_id, self._instance_name
        )
        if row:
            return row
        return _resolve_vpn_interface_fallback(
            self._runtime, self._family, self._instance_id, self._instance_name
        )

    @staticmethod
    def _parse_bool_flag(val: Any) -> bool | None:
        if isinstance(val, bool):
            return val
        if isinstance(val, (int, float)):
            return bool(val)
        if isinstance(val, str):
            low = val.strip().lower()
            if low in ("1", "true", "yes", "on", "up", "online", "connected", "running", "active", "ok"):
                return True
            if low in ("0", "false", "no", "off", "down", "offline", "disconnected", "stopped", "inactive"):
                return False
        return None

    @property
    def native_value(self) -> str | None:
        cfg = self._cfg()
        if cfg:
            raw_en = cfg.get(self._enable_key)
            if raw_en is None:
                raw_en = cfg.get("enabled") if "enabled" in cfg else cfg.get("enable")
            if raw_en is not None and str(raw_en).strip().lower() in ("0", "false", "no", "off"):
                return "down"

        row = self._row()
        if not row:
            return None

        raw = str(
            row.get("status")
            or row.get("state")
            or row.get("connection_state")
            or row.get("conn_state")
            or ""
        ).strip()
        if not raw:
            saw_false = False
            for flag_key in ("up", "connected", "running", "online", "active", "is_up"):
                if flag_key in row:
                    parsed = self._parse_bool_flag(row.get(flag_key))
                    if parsed is True:
                        return "up"
                    if parsed is False:
                        saw_false = True
            if _extract_vpn_ip(row):
                return "up"
            if saw_false:
                return "down"
            return None

        low = raw.lower()
        words = set(re.findall(r"[a-z]+", low))
        if words & {"disconnected", "stopped", "inactive", "down", "disabled", "off", "failed", "error", "offline", "denied"}:
            return "down"
        if words & {"connecting", "reconnecting", "starting", "initializing", "requesting"}:
            return "connecting"
        if words & {"connected", "running", "active", "up", "established", "installed", "online", "ok"}:
            return "up"
        return low

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        row = self._row()
        attrs: dict[str, Any] = {
            "protocol": VPN_FAMILY_MAP[self._family].label,
            "instance_id": self._instance_id,
        }
        raw = row.get("status") or row.get("state") or row.get("connection_state") or row.get("conn_state")
        if raw is not None and str(raw).strip():
            attrs["raw_status"] = str(raw).strip()
        elif row.get("online") is not None:
            attrs["raw_status"] = "online" if self._parse_bool_flag(row.get("online")) else "offline"
        ip = _extract_vpn_ip(row)
        if ip:
            attrs["ip_address"] = ip
        for src, dst in (("rx", "rx_mb"), ("rx_bytes", "rx_mb"), ("tx", "tx_mb"), ("tx_bytes", "tx_mb")):
            if dst not in attrs and row.get(src) is not None:
                try:
                    attrs[dst] = round(float(row[src]) / 1_048_576, 1)
                except (ValueError, TypeError):
                    pass
        if row.get("clients_connected") is not None:
            attrs["clients_connected"] = row["clients_connected"]
        if row.get("version"):
            attrs["version"] = str(row["version"])
        peers = row.get("peers")
        if isinstance(peers, dict):
            if peers.get("online") is not None:
                attrs["peers_online"] = peers["online"]
            if peers.get("total") is not None:
                attrs["peers_total"] = peers["total"]
        return attrs


class RutOSNetworkRegistrationSensor(CoordinatorEntity, SensorEntity):
    """Cellular network registration state from /modems/status (operator_state / netstate)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:earth"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Network Registration"
        self._attr_unique_id = f"{prefix}_sensor_cellular_network_registration"

    @property
    def native_value(self) -> str | None:
        modems = self.coordinator.data.get("modems", []) if self.coordinator.data else []
        if not modems:
            return None
        m = modems[0]
        raw = m.get("operator_state") or m.get("netstate")
        if raw is None:
            return None
        text = str(raw).strip()
        return text or None


class RutOSModemTemperatureSensor(CoordinatorEntity, SensorEntity):
    """Cellular modem temperature in °C from /modems/status (handles tenths of a degree)."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:thermometer"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Modem Temperature"
        self._attr_unique_id = f"{prefix}_sensor_cellular_modem_temperature"

    @property
    def native_value(self) -> float | None:
        modems = self.coordinator.data.get("modems", []) if self.coordinator.data else []
        if not modems:
            return None
        raw = modems[0].get("temperature")
        if raw is None or isinstance(raw, bool):
            return None
        try:
            val = float(raw)
        except (ValueError, TypeError):
            return None
        if abs(val) > 150:
            val = val / 10.0
        return round(val, 1)


class RutOSActiveSimSensor(CoordinatorEntity, SensorEntity):
    """Active SIM friendly interface name resolved from RutOS WebUI configuration."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:sim"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Active SIM"
        self._attr_unique_id = f"{prefix}_sensor_cellular_active_sim"

    def _active_slot(self) -> tuple[str | None, dict[str, Any] | None]:
        data = self.coordinator.data or {}
        modems = data.get("modems", []) or []
        if not modems or not isinstance(modems[0], dict):
            return None, None
        m = modems[0]
        pos: str | None = None
        for key in ("active_sim", "sim_slot", "sim", "primary_sim"):
            val = m.get(key)
            if val is not None and str(val).strip() != "":
                match = re.search(r"\d+", str(val))
                pos = match.group(0) if match else str(val).strip()
                break
        if pos is None:
            pos = "1"

        matched_sim: dict[str, Any] | None = None
        for sim in data.get("sim_cards_config", []) or []:
            if not isinstance(sim, dict):
                continue
            sim_pos = str(sim.get("position") or sim.get("slot") or "").strip()
            if not sim_pos and sim.get("id"):
                sm = re.search(r"\d+", str(sim["id"]))
                sim_pos = sm.group(0) if sm else ""
            if sim_pos == pos:
                matched_sim = sim
                break
        return pos, matched_sim

    @property
    def native_value(self) -> str | None:
        pos, sim = self._active_slot()
        if pos is None:
            return None
        return resolve_sim_label(self._runtime, sim or {"position": pos})

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        pos, sim = self._active_slot()
        if pos is None:
            return {}
        attrs: dict[str, Any] = {"slot": int(pos) if pos.isdigit() else pos}
        if sim and sim.get("id"):
            attrs["sim_id"] = str(sim["id"])

        data = self.coordinator.data or {}
        modems = data.get("modems", []) or []
        m = modems[0] if (modems and isinstance(modems[0], dict)) else {}
        modem_id = str(m.get("id") or m.get("modem_id") or "").strip()
        if modem_id:
            attrs["modem_id"] = modem_id
        for k in ("apn", "pdn_apn"):
            val = m.get(k)
            if val not in (None, "", "N/A"):
                attrs["apn"] = str(val).strip()
                break
        if "apn" not in attrs:
            for cfg in data.get("interfaces_config", []) or []:
                if not isinstance(cfg, dict):
                    continue
                iid = str(cfg.get("id") or "").lower()
                if not iid.startswith("mob"):
                    continue
                cfg_sim = str(cfg.get("sim") or "").strip()
                if cfg_sim == pos or f"s{pos}" in iid:
                    apn = cfg.get("apn")
                    if apn not in (None, ""):
                        attrs["apn"] = str(apn).strip()
                        break
        return attrs


class RutOSModemFieldSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        dev_info: DeviceInfo,
        prefix: str,
        key: str,
        name: str,
        candidates: list[str],
        icon: str,
        include_ca: bool = False,
    ) -> None:
        super().__init__(coordinator)
        self._candidates = candidates
        self._include_ca = include_ca
        self._attr_device_info = dev_info
        self._attr_name = name
        self._attr_unique_id = f"{prefix}_sensor_cellular_{key}"
        self._attr_icon = icon

    @property
    def native_value(self) -> Any:
        modems = self.coordinator.data.get("modems", [])
        if not modems:
            return None
        m = modems[0]
        for c in self._candidates:
            if c in m and m[c] not in (None, ""):
                return m[c]
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self._include_ca:
            return {}
        modems = self.coordinator.data.get("modems", [])
        if not modems:
            return {}
        m = modems[0]
        ca = m.get("ca_info") or m.get("cells") or m.get("secondary_cells")
        return {"carrier_aggregation": ca} if ca else {}


class RutOSModemMetricSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        coordinator,
        dev_info: DeviceInfo,
        prefix: str,
        key: str,
        name: str,
        candidates: list[str],
        unit: str | None,
        dev_class: SensorDeviceClass | None,
        include_ca: bool = False,
    ) -> None:
        super().__init__(coordinator)
        self._candidates = candidates
        self._include_ca = include_ca
        self._attr_device_info = dev_info
        self._attr_name = name
        self._attr_unique_id = f"{prefix}_sensor_cellular_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = dev_class

    @property
    def native_value(self) -> float | None:
        modems = self.coordinator.data.get("modems", [])
        if not modems:
            return None
        m = modems[0]
        for c in self._candidates:
            if c in m and m[c] not in (None, ""):
                try:
                    return round(float(m[c]), 1)
                except (ValueError, TypeError):
                    return None
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self._include_ca:
            return {}
        modems = self.coordinator.data.get("modems", [])
        if not modems:
            return {}
        m = modems[0]
        ca = m.get("ca_info") or m.get("cells") or m.get("secondary_cells")
        if not isinstance(ca, list):
            return {}
        return {
            f"cell_{idx + 1}_{self._candidates[0]}": cell.get(self._candidates[0])
            for idx, cell in enumerate(ca)
            if isinstance(cell, dict) and self._candidates[0] in cell
        }


# ---------------------------------------------------------------------------
# GPS Sensors
# ---------------------------------------------------------------------------

GPS_FIX_MAX_AGE_SECONDS = 30


def has_gps_support(runtime: RutOSRuntimeData) -> bool:
    """Return True if the router exposes GPS position data or GPS service config."""
    fast_gps = (runtime.fast.data or {}).get("gps")
    med_gps_cfg = (runtime.medium.data or {}).get("gps_config")
    return bool(fast_gps or med_gps_cfg)


def is_gps_config_disabled(gps_cfg: dict[str, Any] | None) -> bool:
    """Return True when GPS config explicitly reports GNSS disabled."""
    if not isinstance(gps_cfg, dict) or not gps_cfg:
        return False
    for key in ("enabled", "enable", "gps_enabled", "gnss_enabled"):
        if key in gps_cfg:
            val = gps_cfg.get(key)
            if isinstance(val, bool):
                return not val
            return str(val).strip().lower() in ("0", "false", "no", "off")
    return False


def _parse_gps_fix_time(gps: dict[str, Any]) -> datetime | None:
    """Parse GPS fix timestamp from /gps/position/status with local/UTC timezone correction."""
    now_utc = dt_util.utcnow()
    local_tz = dt_util.now().tzinfo or dt_util.DEFAULT_TIME_ZONE

    def _normalize(dt_val: datetime) -> datetime:
        # RutOS may return naive router-local timestamps or local-shifted Unix epochs.
        # If > 60s ahead of UTC now, re-interpret wall-clock time in Home Assistant local TZ.
        if (dt_val - now_utc).total_seconds() > 60:
            local_dt = dt_val.replace(tzinfo=local_tz)
            return local_dt.astimezone(UTC)
        return dt_val.astimezone(UTC)

    for key in ("utc_timestamp", "timestamp", "fix_time", "date_iso_8601", "date"):
        val = gps.get(key)
        if val in (None, "", 0, "0"):
            continue
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            if val > 1_000_000_000:
                return _normalize(datetime.fromtimestamp(float(val), tz=UTC))
            continue
        text = str(val).strip()
        if not text:
            continue
        try:
            num = float(text)
            if num > 1_000_000_000:
                return _normalize(datetime.fromtimestamp(num, tz=UTC))
            continue
        except ValueError:
            pass
        parsed = dt_util.parse_datetime(text)
        if parsed is not None:
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=local_tz)
            return _normalize(parsed)
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
            try:
                parsed = datetime.strptime(text, fmt).replace(tzinfo=local_tz)
                return _normalize(parsed)
            except ValueError:
                continue
    return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two WGS84 coordinates."""
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def extract_valid_gps(gps: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return normalized GPS coordinates only when the router has a fresh, valid fix."""
    if not isinstance(gps, dict) or not gps:
        return None
    raw_fix = str(gps.get("fix_status") or gps.get("status") or gps.get("fix") or "").strip()
    if raw_fix.lower() in ("", "0", "none", "no fix", "invalid", "false"):
        return None
    try:
        lat = float(gps.get("latitude") if gps.get("latitude") is not None else gps.get("lat"))
        lon = float(
            gps.get("longitude")
            if gps.get("longitude") is not None
            else (gps.get("lon") if gps.get("lon") is not None else gps.get("lng"))
        )
    except (ValueError, TypeError):
        return None
    if (lat == 0.0 and lon == 0.0) or abs(lat) > 90.0 or abs(lon) > 180.0:
        return None

    sats_val: int | None = None
    sats = gps.get("satellites") if gps.get("satellites") is not None else gps.get("sat_count")
    if sats is not None:
        try:
            sats_val = int(float(sats))
            if sats_val < 3:
                return None
        except (ValueError, TypeError):
            pass

    if gps.get("_stale_by_polls"):
        return None

    fix_time = _parse_gps_fix_time(gps)
    if fix_time is not None and (dt_util.utcnow() - fix_time).total_seconds() > GPS_FIX_MAX_AGE_SECONDS:
        return None

    def _opt_float(*keys: str) -> float | None:
        for k in keys:
            val = gps.get(k)
            if val not in (None, ""):
                try:
                    return float(val)
                except (ValueError, TypeError):
                    m = re.search(r"-?\d+(?:[.,]\d+)?", str(val))
                    if m:
                        try:
                            return float(m.group(0).replace(",", "."))
                        except ValueError:
                            pass
        return None

    return {
        "latitude": lat,
        "longitude": lon,
        "accuracy": _opt_float("accuracy", "hdop"),
        "altitude": _opt_float("altitude", "alt", "elevation"),
        "satellites": sats_val,
        "fix_time": fix_time,
    }


def parse_coordinate(raw: Any, is_lat: bool = True) -> float | None:
    """Parse lat/lon in decimal degrees or DMS/DDM (supports dot/comma, +/-, ° ' \", N/S/E/W)."""
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None

    # 1. Try DMS / DDM format: e.g. 48°51'24"N, 48° 51' 24.5'' N, -33°52.1'
    dms_match = re.match(
        r"^\s*([+-]?)\s*(\d+(?:[.,]\d+)?)\s*[°º]\s*"
        r"(?:(\d+(?:[.,]\d+)?)\s*['′’])?\s*"
        r"(?:(\d+(?:[.,]\d+)?)\s*(?:\"|''|″|”))?\s*"
        r"([NSEWnsew]?)\s*$",
        text,
    )
    if dms_match and (dms_match.group(3) is not None or dms_match.group(4) is not None):
        sign_str, deg_s, min_s, sec_s, hemi = dms_match.groups()
        try:
            deg = float(deg_s.replace(",", "."))
            mins = float(min_s.replace(",", ".")) if min_s else 0.0
            secs = float(sec_s.replace(",", ".")) if sec_s else 0.0
        except ValueError:
            return None
        if mins >= 60.0 or secs >= 60.0:
            return None
        val = deg + (mins / 60.0) + (secs / 3600.0)
        if sign_str == "-" or hemi.upper() in ("S", "W"):
            val = -abs(val)
        limit = 90.0 if is_lat else 180.0
        return round(val, 6) if abs(val) <= limit else None

    # 2. Decimal degrees: e.g. 48.8566, 48,8566, -33.8688, 48.8566° N
    hemi = ""
    m_hemi = re.search(r"([NSEWnsew])\s*$", text)
    if m_hemi:
        hemi = m_hemi.group(1).upper()
        text = text[: m_hemi.start()].strip()
    text = text.replace("°", "").replace("º", "").replace(",", ".").replace(" ", "")
    try:
        val = float(text)
    except ValueError:
        return None
    if hemi in ("S", "W") and val > 0:
        val = -val
    limit = 90.0 if is_lat else 180.0
    if abs(val) > limit:
        return None
    return val


class RutOSGpsDistanceFromHomeSensor(CoordinatorEntity, SensorEntity):
    """Distance in km from configured Home Base (or HA Home Zone if left blank)."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfLength.KILOMETERS
    _attr_icon = "mdi:map-marker-distance"

    def __init__(
        self,
        coordinator,
        entry: ConfigEntry,
        dev_info: DeviceInfo,
        prefix: str,
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = dev_info
        self._attr_name = "GPS Distance from Home Base"
        self._attr_unique_id = f"{prefix}_sensor_gps_distance_from_home"
        self._last_valid: dict[str, Any] | None = None

    def _home_coords(self) -> tuple[float, float, str] | None:
        lat = parse_coordinate(self._entry.options.get(CONF_HOME_BASE_LAT), is_lat=True)
        lon = parse_coordinate(self._entry.options.get(CONF_HOME_BASE_LON), is_lat=False)
        if lat is not None and lon is not None:
            return (lat, lon, "configured")
        if self.hass and self.hass.config.latitude is not None and self.hass.config.longitude is not None:
            return (float(self.hass.config.latitude), float(self.hass.config.longitude), "home_zone")
        return None

    @property
    def native_value(self) -> float | None:
        gps = (self.coordinator.data or {}).get("gps", {})
        fresh = extract_valid_gps(gps)
        if fresh is not None:
            self._last_valid = fresh
        pos = fresh or self._last_valid
        home = self._home_coords()
        if not pos or not home:
            return None
        return round(haversine_km(pos["latitude"], pos["longitude"], home[0], home[1]), 2)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        home = self._home_coords()
        if not home:
            return {}
        return {
            "home_base_latitude": home[0],
            "home_base_longitude": home[1],
            "home_base_source": home[2],
        }


class RutOSGpsFixStatusSensor(CoordinatorEntity, SensorEntity):
    """GPS fix status sensor that verifies fix freshness (detects stale cached fixes)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:crosshairs-gps"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "GPS Fix Status"
        self._attr_unique_id = f"{prefix}_sensor_gps_fix_status"

    @property
    def native_value(self) -> str:
        gps = (self.coordinator.data or {}).get("gps", {})
        if not isinstance(gps, dict) or not gps:
            return "No Fix"

        gps_cfg = (self._runtime.medium.data or {}).get("gps_config", {})
        if is_gps_config_disabled(gps_cfg) and not gps.get("_fix_advanced"):
            return "No Fix"

        raw_fix = str(gps.get("fix_status") or gps.get("status") or gps.get("fix") or "").strip()
        if raw_fix.lower() in ("", "0", "none", "no fix", "invalid", "false"):
            return "No Fix"

        # Verify coordinates and satellites aren't zeroed
        try:
            lat = float(gps.get("latitude") or gps.get("lat") or 0)
            lon = float(gps.get("longitude") or gps.get("lon") or gps.get("lng") or 0)
            if lat == 0.0 and lon == 0.0:
                return "No Fix"
        except (ValueError, TypeError):
            return "No Fix"

        sats = gps.get("satellites") if gps.get("satellites") is not None else gps.get("sat_count")
        if sats is not None:
            try:
                if int(float(sats)) < 3:
                    return "No Fix"
            except (ValueError, TypeError):
                pass

        # Detect lost GPS signal via 3 identical fix_time polls (clock-skew proof) or >30s age
        if gps.get("_stale_by_polls"):
            return "No Fix"

        fix_time = _parse_gps_fix_time(gps)
        if fix_time is not None:
            age_sec = (dt_util.utcnow() - fix_time).total_seconds()
            if age_sec > GPS_FIX_MAX_AGE_SECONDS:
                return "No Fix"

        fix_map = {"1": "Fix", "2": "2D Fix", "3": "3D Fix"}
        return fix_map.get(raw_fix, raw_fix)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        gps = (self.coordinator.data or {}).get("gps", {})
        if not isinstance(gps, dict):
            return {}
        raw_fix = gps.get("fix_status") or gps.get("status") or gps.get("fix")
        return {"raw_fix_status": raw_fix} if raw_fix is not None else {}


class RutOSGpsSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        dev_info: DeviceInfo,
        prefix: str,
        key: str,
        name: str,
        candidates: list[str],
        unit: str | None,
        icon: str,
        state_class: SensorStateClass | None = None,
        as_int: bool = False,
    ) -> None:
        super().__init__(coordinator)
        self._candidates = candidates
        self._as_int = as_int
        self._attr_device_info = dev_info
        self._attr_name = name
        self._attr_unique_id = f"{prefix}_sensor_gps_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state_class
        self._attr_icon = icon

    @property
    def native_value(self) -> Any:
        gps = self.coordinator.data.get("gps", {})
        for c in self._candidates:
            if c in gps and gps[c] not in (None, ""):
                val = gps[c]
                if self._as_int:
                    try:
                        return int(float(val))
                    except (ValueError, TypeError):
                        return None
                if self._attr_native_unit_of_measurement is not None:
                    try:
                        return round(float(val), 6)
                    except (ValueError, TypeError):
                        return None
                return val
        return None


# ---------------------------------------------------------------------------
# Wi-Fi Client & Captive Portal Sensors
# ---------------------------------------------------------------------------

class RutOSWifiClientSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        dev_info: DeviceInfo,
        prefix: str,
        field: str,
        name: str,
        unit: str | None,
        icon: str,
        dev_class: SensorDeviceClass | None = None,
    ) -> None:
        super().__init__(coordinator)
        self._field = field
        self._attr_device_info = dev_info
        self._attr_name = name
        self._attr_unique_id = f"{prefix}_sensor_wifi_client_{field}"
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._attr_device_class = dev_class
        self._connecting_since: float | None = None

    @staticmethod
    def _is_sta_connected(sta: dict[str, Any]) -> bool:
        raw_status = str(sta.get("status") or sta.get("state") or "").strip().lower()
        if "error" in raw_status or raw_status in (
            "disconnected",
            "down",
            "idle",
            "disabled",
            "inactive",
        ):
            return False

        wpa = str(sta.get("wpa_state") or "").strip().upper()
        if wpa:
            return wpa == "COMPLETED"

        # If wpa_state is absent, require up=True AND real signal (<0 dBm) or bitrate (>0)
        if sta.get("up") is False:
            return False
        bssid = str(sta.get("bssid") or "").strip().lower()
        if bssid in ("00:00:00:00:00:00", "00-00-00-00-00-00"):
            return False
        sig = sta.get("signal")
        has_real_signal = False
        if sig is not None:
            try:
                has_real_signal = float(sig) < 0
            except (ValueError, TypeError):
                pass
        br = RutOSWifiClientSensor._parse_bitrate(sta)
        has_real_bitrate = br is not None and br > 0
        return bool(sta.get("ssid") and (has_real_signal or has_real_bitrate))

    def _sta_failure_state(self, stas: list[dict[str, Any]]) -> str:
        error_keywords = ("error", "fail", "wrong", "denied", "auth")
        for w in stas:
            for key in ("status", "state", "error", "status_message", "reason"):
                val = str(w.get(key) or "").strip().lower()
                if val and any(kw in val for kw in error_keywords):
                    self._connecting_since = None
                    return "Error"

        connecting_states = (
            "4WAY_HANDSHAKE",
            "GROUP_HANDSHAKE",
            "ASSOCIATING",
            "AUTHENTICATING",
            "SCANNING",
        )
        is_attempting = any(
            str(w.get("wpa_state") or "").strip().upper() in connecting_states
            for w in stas
        )
        if is_attempting:
            now = time.monotonic()
            if self._connecting_since is None:
                self._connecting_since = now
                return "Connecting"
            # If still failing handshake/scanning after 25s (e.g. wrong password), report Error
            if now - self._connecting_since >= 25.0:
                return "Error"
            return "Connecting"

        self._connecting_since = None
        return "Disconnected"

    @staticmethod
    def _detect_band(sta: dict[str, Any]) -> str | None:
        band_str = str(sta.get("band") or "")
        if "5" in band_str:
            return "5 GHz"
        if "2" in band_str:
            return "2.4 GHz"
        freq = sta.get("frequency") if sta.get("frequency") is not None else sta.get("freq")
        if freq is not None:
            try:
                fval = float(freq)
                return "5 GHz" if (fval > 4000 or 4.9 < fval < 6.0) else "2.4 GHz"
            except (ValueError, TypeError):
                pass
        chan = sta.get("channel")
        if chan is not None:
            try:
                if int(float(chan)) > 14:
                    return "5 GHz"
                if int(float(chan)) > 0:
                    return "2.4 GHz"
            except (ValueError, TypeError):
                pass
        dev = str(sta.get("device") or "")
        if dev == "radio1":
            return "5 GHz"
        if dev == "radio0":
            return "2.4 GHz"
        return None

    @staticmethod
    def _parse_bitrate(sta: dict[str, Any]) -> float | None:
        raw = sta.get("bitrate") or sta.get("tx_bitrate") or sta.get("rx_bitrate")
        if raw is None:
            return None
        if isinstance(raw, str):
            m = re.search(r"([\d.]+)", raw)
            if not m:
                return None
            val = float(m.group(1))
            if "gbit" in raw.lower():
                return round(val * 1000, 1)
            if "kbit" in raw.lower():
                return round(val / 1000, 1)
            return round(val / 1_000_000, 1) if val > 10000 else round(val, 1)
        try:
            val = float(raw)
        except (ValueError, TypeError):
            return None
        return round(val / 1_000_000, 1) if val > 10000 else round(val, 1)

    def _all_stas(self) -> list[dict[str, Any]]:
        return [
            w
            for w in (self.coordinator.data or {}).get("wifi_status", [])
            if isinstance(w, dict) and str(w.get("mode", "")).lower() in ("sta", "client")
        ]

    def _active_stas(self) -> list[dict[str, Any]]:
        stas = self._all_stas()
        connected = [w for w in stas if self._is_sta_connected(w)]
        return connected if connected else stas

    def _primary_sta(self) -> dict[str, Any]:
        stas = self._active_stas()
        if not stas:
            return {}

        def _score(w: dict[str, Any]) -> tuple[int, int, float]:
            conn = 1 if self._is_sta_connected(w) else 0
            is_5g = 1 if self._detect_band(w) == "5 GHz" else 0
            br = self._parse_bitrate(w) or 0.0
            return (conn, is_5g, br)

        return max(stas, key=_score)

    @property
    def native_value(self) -> Any:
        all_stas = self._all_stas()
        connected_stas = [w for w in all_stas if self._is_sta_connected(w)]

        if self._field == "status":
            if connected_stas:
                self._connecting_since = None
                return "Connected"
            if not all_stas:
                self._connecting_since = None
                return "Disconnected"
            return self._sta_failure_state(all_stas)

        if not connected_stas:
            if self._field == "ssid":
                return "Disconnected"
            return None

        primary = self._primary_sta()
        if self._field == "ssid":
            return primary.get("ssid") or "Disconnected"
        if self._field == "signal":
            return primary.get("signal")
        if self._field == "bitrate":
            rates = [r for w in connected_stas if (r := self._parse_bitrate(w)) is not None]
            return max(rates) if rates else None
        if self._field == "band":
            bands: list[str] = []
            for w in connected_stas:
                b = self._detect_band(w)
                if b and b not in bands:
                    bands.append(b)
            if "2.4 GHz" in bands and "5 GHz" in bands:
                return "2.4 + 5 GHz"
            return bands[0] if bands else None
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        all_stas = self._all_stas()
        if self._field == "status":
            if not all_stas:
                return {}
            states = [
                {
                    "device": w.get("device"),
                    "ssid": w.get("ssid"),
                    "wpa_state": w.get("wpa_state"),
                    "status": w.get("status") or w.get("state"),
                }
                for w in all_stas
            ]
            return {"interfaces": states}
        stas = [w for w in all_stas if self._is_sta_connected(w)]
        if self._field == "ssid":
            if not stas:
                return {}
            primary = max(stas, key=lambda w: float(w.get("signal") or -999))
            attrs: dict[str, Any] = {}
            if primary.get("bssid"):
                attrs["bssid"] = str(primary["bssid"])
            channels = [w.get("channel") for w in stas if w.get("channel") is not None]
            if len(channels) == 1:
                attrs["channel"] = channels[0]
            elif len(channels) > 1:
                attrs["channel"] = primary.get("channel")
                attrs["channels"] = channels
            enc = primary.get("encryption") or primary.get("security")
            if isinstance(enc, dict):
                enc_desc = enc.get("description") or enc.get("enabled")
                if enc_desc:
                    attrs["encryption"] = str(enc_desc)
            elif enc:
                attrs["encryption"] = str(enc)
            return attrs
        if len(stas) <= 1 or self._field not in ("band", "bitrate", "signal"):
            return {}
        per_band: dict[str, Any] = {}
        for w in stas:
            band = self._detect_band(w) or str(w.get("device") or "unknown")
            if self._field == "bitrate":
                per_band[band] = self._parse_bitrate(w)
            elif self._field == "signal":
                per_band[band] = w.get("signal")
            elif self._field == "band":
                per_band[band] = {
                    "signal": w.get("signal"),
                    "bitrate_mbps": self._parse_bitrate(w),
                    "channel": w.get("channel"),
                }
        return {"per_band": per_band}


class RutOSCaptiveUrlSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:login-variant"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Client Captive Portal URL"
        self._attr_unique_id = f"{prefix}_sensor_wifi_client_captive_portal_url"

    @property
    def native_value(self) -> str:
        return self.coordinator.data.get("captive_url") or "None"


# ---------------------------------------------------------------------------
# SMS Sensors
# ---------------------------------------------------------------------------

_SMS_MONTHS: dict[str, int] = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}

_SMS_CTIME_RE = re.compile(
    r"^(?:[A-Za-z]{3,9},?\s+)?([A-Za-z]{3})[A-Za-z]*\.?\s+(\d{1,2})\s+(\d{1,2}):(\d{2})(?::(\d{2}))?\s+(\d{4})$"
)
_SMS_DMY_MON_RE = re.compile(
    r"^(?:[A-Za-z]{3,9},?\s+)?(\d{1,2})\s+([A-Za-z]{3})[A-Za-z]*\.?\s+(\d{4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$"
)


def _parse_sms_timestamp(raw: Any) -> float:
    """Parse RutOS SMS timestamps (ISO, ctime like 'Wed Aug 12 08:34:45 2026', epoch) into UTC epoch seconds."""
    if raw is None:
        return 0.0
    if isinstance(raw, (int, float)):
        val = float(raw)
        return val / 1000.0 if val > 1e11 else val
    s = str(raw).strip()
    if not s:
        return 0.0
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        val = float(s)
        return val / 1000.0 if val > 1e11 else val

    # 1. Locale-independent ctime format: "Wed Aug 12 08:34:45 2026"
    m = _SMS_CTIME_RE.match(s)
    if m:
        mon = _SMS_MONTHS.get(m.group(1).lower())
        if mon:
            try:
                return datetime(
                    int(m.group(6)),
                    mon,
                    int(m.group(2)),
                    int(m.group(3)),
                    int(m.group(4)),
                    int(m.group(5) or 0),
                    tzinfo=UTC,
                ).timestamp()
            except ValueError:
                pass

    # 2. Locale-independent "12 Aug 2026 08:34:45"
    m = _SMS_DMY_MON_RE.match(s)
    if m:
        mon = _SMS_MONTHS.get(m.group(2).lower())
        if mon:
            try:
                return datetime(
                    int(m.group(3)),
                    mon,
                    int(m.group(1)),
                    int(m.group(4) or 0),
                    int(m.group(5) or 0),
                    int(m.group(6) or 0),
                    tzinfo=UTC,
                ).timestamp()
            except ValueError:
                pass

    # 3. ISO 8601 (e.g. "2026-12-20 15:44:37", "2026-12-20T15:44:37Z")
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.timestamp()
    except ValueError:
        pass

    # 4. Common numeric slash/dot formats
    for fmt in (
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
        "%d/%m/%Y %H:%M:%S",
    ):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=UTC).timestamp()
        except ValueError:
            continue

    return 0.0


def _sort_sms_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return SMS messages sorted newest-first by parsed timestamp, then numeric ID."""
    def _key(msg: dict[str, Any]) -> tuple[float, int]:
        raw_date = msg.get("date") if msg.get("date") is not None else msg.get("timestamp")
        ts = _parse_sms_timestamp(raw_date)
        raw_id = str(msg.get("id") or msg.get("index") or "0").strip()
        id_num = int(raw_id) if raw_id.isdigit() else 0
        return (ts, id_num)

    valid = [m for m in messages if isinstance(m, dict)]
    return sorted(valid, key=_key, reverse=True)


class RutOSSmsCountSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:message-badge"

    def __init__(self, coordinator, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(coordinator)
        self._attr_device_info = dev_info
        self._attr_name = "SMS Count"
        self._attr_unique_id = f"{prefix}_sensor_sms_count"

    @property
    def native_value(self) -> int:
        msgs = self.coordinator.data.get("messages", [])
        return len([m for m in msgs if isinstance(m, dict)])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        msgs = _sort_sms_messages(self.coordinator.data.get("messages", []))
        msg_ids = [
            m.get("id") if m.get("id") is not None else m.get("index")
            for m in msgs
            if (m.get("id") is not None or m.get("index") is not None)
        ]
        attrs: dict[str, Any] = {
            "message_ids": msg_ids,
        }
        if msgs:
            latest = msgs[0]
            attrs["latest_id"] = latest.get("id") if latest.get("id") is not None else latest.get("index")
            attrs["latest_date"] = latest.get("date") or latest.get("timestamp")
            attrs["latest_modem"] = latest.get("modem_id") or latest.get("modem")
        return attrs
