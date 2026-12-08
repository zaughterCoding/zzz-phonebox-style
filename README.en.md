<div align="center">

<img src="docs/images/logo.png" width="180" alt="zzz-phonebox-style logo">

# zzz-phonebox-style

**Turn a spare landscape Android phone into a New-Eridu-style side screen for your AI workstation**

Cassette futurism × acid street style · a 4-page theme for [PhoneBox](https://github.com/ersinkoc/phonebox)

[简体中文](README.md) · English

[![License: MIT](https://img.shields.io/badge/license-MIT-D8FA00?style=flat-square&labelColor=0B0B0D)](LICENSE)
![Python](https://img.shields.io/badge/python-3.9%2B-D8FA00?style=flat-square&labelColor=0B0B0D&logo=python&logoColor=white)
![Zero deps](https://img.shields.io/badge/bridge-stdlib%20only-D8FA00?style=flat-square&labelColor=0B0B0D)
![Platform](https://img.shields.io/badge/phone-Android%20landscape-D8FA00?style=flat-square&labelColor=0B0B0D&logo=android&logoColor=white)

<img src="docs/images/overview.jpg" alt="All four pages: Home / Quotas / Music / Work" width="100%">

</div>

> [!NOTE]
> This is an **unofficial fan-style theme** inspired by the UI of *Zenless Zone Zero*. It is not affiliated with miHoYo / HoYoverse.
> The widgets ship **no** official game art or fonts: characters, posters and shop backgrounds are original SVGs. The project icon is fan art; the *Zenless Zone Zero* logo shown in it and related trademarks belong to HoYoverse.
> Images and videos you drop into `assets/` are git-ignored. All screenshots here use the bundled placeholder art.
> The UI text is Chinese; labels, titles and tab names can be changed in `theme.config.json`.

---

## Contents

- [Features](#features)
- [Pages](#pages)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Guide](#guide)
  - [1. Build and preview on the desktop](#1-build-and-preview-on-the-desktop)
  - [2. Import into PhoneBox](#2-import-into-phonebox)
  - [3. Connect the phone to the bridge](#3-connect-the-phone-to-the-bridge)
  - [4. NetEase Cloud Music](#4-netease-cloud-music)
  - [5. Report AI task progress](#5-report-ai-task-progress)
  - [6. Replace characters and art](#6-replace-characters-and-art)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Project layout](#project-layout)
- [Development](#development)
- [Security](#security)
- [Credits and license](#credits-and-license)

---

## Features

- 🎞️ **Four full-screen pages**: home terminal, AI quota gauges, record shop, HDD quest board. Built for PhoneBox's 12×6 landscape grid: readable from across the desk, touch-friendly.
- ⚡ **AI quotas at a glance**: a three-agent squad, Gemini (Antigravity) / GPT (Codex) / Claude. The 5-hour quota is the "HP" bar and the 7-day quota is "energy"; cards turn to alert below 20%.
- 📋 **AI work board**: reads PhoneBox `work` sessions, plus stages, steps and progress bars you push from scripts or webhooks.
- 💿 **NetEase Cloud Music player**: QR login, two playlists (shuffle / in order), six disc slots, playback that resumes after a widget rebuild; sound from the phone or from the PC (mpv).
- 🔋 **Phone telemetry**: battery level over ADB is shown as the "Lv." number, with charging and low-battery states.
- 🎨 **One file for the whole look**: every colour, stroke, slant angle and font lives in `src/shared/tokens.css`.
- 🪶 **Zero dependencies**: the build script and bridge use only the Python 3.9+ standard library.
- 🛟 **Graceful fallback**: with the bridge offline, images fall back to placeholders and the music page shows an offline preview, retrying every 10 s.

## Pages

| | Page | What it shows |
|---|---|---|
| 🏠 | **ZZZ Home** | Rotating artwork stage, user pill (phone battery = Lv.), three AI quota pills, monthly ticket clock, weather card, navigation dock |
| ⚡ | **ZZZ Quotas** | Combat-HUD quota bars, three slanted character stands, reset countdowns, lead-agent rotation hint |
| 💿 | **ZZZ Music** | `夜鹿歌单` (night) playlist with 6 random slots, `喜爱歌单` (favourites) with 3 before / 3 after, central turntable and transport |
| 📋 | **ZZZ Work** | Status banner (IDLE / RUNNING / ACTION / ERROR) and each agent's stage and progress |

<table>
  <tr>
    <td width="50%"><img src="docs/images/home.jpg" alt="Home"><br><sub><b>Home</b>: ticket clock and weather on the left, artwork on the right</sub></td>
    <td width="50%"><img src="docs/images/quotas.jpg" alt="Quotas"><br><sub><b>Quotas</b>: HUD, squad stands and reset times</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/music.jpg" alt="Music"><br><sub><b>Music</b>: six slots around the turntable (mock songs)</sub></td>
    <td><img src="docs/images/work.jpg" alt="Work"><br><sub><b>Work</b>: Claude waiting for review → orange ACTION banner</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/quotas-low.jpg" alt="Low quota"><br><sub>Below 20% a card switches to the orange-red alert state</sub></td>
    <td><img src="docs/images/work-error.jpg" alt="Work error"><br><sub>Any agent reporting <code>error</code> → red ERROR banner</sub></td>
  </tr>
</table>

## How it works

```mermaid
flowchart LR
  subgraph P["📱 Android phone (landscape) · PhoneBox app"]
    W["4 pages<br/>Custom HTML widgets (sandboxed iframes)"]
  end
  subgraph PC["💻 PC"]
    A["PhoneBox agent :8765<br/>quotas · AI sessions · push · weather"]
    B["zzz-bridge :37280<br/>scripts/bridge.py"]
    N["NeteaseCloudMusicApi :3000"]
    T["ADB battery / Antigravity CLI"]
  end
  A -- "phonebox.on(...)" --> W
  W -- "fetch art / fonts / music<br/>(USB adb reverse or Wi-Fi)" --> B
  B --> N
  B --> T
  S["push-task.py / curl / AI hooks"] -- "/api/push" --> A
```

- **Page data** (quotas, AI sessions, pushes, weather) comes from PhoneBox.
- **Art, fonts and music** come from this repo's helper service, *zzz-bridge*. Widgets run in `sandbox="allow-scripts"` iframes with no `localStorage` and no usable relative paths, which is why the bridge exists.
- `scripts/build.py` injects `tokens.css`, `base.css` and `zzz-core.js` into every widget and writes `dist/zzz-pages.json`, ready to import into PhoneBox.

## Requirements

| Required | Notes |
|---|---|
| A landscape Android phone | With [PhoneBox](https://github.com/ersinkoc/phonebox) installed and its PC agent running (settings at `http://127.0.0.1:8765`) |
| Python **3.9+** | Standard library only |

| Optional | For |
|---|---|
| [ADB](https://developer.android.com/tools/releases/platform-tools) (platform-tools) | USB port forwarding, phone battery |
| [Node.js](https://nodejs.org) 18+ | The local NeteaseCloudMusicApi service |
| [mpv](https://mpv.io) | Playing music on the PC instead of the phone (`MUSIC_ENGINE=pc`) |
| Antigravity CLI (`agy`) | Antigravity quotas when PhoneBox doesn't provide them |

## Quick start

> Run these from the **repository root**. On macOS / Linux use `cp` instead of `Copy-Item`.

**① Clone and copy the configs**

```powershell
git clone https://github.com/zaughterCoding/zzz-phonebox-style.git
```

```powershell
cd zzz-phonebox-style
```

```powershell
Copy-Item theme.config.example.json theme.config.json
```

```powershell
Copy-Item .env.example .env
```

**② Download the fonts (optional, about 1 MB, all OFL)**

```powershell
python scripts/fetch-fonts.py
```

**③ Build the pages**

```powershell
python scripts/build.py
```

**④ Start the bridge with mock songs**

```powershell
python scripts/bridge.py --mock
```

**⑤ Open <http://127.0.0.1:37280/preview/>** in a desktop browser to see all four pages, then [import them into PhoneBox](#2-import-into-phonebox).

<img src="docs/images/preview.jpg" alt="Desktop preview" width="100%">

## Guide

### 1. Build and preview on the desktop

`build.py` reads `theme.config.json` and writes:

| Output | Use |
|---|---|
| `dist/zzz-pages.json` | All four pages, for PhoneBox import |
| `dist/pages/<page>.json` | A single page |
| `dist/widgets/*.html` | Each widget as a standalone page for debugging (uses built-in mock data) |

Useful flags:

```powershell
python scripts/build.py --bridge http://192.168.1.20:37280   # bridge address as the phone sees it (Wi-Fi)
python scripts/build.py --config my.theme.json              # another config file
python scripts/build.py --inline                            # embed inlineAssets images as base64
```

The preview (`/preview/`) emulates PhoneBox's 12×6 grid, iframe sandbox and `window.phonebox` protocol:

- Switch pages with the top buttons, or open `/preview/#1` to `#4` directly.
- The 能量 (quota) menu switches between normal / below 20% / Codex missing; the 委托 (work) menu between mixed / all running / error / idle.
- Add `?debug=1` for same-origin iframes you can inspect in DevTools.

> [!TIP]
> After editing `src/` or `theme.config.json`, re-run `build.py` and reload the preview. The bridge doesn't need a restart.

### 2. Import into PhoneBox

1. Open PhoneBox settings at <http://127.0.0.1:8765> → **Pages** → **Import** and choose `dist/zzz-pages.json`.
2. When it warns that the file contains Custom HTML, **choose OK**. Cancel imports the widgets empty.
3. Choose whether to replace all pages or append them, then click **Save**.

> [!IMPORTANT]
> Page links use **page titles** (`phonebox.goto('ZZZ Quotas')`), because PhoneBox assigns new page ids on import.
> If you rename a page in PhoneBox, update `pages` in `theme.config.json`, rebuild and re-import.

### 3. Connect the phone to the bridge

Widgets run on the phone; art, fonts and music come from the bridge on the PC (port `37280`). Pick one:

<details open>
<summary><b>Option A: USB (recommended)</b></summary>

1. Enable USB debugging on the phone and authorize this PC.
2. Run the forwarding script; `-Watch` restores the rule whenever the phone reconnects:

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch
   ```

   On macOS / Linux use `scripts/adb-reverse.sh`. If adb isn't found, pass `-Adb <path to adb.exe>`.
3. Keep the default `"bridge": "http://127.0.0.1:37280"` in `theme.config.json`.

PhoneBox only removes its own `tcp:8765` rule, so this one stays.
</details>

<details>
<summary><b>Option B: Wi-Fi</b></summary>

1. Set `BRIDGE_HOST=0.0.0.0` in `.env` and allow TCP `37280` through the Windows firewall.
2. Rebuild with the PC's LAN address (for example `192.168.1.20`):

   ```powershell
   python scripts/build.py --bridge http://192.168.1.20:37280
   ```

3. Re-import `dist/zzz-pages.json`.

> On `0.0.0.0`, any device on the LAN can control playback and read `assets/`. Use it on trusted networks only.
</details>

**Check**: open `http://127.0.0.1:37280/healthz` in the phone's browser (the PC's IP in Wi-Fi mode). `{"ok": true, ...}` means it's connected.

### 4. NetEase Cloud Music

<img src="docs/images/ncm-setup.jpg" alt="NetEase setup wizard" align="right" width="360">

1. **Install the local API once** (needs Node.js):

   ```powershell
   cd scripts/ncm-api
   ```

   ```powershell
   npm install
   ```

   Then go back to the repository root. Dependencies stay in `scripts/ncm-api/node_modules/`.

2. **Start the bridge without `--mock`**:

   ```powershell
   python scripts/bridge.py
   ```

   It starts `scripts/ncm-api/server.mjs` (`127.0.0.1:3000`) and stops it on exit. A compatible service already on port 3000 is reused.

3. **Open the wizard** at <http://127.0.0.1:37280/ncm/setup> (or 🎵 网易云配置 at the top of the preview):
   - **01 QR login**: scan with the NetEase Cloud Music app and confirm. If it reports an unusual login environment, expand the hint below and paste your browser's `MUSIC_U` cookie instead.
   - **02 Playlists**: click 获取我的歌单 (fetch my playlists) and pick the night playlist (shuffle) and the favourites playlist (in order), or paste a playlist ID / share URL. Leave favourites empty to use your Liked Songs. One playlist is enough.
   - **03 Playback**: choose the quality (standard / higher / exhigh / lossless) and output (phone / PC mpv), then click 保存并立即重载歌单 (save and reload).

Settings go into the git-ignored `.env`. The cookie **stays on the PC**: it is never returned to the browser or sent to the phone. The wizard and `/ncm/api/*` accept loopback requests only.

<br clear="right">

**Playback rules**

| Playlist | Order | Six slots |
|---|---|---|
| Night (夜鹿歌单) | Shuffle, avoiding recently played songs | Six other random songs; tap one to play it |
| Favourites (喜爱歌单) | In order | −1/−2/−3 on the left, +1/+2/+3 on the right, scrolling with playback |

Each playlist remembers its position. The bridge owns the queue (saved in `scripts/zzz_bridge/.state.json`), so playback continues after rotation or a widget rebuild. Songs blocked by copyright, region or VIP status are announced and skipped.

**Where the sound comes from**

| `MUSIC_ENGINE` | Output | Notes |
|---|---|---|
| `phone` (default) | The phone or its Bluetooth device | Nothing to install; PhoneBox's WebView allows autoplay |
| `pc` | The PC | Install [mpv](https://mpv.io) and set `MPV_PATH`; the phone becomes a remote. Or start with `--pc` |

> [!WARNING]
> The mpv engine follows mpv's JSON IPC protocol but **has not yet been fully tested on a machine with mpv installed**. Feedback welcome.

### 5. Report AI task progress

The Work page merges PhoneBox `work` sessions (matched by `tool`) with pushes to `zzz-task-<agent>`. Pushes win, and are ignored once older than `work.staleMinutes`.

**From the script** (`agent` is `antigravity`/`gemini`, `codex`/`gpt` or `claude`):

```powershell
python scripts/push-task.py codex "Running tests" --step 2 --total 4 --start
python scripts/push-task.py gemini "Plan ready" --level ok
python scripts/push-task.py claude "Waiting for review" --level waiting --project zzz-theme
python scripts/push-task.py codex "Build failed" --level error
python scripts/push-task.py codex --clear
```

**Straight to the PhoneBox webhook**:

```sh
curl -X POST "http://127.0.0.1:8765/api/push/zzz-task-codex?ttl=3600" \
     -H "Content-Type: application/json" \
     -d '{"value":"Running tests","step":2,"total":4}'
```

| Field | Meaning |
|---|---|
| `value` | Stage text (required) |
| `step` / `total` | Step progress, e.g. 2 / 4 |
| `progress` | 0–1 or 0–100 when there are no steps |
| `level` | `ok` / `running` / `waiting` / `warn` / `error`: row colour and banner |
| `project` | Project name under the agent's name |
| `startedAt` | Epoch ms the elapsed timer starts from (`--start` fills in now) |

**Banner priority**: any agent in error → `ERROR` (red); one needs you → `ACTION` (orange); a task is running → `RUNNING` (yellow-orange sweep); otherwise `IDLE`.

> [!TIP]
> Call `push-task.py` from your agents' hooks (for example Claude Code `Stop` / `Notification` hooks) or CI scripts so the phone shows live status.
> From another machine, use `https://<pc>:8766` with the webhook key in the `PHONEBOX_WEBHOOK_KEY` environment variable (never on the command line).

### 6. Replace characters and art

Put files under `assets/` and list candidate paths in `theme.config.json`. **The first one that loads wins**:

```jsonc
"agents": {
  "claude": {
    "avatar": ["agents/claude.webm", "agents/claude.png", "agents/claude.svg"]
  }
}
```

| Extension | Rendered as |
|---|---|
| `.png .jpg .jpeg .gif .webp .apng .svg` | `<img>` |
| `.webm .mp4` | Muted, looping, autoplaying `<video>` (WebM may be transparent) |
| `.json` | Lottie (put `lottie.min.js` in `assets/vendor/`) |

| Where | Setting | Notes |
|---|---|---|
| Agent portraits | `agents.<key>.avatar` / `hudAvatar` / `workAvatar` | Stands, HUD and Work page |
| Home artwork | `local-assets/mindscapes2/` (preferred) or `mindscapes/` | jpg / png / webp, random, rotated every `home.mindscapeSeconds`; falls back to `home.posters` |
| Ticket clock | `local-assets/check-in-tickets-v2/` | File names contain the English month and year (`December 2026.png`); the newest year wins |
| Music shop background | `music.shopBg` | |
| Quest banner background | `work.bannerBg` | |

> `local-assets/` is a git-ignored **private** library (for example art you captured yourself that must not be redistributed), served by the bridge at `/local-assets/<path>`. Don't copy it into `assets/` or commit it.

Rebuild and re-import after changing the config. No code changes needed.

## Configuration

<details>
<summary><b><code>theme.config.json</code></b></summary>

| Key | Default | Meaning |
|---|---|---|
| `bridge` | `http://127.0.0.1:37280` | Bridge address as the phone sees it (`--bridge` overrides) |
| `pages.*` | `ZZZ Home` … | Page titles used for navigation |
| `quotaWindow` | `shortest` | `shortest` (usually 5 h), `weekly`, or a label substring |
| `agents.<key>` | gemini / gpt / claude | Name, subtitle and portrait candidates |
| `home.operator` / `home.avatar` | | Name and avatar in the user pill |
| `home.mindscapeSeconds` | `15` | Artwork rotation interval (s) |
| `music.tabs` | 夜鹿歌单 / 喜爱歌单 | Tab labels |
| `quotas.lead` | `gemini` | Lead agent in the HUD |
| `quotas.threshold` | `30` | Suggest rotating the lead below this |
| `work.pushPrefix` | `zzz-task-` | Push key prefix |
| `work.staleMinutes` | `30` | Minutes before a push is considered stale |
| `inlineAssets` | `[]` | Small images embedded with `--inline` |

</details>

<details>
<summary><b><code>.env</code></b></summary>

| Variable | Default | Meaning |
|---|---|---|
| `BRIDGE_HOST` | `127.0.0.1` | `0.0.0.0` for Wi-Fi phones |
| `BRIDGE_PORT` | `37280` | |
| `ADB_PATH` / `AGY_PATH` | — | adb and Antigravity CLI executables |
| `MUSIC_SOURCE` | `auto` | `auto` / `ncm` / `mock` |
| `MUSIC_ENGINE` | `phone` | `phone` / `pc` |
| `MPV_PATH` | `mpv` | Full path when mpv isn't on PATH |
| `NCM_API_BASE` | `http://127.0.0.1:3000` | A compatible NeteaseCloudMusicApi |
| `NCM_NIGHT_PLAYLIST_ID` / `NCM_FAV_PLAYLIST_ID` | — | Playlist ID or share URL |
| `NCM_UID` | — | User ID; Liked Songs become the favourites playlist |
| `NCM_LEVEL` | `exhigh` | `standard` / `higher` / `exhigh` / `lossless` |
| `NCM_COOKIE` | — | Written by the QR wizard. **Secret** |
| `PHONEBOX_URL` / `PHONEBOX_WEBHOOK_KEY` | — | Used by `push-task.py` |

Command-line flags `--host` / `--port` / `--mock` / `--pc` / `--no-ncm-spawn` / `--env <path>` take precedence over `.env`.

</details>

<details>
<summary><b>Colours, fonts and slant</b></summary>

All in [`src/shared/tokens.css`](src/shared/tokens.css):

```css
--zzz-acid: #D8FA00;   /* signature acid yellow-green */
--zzz-warn: #FF4D00;   /* alert orange-red */
--zzz-skew: -12deg;    /* slant angle */
```

Rebuild and re-import afterwards.

</details>

## Troubleshooting

<details>
<summary><b>Pages are blank after import</b></summary>

- Choose **OK** when PhoneBox warns about Custom HTML; Cancel strips the widgets. Import again.
- Import `dist/zzz-pages.json`, not `src/pages/*.layout.json`.

</details>

<details>
<summary><b>Only placeholder images, wrong fonts</b></summary>

The phone can't reach the bridge:

1. Make sure `python scripts/bridge.py` is running on the PC.
2. USB: `adb reverse --list` should show `tcp:37280 tcp:37280`; if not, run `adb-reverse.ps1 -Watch`.
3. Wi-Fi: check `BRIDGE_HOST=0.0.0.0`, the firewall rule, and that `--bridge` used the PC's current IP (DHCP may change it).
4. Open `http://127.0.0.1:37280/healthz` in the phone's browser.
5. Fonts: run `python scripts/fetch-fonts.py`; without them system fonts are used.

</details>

<details>
<summary><b>The music page stays offline</b></summary>

Check bridge connectivity as above. The widget retries every 10 s, so no reload is needed once it's fixed.

</details>

<details>
<summary><b>Only mock songs play</b></summary>

- Did you start with `--mock`? Restart without it.
- With `MUSIC_SOURCE=auto` the API must be reachable **and** at least one playlist ID or UID set.
- Check `music.source` and `music.error` at <http://127.0.0.1:37280/healthz>.
- Did you run `npm install` in `scripts/ncm-api`? Click 刷新服务状态 (refresh status) in the wizard.

</details>

<details>
<summary><b>QR login reports an unusual login environment</b></summary>

Expand the hint under step 01: log in to `music.163.com` in a desktop browser, press F12 → Application → Cookies, copy the `MUSIC_U` value, paste it and click 验证并保存 Cookie (verify and save).

</details>

<details>
<summary><b>Some songs are skipped or only 30 s long</b></summary>

Songs restricted by copyright, region or VIP status are skipped. When a higher quality has no full source the bridge retries at standard; 30-second previews are skipped.

</details>

<details>
<summary><b>No sound on the phone</b></summary>

- Is `MUSIC_ENGINE` set to `pc`? Then the PC plays.
- Check the phone's media volume and Bluetooth output.
- If your PhoneBox WebView blocks autoplay, tap play once.

</details>

<details>
<summary><b>Quotas show "not connected" or wrong numbers</b></summary>

- Data comes from PhoneBox `quotas`, matched by provider id `antigravity` / `codex` / `claude`. Make sure those providers are connected in PhoneBox.
- PhoneBox's `percent` is **used**; the page shows what's left, `100 - percent`.
- Without Antigravity data the bridge asks the logged-in Antigravity CLI every 60 s; set `AGY_PATH` if it can't find it.
- For the 7-day window instead of 5 hours, set `quotaWindow` to `weekly`.

</details>

<details>
<summary><b>The Work page doesn't update</b></summary>

- `push-task.py` should print `zzz-task-xxx: HTTP 200`. A 404 means something other than the PhoneBox agent is on port 8765.
- Pushes older than `work.staleMinutes` (30 by default) are ignored; `--ttl` expires them after 3600 s by default.
- `push-task.py` always uses the `zzz-task-` prefix; keep `work.pushPrefix` in step.

</details>

<details>
<summary><b>Lv. never changes / no battery</b></summary>

Battery comes from the browser Battery API, a PhoneBox push, or the bridge's `/api/phone/battery` (ADB), in that order. The phone needs authorized USB debugging; set `ADB_PATH` if adb isn't found.

</details>

<details>
<summary><b>Navigation buttons do nothing</b></summary>

Navigation uses page titles. If you renamed pages in PhoneBox, update `pages` in `theme.config.json`, rebuild and re-import.

</details>

<details>
<summary><b>PowerShell refuses to run scripts</b></summary>

Use `powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch`. It applies to that run only and leaves the system policy alone.

</details>

<details>
<summary><b>PhoneBox's config.json grew large</b></summary>

`--inline` copies each image into every widget. Keep the total under about 1.5 MB and serve large images through the bridge.

</details>

## Project layout

```
├─ theme.config.example.json  Theme config template (copy to theme.config.json)
├─ .env.example               Bridge config template (copy to .env; holds secrets, git-ignored)
├─ src/
│  ├─ shared/                 tokens.css (design tokens) · base.css (scanlines, slants, arcade keys) · zzz-core.js (runtime)
│  ├─ widgets/*.html          Custom HTML widget sources
│  └─ pages/*.layout.json     12×6 layouts of the four pages
├─ scripts/
│  ├─ build.py                Builds dist/zzz-pages.json
│  ├─ bridge.py, zzz_bridge/  Bridge: art, music, queue, mpv, telemetry, preview, NetEase wizard
│  ├─ ncm-api/                Local NeteaseCloudMusicApi launcher (npm install once)
│  ├─ push-task.py / .sh      Report task stages to the Work page
│  ├─ adb-reverse.ps1 / .sh   USB port forwarding
│  ├─ fetch-fonts.py          Downloads the OFL fonts
│  └─ test_*.py               Unit tests
├─ preview/index.html         Desktop preview (emulates PhoneBox grid and sandbox)
├─ mock/                      Sample data for the preview
├─ assets/                    Original placeholder art (your images go here, git-ignored)
└─ docs/images/               README images and project icon
```

## Development

```powershell
cd scripts
```

```powershell
python -m unittest test_ncm_bridge test_telemetry
```

**Notes** (checked against the PhoneBox source):

- Custom HTML widgets run in `sandbox="allow-scripts"` srcdoc iframes (opaque origin): no `localStorage`; relative paths resolve into the APK's assets; cross-origin requests need `Access-Control-Allow-Origin: *` (the bridge sends it, and `Access-Control-Allow-Private-Network: true` on preflight).
- Each widget is its own iframe, so the build injects the shared CSS / JS at each widget's `<!--ZZZ:HEAD-->`.
- APIs used: `phonebox.on('quotas' | 'work' | 'push' | 'weather', fn)`, `phonebox.goto(title)`; pushes look like `{ key: { data, at, expiresAt } }`.

<details>
<summary><b>Bridge HTTP API</b></summary>

| Method | Path | Purpose |
|---|---|---|
| GET | `/healthz` | Status (no secrets) |
| GET | `/assets/<path>`, `/local-assets/<path>` | Art |
| GET | `/api/local-assets/mindscapes`, `/api/local-assets/tickets` | Artwork list, ticket month map |
| GET | `/api/phone/battery` | Battery over ADB |
| GET | `/api/quotas/antigravity` | Antigravity quota |
| GET | `/music/state` | Queue snapshot |
| POST | `/music/mode?m=night\|fav`, `/music/play?id=`, `/music/next`, `/music/prev`, `/music/toggle`, `/music/reload` | Transport |
| GET | `/music/stream/<id>` | 302 to a fresh song URL (mock: generated WAV) |
| GET | `/preview/`, `/ncm/setup` | Desktop preview, NetEase wizard (loopback only) |

</details>

Issues and pull requests are welcome. Please make sure you aren't committing `.env`, `theme.config.json`, `local-assets/` or any copyrighted art.

## Security

- The repository and examples contain no keys, PhoneBox `config.json`, webhook tokens or NetEase cookies; `.env` and `theme.config.json` are git-ignored.
- The NetEase cookie is used only inside the bridge process; `/healthz` and logs only say whether it is set.
- The bridge listens on `127.0.0.1` by default. On `0.0.0.0`, LAN devices can control playback and read `assets/` but not `.env` (static paths are checked for traversal); the NetEase wizard stays loopback-only.

## Credits and license

- [PhoneBox](https://github.com/ersinkoc/phonebox): the phone host and data source
- [`@neteasecloudmusicapienhanced/api`](https://www.npmjs.com/package/@neteasecloudmusicapienhanced/api) (community-enhanced NeteaseCloudMusicApi): NetEase API
- Fonts: [Russo One](https://fonts.google.com/specimen/Russo+One), [Chakra Petch](https://fonts.google.com/specimen/Chakra+Petch), [JetBrains Mono](https://www.jetbrains.com/lp/mono/) (all SIL OFL)
- Visual inspiration: *Zenless Zone Zero*. This is an unofficial fan work; related trademarks and copyrights belong to their owners.

Code released under the [MIT](LICENSE) license.
