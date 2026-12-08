# zzz-phonebox-style

给 [PhoneBox](https://github.com/ersinkoc/phonebox) 用的一套「磁带未来主义 × 街头酸性风」主题页面，视觉灵感来自《绝区零》的 UI。
这是一个**独立的主题仓库**，不 Fork PhoneBox 源码，产物是一份可以直接在 PhoneBox 设置页导入的页面 JSON。

> 这是同人风格主题，与米哈游 / HoYoverse 无关。仓库里不含任何游戏官方美术、Logo 或字体：
> 角色、海报、店铺背景都是原创的 SVG 占位图。你放进 `assets/` 的图片和视频默认被 git 忽略，不会被提交。

| 页面 | 内容 |
|---|---|
| **ZZZ Home**（新艾利都终端主页） | 全屏随机影画背景、用户胶囊 + 额度胶囊、月度签到票根时钟、底部图标栏 |
| **ZZZ Quotas**（三人小队能量槽） | Antigravity / Codex / Claude Code 的剩余额度（双轨能量槽，20% 警戒线）+ 三个斜切角色展台 |
| **ZZZ Music**（唱针音像店） | 网易云歌单：`夜鹿歌单` 随机 6 盘位、`喜爱歌单` 前 3 首 / 后 3 首，中央唱盘播放控制 |
| **ZZZ Work**（HDD 委托任务卡） | PhoneBox 的 `work` 会话状态 + `push` 上报的任务阶段，带状态横幅和步骤进度 |

适配目标：横屏安卓手机（PhoneBox 的 12×6 网格），远距离可读、可触控。

---

## 目录结构

```
├─ theme.config.example.json  主题配置（页面标题、额度窗口、素材路径…），复制成 theme.config.json 后修改
├─ .env.example               辅助服务配置（网易云、端口、播放引擎），复制成 .env 后修改（含密钥，已被 git 忽略）
├─ src/
│  ├─ shared/                 tokens.css（全部视觉 Token）· base.css（扫描线、波纹、斜切、街机键）· zzz-core.js（运行时）
│  ├─ widgets/*.html          8 个 Custom HTML 组件源码
│  └─ pages/*.layout.json     4 个页面的 12×6 布局
├─ scripts/
│  ├─ build.py                构建 dist/zzz-pages.json
│  ├─ bridge.py + zzz_bridge/ 辅助服务：素材、网易云/Mock 音乐、播放队列、mpv 引擎、桌面预览
│  ├─ push-task.py / .sh      向 Work 页上报任务阶段
│  ├─ adb-reverse.ps1 / .sh   USB 连接时把手机的 127.0.0.1:37280 映射到电脑
│  └─ fetch-fonts.py          下载 OFL 字体（约 1 MB）
├─ preview/index.html         桌面预览：模拟 PhoneBox 的网格、沙箱和 window.phonebox
├─ mock/                      预览用的 quotas / work / push 示例数据
└─ assets/                    本地素材（占位 SVG；你自己的图片放这里）
```

全部脚本只用 **Python 3.9+ 标准库**，不需要 `pip install`。

---

## 快速开始

```powershell
# 1. 复制配置
Copy-Item theme.config.example.json theme.config.json
Copy-Item .env.example .env

# 2. （可选）下载字体；没有字体文件时会回退到系统字体
python scripts/fetch-fonts.py

# 3. 构建页面
python scripts/build.py

# 4. 启动辅助服务（先用 Mock 歌曲）
python scripts/bridge.py --mock
```

然后在电脑浏览器打开 <http://127.0.0.1:37280/preview/>，可以预览全部 4 页，并在顶部切换「能量 / 委托」的示例场景。
预览里的组件运行在和 PhoneBox 一样的 `sandbox="allow-scripts"` iframe 中。加上 `?debug=1` 会改成同源 iframe，方便用开发者工具调试。
`dist/widgets/*.html` 是每个组件的独立页面，可以直接打开调试（会自动使用内置 Mock 数据）。

### 导入 PhoneBox

1. 打开 PhoneBox 设置页 <http://127.0.0.1:8765> → **Pages** → **Import**，选择 `dist/zzz-pages.json`
   （只想导入其中一页，就选 `dist/pages/<page>.json`）。
2. PhoneBox 会提示「文件里包含 Custom HTML」，**选 OK** 才会保留组件代码，选 Cancel 会把组件导成空的。
3. 选择「替换全部页面」还是「追加到现有页面之后」，最后点 **Save**。

> 页面之间的跳转（底部跳转栏、卡片点击）用的是**页面标题**（`phonebox.goto('ZZZ Quotas')`），因为 PhoneBox 导入时会重新生成页面 id。
> 如果在 PhoneBox 里改了页面标题，要同步修改 `theme.config.json` 的 `pages` 字段，然后重新构建、重新导入。

### 让手机访问辅助服务

Custom HTML 组件运行在手机上，素材、字体和音乐都要从电脑上的辅助服务（默认端口 37280）获取：

- **USB 连接**：运行 `powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch`，它会持续维护 `adb reverse tcp:37280`。
  PhoneBox 只会删除它自己那条端口规则，不影响这条。此时 `bridge` 保持默认的 `http://127.0.0.1:37280` 即可。
- **Wi-Fi 连接**：在 `.env` 里设置 `BRIDGE_HOST=0.0.0.0`（Windows 防火墙需放行 37280 端口），
  然后用 `python scripts/build.py --bridge http://<电脑局域网IP>:37280` 重新构建并导入。

辅助服务没启动时页面也能显示：图片回退为内置占位图，音乐页回退为「无桥预览」模式（模拟进度、没有声音），每 10 秒尝试重连一次。

---

## 各页面说明

### 页面 1 · 主页

整页是一个 12×6 的 `home-screen.html`：

- **左右分栏**：左侧约 35% 是深色工业区（上方签到票根、下方天气卡），右侧约 65% 是不被遮挡的影画展台，中间一道斜切分隔线。
- **影画展台**：从辅助服务的 `GET /api/local-assets/mindscapes` 随机取一张影画，每 `home.mindscapeSeconds`（默认 60）秒交叉淡入轮换；
  点影画本身或底栏「换影画」可手动换。辅助服务不可用时回退到 `assets/home/poster-1.*`。
- **顶部状态栏**：用户胶囊（`home.avatar` / `home.operator`），`Lv.` 数字和旁边的进度条显示**手机电量**
  （浏览器电池 API、宿主推送，或每 20 秒从辅助服务的 `/api/phone/battery` 读取 ADB 电量）。ADB 需要连接已授权调试的手机，可用 `ADB_PATH` 指定程序路径。充电时变荧光绿并带 ⚡，≤20% 橙红闪烁。
  右侧是三个 AI 的 5 小时剩余额度胶囊（点击跳 Quotas）。
- **月度签到票根**（左上）：按当前月份取 `local-assets/check-in-tickets-v2/` 里的票根（`GET /api/local-assets/tickets`），
  日期写在左上黑色胶囊里，时间写在虚线下方的白纸区。没有素材时画一张同尺寸的占位票根。
- **天气卡**（左下）：订阅 PhoneBox 的 `weather` 数据（兼容 `temp` / `current.temperature_2m`、`desc` / `condition`、
  `humidity`、`high` / `low`、`city`、`code` 等字段），没有数据时显示「等待天气同步」。
- **底部图标栏**：换影画 / 能量槽 / 音像店 / 委托。

旧的 `home-statusbar / home-filmstrip / home-poster / home-dock` 组件仍保留在 `src/widgets/`，想用旧布局可以自己在 `home.layout.json` 里引用。

> `local-assets/` 是被 git 忽略的私有素材库（不可再分发），由辅助服务的 `/local-assets/<path>` 提供，**不要**复制到 `assets/`。

### 页面 2 · AI Quotas

- 数据来自 `phonebox.on('quotas')`，按 provider id 匹配：`antigravity`、`codex`、`claude`。
- PhoneBox 未提供有效的 Antigravity 额度时，组件每 60 秒从辅助服务的 `/api/quotas/antigravity` 获取数据。辅助服务使用已登录的 Antigravity CLI，可用 `AGY_PATH`（或 `AGY_BIN`）指定程序路径。PhoneBox 提供有效额度后优先使用其数据。
- PhoneBox 里的 `percent` 是**已用量**，页面显示的是剩余量 `100 - percent`。
- `quotaWindow` 决定显示哪一条额度：`shortest`（默认，窗口最短的那条，一般是 5 小时窗口）、`weekly`，或者 label 里包含的关键字。
- 主轨：剩余额度，红线位于 20%，低于 20% 时整张卡片变成橙红警示态。
- 细轨：距离重置的剩余时间占整个窗口的比例，下方显示 `2h 17m 后重置`。

**替换角色形象**：把文件放到 `assets/agents/` 下，按 `theme.config.json → agents.<key>.avatar` 里的顺序查找，第一个加载成功的生效：

| 扩展名 | 渲染方式 |
|---|---|
| `.png .jpg .gif .webp .apng .svg` | `<img>` |
| `.webm .mp4` | 静音、循环、自动播放的 `<video>`（WebM 支持透明背景） |
| `.json` | Lottie 动画（需要把 `lottie.min.js` 放到 `assets/vendor/`） |

例如把 `"avatar": ["agents/claude.webm", "agents/claude.png", "agents/claude.svg"]` 写进配置，重新构建即可，不用改任何代码。

### 页面 3 · 音乐播放器

- `夜鹿歌单`：中央唱盘播放当前歌曲，6 个盘位是从歌单里随机抽的另外 6 首。点盘位直接切歌；播完后随机播下一首（避开最近播过的几首），盘位重新抽取。
- `喜爱歌单`：左侧 3 个盘位是 -1 / -2 / -3，右侧 3 个是 +1 / +2 / +3。播完后顺序播下一首，盘位跟着滚动。
- 两个歌单各自记住播放进度，切换 Tab 后再切回来会从原来的位置继续。
- 播放队列由辅助服务统一管理（状态保存在 `scripts/zzz_bridge/.state.json`），所以转屏、保存配置导致组件重建后，播放能接上。

#### 播放链路

```
手机组件 ──fetch──▶ bridge :37280 ──▶ NeteaseCloudMusicApi :3000 (本机)
   │                   └ 持有 NCM_COOKIE（不会下发到手机）
   └ <audio src="bridge/music/stream/<id>">  ← 每次 302 跳到新获取的直链（直链会过期）
```

| `MUSIC_ENGINE` | 声音从哪里出来 | 说明 |
|---|---|---|
| `phone`（默认） | 手机（或手机连接的蓝牙设备） | 零额外安装。PhoneBox 的 WebView 允许自动播放 |
| `pc` | 电脑 | 需要安装 [mpv](https://mpv.io)，并在 `.env` 设置 `MPV_PATH`。手机页面只作为遥控器 |

> mpv 引擎（`scripts/zzz_bridge/mpv_engine.py`）是按 mpv JSON IPC 协议编写的，**目前还没有在装了 mpv 的机器上实测过**。

#### 接入网易云

1. 安装 Node.js 后，在仓库根目录执行一次 `cd scripts/ncm-api && npm install`，依赖保存在 E 盘项目内。
   PowerShell 5 请分两行执行 `cd scripts/ncm-api` 和 `npm install`，完成后回到仓库根目录。
2. 运行 `python scripts/bridge.py`（不加 `--mock`），打开 <http://127.0.0.1:37280/ncm/setup>，也可点击预览顶部的「🎵 网易云配置」。
3. 用网易云 App 扫二维码确认登录，选择夜鹿和喜爱歌单，点击 **保存并立即重载歌单**，再点「打开音乐页」。
   喜爱歌单默认使用「我喜欢的音乐」，也可粘贴任意歌单 ID / 完整分享链接；只配置一个歌单也能使用。

桥接会自动启动 `scripts/ncm-api/server.mjs`（默认 `127.0.0.1:3000`），退出时关闭自己启动的进程。
已有 API 服务会直接复用；`--no-ncm-spawn` 关闭自动启动，也可在 `.env` 用 `NCM_API_BASE` 指向自己的兼容服务。
配置页会自动创建或更新被 git 忽略的 `.env`，扫码 Cookie 不会返回到浏览器。配置页及 `/ncm/api/*` **只允许本机访问**，即使桥接监听 `0.0.0.0` 也一样。
`--env <路径>` 会将向导设置保存到指定文件；`--host` / `--port` / `--mock` / `--pc` 在重载后仍优先，环境变量也优先于文件。
音质可选 standard / higher / exhigh / lossless；高音质无完整音源时会重试 standard，跳过 30 秒试听。
API 不可用时仍会回退到 Mock 歌曲；修复服务后保存或重载即可重新连接。

无法播放的歌曲（版权、地区、VIP 限制）会提示后自动跳过。

### 页面 4 · AI 工作进度

- `phonebox.on('work')`：按 `tool` 字段匹配 `antigravity`、`codex`、`claude` 的会话，取最需要关注的那个（waiting > busy > idle）。
- `phonebox.on('push')`：键名为 `zzz-task-antigravity`、`zzz-task-codex`、`zzz-task-claude` 的上报会覆盖会话状态；超过 `work.staleMinutes`（默认 30 分钟）没更新的上报会被忽略。
- 横幅：任一 AI 出错 → `ERROR`（红）；需要你处理 → `ACTION`（橙）；有任务在跑 → `RUNNING`（黄橙渐变带扫光）；否则 `IDLE`（深灰）。
- 每一行：有 `step/total` 或 `progress` 时显示进度条和百分比，否则显示状态和已耗时。

#### 上报任务阶段

```powershell
python scripts/push-task.py codex "正在跑测试" --step 2 --total 4 --start
python scripts/push-task.py antigravity "方案完成" --level ok
python scripts/push-task.py claude "等待审查" --level waiting --project zzz-theme
python scripts/push-task.py codex "构建失败" --level error
python scripts/push-task.py codex --clear
```

也可以直接用 curl 调 PhoneBox 的 webhook：

```sh
curl -X POST "http://127.0.0.1:8765/api/push/zzz-task-codex?ttl=3600" \
     -H "Content-Type: application/json" \
     -d '{"value":"正在跑测试","step":2,"total":4}'
```

| 字段 | 含义 |
|---|---|
| `value` | 阶段文字（必填） |
| `step`, `total` | 步骤进度，例如 2 / 4 |
| `progress` | 0–1 或 0–100，没有步骤数时使用 |
| `level` | `ok` / `running` / `waiting` / `warn` / `error` |
| `project` | 显示在 AI 名称旁边的项目名 |
| `startedAt` | 毫秒时间戳，已耗时从这里开始算（`--start` 会自动填当前时间） |

本机调用不需要密钥。从其他机器推送要走 `https://<电脑>:8766`，并把 webhook key 放进环境变量 `PHONEBOX_WEBHOOK_KEY`（不要写在命令行参数里）。

---

## 自定义

- **颜色、描边、斜切角度、字体**：都在 `src/shared/tokens.css`，修改后重新构建并导入。
- **文案和素材路径**：在 `theme.config.json` 里改。
- **不想依赖辅助服务显示图片**：把小图片的路径写进 `inlineAssets`，然后运行 `python scripts/build.py --inline`，图片会以 base64 内嵌进组件。
  注意每个组件都会复制一份，PhoneBox 的 `config.json` 会变大，总量建议不要超过 1.5 MB。

## 技术要点（核对过 PhoneBox 源码）

- Custom HTML 组件运行在 `sandbox="allow-scripts"` 的 srcdoc iframe 中，是 opaque origin：
  - **没有 `localStorage`**；
  - 相对路径会解析到 PhoneBox 的 APK 资源目录，**不能用 `./assets/...`**；
  - 跨域请求要求服务端返回 `Access-Control-Allow-Origin: *`（辅助服务已设置，预检请求还会返回 `Access-Control-Allow-Private-Network: true`）。
- 每个组件是独立的 iframe，所以构建脚本会把 `tokens.css`、`base.css`、`zzz-core.js` 注入到每个组件的 `<!--ZZZ:HEAD-->` 位置。
- 用到的数据接口：`phonebox.on('quotas' | 'work' | 'push', fn)`、`phonebox.goto(标题)`；push 数据结构是 `{ key: { data, at, expiresAt } }`。

## 安全

- 仓库和示例文件里不包含任何密钥、PhoneBox `config.json`、webhook token 或网易云 Cookie。`.env` 和 `theme.config.json` 都已被 git 忽略。
- 网易云 Cookie 只在辅助服务进程内使用，`/healthz` 和日志只会显示「是否已设置」。
- 辅助服务默认只监听 `127.0.0.1`。改成 `0.0.0.0` 后，局域网内的设备都能控制播放、读取 `assets/` 里的文件，但读不到 `.env`（静态目录有路径穿越检查）。

## 常见问题

- **PhoneBox 设置页打不开，或 `/api/push` 返回 404**：先确认 8765 端口上运行的确实是 PhoneBox 的 agent。
- **音乐页一直显示「无桥预览」**：检查辅助服务是否在运行、USB 端口映射是否生效（`adb reverse --list`），或者 Wi-Fi 模式下的局域网地址是否正确。
- **字体看起来不对**：先运行 `python scripts/fetch-fonts.py`。组件会从辅助服务加载字体，所以手机也需要能访问辅助服务。
