"""Select platform for Wi-Fi networks and SMS modem selection."""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_WIFI_IGNORE_LIST, DEFAULT_WIFI_IGNORE_LIST, DOMAIN
from .coordinator import RutOSRuntimeData
from .sensor import (
    build_device_info,
    detect_failover_interfaces,
    get_device_prefix,
    has_esim_support,
    has_wireless_support,
    is_wifi_catcher_candidate,
    resolve_sim_label,
)


def parse_wifi_ignore_list(entry: ConfigEntry) -> set[str]:
    """Parse comma-, semicolon-, or newline-separated ignored Wi-Fi SSIDs (case-insensitive)."""
    raw = str(entry.options.get(CONF_WIFI_IGNORE_LIST, DEFAULT_WIFI_IGNORE_LIST) or "")
    ignored: set[str] = set()
    for part in raw.replace("\n", ",").replace(";", ",").split(","):
        cleaned = part.strip().lower()
        if cleaned:
            ignored.add(cleaned)
    return ignored


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    runtime: RutOSRuntimeData = hass.data[DOMAIN][entry.entry_id]
    dev_info = build_device_info(entry, runtime)
    prefix = get_device_prefix(dev_info)
    entities: list[SelectEntity] = []

    if has_wireless_support(runtime):
        entities.append(RutOSWifiNetworkSelect(runtime, entry, dev_info, prefix))

    modems = runtime.medium.data.get("modems", []) if runtime.medium.data else []
    if modems:
        entities.append(RutOSSmsModemSelect(runtime, dev_info, prefix))

    sim_cfgs = runtime.medium.data.get("sim_cards_config", []) if runtime.medium.data else []
    if len(sim_cfgs) > 1:
        entities.append(RutOSActiveSimSelect(runtime, dev_info, prefix))
        entities.append(RutOSPrimarySimSelect(runtime, dev_info, prefix))

    if has_esim_support(runtime):
        entities.append(RutOSEsimProfileSelect(runtime, dev_info, prefix))

    fo_ifaces = detect_failover_interfaces(runtime)
    fo_members = runtime.medium.data.get("failover_members", []) if runtime.medium.data else []
    if len(fo_ifaces) >= 2 and (fo_members or is_wifi_catcher_candidate(runtime)):
        entities.append(RutOSFailoverPrimarySelect(runtime, dev_info, prefix))

    async_add_entities(entities)


