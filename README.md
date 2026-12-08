<div align="center">

<img src="docs/images/logo.png" width="180" alt="zzz-phonebox-style logo">

# zzz-phonebox-style

**把一台闲置的横屏安卓手机，变成「新艾利都」风格的 AI 工作站副屏**

磁带未来主义 × 街头酸性风 · 为 [PhoneBox](https://github.com/ersinkoc/phonebox) 打造的 4 页主题

简体中文 · [English](README.en.md)

[![License: MIT](https://img.shields.io/badge/license-MIT-D8FA00?style=flat-square&labelColor=0B0B0D)](LICENSE)
![Python](https://img.shields.io/badge/python-3.9%2B-D8FA00?style=flat-square&labelColor=0B0B0D&logo=python&logoColor=white)
![Zero deps](https://img.shields.io/badge/bridge-stdlib%20only-D8FA00?style=flat-square&labelColor=0B0B0D)
![Platform](https://img.shields.io/badge/phone-Android%20landscape-D8FA00?style=flat-square&labelColor=0B0B0D&logo=android&logoColor=white)

<img src="docs/images/overview.jpg" alt="四个页面总览：主页 / 能量槽 / 音像店 / 委托" width="100%">

</div>

> [!NOTE]
> 本项目是**非官方同人风格主题**，视觉灵感来自《绝区零》，与米哈游 / HoYoverse 无任何关联。
> 页面组件**不包含**任何游戏官方美术或字体；角色、海报、店铺背景都是原创 SVG。项目图标是同人插画，其中出现的「绝区零」标志及相关商标归 HoYoverse 所有。
> 你放进 `assets/` 的图片、视频默认被 git 忽略，不会被提交。README 中的截图均使用仓库自带的占位素材。

---

## 目录

- [功能特性](#功能特性)
- [页面一览](#页面一览)
- [工作原理](#工作原理)
- [环境要求](#环境要求)
- [快速开始（5 分钟）](#快速开始5-分钟)
- [详细教程](#详细教程)
  - [1. 构建与桌面预览](#1-构建与桌面预览)
  - [2. 导入 PhoneBox](#2-导入-phonebox)
  - [3. 让手机连上辅助服务](#3-让手机连上辅助服务)
  - [4. 接入网易云音乐](#4-接入网易云音乐)
  - [5. 上报 AI 任务进度](#5-上报-ai-任务进度)
  - [6. 替换角色与素材](#6-替换角色与素材)
- [配置参考](#配置参考)
- [常见问题](#常见问题)
- [项目结构](#项目结构)
- [开发与测试](#开发与测试)
- [安全说明](#安全说明)
- [致谢与许可](#致谢与许可)

---

## 功能特性

- 🎞️ **4 个全屏页面**：主页终端、AI 额度能量槽、唱片音像店、HDD 委托任务卡，适配 PhoneBox 的 12×6 横屏网格，远距离可读、可触控。
- ⚡ **AI 额度可视化**：Gemini（Antigravity）/ GPT（Codex）/ Claude 三人小队，5 小时额度作「HP」，7 天额度作「能量」，低于 20% 自动告警。
- 📋 **AI 工作进度看板**：读取 PhoneBox 的 `work` 会话，并支持脚本 / webhook 上报阶段、步骤和进度条。
- 💿 **网易云音乐播放器**：扫码登录、两个歌单（随机 / 顺序）、六盘位唱片、播放进度跨组件重建续播；可在手机或电脑（mpv）出声。
- 🔋 **手机遥测**：通过 ADB 读取电量显示为「Lv.」等级，充电 / 低电量有不同状态。
- 🎨 **一处改色，全局生效**：所有颜色、描边、斜切角度、字体都集中在 `src/shared/tokens.css`。
- 🪶 **零依赖**：构建脚本与辅助服务只用 Python 3.9+ 标准库，无需 `pip install`。
- 🛟 **优雅降级**：辅助服务离线时图片回退占位图、音乐页进入「无桥预览」，每 10 秒自动重连。

## 页面一览

| | 页面 | 内容 |
|---|---|---|
| 🏠 | **ZZZ Home** 新艾利都终端 | 影画展台（随机轮换）、用户胶囊（手机电量 = Lv.）、三个 AI 额度胶囊、月度签到票根时钟、天气卡、底部跳转栏 |
| ⚡ | **ZZZ Quotas** 三人小队能量槽 | 战斗 HUD 风格的额度条、三个斜切角色展台、重置倒计时、主力自动轮换建议 |
| 💿 | **ZZZ Music** 唱针音像店 | `夜鹿歌单` 随机 6 盘位、`喜爱歌单` 前后各 3 首，中央唱盘与播放控制 |
| 📋 | **ZZZ Work** HDD 委托任务卡 | 状态横幅（IDLE / RUNNING / ACTION / ERROR）、每个 AI 的阶段与进度 |

<table>
  <tr>
    <td width="50%"><img src="docs/images/home.jpg" alt="主页"><br><sub><b>主页</b>：左侧票根时钟 + 天气，右侧影画展台</sub></td>
    <td width="50%"><img src="docs/images/quotas.jpg" alt="能量槽"><br><sub><b>能量槽</b>：顶部 HUD + 三人展台 + 重置时间</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/music.jpg" alt="音像店"><br><sub><b>音像店</b>：六盘位 + 中央唱盘（图为 Mock 歌曲）</sub></td>
    <td><img src="docs/images/work.jpg" alt="委托"><br><sub><b>委托</b>：Claude 等待审查 → 橙色 ACTION 横幅</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/quotas-low.jpg" alt="额度告警"><br><sub>额度低于 20% 时卡片转为橙红警示态</sub></td>
    <td><img src="docs/images/work-error.jpg" alt="委托报错"><br><sub>任一 AI 上报 <code>error</code> → 红色 ERROR 横幅</sub></td>
  </tr>
</table>

## 工作原理

```mermaid
flowchart LR
  subgraph P["📱 安卓手机（横屏）· PhoneBox App"]
    W["4 个页面<br/>Custom HTML 组件（沙箱 iframe）"]
  end
  subgraph PC["💻 电脑"]
    A["PhoneBox agent :8765<br/>额度 · AI 会话 · push · 天气"]
    B["zzz-bridge :37280<br/>scripts/bridge.py"]
    N["NeteaseCloudMusicApi :3000"]
    T["ADB 电量 / Antigravity CLI"]
  end
  A -- "phonebox.on(...)" --> W
  W -- "fetch 素材 / 字体 / 音乐<br/>（USB adb reverse 或 Wi-Fi）" --> B
  B --> N
  B --> T
  S["push-task.py / curl / AI hooks"] -- "/api/push" --> A
```

- **页面数据**（额度、AI 会话、push 上报、天气）由 PhoneBox 推给组件。
- **素材、字体、音乐**由本仓库的辅助服务 *zzz-bridge* 提供。组件运行在 `sandbox="allow-scripts"` 的 iframe 中，没有 `localStorage`、不能用相对路径，所以需要这个服务。
- `scripts/build.py` 会把 `tokens.css`、`base.css`、`zzz-core.js` 注入每个组件，生成可直接导入 PhoneBox 的 `dist/zzz-pages.json`。

## 环境要求

| 必需 | 说明 |
|---|---|
| 一台横屏安卓手机 | 已安装 [PhoneBox](https://github.com/ersinkoc/phonebox)，电脑端 agent 正常运行（设置页 `http://127.0.0.1:8765`） |
| Python **3.9+** | 构建与辅助服务只用标准库 |

| 可选 | 用途 |
|---|---|
| [ADB](https://developer.android.com/tools/releases/platform-tools)（platform-tools） | USB 端口映射、读取手机电量 |
| [Node.js](https://nodejs.org) 18+ | 运行本地 NeteaseCloudMusicApi（接入网易云时需要） |
| [mpv](https://mpv.io) | 让电脑而不是手机出声（`MUSIC_ENGINE=pc`） |
| Antigravity CLI（`agy`） | PhoneBox 未提供 Antigravity 额度时由辅助服务补充 |

## 快速开始（5 分钟）

> 以下命令均在**仓库根目录**的 PowerShell 中执行；macOS / Linux 把 `Copy-Item` 换成 `cp` 即可。

**① 克隆并复制配置**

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

**② 下载字体（可选，约 1 MB，均为 OFL 开源字体）**

```powershell
python scripts/fetch-fonts.py
```

**③ 构建页面**

```powershell
python scripts/build.py
```

**④ 用 Mock 歌曲启动辅助服务**

```powershell
python scripts/bridge.py --mock
```

**⑤ 在电脑浏览器打开 <http://127.0.0.1:37280/preview/>** 预览全部 4 页，确认效果后再 [导入 PhoneBox](#2-导入-phonebox)。

<img src="docs/images/preview.jpg" alt="桌面预览页" width="100%">

## 详细教程

### 1. 构建与桌面预览

`build.py` 读取 `theme.config.json`，输出：

| 产物 | 用途 |
|---|---|
| `dist/zzz-pages.json` | 4 页合集，导入 PhoneBox 用 |
| `dist/pages/<page>.json` | 单页，只想导入某一页时使用 |
| `dist/widgets/*.html` | 每个组件的独立页面，可直接在浏览器打开调试（自动使用内置 Mock 数据） |

常用参数：

```powershell
python scripts/build.py --bridge http://192.168.1.20:37280   # 指定手机看到的辅助服务地址（Wi-Fi 模式）
python scripts/build.py --config my.theme.json              # 使用其他配置文件
python scripts/build.py --inline                            # 把 inlineAssets 中的图片以 base64 内嵌
```

预览页（`/preview/`）模拟了 PhoneBox 的 12×6 网格、iframe 沙箱和 `window.phonebox` 协议：

- 顶部按钮切换页面，也可以直接访问 `/preview/#1` ~ `#4`。
- 「能量」下拉框可切换 *正常 / 低于 20% / Codex 未接入*；「委托」下拉框可切换 *混合 / 全部运行 / 有错误 / 空闲*。
- URL 加上 `?debug=1` 会改用同源 iframe，方便用开发者工具检查组件。

> [!TIP]
> 修改 `src/` 或 `theme.config.json` 后，重新运行 `build.py` 并刷新预览页即可，不用重启辅助服务。

### 2. 导入 PhoneBox

1. 打开 PhoneBox 设置页 <http://127.0.0.1:8765> → **Pages** → **Import**，选择 `dist/zzz-pages.json`。
2. 提示「文件里包含 Custom HTML」时**必须选 OK**；选 Cancel 会把组件导成空白。
3. 选择「替换全部页面」或「追加到现有页面之后」，最后点 **Save**。

> [!IMPORTANT]
> 页面之间的跳转使用**页面标题**（如 `phonebox.goto('ZZZ Quotas')`），因为 PhoneBox 导入时会重新生成页面 id。
> 如果在 PhoneBox 中改了页面标题，请同步修改 `theme.config.json` 的 `pages` 字段，然后重新构建并导入。

### 3. 让手机连上辅助服务

组件运行在手机上，而素材、字体、音乐来自电脑上的辅助服务（默认端口 `37280`）。二选一：

<details open>
<summary><b>方式 A：USB 连接（推荐，最稳定）</b></summary>

1. 手机开启「USB 调试」并授权这台电脑。
2. 运行端口映射脚本，`-Watch` 会在手机重连时自动恢复映射：

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch
   ```

   macOS / Linux 使用 `scripts/adb-reverse.sh`。找不到 adb 时可传 `-Adb <adb.exe 路径>`。
3. 保持 `theme.config.json` 中默认的 `"bridge": "http://127.0.0.1:37280"` 即可。

PhoneBox 只会清理它自己的 `tcp:8765` 规则，不会影响这条映射。
</details>

<details>
<summary><b>方式 B：Wi-Fi 局域网</b></summary>

1. 在 `.env` 中设置 `BRIDGE_HOST=0.0.0.0`，并在 Windows 防火墙中放行 TCP `37280`。
2. 查到电脑的局域网 IP（如 `192.168.1.20`），用它重新构建：

   ```powershell
   python scripts/build.py --bridge http://192.168.1.20:37280
   ```

3. 重新导入 `dist/zzz-pages.json`。

> 监听 `0.0.0.0` 后，同一局域网的设备都能控制播放、读取 `assets/`。请只在可信网络中使用。
</details>

**验证**：在手机浏览器访问 `http://127.0.0.1:37280/healthz`（Wi-Fi 模式换成电脑 IP），能看到 `{"ok": true, ...}` 就说明连通了。

### 4. 接入网易云音乐

<img src="docs/images/ncm-setup.jpg" alt="网易云配置向导" align="right" width="360">

1. **安装本地 API（仅首次）**，需要 Node.js：

   ```powershell
   cd scripts/ncm-api
   ```

   ```powershell
   npm install
   ```

   完成后回到仓库根目录。依赖装在 `scripts/ncm-api/node_modules/`，不会写到系统目录。

2. **启动辅助服务（不加 `--mock`）**：

   ```powershell
   python scripts/bridge.py
   ```

   它会自动拉起 `scripts/ncm-api/server.mjs`（`127.0.0.1:3000`），退出时一并关闭；若 3000 端口已有兼容服务则直接复用。

3. **打开配置向导** <http://127.0.0.1:37280/ncm/setup>（或点预览页顶部「🎵 网易云配置」）：
   - **01 扫码登录**：用网易云 App 扫码并确认。提示「登录环境异常」时，可展开下方说明改用浏览器的 `MUSIC_U` Cookie。
   - **02 选择歌单**：点「获取我的歌单」，分别选择 *夜鹿歌单（随机播放）* 与 *喜爱歌单（顺序播放）*；也可粘贴歌单 ID 或完整分享链接。喜爱歌单留空时使用「我喜欢的音乐」。只配置一个歌单也能用。
   - **03 播放选项**：选择音质（standard / higher / exhigh / lossless）和出声设备（手机 / 电脑 mpv），点 **保存并立即重载歌单**。

配置会写入被 git 忽略的 `.env`，Cookie **只保存在电脑本地**，不会返回浏览器或下发到手机。配置页及 `/ncm/api/*` 只允许本机访问。

<br clear="right">

**播放规则**

| 歌单 | 播放方式 | 六个盘位 |
|---|---|---|
| 夜鹿歌单 | 随机，避开最近播过的几首 | 随机抽取的另外 6 首，点击直接切歌 |
| 喜爱歌单 | 顺序 | 左侧 -1/-2/-3，右侧 +1/+2/+3，随播放滚动 |

两个歌单各自记住进度；播放队列由辅助服务统一管理（保存在 `scripts/zzz_bridge/.state.json`），转屏或组件重建后会接着播。版权 / 地区 / VIP 受限的歌曲会提示并自动跳过。

**声音从哪里出来**

| `MUSIC_ENGINE` | 出声设备 | 说明 |
|---|---|---|
| `phone`（默认） | 手机或其蓝牙设备 | 无需额外安装，PhoneBox 的 WebView 允许自动播放 |
| `pc` | 电脑 | 需安装 [mpv](https://mpv.io) 并设置 `MPV_PATH`，手机页面变为遥控器；也可用 `--pc` 启动 |

> [!WARNING]
> mpv 引擎按 mpv JSON IPC 协议编写，**尚未在安装了 mpv 的机器上完整实测**，欢迎反馈。

### 5. 上报 AI 任务进度

委托页会合并两路数据：PhoneBox 的 `work` 会话（按 `tool` 字段匹配 AI），以及 push 键 `zzz-task-<agent>` 的上报（优先级更高，超过 `work.staleMinutes` 分钟未更新则忽略）。

**用脚本上报**（`agent` 可用 `antigravity`/`gemini`、`codex`/`gpt`、`claude`）：

```powershell
python scripts/push-task.py codex "正在跑测试" --step 2 --total 4 --start
python scripts/push-task.py gemini "方案完成" --level ok
python scripts/push-task.py claude "等待审查" --level waiting --project zzz-theme
python scripts/push-task.py codex "构建失败" --level error
python scripts/push-task.py codex --clear
```

**用 curl 直接调 PhoneBox webhook**：

```sh
curl -X POST "http://127.0.0.1:8765/api/push/zzz-task-codex?ttl=3600" \
     -H "Content-Type: application/json" \
     -d '{"value":"正在跑测试","step":2,"total":4}'
```

| 字段 | 含义 |
|---|---|
| `value` | 阶段文字（必填） |
| `step` / `total` | 步骤进度，如 2 / 4 |
| `progress` | 0–1 或 0–100，没有步骤数时使用 |
| `level` | `ok` / `running` / `waiting` / `warn` / `error`，决定行颜色和横幅 |
| `project` | 显示在 AI 名称下方的项目名 |
| `startedAt` | 毫秒时间戳，已耗时从这里开始计（`--start` 自动填当前时间） |

**横幅优先级**：任一 AI 出错 → `ERROR`（红）；需要你处理 → `ACTION`（橙）；有任务在跑 → `RUNNING`（黄橙扫光）；否则 `IDLE`。

> [!TIP]
> 可以把 `push-task.py` 写进 AI 代理的 hooks（如 Claude Code 的 `Stop` / `Notification` hook、CI 脚本），让手机实时反映任务状态。
> 从其他机器推送需走 `https://<电脑>:8766`，并把 webhook key 放进环境变量 `PHONEBOX_WEBHOOK_KEY`（不要写在命令行参数里）。

### 6. 替换角色与素材

把文件放进 `assets/` 下，在 `theme.config.json` 中按顺序列出候选路径，**第一个加载成功的生效**：

```jsonc
"agents": {
  "claude": {
    "avatar": ["agents/claude.webm", "agents/claude.png", "agents/claude.svg"]
  }
}
```

| 扩展名 | 渲染方式 |
|---|---|
| `.png .jpg .jpeg .gif .webp .apng .svg` | `<img>` |
| `.webm .mp4` | 静音、循环、自动播放的 `<video>`（WebM 支持透明背景） |
| `.json` | Lottie 动画（需要把 `lottie.min.js` 放到 `assets/vendor/`） |

| 位置 | 配置项 | 说明 |
|---|---|---|
| 角色头像 | `agents.<key>.avatar` / `hudAvatar` / `workAvatar` | 分别用于展台、HUD、委托页 |
| 主页影画 | `local-assets/mindscapes2/`（优先）或 `mindscapes/` | jpg / png / webp，随机展示，每 `home.mindscapeSeconds` 秒轮换；没有时回退 `home.posters` |
| 签到票根 | `local-assets/check-in-tickets-v2/` | 文件名含月份英文名和年份（如 `December 2026.png`），按当前月份选取，同月取最新年份 |
| 音像店背景 | `music.shopBg` | |
| 委托横幅背景 | `work.bannerBg` | |

> `local-assets/` 是被 git 忽略的**私有素材库**（例如你自己截取的游戏素材，不可再分发），由辅助服务的 `/local-assets/<path>` 提供，请勿复制到 `assets/` 或提交到仓库。

改完配置后重新 `build.py` 并重新导入即可，不需要改代码。

## 配置参考

<details>
<summary><b><code>theme.config.json</code> 主要字段</b></summary>

| 字段 | 默认 | 说明 |
|---|---|---|
| `bridge` | `http://127.0.0.1:37280` | 手机访问辅助服务的地址（`--bridge` 可覆盖） |
| `pages.*` | `ZZZ Home` 等 | 页面标题，用于页面跳转 |
| `quotaWindow` | `shortest` | 显示哪条额度：`shortest`（最短窗口，通常 5 小时）、`weekly`，或 label 关键字 |
| `agents.<key>` | gemini / gpt / claude | 名称、副标题与头像候选列表 |
| `home.operator` / `home.avatar` | | 主页用户胶囊的名字与头像 |
| `home.mindscapeSeconds` | `15` | 影画轮换间隔（秒） |
| `music.tabs` | 夜鹿歌单 / 喜爱歌单 | 两个 Tab 的显示名 |
| `quotas.lead` | `gemini` | HUD 上的主力 AI |
| `quotas.threshold` | `30` | 主力额度低于该值时建议轮换 |
| `work.pushPrefix` | `zzz-task-` | push 键前缀 |
| `work.staleMinutes` | `30` | 上报多少分钟未更新视为过期 |
| `inlineAssets` | `[]` | 配合 `--inline` 内嵌的小图片 |

</details>

<details>
<summary><b><code>.env</code> 主要字段</b></summary>

| 变量 | 默认 | 说明 |
|---|---|---|
| `BRIDGE_HOST` | `127.0.0.1` | Wi-Fi 模式改为 `0.0.0.0` |
| `BRIDGE_PORT` | `37280` | |
| `ADB_PATH` / `AGY_PATH` | — | adb、Antigravity CLI 的可执行文件路径 |
| `MUSIC_SOURCE` | `auto` | `auto` / `ncm` / `mock` |
| `MUSIC_ENGINE` | `phone` | `phone` / `pc` |
| `MPV_PATH` | `mpv` | mpv 不在 PATH 时填完整路径 |
| `NCM_API_BASE` | `http://127.0.0.1:3000` | 兼容的 NeteaseCloudMusicApi 地址 |
| `NCM_NIGHT_PLAYLIST_ID` / `NCM_FAV_PLAYLIST_ID` | — | 歌单 ID 或分享链接 |
| `NCM_UID` | — | 用户 ID，喜爱歌单留空时取「我喜欢的音乐」 |
| `NCM_LEVEL` | `exhigh` | `standard` / `higher` / `exhigh` / `lossless` |
| `NCM_COOKIE` | — | 扫码自动写入，**机密** |
| `PHONEBOX_URL` / `PHONEBOX_WEBHOOK_KEY` | — | `push-task.py` 使用 |

命令行参数 `--host` / `--port` / `--mock` / `--pc` / `--no-ncm-spawn` / `--env <路径>` 优先于 `.env`。

</details>

<details>
<summary><b>改颜色、字体、斜切角度</b></summary>

全部在 [`src/shared/tokens.css`](src/shared/tokens.css)，例如：

```css
--zzz-acid: #D8FA00;   /* 标志性酸性黄绿 */
--zzz-warn: #FF4D00;   /* 告警橙红 */
--zzz-skew: -12deg;    /* 斜切角度 */
```

修改后重新构建并导入。

</details>

## 常见问题

<details>
<summary><b>导入后页面是空白的 / 只有底色</b></summary>

- 导入时提示「包含 Custom HTML」必须选 **OK**，选 Cancel 会把组件清空。重新导入即可。
- 确认导入的是 `dist/zzz-pages.json`，而不是 `src/pages/*.layout.json`。

</details>

<details>
<summary><b>图片全是占位图、字体不对</b></summary>

手机没能访问到辅助服务：

1. 电脑上确认 `python scripts/bridge.py` 正在运行。
2. USB 模式：运行 `adb reverse --list`，应看到 `tcp:37280 tcp:37280`；没有就运行 `adb-reverse.ps1 -Watch`。
3. Wi-Fi 模式：确认 `BRIDGE_HOST=0.0.0.0`、防火墙已放行 37280、构建时 `--bridge` 写的是电脑当前 IP（DHCP 可能换 IP）。
4. 在手机浏览器打开 `http://127.0.0.1:37280/healthz` 自检。
5. 字体：先运行 `python scripts/fetch-fonts.py`，没有字体文件时会回退系统字体。

</details>

<details>
<summary><b>音乐页一直显示「无桥预览」/ OFFLINE</b></summary>

同上排查辅助服务连通性。组件每 10 秒会自动重连，修好后无需刷新。

</details>

<details>
<summary><b>音乐页只有示例歌曲（MOCK）</b></summary>

- 启动时是否加了 `--mock`？去掉后重启。
- `MUSIC_SOURCE=auto` 时，需要 API 可达**且**配置了至少一个歌单 ID 或 UID。
- 访问 <http://127.0.0.1:37280/healthz> 查看 `music.source` 与 `music.error`。
- 是否执行过 `scripts/ncm-api` 下的 `npm install`？可在配置页点「刷新服务状态」。

</details>

<details>
<summary><b>网易云扫码提示「登录环境异常」</b></summary>

在配置页「01 网易云扫码登录」下展开提示：在电脑浏览器登录 `music.163.com`，按 F12 → Application → Cookies，复制 `MUSIC_U` 的值粘贴进去，点「验证并保存 Cookie」。

</details>

<details>
<summary><b>某些歌曲被跳过 / 只能播 30 秒</b></summary>

版权、地区或 VIP 限制的歌曲会被自动跳过。高音质拿不到完整音源时会自动降级到 standard 重试，30 秒试听片段会被跳过。

</details>

<details>
<summary><b>手机没有声音</b></summary>

- 检查 `MUSIC_ENGINE` 是否为 `pc`（此时由电脑出声）。
- 检查手机媒体音量、蓝牙输出。
- 若 PhoneBox 版本的 WebView 禁止自动播放，先点一下页面上的播放键。

</details>

<details>
<summary><b>能量槽显示「未接入」或数字不对</b></summary>

- 数据来自 PhoneBox 的 `quotas`，按 provider id 匹配 `antigravity` / `codex` / `claude`。请确认 PhoneBox 设置页里对应 provider 已连接。
- PhoneBox 的 `percent` 是**已用量**，页面显示的是剩余量 `100 - percent`。
- Antigravity 没有数据时，辅助服务会每 60 秒调用已登录的 Antigravity CLI 获取；找不到程序时设置 `AGY_PATH`。
- 想看 7 天窗口而非 5 小时窗口，把 `quotaWindow` 改为 `weekly`。

</details>

<details>
<summary><b>委托页不更新 / 上报没反应</b></summary>

- `push-task.py` 输出应为 `zzz-task-xxx: HTTP 200`。若是 404，确认 8765 端口上运行的确实是 PhoneBox agent。
- 上报超过 `work.staleMinutes`（默认 30 分钟）没更新会被忽略；`--ttl` 默认 3600 秒后过期。
- 若改过 `work.pushPrefix`，`push-task.py` 仍使用 `zzz-task-`，请保持一致。

</details>

<details>
<summary><b>主页 Lv. 一直不变 / 没有电量</b></summary>

电量依次来自浏览器电池 API、PhoneBox 推送、辅助服务的 `/api/phone/battery`（ADB）。需要手机通过 USB 授权调试，找不到 adb 时设置 `ADB_PATH`。

</details>

<details>
<summary><b>点击跳转到别的页面没反应</b></summary>

跳转依赖页面标题。若在 PhoneBox 中改过标题，同步修改 `theme.config.json` 的 `pages` 后重新构建导入。

</details>

<details>
<summary><b>PowerShell 提示「无法加载脚本，因为在此系统上禁止运行脚本」</b></summary>

使用 `powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch`，仅对本次运行生效，不修改系统策略。

</details>

<details>
<summary><b>导入后 PhoneBox 的 config.json 很大</b></summary>

使用 `--inline` 时每个组件都会复制一份图片，建议总量不超过 1.5 MB；大图请通过辅助服务提供。

</details>

## 项目结构

```
├─ theme.config.example.json  主题配置模板（复制为 theme.config.json）
├─ .env.example               辅助服务配置模板（复制为 .env，含机密，已忽略）
├─ src/
│  ├─ shared/                 tokens.css（视觉 Token）· base.css（扫描线、斜切、街机键）· zzz-core.js（运行时）
│  ├─ widgets/*.html          Custom HTML 组件源码
│  └─ pages/*.layout.json     4 个页面的 12×6 布局
├─ scripts/
│  ├─ build.py                构建 dist/zzz-pages.json
│  ├─ bridge.py, zzz_bridge/  辅助服务：素材、音乐、播放队列、mpv、遥测、桌面预览、网易云向导
│  ├─ ncm-api/                本地 NeteaseCloudMusicApi 启动器（npm install 一次）
│  ├─ push-task.py / .sh      向委托页上报任务阶段
│  ├─ adb-reverse.ps1 / .sh   USB 端口映射
│  ├─ fetch-fonts.py          下载 OFL 字体
│  └─ test_*.py               单元测试
├─ preview/index.html         桌面预览（模拟 PhoneBox 网格与沙箱）
├─ mock/                      预览用示例数据
├─ assets/                    原创占位素材（你的图片放这里，默认忽略）
└─ docs/images/               README 配图与项目图标
```

## 开发与测试

```powershell
cd scripts
```

```powershell
python -m unittest test_ncm_bridge test_telemetry
```

**技术要点**（已对照 PhoneBox 源码核对）：

- Custom HTML 组件运行在 `sandbox="allow-scripts"` 的 srcdoc iframe（opaque origin）中：没有 `localStorage`；相对路径会解析到 APK 资源目录；跨域请求要求服务端返回 `Access-Control-Allow-Origin: *`（辅助服务已设置，预检还会返回 `Access-Control-Allow-Private-Network: true`）。
- 每个组件是独立 iframe，构建时把共享 CSS / JS 注入每个组件的 `<!--ZZZ:HEAD-->`。
- 使用的接口：`phonebox.on('quotas' | 'work' | 'push' | 'weather', fn)`、`phonebox.goto(标题)`；push 结构为 `{ key: { data, at, expiresAt } }`。

<details>
<summary><b>辅助服务 HTTP 接口</b></summary>

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/healthz` | 运行状态（不含机密） |
| GET | `/assets/<path>`、`/local-assets/<path>` | 素材 |
| GET | `/api/local-assets/mindscapes`、`/api/local-assets/tickets` | 影画列表、票根月份表 |
| GET | `/api/phone/battery` | ADB 电量 |
| GET | `/api/quotas/antigravity` | Antigravity 额度 |
| GET | `/music/state` | 播放队列快照 |
| POST | `/music/mode?m=night\|fav`、`/music/play?id=`、`/music/next`、`/music/prev`、`/music/toggle`、`/music/reload` | 播放控制 |
| GET | `/music/stream/<id>` | 302 到新鲜直链（Mock 为生成的 WAV） |
| GET | `/preview/`、`/ncm/setup` | 桌面预览、网易云向导（向导仅限本机） |

</details>

欢迎提交 Issue 和 PR。提交前请确认没有带上 `.env`、`theme.config.json`、`local-assets/` 或任何受版权保护的素材。

## 安全说明

- 仓库与示例文件不含任何密钥、PhoneBox `config.json`、webhook token 或网易云 Cookie；`.env` 与 `theme.config.json` 已被 git 忽略。
- 网易云 Cookie 只在辅助服务进程内使用，`/healthz` 与日志只显示「是否已设置」。
- 辅助服务默认只监听 `127.0.0.1`。改为 `0.0.0.0` 后局域网设备可控制播放、读取 `assets/`，但读不到 `.env`（静态目录有路径穿越检查）；网易云向导始终只允许本机访问。

## 致谢与许可

- [PhoneBox](https://github.com/ersinkoc/phonebox) —— 手机端宿主与数据来源
- [`@neteasecloudmusicapienhanced/api`](https://www.npmjs.com/package/@neteasecloudmusicapienhanced/api)（NeteaseCloudMusicApi 社区增强版）—— 网易云接口
- 字体：[Russo One](https://fonts.google.com/specimen/Russo+One)、[Chakra Petch](https://fonts.google.com/specimen/Chakra+Petch)、[JetBrains Mono](https://www.jetbrains.com/lp/mono/)（均为 SIL OFL）
- 视觉灵感：《绝区零》（Zenless Zone Zero）。本项目为非官方同人作品，相关商标与版权归其权利人所有。

代码以 [MIT](LICENSE) 许可发布。
