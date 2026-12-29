/**
 * Teltonika RutOS Manager — Bundled Lovelace Cards (v1.1.1)
 * Part of Teltonika RutOS Manager for Home Assistant
 * https://github.com/ConnectedVan/ha-teltonika-rutos-manager
 * License: MIT
 */
(() => {
  "use strict";

  // ===== styles.js =====
/**
 * Shared design system styles for Teltonika RutOS Manager bundled cards (v1.1.1).
 * Designed to match Home Assistant's clean native Material / Tile aesthetic
 * across Light & Dark themes with zero noisy background gradients.
 */

const CARD_VERSION = "1.1.1";

const SHARED_STYLES = `
  :host {
    display: block;
    scroll-margin-top: 72px;
    --rutos-accent: var(--rutos-accent-color, var(--primary-color, #03a9f4));
    --rutos-accent-soft: color-mix(in srgb, var(--rutos-accent) 12%, transparent);
    --rutos-ok: var(--success-color, #22c55e);
    --rutos-warn: var(--warning-color, #f59e0b);
    --rutos-err: var(--error-color, #ef4444);
    --rutos-err-soft: color-mix(in srgb, var(--rutos-err) 12%, transparent);
    --rutos-muted: var(--secondary-text-color, #6b7280);
    /* Neutral whisper-light surface that looks identical in HA Light (#fff) & Dark themes
       (avoids HA Light theme's dark grey --secondary-background-color #e5e5e5) */
    --rutos-surface: color-mix(in srgb, var(--primary-text-color, #000) 4%, transparent);
    --rutos-surface-strong: color-mix(in srgb, var(--primary-text-color, #000) 6.5%, transparent);
    --rutos-surface-hover: color-mix(in srgb, var(--primary-text-color, #000) 8%, transparent);
    --rutos-border: color-mix(in srgb, var(--primary-text-color, #000) 11%, transparent);
    --rutos-radius: 10px;
    --rutos-radius-sm: 8px;
    font-family: var(--paper-font-body1_-_font-family, inherit);
    color: var(--primary-text-color);
  }

  * {
    box-sizing: border-box;
  }

  ha-card {
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 11px;
    overflow: hidden;
    position: relative;
  }

  ha-card.rutos-focus-pulse {
    animation: rutos-focus-pulse 1.4s ease-out;
  }

  [data-nav-section] {
    scroll-margin-top: 72px;
  }

  .rutos-header {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 28px;
    flex-wrap: nowrap;
  }

  .rutos-header-icon {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: var(--rutos-surface-strong);
    color: var(--rutos-muted);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    --mdc-icon-size: 18px;
  }

  .rutos-title-wrap {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1 1 0;
  }

  .rutos-title {
    font-size: 15px;
    font-weight: 600;
    line-height: 1.25;
    color: var(--primary-text-color);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .rutos-subtitle {
    font-size: 12px;
    color: var(--rutos-muted);
    line-height: 1.25;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .rutos-header-actions {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-left: auto;
    flex-shrink: 0;
  }

  .rutos-section-label {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--rutos-muted);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 2px;
  }

  /* Restrained native-style Status Pills (neutral surface + crisp semantic dot) */
  .pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 500;
    line-height: 1.25;
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
    background: var(--rutos-surface-strong);
    color: var(--primary-text-color);
    --mdc-icon-size: 13px;
  }

  .pill.sm {
    padding: 2px 7px;
    font-size: 10.5px;
  }

  .pill.ok .dot,
  .pill.ok ha-icon { color: var(--rutos-ok); }

  .pill.warn .dot,
  .pill.warn ha-icon { color: var(--rutos-warn); }

  .pill.err .dot,
  .pill.err ha-icon { color: var(--rutos-err); }

  .pill.muted {
    background: var(--rutos-surface);
    color: var(--rutos-muted);
  }

  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    flex-shrink: 0;
    background: currentColor;
  }

  .dot.ok { color: var(--rutos-ok); }
  .dot.warn { color: var(--rutos-warn); }
  .dot.err { color: var(--rutos-err); }
  .dot.muted { color: var(--rutos-muted); }

  .dot.pulse {
    animation: rutos-pulse 1.6s ease-in-out infinite;
  }

  /* Buttons — calm neutral chrome, accent reserved for primary actions */
  .btn {
    appearance: none;
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    color: var(--primary-text-color);
    border-radius: var(--rutos-radius-sm);
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 500;
    font-family: inherit;
    line-height: 1.2;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 5px;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
    white-space: nowrap;
    --mdc-icon-size: 15px;
  }

  .btn:hover:not(:disabled) {
    background: var(--rutos-surface-hover);
    border-color: color-mix(in srgb, var(--primary-text-color) 22%, transparent);
  }

  .btn:disabled {
    opacity: 0.42;
    cursor: not-allowed;
  }

  .btn.sm {
    padding: 3px 8px;
    font-size: 11.5px;
    --mdc-icon-size: 14px;
  }

  .btn.sm.icon-only {
    width: 26px;
    height: 26px;
    padding: 3px;
  }

  /* Unified pill-shaped star button matching 34x20 toggle switch geometry */
  .btn.star-pill {
    width: 34px;
    height: 20px;
    padding: 0;
    border-radius: 999px;
    --mdc-icon-size: 13px;
  }

  .btn.star-pill.primary {
    border-color: transparent;
  }

  .btn.primary {
    background: var(--rutos-accent);
    color: #fff;
    border-color: transparent;
    font-weight: 600;
  }

  .btn.primary:hover:not(:disabled) {
    filter: brightness(1.06);
    background: var(--rutos-accent);
  }

  .btn.muted-soft {
    color: var(--rutos-muted);
  }

  .btn.muted-soft:hover:not(:disabled) {
    color: var(--primary-text-color);
  }

  .btn.warn-soft {
    color: var(--rutos-muted);
  }

  .btn.warn-soft:hover:not(:disabled) {
    color: var(--rutos-warn);
    border-color: color-mix(in srgb, var(--rutos-warn) 40%, transparent);
  }

  .btn.err-soft {
    color: var(--rutos-muted);
  }

  .btn.err-soft:hover:not(:disabled) {
    color: var(--rutos-err);
    border-color: color-mix(in srgb, var(--rutos-err) 40%, transparent);
  }

  .btn.confirming {
    background: var(--rutos-err) !important;
    color: #fff !important;
    border-color: transparent !important;
    font-weight: 600;
    animation: rutos-pulse 1s ease-in-out infinite;
  }

  /* Unified HA-style Toggle Switch (single accent color everywhere) */
  .switch {
    position: relative;
    width: 34px;
    height: 20px;
    border-radius: 999px;
    border: none;
    padding: 0;
    background: color-mix(in srgb, var(--primary-text-color) 22%, transparent);
    cursor: pointer;
    transition: background 0.18s ease;
    flex-shrink: 0;
  }

  .switch::after {
    content: "";
    position: absolute;
    top: 2px;
    left: 2px;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    background: #fff;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.25);
    transition: transform 0.18s ease;
  }

  .switch.on {
    background: var(--rutos-accent);
  }

  .switch.on::after {
    transform: translateX(14px);
  }

  .switch:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }

  /* Clean Stat Chips */
  .chip-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(74px, 1fr));
    gap: 6px;
  }

  .chip {
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    border-radius: var(--rutos-radius-sm);
    padding: 7px 8px;
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    transition: background 0.15s ease, border-color 0.15s ease;
  }

  .chip.clickable {
    cursor: pointer;
  }

  .chip.clickable:hover {
    background: var(--rutos-surface-hover);
  }

  .chip-label {
    font-size: 10.5px;
    color: var(--rutos-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    display: flex;
    align-items: center;
    gap: 4px;
  }

  .chip-value {
    font-size: 12.5px;
    font-weight: 600;
    line-height: 1.2;
    color: var(--primary-text-color);
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .chip-value.warn { color: var(--rutos-warn); }

  .chip-unit {
    font-size: 10px;
    font-weight: 500;
    color: var(--rutos-muted);
    margin-left: 1px;
  }

  /* Progress Bars */
  .bar-track {
    width: 100%;
    height: 5px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--primary-text-color) 11%, transparent);
    overflow: hidden;
  }

  .bar-fill {
    height: 100%;
    border-radius: 999px;
    background: var(--rutos-accent);
    transition: width 0.35s ease;
  }

  .bar-fill.ok { background: var(--rutos-accent); }
  .bar-fill.warn { background: var(--rutos-warn); }
  .bar-fill.err { background: var(--rutos-err); }

  /* Inputs & Selects */
  .input,
  .select,
  .textarea {
    width: 100%;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    color: var(--primary-text-color);
    font-size: 12.5px;
    font-family: inherit;
    outline: none;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
  }

  .select option {
    background: var(--card-background-color, var(--ha-card-background, #1e293b));
    color: var(--primary-text-color);
  }

  .input:focus,
  .select:focus,
  .textarea:focus {
    border-color: var(--rutos-accent);
    box-shadow: 0 0 0 2px var(--rutos-accent-soft);
  }

  .textarea {
    resize: vertical;
    min-height: 58px;
  }

  /* Alert Banners & Empty States */
  .alert-banner {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 9px 11px;
    border-radius: var(--rutos-radius);
    background: var(--rutos-err-soft);
    border: 1px solid color-mix(in srgb, var(--rutos-err) 35%, transparent);
    color: var(--primary-text-color);
    font-size: 12.5px;
  }

  .alert-banner > ha-icon {
    color: var(--rutos-err);
    --mdc-icon-size: 20px;
    flex-shrink: 0;
  }

  .empty-state {
    padding: 14px 10px;
    text-align: center;
    color: var(--rutos-muted);
    font-size: 12.5px;
    background: var(--rutos-surface);
    border-radius: var(--rutos-radius);
  }

  .mono {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-variant-numeric: tabular-nums;
  }

  .clickable {
    cursor: pointer;
    transition: opacity 0.15s ease;
  }

  span.clickable:hover,
  strong.clickable:hover,
  div.wifi-ssid.clickable:hover {
    text-decoration: underline;
    text-decoration-color: color-mix(in srgb, var(--primary-text-color) 35%, transparent);
    text-underline-offset: 2px;
  }

  .pill.clickable:hover {
    text-decoration: none;
    filter: brightness(0.95);
  }

  .spin {
    animation: rutos-spin 0.9s linear infinite;
  }

  /* Visual signal bars */
  .sig-bars {
    display: inline-flex;
    align-items: flex-end;
    gap: 2px;
    height: 15px;
    flex-shrink: 0;
  }

  .sig-bar {
    width: 3px;
    border-radius: 1.5px;
    background: color-mix(in srgb, var(--primary-text-color) 16%, transparent);
  }

  .sig-bar.active.ok { background: var(--rutos-ok); }
  .sig-bar.active.warn { background: var(--rutos-warn); }
  .sig-bar.active.err { background: var(--rutos-err); }

  @keyframes rutos-spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  @keyframes rutos-pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.55; }
  }

  @keyframes rutos-focus-pulse {
    0%, 65% {
      border-color: var(--rutos-accent);
      box-shadow: 0 0 0 2px var(--rutos-accent-soft);
    }
    100% {
      border-color: var(--ha-card-border-color, var(--divider-color));
      box-shadow: var(--ha-card-box-shadow, none);
    }
  }
`;

  // ===== helpers.js =====
/**
 * Shared device discovery, entity extraction, and formatting helpers
 * for Teltonika RutOS Manager custom Lovelace cards.
 *
 * Works purely from hass.entities, hass.devices, and hass.states (no admin-only WS calls),
 * so every card works for both admin and non-admin tablet/kiosk users.
 */

const INTEGRATION_DOMAIN = "teltonika_rutos";
const INVALID_STATES = new Set(["unknown", "unavailable", "none", ""]);
const VPN_FAMILIES = ["wireguard", "openvpn", "tailscale", "ipsec", "sstp", "zerotier"];

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function isValidState(stateObj) {
  if (!stateObj) return false;
  const s = String(stateObj.state ?? "").trim();
  return !INVALID_STATES.has(s.toLowerCase());
}

function isEntityUnavailable(hass, entityId) {
  if (!entityId) return false;
  const st = hass?.states?.[entityId];
  return Boolean(st && String(st.state ?? "").trim().toLowerCase() === "unavailable");
}

/**
 * Return true when a router's entities are all reporting "unavailable" (router offline/unreachable).
 */
function isDeviceUnavailable(hass, device) {
  if (!hass || !device || !Array.isArray(device.entityIds) || !device.entityIds.length) {
    return false;
  }
  let checked = 0;
  for (const eid of device.entityIds) {
    if (eid.startsWith("button.")) continue;
    const st = hass.states?.[eid];
    if (!st) continue;
    checked += 1;
    if (String(st.state ?? "").trim().toLowerCase() !== "unavailable") {
      return false;
    }
  }
  return checked > 0;
}

function stateVal(hass, entityId, fallback = null) {
  if (!entityId) return fallback;
  const st = hass?.states?.[entityId];
  return isValidState(st) ? st.state : fallback;
}

function stateNum(hass, entityId, fallback = null) {
  const v = stateVal(hass, entityId, null);
  if (v === null) return fallback;
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
}

function stateAttr(hass, entityId, attr, fallback = undefined) {
  if (!entityId) return fallback;
  const st = hass?.states?.[entityId];
  if (!st || !st.attributes) return fallback;
  const v = st.attributes[attr];
  return v !== undefined ? v : fallback;
}

function stripDeviceName(friendlyName, deviceName) {
  let text = String(friendlyName || "").trim();
  if (!text) return "";
  if (deviceName) {
    const dev = String(deviceName).trim();
    if (dev && text.toLowerCase().startsWith(dev.toLowerCase())) {
      text = text.slice(dev.length).replace(/^[\s\-–:]+/, "").trim();
    }
  }
  return text;
}

function slugToTitle(slug) {
  return String(slug || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .trim();
}

/**
 * Determine the common object_id prefix for a router's entities (e.g. "rutos_router").
 */
function inferEntityPrefix(entityIds) {
  const anchors = [
    /^sensor\.(.+)_system_cpu_usage$/,
    /^sensor\.(.+)_system_memory_usage$/,
    /^sensor\.(.+)_system_uptime$/,
    /^sensor\.(.+)_failover_active_wan$/,
    /^sensor\.(.+)_network_clients_count$/,
    /^button\.(.+)_system_reboot_router$/,
    /^sensor\.(.+)_wi_fi_client_status$/,
  ];
  for (const re of anchors) {
    for (const eid of entityIds) {
      const m = eid.match(re);
      if (m && m[1]) return m[1];
    }
  }
  // Fallback: shortest common underscore-delimited prefix across object_ids
  const objIds = entityIds
    .map((e) => e.split(".")[1] || "")
    .filter(Boolean);
  if (!objIds.length) return "";
  let parts = objIds[0].split("_");
  for (let i = 1; i < objIds.length; i++) {
    const p = objIds[i].split("_");
    let k = 0;
    while (k < parts.length && k < p.length && parts[k] === p[k]) k++;
    parts = parts.slice(0, k);
    if (!parts.length) break;
  }
  return parts.join("_");
}

function getSuffix(entityId, prefix) {
  const dot = entityId.indexOf(".");
  if (dot < 0) return { domain: "", suffix: entityId };
  const domain = entityId.slice(0, dot);
  const obj = entityId.slice(dot + 1);
  if (prefix && obj.startsWith(prefix + "_")) {
    return { domain, suffix: obj.slice(prefix.length + 1) };
  }
  return { domain, suffix: obj };
}

/**
 * Discover all Teltonika RutOS Manager router devices from hass.entities & hass.devices.
 */
function getRutosDevices(hass) {
  if (!hass) return [];
  const byDevice = new Map();
  const entitiesMap = hass.entities || {};
  const devicesMap = hass.devices || {};
  const statesMap = hass.states || {};

  for (const entry of Object.values(entitiesMap)) {
    if (!entry || entry.platform !== INTEGRATION_DOMAIN || !entry.device_id) continue;
    if (entry.disabled_by) continue;
    let bucket = byDevice.get(entry.device_id);
    if (!bucket) {
      bucket = [];
      byDevice.set(entry.device_id, bucket);
    }
    bucket.push(entry.entity_id);
  }

  // Fallback for minimal environments without hass.entities populated
  if (byDevice.size === 0 && statesMap) {
    const groups = new Map();
    for (const eid of Object.keys(statesMap)) {
      const m = eid.match(
        /^(?:sensor|switch|select|button|binary_sensor|text|update|device_tracker)\.(.+?)_(?:system_cpu_usage|failover_active_wan|wi_fi_client_status|cellular_operator|sms_count|gps_fix_status)$/
      );
      if (m && m[1]) {
        if (!groups.has(m[1])) groups.set(m[1], []);
      }
    }
    for (const prefix of groups.keys()) {
      const list = Object.keys(statesMap).filter((eid) => {
        const obj = eid.split(".")[1] || "";
        return obj.startsWith(prefix + "_");
      });
      byDevice.set(`auto_${prefix}`, list);
    }
  }

  const devices = [];
  for (const [deviceId, entityIds] of byDevice.entries()) {
    const devEntry = devicesMap[deviceId] || {};
    const prefix = inferEntityPrefix(entityIds);
    const activeIds = entityIds.filter((eid) => Boolean(statesMap[eid]));
    const allIds = activeIds.length ? activeIds : entityIds;

    // Infer readable name
    let name = devEntry.name_by_user || devEntry.name || "";
    if (!name) {
      const cpuEid = allIds.find((e) => e.endsWith("_system_cpu_usage"));
      if (cpuEid && statesMap[cpuEid]?.attributes?.friendly_name) {
        name = String(statesMap[cpuEid].attributes.friendly_name)
          .replace(/\s*System CPU Usage$/i, "")
          .trim();
      }
    }
    if (!name) name = slugToTitle(prefix) || deviceId;

    const suffixes = new Set(allIds.map((eid) => getSuffix(eid, prefix).suffix));
    const hasWifiClient =
      suffixes.has("wi_fi_client_status") || suffixes.has("wi_fi_scan_networks");
    const hasWifiClientWans = allIds.some(
      (eid) =>
        eid.startsWith("switch.") &&
        (eid.includes("_wan_wi_fi_5_ghz") || eid.includes("_wan_wi_fi_2_4_ghz"))
    );
    const wifiStatusEid = allIds.find((eid) => getSuffix(eid, prefix).suffix === "wi_fi_client_status");
    const wifiClientActive =
      wifiStatusEid &&
      isValidState(statesMap[wifiStatusEid]) &&
      statesMap[wifiStatusEid].state !== "Disconnected";

    const failoverCount = allIds.filter(
      (eid) => eid.startsWith("switch.") && /^failover_\d+_/.test(getSuffix(eid, prefix).suffix)
    ).length;
    const apCount = allIds.filter(
      (eid) => eid.startsWith("switch.") && /^wi_fi_ap_/.test(getSuffix(eid, prefix).suffix)
    ).length;
    const vpnCount = allIds.filter((eid) => {
      if (!eid.startsWith("switch.")) return false;
      const s = getSuffix(eid, prefix).suffix;
      return VPN_FAMILIES.some((f) => s === f || s.startsWith(f + "_"));
    }).length;
    const firewallCount = allIds.filter((eid) => {
      if (!eid.startsWith("switch.")) return false;
      const s = getSuffix(eid, prefix).suffix;
      return /^firewall_(?:port_forward|rule)_/.test(s);
    }).length;

    devices.push({
      id: deviceId,
      name,
      model: devEntry.model || "",
      swVersion: devEntry.sw_version || "",
      manufacturer: devEntry.manufacturer || "Teltonika",
      prefix,
      entityIds: allIds,
      capabilities: {
        wifiClient: hasWifiClient,
        wifiClientPreferred: hasWifiClientWans || Boolean(wifiClientActive),
        cellular:
          suffixes.has("cellular_operator") ||
          suffixes.has("cellular_rsrp") ||
          suffixes.has("cellular_active_sim"),
        failover: failoverCount > 0 || suffixes.has("failover_active_wan"),
        failoverCount,
        clientsVpn: apCount > 0 || vpnCount > 0 || suffixes.has("network_clients_count"),
        vpn: vpnCount > 0,
        firewall: firewallCount > 0,
        apCount,
        vpnCount,
        firewallCount,
        sms: suffixes.has("sms_count"),
        gps: suffixes.has("gps_fix_status") || suffixes.has("gps_location"),
        system: suffixes.has("system_cpu_usage") || suffixes.has("system_uptime"),
      },
    });
  }

  devices.sort((a, b) => a.name.localeCompare(b.name));
  return devices;
}

/**
 * Resolve a single target router device from config (`device_id`, `device`, `device_name`)
 * or intelligently auto-pick the best matching router for a given card capability.
 */
function resolveDevice(hass, config = {}, preferredCapability = null) {
  const devices = getRutosDevices(hass);
  if (!devices.length) return null;

  if (config.device_id) {
    const exact = devices.find((d) => d.id === config.device_id);
    if (exact) return exact;
  }

  const needle = String(config.device || config.device_name || "").trim().toLowerCase();
  if (needle) {
    const match =
      devices.find((d) => d.id.toLowerCase() === needle) ||
      devices.find((d) => d.name.toLowerCase() === needle) ||
      devices.find((d) => d.name.toLowerCase().includes(needle)) ||
      devices.find((d) => d.model.toLowerCase().includes(needle)) ||
      devices.find((d) => d.prefix.toLowerCase().includes(needle));
    if (match) return match;
  }

  if (preferredCapability === "wifiClient") {
    const wifiDevs = devices.filter((d) => d.capabilities.wifiClient);
    if (wifiDevs.length === 1) return wifiDevs[0];
    if (wifiDevs.length > 1) {
      return (
        wifiDevs.find((d) => d.capabilities.wifiClientPreferred) ||
        wifiDevs.find((d) => /catcher|hotspot|client/i.test(d.name)) ||
        wifiDevs.find((d) => !d.capabilities.cellular) ||
        wifiDevs[0]
      );
    }
  } else if (preferredCapability === "failover") {
    const foDevs = devices.filter((d) => d.capabilities.failover);
    if (foDevs.length) {
      return [...foDevs].sort((a, b) => {
        if (b.capabilities.failoverCount !== a.capabilities.failoverCount) {
          return b.capabilities.failoverCount - a.capabilities.failoverCount;
        }
        return (b.capabilities.cellular ? 1 : 0) - (a.capabilities.cellular ? 1 : 0);
      })[0];
    }
  } else if (preferredCapability === "firewall") {
    const fwDevs = devices.filter((d) => d.capabilities.firewall);
    if (fwDevs.length) {
      return [...fwDevs].sort((a, b) => b.capabilities.firewallCount - a.capabilities.firewallCount)[0];
    }
  } else if (preferredCapability === "vpn") {
    const vpnDevs = devices.filter((d) => d.capabilities.vpn);
    if (vpnDevs.length) {
      return [...vpnDevs].sort((a, b) => b.capabilities.vpnCount - a.capabilities.vpnCount)[0];
    }
  } else if (preferredCapability === "clientsVpn") {
    const netDevs = devices.filter((d) => d.capabilities.clientsVpn);
    if (netDevs.length) {
      return [...netDevs].sort(
        (a, b) =>
          b.capabilities.apCount * 3 +
          b.capabilities.vpnCount * 2 -
          (a.capabilities.apCount * 3 + a.capabilities.vpnCount * 2)
      )[0];
    }
  } else if (preferredCapability) {
    const cap = devices.find((d) => d.capabilities[preferredCapability]);
    if (cap) return cap;
  }

  return devices[0];
}

/**
 * Resolve one or more devices (used by System Health card).
 */
function resolveDevices(hass, config = {}) {
  const all = getRutosDevices(hass);
  if (!all.length) return [];

  if (Array.isArray(config.device_ids) && config.device_ids.length) {
    const list = config.device_ids
      .map((id) => all.find((d) => d.id === id))
      .filter(Boolean);
    if (list.length) return list;
  }

  if (Array.isArray(config.devices) && config.devices.length) {
    const list = config.devices
      .map((needle) => resolveDevice(hass, { device: needle }))
      .filter(Boolean);
    const seen = new Set();
    const dedup = list.filter((d) => {
      if (seen.has(d.id)) return false;
      seen.add(d.id);
      return true;
    });
    if (dedup.length) return dedup;
  }

  if (config.device_id || config.device || config.device_name) {
    const single = resolveDevice(hass, config, "system");
    return single ? [single] : [];
  }

  return all;
}

/**
 * Extract structured, strongly-correlated entity references for a single RutOS router.
 */
function extractDeviceEntities(hass, device) {
  const res = {
    device,
    system: {},
    failover: {
      activeWan: null,
      primaryWan: null,
      wans: [],
    },
    wifiClient: {},
    cellular: {
      usage: {},
      denyRoaming: [],
      dataLimits: [],
    },
    network: {
      clientsCount: null,
      aps: [],
      vpns: [],
    },
    firewall: {
      portForwards: [],
      trafficRules: [],
    },
    sms: {},
    gps: {},
  };

  if (!hass || !device) return res;
  const states = hass.states || {};
  const prefix = device.prefix;

  // Temp maps for correlation
  const foSwitches = [];
  const foStatuses = [];
  const wanSwitches = new Map();
  const wanStatuses = new Map();
  const wanIps = new Map();
  const wanProtocols = new Map();
  const wanSince = new Map();

  const dlMap = new Map();
  const apMap = new Map();
  const vpnMap = new Map();

  const ensureDl = (slug) => {
    if (!dlMap.has(slug)) {
      dlMap.set(slug, { slug, label: slugToTitle(slug) });
    }
    return dlMap.get(slug);
  };

  const ensureAp = (key) => {
    if (!apMap.has(key)) {
      apMap.set(key, { key, ssid: "", band: "" });
    }
    return apMap.get(key);
  };

  const ensureVpn = (key, family) => {
    if (!vpnMap.has(key)) {
      vpnMap.set(key, { key, family, label: "" });
    }
    return vpnMap.get(key);
  };

  for (const eid of device.entityIds) {
    const st = states[eid];
    if (!st) continue;
    const { domain, suffix } = getSuffix(eid, prefix);
    const attrs = st.attributes || {};
    const cleanName = stripDeviceName(attrs.friendly_name, device.name);

    // ---- SYSTEM ----
    if (domain === "sensor" && suffix === "system_cpu_usage") res.system.cpu = eid;
    else if (domain === "sensor" && suffix === "system_memory_usage") res.system.memory = eid;
    else if (domain === "sensor" && suffix === "system_flash_usage") res.system.flash = eid;
    else if (domain === "sensor" && suffix === "system_uptime") res.system.uptime = eid;
    else if (domain === "update" && suffix === "system_firmware") res.system.firmware = eid;
    else if (domain === "button" && suffix === "system_reboot_router") res.system.reboot = eid;

    // ---- FAILOVER & WAN ----
    else if (domain === "sensor" && suffix === "failover_active_wan") res.failover.activeWan = eid;
    else if (domain === "select" && suffix === "failover_primary_wan") res.failover.primaryWan = eid;
    else if (domain === "switch" && /^failover_(\d+)_(.+)$/.test(suffix)) {
      const m = suffix.match(/^failover_(\d+)_(.+)$/);
      foSwitches.push({
        entityId: eid,
        num: Number(m[1]),
        slug: m[2],
        iface: attrs.interface ? String(attrs.interface) : "",
        priority: attrs.priority != null ? Number(attrs.priority) : Number(m[1]),
        band: attrs.band ? String(attrs.band) : "",
        networkType: attrs.network_type ? String(attrs.network_type) : "",
        label: cleanName.replace(/^Failover\s+\d+\s*[-–]\s*/i, "").trim() || slugToTitle(m[2]),
      });
    } else if (domain === "sensor" && /^failover_(\d+)_(.+)_status$/.test(suffix)) {
      const m = suffix.match(/^failover_(\d+)_(.+)_status$/);
      foStatuses.push({
        entityId: eid,
        num: Number(m[1]),
        slug: m[2],
        iface: attrs.interface ? String(attrs.interface) : "",
        priority: attrs.priority != null ? Number(attrs.priority) : Number(m[1]),
        band: attrs.band ? String(attrs.band) : "",
        label: cleanName
          .replace(/^Failover\s+\d+\s*[-–]\s*/i, "")
          .replace(/\s+Status$/i, "")
          .trim() || slugToTitle(m[2]),
      });
    } else if (domain === "switch" && /^wan_(.+)$/.test(suffix)) {
      const slug = suffix.slice(4);
      wanSwitches.set(slug, {
        entityId: eid,
        slug,
        label: cleanName.replace(/^WAN\s+/i, "").trim() || slugToTitle(slug),
      });
    } else if (domain === "sensor" && /^wan_(.+)_status$/.test(suffix)) {
      wanStatuses.set(suffix.match(/^wan_(.+)_status$/)[1], eid);
    } else if (domain === "sensor" && /^wan_(.+)_ip_address$/.test(suffix)) {
      const slug = suffix.match(/^wan_(.+)_ip_address$/)[1];
      wanIps.set(slug, { entityId: eid, iface: attrs.interface ? String(attrs.interface) : "" });
    } else if (domain === "sensor" && /^wan_(.+)_protocol$/.test(suffix)) {
      wanProtocols.set(suffix.match(/^wan_(.+)_protocol$/)[1], eid);
    } else if (domain === "sensor" && /^wan_(.+)_connected_since$/.test(suffix)) {
      wanSince.set(suffix.match(/^wan_(.+)_connected_since$/)[1], eid);
    }

    // ---- WI-FI CLIENT ----
    else if (domain === "sensor" && /^wi_?fi_client_status$/.test(suffix)) res.wifiClient.status = eid;
    else if (domain === "sensor" && /^wi_?fi_client_network_name$/.test(suffix)) res.wifiClient.ssid = eid;
    else if (domain === "sensor" && /^wi_?fi_client_signal$/.test(suffix)) res.wifiClient.signal = eid;
    else if (domain === "sensor" && /^wi_?fi_client_link_speed$/.test(suffix)) res.wifiClient.bitrate = eid;
    else if (domain === "sensor" && /^wi_?fi_client_band$/.test(suffix)) res.wifiClient.band = eid;
    else if (domain === "binary_sensor" && /^wi_?fi_client_captive_portal_detected$/.test(suffix))
      res.wifiClient.captiveDetected = eid;
    else if (domain === "sensor" && /^wi_?fi_client_captive_portal_url$/.test(suffix))
      res.wifiClient.captiveUrl = eid;
    else if (domain === "button" && /^wi_?fi_scan_networks$/.test(suffix)) res.wifiClient.scanBtn = eid;
    else if (domain === "select" && /^wi_?fi_available_networks$/.test(suffix))
      res.wifiClient.availableNetworks = eid;
    else if (domain === "button" && /^wi_?fi_disconnect$/.test(suffix)) res.wifiClient.disconnectBtn = eid;
    else if (domain === "button" && /^wi_?fi_forget_network$/.test(suffix)) res.wifiClient.forgetBtn = eid;

    // ---- CELLULAR, SIMs, eSIM & DATA LIMITS ----
    else if (domain === "select" && suffix === "cellular_active_sim") res.cellular.activeSimSelect = eid;
    else if (domain === "sensor" && suffix === "cellular_active_sim") res.cellular.activeSimSensor = eid;
    else if (domain === "select" && suffix === "cellular_primary_sim") res.cellular.primarySimSelect = eid;
    else if (domain === "select" && suffix === "cellular_esim_profile") res.cellular.esimProfileSelect = eid;
    else if (domain === "sensor" && suffix === "cellular_operator") res.cellular.operator = eid;
    else if (domain === "sensor" && suffix === "cellular_network_type") res.cellular.networkType = eid;
    else if (domain === "sensor" && suffix === "cellular_signal_quality") res.cellular.signalQuality = eid;
    else if (domain === "sensor" && suffix === "cellular_band") res.cellular.band = eid;
    else if (domain === "sensor" && suffix === "cellular_network_registration") res.cellular.registration = eid;
    else if (domain === "sensor" && suffix === "cellular_rsrp") res.cellular.rsrp = eid;
    else if (domain === "sensor" && suffix === "cellular_rsrq") res.cellular.rsrq = eid;
    else if (domain === "sensor" && suffix === "cellular_rssi") res.cellular.rssi = eid;
    else if (domain === "sensor" && suffix === "cellular_sinr") res.cellular.sinr = eid;
    else if (domain === "sensor" && suffix === "cellular_modem_temperature") res.cellular.modemTemp = eid;
    else if (domain === "sensor" && suffix === "cellular_download_speed") res.cellular.downloadSpeed = eid;
    else if (domain === "sensor" && suffix === "cellular_upload_speed") res.cellular.uploadSpeed = eid;
    else if (domain === "binary_sensor" && suffix === "cellular_mobile_data_connected")
      res.cellular.mobileDataConnected = eid;
    else if (domain === "button" && suffix === "cellular_reboot_modem") res.cellular.rebootModemBtn = eid;
    else if (domain === "sensor" && suffix === "cellular_data_used_today") res.cellular.usage.today = eid;
    else if (domain === "sensor" && suffix === "cellular_data_used_yesterday") res.cellular.usage.yesterday = eid;
    else if (domain === "sensor" && suffix === "cellular_data_used_this_month") res.cellular.usage.month = eid;
    else if (domain === "sensor" && suffix === "cellular_data_used_last_month") res.cellular.usage.lastMonth = eid;
    else if (domain === "switch" && /^cellular_deny_roaming_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_deny_roaming_(.+)$/)[1];
      res.cellular.denyRoaming.push({
        entityId: eid,
        slug,
        simId: attrs.sim_id || slug,
        label: cleanName.replace(/^Cellular Deny Roaming\s+/i, "").trim() || slugToTitle(slug),
      });
    } else if (domain === "sensor" && /^cellular_data_limit_used_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_data_limit_used_(.+)$/)[1];
      const item = ensureDl(slug);
      item.percentId = eid;
      const lbl = cleanName.replace(/^Cellular Data Limit Used\s+/i, "").trim();
      if (lbl) item.label = lbl;
    } else if (domain === "sensor" && /^cellular_data_limit_renewal_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_data_limit_renewal_(.+)$/)[1];
      const item = ensureDl(slug);
      item.renewalId = eid;
    } else if (domain === "sensor" && /^cellular_data_limit_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_data_limit_(.+)$/)[1];
      const item = ensureDl(slug);
      item.limitId = eid;
      const lbl = cleanName.replace(/^Cellular Data Limit\s+/i, "").trim();
      if (lbl) item.label = lbl;
    } else if (domain === "sensor" && /^cellular_data_used_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_data_used_(.+)$/)[1];
      if (!["today", "yesterday", "this_month", "last_month"].includes(slug)) {
        const item = ensureDl(slug);
        item.usedId = eid;
        const lbl = cleanName.replace(/^Cellular Data Used\s+/i, "").trim();
        if (lbl) item.label = lbl;
      }
    } else if (domain === "binary_sensor" && /^cellular_data_limit_reached_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_data_limit_reached_(.+)$/)[1];
      ensureDl(slug).reachedId = eid;
    } else if (domain === "button" && /^cellular_data_limit_reset_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^cellular_data_limit_reset_(.+)$/)[1];
      ensureDl(slug).resetBtnId = eid;
    }

    // ---- NETWORK: LIVE CLIENTS, WI-FI APs & VPNs ----
    else if (domain === "sensor" && suffix === "network_clients_count") res.network.clientsCount = eid;
    else if (domain === "switch" && /^wi_?fi_ap_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^wi_?fi_ap_(.+)$/)[1];
      const key = attrs.interface ? String(attrs.interface) : slug;
      const ap = ensureAp(key);
      ap.switchId = eid;
      ap.slug = slug;
      ap.ssid = attrs.ssid || cleanName.replace(/^Wi-Fi AP\s+/i, "").replace(/\s*\([^)]+\)\s*$/, "").trim() || slugToTitle(slug);
      ap.band = attrs.band || (/5_ghz/i.test(slug) ? "5 GHz" : /2_4_ghz/i.test(slug) ? "2.4 GHz" : "");
    } else if (domain === "sensor" && /^wi_?fi_ap_(.+)_clients$/.test(suffix)) {
      const slug = suffix.match(/^wi_?fi_ap_(.+)_clients$/)[1];
      const key = attrs.interface ? String(attrs.interface) : slug;
      const ap = ensureAp(key);
      ap.clientsId = eid;
      if (!ap.slug) ap.slug = slug;
      if (!ap.ssid) {
        ap.ssid = attrs.ssid || cleanName.replace(/^Wi-Fi AP\s+/i, "").replace(/\s+Clients$/i, "").replace(/\s*\([^)]+\)\s*$/, "").trim() || slugToTitle(slug);
      }
      if (!ap.band) {
        ap.band = attrs.band || (/5_ghz/i.test(slug) ? "5 GHz" : /2_4_ghz/i.test(slug) ? "2.4 GHz" : "");
      }
    }

    // ---- FIREWALL ----
    else if (domain === "switch" && /^firewall_port_forward_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^firewall_port_forward_(.+)$/)[1];
      res.firewall.portForwards.push({
        entityId: eid,
        slug,
        label: cleanName.replace(/^Firewall Port Forward\s+/i, "").trim() || slugToTitle(slug),
      });
    } else if (domain === "switch" && /^firewall_rule_(.+)$/.test(suffix)) {
      const slug = suffix.match(/^firewall_rule_(.+)$/)[1];
      res.firewall.trafficRules.push({
        entityId: eid,
        slug,
        label: cleanName.replace(/^Firewall Rule\s+/i, "").trim() || slugToTitle(slug),
      });
    }

    // ---- SMS ----
    else if (domain === "sensor" && suffix === "sms_count") res.sms.count = eid;
    else if (domain === "select" && suffix === "sms_outgoing_modem") res.sms.outgoingModem = eid;
    else if (domain === "button" && suffix === "sms_delete_all") res.sms.deleteAllBtn = eid;

    // ---- GPS ----
    else if (domain === "device_tracker" && suffix === "gps_location") res.gps.tracker = eid;
    else if (domain === "sensor" && suffix === "gps_fix_status") res.gps.fixStatus = eid;
    else if (domain === "sensor" && suffix === "gps_satellites") res.gps.satellites = eid;
    else if (domain === "sensor" && suffix === "gps_distance_from_home_base") res.gps.distanceHome = eid;
    else if (domain === "sensor" && suffix === "gps_altitude") res.gps.altitude = eid;
    else if (domain === "sensor" && suffix === "gps_speed") res.gps.speed = eid;
    else if (domain === "sensor" && suffix === "gps_accuracy") res.gps.accuracy = eid;
    else if (domain === "sensor" && suffix === "gps_heading") res.gps.heading = eid;
    else if (domain === "sensor" && suffix === "gps_latitude") res.gps.latitude = eid;
    else if (domain === "sensor" && suffix === "gps_longitude") res.gps.longitude = eid;
    else if (domain === "switch" && suffix === "gps_enabled") res.gps.gpsEnabled = eid;
    else if (domain === "switch" && suffix === "gps_auto_update_home_zone") res.gps.autoHome = eid;

    // ---- VPN (WireGuard, OpenVPN, Tailscale, IPsec, SSTP, ZeroTier) ----
    else {
      for (const fam of VPN_FAMILIES) {
        const reStatus = new RegExp(`^${fam}(?:_(.+))?_status$`);
        const reReconn = new RegExp(`^${fam}(?:_(.+))?_reconnect$`);
        const reSwitch = new RegExp(`^${fam}(?:_(.+))?$`);
        if (domain === "sensor" && reStatus.test(suffix)) {
          const rest = suffix.match(reStatus)[1] || "";
          const key = rest ? `${fam}_${rest}` : fam;
          const v = ensureVpn(key, fam);
          v.statusId = eid;
          if (!v.label) v.label = cleanName.replace(/\s+Status$/i, "").trim() || slugToTitle(key);
          break;
        }
        if (domain === "button" && reReconn.test(suffix)) {
          const rest = suffix.match(reReconn)[1] || "";
          const key = rest ? `${fam}_${rest}` : fam;
          const v = ensureVpn(key, fam);
          v.reconnectId = eid;
          if (!v.label) v.label = cleanName.replace(/\s+Reconnect$/i, "").trim() || slugToTitle(key);
          break;
        }
        if (domain === "switch" && reSwitch.test(suffix)) {
          const rest = suffix.match(reSwitch)[1] || "";
          const key = rest ? `${fam}_${rest}` : fam;
          const v = ensureVpn(key, fam);
          v.switchId = eid;
          v.label = cleanName || slugToTitle(key);
          break;
        }
      }
    }
  }

  // ---- Correlate Failover + WAN interfaces into unified ordered list ----
  const wanBySlug = new Map();
  const wanByIface = new Map();
  const wanByBand = new Map();

  const inferBand = (slug, label, explicitBand) => {
    if (explicitBand === "5 GHz" || explicitBand === "2.4 GHz") return explicitBand;
    const txt = `${slug || ""} ${label || ""}`.toLowerCase();
    if (/5[._ -]?ghz/.test(txt)) return "5 GHz";
    if (/2[._ -]?4[._ -]?ghz/.test(txt)) return "2.4 GHz";
    return "";
  };

  const registerWan = (slug, patch) => {
    const resolvedBand = inferBand(slug, patch.label, patch.band);
    let entry = wanBySlug.get(slug);
    if (!entry && patch.iface && wanByIface.has(patch.iface)) {
      entry = wanByIface.get(patch.iface);
    }
    if (!entry && resolvedBand && wanByBand.has(resolvedBand)) {
      entry = wanByBand.get(resolvedBand);
    }
    if (!entry) {
      entry = {
        slug,
        iface: patch.iface || "",
        label: patch.label || slugToTitle(slug),
        priority: patch.priority ?? 999,
        band: resolvedBand,
        networkType: patch.networkType || "",
        failoverSwitch: null,
        failoverStatus: null,
        wanSwitch: null,
        wanStatus: null,
        wanIp: null,
        wanProtocol: null,
        wanConnectedSince: null,
      };
      wanBySlug.set(slug, entry);
    } else {
      wanBySlug.set(slug, entry);
    }
    const betterLabel =
      patch.label &&
      (!entry.label ||
        (/^2\.4\s*ghz$|^5\s*ghz$/i.test(entry.label) && /^wi-?fi\s+/i.test(patch.label)))
        ? patch.label
        : entry.label || patch.label;
    Object.assign(entry, {
      iface: patch.iface || entry.iface,
      label: betterLabel || entry.label,
      priority: patch.priority != null && patch.priority < 999 ? patch.priority : entry.priority,
      band: resolvedBand || entry.band,
      networkType: patch.networkType || entry.networkType,
    });
    for (const k of [
      "failoverSwitch",
      "failoverStatus",
      "wanSwitch",
      "wanStatus",
      "wanIp",
      "wanProtocol",
      "wanConnectedSince",
    ]) {
      if (patch[k]) {
        const curSt = entry[k] ? states[entry[k]] : null;
        const nextSt = states[patch[k]];
        // Never overwrite an active/valid entity with an orphaned 'unavailable' ghost entity
        if (!entry[k] || !isValidState(curSt) || isValidState(nextSt)) {
          entry[k] = patch[k];
        }
      }
    }
    if (entry.iface) wanByIface.set(entry.iface, entry);
    if (entry.band) wanByBand.set(entry.band, entry);
    return entry;
  };

  for (const fo of foSwitches) {
    registerWan(fo.slug, {
      iface: fo.iface,
      label: fo.label,
      priority: fo.priority,
      band: fo.band,
      networkType: fo.networkType,
      failoverSwitch: fo.entityId,
    });
  }
  for (const fs of foStatuses) {
    registerWan(fs.slug, {
      iface: fs.iface,
      label: fs.label,
      priority: fs.priority,
      band: fs.band,
      failoverStatus: fs.entityId,
    });
  }
  for (const [slug, ws] of wanSwitches.entries()) {
    registerWan(slug, { label: ws.label, wanSwitch: ws.entityId });
  }
  for (const [slug, eid] of wanStatuses.entries()) {
    registerWan(slug, { wanStatus: eid });
  }
  for (const [slug, info] of wanIps.entries()) {
    registerWan(slug, { iface: info.iface, wanIp: info.entityId });
  }
  for (const [slug, eid] of wanProtocols.entries()) {
    registerWan(slug, { wanProtocol: eid });
  }
  for (const [slug, eid] of wanSince.entries()) {
    registerWan(slug, { wanConnectedSince: eid });
  }

  // Drop orphaned registry ghost rows where every attached entity is strictly 'unavailable'
  const uniqueWans = Array.from(new Set(wanBySlug.values())).filter((w) => {
    const eids = [
      w.failoverSwitch,
      w.failoverStatus,
      w.wanSwitch,
      w.wanStatus,
      w.wanIp,
      w.wanProtocol,
      w.wanConnectedSince,
    ].filter(Boolean);
    return eids.some((eid) => String(states[eid]?.state || "").toLowerCase() !== "unavailable");
  });
  uniqueWans.sort((a, b) => {
    if (a.priority !== b.priority) return a.priority - b.priority;
    return a.label.localeCompare(b.label);
  });
  res.failover.wans = uniqueWans;

  // Wi-Fi client band WANs (5 GHz / 2.4 GHz)
  res.wifiClient.bandWans = uniqueWans.filter(
    (w) =>
      w.band === "5 GHz" ||
      w.band === "2.4 GHz" ||
      /wi_?fi_(?:5|2_4)_ghz/i.test(w.slug)
  );
  res.wifiClient.primaryWan = res.failover.primaryWan;

  res.cellular.dataLimits = Array.from(dlMap.values()).sort((a, b) =>
    a.label.localeCompare(b.label)
  );
  res.network.aps = Array.from(apMap.values()).sort((a, b) =>
    `${a.ssid} ${a.band}`.localeCompare(`${b.ssid} ${b.band}`)
  );
  res.network.vpns = Array.from(vpnMap.values()).sort((a, b) =>
    a.label.localeCompare(b.label)
  );
  res.firewall.portForwards.sort((a, b) => a.label.localeCompare(b.label));
  res.firewall.trafficRules.sort((a, b) => a.label.localeCompare(b.label));

  return res;
}