class RutOSWifiNetworkSelect(CoordinatorEntity, SelectEntity):
    """Select SSID from scanned Wi-Fi networks."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:wifi-marker"

    def __init__(
        self,
        runtime: RutOSRuntimeData,
        entry: ConfigEntry,
        dev_info: DeviceInfo,
        prefix: str,
    ) -> None:
        super().__init__(runtime.fast)
        self._runtime = runtime
        self._entry = entry
        self._attr_device_info = dev_info
        self._attr_name = "Wi-Fi Available Networks"
        self._attr_unique_id = f"{prefix}_select_wifi_available_networks"

    @property
    def options(self) -> list[str]:
        ignored = parse_wifi_ignore_list(self._entry)
        ssids = [
            str(n["ssid"])
            for n in self._runtime.scanned_networks
            if n.get("ssid") and str(n["ssid"]).strip().lower() not in ignored
        ]
        unique = list(dict.fromkeys(ssids))
        return unique if unique else ["Press Scan Wi-Fi Networks"]

    @property
    def current_option(self) -> str | None:
        if self._runtime.selected_ssid and self._runtime.selected_ssid in self.options:
            return self._runtime.selected_ssid
        return self.options[0] if self.options else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        ignored = parse_wifi_ignore_list(self._entry)
        grouped: dict[str, dict[str, Any]] = {}
        for n in self._runtime.scanned_networks:
            ssid = str(n.get("ssid") or "").strip()
            if not ssid or ssid.lower() in ignored:
                continue
            raw_sig = n.get("signal")
            try:
                sig_val: float | None = float(raw_sig) if raw_sig is not None else None
            except (ValueError, TypeError):
                sig_val = None
            ch = n.get("channel")
            dev = str(n.get("device") or "")
            band = None
            if ch is not None:
                try:
                    band = "5 GHz" if int(float(ch)) > 14 else "2.4 GHz"
                except (ValueError, TypeError):
                    pass
            if band is None and dev:
                band = "5 GHz" if ("5" in dev or dev == "radio1") else "2.4 GHz"

            enc_raw = n.get("encryption") or n.get("security")
            if isinstance(enc_raw, dict):
                enc = str(enc_raw.get("description") or ("Open" if enc_raw.get("enabled") is False else ""))
            else:
                enc = str(enc_raw or "")

            entry = grouped.get(ssid)
            if entry is None:
                grouped[ssid] = {
                    "ssid": ssid,
                    "signal": int(sig_val) if sig_val is not None else None,
                    "bands": [band] if band else [],
                    "encryption": enc or "unknown",
                }
            else:
                if sig_val is not None and (entry["signal"] is None or sig_val > entry["signal"]):
                    entry["signal"] = int(sig_val)
                if band and band not in entry["bands"]:
                    entry["bands"].append(band)
        nets = list(grouped.values())[:25]
        return {"networks_count": len(grouped), "networks": nets}

    async def async_select_option(self, option: str) -> None:
        if option != "Press Scan Wi-Fi Networks":
            self._runtime.selected_ssid = option
        self.async_write_ha_state()


class RutOSSmsModemSelect(CoordinatorEntity, SelectEntity):
    """Select cellular modem ID (e.g. 2-1 or 1-1) for outgoing SMS."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:sim"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "SMS Outgoing Modem"
        self._attr_unique_id = f"{prefix}_select_sms_outgoing_modem"

    @property
    def options(self) -> list[str]:
        modems = self.coordinator.data.get("modems", [])
        ids = [
            str(m.get("id") or m.get("modem_id"))
            for m in modems
            if m.get("id") or m.get("modem_id")
        ]
        return ids if ids else ["1-1"]

    @property
    def current_option(self) -> str | None:
        if self._runtime.selected_sms_modem in self.options:
            return self._runtime.selected_sms_modem
        return self.options[0] if self.options else None

    async def async_select_option(self, option: str) -> None:
        self._runtime.selected_sms_modem = option
        self.async_write_ha_state()


