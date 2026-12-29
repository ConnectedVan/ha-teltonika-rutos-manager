# Changelog

All notable changes to **Teltonika RutOS Manager** are documented in this file.

## [1.1.1] - 2026-12-29

### Fixed
- **SMS Newest-First Sorting (ctime & Regional Date Formats):** Parsed SMS timestamps into actual dates (including locale-independent ctime strings like `Wed Aug 12 08:34:45 2026` returned by RUT2 / older RutOS 7.06 firmware, ISO 8601, slash/dot dates, and epoch timestamps) before sorting newest-first, fixing wrong ordering and stale `latest_date` / `latest_id` values.
- **Cellular Mobile Data Connected on RUT2 / RutOS 7.06:** Expanded `data_conn_state` parsing (`connected`, `up`, `online`, `active`), added a live fallback to mobile interfaces (`mob*` / `wwan`) in `/interfaces/status` when `data_conn_state` is missing or uses alternate wording, and returned `unknown` instead of `off` when no connection status is available.
- **ZeroTier & Multi-Protocol VPN Status Parsing:** Handled nested `/zerotier/status` responses (`networks`, `online`, `assigned_addresses`, `ip_addresses`, `nwid` / `network_id` matching), added a fallback to live `zt*` interfaces in `/interfaces/status`, and returned `unknown` instead of falsely reporting `down` when an enabled VPN has no usable status field.
- **Consistent `Failover Active WAN` Naming:** Always resolved the active WAN fallback interface through the friendly WAN name map (stripping `_4`/`_6` suffixes), preventing Wi-Fi client WANs from flapping between raw `wifi1` and `Wi-Fi 2.4 GHz`.

### Improved (Bundled Lovelace Cards)
- **Clean Offline / Unreachable Card State:** All 10 bundled cards now detect when a router's entities are all `unavailable` and display a clean `Offline` / unreachable state instead of showing misleading fallback values (`No Carrier`, `0 devices`, `No Fix`, or empty switches). In dual-router setups, if only one router is offline, the online router's tiles continue working normally.
- **Active SIM Name in Network Summary:** Added the active SIM name inline on the Cellular tile's existing metadata line (e.g. `SIM1 · 5G NSA · 76%`) without adding extra lines or changing card height.

## [1.1.0] - 2026-12-28

### Added
- **Bundled Custom Lovelace Card Suite (10 Cards, Zero-Setup Auto-Registration):** Ships `teltonika-rutos-cards.js` directly inside the integration and registers it automatically via `StaticPathConfig` + `add_extra_js_url` (no manual `www/` copying or Dashboard Resources setup). Includes Network Summary (with per-tile deep-link auto-scroll), Wi-Fi Catcher, Multi-WAN & Failover, Cellular/SIMs/Data Limits (with inverted Data Roaming switches), Wi-Fi & Clients, VPN Tunnels, Firewall, SMS Inbox, GPS Telemetry (with Map Service selector including Mapy.com, Google Maps, Apple Maps, OSM, Waze), and Multi-Router System Health, all with Visual Card Editors.
- **Local Network Autodiscovery:** Automatically discovers Teltonika RutOS 7.x routers on your LAN via **DHCP** (Teltonika IEEE MAC OUIs `001E42*` & `209727*`, plus `rut*` / `trb*` hostnames), **SSDP / UPnP**, and **Zeroconf / mDNS**.
- **Smart Discovery Validation & Deduplication:** Verifies discovered hosts expose the RutOS 7.x REST API (`/api`) to avoid false positives on non-RutOS hardware, and checks existing entries by host IP, MAC, and serial number so already-configured routers never nag in **Discovered**.
- **Localized Discovery Flow:** Added discovery confirmation prompts across all 6 UI languages (`en`, `de`, `fr`, `cs`, `es`, `nl`).
- **Auto-Enable Captive Portal Redirect on Wi-Fi Connect:** Automatically sets `trm_enabled: "1"` (*Redirect captive portal*) on newly joined Wi-Fi client (STA) interfaces.
- **Admin-Only `teltonika_rutos.get_sms_messages` Action (Response Data):** Returns stored SMS messages on demand via a response-returning admin action so SMS text and phone numbers are never stored in Home Assistant states or Recorder history.

### Security & Hardening
- **Admin-Only Actions:** Registered `send_sms`, `get_sms_messages`, `delete_sms`, `wifi_connect`, and `set_failover_order` with `async_register_admin_service`.
- **Strict Target Router Validation:** All actions now raise `ServiceValidationError` if the requested `device_id` or `host` is not a loaded RutOS router (or if multiple matching routers are loaded without specifying a target), preventing actions like `delete_sms` from ever falling through to the wrong router.
- **Removed Sensitive Data From Entity States:** Removed `imei` and `iccid` attributes from `Cellular Active SIM`, and replaced `SMS Latest Message` with privacy-safe attributes (`message_ids`, `latest_id`, `latest_date`, `latest_modem`) on `SMS Count` while full messages are returned on demand via `teltonika_rutos.get_sms_messages`.