/**
 * Format duration from an ISO timestamp until now (e.g. "20h 14m", "3d 5h", "12m").
 */
function formatDurationSince(isoTs) {
  if (!isoTs) return "—";
  const ts = Date.parse(isoTs);
  if (!Number.isFinite(ts)) return "—";
  const diffSec = Math.max(0, Math.floor((Date.now() - ts) / 1000));
  if (diffSec < 60) return `${diffSec}s`;
  const mins = Math.floor(diffSec / 60);
  if (mins < 60) return `${mins}m`;
  const hours = Math.floor(mins / 60);
  const remMins = mins % 60;
  if (hours < 24) return remMins > 0 ? `${hours}h ${remMins}m` : `${hours}h`;
  const days = Math.floor(hours / 24);
  const remHours = hours % 24;
  return remHours > 0 ? `${days}d ${remHours}h` : `${days}d`;
}

function formatRenewalDate(isoTs) {
  if (!isoTs) return "—";
  const d = new Date(isoTs);
  if (Number.isNaN(d.getTime())) return "—";
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mi = String(d.getMinutes()).padStart(2, "0");
  return `${dd}.${mm}. ${hh}:${mi}`;
}

/**
 * Smart data size formatting taking HA state + unit_of_measurement into account.
 */
function formatDataEntity(hass, entityId) {
  if (!entityId) return "—";
  const st = hass?.states?.[entityId];
  if (!isValidState(st)) return "—";
  const val = Number(st.state);
  if (!Number.isFinite(val)) return st.state;
  const unit = String(st.attributes?.unit_of_measurement || "").trim();

  if (unit === "B" || unit === "bytes") {
    if (val >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(2)} GB`;
    if (val >= 1_000_000) return `${(val / 1_000_000).toFixed(1)} MB`;
    if (val >= 1_000) return `${(val / 1_000).toFixed(0)} KB`;
    return `${val.toFixed(0)} B`;
  }
  if (unit === "MB" && val >= 1000) return `${(val / 1000).toFixed(2)} GB`;
  if (unit === "MiB" && val >= 1024) return `${(val / 1024).toFixed(2)} GiB`;
  const dec = unit === "GB" || unit === "GiB" ? 2 : 1;
  return `${val.toFixed(dec)} ${unit}`.trim();
}

function formatMib(mibVal) {
  const n = Number(mibVal);
  if (!Number.isFinite(n)) return "—";
  if (n >= 1024) return `${(n / 1024).toFixed(n >= 10240 ? 1 : 2)} GiB`;
  return `${n >= 100 ? n.toFixed(0) : n.toFixed(1)} MiB`;
}

function formatSpeed(val) {
  const n = Number(val);
  if (!Number.isFinite(n)) return "—";
  if (n >= 100) return `${n.toFixed(0)} Mbit/s`;
  if (n >= 10) return `${n.toFixed(1)} Mbit/s`;
  return `${n.toFixed(2)} Mbit/s`;
}

function wifiSignalLevel(dbm) {
  const n = Number(dbm);
  if (!Number.isFinite(n)) return { bars: 0, tone: "muted" };
  if (n >= -55) return { bars: 4, tone: "ok" };
  if (n >= -67) return { bars: 3, tone: "warn" };
  if (n >= -78) return { bars: 2, tone: "warn" };
  return { bars: 1, tone: "err" };
}

function renderSignalBars(level, maxBars = 4, tone = "ok") {
  const heights = maxBars === 5 ? [4, 7, 10, 13, 15] : [5, 8, 11, 14];
  return `<span class="sig-bars" aria-hidden="true">${heights
    .map(
      (h, i) =>
        `<span class="sig-bar ${i < level ? `active ${tone}` : ""}" style="height:${h}px"></span>`
    )
    .join("")}</span>`;
}

function rfMetricTone(metric, val) {
  const n = Number(val);
  if (!Number.isFinite(n)) return "";
  switch (metric) {
    case "rsrp":
      if (n >= -90) return "ok";
      if (n >= -105) return "warn";
      return "err";
    case "rsrq":
      if (n >= -12) return "ok";
      if (n >= -18) return "warn";
      return "err";
    case "sinr":
      if (n >= 10) return "ok";
      if (n >= 0) return "warn";
      return "err";
    case "rssi":
      if (n >= -70) return "ok";
      if (n >= -85) return "warn";
      return "err";
    case "quality":
      if (n >= 65) return "ok";
      if (n >= 30) return "warn";
      return "err";
    default:
      return "";
  }
}

function usageBarTone(pct) {
  const n = Number(pct);
  if (!Number.isFinite(n)) return "";
  if (n >= 90) return "err";
  if (n >= 75) return "warn";
  return "ok";
}

function wanIconFor(wan) {
  const txt = `${wan.label} ${wan.slug} ${wan.iface} ${wan.networkType}`.toLowerCase();
  if (/starlink|sat/.test(txt)) return "mdi:satellite-variant";
  if (/wi-?fi|catcher|hotspot/.test(txt)) return "mdi:wifi-arrow-up-down";
  if (/esim/.test(txt)) return "mdi:integrated-circuit-chip";
  if (/sim|mob|lte|5g|cell/.test(txt)) return "mdi:sim";
  return "mdi:wan";
}

function failoverTone(status) {
  const s = String(status || "").toLowerCase();
  if (s === "online" || s === "up") return "ok";
  if (s === "standby") return "warn";
  if (s === "offline" || s === "down") return "err";
  return "muted";
}

function openMoreInfo(el, entityId) {
  if (!el || !entityId) return;
  el.dispatchEvent(
    new CustomEvent("hass-more-info", {
      bubbles: true,
      composed: true,
      detail: { entityId },
    })
  );
}

  // ===== base-card.js =====
/**
 * Base class for all Teltonika RutOS Manager custom Lovelace cards.
 * Handles Shadow DOM lifecycle, smart state diffing (prevents input focus loss),
 * inline 2-tap confirmations, subtle status toasts, and native HA more-info triggers.
 */
class RutosBaseCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._lastSignature = null;
    this._confirmKey = null;
    this._confirmTimer = null;
    this._scrollCheckTimer = null;
    this._busyKeys = new Set();
    this._onNavFocus = () => this._scheduleScrollCheck();
  }

  connectedCallback() {
    window.addEventListener("rutos-nav-focus", this._onNavFocus);
    this._scheduleScrollCheck();
  }

  get extraStyles() {
    return "";
  }

  setConfig(config) {
    this._config = { ...this.constructor.defaultConfig, ...(config || {}) };
    this._lastSignature = null;
    if (this._hass) {
      this._renderNow();
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!hass) return;
    const sig = this._computeSignature(hass);
    if (sig === this._lastSignature) return;

    // Never destroy focused input/textarea/select mid-edit during background 1s HA updates
    const active = this.shadowRoot?.activeElement;
    if (active && ["INPUT", "TEXTAREA", "SELECT"].includes(active.tagName)) {
      this._pendingRender = true;
      return;
    }

    this._lastSignature = sig;
    this._pendingRender = false;
    this._renderNow();
  }

  disconnectedCallback() {
    if (this._confirmTimer) clearTimeout(this._confirmTimer);
    if (this._scrollCheckTimer) clearTimeout(this._scrollCheckTimer);
    window.removeEventListener("rutos-nav-focus", this._onNavFocus);
  }

  _scheduleScrollCheck(attempt = 0) {
    const target = window.__rutosNavTarget;
    if (!target || Date.now() > target.expires) return;
    const myTag = (this.tagName || "").toLowerCase();
    if (!Array.isArray(target.tags) || !target.tags.includes(myTag)) return;

    const rect = this.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) {
      if (attempt < 25) {
        if (this._scrollCheckTimer) clearTimeout(this._scrollCheckTimer);
        this._scrollCheckTimer = setTimeout(() => this._scheduleScrollCheck(attempt + 1), 60);
      }
      return;
    }

    window.__rutosNavTarget = null;
    const scrollEl =
      (target.section && this.shadowRoot?.querySelector(`[data-nav-section="${target.section}"]`)) ||
      this;
    requestAnimationFrame(() => {
      scrollEl.scrollIntoView({ behavior: "smooth", block: "start" });
      const card = this.shadowRoot?.querySelector("ha-card");
      if (card) {
        card.classList.remove("rutos-focus-pulse");
        void card.offsetWidth;
        card.classList.add("rutos-focus-pulse");
      }
    });
  }

  /**
   * Subclasses override _watchedEntityIds(hass) to return entity IDs relevant to this card.
   */
  _watchedEntityIds(_hass) {
    return [];
  }

  _computeSignature(hass) {
    const ids = this._watchedEntityIds(hass);
    if (!ids.length) return `empty:${Object.keys(hass.entities || {}).length}`;
    const parts = [];
    for (const eid of ids) {
      const st = hass.states?.[eid];
      if (!st) {
        parts.push(`${eid}:~`);
      } else {
        parts.push(`${eid}:${st.state}:${st.last_updated || ""}`);
      }
    }
    return parts.join("|");
  }

  _requestRender() {
    this._lastSignature = this._hass ? this._computeSignature(this._hass) : null;
    this._pendingRender = false;
    this._renderNow();
  }

  _setToast(message, durationMs = 3000) {
    if (!message) return;
    this.dispatchEvent(
      new CustomEvent("hass-notification", {
        bubbles: true,
        composed: true,
        detail: {
          message: String(message),
          duration: durationMs,
          dismissable: true,
        },
      })
    );
  }

  /**
   * Inline 2-tap confirmation: first tap arms button for 4 seconds, second tap runs fn().
   */
  _handleConfirm(key, fn) {
    if (this._confirmKey === key) {
      this._confirmKey = null;
      if (this._confirmTimer) clearTimeout(this._confirmTimer);
      this._requestRender();
      fn();
      return;
    }
    this._confirmKey = key;
    if (this._confirmTimer) clearTimeout(this._confirmTimer);
    this._confirmTimer = setTimeout(() => {
      if (this._confirmKey === key) {
        this._confirmKey = null;
        this._requestRender();
      }
    }, 4000);
    this._requestRender();
  }

  async _runAction(busyKey, fn, successMsg = null) {
    if (!this._hass || this._busyKeys.has(busyKey)) return;
    this._busyKeys.add(busyKey);
    this._requestRender();
    try {
      await fn();
      if (successMsg) this._setToast(successMsg);
    } catch (err) {
      this._setToast(err?.message || "Action failed", 5000);
    } finally {
      this._busyKeys.delete(busyKey);
      this._requestRender();
    }
  }

  async _callService(domain, service, data = {}) {
    if (!this._hass) return;
    return this._hass.callService(domain, service, data);
  }

  _renderNow() {
    // Capture scroll containers before re-render
    const scrollPositions = new Map();
    this.shadowRoot.querySelectorAll("[data-scroll-key]").forEach((el) => {
      scrollPositions.set(el.dataset.scrollKey, el.scrollTop);
    });

    const content = this._renderContent();
    let card = this.shadowRoot.querySelector("ha-card");
    if (!card) {
      this.shadowRoot.innerHTML = `
        <style>${SHARED_STYLES}\n${this.extraStyles}</style>
        <ha-card>${content}</ha-card>
      `;
      card = this.shadowRoot.querySelector("ha-card");
    } else {
      // Lock card height for 1 frame so mobile/HA outer viewport never jumps during DOM swap
      const prevH = card.offsetHeight;
      if (prevH > 0) card.style.minHeight = `${prevH}px`;
      card.innerHTML = content;
      requestAnimationFrame(() => {
        if (card) card.style.minHeight = "";
      });
    }

    // Restore scroll containers both synchronously and after layout settles
    const restoreScroll = () => {
      scrollPositions.forEach((top, key) => {
        const el = this.shadowRoot.querySelector(`[data-scroll-key="${key}"]`);
        if (el) el.scrollTop = top;
      });
    };
    restoreScroll();
    requestAnimationFrame(restoreScroll);

    // Attach more-info clicks (stopPropagation so inline sensor taps don't trigger parent expand)
    this.shadowRoot.querySelectorAll("[data-more-info]").forEach((el) => {
      el.addEventListener("click", (e) => {
        if (e.target.closest("button, input, select, textarea, a")) return;
        const eid = el.dataset.moreInfo;
        if (eid) {
          e.stopPropagation();
          openMoreInfo(this, eid);
        }
      });
    });

    // Flush deferred renders once user leaves an input
    this.shadowRoot.querySelectorAll("input, textarea, select").forEach((el) => {
      el.addEventListener("blur", () => {
        if (this._pendingRender && this._hass) {
          this._pendingRender = false;
          this._lastSignature = this._computeSignature(this._hass);
          this._renderNow();
        }
      });
    });

    this._bindEvents();
    this._scheduleScrollCheck();
  }

  _renderContent() {
    return "";
  }

  _bindEvents() {}

  _renderNoDevice(title, icon, hint) {
    return `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="${icon}"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
        </div>
      </div>
      <div class="empty-state">${escapeHtml(
        hint || "No Teltonika RutOS Manager router found. Add the integration or pick a router in the card editor."
      )}</div>
    `;
  }

  _renderOffline(title, subtitle, icon, hint) {
    return `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="${icon}"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          ${subtitle ? `<div class="rutos-subtitle">${escapeHtml(subtitle)}</div>` : ""}
        </div>
        <div class="rutos-header-actions">
          <span class="pill err"><span class="dot"></span>Offline</span>
        </div>
      </div>
      <div class="empty-state">${escapeHtml(
        hint || "Router unreachable. Waiting for Home Assistant to reconnect."
      )}</div>
    `;
  }
}

  // ===== editors.js =====
/**
 * Visual Card Editor for all Teltonika RutOS Manager custom cards.
 * Auto-populates discovered Teltonika RutOS devices in a clean dropdown (or checklist for System card).
 */
const EDITOR_STYLES = `
  :host {
    display: block;
    font-family: var(--paper-font-body1_-_font-family, inherit);
    color: var(--primary-text-color);
  }
  .ed-grid {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 4px 0;
    font-size: 13px;
  }
  .ed-row {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .ed-label {
    font-size: 12px;
    font-weight: 600;
    color: var(--secondary-text-color);
  }
  .ed-hint {
    font-size: 11px;
    color: var(--secondary-text-color);
    opacity: 0.85;
  }
  input[type="text"],
  input[type="number"],
  select {
    width: 100%;
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.35));
    background: var(--card-background-color, transparent);
    color: var(--primary-text-color);
    font-size: 13px;
    font-family: inherit;
    box-sizing: border-box;
  }
  select option {
    background: var(--card-background-color, var(--ha-card-background, #1e293b));
    color: var(--primary-text-color);
  }
  .ed-toggles {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding-top: 4px;
  }
  .ed-chk {
    display: flex;
    align-items: center;
    gap: 9px;
    cursor: pointer;
    user-select: none;
  }
  .ed-chk input {
    width: 16px;
    height: 16px;
    accent-color: var(--primary-color, #03a9f4);
    cursor: pointer;
  }
  .ed-dev-box {
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding: 8px 10px;
    border-radius: 8px;
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.25));
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.06));
  }
  .ed-order-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .ed-order-btns {
    display: flex;
    gap: 4px;
    flex-shrink: 0;
  }
  .ed-order-btn {
    border: 1px solid var(--divider-color, rgba(127, 127, 127, 0.35));
    background: var(--card-background-color, transparent);
    color: var(--primary-text-color);
    border-radius: 6px;
    width: 24px;
    height: 24px;
    cursor: pointer;
    font-size: 12px;
    line-height: 1;
    padding: 0;
  }
  .ed-order-btn:disabled {
    opacity: 0.3;
    cursor: not-allowed;
  }
