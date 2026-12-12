# Changelog

All notable changes to **Teltonika RutOS Manager** are documented in this file.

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