### Fixed & Improved
- **Captive Portal Detection & HTML Redirect Parsing:** Extracts actual portal URLs from HTTP `200` HTML/JavaScript redirect pages (`<meta http-equiv="refresh">`, `window.location`, portal links) instead of showing the raw probe URL, and detects blocked Wi-Fi client WANs (IPv4 assigned while Failover is `offline`) so multi-router setups and probe timeouts no longer falsely report `OK`.
- **Dual-Band Wi-Fi Entity Persistence:** On dual-band Wi-Fi Client catcher routers booted with 0 or 1 saved Wi-Fi bands (e.g. after pressing *Forget Network*), always registers both `Wi-Fi 5 GHz` and `Wi-Fi 2.4 GHz` WAN/Failover slots plus `Failover Primary WAN` at startup so restarting never drops entities or requires reloading (cellular routers with zero `wifi*` WANs stay untouched).
- **eSIM Profile Selector Persistence:** Registers `Cellular eSIM Profile` whenever eSIM hardware is detected in `sim_cards_config` / `interfaces_config`, even if a physical SIM is active when Home Assistant starts.
- **SMS Delete All Icon:** Replaced invalid `mdi:message-remove-outline` icon with `mdi:delete-sweep` so the button renders cleanly in Home Assistant.
- **Home Assistant 2026+ Compatibility:** Updated device target resolution to prefer `DeviceEntry.config_entry_id` (falling back safely on older HA versions), eliminating the `DeviceEntry.config_entries` deprecation warning.

## [1.0.0] - 2026-12-11

Initial public release of **Teltonika RutOS Manager** for Teltonika RutOS 7.x routers.

### Features
- **System & Firmware:** CPU, Memory, Flash, jitter-stabilized Uptime, Router Reboot button, and native **System Firmware** (`update`) entity with one-click **Download → Verify → Upgrade (keep settings)** directly from Home Assistant's **Settings → System → Updates** screen (`stable` or `latest` channel).
- **Multi-WAN & Failover:** Auto-discovered WAN & mobile interfaces using exact RutOS WebUI names, priority-sorted Failover switches and status sensors, **Failover Active WAN** (with `online_wans` / `standby_wans` / `offline_wans` attributes), **Failover Primary WAN** selector, and `teltonika_rutos.set_failover_order` action.
- **Wi-Fi Client (Dual-Band & Single-Band Catcher):** Network scanner with ignore list, RAM-only masked password entry (never stored in state/Recorder), `teltonika_rutos.wifi_connect` action, dual-band 5 GHz + 2.4 GHz auto-join, dynamic band-bound `Wi-Fi 5 GHz` / `Wi-Fi 2.4 GHz` WAN & Failover entities, automatic Failover enable on connect, and Captive Portal detection.
- **Wi-Fi APs & Live Connected Clients:** Per-AP toggle switches, per-AP live connected client counts (`assoclist`), and combined **Network Clients Count** (live Wi-Fi + active wired LAN neighbors excluding stale DHCP leases and upstream WAN gateways).
- **Cellular, Multi-SIM, eSIM & Data Limits:** **Cellular Active SIM** selector & sensor (without changing boot Primary SIM), **Cellular Primary SIM** selector, **Cellular eSIM Profile** selector, per-SIM **Deny Roaming** switches, live signal/CA metrics, modem temperature, live DL/UL speed, Today / Yesterday / Month / Last Month usage, per-SIM Data Limit sensors (`Limit`, `Used`, `Limit Used %`, `Renewal`, `Reached`, and `Reset` button), and **Reboot Modem** button.
- **GPS & Mobile Home Zone:** `GPS Location` map tracker, **GPS Enabled** (GNSS service) switch, fast lost-signal detection (3 unchanged fix-time polls or 30 s timeout), **GPS Auto-Update Home Zone** switch (syncs latitude, longitude, and 10 m-rounded elevation), and **GPS Distance from Home Base** supporting decimal degrees and DMS (`° ' "`) formats.
- **SMS:** `SMS Latest Message`, `SMS Count`, `SMS Delete All` button, `teltonika_rutos_sms_received` event, `teltonika_rutos.send_sms` & `teltonika_rutos.delete_sms` actions, and named **`SMS Notify <Name>`** (`notify`) entities.
- **Multi-Protocol VPN & Firewall:** Auto-discovered switches, live status sensors, and Reconnect buttons for **WireGuard**, **OpenVPN**, **Tailscale**, **IPsec**, **SSTP**, and **ZeroTier** tunnels (zero overhead when unconfigured), plus Firewall Port Forward and Traffic Rule switches (`Allow-*` OpenWrt system rules disabled by default).
- **Home Assistant Quality:** Multi-router support with `has_entity_name = True`, uniform `unique_id` scheme, Reconfigure & Reauthentication flows, sequential API polling, and automatic endpoint skipping for disabled entities.