`;

const EDITOR_SCHEMAS = {
  "rutos-summary-card": {
    multiDevice: false,
    defaultTitle: "Network Summary",
    texts: [
      {
        key: "navigation_path",
        label: "Tap Navigation Path (e.g. /lovelace/network)",
        placeholder: "/lovelace/network",
      },
    ],
    orderedTiles: [
      { id: "cellular", key: "show_cellular", label: "Cellular", defaultVal: true },
      { id: "wifi_catcher", key: "show_wifi_catcher", label: "Wi-Fi Catcher", defaultVal: true },
      { id: "aps", key: "show_aps", label: "Wi-Fi APs (Per-AP Status)", defaultVal: true },
      { id: "clients", key: "show_clients", label: "Connected Clients", defaultVal: true },
      { id: "data_usage", key: "show_data_usage", label: "Cellular Data & Limits", defaultVal: true },
      { id: "vpn", key: "show_vpn", label: "VPN", defaultVal: true },
      { id: "gps", key: "show_gps", label: "GPS", defaultVal: false },
    ],
    toggles: [
      { key: "show_alerts", label: "Show Captive Portal & Data Limit alerts", defaultVal: true },
      { key: "show_sms_alert", label: "Show SMS banner when messages are in inbox", defaultVal: true },
    ],
  },
  "rutos-wifi-client-card": {
    multiDevice: false,
    defaultTitle: "Wi-Fi Catcher",
    toggles: [
      { key: "show_band_controls", label: "Show 5 GHz / 2.4 GHz band controls & IPs", defaultVal: true },
      { key: "expand_scanner", label: "Keep scanned network list open when connected", defaultVal: false },
    ],
  },
  "rutos-wan-failover-card": {
    multiDevice: false,
    defaultTitle: "Internet & Multi-WAN",
    toggles: [
      { key: "show_wan_switches", label: "Show WAN interface power switches", defaultVal: true },
      { key: "show_reorder", label: "Show Primary WAN (★) promote button", defaultVal: true },
    ],
  },
  "rutos-cellular-card": {
    multiDevice: false,
    defaultTitle: "Cellular & Data",
    toggles: [
      { key: "show_sim_controls", label: "Show Active SIM, Primary SIM & eSIM selectors", defaultVal: true },
      { key: "show_roaming_switches", label: "Show per-SIM Data Roaming switches", defaultVal: true },
      { key: "show_rf_metrics", label: "Show RF metrics (RSRP, RSRQ, RSSI, SINR)", defaultVal: true },
      { key: "show_usage", label: "Show Today / Yesterday / Month usage stats", defaultVal: true },
      { key: "show_data_limits", label: "Show SIM Data Limit progress bars & reset", defaultVal: true },
      { key: "show_reboot_modem", label: "Show Reboot Modem button", defaultVal: true },
    ],
  },
  "rutos-clients-card": {
    multiDevice: false,
    defaultTitle: "Wi-Fi & Clients",
    toggles: [
      { key: "show_aps", label: "Show Wi-Fi Access Point switches & client counts", defaultVal: true },
      { key: "show_clients", label: "Show live connected devices section", defaultVal: true },
      { key: "clients_expanded", label: "Expand connected devices list by default", defaultVal: false },
    ],
    numbers: [{ key: "max_clients", label: "Max clients before collapsing (0 = show all)", defaultVal: 12, min: 0, max: 100 }],
  },
  "rutos-clients-vpn-card": {
    multiDevice: false,
    defaultTitle: "Wi-Fi & Clients",
    toggles: [
      { key: "show_aps", label: "Show Wi-Fi Access Point switches & client counts", defaultVal: true },
      { key: "show_clients", label: "Show live connected devices section", defaultVal: true },
      { key: "clients_expanded", label: "Expand connected devices list by default", defaultVal: false },
    ],
    numbers: [{ key: "max_clients", label: "Max clients before collapsing (0 = show all)", defaultVal: 12, min: 0, max: 100 }],
  },
  "rutos-vpn-card": {
    multiDevice: false,
    defaultTitle: "VPN Tunnels",
    toggles: [
      { key: "show_details", label: "Show tunnel IP, RX/TX traffic & handshake", defaultVal: true },
    ],
  },
  "rutos-firewall-card": {
    multiDevice: false,
    defaultTitle: "Firewall",
    toggles: [
      { key: "show_port_forwards", label: "Show Port Forwards", defaultVal: true },
      { key: "show_traffic_rules", label: "Show Traffic Rules", defaultVal: true },
    ],
  },
  "rutos-sms-card": {
    multiDevice: false,
    defaultTitle: "SMS Inbox",
    toggles: [
      { key: "show_compose", label: "Show Quick Send SMS button", defaultVal: true },
      { key: "show_delete_all", label: "Show Delete All SMS button", defaultVal: true },
    ],
    numbers: [{ key: "max_messages", label: "Messages shown", defaultVal: 5, min: 1, max: 20 }],
  },
  "rutos-gps-card": {
    multiDevice: false,
    defaultTitle: "GPS Telemetry",
    selects: [
      {
        key: "map_provider",
        label: "Map Service",
        defaultVal: "google",
        options: [
          { value: "google", label: "Google Maps" },
          { value: "mapy", label: "Mapy.com" },
          { value: "mapy_outdoor", label: "Mapy.com (Outdoor)" },
          { value: "apple", label: "Apple Maps" },
          { value: "osm", label: "OpenStreetMap" },
          { value: "waze", label: "Waze" },
        ],
      },
    ],
    toggles: [
      { key: "show_switches", label: "Show GPS Enabled & Auto-Update Home Zone switches", defaultVal: false },
      { key: "show_coordinates", label: "Show coordinates & map link", defaultVal: true },
    ],
  },
  "rutos-system-card": {
    multiDevice: true,
    defaultTitle: "System Health",
    toggles: [
      { key: "show_firmware", label: "Show Firmware status & one-click Update", defaultVal: true },
      { key: "show_reboot", label: "Show Reboot Router button", defaultVal: true },
    ],
  },
};

class RutosCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
  }

  setConfig(config) {
    this._config = { ...(config || {}) };
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._render();
  }

  _cardType() {
    return String(this._config.type || "").replace(/^custom:/, "");
  }

  _emit(patch) {
    const next = { ...this._config, ...patch };
    for (const [k, v] of Object.entries(next)) {
      if (v === undefined) delete next[k];
    }
    this._config = next;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: next },
        bubbles: true,
        composed: true,
      })
    );
  }

  _render() {
    const schema = EDITOR_SCHEMAS[this._cardType()] || { multiDevice: false, defaultTitle: "", toggles: [] };
    const devices = this._hass ? getRutosDevices(this._hass) : [];
    const c = this._config;

    let devicePickerHtml = "";
    if (schema.multiDevice) {
      const selectedIds = Array.isArray(c.device_ids) ? c.device_ids : [];
      devicePickerHtml = `
        <div class="ed-row">
          <div class="ed-label">Routers (leave all unchecked to show every Teltonika router)</div>
          <div class="ed-dev-box">
            ${
              devices.length
                ? devices
                    .map((d) => {
                      const checked = selectedIds.includes(d.id);
                      const label = d.model ? `${d.name} (${d.model})` : d.name;
                      return `<label class="ed-chk">
                        <input type="checkbox" class="ed-dev-chk" value="${escapeHtml(d.id)}" ${checked ? "checked" : ""} />
                        <span>${escapeHtml(label)}</span>
                      </label>`;
                    })
                    .join("")
                : `<span class="ed-hint">No Teltonika RutOS Manager routers detected yet.</span>`
            }
          </div>
        </div>
      `;
    } else {
      devicePickerHtml = `
        <div class="ed-row">
          <label class="ed-label" for="ed-device">Router Device</label>
          <select id="ed-device">
            <option value="">Auto-detect best router</option>
            ${devices
              .map((d) => {
                const label = d.model && !d.name.includes(d.model) ? `${d.name} (${d.model})` : d.name;
                const selected = c.device_id === d.id;
                return `<option value="${escapeHtml(d.id)}" ${selected ? "selected" : ""}>${escapeHtml(label)}</option>`;
              })
              .join("")}
          </select>
          ${
            c.device && !c.device_id
              ? `<span class="ed-hint">Currently matched by YAML filter: <code>${escapeHtml(c.device)}</code></span>`
              : ""
          }
        </div>
      `;
    }

    let orderedTilesHtml = "";
    let currentTileOrder = [];
    if (Array.isArray(schema.orderedTiles) && schema.orderedTiles.length) {
      const byId = new Map(schema.orderedTiles.map((t) => [t.id, t]));
      const raw = Array.isArray(c.tile_order)
        ? c.tile_order
        : typeof c.tile_order === "string"
        ? c.tile_order.split(",").map((s) => s.trim())
        : [];
      const seen = new Set();
      for (const id of [...raw, ...schema.orderedTiles.map((t) => t.id)]) {
        if (byId.has(id) && !seen.has(id)) {
          seen.add(id);
          currentTileOrder.push(id);
        }
      }
      orderedTilesHtml = `
        <div class="ed-row">
          <div class="ed-label">Tiles &amp; Order (left → right, top → bottom)</div>
          <div class="ed-dev-box">
            ${currentTileOrder
              .map((id, idx) => {
                const t = byId.get(id);
                const checked = c[t.key] !== undefined ? Boolean(c[t.key]) : Boolean(t.defaultVal);
                return `<div class="ed-order-row">
                  <label class="ed-chk">
                    <input type="checkbox" data-toggle="${escapeHtml(t.key)}" ${checked ? "checked" : ""} />
                    <span>${escapeHtml(t.label)}</span>
                  </label>
                  <div class="ed-order-btns">
                    <button type="button" class="ed-order-btn" data-move-tile="${idx}" data-move-dir="-1" ${idx === 0 ? "disabled" : ""} title="Move up">↑</button>
                    <button type="button" class="ed-order-btn" data-move-tile="${idx}" data-move-dir="1" ${idx === currentTileOrder.length - 1 ? "disabled" : ""} title="Move down">↓</button>
                  </div>
                </div>`;
              })
              .join("")}
          </div>
        </div>
      `;
    }

    const togglesHtml = (schema.toggles || [])
      .map((t) => {
        const checked = c[t.key] !== undefined ? Boolean(c[t.key]) : Boolean(t.defaultVal);
        return `<label class="ed-chk">
          <input type="checkbox" data-toggle="${escapeHtml(t.key)}" ${checked ? "checked" : ""} />
          <span>${escapeHtml(t.label)}</span>
        </label>`;
      })
      .join("");

    const selectsHtml = (schema.selects || [])
      .map((s) => {
        const cur = c[s.key] !== undefined ? String(c[s.key]) : String(s.defaultVal ?? "");
        return `<div class="ed-row">
          <label class="ed-label">${escapeHtml(s.label)}</label>
          <select data-select="${escapeHtml(s.key)}">
            ${(s.options || [])
              .map(
                (o) =>
                  `<option value="${escapeHtml(o.value)}" ${o.value === cur ? "selected" : ""}>${escapeHtml(o.label)}</option>`
              )
              .join("")}
          </select>
        </div>`;
      })
      .join("");

    const textsHtml = (schema.texts || [])
      .map((t) => {
        const val = c[t.key] !== undefined ? String(c[t.key]) : "";
        return `<div class="ed-row">
          <label class="ed-label">${escapeHtml(t.label)}</label>
          <input type="text" data-text="${escapeHtml(t.key)}" placeholder="${escapeHtml(t.placeholder || "")}" value="${escapeHtml(val)}" />
        </div>`;
      })
      .join("");

    const numbersHtml = (schema.numbers || [])
      .map((n) => {
        const val = c[n.key] !== undefined ? Number(c[n.key]) : n.defaultVal;
        return `<div class="ed-row">
          <label class="ed-label">${escapeHtml(n.label)}</label>
          <input type="number" data-num="${escapeHtml(n.key)}" min="${n.min ?? 0}" max="${n.max ?? 999}" value="${val}" />
        </div>`;
      })
      .join("");

    this.shadowRoot.innerHTML = `
      <style>${EDITOR_STYLES}</style>
      <div class="ed-grid">
        <div class="ed-row">
          <label class="ed-label" for="ed-title">Card Title (optional)</label>
          <input id="ed-title" type="text" placeholder="${escapeHtml(schema.defaultTitle)}" value="${escapeHtml(c.title || "")}" />
        </div>
        ${devicePickerHtml}
        ${selectsHtml}
        ${textsHtml}
        ${numbersHtml}
        ${orderedTilesHtml}
        ${togglesHtml ? `<div class="ed-toggles">${togglesHtml}</div>` : ""}
      </div>
    `;

    this.shadowRoot.getElementById("ed-title")?.addEventListener("change", (e) => {
      const val = e.target.value.trim();
      this._emit({ title: val || undefined });
    });

    this.shadowRoot.getElementById("ed-device")?.addEventListener("change", (e) => {
      const val = e.target.value;
      this._emit({ device_id: val || undefined, device: val ? undefined : c.device });
    });

    this.shadowRoot.querySelectorAll(".ed-dev-chk").forEach((chk) => {
      chk.addEventListener("change", () => {
        const ids = Array.from(this.shadowRoot.querySelectorAll(".ed-dev-chk"))
          .filter((el) => el.checked)
          .map((el) => el.value);
        this._emit({ device_ids: ids.length ? ids : undefined, devices: undefined });
      });
    });

    this.shadowRoot.querySelectorAll("[data-toggle]").forEach((chk) => {
      chk.addEventListener("change", (e) => {
        this._emit({ [e.target.dataset.toggle]: e.target.checked });
      });
    });

    this.shadowRoot.querySelectorAll("[data-select]").forEach((sel) => {
      sel.addEventListener("change", (e) => {
        this._emit({ [e.target.dataset.select]: e.target.value || undefined });
      });
    });

    this.shadowRoot.querySelectorAll("[data-text]").forEach((inp) => {
      inp.addEventListener("change", (e) => {
        const val = e.target.value.trim();
        this._emit({ [e.target.dataset.text]: val || undefined });
      });
    });

    this.shadowRoot.querySelectorAll("[data-move-tile]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.moveTile);
        const dir = Number(btn.dataset.moveDir);
        const nextIdx = idx + dir;
        if (nextIdx < 0 || nextIdx >= currentTileOrder.length) return;
        const next = [...currentTileOrder];
        [next[idx], next[nextIdx]] = [next[nextIdx], next[idx]];
        this._emit({ tile_order: next });
        this._render();
      });
    });

    this.shadowRoot.querySelectorAll("[data-num]").forEach((inp) => {
      inp.addEventListener("change", (e) => {
        const val = Number(e.target.value);
        this._emit({ [e.target.dataset.num]: Number.isFinite(val) ? val : undefined });
      });
    });
  }
}

  // ===== summary-card.js =====
/**
 * custom:rutos-summary-card
 * Compact overview card for a main Home Assistant dashboard summarizing
 * Active WAN, Wi-Fi Catcher, Cellular, Clients, VPN, Data Usage, and GPS,
 * with single-tap SPA navigation to your full Network view.
 */
const DEFAULT_TILE_ORDER = [
  "cellular",
  "wifi_catcher",
  "aps",
  "clients",
  "data_usage",
  "vpn",
  "gps",
];

const SUMMARY_STYLES = `
  ha-card.navigable {
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease;
  }

  ha-card.navigable:hover {
    border-color: color-mix(in srgb, var(--primary-text-color) 22%, transparent);
  }

  .sum-chevron {
    color: var(--rutos-muted);
    --mdc-icon-size: 18px;
    display: inline-flex;
    flex-shrink: 0;
    margin-left: 2px;
  }

  .sum-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 6px;
  }

  .sum-chip {
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    border-radius: var(--rutos-radius-sm);
    padding: 8px 9px;
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    transition: background 0.15s ease, border-color 0.15s ease;
  }

  .sum-chip:last-child:nth-child(odd) {
    grid-column: 1 / -1;
  }

  ha-card.navigable .sum-chip:hover {
    background: var(--rutos-surface-hover);
    border-color: color-mix(in srgb, var(--primary-text-color) 20%, transparent);
  }

  .sum-chip-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    min-height: 15px;
  }

  .sum-chip-top .sig-bars {
    height: 13px;
  }

  .sum-sub {
    font-size: 11px;
    color: var(--rutos-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    font-variant-numeric: tabular-nums;
  }

  .sum-ap-list {
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin-top: 2px;
  }

  .sum-ap-item {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 11.5px;
    line-height: 1.3;
    min-width: 0;
  }

  .sum-ap-name {
    font-weight: 600;
    color: var(--primary-text-color);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    flex: 1 1 auto;
    min-width: 0;
  }

  .sum-ap-item.off .sum-ap-name {
    font-weight: 500;
    color: var(--rutos-muted);
  }

  .sum-ap-cnt {
    font-size: 10.5px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
  }

  .sum-lim-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
    margin-top: 2px;
  }

  .sum-lim-item {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .sum-lim-row {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 6px;
    font-size: 11px;
    line-height: 1.2;
    min-width: 0;
  }

  .sum-lim-name {
    font-weight: 600;
    color: var(--primary-text-color);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    min-width: 0;
  }

  .sum-lim-val {
    font-size: 10.5px;
    color: var(--rutos-muted);
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
  }

  .sum-lim-list .bar-track {
    height: 4px;
  }

  .sum-top-note {
    font-size: 10px;
    color: var(--rutos-muted);
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
  }

  .sum-alert-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-err-soft);
    border: 1px solid color-mix(in srgb, var(--rutos-err) 35%, transparent);
    font-size: 12px;
  }

  .sum-alert-left {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
    font-weight: 600;
  }

  .sum-alert-left > ha-icon {
    color: var(--rutos-err);
    --mdc-icon-size: 16px;
    flex-shrink: 0;
  }

  .sum-sms-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    font-size: 12px;
    transition: background 0.15s ease, border-color 0.15s ease;
  }

  ha-card.navigable .sum-sms-row:hover {
    background: var(--rutos-surface-hover);
    border-color: color-mix(in srgb, var(--primary-text-color) 20%, transparent);
  }

  .sum-sms-left {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
    flex: 1 1 auto;
  }

  .sum-sms-left > ha-icon {
    color: var(--rutos-accent);
    --mdc-icon-size: 16px;
    flex-shrink: 0;
  }

  .sum-sms-text {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    min-width: 0;
  }

  .sum-sms-text strong {
    font-weight: 600;
  }

  .sum-sms-preview {
    color: var(--rutos-muted);
    margin-left: 4px;
  }