class RutOSActiveSimSelect(CoordinatorEntity, SelectEntity):
    """Switch the active SIM slot directly WITHOUT changing Primary/boot SIM."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:sim-outline"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Active SIM"
        self._attr_unique_id = f"{prefix}_select_cellular_active_sim"
        self._optimistic_opt: str | None = None
        self._optimistic_until: float = 0.0

    def _slot_map(self) -> dict[str, dict[str, Any]]:
        """Return ordered {friendly_label: {pos, modem, sim_id}} mapping."""
        cfgs = (self.coordinator.data or {}).get("sim_cards_config", []) or []
        mapping: dict[str, dict[str, Any]] = {}
        for sim in cfgs:
            if not isinstance(sim, dict) or not sim.get("id"):
                continue
            sim_id = str(sim["id"])
            pos = str(sim.get("position") or sim.get("slot") or "").strip()
            if not pos:
                m = re.search(r"\d+", sim_id)
                pos = m.group(0) if m else "1"
            label = resolve_sim_label(self._runtime, sim)
            if label in mapping:
                label = f"{label} ({sim_id})"
            mapping[label] = {
                "pos": pos,
                "modem": str(sim.get("modem") or "").strip(),
                "sim_id": sim_id,
            }
        return mapping

    @property
    def options(self) -> list[str]:
        opts = list(self._slot_map().keys())
        return opts if opts else ["SIM 1"]

    @property
    def current_option(self) -> str | None:
        slot_map = self._slot_map()
        modems = (self.coordinator.data or {}).get("modems", []) or []
        active_pos: str | None = None
        if modems and isinstance(modems[0], dict):
            raw_act = modems[0].get("active_sim") or modems[0].get("sim_slot") or modems[0].get("sim")
            if raw_act is not None and str(raw_act).strip() != "":
                active_pos = str(raw_act).strip()

        real: str | None = None
        if active_pos is not None:
            for label, info in slot_map.items():
                if info["pos"] == active_pos:
                    real = label
                    break
        if real is None:
            real = self.options[0] if self.options else None

        if self._optimistic_opt is not None:
            if real == self._optimistic_opt or time.monotonic() >= self._optimistic_until:
                self._optimistic_opt = None
                return real
            return self._optimistic_opt
        return real

    async def async_select_option(self, option: str) -> None:
        slot_map = self._slot_map()
        info = slot_map.get(option)
        if not info:
            raise HomeAssistantError(f"Unknown SIM slot: {option}")
        modems = await self._runtime.client.get_modems_status()
        modem_id = info["modem"] or (
            str(modems[0].get("id") or modems[0].get("modem_id") or "") if modems else ""
        )
        if not modem_id:
            raise HomeAssistantError("No cellular modem found to switch SIM.")

        target_pos = str(info["pos"]).strip()
        ordered_positions = sorted(
            {str(v["pos"]).strip() for v in slot_map.values()},
            key=lambda p: (int(p) if p.isdigit() else 99, p),
        )

        cur_pos: str | None = None
        for m in modems:
            if not isinstance(m, dict):
                continue
            if str(m.get("id") or m.get("modem_id") or "") == modem_id or len(modems) == 1:
                raw_act = m.get("active_sim") or m.get("sim_slot") or m.get("sim")
                if raw_act is not None and str(raw_act).strip() != "":
                    cur_pos = str(raw_act).strip()
                break

        if cur_pos == target_pos:
            return

        if cur_pos in ordered_positions and target_pos in ordered_positions:
            steps = (ordered_positions.index(target_pos) - ordered_positions.index(cur_pos)) % len(
                ordered_positions
            )
        else:
            steps = 1

        self._optimistic_opt = option
        self._optimistic_until = time.monotonic() + 30.0
        self.async_write_ha_state()

        for step_idx in range(steps):
            await self._runtime.client.switch_sim(modem_id)
            if step_idx < steps - 1:
                await asyncio.sleep(2.5)
                check_modems = await self._runtime.client.get_modems_status()
                for m in check_modems:
                    if not isinstance(m, dict):
                        continue
                    if str(m.get("id") or m.get("modem_id") or "") == modem_id or len(check_modems) == 1:
                        raw_act = m.get("active_sim") or m.get("sim_slot") or m.get("sim")
                        if raw_act is not None and str(raw_act).strip() == target_pos:
                            steps = 0  # already reached target slot
                            break
                if steps == 0:
                    break

        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSEsimProfileSelect(CoordinatorEntity, SelectEntity):
    """Select and activate an installed eSIM profile on eSIM-capable routers."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:integrated-circuit-chip"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Cellular eSIM Profile"
        self._attr_unique_id = f"{prefix}_select_cellular_esim_profile"
        self._optimistic_opt: str | None = None
        self._optimistic_until: float = 0.0

    def _profile_map(self) -> dict[str, dict[str, Any]]:
        profiles = (self.coordinator.data or {}).get("esim_profiles", []) or []
        mapping: dict[str, dict[str, Any]] = {}
        for idx, prof in enumerate(profiles):
            if not isinstance(prof, dict):
                continue
            pid = str(prof.get("id") or prof.get("iccid") or idx).strip()
            name = str(
                prof.get("name")
                or prof.get("profile_name")
                or prof.get("description")
                or prof.get("provider")
                or ""
            ).strip()
            iccid = str(prof.get("iccid") or "").strip()
            if not name:
                name = f"eSIM {iccid[-4:]}" if len(iccid) >= 4 else f"eSIM {idx + 1}"
            if name in mapping:
                name = f"{name} ({iccid[-4:] if len(iccid) >= 4 else pid})"
            raw_idx = prof.get("esim_index") if prof.get("esim_index") is not None else prof.get("index")
            try:
                esim_idx = int(raw_idx) if raw_idx is not None else idx
            except (ValueError, TypeError):
                esim_idx = idx
            mapping[name] = {
                "id": pid,
                "cfg": prof,
                "modem": str(prof.get("modem") or prof.get("modem_id") or "").strip(),
                "esim_index": esim_idx,
                "iccid": iccid,
            }
        return mapping

    @property
    def options(self) -> list[str]:
        opts = list(self._profile_map().keys())
        return opts if opts else ["Switch to eSIM to view profiles"]

    @property
    def current_option(self) -> str | None:
        pmap = self._profile_map()
        modems = (self.coordinator.data or {}).get("modems", []) or []
        active_iccid = (
            str(modems[0].get("iccid") or "").strip()
            if modems and isinstance(modems[0], dict)
            else ""
        )
        real: str | None = None
        for label, info in pmap.items():
            cfg = info["cfg"]
            act = cfg.get("active") if "active" in cfg else cfg.get("enabled")
            if act is True or str(act).strip().lower() in ("1", "true", "yes", "on", "enabled"):
                real = label
                break
        if real is None and active_iccid:
            for label, info in pmap.items():
                if info["iccid"] and info["iccid"] == active_iccid:
                    real = label
                    break
        if real is None:
            real = self.options[0] if self.options else None

        if self._optimistic_opt is not None:
            if real == self._optimistic_opt or time.monotonic() >= self._optimistic_until:
                self._optimistic_opt = None
                return real
            return self._optimistic_opt
        return real

    async def async_select_option(self, option: str) -> None:
        info = self._profile_map().get(option)
        if not info:
            raise HomeAssistantError(
                "No eSIM profiles available. Switch Cellular Active SIM to eSIM first."
            )
        modems = (self.coordinator.data or {}).get("modems", []) or []
        modem_id = info["modem"] or (
            str(modems[0].get("id") or modems[0].get("modem_id") or "") if modems else ""
        )
        self._optimistic_opt = option
        self._optimistic_until = time.monotonic() + 25.0
        self.async_write_ha_state()
        await self._runtime.client.set_esim_profile(
            info["id"],
            modem_id=modem_id or None,
            esim_index=info["esim_index"],
            current_cfg=info["cfg"],
        )
        self._runtime.trigger_fast_boost(include_medium=True)


