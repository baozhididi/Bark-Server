<p align="center">
  <img src="assets/icon.png" width="128" alt="Bark Server">
</p>

<h1 align="center">Bark Server</h1>

<p align="center">Native fnOS app Bark Server · push server + self-hosted admin panel, ready out of the box, no Docker required</p>

<p align="center">
  <img src="https://img.shields.io/badge/fnOS-App-0ea5e9?style=flat-square" alt="fnOS">
  <img src="https://img.shields.io/badge/platform-x86__64%20%7C%20ARM64-22c55e?style=flat-square" alt="platform">
  <img src="https://img.shields.io/badge/version-1.0.2-34d399?style=flat-square" alt="version">
  <img src="https://img.shields.io/badge/runtime-native%20process-8b5cf6?style=flat-square" alt="runtime">
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <b>English</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.ja.md">日本語</a>
</p>

## What is this

[Bark](https://github.com/Finb/Bark) is an iOS push notification tool: install the Bark app on your iPhone, fill in the server address and device key, and from then on any script can push a notification to your phone with a single HTTP request.

This project packages that server as a fnOS app:

- **Native process** — bark-server runs directly on the NAS, no Docker layer, starts with the app on boot
- **Built-in panel** — devices, keys, pushes and logs are all handled in the browser; no SSH tweaking
- **Guided install** — choose ports, set a panel password and an optional public domain during setup; scan a QR code to add the server on your phone

## Features

**Device management**
- Devices grouped by token, so multiple keys belonging to one device stay together
- Rename devices (local alias; the token in bark.db is untouched)
- Recycle bin: keys removed in the app land in a deleted list, with one-click purge (really deletes the records)
- Tap 「N keys」 to see every full key in a dialog, newest first; tap to copy
- Shows each key's registration time (`YYYY.MM.DD HH:MM`)

**Test push**
- Tick devices and send a test notification; supports title, body, group, icon, sound and URL
- Button label follows your selection: 「Send」 for one, 「Send to N devices」 for several, 「Send to all devices」 when everything is selected
- Live notification preview (iOS style)

**Add server by QR code**
- QR button in the panel header shows the current server address; scan it with the Bark app
- Multiple domains supported: enter them comma-separated in the wizard; the QR page then shows `1` `2` `3` buttons, the selected one highlighted green, and the address below follows
- No number buttons when there is only one address

**Request log**
- Reads the bark-server log directly and shows recent push/register requests (time, method, status, latency, route, parameters)

**Other**
- First visit recommends Image Server (push image library); once dismissed it moves into a header icon and can be reopened anytime
- Light / dark / auto themes
- Responsive on mobile
- Install wizard: ports + panel password + optional Cloudflare Tunnel domain (leave empty to use the LAN address) + IPv6 listening switch (off by default)
- Panel login protection: both the panel pages and the APIs require the password; it is stored in the app data directory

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
│        └─ call local /push for test pushes    │
└───────────────────────────────────────────────┘
```

## Repository layout

```
.
├── x86/                    # x86_64 source (manifest + cmd + wizard + app + icons)
├── arm/                    # ARM64 source (synced with x86; only platform and binary differ)
├── preflight.sh            # pre-build self-check script
├── assets/                 # images used by README
├── CHANGELOG.md
├── README.md
└── README.en.md
```

One architecture directory (`x86/` or `arm/`):

```
x86/
├── manifest                # fnOS app manifest (version, ports, maintainer)
├── ICON.PNG / ICON_256.PNG # desktop icons (64 / 256, rounded transparent PNG)
├── cmd/                    # lifecycle scripts: start/stop/status, install/upgrade/config callbacks
├── wizard/                 # install / config / upgrade wizards
├── config/                 # privilege and resource config
└── app/
    ├── bin/bark-server     # upstream Finb/bark-server binary
    ├── panel/              # admin panel (Python stdlib HTTP server + single-page UI)
    └── ui/                 # desktop UI assets
```

## Installation

**App Center**: once listed, search for “Bark Server” and install.

**Manual install**: download the `.fpk` for your architecture from [Releases](https://github.com/baozhididi/Bark-Server/releases) first.

1. fnOS App Center → manual install, pick the downloaded `.fpk`
2. Fill in ports (default `28080` push / `28081` panel), set a panel password, enter an optional public domain, and enable IPv6 listening if needed (off by default)
3. Open the panel, tap the QR button in the header, scan with the Bark app

## Configuration

| Item | Default | Description |
| --- | --- | --- |
| Bark push port | 28080 | Port used by the phone app and push requests |
| Panel port | 28081 | Port used by the browser to open the panel |
| Panel password | set at install | Required to sign in to the panel and call the management APIs; changeable in the panel |
| Public domain | empty | Used to build the QR address; separate multiple domains with commas; empty means LAN address |
| IPv6 listening | off | Off: the push service listens on IPv4 only; on: also listens on IPv6 |

Change ports / IPv6 listening: run the wizard again from fnOS app settings (`wizard/config`).
Change password: sign in to the panel and click the key icon ("change password") in the top-right corner; you will need to sign in again afterwards.
Change domains: same place, or directly in the panel's QR dialog.

## Development & build

```bash
# 1. Copy one architecture directory to a temp folder and edit the copy, never the baseline
cp -a x86 /tmp/bark-build

# 2. Self-check (must pass)
./preflight.sh /tmp/bark-build

# 3. Sign and pack
cd /tmp/bark-build && fnpack build

# 4. Uninstall old → install new → verify in the panel
```

What `preflight.sh` checks: `__pycache__` / `.pyc`, runtime data (`bark.db`, `settings.json`, `public_domain.conf`, logs…), leftover comments, and IP / email / token-like secrets.

## Runtime data

All kept in the app's `TRIM_PKGVAR` directory (`/vol1/@appdata/com.bark.server/`):

| File | Purpose |
| --- | --- |
| `bark.db` | bark-server's bbolt database (devices + keys) |
| `bark.log` | bark-server runtime log |
| `panel.log` | panel log |
| `settings.json` | public addresses saved by the panel (`public_url` / `public_urls`) |
| `ports.conf` | saved ports |
| `aliases.json` | device aliases |
| `promo_seen` | whether the recommendation dialog was seen |
| `panel_password.conf` | panel password (mode 600) |
| `ipv6.conf` | saved IPv6 listening switch |

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## Credits

- [Finb/bark-server](https://github.com/Finb/bark-server): the server
- [Finb/Bark](https://github.com/Finb/Bark): the iOS client
- [node-qrcode](https://github.com/soldair/node-qrcode): QR generation (bundled in the panel)
- fnOS App Center for the FPK specification and packaging tools

## Related

- Image Server: push image library (recommended alongside this app in the panel)