`;

class RutosSummaryCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      navigation_path: "",
      tile_order: null,
      show_cellular: true,
      show_wifi_catcher: true,
      show_aps: true,
      show_clients: true,
      show_data_usage: true,
      show_vpn: true,
      show_gps: false,
      show_alerts: true,
      show_sms_alert: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return {
      title: "Network Summary",
      navigation_path: "/lovelace/network",
      show_cellular: true,
      show_wifi_catcher: true,
      show_aps: true,
      show_clients: true,
      show_data_usage: true,
      show_vpn: true,
    };
  }

  get extraStyles() {
    return SUMMARY_STYLES;
  }

  getCardSize() {
    return 3;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 2 };
  }

  _resolvePair(hass = this._hass) {
    if (!hass) return { main: null, catcher: null };
    const mainDev = resolveDevice(hass, this._config, "failover");
    const catcherCfg =
      this._config.catcher_device_id || this._config.catcher_device
        ? {
            device_id: this._config.catcher_device_id,
            device: this._config.catcher_device,
          }
        : {};
    const catcherDev = resolveDevice(hass, catcherCfg, "wifiClient");
    const main = mainDev ? extractDeviceEntities(hass, mainDev) : null;
    const catcher =
      catcherDev && (!mainDev || catcherDev.id !== mainDev.id)
        ? extractDeviceEntities(hass, catcherDev)
        : main;
    return { main, catcher };
  }

  _watchedEntityIds(hass) {
    const { main, catcher } = this._resolvePair(hass);
    const ids = [];
    if (main) {
      ids.push(
        main.failover.activeWan,
        main.cellular.operator,
        main.cellular.networkType,
        main.cellular.signalQuality,
        main.cellular.registration,
        main.cellular.mobileDataConnected,
        main.cellular.activeSimSensor,
        main.cellular.activeSimSelect,
        main.cellular.usage.today,
        main.cellular.usage.month,
        main.network.clientsCount,
        main.gps.fixStatus,
        main.gps.satellites,
        main.gps.distanceHome,
        main.sms.count
      );
      for (const ap of main.network.aps || []) ids.push(ap.switchId, ap.clientsId);
      for (const v of main.network.vpns || []) ids.push(v.statusId, v.switchId);
      for (const dl of main.cellular.dataLimits || []) {
        ids.push(dl.usedId, dl.limitId, dl.percentId, dl.reachedId);
      }
    }
    if (catcher) {
      ids.push(
        catcher.wifiClient.status,
        catcher.wifiClient.ssid,
        catcher.wifiClient.signal,
        catcher.wifiClient.band,
        catcher.wifiClient.captiveDetected,
        catcher.wifiClient.captiveUrl
      );
    }
    return ids.filter(Boolean);
  }

  _renderContent() {
    const { main, catcher } = this._resolvePair();
    const title = this._config.title || "Network Summary";
    const navPath = String(this._config.navigation_path || "").trim();

    if (!main && !catcher) {
      return this._renderNoDevice(title, "mdi:router-wireless");
    }

    const primary = main || catcher;
    const hasTwoRouters = Boolean(main && catcher && main.device.id !== catcher.device.id);
    const subtitle = hasTwoRouters ? "2 Teltonika routers" : primary.device.name;

    const mainOffline = Boolean(main && isDeviceUnavailable(this._hass, main.device));
    const catcherOffline = Boolean(catcher && isDeviceUnavailable(this._hass, catcher.device));
    const allOffline = hasTwoRouters ? mainOffline && catcherOffline : mainOffline || catcherOffline;
    if (allOffline) {
      return this._renderOffline(
        title,
        subtitle,
        "mdi:router-wireless",
        hasTwoRouters
          ? "Both routers unreachable. Waiting for Home Assistant to reconnect."
          : "Router unreachable. Waiting for Home Assistant to reconnect."
      );
    }

    // Header status pill: Active WAN (or Wi-Fi Catcher / Cellular fallback)
    let pillText = "Online";
    let pillTone = "ok";
    if (main && !mainOffline && main.failover?.activeWan) {
      const wan = stateVal(this._hass, main.failover.activeWan, "Offline");
      pillText = wan;
      pillTone = wan.toLowerCase() === "offline" ? "err" : "ok";
    } else if (catcher && !catcherOffline && catcher.wifiClient?.status) {
      const st = stateVal(this._hass, catcher.wifiClient.status, "Disconnected");
      pillText = st;
      pillTone = st.toLowerCase() === "connected" ? "ok" : "muted";
    } else if (mainOffline) {
      pillText = "Offline";
      pillTone = "err";
    }

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:router-wireless"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(subtitle)}</div>
        </div>
        <div class="rutos-header-actions">
          <span class="pill ${pillTone}" data-nav-tags="rutos-wan-failover-card">
            <span class="dot"></span>${escapeHtml(pillText)}
          </span>
          ${navPath ? `<span class="sum-chevron"><ha-icon icon="mdi:chevron-right"></ha-icon></span>` : ""}
        </div>
      </div>
    `;

    // Attention alerts (Captive Portal / SIM Data Limit Reached)
    let alertsHtml = "";
    if (this._config.show_alerts !== false) {
      const wc = catcher?.wifiClient;
      if (wc?.captiveDetected && stateVal(this._hass, wc.captiveDetected, "off") === "on") {
        const rawUrl = stateVal(this._hass, wc.captiveUrl, "");
        const href = rawUrl && /^https?:\/\//i.test(rawUrl) ? rawUrl : "http://neverssl.com";
        alertsHtml += `
          <div class="sum-alert-row">
            <div class="sum-alert-left">
              <ha-icon icon="mdi:web-alert"></ha-icon>
              <span>Captive Portal Login Required</span>
            </div>
            <a class="btn primary sm" href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer" data-no-nav="1" style="text-decoration:none;">
              <ha-icon icon="mdi:open-in-new"></ha-icon> Login
            </a>
          </div>
        `;
      }
      const reachedLimits = (main?.cellular?.dataLimits || []).filter(
        (dl) => dl.reachedId && stateVal(this._hass, dl.reachedId, "off") === "on"
      );
      if (reachedLimits.length) {
        const names = reachedLimits.map((d) => d.label).join(", ");
        alertsHtml += `
          <div class="sum-alert-row" data-nav-tags="rutos-cellular-card" data-nav-section="limits">
            <div class="sum-alert-left">
              <ha-icon icon="mdi:sim"></ha-icon>
              <span>Data limit reached: ${escapeHtml(names)}</span>
            </div>
          </div>
        `;
      }
    }

    // SMS Inbox notification row (privacy-safe: count + latest timestamp only, never leaks OTP/text)
    if (this._config.show_sms_alert !== false && main?.sms?.count) {
      const smsCount = stateNum(this._hass, main.sms.count, 0);
      if (smsCount > 0) {
        const latestDate = stateAttr(this._hass, main.sms.count, "latest_date", "");
        const countLabel = `${smsCount} SMS in inbox`;
        alertsHtml += `
          <div class="sum-sms-row" data-nav-tags="rutos-sms-card">
            <div class="sum-sms-left">
              <ha-icon icon="mdi:message-text"></ha-icon>
              <span class="sum-sms-text">
                <strong>${escapeHtml(countLabel)}</strong>${latestDate ? `<span class="sum-sms-preview">· ${escapeHtml(latestDate)}</span>` : ""}
              </span>
            </div>
            ${navPath ? `<span class="sum-chevron"><ha-icon icon="mdi:chevron-right"></ha-icon></span>` : ""}
          </div>
        `;
      }
    }

    // Build compact summary tiles by key, then render in configured order
    const tileMap = new Map();

    // Cellular (with 5-bar graphical signal meter + inline active SIM name on existing sub-line)
    if (this._config.show_cellular !== false && main?.cellular?.operator) {
      if (mainOffline) {
        tileMap.set("cellular", {
          label: "Cellular",
          dot: "",
          barsHtml: renderSignalBars(0, 5, "muted"),
          value: "Offline",
          sub: "Router unreachable",
          navTags: "rutos-cellular-card",
        });
      } else {
        const c = main.cellular;
        const op = stateVal(this._hass, c.operator, "No Carrier");
        const qual = stateNum(this._hass, c.signalQuality, null);
        const netType = stateVal(this._hass, c.networkType, "");
        const reg = stateVal(this._hass, c.registration, "");
        const activeSim =
          stateVal(this._hass, c.activeSimSensor, null) ||
          stateVal(this._hass, c.activeSimSelect, null);
        const dataState = stateVal(this._hass, c.mobileDataConnected, null);
        const dataOn = dataState !== "off";
        const tone = dataOn ? rfMetricTone("quality", qual) || "muted" : "err";
        const bars =
          !dataOn || qual === null
            ? 0
            : qual >= 80
            ? 5
            : qual >= 60
            ? 4
            : qual >= 40
            ? 3
            : qual >= 20
            ? 2
            : qual > 0
            ? 1
            : 0;
        const isRoam = /roam/i.test(reg);
        const shortNet = netType.replace(/\s*\([^)]*\)/g, "").trim();
        const subParts = [
          activeSim || null,
          shortNet || netType || null,
          qual !== null ? `${qual.toFixed(0)}%` : null,
          isRoam ? "Roaming" : null,
        ]
          .filter(Boolean)
          .join(" · ");
        tileMap.set("cellular", {
          label: "Cellular",
          dot: "",
          barsHtml: renderSignalBars(bars, 5, tone),
          value: op,
          sub: subParts || (dataState === "on" ? "Connected" : dataState === "off" ? "Disconnected" : "—"),
          navTags: "rutos-cellular-card",
        });
      }
    }

    // Wi-Fi Catcher (with 4-bar graphical signal meter)
    if (this._config.show_wifi_catcher !== false && catcher?.wifiClient?.status) {
      if (catcherOffline) {
        tileMap.set("wifi_catcher", {
          label: "Wi-Fi Catcher",
          dot: "",
          barsHtml: renderSignalBars(0, 4, "muted"),
          value: "Offline",
          sub: "Router unreachable",
          navTags: "rutos-wifi-client-card",
        });
      } else {
        const wc = catcher.wifiClient;
        const st = stateVal(this._hass, wc.status, "Disconnected");
        const isConn = st.toLowerCase() === "connected";
        const ssid = stateVal(this._hass, wc.ssid, "");
        const dbm = stateNum(this._hass, wc.signal, null);
        const band = stateVal(this._hass, wc.band, "");
        const sig = wifiSignalLevel(dbm);
        const subParts = isConn
          ? [dbm !== null ? `${dbm} dBm` : null, band || null].filter(Boolean).join(" · ")
          : "Not connected";
        tileMap.set("wifi_catcher", {
          label: "Wi-Fi Catcher",
          dot: "",
          barsHtml: renderSignalBars(isConn ? sig.bars : 0, 4, isConn ? sig.tone : "muted"),
          value: isConn ? ssid || "Connected" : st,
          sub: subParts || "Connected",
          navTags: "rutos-wifi-client-card",
        });
      }
    }

    // Active Wi-Fi Access Points (per-AP status list)
    if (this._config.show_aps !== false && main?.network?.aps?.length && !mainOffline) {
      const aps = main.network.aps;
      const rowsHtml = aps
        .map((ap) => {
          const on = ap.switchId ? stateVal(this._hass, ap.switchId, "off") === "on" : false;
          const cnt = ap.clientsId ? stateNum(this._hass, ap.clientsId, 0) : 0;
          return `
            <div class="sum-ap-item ${on ? "" : "off"}">
              <span class="dot ${on ? "ok" : "muted"}" style="width:6px;height:6px;"></span>
              <span class="sum-ap-name">${escapeHtml(ap.ssid)}</span>
              ${cnt > 0 ? `<span class="sum-ap-cnt">${cnt}</span>` : ""}
            </div>
          `;
        })
        .join("");
      tileMap.set("aps", {
        label: "Wi-Fi APs",
        dot: "",
        bodyHtml: `<div class="sum-ap-list">${rowsHtml}</div>`,
        navTags: "rutos-clients-card,rutos-clients-vpn-card",
      });
    }

    // Connected Clients
    if (this._config.show_clients !== false && main?.network?.clientsCount && !mainOffline) {
      const eid = main.network.clientsCount;
      const total = stateNum(this._hass, eid, 0);
      const wifiCnt = stateAttr(this._hass, eid, "wifi_count", 0) || 0;
      const wiredCnt = stateAttr(this._hass, eid, "wired_count", 0) || 0;
      tileMap.set("clients", {
        label: "Clients",
        dot: "",
        value: `${total} ${total === 1 ? "device" : "devices"}`,
        sub: `${wifiCnt} Wi-Fi · ${wiredCnt} Wired`,
        navTags: "rutos-clients-card,rutos-clients-vpn-card",
        navSection: "clients",
      });
    }

    // VPN Tunnels
    if (this._config.show_vpn !== false && main?.network?.vpns?.length && !mainOffline) {
      const vpns = main.network.vpns;
      const upVpns = vpns.filter((v) => {
        const st = stateVal(this._hass, v.statusId, "").toLowerCase();
        return st === "up" || st === "connected" || st === "running";
      });
      const unknownOnly =
        upVpns.length === 0 &&
        vpns.every((v) => !stateVal(this._hass, v.statusId, null));
      const val =
        upVpns.length === 1 && vpns.length === 1
          ? upVpns[0].label
          : unknownOnly
          ? vpns.length === 1
            ? vpns[0].label
            : `${vpns.length} configured`
          : `${upVpns.length} / ${vpns.length} up`;
      const sub =
        upVpns.length > 0
          ? vpns.length === 1
            ? "Connected"
            : upVpns.map((v) => v.label).join(", ")
          : unknownOnly
          ? "Status unknown"
          : vpns.length === 1
          ? `${vpns[0].label} · down`
          : "All tunnels down";
      tileMap.set("vpn", {
        label: "VPN",
        dot: upVpns.length > 0 ? "ok" : "muted",
        value: val,
        sub,
        navTags: "rutos-vpn-card",
      });
    }

    // Cellular Data & SIM Data Limit progress bars
    const limits = main?.cellular?.dataLimits || [];
    const hasUsage = Boolean(main?.cellular?.usage?.today || main?.cellular?.usage?.month);
    if (this._config.show_data_usage !== false && !mainOffline && (limits.length || hasUsage)) {
      const u = main.cellular.usage;
      const today = u.today ? formatDataEntity(this._hass, u.today) : null;
      const month = u.month ? formatDataEntity(this._hass, u.month) : null;

      if (limits.length) {
        const limRows = limits
          .map((dl) => {
            const used = stateNum(this._hass, dl.usedId, null);
            const limit = stateNum(this._hass, dl.limitId, null);
            const pctRaw = stateNum(this._hass, dl.percentId, null);
            const pct =
              pctRaw !== null
                ? pctRaw
                : used !== null && limit && limit > 0
                ? (used / limit) * 100
                : 0;
            const clamped = Math.max(0, Math.min(100, pct));
            const reached = stateVal(this._hass, dl.reachedId, "off") === "on" || pct >= 100;
            const tone = reached ? "err" : usageBarTone(pct);
            const pctLabel = `${pct < 10 ? pct.toFixed(1) : pct.toFixed(0)}%`;
            const titleTip = used !== null && limit !== null ? `${formatMib(used)} / ${formatMib(limit)}` : pctLabel;
            return `
              <div class="sum-lim-item" title="${escapeHtml(titleTip)}">
                <div class="sum-lim-row">
                  <span class="sum-lim-name">${escapeHtml(dl.label)}</span>
                  <span class="sum-lim-val">${escapeHtml(pctLabel)}</span>
                </div>
                <div class="bar-track">
                  <div class="bar-fill ${tone}" style="width:${clamped.toFixed(1)}%;${clamped > 0 ? "min-width:3px;" : ""}"></div>
                </div>
              </div>
            `;
          })
          .join("");
        tileMap.set("data_usage", {
          label: "Cellular Data",
          dot: "",
          rightHtml: today ? `<span class="sum-top-note">${escapeHtml(today)}</span>` : "",
          bodyHtml: `<div class="sum-lim-list">${limRows}</div>`,
          navTags: "rutos-cellular-card",
          navSection: "limits",
        });
      } else {
        tileMap.set("data_usage", {
          label: "Cellular Data",
          dot: "",
          value: today || "—",
          sub: month ? `Month: ${month}` : "Today",
          navTags: "rutos-cellular-card",
          navSection: "usage",
        });
      }
    }

    // Optional GPS
    if (this._config.show_gps === true && main?.gps?.fixStatus && !mainOffline) {
      const g = main.gps;
      const fix = stateVal(this._hass, g.fixStatus, "No Fix");
      const hasFix = fix.toLowerCase() !== "no fix" && fix.toLowerCase() !== "none";
      const dist = stateNum(this._hass, g.distanceHome, null);
      const sats = stateNum(this._hass, g.satellites, null);
      tileMap.set("gps", {
        label: "GPS",
        dot: hasFix ? "ok" : "err",
        value: dist !== null ? `${dist.toFixed(dist >= 100 ? 0 : 2)} km` : fix,
        sub: [hasFix ? fix : "No Fix", sats !== null ? `${sats} sats` : null].filter(Boolean).join(" · "),
        navTags: "rutos-gps-card",
      });
    }

    // Resolve final tile ordering (supports YAML list or comma-separated string)
    const rawOrder = Array.isArray(this._config.tile_order)
      ? this._config.tile_order
      : typeof this._config.tile_order === "string"
      ? this._config.tile_order.split(",").map((s) => s.trim())
      : [];
    const seenKeys = new Set();
    const finalOrder = [];
    for (const k of [...rawOrder, ...DEFAULT_TILE_ORDER]) {
      const key = String(k || "").trim().toLowerCase();
      if (key && !seenKeys.has(key) && tileMap.has(key)) {
        seenKeys.add(key);
        finalOrder.push(tileMap.get(key));
      }
    }

    const gridHtml = finalOrder.length
      ? `
        <div class="sum-grid">
          ${finalOrder
            .map(
              (t) => `
              <div class="sum-chip" data-nav-tags="${escapeHtml(t.navTags || "")}" data-nav-section="${escapeHtml(t.navSection || "")}">
                <div class="sum-chip-top">
                  <span class="chip-label">${t.dot ? `<span class="dot ${t.dot}" style="width:6px;height:6px;"></span>` : ""}${escapeHtml(t.label)}</span>
                  ${t.barsHtml || t.rightHtml || ""}
                </div>
                ${
                  t.bodyHtml
                    ? t.bodyHtml
                    : `<span class="chip-value">${escapeHtml(t.value)}</span>
                       <span class="sum-sub">${escapeHtml(t.sub)}</span>`
                }
              </div>
            `
            )
            .join("")}
        </div>
      `
      : "";

    return `${headerHtml}${alertsHtml}${gridHtml}`;
  }

  _bindEvents() {
    const navPath = String(this._config.navigation_path || "").trim();
    const card = this.shadowRoot.querySelector("ha-card");
    if (!card) return;

    card.classList.toggle("navigable", Boolean(navPath));
    if (navPath) {
      card.setAttribute("role", "link");
      card.setAttribute("tabindex", "0");
    } else {
      card.removeAttribute("role");
      card.removeAttribute("tabindex");
    }

    if (card._rutosNavBound) return;
    card._rutosNavBound = true;

    const navigate = (tagsStr = "", section = "") => {
      const curPath = String(this._config.navigation_path || "").trim();
      if (!curPath) return;
      const tags = tagsStr
        ? tagsStr
            .split(",")
            .map((s) => s.trim().toLowerCase())
            .filter(Boolean)
        : [];
      if (tags.length) {
        window.__rutosNavTarget = {
          tags,
          section: section || null,
          expires: Date.now() + 5000,
        };
      } else {
        window.__rutosNavTarget = null;
      }

      if (/^https?:\/\//i.test(curPath)) {
        window.location.href = curPath;
        return;
      }
      let target = curPath;
      if (!target.startsWith("/")) {
        const seg = (window.location.pathname || "").split("/").filter(Boolean)[0] || "lovelace";
        target = `/${seg}/${target}`;
      }
      if (window.location.protocol === "file:") {
        window.dispatchEvent(
          new CustomEvent("location-changed", {
            detail: { replace: false, path: tags.length ? `${target} → ${tags[0]}` : target },
          })
        );
        if (tags.length) {
          window.dispatchEvent(new CustomEvent("rutos-nav-focus"));
        }
        return;
      }
      window.history.pushState(null, "", target);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
      if (tags.length) {
        window.dispatchEvent(new CustomEvent("rutos-nav-focus"));
        setTimeout(() => window.dispatchEvent(new CustomEvent("rutos-nav-focus")), 150);
      }
    };

    card.addEventListener("click", (e) => {
      if (e.target.closest("a, button, [data-no-nav]")) return;
      const focusEl = e.target.closest("[data-nav-tags]");
      navigate(focusEl?.dataset?.navTags || "", focusEl?.dataset?.navSection || "");
    });

    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        navigate();
      }
    });
  }
}

  // ===== wifi-client-card.js =====
/**
 * custom:rutos-wifi-client-card
 * Interactive Wi-Fi Client (Hotspot / Campground Catcher) card for Teltonika RutOS Manager.
 */
const WIFI_STYLES = `
  .wifi-hero {
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    border-radius: var(--rutos-radius);
    padding: 11px 12px;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }

  .wifi-hero-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }

  .wifi-ssid-block {
    display: flex;
    align-items: center;
    gap: 9px;
    min-width: 0;
  }

  .wifi-ssid {
    font-size: 16px;
    font-weight: 700;
    line-height: 1.2;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .wifi-submeta {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    font-size: 11.5px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
  }

  .wifi-submeta span {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    --mdc-icon-size: 13px;
  }

  .band-cols-hdr {
    display: flex;
    align-items: center;
    padding: 0 10px 0 2px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--rutos-muted);
    margin-top: 2px;
  }

  .band-cols-hdr .col-name {
    flex: 1 1 auto;
  }

  .band-cols-hdr .col-toggles {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .band-cols-hdr .col-toggles span {
    width: 34px;
    text-align: center;
    font-size: 10px;
  }

  .band-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .band-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    font-size: 12px;
  }

  .band-info {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1 1 auto;
    gap: 3px;
  }

  .band-top {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .band-name {
    font-weight: 600;
    font-size: 12.5px;
  }

  .band-meta {
    font-size: 11px;
    color: var(--rutos-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .band-controls {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }

  .scan-toggle {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 6px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    cursor: pointer;
    font-size: 12px;
    font-weight: 600;
    color: var(--primary-text-color);
    --mdc-icon-size: 16px;
  }

  .scan-toggle:hover {
    background: var(--rutos-surface-hover);
  }

  .net-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
    max-height: 290px;
    overflow-y: auto;
    padding-right: 2px;
  }

  .net-item {
    flex-shrink: 0;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    overflow: hidden;
    transition: border-color 0.15s ease;
  }

  .net-item.selected {
    border-color: var(--rutos-accent);
    background: var(--card-background-color, var(--ha-card-background, transparent));
  }

  .net-row {
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 9px 10px;
    min-height: 38px;
    cursor: pointer;
    user-select: none;
  }

  .net-row:hover {
    background: var(--rutos-surface-hover);
  }

  .net-ssid {
    font-size: 13px;
    font-weight: 600;
    flex: 1 1 auto;
    min-width: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .net-badges {
    display: flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
    font-size: 11px;
    color: var(--rutos-muted);
    --mdc-icon-size: 14px;
  }

  .band-tag {
    padding: 1px 5px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: 600;
    background: var(--rutos-surface-strong);
    color: var(--rutos-muted);
  }

  .connect-drawer {
    padding: 8px 10px 10px;
    border-top: 1px solid var(--rutos-border);
    display: flex;
    flex-direction: column;
    gap: 7px;
    background: var(--card-background-color, var(--ha-card-background, transparent));
  }

  .pwd-row {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .pwd-wrap {
    position: relative;
    flex: 1 1 auto;
    display: flex;
    align-items: center;
  }

  .pwd-wrap .input {
    padding-right: 32px;
  }

  .pwd-eye {
    position: absolute;
    right: 6px;
    background: none;
    border: none;
    color: var(--rutos-muted);
    cursor: pointer;
    padding: 2px;
    display: flex;
    --mdc-icon-size: 16px;
  }

  .portal-body {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .portal-title {
    font-weight: 700;
    font-size: 12.5px;
  }

  .portal-sub {
    font-size: 11.5px;
    color: var(--rutos-muted);
  }

  .manual-link {
    background: none;
    border: none;
    color: var(--rutos-accent);
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    padding: 2px 0;
    align-self: flex-start;
    font-family: inherit;
  }
`;

class RutosWifiClientCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_band_controls: true,
      expand_scanner: false,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "Wi-Fi Catcher", show_band_controls: true };
  }

  constructor() {
    super();
    this._selectedSsid = null;
    this._passwordDraft = "";
    this._showPassword = false;
    this._scannerOpen = null;
    this._manualMode = false;
    this._manualSsid = "";
  }

  get extraStyles() {
    return WIFI_STYLES;
  }

  getCardSize() {
    return 5;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 3 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "wifiClient");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "wifiClient");
    if (!dev) return [];
    const data = extractDeviceEntities(hass, dev);
    const wc = data.wifiClient;
    const ids = [
      wc.status,
      wc.ssid,
      wc.signal,
      wc.bitrate,
      wc.band,
      wc.captiveDetected,
      wc.captiveUrl,
      wc.availableNetworks,
      wc.primaryWan,
    ];
    for (const bw of wc.bandWans || []) {
      ids.push(
        bw.failoverSwitch,
        bw.failoverStatus,
        bw.wanSwitch,
        bw.wanStatus,
        bw.wanIp,
        bw.wanProtocol,
        bw.wanConnectedSince
      );
    }
    return ids.filter(Boolean);
  }

  _getScannedNetworks(availEntityId) {
    if (!availEntityId) return [];
    const nets = stateAttr(this._hass, availEntityId, "networks", null);
    if (Array.isArray(nets) && nets.length) {
      return [...nets].sort((a, b) => (Number(b.signal) || -999) - (Number(a.signal) || -999));
    }
    const opts = stateAttr(this._hass, availEntityId, "options", []);
    if (!Array.isArray(opts)) return [];
    return opts
      .filter((o) => o && o !== "Press Scan Wi-Fi Networks")
      .map((ssid) => ({ ssid, signal: null, bands: [], encryption: "unknown" }));
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "Wi-Fi Catcher";
    if (!data) {
      return this._renderNoDevice(title, "mdi:wifi-arrow-up-down");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:wifi-arrow-up-down");
    }

    const wc = data.wifiClient;
    const status = stateVal(this._hass, wc.status, "Disconnected");
    const statusLow = status.toLowerCase();
    const isConnected = statusLow === "connected";
    const isConnecting = statusLow === "connecting";
    const isError = statusLow === "error";

    const connectedSsid = stateVal(this._hass, wc.ssid, "");
    const signalDbm = stateNum(this._hass, wc.signal, null);
    const bitrate = stateNum(this._hass, wc.bitrate, null);
    const band = stateVal(this._hass, wc.band, "");
    const encryption = stateAttr(this._hass, wc.ssid, "encryption", "");

    const captiveOn = stateVal(this._hass, wc.captiveDetected, "off") === "on";
    const captiveUrlRaw = stateVal(this._hass, wc.captiveUrl, "");
    const portalHref =
      captiveUrlRaw && /^https?:\/\//i.test(captiveUrlRaw) ? captiveUrlRaw : "http://neverssl.com";
    const wifiWanBlocked = Boolean(stateAttr(this._hass, wc.captiveDetected, "wifi_wan_blocked", false));

    const statusPillClass = isConnected ? "ok" : isConnecting ? "warn" : isError ? "err" : "muted";
    const scanning = this._busyKeys.has("scan");
    const connecting = this._busyKeys.has("connect");

    const scanned = this._getScannedNetworks(wc.availableNetworks);
    const showScanner =
      this._scannerOpen !== null
        ? this._scannerOpen
        : !isConnected || Boolean(this._config.expand_scanner);

    const forgetConfirm = this._confirmKey === "forget";

    // Header
    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:wifi-arrow-up-down"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        <div class="rutos-header-actions">
          <span class="pill ${statusPillClass} clickable" data-more-info="${escapeHtml(wc.status || "")}">
            <span class="dot ${isConnecting ? "pulse" : ""}"></span>
            ${escapeHtml(status)}
          </span>
          ${
            wc.scanBtn
              ? `<button class="btn sm muted-soft" id="btn-scan" title="Scan Wi-Fi networks" ${scanning ? "disabled" : ""}>
                  <ha-icon icon="${scanning ? "mdi:loading" : "mdi:wifi-sync"}" class="${scanning ? "spin" : ""}"></ha-icon>
                </button>`
              : ""
          }
        </div>
      </div>
    `;

    // Captive Portal alert
    const captiveHtml = captiveOn
      ? `
        <div class="alert-banner clickable" data-more-info="${escapeHtml(wc.captiveDetected || "")}">
          <ha-icon icon="mdi:web-alert"></ha-icon>
          <div class="portal-body">
            <div class="portal-title">Captive Portal Login Required</div>
            <div class="portal-sub">${
              wifiWanBlocked
                ? "Hotspot is blocking internet traffic until you sign in."
                : "Sign in to activate internet access on this hotspot."
            }</div>
          </div>
          <a class="btn primary sm" href="${escapeHtml(portalHref)}" target="_blank" rel="noopener noreferrer" style="text-decoration:none;">
            <ha-icon icon="mdi:open-in-new"></ha-icon> Login
          </a>
        </div>
      `
      : "";

    // Connected Hero + Dual-band controls
    let connectedHtml = "";
    if (isConnected) {
      const sig = wifiSignalLevel(signalDbm);
      const preferredBand = stateVal(this._hass, wc.primaryWan, "");
      const normBand = (s) => String(s || "").toLowerCase().replace(/^wi-?fi\s+/i, "").trim();

      let bandsHtml = "";
      if (this._config.show_band_controls !== false && wc.bandWans.length) {
        const hasBandSw = wc.bandWans.some((bw) => Boolean(bw.wanSwitch));
        const rows = wc.bandWans
          .map((bw) => {
            const foState = stateVal(this._hass, bw.failoverStatus, null);
            const wanSt = stateVal(this._hass, bw.wanStatus, null);
            const dispState = foState || wanSt || "unknown";
            const tone = failoverTone(dispState);
            const statusEid = bw.failoverStatus || bw.wanStatus || "";
            const ip = stateVal(this._hass, bw.wanIp, null);
            const proto = stateVal(this._hass, bw.wanProtocol, null);
            const since = stateVal(this._hass, bw.wanConnectedSince, null);
            const wanOn = stateVal(this._hass, bw.wanSwitch, "off") === "on";
            const isPreferred =
              Boolean(preferredBand) &&
              (preferredBand === bw.label ||
                (bw.band && normBand(preferredBand) === normBand(bw.band)));

            const metaSpans = [];
            if (ip) metaSpans.push(`<span class="clickable" data-more-info="${escapeHtml(bw.wanIp)}">${escapeHtml(ip)}</span>`);
            if (proto) metaSpans.push(`<span class="clickable" data-more-info="${escapeHtml(bw.wanProtocol)}">${escapeHtml(proto)}</span>`);
            if (since) metaSpans.push(`<span class="clickable" data-more-info="${escapeHtml(bw.wanConnectedSince)}">${escapeHtml(formatDurationSince(since))}</span>`);

            return `
              <div class="band-row">
                <div class="band-info">
                  <div class="band-top">
                    <span class="band-name">${escapeHtml(bw.band || bw.label)}</span>
                    <span class="pill sm ${tone} clickable" data-more-info="${escapeHtml(statusEid)}">
                      <span class="dot"></span>${escapeHtml(dispState)}
                    </span>
                  </div>
                  <div class="band-meta mono">${metaSpans.length ? metaSpans.join(" · ") : "Inactive"}</div>
                </div>
                <div class="band-controls">
                  ${
                    wc.primaryWan
                      ? `<button class="btn star-pill ${isPreferred ? "primary" : ""}" data-prefer-band="${escapeHtml(
                          bw.label
                        )}" title="Prefer ${escapeHtml(bw.label)} as primary band">
                          <ha-icon icon="${isPreferred ? "mdi:star" : "mdi:star-outline"}"></ha-icon>
                        </button>`
                      : ""
                  }
                  ${
                    bw.wanSwitch
                      ? `<button class="switch ${wanOn ? "on" : ""}" data-toggle-switch="${escapeHtml(
                          bw.wanSwitch
                        )}" title="Enable/Disable ${escapeHtml(bw.label)} WAN" role="switch" aria-checked="${wanOn}"></button>`
                      : ""
                  }
                </div>
              </div>
            `;
          })
          .join("");
        const hdr = `
          <div class="band-cols-hdr">
            <span class="col-name">Band Priority</span>
            <div class="col-toggles">
              ${wc.primaryWan ? `<span>1st</span>` : ""}
              ${hasBandSw ? `<span>WAN</span>` : ""}
            </div>
          </div>
        `;
        bandsHtml = `${hdr}<div class="band-list">${rows}</div>`;
      }

      connectedHtml = `
        <div class="wifi-hero">
          <div class="wifi-hero-top">
            <div class="wifi-ssid-block">
              <span class="clickable" data-more-info="${escapeHtml(wc.signal || "")}" title="Wi-Fi Signal">
                ${renderSignalBars(sig.bars, 4, sig.tone)}
              </span>
              <div style="min-width:0;">
                <div class="wifi-ssid clickable" data-more-info="${escapeHtml(wc.ssid || "")}">${escapeHtml(connectedSsid || "Connected")}</div>
                <div class="wifi-submeta">
                  ${
                    signalDbm !== null
                      ? `<span class="clickable" data-more-info="${escapeHtml(wc.signal)}">${signalDbm} dBm</span>`
                      : ""
                  }
                  ${
                    bitrate !== null
                      ? `<span class="clickable" data-more-info="${escapeHtml(wc.bitrate)}">${escapeHtml(
                          formatSpeed(bitrate)
                        )}</span>`
                      : ""
                  }
                  ${band ? `<span class="clickable" data-more-info="${escapeHtml(wc.band || "")}">${escapeHtml(band)}</span>` : ""}
                  ${encryption ? `<span>${escapeHtml(encryption)}</span>` : ""}
                </div>
              </div>
            </div>
            <div class="rutos-header-actions">
              ${
                wc.disconnectBtn
                  ? `<button class="btn sm warn-soft" id="btn-disconnect" title="Disconnect Wi-Fi client">
                      <ha-icon icon="mdi:wifi-off"></ha-icon>
                    </button>`
                  : ""
              }
              ${
                wc.forgetBtn
                  ? `<button class="btn sm ${forgetConfirm ? "confirming" : "err-soft"}" id="btn-forget" title="Forget saved Wi-Fi network">
                      <ha-icon icon="mdi:wifi-remove"></ha-icon>${forgetConfirm ? " Confirm?" : ""}
                    </button>`
                  : ""
              }
            </div>
          </div>
        </div>
        ${bandsHtml}
      `;
    } else if (statusLow !== "disconnected" && wc.forgetBtn) {
      connectedHtml = `
        <div class="wifi-hero">
          <div class="wifi-hero-top">
            <div class="wifi-submeta">
              <span>${isConnecting ? "Connecting to Wi-Fi hotspot…" : "Failed to connect — check password or forget network."}</span>
            </div>
            <button class="btn sm ${forgetConfirm ? "confirming" : "err-soft"}" id="btn-forget">
              <ha-icon icon="mdi:wifi-remove"></ha-icon> ${forgetConfirm ? "Confirm?" : "Forget"}
            </button>
          </div>
        </div>
      `;
    }

    // Scanner collapsible bar when connected
    const toggleHtml = isConnected
      ? `
        <button class="scan-toggle" id="btn-toggle-scanner" type="button">
          <span>${showScanner ? "Hide Available Networks" : `Switch Network${scanned.length ? ` (${scanned.length} found)` : ""}`}</span>
          <ha-icon icon="${showScanner ? "mdi:chevron-up" : "mdi:chevron-down"}"></ha-icon>
        </button>
      `
      : "";

    // Scanned networks picker
    let scannerHtml = "";
    if (showScanner) {
      let listInner = "";
      if (scanned.length) {
        listInner = scanned
          .map((net) => {
            const ssid = String(net.ssid || "");
            const isSel = !this._manualMode && this._selectedSsid === ssid;
            const isCur = isConnected && connectedSsid === ssid;
            const sig = wifiSignalLevel(net.signal);
            const enc = String(net.encryption || "").toLowerCase();
            const isOpen = enc === "open" || enc === "none";
            const bands = Array.isArray(net.bands) ? net.bands : [];
            const bandBadges = bands
              .map((b) =>
                b.includes("5")
                  ? `<span class="band-tag">5G</span>`
                  : `<span class="band-tag">2.4G</span>`
              )
              .join("");

            const drawerHtml = isSel
              ? `
                <div class="connect-drawer">
                  <div class="pwd-row">
                    ${
                      isOpen
                        ? `<span class="rutos-subtitle" style="flex:1;">Open network — no password required</span>`
                        : `<div class="pwd-wrap">
                            <input
                              class="input"
                              id="wifi-pwd-input"
                              type="${this._showPassword ? "text" : "password"}"
                              autocomplete="off"
                              placeholder="Wi-Fi password (empty if open)"
                              value="${escapeHtml(this._passwordDraft)}"
                            />
                            <button class="pwd-eye" id="btn-toggle-pwd" type="button" title="Show/hide password">
                              <ha-icon icon="${this._showPassword ? "mdi:eye-off" : "mdi:eye"}"></ha-icon>
                            </button>
                          </div>`
                    }
                    <button class="btn primary" id="btn-connect" ${connecting ? "disabled" : ""}>
                      <ha-icon icon="${connecting ? "mdi:loading" : "mdi:wifi-plus"}" class="${connecting ? "spin" : ""}"></ha-icon>
                      ${connecting ? "Joining…" : "Connect"}
                    </button>
                  </div>
                </div>
              `
              : "";

            return `
              <div class="net-item ${isSel ? "selected" : ""}">
                <div class="net-row" data-select-ssid="${escapeHtml(ssid)}">
                  ${renderSignalBars(sig.bars, 4, sig.tone)}
                  <div class="net-ssid">
                    <span>${escapeHtml(ssid)}</span>
                    ${isCur ? `<span class="pill sm ok">Connected</span>` : ""}
                  </div>
                  <div class="net-badges">
                    ${bandBadges}
                    <ha-icon icon="${isOpen ? "mdi:lock-open-variant-outline" : "mdi:lock-outline"}" title="${escapeHtml(net.encryption || "Secured")}"></ha-icon>
                    ${net.signal != null ? `<span class="mono">${net.signal}</span>` : ""}
                  </div>
                </div>
                ${drawerHtml}
              </div>
            `;
          })
          .join("");
      } else {
        listInner = `
          <div class="empty-state">
            No scanned networks yet. Tap <strong>Scan</strong> above to discover nearby hotspots.
          </div>
        `;
      }

      const manualHtml = this._manualMode
        ? `
          <div class="net-item selected">
            <div class="connect-drawer" style="border-top:none;">
              <input class="input" id="manual-ssid-input" type="text" placeholder="Hidden / Manual SSID name" value="${escapeHtml(this._manualSsid)}" />
              <div class="pwd-row">
                <div class="pwd-wrap">
                  <input
                    class="input"
                    id="wifi-pwd-input"
                    type="${this._showPassword ? "text" : "password"}"
                    autocomplete="off"
                    placeholder="Wi-Fi password (optional)"
                    value="${escapeHtml(this._passwordDraft)}"
                  />
                  <button class="pwd-eye" id="btn-toggle-pwd" type="button">
                    <ha-icon icon="${this._showPassword ? "mdi:eye-off" : "mdi:eye"}"></ha-icon>
                  </button>
                </div>
                <button class="btn primary" id="btn-connect" ${connecting ? "disabled" : ""}>Connect</button>
              </div>
            </div>
          </div>
        `
        : "";

      scannerHtml = `
        <div class="rutos-section-label">
          <span>Available Networks${scanned.length ? ` (${scanned.length})` : ""}</span>
          <button class="manual-link" id="btn-manual-ssid" type="button">
            ${this._manualMode ? "Cancel manual" : "+ Hidden SSID"}
          </button>
        </div>
        ${manualHtml}
        <div class="net-list" data-scroll-key="wifi-nets">${listInner}</div>
      `;
    }

    return `${headerHtml}${captiveHtml}${connectedHtml}${toggleHtml}${scannerHtml}`;
  }

  _bindEvents() {
    const data = this._resolve();
    if (!data) return;
    const wc = data.wifiClient;

    this.shadowRoot.getElementById("btn-scan")?.addEventListener("click", () => {
      if (!wc.scanBtn) return;
      this._scannerOpen = true;
      this._runAction(
        "scan",
        () => this._callService("button", "press", { entity_id: wc.scanBtn }),
        "Wi-Fi scan completed"
      );
    });

    this.shadowRoot.getElementById("btn-disconnect")?.addEventListener("click", () => {
      if (!wc.disconnectBtn) return;
      this._runAction(
        "disconnect",
        () => this._callService("button", "press", { entity_id: wc.disconnectBtn }),
        "Disconnected from Wi-Fi"
      );
    });

    this.shadowRoot.getElementById("btn-forget")?.addEventListener("click", () => {
      if (!wc.forgetBtn) return;
      this._handleConfirm("forget", () => {
        this._runAction(
          "forget",
          () => this._callService("button", "press", { entity_id: wc.forgetBtn }),
          "Saved Wi-Fi network forgotten"
        );
      });
    });

    this.shadowRoot.getElementById("btn-toggle-scanner")?.addEventListener("click", () => {
      const status = stateVal(this._hass, wc.status, "Disconnected").toLowerCase();
      const currentlyOpen =
        this._scannerOpen !== null
          ? this._scannerOpen
          : status !== "connected" || Boolean(this._config.expand_scanner);
      this._scannerOpen = !currentlyOpen;
      this._requestRender();
    });

    this.shadowRoot.getElementById("btn-manual-ssid")?.addEventListener("click", () => {
      this._manualMode = !this._manualMode;
      if (this._manualMode) this._selectedSsid = null;
      this._requestRender();
    });

    this.shadowRoot.querySelectorAll("[data-select-ssid]").forEach((row) => {
      row.addEventListener("click", () => {
        const ssid = row.dataset.selectSsid;
        this._manualMode = false;
        this._selectedSsid = this._selectedSsid === ssid ? null : ssid;
        this._passwordDraft = "";
        this._requestRender();
      });
    });

    const pwdInput = this.shadowRoot.getElementById("wifi-pwd-input");
    pwdInput?.addEventListener("input", (e) => {
      this._passwordDraft = e.target.value;
    });
    pwdInput?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        this._doConnect(data);
      }
    });

    const manualInput = this.shadowRoot.getElementById("manual-ssid-input");
    manualInput?.addEventListener("input", (e) => {
      this._manualSsid = e.target.value;
    });

    this.shadowRoot.getElementById("btn-toggle-pwd")?.addEventListener("click", () => {
      this._showPassword = !this._showPassword;
      this._requestRender();
    });

    this.shadowRoot.getElementById("btn-connect")?.addEventListener("click", () => {
      this._doConnect(data);
    });

    this.shadowRoot.querySelectorAll("[data-prefer-band]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const bandLabel = btn.dataset.preferBand;
        if (!wc.primaryWan || !bandLabel) return;
        const opts = stateAttr(this._hass, wc.primaryWan, "options", []);
        const norm = (s) => String(s || "").toLowerCase().replace(/^wi-?fi\s+/i, "").trim();
        const option =
          (Array.isArray(opts) &&
            (opts.find((o) => o === bandLabel) || opts.find((o) => norm(o) === norm(bandLabel)))) ||
          bandLabel;
        this._runAction(
          `prefer_${option}`,
          () =>
            this._callService("select", "select_option", {
              entity_id: wc.primaryWan,
              option,
            }),
          `Preferred band set to ${option}`
        );
      });
    });

    this.shadowRoot.querySelectorAll("[data-toggle-switch]").forEach((sw) => {
      sw.addEventListener("click", () => {
        const eid = sw.dataset.toggleSwitch;
        if (!eid) return;
        this._runAction(`sw_${eid}`, () => this._callService("switch", "toggle", { entity_id: eid }));
      });
    });
  }

  _doConnect(data) {
    const ssid = (this._manualMode ? this._manualSsid : this._selectedSsid || "").trim();
    if (!ssid) {
      this._setToast("Enter or select a Wi-Fi network first");
      return;
    }
    const password = this._passwordDraft;
    const svcData = {
      device_id: data.device.id,
      ssid,
    };
    if (password) svcData.password = password;

    this._runAction(
      "connect",
      async () => {
        await this._callService(INTEGRATION_DOMAIN, "wifi_connect", svcData);
        this._passwordDraft = "";
        this._selectedSsid = null;
        this._manualMode = false;
        this._scannerOpen = false;
      },
      `Connecting to ${ssid}…`
    );
  }
}

  // ===== wan-failover-card.js =====
/**
 * custom:rutos-wan-failover-card
 * Clean, native-HA Multi-WAN & Failover stack visually unified with Wi-Fi Catcher:
 * interface name + round status pill, clickable IP/proto/uptime, pill ★ Primary button,
 * and aligned WAN / Failover switches.
 */
const WAN_STYLES = `
  .wan-cols-hdr {
    display: flex;
    align-items: center;
    padding: 0 10px 0 2px;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: var(--rutos-muted);
    margin-top: 2px;
  }

  .wan-cols-hdr .col-name {
    flex: 1 1 auto;
  }

  .wan-cols-hdr .col-toggles {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .wan-cols-hdr .col-toggles span {
    width: 34px;
    text-align: center;
    font-size: 10px;
  }

  .wan-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .wan-item {
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    overflow: hidden;
  }

  .wan-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 7px 10px;
  }

  .wan-lead {
    display: flex;
    align-items: center;
    gap: 9px;
    flex: 1 1 auto;
    min-width: 0;
    cursor: pointer;
  }

  .wan-ico {
    color: var(--rutos-muted);
    --mdc-icon-size: 16px;
    display: inline-flex;
    flex-shrink: 0;
    transition: opacity 0.15s ease;
  }

  .wan-ico.off {
    opacity: 0.42;
  }

  .wan-main {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .wan-top {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }

  .wan-name {
    font-size: 12.5px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .wan-meta {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 11px;
    color: var(--rutos-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .wan-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }

  .wan-details {
    padding: 7px 10px 9px;
    border-top: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    font-size: 11.5px;
    color: var(--rutos-muted);
  }

  .wan-details strong {
    color: var(--primary-text-color);
    font-weight: 600;
  }
`;

class RutosWanFailoverCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_wan_switches: true,
      show_reorder: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "Internet & Multi-WAN", show_wan_switches: true, show_reorder: true };
  }

  constructor() {
    super();
    this._expandedSlug = null;
  }

  get extraStyles() {
    return WAN_STYLES;
  }

  getCardSize() {
    return 5;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 3 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "failover");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "failover");
    if (!dev) return [];
    const data = extractDeviceEntities(hass, dev);
    const ids = [data.failover.activeWan, data.failover.primaryWan];
    for (const w of data.failover.wans) {
      ids.push(
        w.failoverSwitch,
        w.failoverStatus,
        w.wanSwitch,
        w.wanStatus,
        w.wanIp,
        w.wanProtocol,
        w.wanConnectedSince
      );
    }
    return ids.filter(Boolean);
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "Internet & Multi-WAN";
    if (!data) {
      return this._renderNoDevice(title, "mdi:wan");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:wan");
    }

    const fo = data.failover;
    const activeWanLabel = stateVal(this._hass, fo.activeWan, "Offline");
    const primaryWanLabel = stateVal(this._hass, fo.primaryWan, "");
    const activeTone = activeWanLabel.toLowerCase() === "offline" ? "err" : "ok";

    const showWanSw = this._config.show_wan_switches !== false;
    const showPromote = this._config.show_reorder !== false;
    const wans = fo.wans || [];
    const hasAnyWanSw = showWanSw && wans.some((w) => Boolean(w.wanSwitch));
    const hasAnyFoSw = wans.some((w) => Boolean(w.failoverSwitch));

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:wan"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        <div class="rutos-header-actions">
          <span class="pill ${activeTone} clickable" data-more-info="${escapeHtml(fo.activeWan || "")}">
            <span class="dot"></span>
            ${escapeHtml(activeWanLabel)}
          </span>
        </div>
      </div>
    `;

    if (!wans.length) {
      return `${headerHtml}<div class="empty-state">No WAN or Failover interfaces found on ${escapeHtml(data.device.name)}.</div>`;
    }

    const colHeaderHtml = `
      <div class="wan-cols-hdr">
        <span class="col-name">Interface Priority</span>
        <div class="col-toggles">
          ${showPromote ? `<span>1st</span>` : ""}
          ${hasAnyWanSw ? `<span>WAN</span>` : ""}
          ${hasAnyFoSw ? `<span>FO</span>` : ""}
        </div>
      </div>
    `;

    const rowsHtml = wans
      .map((w, idx) => {
        const foSt = stateVal(this._hass, w.failoverStatus, null);
        const linkSt = stateVal(this._hass, w.wanStatus, null);
        const dispStatus = foSt || linkSt || "unknown";
        const tone = failoverTone(dispStatus);
        const statusEid = w.failoverStatus || w.wanStatus || "";

        const ip = stateVal(this._hass, w.wanIp, null);
        const proto = stateVal(this._hass, w.wanProtocol, null);
        const since = stateVal(this._hass, w.wanConnectedSince, null);
        const gateway = stateAttr(this._hass, w.wanIp, "gateway", null);
        const dns = stateAttr(this._hass, w.wanIp, "dns_servers", null);
        const ipv6 = stateAttr(this._hass, w.wanIp, "ipv6_address", null);

        const foOn = w.failoverSwitch ? stateVal(this._hass, w.failoverSwitch, "off") === "on" : false;
        const wanOn = w.wanSwitch ? stateVal(this._hass, w.wanSwitch, "off") === "on" : false;
        const icoOff = dispStatus.toLowerCase() === "disabled" || (Boolean(w.wanSwitch) && !wanOn);
        const isPrimary = primaryWanLabel ? primaryWanLabel === w.label : idx === 0;

        const metaSpans = [];
        if (ip) metaSpans.push(`<span class="clickable" data-more-info="${escapeHtml(w.wanIp)}">${escapeHtml(ip)}</span>`);
        if (proto) metaSpans.push(`<span class="clickable" data-more-info="${escapeHtml(w.wanProtocol)}">${escapeHtml(proto)}</span>`);
        if (since) metaSpans.push(`<span class="clickable" data-more-info="${escapeHtml(w.wanConnectedSince)}">${escapeHtml(formatDurationSince(since))}</span>`);

        const isExpanded = this._expandedSlug === w.slug;
        const detailsParts = [];
        if (foSt && linkSt && w.wanStatus) {
          detailsParts.push(
            `<span>Link: <strong class="clickable" data-more-info="${escapeHtml(w.wanStatus)}">${escapeHtml(linkSt)}</strong></span>`
          );
        }
        if (w.iface) detailsParts.push(`<span>ID: <strong>${escapeHtml(w.iface)}</strong></span>`);
        if (gateway) detailsParts.push(`<span>GW: <strong>${escapeHtml(gateway)}</strong></span>`);
        if (Array.isArray(dns) && dns.length) {
          detailsParts.push(`<span>DNS: <strong>${escapeHtml(dns.slice(0, 2).join(", "))}</strong></span>`);
        }
        if (ipv6) detailsParts.push(`<span>IPv6: <strong>${escapeHtml(ipv6)}</strong></span>`);

        const detailsHtml =
          isExpanded && detailsParts.length
            ? `<div class="wan-details mono">${detailsParts.join("")}</div>`
            : "";

        return `
          <div class="wan-item">
            <div class="wan-row">
              <div class="wan-lead" data-expand-wan="${escapeHtml(w.slug)}">
                <span class="wan-ico ${icoOff ? "off" : ""}"><ha-icon icon="${wanIconFor(w)}"></ha-icon></span>
                <div class="wan-main">
                  <div class="wan-top">
                    <span class="wan-name">${escapeHtml(w.label)}</span>
                    <span class="pill sm ${tone} clickable" data-more-info="${escapeHtml(statusEid)}">
                      <span class="dot"></span>${escapeHtml(dispStatus)}
                    </span>
                  </div>
                  <div class="wan-meta mono">${metaSpans.length ? metaSpans.join(" · ") : "Inactive"}</div>
                </div>
              </div>
              <div class="wan-actions">
                ${
                  showPromote
                    ? `<button
                        class="btn star-pill ${isPrimary ? "primary" : ""}"
                        data-promote="${escapeHtml(w.label)}"
                        title="${isPrimary ? `${escapeHtml(w.label)} is Primary WAN` : `Set ${escapeHtml(w.label)} as Primary WAN`}"
                      >
                        <ha-icon icon="${isPrimary ? "mdi:star" : "mdi:star-outline"}"></ha-icon>
                      </button>`
                    : ""
                }
                ${
                  hasAnyWanSw
                    ? w.wanSwitch
                      ? `<button class="switch ${wanOn ? "on" : ""}" data-toggle-sw="${escapeHtml(
                          w.wanSwitch
                        )}" title="WAN ${escapeHtml(w.label)} power" role="switch" aria-checked="${wanOn}"></button>`
                      : `<span style="width:34px;"></span>`
                    : ""
                }
                ${
                  hasAnyFoSw
                    ? w.failoverSwitch
                      ? `<button class="switch ${foOn ? "on" : ""}" data-toggle-sw="${escapeHtml(
                          w.failoverSwitch
                        )}" title="Failover ${escapeHtml(w.label)}" role="switch" aria-checked="${foOn}"></button>`
                      : `<span style="width:34px;"></span>`
                    : ""
                }
              </div>
            </div>
            ${detailsHtml}
          </div>
        `;
      })
      .join("");

    return `${headerHtml}${colHeaderHtml}<div class="wan-list">${rowsHtml}</div>`;
  }

  _bindEvents() {
    const data = this._resolve();
    if (!data) return;
    const fo = data.failover;
    const wans = fo.wans || [];

    this.shadowRoot.querySelectorAll("[data-expand-wan]").forEach((el) => {
      el.addEventListener("click", () => {
        const slug = el.dataset.expandWan;
        this._expandedSlug = this._expandedSlug === slug ? null : slug;
        this._requestRender();
      });
    });

    this.shadowRoot.querySelectorAll("[data-toggle-sw]").forEach((sw) => {
      sw.addEventListener("click", () => {
        const eid = sw.dataset.toggleSw;
        if (!eid) return;
        this._runAction(`sw_${eid}`, () => this._callService("switch", "toggle", { entity_id: eid }));
      });
    });

    this.shadowRoot.querySelectorAll("[data-promote]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const label = btn.dataset.promote;
        if (fo.primaryWan) {
          this._runAction(
            `prom_${label}`,
            () =>
              this._callService("select", "select_option", {
                entity_id: fo.primaryWan,
                option: label,
              }),
            `${label} set as Primary WAN`
          );
        } else {
          const target = wans.find((w) => w.label === label);
          if (!target) return;
          const ordered = [target, ...wans.filter((w) => w !== target)]
            .map((w) => w.iface || w.label)
            .join(", ");
          this._runAction(
            `prom_${label}`,
            () =>
              this._callService(INTEGRATION_DOMAIN, "set_failover_order", {
                device_id: data.device.id,
                interfaces: ordered,
              }),
            `${label} set as Primary WAN`
          );
        }
      });
    });
  }
}

  // ===== cellular-card.js =====
/**
 * custom:rutos-cellular-card
 * Cellular RF telemetry, SIM / Primary SIM / eSIM switching, Data Roaming switches,
 * Data Usage summary, and visual per-SIM Data Limit progress bars with inline Reset.
 */
const CELLULAR_STYLES = `
  .cell-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 9px 11px;
    border-radius: var(--rutos-radius);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    flex-wrap: wrap;
  }

  .cell-op-wrap {
    display: flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
  }

  .cell-op-name {
    font-size: 14.5px;
    font-weight: 700;
    line-height: 1.2;
  }

  .cell-op-meta {
    font-size: 11.5px;
    color: var(--rutos-muted);
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-top: 2px;
  }

  .cell-speed-col {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 11.5px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
    margin-left: auto;
  }

  .cell-speed-col span {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    --mdc-icon-size: 13px;
  }

  .sim-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }

  .sim-field {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }

  .sim-field.full {
    grid-column: 1 / -1;
  }

  .sim-field label {
    font-size: 10.5px;
    font-weight: 600;
    color: var(--rutos-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }

  .roam-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .roam-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    font-size: 12.5px;
    font-weight: 500;
  }

  .roam-label {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
    --mdc-icon-size: 16px;
    color: var(--primary-text-color);
  }

  .roam-label ha-icon {
    color: var(--rutos-muted);
    flex-shrink: 0;
    transition: opacity 0.15s ease;
  }

  .roam-row.off .roam-label ha-icon {
    opacity: 0.42;
  }

  .limit-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .limit-card {
    padding: 9px 10px;
    border-radius: var(--rutos-radius);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .limit-card.reached {
    border-color: color-mix(in srgb, var(--rutos-err) 45%, transparent);
  }

  .limit-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .limit-name {
    font-size: 12.5px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }

  .limit-nums {
    font-size: 12px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }

  .limit-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 11px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
  }
`;

class RutosCellularCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_sim_controls: true,
      show_roaming_switches: true,
      show_rf_metrics: true,
      show_usage: true,
      show_data_limits: true,
      show_reboot_modem: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "Cellular & Data" };
  }

  get extraStyles() {
    return CELLULAR_STYLES;
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 4 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "cellular");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "cellular");
    if (!dev) return [];
    const c = extractDeviceEntities(hass, dev).cellular;
    const ids = [
      c.activeSimSelect,
      c.activeSimSensor,
      c.primarySimSelect,
      c.esimProfileSelect,
      c.operator,
      c.networkType,
      c.signalQuality,
      c.band,
      c.registration,
      c.rsrp,
      c.rsrq,
      c.rssi,
      c.sinr,
      c.modemTemp,
      c.downloadSpeed,
      c.uploadSpeed,
      c.mobileDataConnected,
      c.usage.today,
      c.usage.yesterday,
      c.usage.month,
      c.usage.lastMonth,
    ];
    for (const r of c.denyRoaming) ids.push(r.entityId);
    for (const dl of c.dataLimits) {
      ids.push(dl.limitId, dl.usedId, dl.percentId, dl.renewalId, dl.reachedId);
    }
    return ids.filter(Boolean);
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "Cellular & Data";
    if (!data) {
      return this._renderNoDevice(title, "mdi:signal-5g");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:signal-5g");
    }

    const c = data.cellular;
    const operator = stateVal(this._hass, c.operator, "No Carrier");
    const netType = stateVal(this._hass, c.networkType, "");
    const band = stateVal(this._hass, c.band, "");
    const reg = stateVal(this._hass, c.registration, "");
    const quality = stateNum(this._hass, c.signalQuality, null);
    const dataConnected = stateVal(this._hass, c.mobileDataConnected, null);
    const dlSpeed = stateNum(this._hass, c.downloadSpeed, null);
    const ulSpeed = stateNum(this._hass, c.uploadSpeed, null);

    const qualTone = rfMetricTone("quality", quality) || "muted";
    const qualBars =
      quality === null ? 0 : quality >= 80 ? 5 : quality >= 60 ? 4 : quality >= 40 ? 3 : quality >= 20 ? 2 : quality > 0 ? 1 : 0;

    const rebootConfirm = this._confirmKey === "reboot_modem";
    const dataTone = dataConnected === "on" ? "ok" : dataConnected === "off" ? "err" : "muted";
    const dataLabel = dataConnected === "on" ? "Connected" : dataConnected === "off" ? "Disconnected" : "";

    // Header
    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:signal-5g"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        <div class="rutos-header-actions">
          ${
            !rebootConfirm && dataLabel
              ? `<span class="pill ${dataTone} clickable" data-more-info="${escapeHtml(c.mobileDataConnected)}">
                  <span class="dot"></span>${dataLabel}
                </span>`
              : ""
          }
          ${
            this._config.show_reboot_modem !== false && c.rebootModemBtn
              ? `<button class="btn sm ${rebootConfirm ? "confirming" : "err-soft"}" id="btn-reboot-modem" title="Reboot cellular modem">
                  <ha-icon icon="mdi:antenna"></ha-icon>${rebootConfirm ? " Reboot?" : ""}
                </button>`
              : ""
          }
        </div>
      </div>
    `;

    // Operator & Signal Banner (with Active SIM sensor pill & Modem Temp inline)
    const caList = stateAttr(this._hass, c.band, "carrier_aggregation", null);
    const caBadge =
      Array.isArray(caList) && caList.length > 1
        ? `<span class="pill sm clickable" data-more-info="${escapeHtml(c.band || "")}" title="Carrier Aggregation (${caList.length} combined LTE/5G bands)">${caList.length}x CA</span>`
        : "";
    const activeSimName = stateVal(this._hass, c.activeSimSensor, "");
    const activeSimApn = stateAttr(this._hass, c.activeSimSensor, "apn", "");
    const activeSimPill =
      c.activeSimSensor && activeSimName
        ? `<span class="pill sm clickable" data-more-info="${escapeHtml(c.activeSimSensor)}" title="${escapeHtml(
            activeSimApn ? `Active SIM (APN: ${activeSimApn})` : "Active SIM"
          )}"><ha-icon icon="mdi:sim"></ha-icon>${escapeHtml(activeSimName)}</span>`
        : "";
    const modemTemp = stateNum(this._hass, c.modemTemp, null);

    const bannerHtml = `
      <div class="cell-banner">
        <div class="cell-op-wrap">
          <span class="clickable" data-more-info="${escapeHtml(c.signalQuality || "")}" title="Signal Quality">
            ${renderSignalBars(qualBars, 5, qualTone)}
          </span>
          <div style="min-width:0;">
            <div class="cell-op-name" style="display:flex;align-items:center;gap:5px;flex-wrap:wrap;">
              <span class="clickable" data-more-info="${escapeHtml(c.operator || "")}">${escapeHtml(operator)}</span>
              ${
                netType
                  ? `<span class="pill sm clickable" data-more-info="${escapeHtml(c.networkType || "")}">${escapeHtml(netType)}</span>`
                  : ""
              }
              ${caBadge}
              ${activeSimPill}
            </div>
            <div class="cell-op-meta">
              ${quality !== null ? `<strong class="clickable" data-more-info="${escapeHtml(c.signalQuality)}" style="color:var(--primary-text-color)">${quality.toFixed(0)}%</strong>` : ""}
              ${band ? `<span class="clickable" data-more-info="${escapeHtml(c.band)}">${escapeHtml(band)}</span>` : ""}
              ${reg ? `<span>· <span class="clickable" data-more-info="${escapeHtml(c.registration || "")}">${escapeHtml(reg)}</span></span>` : ""}
              ${
                modemTemp !== null
                  ? `<span>· <span class="clickable" data-more-info="${escapeHtml(c.modemTemp)}" title="Modem temperature">${modemTemp.toFixed(0)}°C</span></span>`
                  : ""
              }
            </div>
          </div>
        </div>
        ${
          dlSpeed !== null || ulSpeed !== null
            ? `<div class="cell-speed-col">
                ${
                  dlSpeed !== null
                    ? `<span class="clickable" data-more-info="${escapeHtml(c.downloadSpeed)}"><ha-icon icon="mdi:arrow-down"></ha-icon>${escapeHtml(formatSpeed(dlSpeed))}</span>`
                    : ""
                }
                ${
                  ulSpeed !== null
                    ? `<span class="clickable" data-more-info="${escapeHtml(c.uploadSpeed)}"><ha-icon icon="mdi:arrow-up"></ha-icon>${escapeHtml(formatSpeed(ulSpeed))}</span>`
                    : ""
                }
              </div>`
            : ""
        }
      </div>
    `;

    // RF Telemetry Chips (4-column single row: RSRP, RSRQ, RSSI, SINR)
    let rfHtml = "";
    if (this._config.show_rf_metrics !== false) {
      const rfSpecs = [
        { key: "rsrp", label: "RSRP", eid: c.rsrp, unit: "dBm" },
        { key: "rsrq", label: "RSRQ", eid: c.rsrq, unit: "dB" },
        { key: "rssi", label: "RSSI", eid: c.rssi, unit: "dBm" },
        { key: "sinr", label: "SINR", eid: c.sinr, unit: "dB" },
      ].filter((s) => Boolean(s.eid));

      if (rfSpecs.length) {
        rfHtml = `
          <div class="chip-grid" style="grid-template-columns:repeat(${rfSpecs.length},minmax(0,1fr));gap:5px;">
            ${rfSpecs
              .map((s) => {
                const v = stateNum(this._hass, s.eid, null);
                const tone = rfMetricTone(s.key, v);
                const valStr = v !== null ? (Math.abs(v) >= 100 ? v.toFixed(0) : v.toFixed(1)) : "—";
                return `
                  <div class="chip clickable" style="padding:6px;" data-more-info="${escapeHtml(s.eid)}">
                    <span class="chip-label">${tone ? `<span class="dot ${tone}" style="width:6px;height:6px;"></span>` : ""}${s.label}</span>
                    <span class="chip-value">${escapeHtml(valStr)}${v !== null ? `<span class="chip-unit">${escapeHtml(s.unit)}</span>` : ""}</span>
                  </div>
                `;
              })
              .join("")}
          </div>
        `;
      }
    }

    // SIM & eSIM Selectors
    let simHtml = "";
    if (
      this._config.show_sim_controls !== false &&
      (c.activeSimSelect || c.primarySimSelect || c.esimProfileSelect)
    ) {
      const renderSelectField = (label, eid, full = false) => {
        if (!eid) return "";
        const cur = stateVal(this._hass, eid, "");
        const opts = stateAttr(this._hass, eid, "options", []);
        const isPlaceholder =
          opts.length === 1 && /switch to esim|no esim/i.test(String(opts[0]));
        return `
          <div class="sim-field ${full ? "full" : ""}">
            <label>${escapeHtml(label)}</label>
            <select class="select" data-select-entity="${escapeHtml(eid)}" ${isPlaceholder ? "disabled" : ""}>
              ${(Array.isArray(opts) ? opts : [cur])
                .map(
                  (o) =>
                    `<option value="${escapeHtml(o)}" ${o === cur ? "selected" : ""}>${escapeHtml(o)}</option>`
                )
                .join("")}
            </select>
          </div>
        `;
      };

      simHtml = `
        <div class="sim-grid">
          ${renderSelectField("Active SIM", c.activeSimSelect)}
          ${renderSelectField("Primary (Boot) SIM", c.primarySimSelect)}
          ${renderSelectField("eSIM Profile", c.esimProfileSelect, true)}
        </div>
      `;
    }

    // Data Roaming switches (inverted from integration's deny_roaming: ON = roaming allowed)
    let roamHtml = "";
    if (this._config.show_roaming_switches !== false && c.denyRoaming.length) {
      roamHtml = `
        <div class="rutos-section-label"><span>Data Roaming</span></div>
        <div class="roam-list">
          ${c.denyRoaming
            .map((sw) => {
              const denyOn = stateVal(this._hass, sw.entityId, "off") === "on";
              const allowed = !denyOn;
              return `
                <div class="roam-row ${allowed ? "" : "off"}">
                  <span class="roam-label">
                    <ha-icon icon="${allowed ? "mdi:earth" : "mdi:earth-off"}"></ha-icon>
                    <span>${escapeHtml(sw.label)}</span>
                  </span>
                  <button
                    class="switch ${allowed ? "on" : ""}"
                    data-roam-sw="${escapeHtml(sw.entityId)}"
                    data-roam-allowed="${allowed ? "1" : "0"}"
                    role="switch"
                    aria-checked="${allowed}"
                    title="${allowed ? "Disable" : "Enable"} data roaming on ${escapeHtml(sw.label)}"
                  ></button>
                </div>
              `;
            })
            .join("")}
        </div>
      `;
    }

    // Data Usage summary
    let usageHtml = "";
    if (this._config.show_usage !== false) {
      const periods = [
        { label: "Today", eid: c.usage.today },
        { label: "Yesterday", eid: c.usage.yesterday },
        { label: "This Month", eid: c.usage.month },
        { label: "Last Month", eid: c.usage.lastMonth },
      ].filter((p) => Boolean(p.eid));

      if (periods.length) {
        usageHtml = `
          <div class="rutos-section-label" data-nav-section="usage"><span>Cellular Data Usage</span></div>
          <div class="chip-grid">
            ${periods
              .map(
                (p) => `
                <div class="chip clickable" data-more-info="${escapeHtml(p.eid)}">
                  <span class="chip-label">${p.label}</span>
                  <span class="chip-value">${escapeHtml(formatDataEntity(this._hass, p.eid))}</span>
                </div>
              `
              )
              .join("")}
          </div>
        `;
      }
    }

    // Data Limits with progress bars
    let limitsHtml = "";
    if (this._config.show_data_limits !== false && c.dataLimits.length) {
      limitsHtml = `
        <div class="rutos-section-label" data-nav-section="limits"><span>SIM Data Limits</span></div>
        <div class="limit-list">
          ${c.dataLimits
            .map((dl) => {
              const used = stateNum(this._hass, dl.usedId, null);
              const limit = stateNum(this._hass, dl.limitId, null);
              const pctRaw = stateNum(this._hass, dl.percentId, null);
              const pct =
                pctRaw !== null
                  ? pctRaw
                  : used !== null && limit && limit > 0
                  ? (used / limit) * 100
                  : 0;
              const clamped = Math.max(0, Math.min(100, pct));
              const reached = stateVal(this._hass, dl.reachedId, "off") === "on" || pct >= 100;
              const renewal = stateVal(this._hass, dl.renewalId, null);
              const remMib = stateAttr(this._hass, dl.percentId, "remaining_mib", null);
              const tone = reached ? "err" : usageBarTone(pct);
              const confirmKey = `reset_${dl.slug}`;
              const isConfirm = this._confirmKey === confirmKey;

              return `
                <div class="limit-card ${reached ? "reached" : ""}">
                  <div class="limit-top">
                    <div class="limit-name clickable" data-more-info="${escapeHtml(dl.percentId || dl.usedId || "")}">
                      <span>${escapeHtml(dl.label)}</span>
                      ${reached ? `<span class="pill sm err"><span class="dot"></span>Reached</span>` : ""}
                    </div>
                    <div class="limit-nums">
                      <span class="clickable" data-more-info="${escapeHtml(dl.usedId || "")}">${escapeHtml(formatMib(used))}</span> / <span class="clickable" data-more-info="${escapeHtml(dl.limitId || "")}">${escapeHtml(formatMib(limit))}</span>
                      <span class="clickable" data-more-info="${escapeHtml(dl.percentId || "")}" style="color:var(--rutos-muted);font-weight:500;">(${pct.toFixed(1)}%)</span>
                    </div>
                  </div>
                  <div class="bar-track">
                    <div class="bar-fill ${tone}" style="width:${clamped.toFixed(1)}%;${clamped > 0 ? "min-width:3px;" : ""}"></div>
                  </div>
                  <div class="limit-foot">
                    <span>
                      ${remMib != null ? `${escapeHtml(formatMib(remMib))} left` : ""}
                      ${remMib != null && renewal ? " · " : ""}
                      ${renewal ? `<span class="clickable" data-more-info="${escapeHtml(dl.renewalId || "")}">Renews ${escapeHtml(formatRenewalDate(renewal))}</span>` : ""}
                    </span>
                    ${
                      dl.resetBtnId
                        ? `<button class="btn sm ${isConfirm ? "confirming" : ""}" data-reset-limit="${escapeHtml(
                            dl.resetBtnId
                          )}" data-reset-key="${escapeHtml(confirmKey)}" title="Reset data limit counter">
                            <ha-icon icon="mdi:database-refresh-outline"></ha-icon> ${isConfirm ? "Confirm?" : "Reset"}
                          </button>`
                        : ""
                    }
                  </div>
                </div>
              `;
            })
            .join("")}
        </div>
      `;
    }

    return `${headerHtml}${bannerHtml}${rfHtml}${simHtml}${roamHtml}${usageHtml}${limitsHtml}`;
  }

  _bindEvents() {
    const data = this._resolve();
    if (!data) return;
    const c = data.cellular;

    this.shadowRoot.getElementById("btn-reboot-modem")?.addEventListener("click", () => {
      if (!c.rebootModemBtn) return;
      this._handleConfirm("reboot_modem", () => {
        this._runAction(
          "reboot_modem",
          () => this._callService("button", "press", { entity_id: c.rebootModemBtn }),
          "Cellular modem rebooting…"
        );
      });
    });

    this.shadowRoot.querySelectorAll("[data-select-entity]").forEach((sel) => {
      sel.addEventListener("change", (e) => {
        const eid = sel.dataset.selectEntity;
        const opt = e.target.value;
        if (!eid || !opt) return;
        this._runAction(
          `sel_${eid}`,
          () => this._callService("select", "select_option", { entity_id: eid, option: opt }),
          `Selected ${opt}`
        );
      });
    });

    this.shadowRoot.querySelectorAll("[data-roam-sw]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const eid = btn.dataset.roamSw;
        if (!eid) return;
        // Underlying entity is deny_roaming: turning Data Roaming OFF sets deny_roaming ON, and vice versa
        const currentlyAllowed = btn.dataset.roamAllowed === "1";
        const svc = currentlyAllowed ? "turn_on" : "turn_off";
        this._runAction(`sw_${eid}`, () => this._callService("switch", svc, { entity_id: eid }));
      });
    });

    this.shadowRoot.querySelectorAll("[data-reset-limit]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const eid = btn.dataset.resetLimit;
        const key = btn.dataset.resetKey;
        if (!eid) return;
        this._handleConfirm(key, () => {
          this._runAction(
            key,
            () => this._callService("button", "press", { entity_id: eid }),
            "Data limit counter reset"
          );
        });
      });
    });
  }
}

  // ===== clients-vpn-card.js =====
