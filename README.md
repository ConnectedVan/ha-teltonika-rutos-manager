# Teltonika RutOS Manager for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Full-featured **local-polling** Home Assistant custom integration for **Teltonika Networks routers running RutOS 7.x** (RUTM, RUTX, RUTC, RUT, and TRB series).

Designed with both fixed installations and **mobile setups (campervans, RVs, boats)** in mind, including multi-router deployments (e.g., a cellular/GPS primary router + a secondary Wi-Fi client "catcher" router).

> **Full Documentation:** Browse the complete guide, entity tables, and campervan automation examples at [connected-van.com/docs/home-assistant-integrations/teltonika-rutos-manager](https://connected-van.com/docs/home-assistant-integrations/teltonika-rutos-manager) (part of the [ConnectedVan](https://github.com/ConnectedVan) ecosystem).

<p align="center">
  <a href="https://connected-van.com/docs/home-assistant-integrations/teltonika-rutos-manager/dashboard-cards">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="images/dashboard-dark.png">
      <source media="(prefers-color-scheme: light)" srcset="images/dashboard-light.png">
      <img alt="Teltonika RutOS Manager: 10 Bundled Lovelace Custom Cards" src="images/dashboard-light.png" width="100%">
    </picture>
  </a>
  <br />
  <em>All 10 bundled Lovelace custom cards (auto-adapts to Light/Dark theme) · <a href="https://connected-van.com/docs/home-assistant-integrations/teltonika-rutos-manager/dashboard-cards">Try the live interactive demo →</a></em>
</p>

---

## Features at a Glance

- **Multi-WAN Failover & WAN Control:** Auto-discovers WAN & mobile interfaces using your exact RutOS WebUI names, priority-sorted Failover switches & status sensors, **Failover Primary WAN** selector, and `teltonika_rutos.set_failover_order` action.
- **Dual-Band Wi-Fi Client (Hotspot / Campground Catcher):** Scan networks (with SSID ignore list), enter passwords in a **RAM-only masked field** (never stored in HA state/Recorder), auto-join both 5 GHz & 2.4 GHz bands, dynamic band-bound `Wi-Fi 5 GHz` / `Wi-Fi 2.4 GHz` WAN & Failover entities, automatic Failover enable on connect, and Captive Portal detection.
- **Live Connected Clients & Wi-Fi APs:** Toggle individual Wi-Fi Access Points, see **per-AP live connected clients**, and track truly active **Wi-Fi + wired LAN clients** (excluding stale DHCP leases and upstream WAN gateways).
- **Cellular, Multi-SIM, eSIM & Data Limits:** Switch **Active SIM** (without changing boot Primary SIM), choose **Primary SIM** and **eSIM Profile**, toggle **Deny Roaming** per SIM, monitor live signal/CA metrics & download/upload speed, track Today / Yesterday / Month / Last Month usage, and manage per-SIM Data Limits (quota, used, %, renewal timestamp, reached alert, and one-click counter reset).
- **GPS Tracking & Mobile Home Zone:** Map `device_tracker`, **GPS Enabled** (GNSS service) switch, fast lost-signal detection (3 identical fix-time polls or 30 s timeout), **GPS Auto-Update Home Zone** switch (updates Home Assistant's latitude, longitude, and elevation as you travel), and **GPS Distance from Home Base** sensor.
- **One-Click Firmware Updates (Native HA Updates UI):** Checks official RutOS FOTA releases (`stable` by default, or `latest` in Options) and performs the complete **Download → Verify → Upgrade (keep settings)** flow with live progress directly from Home Assistant's **Settings → System → Updates** screen or the Device page.
- **SMS Inbox, Actions & `notify.*` Entities:** Privacy-safe `SMS Count` sensor (with message IDs and latest timestamp), `teltonika_rutos_sms_received` event, Delete All button, admin-only `get_sms_messages`, `send_sms` & `delete_sms` actions, and named `SMS Notify <Name>` entities for standard Home Assistant notifications.
- **Multi-Protocol VPN & Firewall:** Auto-discovers and controls **WireGuard**, **OpenVPN**, **Tailscale**, **IPsec**, **SSTP**, and **ZeroTier** tunnels (switch, live status sensor, and reconnect button; only created when configured), plus switches for Firewall Port Forwards and Traffic Rules.
- **10 Bundled Lovelace Custom Cards (Zero Manual Setup):** Automatically registers a matching native-HA custom card suite in `+ Add Card` with Visual Card Editors: **Network Summary** (with per-tile deep-link auto-scroll), **Wi-Fi Catcher**, **Multi-WAN & Failover**, **Cellular, SIMs & Data Limits**, **Wi-Fi & Clients**, **VPN Tunnels**, **Firewall**, **SMS Inbox**, **GPS Telemetry** (Google Maps / Mapy.com / Apple Maps / OSM / Waze), and **System Health**.
- **Router-Friendly & Recorder-Safe:** Strictly sequential API requests (prevents RutOS web server lockups), automatic endpoint skipping when entities are disabled, short post-action fast-polling bursts, and zero fast-ticking Recorder database spam.

---

## Requirements

- **Home Assistant** `2024.10.0` or newer
- **Teltonika router** running **RutOS 7.x** with the REST API (`/api`) enabled
- A RutOS user account with API access (a dedicated user with the minimum permissions needed for the features you use is recommended)

---

## Installation

### Option 1: HACS / Marketplace (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ConnectedVan&repository=ha-teltonika-rutos-manager&category=integration)

Or add it manually in HACS:

1. Open **HACS** in Home Assistant.
2. Click the three-dot menu (**⋮**) in the top right → **Custom repositories**.
3. Add `https://github.com/ConnectedVan/ha-teltonika-rutos-manager` with category **Integration**.
4. Search for **Teltonika RutOS Manager** and click **Download**.
5. Restart Home Assistant.

### Option 2: Manual Installation

1. Copy the `custom_components/teltonika_rutos` folder into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

---

## Recommended RutOS API User & Group Setup

Instead of using the router's `admin` account, create a dedicated API user in RutOS WebUI (**System → Administration → User Settings**):

1. **Create a Group** (e.g. `api`):
   - **Hide sensitive information:** **ON** *(masks Wi-Fi keys, VPN private keys, and passwords in API reads with zero impact on the integration)*
   - **Read action:** `Allow` → **Read access:** `All pages`
   - **Write action (for 100% full control):** `Deny` → **Write access:** deny **User Settings**, **Access Control**, and **Backup** *(so Home Assistant can control WAN, Failover, Wi-Fi, SIM/eSIM, Data Limits, SMS, WireGuard, Firewall, Reboot, and Firmware updates, without being able to change router passwords or users)*
   - *(For read-only monitoring only: set **Write action** to `Deny` → `All pages`.)*
2. **Create a User** (e.g. `homeassistant`) with a strong password, assign it to the `api` group, and click **Save & Apply**.

---

## Initial Setup

After restarting Home Assistant, click the button below to launch the setup flow directly:

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=teltonika_rutos)

Or add it manually:

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Teltonika RutOS Manager**.
3. Enter your router details:
   - **Host:** IP address or hostname (e.g. `192.168.1.1`). Uses HTTPS by default; prefix with `http://` (e.g. `http://192.168.1.1`) for plain HTTP.
   - **Username & Password:** RutOS API credentials.
   - **Verify SSL certificate:** Leave **off** if your router uses its default self-signed certificate.

You can add **multiple RutOS routers**: every entity automatically prefixes the router's device name (`has_entity_name = True`) so entity IDs stay clean and collision-free.

### Reconfiguring Host or Password

If your router's IP address or password changes, click **⋮ → Reconfigure** on the integration entry to update connection details without losing your entities or history. If credentials are rejected during polling, Home Assistant will automatically prompt you to **Reauthenticate**.

---

## Configuration Options

Click **Configure** on any router entry in **Settings → Devices & Services → Teltonika RutOS Manager**:

| Option | Default | Description |
| :--- | :--- | :--- |
| **Fast poll interval** | `15 s` | WAN status, Failover, CPU/RAM/Flash, GPS, and Wi-Fi Client/AP live status (`5–300 s`). |
| **Medium poll interval** | `60 s` | Modem, SIM/eSIM, Data Limits/Usage, Wi-Fi config, WireGuard, Firewall, and LAN clients (`10–600 s`). |
| **Slow poll interval** | `180 s` | SMS inbox and FOTA firmware checks (FOTA itself is throttled to every 30 min + immediately after reboot; `30–3600 s`). |
| **Captive portal probe URL** | `http://connectivitycheck.gstatic.com/generate_204` | URL expected to return HTTP `204` when online; redirects trigger Captive Portal detection. |
| **Wi-Fi scan ignore list** | *(empty)* | Comma- or semicolon-separated SSIDs to exclude from Wi-Fi scan results (e.g. your own van/home APs). |
| **Home Base latitude / longitude** | *(blank)* | Fixed reference coordinates for **GPS Distance from Home Base**. Supports decimal degrees (`.` or `,`, `+/-`, `N/S/E/W`) and DMS/DDM (`° ' "` or `° ' ''`), e.g. `48.8566`, `-33.8688`, `48.8566° N`, or `48°51'24"N`. Leave blank to measure from HA's Home Zone. |
| **Firmware update channel** | `stable` | `stable` for official RutOS releases only, or `latest` to include newest/beta builds. |
| **SMS notify recipients** | *(empty)* | Comma- or semicolon-separated `Name: +15551234567` pairs to create native `notify.*` entities. |

---

## Feature Guide

### Firmware Updates (HA Updates Screen)

Firmware updates can be installed directly from **Home Assistant's native Updates screen** (**Settings → System → Updates**) as well as from the router's Device page (`update.*_system_firmware`).

- Clicking **Install** runs the full RutOS pipeline automatically: **FOTA Download (0–85%) → Image Verification (90%) → Upgrade keeping settings (95%) → Reboot wait (98%) → Up-to-date**.
- Keeping the entity in progress through the ~3-minute reboot prevents *Update available* from reappearing while the router flashes, and automatically updates the Device Info firmware version once the router is back online.

### Multi-WAN Failover & WAN Interfaces

- **Friendly Naming:** WAN and Failover entities automatically inherit the exact interface names you configured in the RutOS WebUI.
- **Failover Ordering:** `Failover 1 - <name>`, `Failover 2 - <name>`, etc. follow your active RutOS mwan3 failover priority (ignoring load-balancing members).
- **WebUI Status Parity:** Failover status sensors report `online`, `standby`, `offline` (Failover switch ON, link down), `disabled` (Failover switch OFF), or `Unknown` (dynamic Wi-Fi interface not currently configured).
- **Failover Active WAN Attributes:** Exposes `interface`, `online_wans`, `standby_wans`, and `offline_wans` for compact dashboard cards.
- **Reordering Priority:** Use the **Failover Primary WAN** dropdown to promote any interface to #1, or call `teltonika_rutos.set_failover_order` with a comma-separated list of interface names/IDs.

### Wi-Fi Client (Dual-Band & Single-Band Catcher)

1. Press **Wi-Fi Scan Networks** (scanned networks also populate `networks` and `networks_count` attributes on **Wi-Fi Available Networks** for custom cards).
2. Choose a network from **Wi-Fi Available Networks**.
3. Enter the password in **Wi-Fi Network Password** (masked as `••••••••`, held in RAM only, and wiped automatically on connect so it is never written to Home Assistant's database), or pass it directly via the `teltonika_rutos.wifi_connect` action.
4. Press **Wi-Fi Connect to Selected Network**.
   - Automatically cleans up stale STA configs, connects to **5 GHz first and 2.4 GHz second** on dual-band networks, and enables Multi-WAN Failover on the newly created client interfaces.
   - Auto-created `wifi1`/`wifi2` WAN & Failover entities are named **`Wi-Fi 5 GHz`** and **`Wi-Fi 2.4 GHz`** and dynamically track whichever live STA interface runs on each band, even when switching between dual-band and 2.4 GHz-only networks.
5. Use **Wi-Fi Disconnect** to disable client interfaces or **Wi-Fi Forget Network** to remove saved STA entries completely.

### Cellular, SIM / eSIM & Data Limits

- **Cellular Active SIM** (`select` + `sensor`): Switch the currently active SIM slot on the fly **without** changing your router's boot **Primary SIM**. Both display friendly mobile interface names from the RutOS WebUI.
- **Cellular Primary SIM** (`select`): Sets the default boot SIM slot.
- **Cellular eSIM Profile** (`select`): Lists and activates installed eSIM profiles on eSIM-capable routers.
- **Cellular Deny Roaming `<name>`** (`switch`): Per-SIM roaming lock matching RutOS WebUI's *Deny data roaming*.
- **Data Limits:** Automatically created for every enabled data limit configured in RutOS:
  - `Cellular Data Limit <name>` (quota in MiB)
  - `Cellular Data Used <name>` (used in MiB)
  - `Cellular Data Limit Used <name>` (%, with `remaining_mib`, `period`, and `interface` attributes)
  - `Cellular Data Limit Renewal <name>` (next reset timestamp)
  - `Cellular Data Limit Reached <name>` (`binary_sensor`)
  - `Cellular Data Limit Reset <name>` (`button`, resets the router's usage counter for that interface)

### GPS & Mobile Home Zone (Campervan / RV / Boat)

- **`GPS Enabled` (`switch`):** Enables or disables the router's GNSS/GPS service (`Services → GPS → General`) for power saving when parked or privacy.
- **`GPS Fix Status`:** Verifies real fix freshness (`satellites >= 3`, immediate `No Fix` when GNSS is disabled, and detects lost signal after **3 consecutive polls with an unchanged fix timestamp** or a **30 s timeout**).
- **`GPS Location` (`device_tracker`):** Plots the router on Home Assistant's Map (`fix_live`, `altitude_m`, `satellites` attributes).
- **`GPS Auto-Update Home Zone` (`switch`, OFF by default):**
  - When turned ON, automatically calls `homeassistant.set_location` whenever you move **≥ 100 m** or your GPS elevation (rounded to 10 m) changes by **≥ 20 m**, keeping `sun`, weather, and local automations accurate as you travel.
  - Preserves your configured Home Zone radius (does not modify radius).
  - *Note:* When driving or relocating, `GPS Location` briefly shows `Away` for 15-30 seconds until `zone.home` catches up and switches back to `Home`. This is expected Home Assistant behavior.
  - *Note:* Make sure `latitude`, `longitude`, and `elevation` are **not** hardcoded under `homeassistant:` in `configuration.yaml` (UI-configured values in **Settings → System → General** work fine and update dynamically).
- **`GPS Distance from Home Base`:** Measures straight-line distance (km) from the fixed **Home Base** coordinates configured in Options (with `home_base_source: configured` vs `home_zone` in attributes).

### Live Connected Network Clients

- **`Wi-Fi AP <ssid> (<band>) Clients`:** Live count of currently associated Wi-Fi devices per AP (from `assoclist`, zero extra API calls), with `clients` (`hostname`, `ip`, `mac`, `signal`) in attributes.
- **`Network Clients Count`:** Combines live Wi-Fi AP clients + active wired LAN neighbors (`/ip_neighbors/ipv4/status`), automatically excluding stale/disconnected DHCP leases, disconnected Wi-Fi MACs, and upstream WAN gateways. Attributes include `wifi_count`, `wired_count`, `dhcp_leases_count`, and the full `clients` list.

### SMS Actions, Events & `SMS Notify`

- **Privacy-Safe Incoming SMS:** `SMS Count` exposes `message_ids`, `latest_id`, `latest_date`, and `latest_modem`, keeping SMS text and phone numbers out of HA states and Recorder history. Every new SMS also fires a `teltonika_rutos_sms_received` event.
- **Named Notifications (`SMS Notify`):** Add `Alice: +15551234567, Bob: +15559876543` in Options to create `notify.<router>_sms_notify_alice` and `notify.<router>_sms_notify_bob` entities usable with Home Assistant's standard `notify.send_message` action.
- **Admin-Only Actions (`services.yaml`):** All 5 actions require a Home Assistant **admin** user and strictly validate the target router (`ServiceValidationError` if unloaded/missing):
  - `teltonika_rutos.get_sms_messages`: returns stored SMS messages on demand (`SupportsResponse.ONLY`)
  - `teltonika_rutos.send_sms`: send an SMS to any phone number
  - `teltonika_rutos.delete_sms`: delete specific SMS IDs or clear the entire inbox (`delete_all: true`)
  - `teltonika_rutos.wifi_connect`: connect to a Wi-Fi SSID (password never stored in state)
  - `teltonika_rutos.set_failover_order`: set exact Multi-WAN failover priority order

---

## Bundled Lovelace Custom Cards (10 Cards)

Teltonika RutOS Manager automatically registers a matching **10-card native-HA Lovelace suite** with no separate HACS frontend installation or manual resource setup required. Open any dashboard, click **Edit → + Add Card**, and search for **`Teltonika RutOS`**.

> **Try all 10 cards interactively** (with Light/Dark mode, Captive Portal simulation, and complete YAML examples) in the **[Dashboard Cards & Live Demo](https://connected-van.com/docs/home-assistant-integrations/teltonika-rutos-manager/dashboard-cards)** guide.

| Card Type | Purpose |
| :--- | :--- |
| `custom:rutos-summary-card` | Compact main-dashboard overview with signal bars, per-AP status, SIM data limits, alerts, reorderable tiles, and per-tile deep-link auto-scroll |
| `custom:rutos-wifi-client-card` | Interactive Wi-Fi Catcher scanner, RAM-only password connect, Hidden SSID, Captive Portal banner, and 5 / 2.4 GHz band controls |
| `custom:rutos-wan-failover-card` | Priority-sorted Multi-WAN stack, one-tap Primary WAN (`★`), aligned WAN/Failover switches, and expandable IP/Gateway/DNS details |
| `custom:rutos-cellular-card` | Live operator/band/CA/speed, RSRP/RSRQ/RSSI/SINR quality dots, Active/Primary SIM & eSIM selectors, Data Roaming switches, and SIM Data Limit bars |
| `custom:rutos-clients-card` | Wi-Fi AP switches with live client counts plus a collapsible, per-SSID filterable connected devices list |
| `custom:rutos-vpn-card` | Dedicated multi-protocol VPN card (WireGuard, OpenVPN, Tailscale, IPsec, SSTP, ZeroTier) with toggle, traffic/IP/handshake, and Reconnect |
| `custom:rutos-firewall-card` | Port Forwarding and Firewall Traffic Rule switches with protocol/port details |
| `custom:rutos-sms-card` | Privacy-safe admin SMS inbox (backed by `get_sms_messages`), per-message delete, Delete All, and Quick Send composer |
| `custom:rutos-gps-card` | GPS fix badge, satellites, Home Base distance, coordinates copy, and configurable Map Service (Google Maps, Mapy.com, Apple Maps, OSM, Waze) |
| `custom:rutos-system-card` | Single- or multi-router CPU/RAM/Flash gauges, uptime, one-click Firmware Update, and safe Reboot |

Quick YAML example (all options are also available in the Visual Card Editor):

```yaml
type: custom:rutos-summary-card
title: Network Summary
navigation_path: /lovelace/network
```

### VPN & Firewall

- **Multi-Protocol VPN:** Automatically creates a toggle switch, live status sensor (`up`/`down`/`connecting` + traffic/IP/peer attributes), and Reconnect button for every configured **WireGuard**, **OpenVPN**, **Tailscale**, **IPsec**, **SSTP**, or **ZeroTier** instance. Unconfigured VPN protocols create zero entities and are skipped during polling.
- **Firewall:** Creates switches for configured **Firewall Port Forwards** and **Firewall Traffic Rules**.
- Built-in OpenWrt system rules (`Allow-*`) are created **disabled by default** in Home Assistant to keep your device page clean; enable any rule you need from the entity list.

---

## Example Automations

### Send an SMS alert via `SMS Notify` when primary WAN fails over to cellular

```yaml
alias: Alert when router fails over to cellular
triggers:
  - trigger: state
    entity_id: sensor.router_failover_active_wan
conditions:
  - condition: template
    value_template: "{{ 'SIM' in states('sensor.router_failover_active_wan') }}"
actions:
  - action: notify.send_message
    target:
      entity_id: notify.router_sms_notify_alice
    data:
      message: "Router failed over to {{ states('sensor.router_failover_active_wan') }}."
```

### Connect to a campground Wi-Fi via action

```yaml
action: teltonika_rutos.wifi_connect
data:
  device_id: <your_router_device_id>
  ssid: "Campground_WiFi"
  password: "secret-password"
```

---

## Performance & Disabling Unused Entities

- All requests to each router run sequentially (`Semaphore(1)`) so the RutOS web server is never overloaded.
- Disabling any entity in Home Assistant automatically **skips polling** its backing RutOS endpoint once no enabled entity needs it.
- Short-lived post-action fast-polling bursts (~25 s) give responsive UI feedback after toggling WANs, switching SIMs, or connecting to Wi-Fi without permanently increasing polling load.

---

## Troubleshooting & FAQ

- **Router unreachable / SSL errors:** Leave *Verify SSL certificate* off for self-signed router certificates. For plain HTTP, prefix Host with `http://`.
- **Two MAC addresses when using dual-band Wi-Fi Client:** Teltonika dual-band routers use separate physical radios for 2.4 GHz and 5 GHz, so each client band has its own MAC and IP, which enables simultaneous dual-band Multi-WAN Failover.
- **Newly connected Wi-Fi client briefly shows `ip: null`:** `wifi_status` polls on the fast interval (~15 s) while DHCP leases & IP neighbors poll on the medium interval (~60 s); IP and hostname populate automatically on the next medium poll.

---

## License

MIT License (see [LICENSE](LICENSE)).
