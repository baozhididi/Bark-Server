<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">Native fnOS app Bark Server · push server + self-hosted admin panel, ready out of the box, no Docker required</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.3-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## What is this

[Bark](https://github.com/Finb/Bark) is an iOS push notification tool: install the Bark app on your iPhone, fill in the server address and device key, and from then on any script can push a notification to your phone with a single HTTP request. This project packages the Bark server as a native fnOS app:

- **Native process**: bundles upstream Finb/bark-server `v2.4.1` (static x86 build with `GOAMD64=v1`; matching ARM64 build), runs directly on the NAS with no Docker layer and starts with the app
- **Self-hosted panel**: devices, keys, test pushes and request logs are all handled in the browser; no SSH tweaking
- **Scan and go**: the QR button in the panel header lets the Bark app add the server by scanning; multiple public domains can be switched
- **Secure login**: both the panel pages and the APIs require the access password, which can be changed on the settings page
- **MCP access**: built-in panel MCP service (Streamable HTTP + bearer token) lets agents such as Claude, OpenCode and Cherry Studio list devices, send pushes and read logs; the Bark-native `/mcp` endpoint is also supported

## Screenshots

> Screenshots use fictional demo data (domains, device names, keys and logs are examples).
| Desktop | Tablet | Mobile |
| --- | --- | --- |
| ![Desktop 1](assets/screenshot-desktop-1.jpg) | ![Tablet 1](assets/screenshot-tablet-1.jpg) | ![Mobile 1](assets/screenshot-mobile-1.jpg) |
| ![Desktop 2](assets/screenshot-desktop-2.jpg) | ![Tablet 2](assets/screenshot-tablet-2.jpg) | ![Mobile 2](assets/screenshot-mobile-2.jpg) |
| ![Desktop 3](assets/screenshot-desktop-3.jpg) | ![Tablet 3](assets/screenshot-tablet-3.jpg) | ![Mobile 3](assets/screenshot-mobile-3.jpg) |

## Features

**Device management**

- Devices grouped by token, so multiple keys belonging to one device stay together
- Rename devices (local alias; the token in bark.db is untouched)
- Recycle bin: keys removed in the app land in a deleted list, with one-click purge (really deletes the records)
- Tap “N keys” to see every full key in a dialog, newest first; tap to copy
- Shows each key's registration time (`YYYY.MM.DD HH:MM`)

**Test push**

- Tick devices and send a test notification; supports title, body, group, icon, sound and URL
- Button label follows your selection: “Send” for one, “Send to N devices” for several, “Send to all devices” when everything is selected
- Live notification preview (iOS style)

**Add server by QR code**

- QR button in the panel header shows the current server address; scan it with the Bark app
- Multiple domains supported: enter them comma-separated in the wizard; the QR page then shows `1` `2` `3` buttons, the selected one highlighted green, and the address below follows
- No number buttons when there is only one address

**Request log**

- Reads the bark-server log directly and shows recent push/register requests (time, method, status, latency, route, parameters)

**Settings & security**

- Panel pages and APIs require sign-in; unauthenticated access redirects to the login page or returns 401
- The settings page supports changing the access password and signing out; sign in again after a change
- The login page shows the app icon and brand
- Single toggle button switches between light and dark themes (follows system by default); responsive on mobile
- First visit recommends Image Server (push image library); once dismissed it moves into a header icon and can be reopened anytime

**MCP / Agent access**

- Panel MCP service: toggle it and manage the access token on the settings page (randomly generated, can be regenerated); requests without a valid token return 401
- Endpoint: `http(s)://<panel-address>/app/com-bark-server/mcp`, header `Authorization: Bearer <token>`
- Tools: `list_devices` (devices with full keys), `send_push` (one or more devices; title, body, Markdown, image, group, sound, level, badge, volume, etc.), `get_push_logs`, `rename_device`, `get_server_status`
- Transport: Streamable HTTP with stateless JSON responses; MCP `2024-11-05` / `2025-03-26` / `2025-06-18`
- Bark-native MCP: the push port serves `/mcp` and `/mcp/<device_key>` (`notify` tool only, no token, handy for public domains); use “Copy MCP URL” in the device keys dialog to get a key-specific URL
- Example (OpenCode; copy the URL and token from Settings → MCP service):

```json
{
  "mcp": {
    "bark": {
      "type": "remote",
      "url": "http://<NAS-IP>:28081/app/com-bark-server/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

**Install wizard**

- Push port (default `28080`) and admin panel port (default `28081`)
- Set the panel password (only on first install; upgrades keep the existing password)
- Optional public domains (comma-separated; empty uses the LAN address)
- IPv6 listening switch (off by default)

**App icon**

- App Center and desktop icons (`ICON.PNG`, `ICON_256.PNG`, `icon_64.png`, `icon_256.png`) are all 1024×1024 high-resolution PNGs, crisp on desktop and mobile and fixing blurry icons on phones

## Architecture

```
Bark App (iPhone)
      │  HTTPS  (Cloudflare Tunnel / LAN)
      ▼
fnOS app Bark Server
┌───────────────────────────────────────────────┐
│  cmd/main  start/stop bark-server + panel     │
│                                               │
│  app/bin/bark-server  ← listens on 28080      │
│        │  bark.db (bbolt)   bark.log          │
│        ▼                                      │
│  app/panel/server.py  ← listens on 28081      │
│        ├─ read bark.db (read-only parse)      │
│        ├─ read bark.log                       │
│        ├─ call local /push for test pushes    │
│        └─ MCP service /mcp (Bearer token)     │
└───────────────────────────────────────────────┘
```

## Repository layout

```
.
├── x86/                    # x86_64 source (manifest + cmd + wizard + config + app + icons)
├── arm/                    # ARM64 source (synced with x86; only platform and binary differ)
├── assets/                 # README images (icon.png is the 1024×1024 app icon)
├── fetch-deps.sh           # download upstream Finb/bark-server binaries (x86 / arm)
├── preflight.sh            # pre-build self-check script
├── CHANGELOG.md
├── README.md               # 简体中文
├── README.en.md            # English
├── README.zh-TW.md         # 繁體中文
└── README.ja.md            # 日本語
```

One architecture directory (`x86/` or `arm/`):

```
x86/ (or arm/)
├── manifest                # fnOS app manifest (platform = x86 / arm)
├── ICON.PNG / ICON_256.PNG # app icons (1024×1024 high-resolution)
├── cmd/                    # lifecycle scripts (start / stop / restart / status)
├── wizard/                 # install / config / upgrade wizards
├── config/                 # privilege and resource config
└── app/
    ├── bin/                # upstream bark-server binary (not in repo; see fetch-deps.sh)
    ├── panel/              # admin panel (Python stdlib HTTP server + single-page UI)
    └── ui/                 # desktop entry assets (images/ icons are 1024×1024 too)
```

## Installation

**App Center**: once listed, search for “Bark Server” and install.

**Manual install**: download the package for your architecture (`com.bark.server_1.0.3_x86.fpk` or `com.bark.server_1.0.3_arm.fpk`) from [Releases](https://github.com/baozhididi/Bark-Server/releases), then use fnOS App Center → manual install.

1. In the wizard, fill in the push port (default `28080`) and panel port (default `28081`), set the panel password, enter optional public domains and enable IPv6 listening if needed (off by default)
2. Open the panel and sign in with the access password
3. Tap the QR button in the header and scan it with the Bark app to add the server

> The panel password is set only during the first install; upgrades keep it unchanged. Change it on the settings page after signing in.

## Configuration

| Item | Default | Description |
| --- | --- | --- |
| Bark push port | 28080 | Port used by the phone app and push requests |
| Panel port | 28081 | Port used by the browser to open the panel |
| Panel password | set at install | Required to sign in to the panel and call the management APIs; changeable on the settings page |
| Public domain | empty | Used to build the QR address; separate multiple domains with commas; empty means LAN address |
| IPv6 listening | off | Off: the push service listens on IPv4 only; on: also listens on IPv6 |
| MCP service | on | Panel MCP uses a random bearer token; toggle or regenerate it on the settings page. Bark-native `/mcp` needs no token |

Change ports / IPv6 listening: run the wizard again from fnOS app settings (`wizard/config`).
Change password: open the panel → Settings (top right) → “Change access password”; sign in again afterwards.
Change domains: same place, or directly in the panel's QR dialog.

## Data locations

| Item | Path |
| --- | --- |
| Data directory (database, logs, settings, etc.) | `/vol1/@appdata/com.bark.server/` |
| Program directory | `/vol1/@appcenter/com.bark.server/` |
| Database (devices and keys) | `/vol1/@appdata/com.bark.server/bark.db` |
| Desktop entry | `/app/com-bark-server` |
| Push port / panel port | `28080` / `28081` (changeable in the wizard) |

Main files in the data directory:

| File | Purpose |
| --- | --- |
| `bark.db` | bark-server's bbolt database (devices + keys) |
| `bark.log` | bark-server runtime log |
| `panel.log` / `panel.pid` | Panel log and process id |
| `settings.json` | Public addresses saved by the panel (`public_url` / `public_urls`) |
| `ports.conf` | Saved ports |
| `aliases.json` | Device aliases |
| `panel_password.conf` | Panel password (mode 600) |
| `mcp.json` | Panel MCP switch and access token (mode 600) |
| `ipv6.conf` | Saved IPv6 listening switch |
| `promo_seen` | Whether the recommendation dialog was seen |

None of this data lives in the source or in the repository.

## Development & build

The repository does not include the upstream bark-server binary. Run `fetch-deps.sh` first to download the official release binaries (default `v2.4.1`):

```bash
# 1. Download upstream Finb/bark-server binaries into x86/app/bin and arm/app/bin
bash fetch-deps.sh          # or pick a version: bash fetch-deps.sh 2.4.2

# 2. Copy each architecture directory to a temp working directory
cp -a x86 /tmp/bark-build-x86
cp -a arm /tmp/bark-build-arm

# 3. Run the pre-build self-check
./preflight.sh /tmp/bark-build-x86
./preflight.sh /tmp/bark-build-arm

# 4. Pack (signed by fnpack)
cd /tmp/bark-build-x86 && fnpack build
cd /tmp/bark-build-arm && fnpack build

# Output: com.bark.server_1.0.3_x86.fpk / com.bark.server_1.0.3_arm.fpk
```

Both `x86_64` and `ARM64` are provided (`platform = x86 / arm` in the manifest). `fetch-deps.sh` downloads the official Finb/bark-server `v2.4.1` release binaries (x86: `bark-server_linux_amd64`, ARM64: `bark-server_linux_armv8`); the x86 binary in the release package is built statically with `GOAMD64=v1` to avoid Illegal instruction on CPUs without AVX. `preflight.sh` checks for `__pycache__` / `.pyc`, runtime data, leftover comments, a private-terms list (kept outside the repo as `.private-patterns`, selectable with `BARK_PATTERNS_FILE`), and IP / email / token-like strings.

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Credits & disclaimer

- [Finb/bark-server](https://github.com/Finb/bark-server): push server
- [Finb/Bark](https://github.com/Finb/Bark): iOS client
- [node-qrcode](https://github.com/soldair/node-qrcode): QR generation (bundled in the panel)
- The Bark server, client and related trademarks belong to their respective authors; this is a third-party fnOS package and self-hosted panel, not affiliated with the upstream authors
- Repository: [github.com/baozhididi/Bark-Server](https://github.com/baozhididi/Bark-Server)