/**
 * custom:rutos-clients-card (and legacy alias custom:rutos-clients-vpn-card)
 * Local Wi-Fi Access Point rows with standard switches & live client counts,
 * plus collapsible Connected Devices summary & per-AP / Wired filterable list.
 */
const NETWORK_STYLES = `
  .ap-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .ap-row {
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
  }

  .ap-ico {
    color: var(--rutos-muted);
    --mdc-icon-size: 16px;
    display: inline-flex;
    flex-shrink: 0;
    transition: opacity 0.15s ease;
  }

  .ap-ico.off {
    opacity: 0.42;
  }

  .ap-info {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1 1 auto;
    gap: 1px;
  }

  .ap-name {
    font-size: 12.5px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .ap-sub {
    font-size: 11px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
  }

  .ap-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }

  .clients-toggle {
    width: 100%;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 8px 10px;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    color: var(--primary-text-color);
    font-size: 12.5px;
    font-family: inherit;
    cursor: pointer;
    transition: background 0.15s ease;
    --mdc-icon-size: 16px;
  }

  .clients-toggle:hover {
    background: var(--rutos-surface-hover);
  }

  .clients-sum {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    flex-wrap: wrap;
    font-variant-numeric: tabular-nums;
  }

  .clients-sum strong {
    font-weight: 600;
  }

  .clients-sum .muted {
    font-size: 11.5px;
    color: var(--rutos-muted);
  }

  .clients-drawer {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .filter-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  .filter-tab {
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    color: var(--rutos-muted);
    font-size: 11px;
    font-weight: 500;
    padding: 3px 8px;
    border-radius: 999px;
    cursor: pointer;
    font-family: inherit;
    font-variant-numeric: tabular-nums;
    transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
  }

  .filter-tab:hover {
    background: var(--rutos-surface-hover);
    color: var(--primary-text-color);
  }

  .filter-tab.active {
    background: var(--rutos-accent);
    color: #fff;
    border-color: transparent;
    font-weight: 600;
  }

  .client-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
    max-height: 280px;
    overflow-y: auto;
    padding-right: 2px;
  }

  .client-row {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    font-size: 12px;
  }

  .client-ico {
    width: 26px;
    height: 26px;
    border-radius: 7px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    background: var(--rutos-surface-strong);
    color: var(--rutos-muted);
    --mdc-icon-size: 16px;
  }

  .client-ico.wifi.warn { color: var(--rutos-warn); }
  .client-ico.wifi.err { color: var(--rutos-err); }

  .client-main {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  .client-host {
    font-weight: 600;
    font-size: 12.5px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .client-ip {
    font-size: 11px;
    color: var(--rutos-muted);
  }

  .client-link {
    font-size: 11px;
    color: var(--rutos-muted);
    text-align: right;
    white-space: nowrap;
    flex-shrink: 0;
    font-variant-numeric: tabular-nums;
  }
`;

class RutosClientsCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_aps: true,
      show_clients: true,
      clients_expanded: false,
      max_clients: 12,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "Wi-Fi & Clients", clients_expanded: false, max_clients: 12 };
  }

  constructor() {
    super();
    this._clientFilter = "all"; // "all" | "wired" | "wifi" | "ap:<ssid>"
    this._showAllClients = false;
    this._clientsExpanded = null;
  }

  get extraStyles() {
    return NETWORK_STYLES;
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 3 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "clientsVpn");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "clientsVpn");
    if (!dev) return [];
    const n = extractDeviceEntities(hass, dev).network;
    const ids = [n.clientsCount];
    for (const ap of n.aps) ids.push(ap.switchId, ap.clientsId);
    return ids.filter(Boolean);
  }

  _buildFilterPills(clients, aps, wifiCount, wiredCount) {
    const pills = [{ key: "all", label: `All (${clients.length})` }];
    if (wiredCount > 0) {
      pills.push({ key: "wired", label: `Wired (${wiredCount})` });
    }

    // Collect distinct AP SSIDs from configured APs + connected Wi-Fi clients
    const apSsids = [];
    const seen = new Set();
    for (const ap of aps) {
      if (ap.ssid && !seen.has(ap.ssid)) {
        seen.add(ap.ssid);
        apSsids.push(ap.ssid);
      }
    }
    for (const cl of clients) {
      if (cl.connection === "wifi" && cl.ssid && !seen.has(cl.ssid)) {
        seen.add(cl.ssid);
        apSsids.push(cl.ssid);
      }
    }

    if (apSsids.length > 0) {
      for (const ssid of apSsids) {
        const cnt = clients.filter((c) => c.connection === "wifi" && c.ssid === ssid).length;
        pills.push({ key: `ap:${ssid}`, label: `${ssid} (${cnt})` });
      }
    } else if (wifiCount > 0) {
      pills.push({ key: "wifi", label: `Wi-Fi (${wifiCount})` });
    }
    return pills;
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "Wi-Fi & Clients";
    if (!data) {
      return this._renderNoDevice(title, "mdi:access-point-network");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:access-point-network");
    }

    const n = data.network;
    const clients = stateAttr(this._hass, n.clientsCount, "clients", []) || [];
    const wifiCount = stateAttr(this._hass, n.clientsCount, "wifi_count", 0) || 0;
    const wiredCount = stateAttr(this._hass, n.clientsCount, "wired_count", 0) || 0;
    const totalCount = stateNum(this._hass, n.clientsCount, clients.length);

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:access-point-network"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        <div class="rutos-header-actions">
          ${
            n.clientsCount
              ? `<span class="pill muted clickable" data-more-info="${escapeHtml(n.clientsCount)}">
                  <ha-icon icon="mdi:devices"></ha-icon> ${totalCount}
                </span>`
              : ""
          }
        </div>
      </div>
    `;

    // Wi-Fi Access Points (uniform grey rows with standard switches & clickable client counts)
    let apsHtml = "";
    if (this._config.show_aps !== false && n.aps.length) {
      apsHtml = `
        <div class="rutos-section-label"><span>Wi-Fi Access Points</span></div>
        <div class="ap-list">
          ${n.aps
            .map((ap) => {
              const on = ap.switchId ? stateVal(this._hass, ap.switchId, "off") === "on" : false;
              const cnt = ap.clientsId ? stateNum(this._hass, ap.clientsId, 0) : null;
              const cntLabel = cnt !== null ? `${cnt} ${cnt === 1 ? "client" : "clients"}` : "";
              const subParts = [ap.band || "Wi-Fi", cntLabel].filter(Boolean).join(" · ");
              return `
                <div class="ap-row">
                  <span class="ap-ico ${on ? "" : "off"}"><ha-icon icon="${on ? "mdi:wifi" : "mdi:wifi-off"}"></ha-icon></span>
                  <div class="ap-info clickable" data-more-info="${escapeHtml(ap.clientsId || ap.switchId || "")}">
                    <span class="ap-name">${escapeHtml(ap.ssid)}</span>
                    <span class="ap-sub">${escapeHtml(subParts)}</span>
                  </div>
                  <div class="ap-right">
                    ${
                      ap.switchId
                        ? `<button
                            class="switch ${on ? "on" : ""}"
                            data-toggle-ap="${escapeHtml(ap.switchId)}"
                            role="switch"
                            aria-checked="${on}"
                            title="Toggle ${escapeHtml(ap.ssid)}"
                          ></button>`
                        : ""
                    }
                  </div>
                </div>
              `;
            })
            .join("")}
        </div>
      `;
    }

    // Collapsible Connected Devices with per-AP & Wired filtering
    let clientsHtml = "";
    if (this._config.show_clients !== false && n.clientsCount) {
      const isExpanded =
        this._clientsExpanded !== null
          ? this._clientsExpanded
          : Boolean(this._config.clients_expanded);

      let drawerHtml = "";
      if (isExpanded) {
        const filterPills = this._buildFilterPills(clients, n.aps, wifiCount, wiredCount);
        const validKeys = new Set(filterPills.map((p) => p.key));
        if (!validKeys.has(this._clientFilter)) this._clientFilter = "all";

        const filtered = clients.filter((c) => {
          if (this._clientFilter === "all") return true;
          if (this._clientFilter === "wired") return c.connection !== "wifi";
          if (this._clientFilter === "wifi") return c.connection === "wifi";
          if (this._clientFilter.startsWith("ap:")) {
            const targetSsid = this._clientFilter.slice(3);
            return c.connection === "wifi" && c.ssid === targetSsid;
          }
          return true;
        });

        const maxC = Number(this._config.max_clients ?? 12);
        const visible =
          !this._showAllClients && maxC > 0 && filtered.length > maxC
            ? filtered.slice(0, maxC)
            : filtered;

        const tabsHtml =
          filterPills.length > 1
            ? `
              <div class="filter-tabs">
                ${filterPills
                  .map(
                    (p) =>
                      `<button class="filter-tab ${this._clientFilter === p.key ? "active" : ""}" data-filter="${escapeHtml(p.key)}">${escapeHtml(p.label)}</button>`
                  )
                  .join("")}
              </div>
            `
            : "";

        const listBody = visible.length
          ? visible
              .map((cl) => {
                const isWifi = cl.connection === "wifi";
                const host =
                  cl.hostname && cl.hostname !== "unknown" && cl.hostname !== "*"
                    ? cl.hostname
                    : cl.mac || "Unknown device";
                const sig = isWifi ? wifiSignalLevel(cl.signal) : null;
                const linkText = isWifi
                  ? [cl.ssid, cl.band, cl.signal != null ? `${cl.signal} dBm` : null]
                      .filter(Boolean)
                      .join(" · ")
                  : "Wired LAN";

                return `
                  <div class="client-row" title="${escapeHtml(cl.mac || "")}">
                    <div class="client-ico ${isWifi ? `wifi ${sig.tone}` : "wired"}">
                      <ha-icon icon="${isWifi ? "mdi:wifi" : "mdi:ethernet"}"></ha-icon>
                    </div>
                    <div class="client-main">
                      <span class="client-host">${escapeHtml(host)}</span>
                      <span class="client-ip mono">${escapeHtml(cl.ip || cl.mac || "—")}</span>
                    </div>
                    <div class="client-link">${escapeHtml(linkText)}</div>
                  </div>
                `;
              })
              .join("")
          : `<div class="empty-state">No devices match this filter.</div>`;

        const moreBtn =
          maxC > 0 && filtered.length > maxC
            ? `<button class="btn sm" id="btn-more-clients" style="align-self:center;margin-top:2px;">
                ${this._showAllClients ? "Show fewer" : `Show all ${filtered.length} devices`}
              </button>`
            : "";

        drawerHtml = `
          <div class="clients-drawer">
            ${tabsHtml}
            <div class="client-list" data-scroll-key="clients-list">${listBody}</div>
            ${moreBtn}
          </div>
        `;
      }

      clientsHtml = `
        <div class="rutos-section-label" data-nav-section="clients"><span>Connected Devices</span></div>
        <button class="clients-toggle" id="btn-toggle-clients" type="button">
          <span class="clients-sum">
            <ha-icon icon="mdi:devices" style="color:var(--rutos-muted);"></ha-icon>
            <strong>${totalCount} ${totalCount === 1 ? "device" : "devices"}</strong>
            <span class="muted">· ${wifiCount} Wi-Fi · ${wiredCount} Wired</span>
          </span>
          <ha-icon icon="${isExpanded ? "mdi:chevron-up" : "mdi:chevron-down"}" style="color:var(--rutos-muted);"></ha-icon>
        </button>
        ${drawerHtml}
      `;
    }

    return `${headerHtml}${apsHtml}${clientsHtml}`;
  }

  _bindEvents() {
    this.shadowRoot.querySelectorAll("[data-toggle-ap]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const eid = btn.dataset.toggleAp;
        if (!eid) return;
        this._runAction(`ap_${eid}`, () => this._callService("switch", "toggle", { entity_id: eid }));
      });
    });

    this.shadowRoot.getElementById("btn-toggle-clients")?.addEventListener("click", () => {
      const currentlyOpen =
        this._clientsExpanded !== null
          ? this._clientsExpanded
          : Boolean(this._config.clients_expanded);
      this._clientsExpanded = !currentlyOpen;
      this._requestRender();
    });

    this.shadowRoot.querySelectorAll("[data-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._clientFilter = btn.dataset.filter;
        this._showAllClients = false;
        this._requestRender();
      });
    });

    this.shadowRoot.getElementById("btn-more-clients")?.addEventListener("click", () => {
      this._showAllClients = !this._showAllClients;
      this._requestRender();
    });
  }
}

/** Backward-compatible alias so existing dashboards referencing rutos-clients-vpn-card keep working */
class RutosClientsVpnCard extends RutosClientsCard {}

  // ===== vpn-card.js =====
/**
 * custom:rutos-vpn-card
 * Dedicated standalone VPN Tunnels card supporting WireGuard, OpenVPN, Tailscale,
 * IPsec, SSTP, and ZeroTier with status, traffic/IP/handshake telemetry, Reconnect, and toggle.
 */
const VPN_STYLES = `
  .vpn-list {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .vpn-card {
    padding: 8px 10px;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .vpn-top {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .vpn-name {
    font-size: 13px;
    font-weight: 600;
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .vpn-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 11px;
    color: var(--rutos-muted);
    padding-top: 5px;
    border-top: 1px solid var(--rutos-border);
  }
`;

class RutosVpnCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_details: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "VPN Tunnels", show_details: true };
  }

  get extraStyles() {
    return VPN_STYLES;
  }

  getCardSize() {
    return 3;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 2 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "vpn");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "vpn");
    if (!dev) return [];
    const vpns = extractDeviceEntities(hass, dev).network.vpns || [];
    const ids = [];
    for (const v of vpns) ids.push(v.switchId, v.statusId);
    return ids.filter(Boolean);
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "VPN Tunnels";
    if (!data) {
      return this._renderNoDevice(title, "mdi:vpn");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:vpn");
    }

    const vpns = data.network.vpns || [];
    const upCount = vpns.filter((v) => {
      const st = stateVal(this._hass, v.statusId, "down").toLowerCase();
      return st === "up" || st === "connected" || st === "running";
    }).length;

    const headerPillTone = upCount > 0 ? "ok" : "muted";
    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:vpn"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        ${
          vpns.length
            ? `<div class="rutos-header-actions">
                <span class="pill ${headerPillTone}">
                  <span class="dot"></span>${upCount} / ${vpns.length} up
                </span>
              </div>`
            : ""
        }
      </div>
    `;

    if (!vpns.length) {
      return `${headerHtml}<div class="empty-state">No configured VPN tunnels found on ${escapeHtml(data.device.name)}.</div>`;
    }

    const rowsHtml = vpns
      .map((v) => {
        const swOn = v.switchId ? stateVal(this._hass, v.switchId, "off") === "on" : false;
        const rawSt = stateVal(this._hass, v.statusId, null);
        const st = rawSt || (swOn ? "unknown" : "down");
        const stLow = st.toLowerCase();
        const isUp = stLow === "up" || stLow === "connected" || stLow === "running";
        const tone = isUp ? "ok" : stLow === "connecting" ? "warn" : "muted";

        const ip = stateAttr(this._hass, v.statusId, "ip_address", null);
        const rx = stateAttr(this._hass, v.statusId, "rx_mb", null);
        const tx = stateAttr(this._hass, v.statusId, "tx_mb", null);
        const hs = stateAttr(this._hass, v.statusId, "latest_handshake", null);
        const hasMeta =
          this._config.show_details !== false &&
          (swOn || isUp) &&
          (ip || rx != null || tx != null || hs);

        return `
          <div class="vpn-card">
            <div class="vpn-top">
              <div class="vpn-name">
                <ha-icon icon="mdi:vpn" style="--mdc-icon-size:17px;color:var(--rutos-muted);"></ha-icon>
                <span class="clickable" data-more-info="${escapeHtml(v.statusId || v.switchId || "")}">${escapeHtml(v.label)}</span>
                <span class="pill sm ${tone} clickable" data-more-info="${escapeHtml(v.statusId || v.switchId || "")}">
                  <span class="dot"></span>${escapeHtml(st)}
                </span>
              </div>
              ${
                v.reconnectId
                  ? `<button class="btn sm muted-soft" data-vpn-reconn="${escapeHtml(v.reconnectId)}" title="Reconnect ${escapeHtml(v.label)}">
                      <ha-icon icon="mdi:refresh"></ha-icon>
                    </button>`
                  : ""
              }
              ${
                v.switchId
                  ? `<button class="switch ${swOn ? "on" : ""}" data-toggle-vpn="${escapeHtml(v.switchId)}" role="switch" aria-checked="${swOn}"></button>`
                  : ""
              }
            </div>
            ${
              hasMeta
                ? `<div class="vpn-meta mono clickable" data-more-info="${escapeHtml(v.statusId || "")}">
                    ${ip ? `<span>IP: ${escapeHtml(ip)}</span>` : ""}
                    ${rx != null ? `<span>↓ ${rx} MB</span>` : ""}
                    ${tx != null ? `<span>↑ ${tx} MB</span>` : ""}
                    ${hs ? `<span>Handshake: ${escapeHtml(hs)}</span>` : ""}
                  </div>`
                : ""
            }
          </div>
        `;
      })
      .join("");

    return `${headerHtml}<div class="vpn-list">${rowsHtml}</div>`;
  }

  _bindEvents() {
    this.shadowRoot.querySelectorAll("[data-toggle-vpn]").forEach((sw) => {
      sw.addEventListener("click", () => {
        const eid = sw.dataset.toggleVpn;
        if (!eid) return;
        this._runAction(`vpn_${eid}`, () => this._callService("switch", "toggle", { entity_id: eid }));
      });
    });

    this.shadowRoot.querySelectorAll("[data-vpn-reconn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const eid = btn.dataset.vpnReconn;
        if (!eid) return;
        this._runAction(
          `reconn_${eid}`,
          () => this._callService("button", "press", { entity_id: eid }),
          "Reconnecting VPN tunnel…"
        );
      });
    });
  }
}

  // ===== firewall-card.js =====
/**
 * custom:rutos-firewall-card
 * Dedicated Firewall control card for Teltonika RutOS Manager:
 * manages Port Forwarding rules and Traffic Rules with protocol/port/destination metadata.
 */
const FIREWALL_STYLES = `
  .fw-list {
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .fw-row {
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
  }

  .fw-ico {
    color: var(--rutos-muted);
    --mdc-icon-size: 16px;
    display: inline-flex;
    flex-shrink: 0;
    transition: opacity 0.15s ease;
  }

  .fw-ico.off {
    opacity: 0.42;
  }

  .fw-info {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1 1 auto;
    gap: 2px;
  }

  .fw-name {
    font-size: 12.5px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .fw-meta {
    font-size: 11px;
    color: var(--rutos-muted);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
`;

class RutosFirewallCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_port_forwards: true,
      show_traffic_rules: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "Firewall", show_port_forwards: true, show_traffic_rules: true };
  }

  get extraStyles() {
    return FIREWALL_STYLES;
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 2 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "firewall");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "firewall");
    if (!dev) return [];
    const fw = extractDeviceEntities(hass, dev).firewall;
    return [
      ...fw.portForwards.map((r) => r.entityId),
      ...fw.trafficRules.map((r) => r.entityId),
    ].filter(Boolean);
  }

  _formatPortForwardMeta(eid) {
    const proto = stateAttr(this._hass, eid, "proto", "");
    const srcPort = stateAttr(this._hass, eid, "src_dport", "");
    const destIp = stateAttr(this._hass, eid, "dest_ip", "");
    const destPort = stateAttr(this._hass, eid, "dest_port", "");
    const pStr = Array.isArray(proto) ? proto.join("/") : String(proto || "").toUpperCase();
    const lhs = [pStr, srcPort ? `:${srcPort}` : ""].filter(Boolean).join(" ");
    const rhs = destIp ? `${destIp}${destPort ? `:${destPort}` : ""}` : destPort ? `:${destPort}` : "";
    if (lhs && rhs) return `${lhs} → ${rhs}`;
    return lhs || rhs || "";
  }

  _formatTrafficRuleMeta(eid) {
    const src = stateAttr(this._hass, eid, "src", "");
    const dest = stateAttr(this._hass, eid, "dest", "");
    const proto = stateAttr(this._hass, eid, "proto", "");
    const port = stateAttr(this._hass, eid, "dest_port", "");
    const target = stateAttr(this._hass, eid, "target", "");
    const parts = [];
    if (src || dest) parts.push(`${src || "any"} → ${dest || "device"}`);
    const pStr = Array.isArray(proto) ? proto.join("/") : String(proto || "").toUpperCase();
    if (pStr || port) parts.push([pStr, port ? `:${port}` : ""].filter(Boolean).join(" "));
    if (target) parts.push(String(target).toUpperCase());
    return parts.join(" · ");
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "Firewall";
    if (!data) {
      return this._renderNoDevice(title, "mdi:shield-lock-outline");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:shield-lock-outline");
    }

    const fw = data.firewall;
    const pfs = this._config.show_port_forwards !== false ? fw.portForwards : [];
    const rules = this._config.show_traffic_rules !== false ? fw.trafficRules : [];
    const all = [...pfs, ...rules];
    const activeCount = all.filter((r) => stateVal(this._hass, r.entityId, "off") === "on").length;

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:shield-lock-outline"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        ${
          all.length
            ? `<div class="rutos-header-actions">
                <span class="pill ${activeCount > 0 ? "ok" : "muted"}">
                  <span class="dot"></span>${activeCount} / ${all.length} on
                </span>
              </div>`
            : ""
        }
      </div>
    `;

    if (!all.length) {
      return `${headerHtml}<div class="empty-state">No enabled Firewall rules or Port Forwards found on ${escapeHtml(data.device.name)}.</div>`;
    }

    const renderGroup = (label, items, icon, metaFn) => {
      if (!items.length) return "";
      return `
        <div class="rutos-section-label"><span>${label} (${items.length})</span></div>
        <div class="fw-list">
          ${items
            .map((r) => {
              const on = stateVal(this._hass, r.entityId, "off") === "on";
              const meta = metaFn(r.entityId);
              return `
                <div class="fw-row">
                  <span class="fw-ico ${on ? "" : "off"}"><ha-icon icon="${icon}"></ha-icon></span>
                  <div class="fw-info clickable" data-more-info="${escapeHtml(r.entityId)}">
                    <span class="fw-name">${escapeHtml(r.label)}</span>
                    ${meta ? `<span class="fw-meta mono">${escapeHtml(meta)}</span>` : ""}
                  </div>
                  <button
                    class="switch ${on ? "on" : ""}"
                    data-toggle-fw="${escapeHtml(r.entityId)}"
                    role="switch"
                    aria-checked="${on}"
                    title="Toggle ${escapeHtml(r.label)}"
                  ></button>
                </div>
              `;
            })
            .join("")}
        </div>
      `;
    };

    const pfHtml = renderGroup("Port Forwards", pfs, "mdi:lan-connect", (eid) =>
      this._formatPortForwardMeta(eid)
    );
    const trHtml = renderGroup("Traffic Rules", rules, "mdi:shield-lock-outline", (eid) =>
      this._formatTrafficRuleMeta(eid)
    );

    return `${headerHtml}${pfHtml}${trHtml}`;
  }

  _bindEvents() {
    this.shadowRoot.querySelectorAll("[data-toggle-fw]").forEach((sw) => {
      sw.addEventListener("click", () => {
        const eid = sw.dataset.toggleFw;
        if (!eid) return;
        this._runAction(`fw_${eid}`, () => this._callService("switch", "toggle", { entity_id: eid }));
      });
    });
  }
}

  // ===== sms-card.js =====
/**
 * custom:rutos-sms-card
 * Chat-style SMS Inbox with per-message Delete, Delete All, and collapsible Quick Send form.
 */
const SMS_STYLES = `
  .compose-box {
    padding: 10px;
    border-radius: var(--rutos-radius);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    display: flex;
    flex-direction: column;
    gap: 7px;
  }

  .compose-box .input,
  .compose-box .textarea,
  .compose-box .select {
    background: var(--card-background-color, var(--ha-card-background, transparent));
  }

  .compose-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .char-count {
    font-size: 11px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
  }

  .sms-list {
    display: flex;
    flex-direction: column;
    gap: 7px;
    max-height: 360px;
    overflow-y: auto;
    padding-right: 2px;
  }

  .sms-item {
    flex-shrink: 0;
    padding: 9px 11px;
    border-radius: var(--rutos-radius);
    border: 1px solid var(--rutos-border);
    background: var(--rutos-surface);
    display: flex;
    flex-direction: column;
    gap: 5px;
  }

  .sms-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .sms-sender-wrap {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
    flex-wrap: wrap;
  }

  .sms-sender {
    font-size: 12.5px;
    font-weight: 700;
    color: var(--primary-text-color);
  }

  .sms-date {
    font-size: 11px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
  }

  .sms-body {
    font-size: 12.5px;
    line-height: 1.42;
    color: var(--primary-text-color);
    word-break: break-word;
    white-space: pre-wrap;
  }

  .sms-body a {
    color: var(--rutos-accent);
    text-decoration: underline;
  }
`;

function linkifySafe(text) {
  const escaped = escapeHtml(text);
  return escaped.replace(
    /(https?:\/\/[^\s<>"')]+)/gi,
    (url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`
  );
}

class RutosSmsCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_compose: true,
      show_delete_all: true,
      max_messages: 5,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "SMS Inbox", show_compose: true, max_messages: 5 };
  }

  constructor() {
    super();
    this._composeOpen = false;
    this._phoneDraft = "";
    this._bodyDraft = "";
    this._showAll = false;
    this._fetchedMessages = null;
    this._fetchKey = null;
    this._fetchLoading = false;
    this._fetchForbidden = false;
    this._fetchError = null;
  }

  get extraStyles() {
    return SMS_STYLES;
  }

  getCardSize() {
    return 5;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 3 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "sms");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "sms");
    if (!dev) return [];
    const s = extractDeviceEntities(hass, dev).sms;
    return [s.count, s.outgoingModem].filter(Boolean);
  }

  _syncMessagesIfNeeded(data, count, s) {
    if (!this._hass || !data?.device?.id) return;
    if (count === 0) {
      this._fetchedMessages = [];
      this._fetchKey = "empty";
      this._fetchLoading = false;
      this._fetchForbidden = false;
      this._fetchError = null;
      return;
    }

    if (this._hass.user && this._hass.user.is_admin === false) {
      this._fetchForbidden = true;
      this._fetchedMessages = [];
      return;
    }

    const msgIds = stateAttr(this._hass, s.count, "message_ids", []);
    const latestId = stateAttr(this._hass, s.count, "latest_id", "");
    const key = `${data.device.id}:${count}:${Array.isArray(msgIds) ? msgIds.join(",") : ""}:${latestId}`;
    if (key === this._fetchKey) return;
    this._fetchKey = key;

    if (typeof this._hass.callWS !== "function") return;

    this._fetchLoading = true;
    this._fetchForbidden = false;
    this._fetchError = null;
    const reqKey = key;
    this._hass
      .callWS({
        type: "call_service",
        domain: INTEGRATION_DOMAIN,
        service: "get_sms_messages",
        service_data: { device_id: data.device.id },
        return_response: true,
      })
      .then((res) => {
        if (this._fetchKey !== reqKey) return;
        const msgs = res?.response?.messages;
        this._fetchedMessages = Array.isArray(msgs) ? msgs : [];
        this._fetchLoading = false;
        this._requestRender();
      })
      .catch((err) => {
        if (this._fetchKey !== reqKey) return;
        this._fetchLoading = false;
        const code = String(err?.code || err?.message || "").toLowerCase();
        if (code.includes("unauthorized") || code.includes("admin") || code.includes("forbidden")) {
          this._fetchForbidden = true;
        } else {
          this._fetchError = err?.message || "Unable to load SMS messages";
        }
        this._fetchedMessages = [];
        this._requestRender();
      });
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "SMS Inbox";
    if (!data) {
      return this._renderNoDevice(title, "mdi:message-text");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:message-text");
    }

    const s = data.sms;
    const count = stateNum(this._hass, s.count, 0);
    this._syncMessagesIfNeeded(data, count, s);
    const messages = Array.isArray(this._fetchedMessages) ? this._fetchedMessages : [];
    const modems = stateAttr(this._hass, s.outgoingModem, "options", []) || [];
    const currentModem = stateVal(this._hass, s.outgoingModem, "");

    const delAllConfirm = this._confirmKey === "sms_delete_all";
    const sending = this._busyKeys.has("send_sms");

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:message-text"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        <div class="rutos-header-actions">
          <span class="pill muted clickable" data-more-info="${escapeHtml(s.count || "")}">${count}</span>
          ${
            this._config.show_compose !== false
              ? `<button class="btn sm ${this._composeOpen ? "primary" : ""}" id="btn-compose" title="Send SMS">
                  <ha-icon icon="${this._composeOpen ? "mdi:close" : "mdi:message-plus-outline"}"></ha-icon>
                  ${this._composeOpen ? "Close" : "Send"}
                </button>`
              : ""
          }
          ${
            this._config.show_delete_all !== false && (s.deleteAllBtn || count > 0)
              ? `<button class="btn sm ${delAllConfirm ? "confirming" : "err-soft"}" id="btn-del-all" title="Delete all stored SMS" ${count === 0 ? "disabled" : ""}>
                  <ha-icon icon="mdi:delete-sweep-outline"></ha-icon>${delAllConfirm ? " Confirm?" : ""}
                </button>`
              : ""
          }
        </div>
      </div>
    `;

    const composeHtml = this._composeOpen
      ? `
        <div class="compose-box">
          <div style="display:flex;gap:6px;">
            <input
              class="input"
              id="sms-phone"
              type="tel"
              placeholder="Phone number (e.g. +15551234567)"
              value="${escapeHtml(this._phoneDraft)}"
              style="flex:1;"
            />
            ${
              modems.length > 1
                ? `<select class="select" id="sms-modem" style="width:92px;">
                    ${modems
                      .map(
                        (m) =>
                          `<option value="${escapeHtml(m)}" ${m === currentModem ? "selected" : ""}>${escapeHtml(m)}</option>`
                      )
                      .join("")}
                  </select>`
                : ""
            }
          </div>
          <textarea
            class="textarea"
            id="sms-body"
            placeholder="Write SMS message…"
          >${escapeHtml(this._bodyDraft)}</textarea>
          <div class="compose-foot">
            <span class="char-count" id="sms-chars">${this._bodyDraft.length} chars</span>
            <button class="btn primary sm" id="btn-send-sms" ${sending ? "disabled" : ""}>
              <ha-icon icon="${sending ? "mdi:loading" : "mdi:send"}" class="${sending ? "spin" : ""}"></ha-icon>
              ${sending ? "Sending…" : "Send SMS"}
            </button>
          </div>
        </div>
      `
      : "";

    const maxM = Math.max(1, Number(this._config.max_messages ?? 5));
    const visible = this._showAll ? messages : messages.slice(0, maxM);

    const listHtml = visible.length
      ? `
        <div class="sms-list" data-scroll-key="sms-list">
          ${visible
            .map((m, idx) => {
              const mid = m.id !== undefined ? m.id : m.index;
              const sender = m.sender || m.number || "Unknown";
              const date = m.date || m.timestamp || "";
              const text = m.message || m.text || "";
              const modemId = m.modem_id || m.modem || "";
              const cKey = `del_sms_${mid ?? idx}`;
              const isConfirm = this._confirmKey === cKey;
              return `
                <div class="sms-item">
                  <div class="sms-meta">
                    <div class="sms-sender-wrap clickable" data-more-info="${escapeHtml(s.count || "")}">
                      <span class="sms-sender">${escapeHtml(sender)}</span>
                      ${date ? `<span class="sms-date">${escapeHtml(date)}</span>` : ""}
                    </div>
                    ${
                      mid != null
                        ? `<button
                            class="btn sm ${isConfirm ? "confirming" : "icon-only err-soft"}"
                            data-del-id="${escapeHtml(mid)}"
                            data-del-modem="${escapeHtml(modemId)}"
                            data-del-key="${escapeHtml(cKey)}"
                            title="Delete message"
                          >
                            <ha-icon icon="mdi:delete-outline"></ha-icon>${isConfirm ? " Delete?" : ""}
                          </button>`
                        : ""
                    }
                  </div>
                  <div class="sms-body">${linkifySafe(text)}</div>
                </div>
              `;
            })
            .join("")}
        </div>
        ${
          messages.length > maxM
            ? `<button class="btn sm" id="btn-more-sms" style="align-self:center;">
                ${this._showAll ? "Show fewer" : `Show all ${messages.length} messages`}
              </button>`
            : ""
        }
      `
      : this._fetchForbidden
      ? `<div class="empty-state">SMS inbox is restricted to Home Assistant admins.</div>`
      : this._fetchLoading
      ? `<div class="empty-state">Loading ${count} SMS ${count === 1 ? "message" : "messages"}…</div>`
      : this._fetchError
      ? `<div class="empty-state">${escapeHtml(this._fetchError)}</div>`
      : `<div class="empty-state">Inbox is empty.</div>`;

    return `${headerHtml}${composeHtml}${listHtml}`;
  }

  _bindEvents() {
    const data = this._resolve();
    if (!data) return;
    const s = data.sms;

    this.shadowRoot.getElementById("btn-compose")?.addEventListener("click", () => {
      this._composeOpen = !this._composeOpen;
      this._requestRender();
    });

    this.shadowRoot.getElementById("sms-phone")?.addEventListener("input", (e) => {
      this._phoneDraft = e.target.value;
    });

    this.shadowRoot.getElementById("sms-body")?.addEventListener("input", (e) => {
      this._bodyDraft = e.target.value;
      const counter = this.shadowRoot.getElementById("sms-chars");
      if (counter) counter.textContent = `${this._bodyDraft.length} chars`;
    });

    this.shadowRoot.getElementById("btn-send-sms")?.addEventListener("click", () => {
      const phone = this._phoneDraft.trim();
      const message = this._bodyDraft.trim();
      if (!phone || !message) {
        this._setToast("Enter both phone number and message");
        return;
      }
      const modemSel = this.shadowRoot.getElementById("sms-modem");
      const svcData = {
        device_id: data.device.id,
        phone_number: phone,
        message,
      };
      if (modemSel && modemSel.value) svcData.modem_id = modemSel.value;

      this._runAction(
        "send_sms",
        async () => {
          await this._callService(INTEGRATION_DOMAIN, "send_sms", svcData);
          this._phoneDraft = "";
          this._bodyDraft = "";
          this._composeOpen = false;
        },
        `SMS sent to ${phone}`
      );
    });

    this.shadowRoot.getElementById("btn-del-all")?.addEventListener("click", () => {
      this._handleConfirm("sms_delete_all", () => {
        this._runAction(
          "del_all",
          async () => {
            if (s.deleteAllBtn) {
              await this._callService("button", "press", { entity_id: s.deleteAllBtn });
            } else {
              await this._callService(INTEGRATION_DOMAIN, "delete_sms", {
                device_id: data.device.id,
                delete_all: true,
              });
            }
            this._fetchKey = null;
          },
          "All SMS messages deleted"
        );
      });
    });

    this.shadowRoot.querySelectorAll("[data-del-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const smsId = btn.dataset.delId;
        const modemId = btn.dataset.delModem;
        const key = btn.dataset.delKey;
        this._handleConfirm(key, () => {
          const svcData = {
            device_id: data.device.id,
            sms_id: smsId,
          };
          if (modemId) svcData.modem_id = modemId;
          this._runAction(
            key,
            async () => {
              await this._callService(INTEGRATION_DOMAIN, "delete_sms", svcData);
              this._fetchKey = null;
            },
            "Message deleted"
          );
        });
      });
    });

    this.shadowRoot.getElementById("btn-more-sms")?.addEventListener("click", () => {
      this._showAll = !this._showAll;
      this._requestRender();
    });
  }
}

  // ===== gps-card.js =====
/**
 * custom:rutos-gps-card
 * Compact GPS telemetry strip with Fix badge, Home Base distance, coordinates copy,
 * Google Maps link, and optional GNSS / Auto-Home Zone switches.
 */
const GPS_STYLES = `
  .gps-coords-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    font-size: 12px;
    flex-wrap: wrap;
  }

  .gps-coords-text {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--primary-text-color);
    --mdc-icon-size: 15px;
  }

  .gps-coords-text ha-icon {
    color: var(--rutos-muted);
  }

  .gps-coords-actions {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-left: auto;
  }

  .gps-switches {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .gps-sw-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 7px 10px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    font-size: 12.5px;
    font-weight: 500;
  }