class RutOSPrimarySimSelect(CoordinatorEntity, SelectEntity):
    """Select the primary SIM / eSIM slot by WebUI interface name (with optimistic hold)."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:sim"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Cellular Primary SIM"
        self._attr_unique_id = f"{prefix}_select_cellular_primary_sim"
        self._optimistic_opt: str | None = None
        self._optimistic_until: float = 0.0

    def _sim_map(self) -> dict[str, str]:
        """Return ordered {friendly_label: sim_id} mapping."""
        cfgs = (self.coordinator.data or {}).get("sim_cards_config", []) or []
        mapping: dict[str, str] = {}
        for sim in cfgs:
            if not isinstance(sim, dict) or not sim.get("id"):
                continue
            label = resolve_sim_label(self._runtime, sim)
            if label in mapping:
                label = f"{label} ({sim['id']})"
            mapping[label] = str(sim["id"])
        return mapping

    @property
    def options(self) -> list[str]:
        opts = list(self._sim_map().keys())
        return opts if opts else ["SIM 1"]

    @property
    def current_option(self) -> str | None:
        cfgs = (self.coordinator.data or {}).get("sim_cards_config", []) or []
        sim_map = self._sim_map()
        id_to_label = {v: k for k, v in sim_map.items()}
        real: str | None = None
        for sim in cfgs:
            if not isinstance(sim, dict):
                continue
            prim = sim.get("primary")
            if prim is True or str(prim).strip().lower() in ("1", "true", "yes", "on"):
                sid = str(sim.get("id") or "")
                if sid in id_to_label:
                    real = id_to_label[sid]
                    break
        if real is None:
            real = self.options[0] if self.options else None

        if self._optimistic_opt is not None:
            if real == self._optimistic_opt or time.monotonic() >= self._optimistic_until:
                self._optimistic_opt = None
                return real
            return self._optimistic_opt
        return real

    async def async_select_option(self, option: str) -> None:
        sim_id = self._sim_map().get(option)
        if not sim_id:
            raise HomeAssistantError(f"Unknown SIM slot: {option}")
        self._optimistic_opt = option
        self._optimistic_until = time.monotonic() + 20.0
        self.async_write_ha_state()
        await self._runtime.client.set_primary_sim(sim_id)
        self._runtime.trigger_fast_boost(include_medium=True)


async def async_reorder_failover(
    runtime: RutOSRuntimeData, ordered_iface_ids: list[str]
) -> None:
    """Reorder mwan3 failover member priorities to match ordered_iface_ids."""
    med = runtime.medium.data or {}
    fo_configs = med.get("failover_interfaces", []) or []
    fo_members = med.get("failover_members", []) or []
    fo_policies = med.get("failover_policies", []) or []
    fo_rules = med.get("failover_rules", []) or []

    # Build display-name -> iface_id map
    name_to_id: dict[str, str] = {}
    for item in fo_configs:
        if not isinstance(item, dict) or not item.get("id"):
            continue
        iid = str(item["id"]).strip()
        name_to_id[iid] = iid
        name_to_id[iid.lower()] = iid
        nm = str(item.get("name") or "").strip()
        if nm:
            name_to_id[nm] = iid
            name_to_id[nm.lower()] = iid

    # Resolve active failover policy member IDs (excluding balance members)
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
    if active_policy_id:
        pol = next(
            (p for p in fo_policies if isinstance(p, dict) and p.get("id") == active_policy_id),
            None,
        )
        if pol and isinstance(pol.get("use_member"), list):
            active_member_ids = [str(m) for m in pol["use_member"] if m]

    candidate_members = [
        m
        for m in fo_members
        if isinstance(m, dict)
        and m.get("id")
        and (
            (active_member_ids and str(m["id"]) in active_member_ids)
            or (not active_member_ids and "balance" not in str(m["id"]).lower())
        )
    ]

    iface_to_member: dict[str, str] = {}
    for m in candidate_members:
        raw_iface = str(m.get("interface") or "").strip()
        iid = name_to_id.get(raw_iface) or name_to_id.get(raw_iface.lower()) or raw_iface
        if iid and iid not in iface_to_member:
            iface_to_member[iid] = str(m["id"])

    # Build final member list in requested order, appending remaining members in current order
    ordered_members: list[str] = []
    for target in ordered_iface_ids:
        t = str(target).strip()
        canonical = name_to_id.get(t) or name_to_id.get(t.lower()) or t
        mid = iface_to_member.get(canonical)
        if mid and mid not in ordered_members:
            ordered_members.append(mid)

    for fo in detect_failover_interfaces(runtime):
        mid = iface_to_member.get(fo["id"])
        if mid and mid not in ordered_members:
            ordered_members.append(mid)

    if not ordered_members:
        raise HomeAssistantError("No matching failover members found to reorder.")

    await runtime.client.set_failover_order(ordered_members)
    runtime.trigger_fast_boost(include_medium=True)


class RutOSFailoverPrimarySelect(CoordinatorEntity, SelectEntity):
    """Promote any configured WAN interface to Priority #1 in Multi-WAN Failover."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:order-numeric-ascending"

    def __init__(self, runtime: RutOSRuntimeData, dev_info: DeviceInfo, prefix: str) -> None:
        super().__init__(runtime.medium)
        self._runtime = runtime
        self._attr_device_info = dev_info
        self._attr_name = "Failover Primary WAN"
        self._attr_unique_id = f"{prefix}_select_failover_primary_wan"
        self._optimistic_opt: str | None = None
        self._optimistic_until: float = 0.0

    def _ordered(self) -> list[dict[str, Any]]:
        return [
            item
            for item in detect_failover_interfaces(self._runtime)
            if not str(item.get("id") or "").startswith("__virtual_")
        ]

    @property
    def options(self) -> list[str]:
        items = self._ordered()
        return [item["label"] for item in items] if items else ["None"]

    @property
    def current_option(self) -> str | None:
        items = self._ordered()
        real = items[0]["label"] if items else None
        if self._optimistic_opt is not None:
            if real == self._optimistic_opt or time.monotonic() >= self._optimistic_until:
                self._optimistic_opt = None
                return real
            return self._optimistic_opt
        return real

    async def async_select_option(self, option: str) -> None:
        items = self._ordered()
        selected = next((i for i in items if i["label"] == option), None)
        if not selected:
            raise HomeAssistantError(f"Unknown failover interface: {option}")
        self._optimistic_opt = option
        self._optimistic_until = time.monotonic() + 20.0
        self.async_write_ha_state()
        new_order = [selected["id"]] + [i["id"] for i in items if i["id"] != selected["id"]]
        await async_reorder_failover(self._runtime, new_order)
