<div align="center">

<img src="docs/images/logo.png" width="164" alt="zzz-phonebox-style logo">

# zzz-phonebox-style

**把一台闲置的横屏安卓手机，变成「新艾利都」风格的 AI 工作站桌面副屏**

磁带未来主义 × 街头酸性黄绿 · 为 [PhoneBox](https://github.com/ersinkoc/phonebox) 打造的 4 页全屏交互主题

<p>
  <a href="README.md"><b>简体中文</b></a> &nbsp;·&nbsp; <a href="README.en.md">English</a>
</p>

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-D8FA00?style=for-the-badge&labelColor=0B0B0D" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.9%2B-D8FA00?style=for-the-badge&labelColor=0B0B0D&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Bridge-Zero%20Deps-10C9A0?style=for-the-badge&labelColor=0B0B0D" alt="Zero Deps">
  <img src="https://img.shields.io/badge/Tests-69%20Passed-B86BFF?style=for-the-badge&labelColor=0B0B0D" alt="69 Offline Tests">
  <img src="https://img.shields.io/badge/Target-Android%20Landscape-FF8A3D?style=for-the-badge&labelColor=0B0B0D&logo=android&logoColor=white" alt="Android Landscape">
</p>

<p>
  <a href="#-页面实机预览">页面预览</a> &nbsp;·&nbsp;
  <a href="#-核心特性">核心特性</a> &nbsp;·&nbsp;
  <a href="#-系统架构">系统架构</a> &nbsp;·&nbsp;
  <a href="#-快速开始5-分钟上手">快速开始</a> &nbsp;·&nbsp;
  <a href="#-详细配置指南">详细指南</a> &nbsp;·&nbsp;
  <a href="#-视觉规范与自定义">视觉规范</a> &nbsp;·&nbsp;
  <a href="#-常见问题">常见问题</a>
</p>

<br>

<img src="docs/images/poster-overview.jpg" alt="zzz-phonebox-style 四页实机总览：主页终端 / 三人小队能量槽 / 唱针音像店 / HDD 委托板" width="720">

<sub>▲ 实机预览总览：<b>01 主页终端</b> · <b>02 三人小队能量槽</b> · <b>03 唱针音像店（网易云）</b> · <b>04 HDD 委托任务板</b></sub>

</div>

<br>

> [!NOTE]
> **声明与素材说明**
> - 本项目为**非官方同人风格主题**，视觉灵感来自《绝区零》（Zenless Zone Zero），与米哈游 / HoYoverse 无任何关联。
> - 仓库源码与随库分发的占位素材**不包含**任何游戏官方美术或受版权保护的字体（默认角色、海报与店铺背景均为原创 SVG；项目图标为同人插画，其中出现的游戏标识归 HoYoverse 所有）。
> - 上方及下文实机截图展示了接入个人本地素材库（`local-assets/`，默认被 `.gitignore` 忽略、不随仓库分发）与网易云歌单后的完整效果；未放置私有素材时，组件会自动平滑回退至仓库自带的原创 SVG 占位图。

---

## ✨ 核心特性

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🎞️ 4 页全屏横屏终端</h3>
      专为 PhoneBox <b>12×6 横屏网格</b>打造：主页终端、AI 额度战斗 HUD、六盘位音像店、HDD 委托任务卡，远距离高对比可读、支持触控切页与交互。
    </td>
    <td width="50%" valign="top">
      <h3>⚡ 三人小队 AI 额度监控</h3>
      同时追踪 <b>Gemini (Antigravity)</b>、<b>GPT (Codex)</b>、<b>Claude</b>：5 小时会话额度映射为「HP 条」，7 天周额度映射为「能量条」，低于 20% 自动切入告警态并给出主力轮换建议。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>💿 网易云六盘位音像店</h3>
      内置本机扫码 / Cookie 配置向导、双歌单模式（随机 6 盘位 / 顺序 ±3 盘位）、本地封面规范去重缓存与音频代理、跨组件重建续播，支持手机直出或电脑 <code>mpv</code> 播放。
    </td>
    <td width="50%" valign="top">
      <h3>📋 HDD 联合委托进度板</h3>
      自动融合 PhoneBox <code>work</code> 会话与外部脚本 / AI Hooks 推送的阶段、步骤条与状态等级，顶栏横幅按优先级在 <b>IDLE / RUNNING / ACTION / ERROR</b> 之间实时切换。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔋 ADB 手机遥测与额度兜底</h3>
      通过 ADB 读取手机电量显示为主页绳匠 <code>Lv.</code> 等级（区分充电与低电态）；当 PhoneBox 未提供 Antigravity 额度时，由桥接服务调用本地 <code>agy</code> CLI 自动补全。
    </td>
    <td width="50%" valign="top">
      <h3>🪶 零外部依赖 & 优雅降级</h3>
      构建脚本与 <code>zzz-bridge</code> 仅依赖 <b>Python 3.9+ 标准库</b>，无需 <code>pip install</code>；桥接离线时图片回退占位图、音乐页自动切换「无桥预览」并每 10 秒静默重连。
    </td>
  </tr>
</table>

---

## 🖼️ 页面实机预览

### 四大核心页面

| 编号 | 页面名称 | 核心模块与交互 |
|:---:|---|---|
| **01** | **ZZZ Home** · 新艾利都终端 | 影画轮播背景（支持一键切换）、用户胶囊（ADB 电量映射 `Lv.`）、三 AI 额度胶囊、月度签到票根时钟、天气卡、底部导航栏 |
| **02** | **ZZZ Quotas** · 三人小队能量槽 | 战斗 HUD 风格双窗口血条/能量条、三人斜切角色展台、重置倒计时、主力低于阈值自动推荐轮换、邦布 Eous 展框 |
| **03** | **ZZZ Music** · 唱针音像店 | 左半屏音像店场景、右半屏双歌单切页（`夜鹿歌单` 随机 6 盘 / `喜爱歌单` 顺序 ±3 盘）、中央旋转黑胶与播控按键 |
| **04** | **ZZZ Work** · HDD 委托任务卡 | 顶部高辨识度状态横幅、委托人/目标概览、三 AI 实时阶段/耗时/进度条、底部小队在线状态条 |

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/poster-home.jpg" alt="ZZZ Home 新艾利都终端">
      <br><sub><b>01 · ZZZ Home（主页终端）</b>：左侧月度票根时钟 + 天气，右侧全幅影画轮播，顶栏实时显示电量等级与三 AI 额度</sub>
    </td>
    <td width="50%">
      <img src="docs/images/poster-quotas.jpg" alt="ZZZ Quotas 三人小队能量槽">
      <br><sub><b>02 · ZZZ Quotas（能量槽）</b>：战斗 HUD 血条（5h）+ 能量条（7d）、三角色斜切展台、重置倒计时与主力自动路由</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/images/poster-music.jpg" alt="ZZZ Music 唱针音像店">
      <br><sub><b>03 · ZZZ Music（音像店）</b>：接入网易云真实歌单与本地封面缓存，点击任意外圈唱片即刻切歌，中央黑胶同步旋转</sub>
    </td>
    <td width="50%">
      <img src="docs/images/poster-work.jpg" alt="ZZZ Work HDD 委托任务卡">
      <br><sub><b>04 · ZZZ Work（委托板）</b>：实时显示三 AI 协同阶段、进度条与耗时，顶栏按状态自动切换 <code>IDLE / RUNNING / ACTION / ERROR</code> 横幅</sub>
    </td>
  </tr>
</table>

### 动态状态与告警反馈

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/quotas-low.jpg" alt="额度低于 20% 告警态">
      <br><sub><b>低额度告警态</b>：任一 AI 剩余额度低于 20% 时，HUD 与角色展台自动切换橙红警示边框并提示切主力</sub>
    </td>
    <td width="50%">
      <img src="docs/images/work-running.jpg" alt="全部运行态 RUNNING 横幅">
      <br><sub><b>全部运行态（RUNNING）</b>：所有 AI 正常执行委托时，顶栏展示标志性明黄扫光横幅与实时步骤进度条</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/images/work-error.jpg" alt="委托异常 ERROR 横幅">
      <br><sub><b>异常拦截态（ERROR）</b>：任一 AI 上报 <code>error</code> 时，顶栏瞬间转为红色异常横幅并高亮定位报错项</sub>
    </td>
    <td width="50%">
      <img src="docs/images/preview.jpg" alt="桌面交互式预览工作台">
      <br><sub><b>桌面预览工作台（/preview/）</b>：1:1 模拟 PhoneBox 12×6 网格与沙箱协议，顶部可一键切换场景与测试各状态</sub>
    </td>
  </tr>
</table>

---

## 🏗️ 系统架构

<div align="center">
  <img src="docs/images/architecture.svg" alt="zzz-phonebox-style 系统架构图" width="100%">
</div>

<br>

- **宿主推送层（PhoneBox Agent `:8765`）**：负责通过 `window.phonebox.on(...)` 向沙箱 iframe 推送 `quotas`、`work`、`push` 与 `weather` 实时数据。
- **本地桥接层（`zzz-bridge` `:37280`）**：PhoneBox 的 Custom HTML 组件运行在 `sandbox="allow-scripts"` 的 `srcdoc` iframe（opaque origin）中，没有 `localStorage` 且无法使用相对路径。`scripts/bridge.py` 提供带 `CORS *` 与 `Private-Network` 响应头的统一本地服务，承载静态素材、OFL 字体、ADB 电量、Antigravity 额度兜底、网易云队列/封面缓存/音频流代理与桌面预览。
- **一键启动与启动器（`start.bat` → `/launcher/`）**：双击即完成配置生成、构建、`adb reverse` 与桥接启动，并在网页中管理 PhoneBox 地址、主页名片与连接设置，无需手动编辑配置文件。
- **构建产物（`scripts/build.py`）**：将 `tokens.css`、`base.css`、`zzz-core.js` 及 `theme.config.json` 内联注入到每个组件的 `<!--ZZZ:HEAD-->`，一键生成可导入 PhoneBox 的 `dist/zzz-pages.json`。

---

## 📋 环境要求

| 类别 | 组件 | 说明 |
|---|---|---|
| **必需** | 横屏安卓手机 + [PhoneBox](https://github.com/ersinkoc/phonebox) | 电脑端 PhoneBox Agent 正常运行（默认 `http://127.0.0.1:8765`） |
| **必需** | Python **3.9+** | 构建与桥接服务仅使用标准库，零第三方依赖 |
| **可选** | [ADB (platform-tools)](https://developer.android.com/tools/releases/platform-tools) | USB `adb reverse` 端口映射、主页手机电量遥测 |
| **推荐** | [Pillow](https://pypi.org/project/pillow/)（`pip install pillow`） | 把超大影画（常见 8–10K、约 20 MB 的 PNG）缩成屏幕尺寸再发给手机，换影画不卡顿；未安装时发送原图 |
| **可选** | [Node.js 18+](https://nodejs.org) | 运行本地 `NeteaseCloudMusicApi` 辅助进程（接入网易云音乐时必需） |
| **可选** | [mpv](https://mpv.io) | 启用 `MUSIC_ENGINE=pc` 由电脑出声（手机变为遥控器） |
| **可选** | Antigravity CLI (`agy`) | PhoneBox 未上报 Antigravity 额度时由桥接服务兜底拉取 |

---

## 🚀 快速开始（5 分钟上手）

> 只需要一台安卓手机、一根 USB 数据线（或同一 Wi-Fi），以及 **Python 3.9+**；全程基本在网页里点点鼠标就能完成。

> [!NOTE]
> **关于素材的提前说明**：仓库**已自带** 3 个 AI（Gemini / GPT / Claude）的立绘与头像图，开箱就能显示；但《绝区零》的**影画**、**月度签到票根（月卡图）**、店铺/街道场景图等版权素材**本仓库不提供**（未放置时会显示原创占位图）。如需截图同款完整效果，请自行前往 **bilibili** 等社区或网站寻找素材，详见 [本地私有素材](#6-本地私有素材可选--仓库不提供)。

### 第 1 步：准备并启动 PhoneBox

在启动本项目之前，请先把手机和电脑端的 [PhoneBox](https://github.com/ersinkoc/phonebox) 准备好：

1. **安装 PhoneBox**：前往 [PhoneBox 仓库](https://github.com/ersinkoc/phonebox) 下载并安装电脑端 **PhoneBox Agent** 与手机端 **PhoneBox App**。
2. **手机开启 USB 调试（推荐 USB 连接，最稳定）**：
   - 在安卓手机「设置 → 关于手机」中连续点击「版本号」开启**开发者选项**；
   - 进入「开发者选项」，打开 **USB 调试**；
   - 用数据线把手机连到电脑，手机弹出「允许 USB 调试吗？」时勾选始终允许并点 **允许**。
3. **启动 PhoneBox Agent**：在电脑上运行 PhoneBox Agent，确认手机屏幕已正常连上，且电脑浏览器可以打开 PhoneBox 设置页（默认 <http://127.0.0.1:8765>）。

> 💡 电脑上同时装好 [ADB (platform-tools)](https://developer.android.com/tools/releases/platform-tools) 并加入系统 `PATH`（很多安卓工具或 PhoneBox 也会自带），后面就可以自动完成 USB 端口映射与手机电量读取。

### 第 2 步：下载本项目并双击 `start.bat`

1. **获取项目**：点击 GitHub 页面右上角 **Code → Download ZIP** 解压到电脑（解压后请点进里面包含 `start.bat` 的那一层文件夹），或者执行：
   ```powershell
   git clone https://github.com/zaughterCoding/zzz-phonebox-style.git
   ```
   > 还没装 Python？到 [python.org](https://www.python.org/downloads/) 下载安装（3.9 以上），Windows 安装时记得勾选 **Add python.exe to PATH**。
2. **双击 `start.bat`**（macOS / Linux 在终端运行 `./start.sh`）。它会自动完成：
   - 首次运行时从模板生成 `theme.config.json` 与 `.env`；
   - 构建 PhoneBox 导入包 `dist/zzz-pages.json`；
   - 如果手机已用 USB 连好电脑，自动执行 `adb reverse` 端口映射；
   - 在**后台**启动本地桥接服务 `zzz-bridge`（端口 `37280`，无窗口，日志写入 `logs/bridge.log`）；
   - 自动在浏览器打开 **启动器** <http://127.0.0.1:37280/launcher/>。

<p align="center"><img src="docs/images/console.jpg" alt="双击 start.bat 后的命令行窗口输出" width="760"></p>

> [!IMPORTANT]
> 桥接服务在**后台**运行，命令行窗口可以直接关掉。以后每次开机后双击一次 `start.bat` 即可；
> 插拔 USB 线或重新打开手机 PhoneBox 后，页面会自动重连并补齐图片，无需额外操作。
> 重复双击 `start.bat` 不会启动第二个服务，而是直接打开已在运行的启动器。
> 要停止服务：双击 `stop.bat`（macOS / Linux 运行 `./stop.sh`），或在启动器 03 区点 **停止桥接**。

### 第 3 步：在启动器里配置名字、头像与 PhoneBox 地址

<p align="center"><img src="docs/images/poster-launcher.jpg" alt="新艾利都 · 启动器页面" width="640"></p>

打开启动器后，先确认顶部「桥接」徽标显示为绿色的 **在线 :37280**，然后按顺序操作：

| 区块 | 你要做的事 |
|---|---|
| **01 PhoneBox 地址** | 保持默认 `http://127.0.0.1:8765`（如你改过 PhoneBox 端口再修改），点 **保存并前往 ↗** 打开 PhoneBox 设置页（先开着页面，第 5 步导入会用到） |
| **02 主页名片** | 在输入框改成你的名字后记得点 **保存名字**；点 **上传新头像…** 选择本地图片（PNG / JPG / WebP / GIF，≤ 8 MB，建议正方形）。改完会自动更新导入包，以后随时可改且不用重新导入 |
| **03 连接与构建** | USB 连接保持默认 `http://127.0.0.1:37280` 即可；如果顶部或手机一直连不上，可点一下 **USB 端口映射（adb reverse）**。Wi-Fi 连接见 [连接手机](#3-连接手机wi-fi-与-usb) |

### 第 4 步：配置网易云歌单（想听自己歌单时做这步）

如果暂时不配置，音像店页面会先用内置示例歌曲占位；想接入自己的网易云歌单，按下面 3 步即可：

1. 确认电脑已安装 [Node.js 18+](https://nodejs.org)（安装时一路默认下一步即可）。
2. 在**项目根目录**空白处右键选择 **在终端中打开**（或在文件夹地址栏输入 `cmd` 回车），依次执行：
   ```powershell
   cd scripts/ncm-api
   npm install
   ```
   只需安装这一次，装完后**重新双击 `start.bat`** 让桥接拉起网易云接口服务。
3. 在启动器顶部点击 **🎵 网易云配置 ↗**，扫码登录账号 → 点「获取我的歌单」选择**夜鹿歌单（随机）**和**喜爱歌单（顺序）**（也可以直接粘贴歌单分享链接）→ 点 **保存并立即重载歌单**。

> 配置完不用重新导入 JSON，详见 [接入网易云音乐](#4-接入网易云音乐)。

### 第 5 步：回到 PhoneBox 导入 JSON

切换到第 3 步打开的 **PhoneBox 设置页**（`http://127.0.0.1:8765`）：

1. 进入 **Pages** → 点击 **Import**；
2. 选择本项目下的 `dist/zzz-pages.json`（如果找不到文件夹，直接在启动器 01 区或 03 区点 **下载导入包** 把 `zzz-pages.json` 保存到浏览器的「下载」文件夹再选择）；
3. 弹窗提示「包含 Custom HTML」时**一定要点 OK**（点 Cancel 会把组件代码清空）；
4. 选择「替换全部页面」（如果想保留自己原本的页面就选「追加到现有页面之后」），然后点击 **Save**。

等几秒钟，手机上就会出现 4 个 ZZZ 页面 🎉

### 第 6 步（可选）：补充本地素材与进阶功能

| 想要 | 怎么做 |
|---|---|
| 截图里的影画、月卡图（签到票根）、场景图 | **仓库未提供这些游戏美术素材**，需自行去 **bilibili** 等社区寻找或游戏内截图，放入 `local-assets/`，详见 [本地私有素材](#6-本地私有素材可选--仓库不提供) |
| 使用项目标配字体 | 在终端运行一次 `python scripts/fetch-fonts.py`（约 1 MB，SIL OFL 开源字体），再重新双击 `start.bat` |
| 手机实时显示 AI 任务进度 | 见 [上报 AI 任务进度](#5-上报-ai-任务进度hooks--webhook) |
| 先在电脑上看效果 | 启动器点 **桌面预览 ↗**，或打开 <http://127.0.0.1:37280/preview/> |

<details>
<summary><b>命令行方式（高级用户 / 不想用 start.bat）</b></summary>

```powershell
Copy-Item theme.config.example.json theme.config.json   # macOS / Linux: cp
Copy-Item .env.example .env
python scripts/fetch-fonts.py        # 可选：下载字体
python scripts/build.py              # 构建 dist/zzz-pages.json
python scripts/bridge.py --mock      # 启动桥接（--mock 使用内置示例歌曲）
```

`start.bat` 等价于 `python scripts/start.py`，额外参数会透传给 `bridge.py`，例如：

```powershell
start.bat --mock            # 使用内置示例歌曲
start.bat --pc              # 电脑用 mpv 出声
start.bat --no-browser      # 不自动打开启动器
start.bat --no-adb          # 不尝试 adb reverse
start.bat --foreground      # 桥接留在当前窗口前台运行（Ctrl+C 停止），便于调试
```

</details>

---

## 📖 详细配置指南

### 1. 启动器功能一览

启动器（<http://127.0.0.1:37280/launcher/>）把日常配置集中在一个页面里，所有设置都写入本机的 `theme.config.json`、`.env` 或 `local-assets/`，**只允许本机访问**。直接打开 `http://127.0.0.1:37280/` 也会跳转到这里。

| 位置 | 功能 | 写入位置 |
|---|---|---|
| 顶部徽标 | 桥接是否在线、当前音乐源（网易云 / 示例歌曲 / 错误提示）、导入包构建时间 | — |
| 快捷卡片 | 打开 PhoneBox 设置页、网易云配置向导、桌面预览 | — |
| **01 PhoneBox 地址** | 保存 PhoneBox Agent 设置页地址，一键前往导入 | `.env` 的 `PHONEBOX_URL`（`push-task.py` 也读取它） |
| **02 主页名片** | 修改主页左上角名字（1–24 字）；上传 PNG / JPG / WebP / GIF 头像（≤ 8 MB）或恢复默认 | `theme.config.json`、`local-assets/ui/avatar-custom.*` |
| **03 连接与构建** | 修改手机访问桥接的地址并重新构建；执行一次 `adb reverse`；下载导入包 | `theme.config.json` 的 `bridge` |

> [!TIP]
> **名字和头像改完不用重新导入**：手机主页每分钟向桥接拉取一次名片，1 分钟内自动生效。
> **改桥接地址或主题源码后需要重新导入**：点「保存并重新构建」，再到 PhoneBox 重新 Import `dist/zzz-pages.json`。

---

### 2. 导入 PhoneBox

1. 启动器点 **PhoneBox ↗**（或 01 区「保存并前往」）打开设置页 → **Pages** → **Import**，选择 `dist/zzz-pages.json`。
2. 弹窗提示「文件包含 Custom HTML」时**必须点击 OK**（点 Cancel 会将组件清空）。
3. 选择「替换全部页面」或「追加到现有页面之后」，点击 **Save** 同步到手机。

> [!IMPORTANT]
> 页面间跳转依据**页面标题**（如 `phonebox.goto('ZZZ Quotas')`），因为 PhoneBox 导入时会重新生成页面 ID。如果你在 PhoneBox 里重命名了页面，请同步修改 `theme.config.json` 中的 `pages` 字段，然后在启动器点「保存并重新构建」并重新导入。

---

### 3. 连接手机（Wi-Fi 与 USB）

手机上的页面需要访问电脑上的 `zzz-bridge`（端口 `37280`）来加载图片、字体与音乐。

<details open>
<summary><b>方式 A：USB 连接（推荐 · 最稳定）</b></summary>

1. 手机开启「USB 调试」并信任当前电脑，用数据线连接。
2. 桥接运行期间会**自动维持** `adb reverse tcp:37280`：手机插上（或拔插后重新插上）几秒内就会恢复映射，无需手动操作。
3. 启动器 03 区的地址保持默认 `http://127.0.0.1:37280`。

找不到 `adb` 时，在 `.env` 设置 `ADB_PATH`。PhoneBox 只管理它自己的 `tcp:8765` 规则，不会干扰 `37280`。不运行桥接、只想单独维持映射时，也可以用 `scripts\adb-reverse.ps1 -Watch`（macOS / Linux：`scripts/adb-reverse.sh`）。

</details>

<details>
<summary><b>方式 B：Wi-Fi 局域网</b></summary>

1. 用记事本打开项目根目录的 `.env`，把 `BRIDGE_HOST=127.0.0.1` 改为 `BRIDGE_HOST=0.0.0.0`，并在系统防火墙放行入站 TCP `37280`。
2. 双击 `stop.bat` 停止桥接，再重新双击 `start.bat`，让新的监听地址生效。
3. 在启动器 03 区填入电脑的局域网地址（如 `http://192.168.1.20:37280`），点 **保存并重新构建**。
4. 到 PhoneBox 重新导入 `dist/zzz-pages.json`。

> 监听 `0.0.0.0` 后，同一局域网内的设备都能访问素材与播控接口，请只在可信网络中使用；启动器与网易云向导仍然只允许本机访问。电脑 IP 变化（DHCP）后需重复第 3、4 步。

</details>

**连通性自检**：在手机浏览器访问 `http://127.0.0.1:37280/healthz`（Wi-Fi 模式换成电脑 IP），返回 `{"ok": true, ...}` 即表示链路正常。

---

### 4. 接入网易云音乐

<img src="docs/images/ncm-setup.jpg" alt="网易云音乐本地配置向导" align="right" width="340">

1. **安装本地 API 依赖（仅首次，需先安装 [Node.js 18+](https://nodejs.org)）**：
   在**项目根目录**空白处右键选择 **在终端中打开**（或在文件夹顶部地址栏输入 `cmd` 后回车），依次执行：
   ```powershell
   cd scripts/ncm-api
   npm install
   ```
   依赖只装在 `scripts/ncm-api/node_modules/`，不会污染全局环境。装好后**重新双击 `start.bat`**。

2. **打开配置向导**：启动器点 **🎵 网易云配置 ↗**（即 <http://127.0.0.1:37280/ncm/setup>）。桥接会自动拉起并托管本地 `NeteaseCloudMusicApi`（`127.0.0.1:3000`），顶部显示「运行中」即可继续：
   - **01 登录账号**：用网易云音乐 App 扫码确认；遇到「登录环境异常」时，展开下方折叠区粘贴浏览器 `MUSIC_U` Cookie。
   - **02 绑定歌单**：点「获取我的歌单」，分别选择**夜鹿歌单（随机）**和**喜爱歌单（顺序）**；也可以在网易云里点歌单「分享 → 复制链接」，直接把歌单 ID 或分享链接粘贴进去（建议用公开歌单；喜爱歌单留空时会自动使用「我喜欢的音乐」，只配一个也能用）。
   - **03 音质与输出**：选择音质（`standard` / `higher` / `exhigh` / `lossless`）和出声设备（手机 `phone` / 电脑 `pc`），点 **保存并立即重载歌单**，**无需重启，也无需重新导入 `dist/zzz-pages.json`**。

3. 回到启动器，顶部「音乐」徽标变为 **网易云** 即接入成功，手机切到音乐页或等几秒就会刷新为你的歌单。

> 🔒 登录 Cookie 只保存在本机被忽略的 `.env` 中，不会返回给浏览器或下发到手机；`/ncm/setup` 与 `/ncm/api/*` 强制只允许本机访问。

<br clear="right">

**歌单规则与缓存机制**

| 特性 | 说明 |
|---|---|
| **夜鹿歌单（随机）** | 避开最近播过的曲目随机切歌，外圈 6 盘位展示随机抽取的 6 首候选曲，点选即播 |
| **喜爱歌单（顺序）** | 按歌单顺序循环，左侧 `-1/-2/-3` 与右侧 `+1/+2/+3` 盘位随当前歌曲同步滚动 |
| **断点续播** | 队列与播放进度统一持久化在 `scripts/zzz_bridge/.state.json`，转屏或重载不丢进度 |
| **封面规范缓存** | 自动忽略网易云 `p1~p4.music.126.net` 轮换域名去重落盘至 `local-assets/.cover-cache`，带版本参数 `?v=<hash>` 防止旧图缓存，并做文件头校验与孤立文件清理 |
| **音频代理 & 降级** | 通过 `/music/stream/<id>` 代理 `Range` 音频流并缓存 5 分钟直链；无版权 / VIP 30 秒试听会自动降级或提示跳过 |
| **出声设备** | `phone`（默认）由手机 WebView / 蓝牙出声；`pc`（或 `start.bat --pc`）调用本机 `mpv` 出声，需安装 [mpv](https://mpv.io) 并在 `.env` 设 `MPV_PATH`（*注：mpv IPC 引擎尚未在实机完整验证，欢迎反馈*） |

---

### 5. 上报 AI 任务进度（Hooks & Webhook）

委托页会融合 PhoneBox 原生 `work` 会话与 push 键 `zzz-task-<agent>` 的主动上报（后者优先级更高，超过 `work.staleMinutes` 分钟未更新自动过期）。

**方式 A：使用配套脚本**（目标地址默认取启动器 01 区保存的 PhoneBox 地址）（`<agent>` 支持 `antigravity`/`gemini`、`codex`/`gpt`、`claude`）

```powershell
python scripts/push-task.py codex "正在跑测试" --step 2 --total 4 --start
python scripts/push-task.py gemini "方案完成" --level ok
python scripts/push-task.py claude "等待审查" --level waiting --project zzz-theme
python scripts/push-task.py codex "构建失败：2 个测试未通过" --level error
python scripts/push-task.py codex --clear
```

**方式 B：直接调用 PhoneBox Webhook**

```bash
curl -X POST "http://127.0.0.1:8765/api/push/zzz-task-codex?ttl=3600" \
  -H "Content-Type: application/json" \
  -d '{"value":"正在跑测试","step":2,"total":4,"level":"running","project":"api"}'
```

| 字段 | 必填 | 说明 |
|---|:---:|---|
| `value` | ✅ | 当前阶段描述文字 |
| `step` / `total` | — | 步骤计数（如 `2 / 4`），自动计算进度百分比 |
| `progress` | — | `0–1` 或 `0–100`，无 `step/total` 时直接驱动进度条 |
| `level` | — | `ok` / `running` / `waiting` / `warn` / `error`，决定高亮色与顶栏横幅 |
| `project` | — | 显示在 AI 名称下方的项目名 |
| `startedAt` | — | 毫秒时间戳，用于计算已耗时（脚本加 `--start` 自动填充） |

> [!TIP]
> **横幅优先级**：`ERROR`（红） > `ACTION`（橙，需人工介入） > `RUNNING`（黄橙扫光） > `IDLE`（待机）。把 `push-task.py` 接入 Claude Code / Codex Hooks 或 CI 脚本，即可让副屏实时亮灯提醒！跨机推送请走 `https://<PC>:8766` 并通过环境变量 `PHONEBOX_WEBHOOK_KEY` 鉴权。

---

### 6. 本地私有素材（可选 · 仓库不提供）

> [!IMPORTANT]
> 本仓库**已随库提供** 3 个 AI（Gemini / GPT / Claude）的立绘与头像图（位于 `assets/agents/`），开箱即可显示。
> 但本仓库**不提供**任何《绝区零》**影画**、**月度签到票根（月卡图）**、邦布展框、音像店/委托页场景背景等游戏美术素材（版权归 HoYoverse 所有）。README 截图中的完整效果来自作者本机的 `local-assets/` 私有素材库，该目录已被 `.gitignore` 忽略、**不会随仓库分发**。
> 不放这些素材也能正常构建与运行，对应位置会自动回退到仓库自带的原创 SVG 占位图。

如需截图中的完整效果，请**自行前往 bilibili 等社区或其他网站寻找素材**——例如 B 站有不少玩家整理分享的影画 / 月卡签到票根合集，也可以从游戏内自行截图——并遵守素材来源的使用说明，仅限个人使用、切勿二次分发。然后在项目根目录手动创建 `local-assets/`，按下表放置：

| 素材 | 放置路径 | 命名要求与说明 |
|---|---|---|
| **影画**（主页轮播背景） | `local-assets/mindscapes2/` 或 `local-assets/mindscapes/` | 文件名任意（png / jpg / webp 等图片），按文件名排序轮播；`mindscapes2/` 非空时优先使用 |
| **月度签到票根**（主页时钟） | `local-assets/check-in-tickets-v2/` | 文件名需包含**英文月份 + 年份**，如 `Inter-Knot Membership Ticket December 2025.png`；同一月份自动取最新年份 |
| **AI 角色头像** | `local-assets/agents/naigimi.jpg` · `gpt.jpg` · `claude.jpg` | 依次对应 Gemini / GPT / Claude，用于能量槽、委托页与顶栏胶囊 |
| **主页用户头像** | `local-assets/ui/avatar-user.png` | 主页左上角用户胶囊头像 |
| **邦布 Eous 展框** | `local-assets/ui/eous-portrait.png`（备选 `avatar-eous.png`） | 能量槽页右下角邦布展框 |
| **音像店背景** | `local-assets/music/elfy-shop-bg.jpg`（备选 `shop-bardic-needle.png`） | 音乐页左半屏店铺场景 |
| **委托页场景图** | `local-assets/work/sixth-street-station.png`（备选 `sixth-street.png` / `poi-hdd.png`） | 委托页顶部横幅背景 |

放置完成后的目录示例：

```text
local-assets/
├─ mindscapes2/           01 - 安比 · 德玛拉.png  02 - 比利 · 奇德.png  ...
├─ check-in-tickets-v2/   Inter-Knot Membership Ticket January 2026.png  ...
├─ agents/                naigimi.jpg  gpt.jpg  claude.jpg
├─ ui/                    avatar-user.png  eous-portrait.png  avatar-eous.png
├─ music/                 elfy-shop-bg.jpg
└─ work/                  sixth-street-station.png
```

> [!TIP]
> 以上每一项都是**可选**的，缺哪项就只回退哪项。想用自己的文件名或路径，修改 `theme.config.json` 中对应的候选数组即可（见下文 [替换角色立绘、影画与背景素材](#替换角色立绘影画与背景素材)）。`local-assets/.cover-cache/` 是网易云封面缓存，`local-assets/.scaled-cache/` 是影画的屏幕尺寸副本（安装 Pillow 后自动生成），二者均由桥接服务维护，无需手动放置。

放好素材后无需重新导入，刷新手机页面或等待组件自动轮换即可生效（换了 `theme.config.json` 中的路径才需要重新构建导入）。

---

### 7. 命令行构建与桌面预览

`scripts/build.py` 读取 `theme.config.json` 后会生成三类产物：

| 输出路径 | 用途 |
|---|---|
| `dist/zzz-pages.json` | 完整 4 页合集，直接导入 PhoneBox |
| `dist/pages/<page>.json` | 单页 JSON，适合只想导入/更新某一页时使用 |
| `dist/widgets/*.html` | 各组件独立调试页（无 PhoneBox 时自动注入内置 Mock 数据） |

常用构建参数：

```powershell
python scripts/build.py --bridge http://192.168.1.20:37280   # 指定手机访问的桥接地址（Wi-Fi 模式）
python scripts/build.py --config my.theme.json               # 指定自定义配置文件
python scripts/build.py --inline                             # 将 inlineAssets 中的小图以 Base64 内嵌
```

> [!TIP]
> 预览页 `/preview/` 支持通过 `#1` ~ `#4` 直达对应页面；修改 `src/` 或 `theme.config.json` 后，重新运行 `python scripts/build.py` 并刷新浏览器即可生效，**无需重启** `bridge.py`。

---

## 🎨 视觉规范与自定义

### 视觉 Token 体系（一处改色，全局生效）

所有配色、描边、斜切角度、渐变血条与字体都集中在 [`src/shared/tokens.css`](src/shared/tokens.css)，改完重新运行 `python scripts/build.py` 即可全局同步：

<div align="center">
  <img src="docs/images/design-tokens.svg" alt="ZZZ PhoneBox 视觉配色与字体 Token 规范" width="100%">
</div>

### 替换角色立绘、影画与背景素材

将你的素材放进 `assets/`（非 `.svg` 文件默认被 `.gitignore` 忽略），在 `theme.config.json` 按优先级数组列出候选路径，**首个加载成功的生效**：

```jsonc
"agents": {
  "claude": {
    "avatar": ["agents/claude.webm", "agents/claude-normal.jpeg", "agents/claude.svg"]
  }
}
```

| 支持格式 | 渲染方式 | 适用位置与配置项 |
|---|---|---|
| `.png .jpg .jpeg .webp .gif .apng .svg` | `<img>` | 角色立绘 `agents.<key>.avatar` / `hudAvatar` / `workAvatar`、店铺背景 `music.shopBg`、委托背景 `work.bannerBg` |
| `.webm .mp4` | 静音循环自动播放 `<video>` | 支持透明通道 WebM 角色动态立绘或背景 |
| `.json` | Lottie 矢量动画 | 需将 `lottie.min.js` 放入 `assets/vendor/` |
| `local-assets/mindscapes2/`（优先）或 `mindscapes/` | 随机影画轮播 | 主页全屏影画背景，每 `home.mindscapeSeconds` 秒切换；为空时回退 `home.posters` |
| `local-assets/check-in-tickets-v2/` | 按月自动匹配票根 | 文件名含英文月份与年份（如 `December 2026.png`），自动取当前月份最新年份 |

> `local-assets/` 为被 git 忽略的**本地私有素材库**，通过 `/local-assets/<path>` 提供给手机端，切勿提交到公开仓库。

---

## ⚙️ 配置参考

> 日常使用通过**启动器**修改即可（PhoneBox 地址、主页名字与头像、桥接地址）；下表供需要手动编辑 `theme.config.json` / `.env` 的高级用户参考，改完后重新双击 `start.bat` 生效。

<details>
<summary><b><code>theme.config.json</code> 核心配置项</b></summary>

| 字段 | 默认值 | 说明 |
|---|---|---|
| `bridge` | `http://127.0.0.1:37280` | 手机访问桥接服务的地址（可被 `--bridge` 覆盖） |
| `pages.*` | `ZZZ Home` 等 | 4 个页面的标题，同时用于 `phonebox.goto()` 跳转 |
| `quotaWindow` | `shortest` | 主展示窗口：`shortest`（最短/5h）、`weekly`（7d）或 label 关键字 |
| `agents.<key>` | `gemini` / `gpt` / `claude` | 名称、副标题与三套头像候选列表 |
| `home.operator` / `home.avatar` | `Zaughter` | 主页顶部用户胶囊名称与头像 |
| `home.mindscapeSeconds` | `15` | 主页影画自动轮换间隔（秒，5–3600）；也可在启动器「主页名片」里修改，手机端 1 分钟内自动生效 |
| `music.tabs` | `夜鹿歌单` / `喜爱歌单` | 音像店两个 Tab 的显示标题 |
| `quotas.lead` / `quotas.threshold` | `gemini` / `30` | 能量槽主力 AI 及触发自动轮换建议的剩余百分比阈值 |
| `work.pushPrefix` / `work.staleMinutes` | `zzz-task-` / `30` | push 键前缀与过期忽略时长 |
| `inlineAssets` | `[]` | 配合 `build.py --inline` 内嵌的小图路径列表 |

</details>

<details>
<summary><b><code>.env</code> 环境变量与命令行参数</b></summary>

| 变量 | 默认值 | 说明 |
|---|---|---|
| `BRIDGE_HOST` / `BRIDGE_PORT` | `127.0.0.1` / `37280` | Wi-Fi 模式将 `BRIDGE_HOST` 设为 `0.0.0.0` |
| `ADB_PATH` / `AGY_PATH` | — | `adb` 或 Antigravity CLI (`agy`) 不在 `PATH` 时指定完整路径 |
| `MUSIC_SOURCE` | `auto` | `auto`（API 可达且配了歌单/UID 时自动连网易云）/ `ncm` / `mock` |
| `MUSIC_ENGINE` / `MPV_PATH` | `phone` / `mpv` | `phone`（手机出声）或 `pc`（电脑 `mpv` 出声） |
| `NCM_API_BASE` | `http://127.0.0.1:3000` | 本地或自建兼容 `NeteaseCloudMusicApi` 地址 |
| `NCM_NIGHT_PLAYLIST_ID` / `NCM_FAV_PLAYLIST_ID` | — | 歌单 ID 或完整分享链接 |
| `NCM_UID` | — | 网易云 UID（喜爱歌单留空时自动取「我喜欢的音乐」） |
| `NCM_LEVEL` | `exhigh` | `standard` / `higher` / `exhigh` / `lossless` |
| `NCM_COOKIE` | — | 向导登录后自动写入（**机密，仅本机保存**） |
| `PHONEBOX_URL` / `PHONEBOX_WEBHOOK_KEY` | — | `push-task.py` 目标地址与跨机鉴权密钥 |

命令行参数 `--host` / `--port` / `--mock` / `--pc` / `--no-ncm-spawn` / `--env <路径>` 优先级高于 `.env`。

</details>

<details>
<summary><b><code>zzz-bridge</code> HTTP 接口一览</b></summary>

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/healthz` | 桥接与音乐源状态（不含任何机密） |
| `GET` | `/assets/<path>`、`/local-assets/<path>` | 静态素材与私有素材库（带路径穿越校验与 `Range` 支持） |
| `GET` | `/api/local-assets/mindscapes`、`/api/local-assets/tickets` | 影画清单、月度票根映射表 |
| `GET` | `/api/phone/battery`、`/api/quotas/antigravity` | ADB 手机电量、Antigravity CLI 额度兜底 |
| `GET` | `/music/state` | 播放队列、当前歌曲、盘位与播放进度快照 |
| `POST` | `/music/mode?m=night\|fav`、`/music/play?id=`、`/music/next`、`/music/prev`、`/music/toggle`、`/music/reload` | 歌单切换与播控 |
| `GET` | `/music/cover/<id>?v=<hash>` | 网易云专辑封面代理与本地规范去重缓存 |
| `GET` | `/music/stream/<id>` | 网易云音频流代理（支持 `Range` 拖动与过期自动刷新；Mock 模式输出合成 WAV） |
| `GET` | `/preview/`、`/ncm/setup` | 桌面预览工作台、网易云配置向导（`/ncm/*` 严格限制仅本机访问） |
| `GET` | `/launcher/`、`/launcher/api/*` | 启动器页面与其接口（仅本机访问） |
| `GET` | `/api/profile` | 主页名片（名字与头像），手机主页每分钟轮询 |

</details>

---

## ❓ 常见问题

<details>
<summary><b>双击 start.bat 后窗口一闪而过 / 提示找不到 python</b></summary>

- 说明系统没有可用的 Python 3.9+。到 [python.org](https://www.python.org/downloads/) 安装，安装时勾选 **Add python.exe to PATH**，然后重新双击。
- `start.bat` 会优先使用 Windows 的 `py -3` 启动器，其次才是 `python`；出错时窗口会停住（`pause`），请把窗口里的报错一并带上提 Issue。

</details>

<details>
<summary><b>start.bat 提示「port 37280 is taken by an older bridge」或「already in use」</b></summary>

- 端口 `37280` 被另一个旧的桥接进程占用（例如之前用命令行手动运行过 `bridge.py`）。关闭那个命令行窗口，或在任务管理器里结束对应的 `python.exe`，再重新双击 `start.bat`。
- 如果确实需要同时运行两份，可以换端口：`start.bat --port 37290`（手机端地址也要相应修改并重新构建导入）。
- 若提示「a bridge is already running … opening its launcher」，说明服务已经在运行，这是正常的：它会直接帮你打开启动器。

</details>

<details>
<summary><b>浏览器没有自动打开启动器 / 启动器打不开</b></summary>

- 手动访问 <http://127.0.0.1:37280/launcher/>。
- 重新双击 `start.bat`：它会启动桥接，或在已运行时直接打开启动器；启动失败时窗口会显示 `logs/bridge.log` 的最后几行。
- 启动器只允许本机访问，用手机或其他电脑打开会被拒绝，这是预期行为。

</details>

<details>
<summary><b>导入后页面空白 / 只有黑底</b></summary>

- 导入提示「包含 Custom HTML」时必须点 **OK**，点 Cancel 会清空组件代码，重新导入即可。
- 确认导入的是构建产物 `dist/zzz-pages.json`，而非源码 `src/pages/*.layout.json`。

</details>

<details>
<summary><b>图片都是占位图、字体没生效，或音乐页一直显示 OFFLINE</b></summary>

说明手机尚未连通 `zzz-bridge`：
1. 确认桥接在运行：启动器顶部「桥接」显示在线（没有就重新双击 `start.bat`）。
2. USB 模式：桥接会自动维持映射；仍不通时运行 `adb devices` 确认手机已授权 USB 调试，`adb reverse --list` 应包含 `tcp:37280 tcp:37280`。
3. Wi-Fi 模式：确认 `.env` 中 `BRIDGE_HOST=0.0.0.0`、防火墙放行 37280，且启动器 03 区填的是电脑当前局域网 IP（改完需重新构建并导入）。
4. 手机浏览器访问 `http://127.0.0.1:37280/healthz` 自检；字体需先运行 `python scripts/fetch-fonts.py`。桥接恢复后，页面会在几秒内自动重新加载图片与数据，无需刷新。

</details>

<details>
<summary><b>音乐页一直显示 MOCK 或扫码提示「登录环境异常」</b></summary>

- 确认启动时没有加 `--mock`，且在 `scripts/ncm-api` 执行过 `npm install`（装完需重新双击 `start.bat`）。启动器顶部「音乐」徽标悬停可看到具体错误。
- `MUSIC_SOURCE=auto` 需要本地 NCM API 可达**且**至少配置了一个歌单 ID 或 UID。
- 扫码遇到「登录环境异常」时，在 `/ncm/setup` 展开「用浏览器 MUSIC_U Cookie 登录」粘贴浏览器 `music.163.com` 的 `MUSIC_U` 即可。

</details>

<details>
<summary><b>能量槽显示「未接入」、委托页不更新或主页 Lv. 不变</b></summary>

- **能量槽**：确认 PhoneBox 已连接 `antigravity` / `codex` / `claude`；页面显示剩余量 `100 - percent`。Antigravity 缺数据时桥接会调用 `agy`（找不到可配 `AGY_PATH`）。
- **委托页**：确认 `push-task.py` 返回 `HTTP 200`，且上报未超过 `work.staleMinutes`（默认 30 分钟）。
- **主页电量 Lv.**：依次读取浏览器电池 API、PhoneBox 推送与 ADB `/api/phone/battery`（需手机授权 USB 调试，找不到可配 `ADB_PATH`）。

</details>

<details>
<summary><b>点击跳页没反应 / PowerShell 禁止运行脚本</b></summary>

- 跳页依赖页面标题，若在 PhoneBox 中修改过标题，请同步更新 `theme.config.json` 的 `pages`，在启动器点「保存并重新构建」后重新导入。
- PowerShell 拦截脚本时使用 `powershell -ExecutionPolicy Bypass -File scripts\adb-reverse.ps1 -Watch`，仅对单次执行生效。

</details>

---

## 📁 项目结构

```text
zzz-phonebox-style/
├─ start.bat / start.sh         一键启动：生成配置 → 构建 → 后台启动桥接（自动维持 adb reverse）→ 打开启动器
├─ stop.bat / stop.sh           停止后台桥接
├─ theme.config.example.json    主题配置模板（首次启动自动复制为 theme.config.json，已忽略）
├─ .env.example                 桥接服务模板（首次启动自动复制为 .env，含机密，已忽略）
├─ src/
│  ├─ shared/                   tokens.css（视觉 Token）· base.css（扫描线/斜切/按键）· zzz-core.js（运行时）
│  ├─ widgets/*.html            4 个 Custom HTML 页面组件源码
│  └─ pages/*.layout.json       PhoneBox 12×6 页面网格定义
├─ scripts/
│  ├─ start.py                  start.bat / start.sh 的实际入口
│  ├─ build.py                  注入共享层并构建 dist/zzz-pages.json
│  ├─ bridge.py & zzz_bridge/   本地桥接服务：启动器页面、素材、封面规范缓存、音频流代理、mpv、ADB/agy 遥测、网易云向导
│  ├─ ncm-api/                  本地 NeteaseCloudMusicApi 启动器（npm install 一次）
│  ├─ push-task.py / .sh        AI 任务阶段推送脚本
│  ├─ adb-reverse.ps1 / .sh     USB 端口映射与自动守护脚本
│  ├─ fetch-fonts.py            SIL OFL 开源字体下载器
│  └─ test_*.py                 69 个离线单元测试（无外部网络依赖）
├─ preview/index.html           桌面交互式预览工作台
├─ mock/                        预览示例数据（quotas / work / push）
├─ assets/                      原创 SVG 占位素材（自定义图片/视频放这里，默认忽略）
├─ local-assets/                私有素材库与 .cover-cache 封面缓存（默认忽略，不提交）
└─ docs/images/                 README 实机截图、图标与架构/视觉规范 SVG
```

---

## 🧪 开发、测试与安全说明

从仓库根目录运行全量离线单元测试（涵盖配置解析、网易云桥接、封面缓存去重与并发安全、遥测解析与路由鉴权）：

```powershell
python -m unittest discover -s scripts -p "test_*.py" -v
```

**安全边界**：
- 仓库与示例文件不含任何真实密钥、PhoneBox `config.json`、Webhook Token 或网易云 Cookie。
- 网易云 Cookie 仅保存在本机 `.env` 且仅在桥接进程内部使用，日志与 `/healthz` 永不回显。
- 静态文件路由包含路径穿越校验；`/ncm/setup` 与 `/ncm/api/*` 强制校验回环地址与 `Host`/`Origin`，防止局域网及 DNS Rebinding 越权访问。

---

## 🙏 致谢与许可

- [PhoneBox](https://github.com/ersinkoc/phonebox) —— 安卓副屏宿主与实时数据协议
- [`@neteasecloudmusicapienhanced/api`](https://www.npmjs.com/package/@neteasecloudmusicapienhanced/api) —— 本地网易云音乐接口服务
- 字体：[Russo One](https://fonts.google.com/specimen/Russo+One) · [Chakra Petch](https://fonts.google.com/specimen/Chakra+Petch) · [JetBrains Mono](https://www.jetbrains.com/lp/mono/)（均为 SIL OFL 开源协议）
- 视觉灵感：《绝区零》（Zenless Zone Zero）。本项目为非官方同人开源主题，相关商标与版权归其权利人所有。

源代码以 **[MIT License](LICENSE)** 开源发布。欢迎提交 Issue 与 PR！