`;

const MAP_PROVIDERS = {
  google: {
    name: "Google Maps",
    short: "Maps",
    icon: "mdi:google-maps",
    url: (lat, lon) => `https://maps.google.com/?q=${lat},${lon}`,
  },
  mapy: {
    name: "Mapy.com",
    short: "Mapy.com",
    icon: "mdi:map-outline",
    url: (lat, lon) =>
      `https://mapy.com/fnc/v1/showmap?center=${lon},${lat}&zoom=16&marker=true`,
  },
  mapy_outdoor: {
    name: "Mapy.com (Outdoor)",
    short: "Mapy.com",
    icon: "mdi:map-outline",
    url: (lat, lon) =>
      `https://mapy.com/fnc/v1/showmap?mapset=outdoor&center=${lon},${lat}&zoom=16&marker=true`,
  },
  apple: {
    name: "Apple Maps",
    short: "Maps",
    icon: "mdi:map-outline",
    url: (lat, lon) => `https://maps.apple.com/?ll=${lat},${lon}&q=${lat},${lon}`,
  },
  osm: {
    name: "OpenStreetMap",
    short: "OSM",
    icon: "mdi:map-outline",
    url: (lat, lon) =>
      `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=16/${lat}/${lon}`,
  },
  waze: {
    name: "Waze",
    short: "Waze",
    icon: "mdi:navigation-variant-outline",
    url: (lat, lon) => `https://waze.com/ul?ll=${lat},${lon}&navigate=yes`,
  },
};

class RutosGpsCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      map_provider: "google",
      show_switches: false,
      show_coordinates: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return {
      title: "GPS Telemetry",
      map_provider: "google",
      show_switches: false,
      show_coordinates: true,
    };
  }

  get extraStyles() {
    return GPS_STYLES;
  }

  getCardSize() {
    return 3;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 2 };
  }

  _resolve() {
    const dev = resolveDevice(this._hass, this._config, "gps");
    return dev ? extractDeviceEntities(this._hass, dev) : null;
  }

  _watchedEntityIds(hass) {
    const dev = resolveDevice(hass, this._config, "gps");
    if (!dev) return [];
    const g = extractDeviceEntities(hass, dev).gps;
    return [
      g.tracker,
      g.fixStatus,
      g.satellites,
      g.distanceHome,
      g.altitude,
      g.speed,
      g.accuracy,
      g.heading,
      g.latitude,
      g.longitude,
      g.gpsEnabled,
      g.autoHome,
    ].filter(Boolean);
  }

  _renderContent() {
    const data = this._resolve();
    const title = this._config.title || "GPS Telemetry";
    if (!data) {
      return this._renderNoDevice(title, "mdi:crosshairs-gps");
    }
    if (isDeviceUnavailable(this._hass, data.device)) {
      return this._renderOffline(title, data.device.name, "mdi:crosshairs-gps");
    }

    const g = data.gps;
    const fix = stateVal(this._hass, g.fixStatus, "No Fix");
    const hasFix = fix.toLowerCase() !== "no fix" && fix.toLowerCase() !== "none";
    const sats = stateNum(this._hass, g.satellites, null);
    const dist = stateNum(this._hass, g.distanceHome, null);
    const alt = stateNum(this._hass, g.altitude, null);
    const speed = stateNum(this._hass, g.speed, null);
    const acc = stateNum(this._hass, g.accuracy, null);
    const heading = stateNum(this._hass, g.heading, null);

    const lat =
      stateNum(this._hass, g.latitude, null) ??
      (g.tracker ? stateAttr(this._hass, g.tracker, "latitude", null) : null);
    const lon =
      stateNum(this._hass, g.longitude, null) ??
      (g.tracker ? stateAttr(this._hass, g.tracker, "longitude", null) : null);

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:crosshairs-gps"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${escapeHtml(data.device.name)}</div>
        </div>
        <div class="rutos-header-actions">
          ${
            sats !== null
              ? `<span class="pill muted clickable" data-more-info="${escapeHtml(g.satellites)}">
                  <ha-icon icon="mdi:satellite-uplink"></ha-icon> ${sats}
                </span>`
              : ""
          }
          <span class="pill ${hasFix ? "ok" : "err"} clickable" data-more-info="${escapeHtml(g.fixStatus || "")}">
            <span class="dot"></span>${escapeHtml(fix)}
          </span>
        </div>
      </div>
    `;

    const metrics = [
      g.distanceHome && {
        label: "Home Base",
        eid: g.distanceHome,
        val: dist !== null ? `${dist.toFixed(dist >= 100 ? 0 : 2)} km` : "—",
        tone: "",
      },
      g.speed && {
        label: "Speed",
        eid: g.speed,
        val: speed !== null ? `${speed.toFixed(1)} km/h` : "—",
        tone: "",
      },
      g.altitude && {
        label: "Altitude",
        eid: g.altitude,
        val: alt !== null ? `${alt.toFixed(0)} m` : "—",
        tone: "",
      },
      g.accuracy && {
        label: "Accuracy",
        eid: g.accuracy,
        val: acc !== null ? `±${acc.toFixed(1)} m` : "—",
        tone: acc !== null && acc > 20 ? "warn" : "",
      },
      g.heading && heading !== null && {
        label: "Heading",
        eid: g.heading,
        val: `${heading.toFixed(0)}°`,
        tone: "",
      },
    ].filter(Boolean);

    const chipsHtml = metrics.length
      ? `
        <div class="chip-grid">
          ${metrics
            .map(
              (m) => `
              <div class="chip clickable" data-more-info="${escapeHtml(m.eid)}">
                <span class="chip-label">${m.label}</span>
                <span class="chip-value ${m.tone}">${escapeHtml(m.val)}</span>
              </div>
            `
            )
            .join("")}
        </div>
      `
      : "";

    let coordsHtml = "";
    if (this._config.show_coordinates !== false) {
      if (lat !== null && lon !== null) {
        const latStr = Number(lat).toFixed(6);
        const lonStr = Number(lon).toFixed(6);
        const coordText = `${latStr}, ${lonStr}`;
        const provider = MAP_PROVIDERS[this._config.map_provider] || MAP_PROVIDERS.google;
        const mapsUrl = provider.url(latStr, lonStr);
        coordsHtml = `
          <div class="gps-coords-bar">
            <span class="gps-coords-text mono clickable" data-more-info="${escapeHtml(g.tracker || g.latitude || "")}">
              <ha-icon icon="mdi:map-marker"></ha-icon>
              <span>${escapeHtml(coordText)}</span>
            </span>
            <div class="gps-coords-actions">
              <button class="btn sm" id="btn-copy-coords" data-coords="${escapeHtml(coordText)}" title="Copy coordinates">
                <ha-icon icon="mdi:content-copy"></ha-icon> Copy
              </button>
              <a class="btn sm primary" href="${escapeHtml(mapsUrl)}" target="_blank" rel="noopener noreferrer" title="Open in ${escapeHtml(provider.name)}" style="text-decoration:none;">
                <ha-icon icon="${provider.icon}"></ha-icon> ${escapeHtml(provider.short)}
              </a>
            </div>
          </div>
        `;
      } else {
        coordsHtml = `<div class="empty-state">Waiting for valid GPS fix…</div>`;
      }
    }

    let switchesHtml = "";
    if (this._config.show_switches && (g.gpsEnabled || g.autoHome)) {
      const swItems = [
        g.gpsEnabled && { label: "GNSS / GPS Service", eid: g.gpsEnabled },
        g.autoHome && { label: "Auto-Update HA Home Zone", eid: g.autoHome },
      ].filter(Boolean);

      switchesHtml = `
        <div class="gps-switches">
          ${swItems
            .map((item) => {
              const on = stateVal(this._hass, item.eid, "off") === "on";
              return `
                <div class="gps-sw-row">
                  <span>${escapeHtml(item.label)}</span>
                  <button class="switch ${on ? "on" : ""}" data-toggle-sw="${escapeHtml(item.eid)}" role="switch" aria-checked="${on}"></button>
                </div>
              `;
            })
            .join("")}
        </div>
      `;
    }

    return `${headerHtml}${chipsHtml}${coordsHtml}${switchesHtml}`;
  }

  _bindEvents() {
    this.shadowRoot.getElementById("btn-copy-coords")?.addEventListener("click", async (e) => {
      const coords = e.currentTarget.dataset.coords;
      if (!coords) return;
      try {
        await navigator.clipboard.writeText(coords);
        this._setToast("Coordinates copied to clipboard");
      } catch {
        this._setToast(coords);
      }
    });

    this.shadowRoot.querySelectorAll("[data-toggle-sw]").forEach((sw) => {
      sw.addEventListener("click", () => {
        const eid = sw.dataset.toggleSw;
        if (!eid) return;
        this._runAction(`sw_${eid}`, () => this._callService("switch", "toggle", { entity_id: eid }));
      });
    });
  }
}

  // ===== system-card.js =====
/**
 * custom:rutos-system-card
 * Ultra-compact System Health & Maintenance card supporting one OR multiple Teltonika routers
 * (CPU, RAM, Flash progress gauges, formatted Uptime, Firmware update button, and safe Reboot).
 */
const SYSTEM_STYLES = `
  .sys-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .sys-router {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .sys-router + .sys-router {
    padding-top: 12px;
    border-top: 1px solid var(--rutos-border);
  }

  .sys-router-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: nowrap;
  }

  .sys-dev-info {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
  }

  .sys-dev-name {
    font-size: 13px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .sys-uptime {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 11.5px;
    color: var(--rutos-muted);
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
    --mdc-icon-size: 14px;
  }

  .sys-gauges {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px;
  }

  .sys-gauge {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding: 7px 8px;
    border-radius: var(--rutos-radius-sm);
    background: var(--rutos-surface);
    border: 1px solid var(--rutos-border);
    transition: background 0.15s ease;
  }

  .sys-gauge:hover {
    background: var(--rutos-surface-hover);
  }

  .sys-gauge-top {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 4px;
  }

  .sys-gauge-label {
    font-size: 10.5px;
    font-weight: 600;
    color: var(--rutos-muted);
    text-transform: uppercase;
  }

  .sys-gauge-val {
    font-size: 12.5px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }

  .sys-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }

  .fw-block {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 11.5px;
    color: var(--rutos-muted);
    min-width: 0;
    flex: 1 1 auto;
    --mdc-icon-size: 15px;
  }

  .fw-ver {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
`;

function shortFwVersion(ver) {
  if (!ver) return "";
  const s = String(ver).trim();
  const m = s.match(/(\d+(?:\.\d+)+)$/);
  if (!m) return s;
  return m[1].replace(/^00\./, "").replace(/^0/, "");
}

class RutosSystemCard extends RutosBaseCard {
  static get defaultConfig() {
    return {
      title: "",
      show_firmware: true,
      show_reboot: true,
    };
  }

  static getConfigElement() {
    return document.createElement("rutos-card-editor");
  }

  static getStubConfig() {
    return { title: "System Health", show_firmware: true, show_reboot: true };
  }

  get extraStyles() {
    return SYSTEM_STYLES;
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6, min_rows: 3 };
  }

  _resolveAll() {
    return resolveDevices(this._hass, this._config).map((d) =>
      extractDeviceEntities(this._hass, d)
    );
  }

  _watchedEntityIds(hass) {
    const ids = [];
    for (const dev of resolveDevices(hass, this._config)) {
      const s = extractDeviceEntities(hass, dev).system;
      ids.push(s.cpu, s.memory, s.flash, s.uptime, s.firmware);
    }
    return ids.filter(Boolean);
  }

  _renderContent() {
    const routers = this._resolveAll();
    const title = this._config.title || "System Health";
    if (!routers.length) {
      return this._renderNoDevice(title, "mdi:server");
    }

    const allOffline = routers.every(
      (r) =>
        isDeviceUnavailable(this._hass, r.device) &&
        !(r.system.firmware && stateAttr(this._hass, r.system.firmware, "in_progress", false))
    );

    const headerHtml = `
      <div class="rutos-header">
        <div class="rutos-header-icon"><ha-icon icon="mdi:server"></ha-icon></div>
        <div class="rutos-title-wrap">
          <div class="rutos-title">${escapeHtml(title)}</div>
          <div class="rutos-subtitle">${routers.length === 1 ? escapeHtml(routers[0].device.name) : `${routers.length} Teltonika routers`}</div>
        </div>
        ${
          allOffline
            ? `<div class="rutos-header-actions"><span class="pill err"><span class="dot"></span>Offline</span></div>`
            : ""
        }
      </div>
    `;

    const bodyHtml = routers
      .map((r) => {
        const s = r.system;
        const dev = r.device;
        const fwInProgress = Boolean(
          s.firmware && stateAttr(this._hass, s.firmware, "in_progress", false)
        );
        if (isDeviceUnavailable(this._hass, dev) && !fwInProgress) {
          return `
            <div class="sys-router">
              <div class="sys-router-hdr">
                <div class="sys-router-name">
                  <span>${escapeHtml(dev.name)}</span>
                  ${dev.model ? `<span class="sys-model">${escapeHtml(dev.model)}</span>` : ""}
                </div>
                <span class="pill sm err"><span class="dot"></span>Offline</span>
              </div>
              <div class="empty-state" style="padding:10px 8px;">Router unreachable.</div>
            </div>
          `;
        }

        const cpu = stateNum(this._hass, s.cpu, null);
        const mem = stateNum(this._hass, s.memory, null);
        const flash = stateNum(this._hass, s.flash, null);
        const uptimeIso = stateVal(this._hass, s.uptime, null);

        const fwState = s.firmware ? stateVal(this._hass, s.firmware, null) : null;
        const fwInstalled = s.firmware
          ? stateAttr(this._hass, s.firmware, "installed_version", dev.swVersion)
          : dev.swVersion;
        const fwLatest = s.firmware
          ? stateAttr(this._hass, s.firmware, "latest_version", null)
          : null;
        const fwPct = s.firmware
          ? stateAttr(this._hass, s.firmware, "update_percentage", null)
          : null;
        const updateAvail = fwState === "on";

        const gauges = [
          { label: "CPU", val: cpu, eid: s.cpu },
          { label: "RAM", val: mem, eid: s.memory },
          { label: "Flash", val: flash, eid: s.flash },
        ];

        const rebootKey = `reboot_${dev.id}`;
        const isRebootConfirm = this._confirmKey === rebootKey;
        const fwKey = `fw_${dev.id}`;
        const isFwConfirm = this._confirmKey === fwKey;

        let fwHtml = "";
        if (this._config.show_firmware !== false && (s.firmware || fwInstalled)) {
          if (fwInProgress) {
            fwHtml = `
              <div class="fw-block">
                <ha-icon icon="mdi:loading" class="spin" style="color:var(--rutos-accent);"></ha-icon>
                <span class="fw-ver" style="color:var(--rutos-accent);font-weight:600;">
                  Updating firmware${fwPct != null ? ` (${fwPct}%)` : "…"}
                </span>
              </div>
            `;
          } else if (updateAvail) {
            fwHtml = `
              <div class="fw-block">
                <button
                  class="btn sm ${isFwConfirm ? "confirming" : "primary"}"
                  data-fw-install="${escapeHtml(s.firmware)}"
                  data-fw-key="${escapeHtml(fwKey)}"
                >
                  <ha-icon icon="mdi:package-up"></ha-icon>
                  ${isFwConfirm ? "Confirm Install?" : `Update → ${escapeHtml(shortFwVersion(fwLatest) || "New")}`}
                </button>
              </div>
            `;
          } else {
            fwHtml = `
              <div class="fw-block clickable" data-more-info="${escapeHtml(s.firmware || "")}">
                <ha-icon icon="mdi:check-decagram-outline" style="color:var(--rutos-ok);"></ha-icon>
                <span class="fw-ver mono">
                  ${fwInstalled ? `RutOS ${escapeHtml(shortFwVersion(fwInstalled))}` : "Up to date"}
                </span>
              </div>
            `;
          }
        }

        const modelTag =
          dev.model && !dev.name.toLowerCase().includes(dev.model.toLowerCase())
            ? `<span class="pill sm muted">${escapeHtml(dev.model)}</span>`
            : "";

        return `
          <div class="sys-router">
            <div class="sys-router-top">
              <div class="sys-dev-info">
                <span class="sys-dev-name">${escapeHtml(dev.name)}</span>
                ${modelTag}
              </div>
              ${
                uptimeIso
                  ? `<span class="sys-uptime clickable" data-more-info="${escapeHtml(s.uptime)}" title="Router uptime">
                      <ha-icon icon="mdi:clock-outline"></ha-icon>
                      ${escapeHtml(formatDurationSince(uptimeIso))}
                    </span>`
                  : ""
              }
            </div>
            <div class="sys-gauges">
              ${gauges
                .map((g) => {
                  const pct = g.val !== null ? Math.max(0, Math.min(100, g.val)) : 0;
                  const tone = g.val !== null ? usageBarTone(g.val) : "";
                  return `
                    <div class="sys-gauge clickable" data-more-info="${escapeHtml(g.eid || "")}">
                      <div class="sys-gauge-top">
                        <span class="sys-gauge-label">${g.label}</span>
                        <span class="sys-gauge-val">${g.val !== null ? `${g.val.toFixed(1)}%` : "—"}</span>
                      </div>
                      <div class="bar-track">
                        <div class="bar-fill ${tone}" style="width:${pct.toFixed(1)}%;${pct > 0 ? "min-width:3px;" : ""}"></div>
                      </div>
                    </div>
                  `;
                })
                .join("")}
            </div>
            ${
              fwHtml || (this._config.show_reboot !== false && s.reboot)
                ? `<div class="sys-foot">
                    ${fwHtml || `<span></span>`}
                    ${
                      this._config.show_reboot !== false && s.reboot
                        ? `<button
                            class="btn sm ${isRebootConfirm ? "confirming" : "err-soft"}"
                            data-reboot-btn="${escapeHtml(s.reboot)}"
                            data-reboot-key="${escapeHtml(rebootKey)}"
                            data-reboot-name="${escapeHtml(dev.name)}"
                            title="Reboot ${escapeHtml(dev.name)}"
                          >
                            <ha-icon icon="mdi:restart"></ha-icon>
                            ${isRebootConfirm ? "Confirm Reboot?" : "Reboot"}
                          </button>`
                        : ""
                    }
                  </div>`
                : ""
            }
          </div>
        `;
      })
      .join("");

    return `${headerHtml}<div class="sys-list">${bodyHtml}</div>`;
  }

  _bindEvents() {
    this.shadowRoot.querySelectorAll("[data-reboot-btn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const eid = btn.dataset.rebootBtn;
        const key = btn.dataset.rebootKey;
        const name = btn.dataset.rebootName;
        if (!eid) return;
        this._handleConfirm(key, () => {
          this._runAction(
            key,
            () => this._callService("button", "press", { entity_id: eid }),
            `Rebooting ${name}…`
          );
        });
      });
    });

    this.shadowRoot.querySelectorAll("[data-fw-install]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const eid = btn.dataset.fwInstall;
        const key = btn.dataset.fwKey;
        if (!eid) return;
        this._handleConfirm(key, () => {
          this._runAction(
            key,
            () => this._callService("update", "install", { entity_id: eid }),
            "Firmware update started…"
          );
        });
      });
    });
  }
}

  // ===== index.js =====
/**
 * Teltonika RutOS Cards — Bundled Lovelace card suite for Teltonika RutOS Manager.
 * https://github.com/ConnectedVan/ha-teltonika-rutos-manager
 */
const DEFINITIONS = [
  ["rutos-card-editor", RutosCardEditor],
  ["rutos-summary-card", RutosSummaryCard],
  ["rutos-wifi-client-card", RutosWifiClientCard],
  ["rutos-wan-failover-card", RutosWanFailoverCard],
  ["rutos-cellular-card", RutosCellularCard],
  ["rutos-clients-card", RutosClientsCard],
  ["rutos-clients-vpn-card", RutosClientsVpnCard],
  ["rutos-vpn-card", RutosVpnCard],
  ["rutos-firewall-card", RutosFirewallCard],
  ["rutos-sms-card", RutosSmsCard],
  ["rutos-gps-card", RutosGpsCard],
  ["rutos-system-card", RutosSystemCard],
];

for (const [tag, cls] of DEFINITIONS) {
  if (!customElements.get(tag)) {
    customElements.define(tag, cls);
  }
}

const CARD_PICKER_ENTRIES = [
  {
    type: "rutos-summary-card",
    name: "Teltonika RutOS: Network Summary",
    description:
      "Compact main-dashboard overview of Active WAN, Wi-Fi Catcher, Cellular, Clients, and VPN with one-tap redirect to your Network view.",
    preview: true,
  },
  {
    type: "rutos-wifi-client-card",
    name: "Teltonika RutOS: Wi-Fi Catcher",
    description:
      "Interactive Wi-Fi client scanner, one-tap connect with RAM-only password, Captive Portal alert, and 5/2.4 GHz band controls.",
    preview: true,
  },
  {
    type: "rutos-wan-failover-card",
    name: "Teltonika RutOS: Multi-WAN & Failover",
    description:
      "Multi-WAN failover stack with live status, IP/protocol/uptime, one-tap Primary WAN (★) button, and aligned WAN/Failover toggles.",
    preview: true,
  },
  {
    type: "rutos-cellular-card",
    name: "Teltonika RutOS: Cellular, SIMs & Data Limits",
    description:
      "Live RF signal metrics, Active/Primary SIM & eSIM selectors, Data Roaming switches, data usage, and visual SIM data limit progress bars.",
    preview: true,
  },
  {
    type: "rutos-clients-card",
    name: "Teltonika RutOS: Wi-Fi APs & Clients",
    description:
      "Wi-Fi Access Point switches with live client counts plus a collapsible, per-AP filterable connected devices list.",
    preview: true,
  },
  {
    type: "rutos-vpn-card",
    name: "Teltonika RutOS: VPN Tunnels",
    description:
      "Dedicated multi-protocol VPN control card for WireGuard, OpenVPN, Tailscale, IPsec, SSTP, and ZeroTier tunnels.",
    preview: true,
  },
  {
    type: "rutos-firewall-card",
    name: "Teltonika RutOS: Firewall",
    description:
      "Toggle Port Forwarding and Firewall Traffic Rules with protocol, port, and destination details.",
    preview: true,
  },
  {
    type: "rutos-sms-card",
    name: "Teltonika RutOS: SMS Inbox",
    description:
      "Chat-style SMS inbox with per-message delete, Delete All, and collapsible Quick Send SMS composer.",
    preview: true,
  },
  {
    type: "rutos-gps-card",
    name: "Teltonika RutOS: GPS Telemetry",
    description:
      "Compact GPS fix status, satellites, Home Base distance, speed, altitude, accuracy, and one-tap coordinates copy / Google Maps link.",
    preview: true,
  },
  {
    type: "rutos-system-card",
    name: "Teltonika RutOS: System Health",
    description:
      "Compact single- or multi-router health card with CPU/RAM/Flash gauges, uptime, one-click firmware update, and safe reboot.",
    preview: true,
  },
];

window.customCards = window.customCards || [];
for (const entry of CARD_PICKER_ENTRIES) {
  if (!window.customCards.some((c) => c.type === entry.type)) {
    window.customCards.push(entry);
  }
}

console.info(
  `%c TELTONIKA RUTOS CARDS %c v${CARD_VERSION} `,
  "color:#fff;background:#03a9f4;font-weight:700;padding:2px 6px;border-radius:4px 0 0 4px;",
  "color:#03a9f4;background:#1c1c1c;font-weight:700;padding:2px 6px;border-radius:0 4px 4px 0;"
);
})();
