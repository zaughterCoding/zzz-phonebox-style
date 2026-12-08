<div align="center">

<img src="docs/images/logo.png" width="164" alt="zzz-phonebox-style logo">

# zzz-phonebox-style

**Turn a spare landscape Android phone into a New-Eridu-style side screen for your AI workstation**

Cassette futurism × acid street style · a 4-page full-screen theme for [PhoneBox](https://github.com/ersinkoc/phonebox)

<p>
  <a href="README.md">简体中文</a> &nbsp;·&nbsp; <a href="README.en.md"><b>English</b></a>
</p>

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-D8FA00?style=for-the-badge&labelColor=0B0B0D" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-D8FA00?style=for-the-badge&labelColor=0B0B0D&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Bridge-Zero%20Deps-10C9A0?style=for-the-badge&labelColor=0B0B0D" alt="Zero Deps">
  <img src="https://img.shields.io/badge/Tests-64%20Passed-B86BFF?style=for-the-badge&labelColor=0B0B0D" alt="64 Offline Tests">
  <img src="https://img.shields.io/badge/Target-Android%20Landscape-FF8A3D?style=for-the-badge&labelColor=0B0B0D&logo=android&logoColor=white" alt="Android Landscape">
</p>

<p>
  <a href="#-live-preview-gallery">Preview</a> &nbsp;·&nbsp;
  <a href="#-key-features">Features</a> &nbsp;·&nbsp;
  <a href="#-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#-quick-start-5-minutes">Quick Start</a> &nbsp;·&nbsp;
  <a href="#-detailed-guide">Guide</a> &nbsp;·&nbsp;
  <a href="#-design-system--customization">Design System</a> &nbsp;·&nbsp;
  <a href="#-troubleshooting">FAQ</a>
</p>

<br>

<img src="docs/images/overview.jpg" alt="zzz-phonebox-style 4-page live overview: Home / Quotas / Music / Work" width="100%">

<sub>▲ Live preview overview: <b>01 Home Terminal</b> · <b>02 Squad Quotas</b> · <b>03 Record Shop (NetEase Music)</b> · <b>04 HDD Quest Board</b></sub>

</div>

<br>

> [!NOTE]
> **Disclaimer & Asset Notice**
> - This is an **unofficial fan-style theme** inspired by the UI of *Zenless Zone Zero*. It is not affiliated with miHoYo / HoYoverse.
> - The repository ships **no** official game art or commercial fonts (default characters, posters, and shop backgrounds are original SVGs; the project icon is fan art and the game logo/trademarks shown in it belong to HoYoverse).
> - The screenshots below show the live theme running with a private, git-ignored local asset library (`local-assets/`) and a real NetEase playlist. Without private assets, every widget falls back cleanly to the bundled original SVG placeholders.
> - Default UI copy is Chinese; page titles, agent names, and playlist tab labels can be customized in `theme.config.json`.

---

## ✨ Key Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🎞️ 4 Full-Screen Landscape Pages</h3>
      Crafted for PhoneBox's <b>12×6 landscape grid</b>: Home Terminal, Combat-HUD Quota Gauges, 6-Disc Record Shop, and HDD Quest Board — readable from across the desk and touch-friendly.
    </td>
    <td width="50%" valign="top">
      <h3>⚡ 3-Agent AI Quota HUD</h3>
      Tracks <b>Gemini (Antigravity)</b>, <b>GPT (Codex)</b>, and <b>Claude</b> side by side: 5-hour session quota maps to the "HP" bar and 7-day weekly quota to the "Energy" bar, alerting below 20% with automatic lead-rotation hints.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>💿 NetEase 6-Disc Music Deck</h3>
      Local QR / Cookie setup wizard, dual playlists (shuffle 6-slot & sequential ±3-slot), CDN-normalized cover cache and audio stream proxy, cross-rebuild resume, and phone or PC (<code>mpv</code>) playback.
    </td>
    <td width="50%" valign="top">
      <h3>📋 HDD AI Quest Board</h3>
      Merges PhoneBox <code>work</code> sessions with script/hook push updates (stage, step progress, severity) and drives a live status banner across <b>IDLE / RUNNING / ACTION / ERROR</b>.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔋 ADB Battery & Quota Fallback</h3>
      Reads Android battery level via ADB as your Home <code>Lv.</code> badge (with charging and low-battery states), and falls back to the local <code>agy</code> CLI when PhoneBox has no Antigravity quota data.
    </td>
    <td width="50%" valign="top">
      <h3>🪶 Zero Dependencies & Graceful Fallback</h3>
      Both the builder and <code>zzz-bridge</code> rely solely on the <b>Python 3.9+ standard library</b> (no <code>pip install</code>). When offline, images fall back to placeholders and the Music page enters offline preview, retrying every 10 s.
    </td>
  </tr>
</table>

---

## 🖼️ Live Preview Gallery

### Four Core Pages

| # | Page | Highlights |
|:---:|---|---|
| **01** | **ZZZ Home** · New Eridu Terminal | Rotating artwork stage, user pill (`Lv.` = ADB battery), 3 AI quota pills, monthly check-in ticket clock, weather card, bottom navigation dock |
| **02** | **ZZZ Quotas** · Squad Energy HUD | Combat-HUD 5h HP + 7d Energy bars, 3 slanted agent stands, reset countdowns, automatic lead-rotation hint, Eous Bangboo frame |
| **03** | **ZZZ Music** · Record Shop | Record shop scene on the left, dual-tab tuner on the right (`night` shuffle ×6 / `fav` order ±3), spinning center turntable & transport |
| **04** | **ZZZ Work** · HDD Quest Board | Priority status banner, operator/objective summary, per-agent stage/elapsed/progress rows, bottom squad status strip |

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/home.jpg" alt="ZZZ Home Terminal">
      <br><sub><b>01 · ZZZ Home</b>: Monthly ticket clock & weather on the left, full-bleed rotating artwork on the right, live battery level & quota pills up top</sub>
    </td>
    <td width="50%">
      <img src="docs/images/quotas.jpg" alt="ZZZ Quotas Squad HUD">
      <br><sub><b>02 · ZZZ Quotas</b>: Combat-HUD 5h/7d gauges, slanted character stands, reset countdowns, and auto-route recommendation</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/images/music.jpg" alt="ZZZ Music Record Shop">
      <br><sub><b>03 · ZZZ Music</b>: Live NetEase playlist with deduplicated local cover cache; tap any outer disc to switch tracks immediately</sub>
    </td>
    <td width="50%">
      <img src="docs/images/work.jpg" alt="ZZZ Work HDD Quest Board">
      <br><sub><b>04 · ZZZ Work</b>: When Claude waits for review, the header flips to an orange <code>ACTION</code> banner with live task progress rows</sub>
    </td>
  </tr>
</table>

### Dynamic States & Workbench

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/quotas-low.jpg" alt="Low quota alert state">
      <br><sub><b>Low-Quota Alert (&lt;20%)</b>: Cards and HUD gauges switch to high-visibility orange-red alert styling with rotation cues</sub>
    </td>
    <td width="50%">
      <img src="docs/images/work-running.jpg" alt="All running state">
      <br><sub><b>Active Run (RUNNING)</b>: Golden animated banner with live per-agent progress bars when agents are actively working</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/images/work-error.jpg" alt="Error banner state">
      <br><sub><b>Failure Alert (ERROR)</b>: Any agent reporting <code>error</code> triggers a crimson header banner and highlights the failing task</sub>
    </td>
    <td width="50%">
      <img src="docs/images/preview.jpg" alt="Desktop preview workbench">
      <br><sub><b>Desktop Workbench (/preview/)</b>: Replicates PhoneBox's 12×6 grid & sandbox protocol with toolbar switches for testing every state</sub>
    </td>
  </tr>
</table>

---

## 🏗️ Architecture

<div align="center">
  <img src="docs/images/architecture.svg" alt="zzz-phonebox-style System Architecture" width="100%">
</div>

<br>

- **Host Data Layer (PhoneBox Agent `:8765`)**: Pushes live `quotas`, `work`, `push`, and `weather` streams into each sandboxed iframe via `window.phonebox.on(...)`.
- **Local Bridge Layer (`zzz-bridge` `:37280`)**: Because PhoneBox Custom HTML widgets run inside `sandbox="allow-scripts"` `srcdoc` iframes (opaque origin, no `localStorage`, no relative paths), `scripts/bridge.py` serves assets, OFL fonts, ADB battery telemetry, Antigravity quota fallback, NetEase queue/cover-cache/stream proxy, and the desktop preview with `CORS *` + `Private-Network` headers.
- **Static Builder (`scripts/build.py`)**: Injects `tokens.css`, `base.css`, `zzz-core.js`, and `theme.config.json` into every widget's `<!--ZZZ:HEAD-->` marker to produce an import-ready `dist/zzz-pages.json`.

---

## 📋 Requirements

| Tier | Component | Purpose |
|---|---|---|
| **Required** | Landscape Android phone + [PhoneBox](https://github.com/ersinkoc/phonebox) | Desktop PhoneBox agent running (default `http://127.0.0.1:8765`) |
| **Required** | Python **3.9+** | Standard library only for build & bridge — no `pip install` |
| **Optional** | [ADB (platform-tools)](https://developer.android.com/tools/releases/platform-tools) | USB `adb reverse` forwarding and phone battery telemetry |
| **Optional** | [Node.js 18+](https://nodejs.org) | Local `NeteaseCloudMusicApi` sidecar (required for NetEase Music) |
| **Optional** | [mpv](https://mpv.io) | Play audio on PC (`MUSIC_ENGINE=pc`) while using the phone as a remote |
| **Optional** | Antigravity CLI (`agy`) | Fallback provider when PhoneBox has no Antigravity quota data |

---

## 🚀 Quick Start (5 Minutes)

### 1. Clone & Copy Configs

<details open>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
git clone https://github.com/zaughterCoding/zzz-phonebox-style.git
cd zzz-phonebox-style
Copy-Item theme.config.example.json theme.config.json
Copy-Item .env.example .env
```

</details>

<details>
<summary><b>macOS / Linux (Bash / Zsh)</b></summary>

```bash
git clone https://github.com/zaughterCoding/zzz-phonebox-style.git
cd zzz-phonebox-style
cp theme.config.example.json theme.config.json
cp .env.example .env
```

</details>

### 2. Add Your Private Assets (Optional · Not Included)

> [!IMPORTANT]
> This repository does **not** ship any Zenless Zone Zero mindscape art, character portraits, check-in tickets or scene backgrounds (all rights belong to HoYoverse). The full look in the screenshots comes from the author's private `local-assets/` library, which is git-ignored and **never distributed**.
> Everything builds and runs without it — each widget falls back to the bundled original SVG placeholders.

To get the full look, **source the art yourself** — for example, players share mindscape / ticket collections on communities such as bilibili, or take your own in-game screenshots — follow the source's terms, keep it for personal use and do not redistribute. Then create `local-assets/` in the repo root and drop files in as follows:

| Asset | Path | Naming & notes |
|---|---|---|
| **Mindscapes** (Home backdrop) | `local-assets/mindscapes2/` or `local-assets/mindscapes/` | Any image file name (png / jpg / webp …), rotated in file-name order; `mindscapes2/` wins when non-empty |
| **Monthly check-in tickets** (Home clock) | `local-assets/check-in-tickets-v2/` | File name must contain an **English month + year**, e.g. `Inter-Knot Membership Ticket December 2025.png`; newest year wins per month |
| **AI agent portraits** | `local-assets/agents/naigimi.jpg` · `gpt.jpg` · `claude.jpg` | Gemini / GPT / Claude, used on Quotas, Work and the top-bar capsules |
| **Home user avatar** | `local-assets/ui/avatar-user.png` | Operator capsule on the Home page |
| **Bangboo Eous frame** | `local-assets/ui/eous-portrait.png` (fallback `avatar-eous.png`) | Bangboo showcase on the Quotas page |
| **Record store backdrop** | `local-assets/music/elfy-shop-bg.jpg` (fallback `shop-bardic-needle.png`) | Left-half shop scene on the Music page |
| **Work scene image** | `local-assets/work/sixth-street-station.png` (fallback `sixth-street.png` / `poi-hdd.png`) | Banner background on the Work page |

Example layout:

```text
local-assets/
├─ mindscapes2/           01 - Anby Demara.png  02 - Billy Kid.png  ...
├─ check-in-tickets-v2/   Inter-Knot Membership Ticket January 2026.png  ...
├─ agents/                naigimi.jpg  gpt.jpg  claude.jpg
├─ ui/                    avatar-user.png  eous-portrait.png  avatar-eous.png
├─ music/                 elfy-shop-bg.jpg
└─ work/                  sixth-street-station.png
```

> [!TIP]
> Every item is **optional** — only the missing ones fall back. To use your own file names or paths, edit the matching candidate arrays in `theme.config.json` (see [Replacing Portraits, Artwork & Backgrounds](#replacing-portraits-artwork--backgrounds) below). `local-assets/.cover-cache/` is the NetEase cover cache and is created automatically by the bridge.

### 3. Fetch Fonts, Build & Preview

```powershell
# 1) Download open-source fonts (optional, ~1 MB, SIL OFL)
python scripts/fetch-fonts.py

# 2) Build the PhoneBox bundle -> dist/zzz-pages.json
python scripts/build.py

# 3) Start the bridge with mock songs (omit --mock for NetEase)
python scripts/bridge.py --mock
```

Open **<http://127.0.0.1:37280/preview/>** in your desktop browser to explore all 4 pages and test every alert state, then follow the guide below to import into PhoneBox.

---

## 📖 Detailed Guide

### 1. Build Options & Desktop Preview

`scripts/build.py` reads `theme.config.json` and writes:

| Artifact | Purpose |
|---|---|
| `dist/zzz-pages.json` | All 4 pages bundled for PhoneBox import |
| `dist/pages/<page>.json` | Individual page bundles when importing a single page |
| `dist/widgets/*.html` | Standalone widget pages for direct browser debugging (auto-mocked) |

Common flags:

```powershell
python scripts/build.py --bridge http://192.168.1.20:37280   # Bridge URL reachable from phone (Wi-Fi mode)
python scripts/build.py --config my.theme.json               # Alternate config file
python scripts/build.py --inline                             # Embed inlineAssets as base64 data URIs
```

> [!TIP]
> Jump straight to any page via `/preview/#1`–`#4`. After editing `src/` or `theme.config.json`, re-run `python scripts/build.py` and reload the preview — **no bridge restart required**.

---

### 2. Import into PhoneBox

1. Open PhoneBox settings at <http://127.0.0.1:8765> → **Pages** → **Import**, and pick `dist/zzz-pages.json`.
2. When prompted that the file contains Custom HTML, **click OK** (Cancel strips widget HTML to blank).
3. Choose **Replace all pages** or **Append**, then click **Save**.

> [!IMPORTANT]
> Cross-page navigation resolves by **page title** (e.g. `phonebox.goto('ZZZ Quotas')`), since PhoneBox regenerates page IDs on import. If you rename a page inside PhoneBox, update `pages` in `theme.config.json`, rebuild, and re-import.

---

### 3. Connect the Phone to the Bridge

Widgets on the phone fetch assets, fonts, and music from `zzz-bridge` (default port `37280`):

<details open>
<summary><b>Option A: USB Forwarding (Recommended · Most Reliable)</b></summary>

1. Enable **USB debugging** on the phone and authorize this computer.
2. Start the watcher script (automatically restores forwarding if the cable reconnects):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch
   ```
   Use `scripts/adb-reverse.sh` on macOS / Linux; pass `-Adb <path>` if `adb` is not on `PATH`.
3. Keep the default `"bridge": "http://127.0.0.1:37280"` in `theme.config.json`.

</details>

<details>
<summary><b>Option B: Wi-Fi LAN</b></summary>

1. Set `BRIDGE_HOST=0.0.0.0` in `.env` and allow inbound TCP `37280` in your firewall.
2. Rebuild with your PC's LAN IP (e.g. `192.168.1.20`) and re-import:
   ```powershell
   python scripts/build.py --bridge http://192.168.1.20:37280
   ```
3. > Listening on `0.0.0.0` exposes playback controls and `assets/` on your LAN; use only on trusted networks.

</details>

**Verify**: Open `http://127.0.0.1:37280/healthz` (or your LAN IP) in the phone's browser and confirm `{"ok": true, ...}`.

---

### 4. NetEase Cloud Music

<img src="docs/images/ncm-setup.jpg" alt="NetEase Cloud Music local setup wizard" align="right" width="340">

1. **Install local API dependencies once (Node.js 18+)**:
   ```powershell
   cd scripts/ncm-api
   npm install
   cd ../..
   ```
   Dependencies stay inside `scripts/ncm-api/node_modules/`.

2. **Start the bridge without `--mock`**:
   ```powershell
   python scripts/bridge.py
   ```
   The bridge automatically starts and manages `NeteaseCloudMusicApi` on `127.0.0.1:3000` (or reuses an existing compatible service).

3. **Open the local setup wizard** at <http://127.0.0.1:37280/ncm/setup> (or click **🎵 网易云配置** in the preview toolbar):
   - **01 Sign in**: Scan the QR code with the NetEase Music app, or expand the fallback section to paste your browser's `MUSIC_U` cookie.
   - **02 Choose playlists**: Fetch your playlists to pick *night* (shuffle) and *fav* (sequential), or paste playlist IDs / share URLs. Leaving *fav* blank defaults to your liked songs.
   - **03 Playback options**: Select audio quality (`standard` / `higher` / `exhigh` / `lossless`) and output engine (`phone` / `pc`), then save to reload immediately.

> 🔒 Login cookies live exclusively in git-ignored `.env` on your PC and are never sent to the browser or phone. `/ncm/setup` and `/ncm/api/*` enforce loopback-only access.

<br clear="right">

**Playback & Caching Architecture**

| Feature | Behavior |
|---|---|
| **Night playlist (shuffle)** | Picks random tracks avoiding recent history; outer 6 slots offer 6 random tracks on tap |
| **Fav playlist (in order)** | Loops sequentially; left slots `-1/-2/-3` and right slots `+1/+2/+3` slide along with playback |
| **State persistence** | Queue & position persist in `scripts/zzz_bridge/.state.json` across screen rotations and widget rebuilds |
| **Normalized cover cache** | Normalizes rotating `p1–p4.music.126.net` hosts into deduplicated `local-assets/.cover-cache` files, serves versioned `/music/cover/<id>?v=<hash>` URLs, validates image signatures, writes atomically, and prunes orphaned files on clean reloads |
| **Audio proxy & fallback** | Proxies `Range`-capable audio via `/music/stream/<id>` with 5-minute URL caching; skips region/VIP 30 s trials automatically |
| **Audio output** | `MUSIC_ENGINE=phone` (default) plays on the phone/Bluetooth; `MUSIC_ENGINE=pc` (or `--pc`) plays via `mpv` on PC (*note: mpv IPC engine is not yet end-to-end verified on a machine with mpv installed*) |

---

### 5. Report AI Task Progress (Hooks & Webhooks)

The Work page merges PhoneBox `work` sessions with push updates under `zzz-task-<agent>` (higher priority; ignored after `work.staleMinutes` of inactivity).

**Using `push-task.py`** (`<agent>`: `antigravity`/`gemini`, `codex`/`gpt`, `claude`):

```powershell
python scripts/push-task.py codex "Running tests" --step 2 --total 4 --start
python scripts/push-task.py gemini "Plan complete" --level ok
python scripts/push-task.py claude "Awaiting review" --level waiting --project zzz-theme
python scripts/push-task.py codex "Build failed: 2 tests" --level error
python scripts/push-task.py codex --clear
```

**Or directly via PhoneBox Webhook**:

```bash
curl -X POST "http://127.0.0.1:8765/api/push/zzz-task-codex?ttl=3600" \
  -H "Content-Type: application/json" \
  -d '{"value":"Running tests","step":2,"total":4,"level":"running","project":"api"}'
```

| Field | Required | Meaning |
|---|:---:|---|
| `value` | ✅ | Stage summary text |
| `step` / `total` | — | Step counter (e.g. `2 / 4`) |
| `progress` | — | `0–1` or `0–100` when no step count is given |
| `level` | — | `ok` / `running` / `waiting` / `warn` / `error` |
| `project` | — | Project label shown beneath the agent name |
| `startedAt` | — | Millisecond timestamp for elapsed timer (`--start` sets now) |

> [!TIP]
> **Banner priority**: `ERROR` (red) > `ACTION` (orange) > `RUNNING` (amber-gold) > `IDLE`. Wire `push-task.py` into Claude Code / Codex hooks or CI scripts for real-time desk alerts. From remote hosts, post to `https://<PC>:8766` using `PHONEBOX_WEBHOOK_KEY`.

---

## 🎨 Design System & Customization

### Visual Tokens (Edit Once, Apply Everywhere)

All colors, strokes, skew angles, HUD gradients, and fonts live in [`src/shared/tokens.css`](src/shared/tokens.css). Edit any variable and re-run `python scripts/build.py`:

<div align="center">
  <img src="docs/images/design-tokens.svg" alt="ZZZ PhoneBox Visual Design Tokens" width="100%">
</div>

### Replacing Portraits, Artwork & Backgrounds

Drop files into `assets/` (non-SVG media is git-ignored) and list fallback paths in priority order inside `theme.config.json` — **the first file that loads wins**:

```jsonc
"agents": {
  "claude": {
    "avatar": ["agents/claude.webm", "agents/claude-normal.jpeg", "agents/claude.svg"]
  }
}
```

| Format | Rendered As | Where Used |
|---|---|---|
| `.png .jpg .jpeg .webp .gif .apng .svg` | `<img>` | `agents.<key>.avatar` / `hudAvatar` / `workAvatar`, `music.shopBg`, `work.bannerBg` |
| `.webm .mp4` | Muted looping `<video>` | Transparent WebM animated portraits or ambient backdrops |
| `.json` | Lottie animation | Place `lottie.min.js` in `assets/vendor/` |
| `local-assets/mindscapes2/` (or `mindscapes/`) | Rotating backdrop | Full-bleed Home artwork every `home.mindscapeSeconds` (falls back to `home.posters`) |
| `local-assets/check-in-tickets-v2/` | Monthly ticket clock | Matches English month + newest year in filename (e.g. `December 2026.png`) |

> `local-assets/` is your **private, git-ignored material library** served at `/local-assets/<path>`. Never commit copyrighted assets to a public repo.

---

## ⚙️ Configuration Reference

<details>
<summary><b><code>theme.config.json</code> Key Fields</b></summary>

| Field | Default | Meaning |
|---|---|---|
| `bridge` | `http://127.0.0.1:37280` | Bridge URL as seen by the phone (`--bridge` overrides) |
| `pages.*` | `ZZZ Home`, etc. | Page titles used for `phonebox.goto()` navigation |
| `quotaWindow` | `shortest` | Primary quota window: `shortest`, `weekly`, or a label substring |
| `agents.<key>` | `gemini` / `gpt` / `claude` | Display label, subtitle, and 3 avatar fallback lists |
| `home.operator` / `home.avatar` | `Zaughter` | Operator pill name and avatar on Home |
| `home.mindscapeSeconds` | `15` | Artwork rotation interval (seconds) |
| `music.tabs` | Night / Fav labels | Playlist tab titles on Music page |
| `quotas.lead` / `quotas.threshold` | `gemini` / `30` | Lead agent and remaining-% threshold for rotation hints |
| `work.pushPrefix` / `work.staleMinutes` | `zzz-task-` / `30` | Push key prefix and staleness window |
| `inlineAssets` | `[]` | Small images embedded when running `build.py --inline` |

</details>

<details>
<summary><b><code>.env</code> Variables & CLI Flags</b></summary>

| Variable | Default | Meaning |
|---|---|---|
| `BRIDGE_HOST` / `BRIDGE_PORT` | `127.0.0.1` / `37280` | Set `BRIDGE_HOST=0.0.0.0` for Wi-Fi mode |
| `ADB_PATH` / `AGY_PATH` | — | Explicit executable paths when not on `PATH` |
| `MUSIC_SOURCE` | `auto` | `auto` / `ncm` / `mock` |
| `MUSIC_ENGINE` / `MPV_PATH` | `phone` / `mpv` | `phone` (WebView audio) or `pc` (mpv playback) |
| `NCM_API_BASE` | `http://127.0.0.1:3000` | Compatible `NeteaseCloudMusicApi` base URL |
| `NCM_NIGHT_PLAYLIST_ID` / `NCM_FAV_PLAYLIST_ID` | — | Playlist IDs or share URLs |
| `NCM_UID` | — | NetEase UID (used for liked playlist when fav ID is empty) |
| `NCM_LEVEL` | `exhigh` | `standard` / `higher` / `exhigh` / `lossless` |
| `NCM_COOKIE` | — | Saved by the setup wizard (**secret, local only**) |
| `PHONEBOX_URL` / `PHONEBOX_WEBHOOK_KEY` | — | Target URL and webhook secret for `push-task.py` |

CLI flags (`--host`, `--port`, `--mock`, `--pc`, `--no-ncm-spawn`, `--env <path>`) override `.env`.

</details>

<details>
<summary><b><code>zzz-bridge</code> HTTP Endpoints</b></summary>

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/healthz` | Service & music source status (no secrets) |
| `GET` | `/assets/<path>`, `/local-assets/<path>` | Static & private asset serving (path-traversal safe, `Range` enabled) |
| `GET` | `/api/local-assets/mindscapes`, `/api/local-assets/tickets` | Mindscape file list & monthly ticket index |
| `GET` | `/api/phone/battery`, `/api/quotas/antigravity` | ADB phone battery & Antigravity CLI quota fallback |
| `GET` | `/music/state` | Queue, active track, disc slots & position snapshot |
| `POST` | `/music/mode?m=night\|fav`, `/music/play?id=`, `/music/next`, `/music/prev`, `/music/toggle`, `/music/reload` | Playback & queue controls |
| `GET` | `/music/cover/<id>?v=<hash>` | NetEase cover proxy with CDN-normalized disk/memory cache |
| `GET` | `/music/stream/<id>` | Audio stream proxy with `Range` support & 5-min URL cache (mock: synthesized WAV) |
| `GET` | `/preview/`, `/ncm/setup` | Desktop preview workbench & local-only NetEase wizard |

</details>

---

## ❓ Troubleshooting

<details>
<summary><b>Pages are blank after import</b></summary>

- Click **OK** on PhoneBox's Custom HTML confirmation prompt (Cancel strips widget HTML).
- Import the built bundle `dist/zzz-pages.json`, not `src/pages/*.layout.json`.

</details>

<details>
<summary><b>Only placeholder art loads, fonts look wrong, or Music stays OFFLINE</b></summary>

The phone cannot reach `zzz-bridge`:
1. Confirm `python scripts/bridge.py` is running on the PC.
2. USB mode: check `adb reverse --list` for `tcp:37280 tcp:37280`, or run `adb-reverse.ps1 -Watch`.
3. Wi-Fi mode: verify `BRIDGE_HOST=0.0.0.0`, firewall rule for TCP `37280`, and current LAN IP in `--bridge`.
4. Test `http://127.0.0.1:37280/healthz` on the phone browser; run `python scripts/fetch-fonts.py` for OFL fonts.

</details>

<details>
<summary><b>Music stays on MOCK or QR login reports abnormal environment</b></summary>

- Remove `--mock` when starting `bridge.py` and make sure `npm install` was run inside `scripts/ncm-api`.
- `MUSIC_SOURCE=auto` requires both a reachable NCM API and at least one playlist ID or UID.
- If QR login fails, expand the `MUSIC_U` cookie login option on `/ncm/setup` and paste the cookie from `music.163.com`.

</details>

<details>
<summary><b>Quotas show disconnected, Work does not update, or Home Lv. is missing</b></summary>

- **Quotas**: Check PhoneBox providers (`antigravity` / `codex` / `claude`). Pages show remaining `%` (`100 - percent`). Set `AGY_PATH` if `agy` is not on `PATH`.
- **Work**: Confirm `push-task.py` returns `HTTP 200` and updates are newer than `work.staleMinutes` (30 min).
- **Home Lv.**: Falls back from browser Battery API → PhoneBox push → ADB `/api/phone/battery` (requires USB debugging; set `ADB_PATH` if needed).

</details>

---

## 📁 Project Structure

```text
zzz-phonebox-style/
├─ theme.config.example.json    Theme config template (copy to theme.config.json, git-ignored)
├─ .env.example                 Bridge env template (copy to .env, secrets, git-ignored)
├─ src/
│  ├─ shared/                   tokens.css · base.css · zzz-core.js
│  ├─ widgets/*.html            4 Custom HTML widget sources
│  └─ pages/*.layout.json       PhoneBox 12×6 page grids
├─ scripts/
│  ├─ build.py                  Bundles dist/zzz-pages.json
│  ├─ bridge.py & zzz_bridge/   Bridge server: assets, cover cache, stream proxy, mpv, telemetry, NCM wizard
│  ├─ ncm-api/                  Local NeteaseCloudMusicApi runner (npm install once)
│  ├─ push-task.py / .sh        AI task push helper
│  ├─ adb-reverse.ps1 / .sh     USB port forwarding & auto-reconnect watcher
│  ├─ fetch-fonts.py            SIL OFL font downloader
│  └─ test_*.py                 64 offline unit tests
├─ preview/index.html           Desktop preview workbench
├─ mock/                        Sample data for desktop preview
├─ assets/                      Original SVG placeholders (your custom media is git-ignored)
├─ local-assets/                Private asset library & .cover-cache (git-ignored)
└─ docs/images/                 README screenshots, logo & architecture/token SVGs
```

---

## 🧪 Development, Testing & Security

Run the full offline unit test suite from the repo root:

```powershell
python -m unittest discover -s scripts -p "test_*.py" -v
```

**Security**:
- No real secrets, PhoneBox `config.json`, webhook tokens, or NetEase cookies are tracked in the repo.
- NetEase cookies stay inside `.env` and bridge memory only; `/healthz` and logs never echo them.
- Static routes guard against path traversal; `/ncm/setup` and `/ncm/api/*` enforce loopback-only access plus `Host` / `Origin` checks against cross-site and DNS rebinding requests.

---

## 🙏 Credits & License

- [PhoneBox](https://github.com/ersinkoc/phonebox) — Android host app & data bridge
- [`@neteasecloudmusicapienhanced/api`](https://www.npmjs.com/package/@neteasecloudmusicapienhanced/api) — local NetEase Cloud Music API
- Fonts: [Russo One](https://fonts.google.com/specimen/Russo+One) · [Chakra Petch](https://fonts.google.com/specimen/Chakra+Petch) · [JetBrains Mono](https://www.jetbrains.com/lp/mono/) (SIL OFL)
- Visual inspiration: *Zenless Zone Zero* (unofficial fan project; all trademarks belong to their respective owners).

Released under the **[MIT License](LICENSE)**. Issues and PRs are welcome!
