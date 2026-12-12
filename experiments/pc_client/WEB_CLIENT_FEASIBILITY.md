# 小花仙网页端接入：可行性与实施计划

> 日期：2026-12-07  
> 性质：技术预研报告。本文不修改 `PC_CLIENT_FEASIBILITY.md`，单独评估“真实浏览器 + 操作系统级截图/模拟点击”的网页端路线。  
> 归档：`experiments/pc_client/`（实验区，不进入主体）；执行方案见 `PC_CLIENT_PLAN.md`。  
> 审阅备注（2026-12-07，本仓维护者）：事实核对与修正见文末「附录 C · 审阅与修正」，修正优先于正文。  
> 前提：不使用第二台电脑、不使用虚拟机；网页端 UI 与模拟器端基本一致（用户提供，B 级，待 P0 核验）。

---

## 0. 结论摘要

1. **网页端路线在技术上成立，但有一个硬前置：必须确认网页端是可被 Edge/Chrome 运行的 HTML5/WebGL 页面。** 老版小花仙页游是 Flash 入口，现代 Edge/Chrome 已不支持 Flash；如果用户指的是老页游，本路线不成立（除非引入 Ruffle 等 Flash 模拟层，另当别论）。
2. **网页端不会消除“前台”约束。** 在本项目“只用 Seize（SendInput）模拟人手”的红线下，浏览器窗口必须在前台，光标会被占用；Win11 虚拟桌面不能绕过（原因见第 4 节）。它降低的是安装门槛和部分资源占用，不是“后台无感挂机”。
3. **架构可以复用 PC 微端方案中的 Win32 后端**：把“目标窗口”从微端换成浏览器窗口（Chrome/Edge），截图用 MaaFw `Win32Controller` 的 FramePool/PrintWindow，输入用 Seize。OCR、模板、flow 编排不需要重写。
4. **不采用**：页面脚本、浏览器扩展、CDP/DevTools、WebDriver/Selenium/Playwright、`PostMessage` 窗口消息注入。这些要么是注入，要么是自动化协议，均不符合“交互全部发生在浏览器层、由浏览器转接”的要求。
5. **最大风险不在截图，而在浏览器行为**：页面在窗口失焦/最小化/被遮挡时可能降帧或暂停 `requestAnimationFrame`；登录验证码（官网出现腾讯验证码脚本）可能需要人工；网页端入口和账号体系需要实机确认。
6. **建议先做 P0 探测**：确认网页端 URL/技术栈、浏览器窗口截图方式、一次无害 Seize 点击、登录/验证码流程。P0 通过后再进入设备后端与启动链改造。
7. **按使用场景判断**：如果目标是“挂机时人还能正常用这台电脑”，网页端在 Seize 红线下不成立——浏览器必须前台且占用光标；这种场景目前只有 MuMu + ADB 能后台运行。网页端适合“挂机时人不使用电脑”或“愿意让浏览器前台运行”的场景。

---

## 1. 目标、前提与边界

### 1.1 目标

在现有项目基础上，评估“用真实 Edge/Chrome 打开小花仙网页端，由本软件对浏览器窗口截图 + 模拟鼠标点击”的可行性，并给出实施计划。

### 1.2 前提

- 网页端 UI 与模拟器端基本一致（B 级，用户提供）。
- 交互链路为：本软件 → 操作系统输入 → 浏览器 → 网页游戏；**不向页面注入 JS，不调用页面内部接口，不抓包**。
- 运行在同一台 Windows PC 上，不引入第二台电脑或虚拟机。

### 1.3 不在本报告范围

- 不承诺网页端不会被风控/封号；只做输入方式与实现路径分析。
- 不涉及协议逆向、内存读取、网络抓包、页面脚本注入。
- 不包含本轮实际浏览器探测（需用户确认后执行）。

### 1.4 证据等级

| 等级 | 含义 |
|---|---|
| A | 已在本仓库源码、MaaFw/MAA 源码或官方页面核实 |
| B | 用户提供的前提或既有观察，尚未本轮复核 |
| C | 基于实现方式的推断，必须由 P0 实测确认 |

---

## 2. 网页端现状核实（P0 第一前置）

### 2.1 老页游：Flash 入口

- 官方老页游入口为 `hua.61.com`；`play.shtml` 当前引导用户安装 Flash 中心，并使用搜狗浏览器/360 极速浏览器等。
- 官方帮助页仍以 Flash 播放器排障为主。
- Edge/Chrome 自 2021 年起不再支持 Flash；直接打开老页游无法运行。

**结论**：如果“网页端”指老页游，Edge/Chrome 原生路线不成立；除非使用 Ruffle 等 Flash 模拟层或旧内核浏览器（兼容性、稳定性和检测风险都需另评，本报告不推荐）。

### 2.2 新互通版：官网与入口

- 新互通版《小花仙：拉贝尔之约》官网为 `huam.61.com`，定位为“页游互通版”，数据与页游互通。
- 官网首页当前暴露的下载入口主要是：PC 微端（Windows/Mac）、安卓、iOS、TapTap；**公开首页未找到明显的“浏览器开始游戏”入口**。
- 官网页面本身是 SPA，并加载了腾讯验证码脚本（`turing.captcha.qcloud.com`），说明登录/风控可能涉及验证码。
- 2026-03 的公开报道提到“用网页玩互通版也很丝滑”，说明网页可玩形态可能存在；但公开检索未定位到稳定的浏览器游戏 URL。

**结论**：网页端很可能存在，但**具体入口/URL/技术栈必须由用户提供或在 P0 中确认**。本报告后续按“HTML5/WebGL 网页端”假设展开；如果是 Flash 或云游戏串流，需另做评估。

### 2.3 P0 前置判定

| 判定项 | 通过条件 | 不通过的处理 |
|---|---|---|
| 网页端 URL 可访问 | Edge/Chrome 能打开并进入游戏画面 | 停止网页端路线 |
| 非 Flash | 不需要 Flash 插件/Ruffle 即可运行 | 老页游路线不成立 |
| 登录可完成 | 账号密码 + 必要验证码可人工完成，会话可保持 | 需要人工登录方案或放弃 |
| 画面可截图 | 至少一种截图方式稳定非黑 | 改用其他截图方式或放弃 |
| 输入可命中 | 一次无害 Seize 点击落在预期位置 | 输入路线不成立 |

---

## 3. 技术路线

### 3.1 总体架构

```text
现有 OCREngine（OCR / 模板 / 场景 / flow）
        │
        ▼
Win32Backend（通用窗口后端，复用 PC 微端方案）
        │  hWnd = Chrome/Edge 窗口
        ▼
真实浏览器（Edge/Chrome，独立配置目录）
        │  截图：WGC / PrintWindow / ScreenDC
        │  输入：Seize（SetCursorPos + SendInput）
        ▼
网页游戏（浏览器把 OS 输入转成 DOM 事件）
```

关键点：网页端与 PC 微端在“设备层”是同一类问题——都是**一个 Windows 窗口的截图与输入**。因此可以共用同一个 `Win32Backend`，只是窗口选择、启动参数和登录链不同。

### 3.2 截图

| 方式 | 浏览器适用性 | 说明 |
|---|---|---|
| FramePool（WGC） | 较可能可用 | 捕获窗口内容，不依赖窗口是否被遮挡；Chrome/Edge 支持较好 |
| PrintWindow | 需实测 | `PW_RENDERFULLCONTENT` 对 Chromium 可能有效，也可能黑屏/白屏；取决于 GPU 合成与窗口状态 |
| ScreenDC / DesktopDup | 仅前台可见 | 需要窗口可见、无遮挡；不适合后台 |
| GDI | 通常不适用 | GPU 合成的浏览器窗口常黑屏 |

MaaFw `Win32Controller` 的 `Background = FramePool | PrintWindow` 会自动测速并选择可用方式，适合作为 P0 的首选组合。

浏览器特有风险：

- **渲染节流**：Chrome/Edge 在窗口最小化、被完全遮挡或标签页不可见时，可能暂停/降低 `requestAnimationFrame`，导致游戏画面不再更新，截图得到旧帧。
- 可通过启动参数缓解（P0 验证，不作为默认承诺）：
  - `--disable-background-timer-throttling`
  - `--disable-backgrounding-occluded-windows`
  - `--disable-renderer-backgrounding`
  - `--disable-features=CalculateNativeWinOcclusion`
- 这些是浏览器启动参数，不是页面注入；但可能影响资源占用，需实测。
- 如果最小化后游戏确实停帧，则网页端只能“窗口保持显示/前台”，与 PC 微端一样受前台约束。

### 3.3 输入

**采用：Seize**

- `SetCursorPos` + `SendInput(LEFTDOWN/UP)`，由浏览器转换为 DOM 鼠标事件。
- 优点：用户层输入，最接近真人；浏览器会按真实输入处理。
- 代价：浏览器必须前台；会抢光标；运行时用户不能同时使用鼠标。

**不采用：**

| 方式 | 原因 |
|---|---|
| 页面 JS / 扩展 | 注入，违反前提 |
| CDP / DevTools `Input.dispatchMouseEvent` | 浏览器协议级注入，可被自动化特征识别 |
| WebDriver / Selenium / Playwright | 自动化协议，`navigator.webdriver` 等特征明显 |
| `PostMessage` / `SendMessage` | 窗口消息注入；虽然 Chrome 可能按消息坐标处理，但不符红线 |
| UI Automation / 无障碍 | 画布游戏没有可用节点，且不是真实鼠标 |

补充：MAA 的明日方舟 PC 端因游戏只读真实光标，纯消息点击无效；**浏览器不同**，Chrome 可能按消息坐标合成 DOM 事件。但即使技术上可行，`PostMessage` 仍属于窗口消息注入，本项目不采用。

### 3.4 浏览器启动与窗口

建议使用独立配置目录和独立窗口，避免干扰用户日常浏览器：

```text
msedge.exe 或 chrome.exe
  --user-data-dir=<项目 data/browser_profile>
  --app=<游戏 URL>
  --window-size=1280,720
  --force-device-scale-factor=1
  --no-first-run
  --no-default-browser-check
  [P0 可选] 反节流参数
```

注意：

- `--app` 去掉标签页/地址栏，减少浏览器 UI 干扰；窗口仍有标题栏，需测量客户区。
- `--window-size` 是外框尺寸，客户区会略小；P0 要测实际客户区，必要时用 Win32 `SetWindowPos` 调整为 1280×720 客户区。
- 不要使用 `--headless`、`--enable-automation`、`--remote-debugging-port`。
- 浏览器自动更新可能改变窗口类名/渲染行为；需要固定浏览器版本或接受维护成本。
- 目标窗口识别：类名通常为 `Chrome_WidgetWin_1`，结合启动 PID/标题正则匹配；避免误绑用户自己的浏览器窗口。

### 3.5 登录、验证码与会话

- 官网存在腾讯验证码脚本，登录可能触发滑块/点选验证码；P0 要确认触发频率。
- 推荐：**首次人工登录**，使用独立浏览器配置目录持久化 Cookie；后续自动打开时复用会话。
- 不在配置中明文保存密码；不实现验证码破解。
- 会话过期、公告弹窗、更新提示需要纳入启动链；网页端刷新/重开页面比微端更频繁。
- 账号安全：使用独立测试账号验证，确认稳定后再用于主账号。

### 3.6 与现有引擎的复用

| 能力 | 复用方式 |
|---|---|
| 截图 | `Win32Backend.screenshot()` 返回浏览器客户区图像 |
| OCR / 模板 / 场景 | 原样复用；网页 UI 与模拟器端基本一致（B 级） |
| flow / entries | 原样复用；坐标仍用相对坐标 |
| 设备层 | 新增通用 `Win32Backend`，浏览器与微端共用 |
| 启动链 | 新增浏览器启动/窗口绑定/登录会话处理 |
| `back()` | 浏览器后退（Alt+Left）或界面关闭按钮，不再用 Android keyevent |

---

## 4. 可行性判断

### 4.1 可行条件

- 网页端是 HTML5/WebGL 页面，Edge/Chrome 可直接运行；
- 至少一种截图方式能稳定拿到非黑画面；
- Seize 点击能在浏览器客户区内准确命中；
- 登录可人工完成，会话可保持；
- 用户接受“运行时浏览器前台、光标被占用”。

满足以上条件时，网页端是一个**比 MuMu 安装门槛更低、资源可能更轻**的接入方式，且能复用现有识别与流程。

### 4.2 不可行/高风险条件

- 网页端是老 Flash 页游：现代 Edge/Chrome 无法直接运行。
- 网页端是云游戏串流：延迟、画质、风控与“网页游戏”不同，需要单独评估。
- 浏览器最小化/失焦后游戏停帧，且用户不接受前台运行。
- 登录验证码每次触发且无法人工介入。
- 用户要求“后台挂机同时正常用电脑”：Seize 做不到；窗口消息/CDP 又不符红线。

### 4.3 三条路线对比

| 维度 | MuMu + ADB（现状） | PC 微端 + Win32 | 网页端 + Win32 |
|---|---|---|---|
| 安装门槛 | 高（模拟器） | 中（微端） | 低（浏览器，可能免安装） |
| 资源占用 | 高 | 中 | 中低（取决于 WebGL/浏览器） |
| 截图 | ADB 截图 | WGC/PrintWindow | WGC/PrintWindow |
| 输入 | ADB 触摸 | Seize | Seize |
| 前台要求 | 否（可后台） | 是（Seize） | 是（Seize） |
| 登录/验证码 | 游戏内登录 | 游戏内登录 | 网页登录 + 可能验证码 |
| 成熟度 | 高（项目已适配） | 低（待开发） | 低（待验证） |
| 风控不确定性 | 中 | 中高 | 中高（网页自动化特征） |

资源说明：网页端的优势主要是**免安装、免模拟器**，不等于一定比微端省资源。Chrome/Edge + WebGL 游戏可能占用数百 MB 到 1 GB 以上内存，并持续使用 GPU；是否比 MuMu 12 轻，必须用 P0 的实测数据判断（内存、CPU、GPU、启动时间）。

### 4.4 关于 Win11 虚拟桌面

网页端与微端一样，**虚拟桌面不能替代前台**：

- 一个 Windows 会话只有一个前台窗口、一个光标、一个输入队列；虚拟桌面只是窗口组织，不是多会话。
- 浏览器在桌面 2、用户在桌面 1 时，浏览器不能成为前台；Seize 的 `SetCursorPos`/`SendInput` 会作用在当前活动桌面，可能误点桌面 1 的软件。
- 即使浏览器在桌面 2 当前台，光标仍是共享的；用户在桌面 1 移动鼠标会干扰 Seize。
- 因此：网页端可以降低安装门槛，但不能实现“桌面 2 挂机 + 桌面 1 正常用鼠标”。

### 4.5 适用场景判断

| 使用场景 | 网页端结论 |
|---|---|
| 挂机时人离开电脑，或愿意让浏览器前台运行 | 可行（P0 通过后） |
| 挂机时人正常用鼠标/键盘做别的事 | 不可行；Seize 会抢前台和光标 |
| 希望浏览器最小化/后台运行 | 输入侧不可行（Seize 需要前台）；截图侧还要看 rAF 是否停帧 |
| 主要目标是降低安装门槛/免模拟器 | 网页端有优势，但资源占用需实测 |
| 主要目标是后台挂机 | 继续用 MuMu + ADB；网页端/微端都不满足 |

---

## 5. 实施计划

### 5.1 阶段总表

| 阶段 | 目标 | 主要工作 | 验收 |
|---|---|---|---|
| **P0 网页端探测** | 回答“能不能做” | 确认 URL/技术栈；启动独立浏览器；测试 WGC/PrintWindow/ScreenDC；OCR 对比；一次无害 Seize 点击；登录/验证码/会话；最小化/遮挡/虚拟桌面行为 | 网页端非 Flash；≥1 种截图稳定；3 个关键界面 OCR 可读；点击偏差 ≤20px；登录流程可复现 |
| **P1 浏览器后端** | 能连接、截图、点击 | 通用 `Win32Backend`；浏览器启动器、独立 profile、窗口绑定、客户区校准 | ADB 回归零退化；浏览器后端可连接/截图/点击 |
| **P2 启动与登录链** | 打开浏览器到进入游戏 | 启动 URL、人工登录/会话复用、公告/更新处理、窗口尺寸复位、异常重开 | 冷启动 + 人工登录后可自动进入家园；失败有明确日志 |
| **P3 坐标校准** | 网页画面与引擎对齐 | 浏览器缩放 100%、DPI 100/125/150%、16:9 客户区、模板重采样、绝对像素阈值相对化 | 关键按钮命中；偏差 ≤ 阈值 |
| **P4 模块回归** | 全流程可用 | startup/plant/social/energy/claim/daily/idle 逐模块回归 | 一轮完整日常无 `[失败]`，或差异有明确记录 |
| **P5 发布与合规** | 可交付 | 配置 schema/CLI/WebUI/WPF 增加“浏览器模式”；文档、支持矩阵、NOTICE | 源码模式与发行包均可选浏览器模式；文档一致 |

### 5.2 P0 探测清单

1. **确认入口**：用户提供网页端 URL；确认是 HTML5/WebGL、Flash 还是云游戏；确认账号登录方式。
2. **启动浏览器**：Edge/Chrome 独立 profile + `--app` + 固定窗口；记录窗口类名、PID、客户区尺寸、缩放。
3. **截图对比**：`FramePool / PrintWindow / ScreenDC` 各连续 10 帧；统计黑屏率、帧稳定性、耗时；测试前台、被遮挡、最小化、桌面 2 四种状态。
4. **OCR/模板对比**：家园/种植/花灵派对三屏，与模拟器端基线比较文字块与按钮位置；确认 UI 一致性。
5. **输入验证**：一次无害 Seize 点击（如打开/关闭菜单），记录点击前后截图与实际落点偏差。
6. **浏览器节流验证**：不加/加反节流参数，观察最小化/遮挡时画面是否继续更新。
7. **登录/验证码**：记录验证码触发条件、会话保持时间、公告/更新弹窗。
8. **输出**：`WEB_PROBE_REPORT.md`（与本报告同目录），不修改生产代码。

### 5.3 P1 浏览器后端建议

```text
Win32Backend（通用窗口）
├── connect() / connected
├── screenshot()
├── click_abs(x, y) / swipe_abs(...)
├── input_text(text) / key_event(code) / clear_text()
├── launch() / stop() / restart()
├── foreground_target() -> str | None
├── client_size() -> (w, h)
└── back()
```

- `BrowserLauncher`：检测 Edge/Chrome，生成独立 profile，拼装启动参数，记录 PID/窗口。
- `Win32Backend`：MaaFw `Win32Controller(hWnd, Background, Seize, Seize)`；截图缩放仍由 ControllerAgent 短边 720 处理。
- 配置新增：`device_mode=browser`、`browser_path`、`browser_profile`、`browser_url`、`browser_window_title`、`browser_screencap`。
- 不把浏览器逻辑写进 `_device.py` 的分支；通过后端实现隔离。

---

## 6. 与 MAA 实现的参考

MAA 的 Win32 连接给了三个可直接借鉴的点：

1. **多截图方式测速**：MAA 使用 PrintWindow/WGC 等组合，MaaFw 会测速选最快；网页端应沿用 `Background` 组合，而不是写死一种。
2. **输入方式分级**：MAA 把 Seize 标为“前台，完全抢鼠标”，把 PostMsg-WindowPos 标为“全后台，不抢鼠标，窗口会乱飞”。本项目只取 Seize，因此必须接受前台；如果未来放宽红线，才考虑后台消息模式。
3. **运行前提**：MAA 要求管理员权限、UI 缩放 100%、16:9 分辨率；网页端同样要固定浏览器缩放/DPI/窗口比例，否则 OCR 与模板都会偏。

差异：明日方舟 PC 端是原生游戏，只读真实光标，纯消息点击无效；浏览器是 Chromium，可能按消息坐标合成 DOM 事件。但“可能有效”不等于“可以采用”——窗口消息注入仍不在本项目红线内。

---

## 7. 决策点

| # | 决策 | 选项 | 建议 |
|---|---|---|---|
| D1 | 网页端具体入口 | 提供 URL / 暂不提供 | 先提供 URL 与技术栈，否则 P0 无法开始 |
| D2 | 是否接受前台运行 | 接受 / 不接受 | 接受；否则 Seize 路线不成立 |
| D3 | 登录验证码 | 人工 / 自动 | 人工首次登录 + 会话复用；不破解验证码 |
| D4 | 浏览器 | Edge / Chrome | 两者同源，优先用户已安装的；独立 profile |
| D5 | P0 失败后的回退 | PC 微端 / MuMu / 停止 | 按 P0 结论选择；不硬上 |

---

## 附录 A：证据来源

### 本仓库

- `ocr_engine/engine/_device.py`：设备连接、截图、点击、启动链
- `core/ports.py`：设备端口
- `config/schema.py`：配置 schema
- `PC_CLIENT_FEASIBILITY.md`：PC 微端方案（本文不修改）
- `PROGRESS.md`：近期进展

### 网页端

- 老页游入口：https://hua.61.com/play.shtml
- 老页游 Flash 帮助：https://hua.61.com/main/help/display.html
- 新互通版官网：https://huam.61.com/
- 公开报道（含“用网页玩互通版”描述）：https://news.qq.com/rain/a/20260313A042X500

### MAA / MaaFw

- MAA 中文文案（Seize/PostMsg 模式说明）：https://github.com/MaaAssistantArknights/MaaAssistantArknights/blob/dev-v2/src/MaaWpfGui/Res/Localizations/zh-cn.xaml
- MAA Win32 默认配置：https://github.com/MaaAssistantArknights/MaaAssistantArknights/blob/dev-v2/src/MaaWpfGui/Configuration/Single/Settings/ConnectionExtra/Win32Extra.cs
- MaaFw Win32 控制单元：https://github.com/MaaXYZ/MaaFramework/tree/v5.16.1/source/MaaWin32ControlUnit
- MaaFw SeizeInput：https://github.com/MaaXYZ/MaaFramework/blob/v5.16.1/source/MaaWin32ControlUnit/Input/SeizeInput.cpp
- MaaFw MessageInput：https://github.com/MaaXYZ/MaaFramework/blob/v5.16.1/source/MaaWin32ControlUnit/Input/MessageInput.cpp

## 附录 B：术语

| 术语 | 含义 |
|---|---|
| Win32Backend | 按窗口句柄截图/输入的设备后端，可指向微端或浏览器 |
| Seize | 前台 + 光标 + `SendInput` 的用户层输入 |
| WGC / FramePool | Windows.Graphics.Capture 窗口截图 |
| PrintWindow | 让窗口自绘到内存 DC 的截图方式 |
| rAF | `requestAnimationFrame`，浏览器渲染节流的关键 |
| CDP | Chrome DevTools Protocol，浏览器协议级自动化（不采用） |

---

## 附录 C · 审阅与修正（2026-12-07，本仓维护者）

本节为独立核对结果，**冲突时以本节为准**；正文保留原貌以便对照。

### C.1 已核实为真

| 结论 | 核实方式 | 结果 |
|---|---|---|
| 老页游是 Flash 入口，现代 Edge/Chrome 不能直接跑 | 抓取 `hua.61.com/play.shtml` | ✅ 页面仍引导安装 Flash 中心 + 搜狗/360 浏览器 |
| 新互通版官网为 SPA、无明显「浏览器开始游戏」入口 | 抓取 `huam.61.com` | ✅ 只返回图片与备案信息，无游戏入口链接 |
| MaaFw `Win32Controller` 可指向任意窗口（含浏览器） | 本地 5.12.3 绑定 + 官方 5.16.1 `define.py` | ✅ 同一套截图/输入枚举 |
| `Background = FramePool | PrintWindow` | 官方枚举注释 | ✅ Background=18 |
| Seize 需前台、抢光标 | 官方 `SeizeInput` 语义 | ✅ |
| 虚拟桌面不能替代独立会话/光标 | Windows 架构事实 | ✅ 一个会话一个前台窗口与输入队列 |

### C.2 需要修正

1. **`AnchoredTouch` 可用，但需 MaaFw 5.16.1。**
   `maa/define.py`（v5.16.1）含 `AnchoredTouch = 1 << 10`，原生 `AnchoredTouchInput.cpp` 完整实现；
   本地 venv 5.12.3 没有该枚举。若网页端/微端要用“不抢光标的后台输入”，需先升级到 5.16.1。
   （初稿误判为“MaaFw 不存在”，已在 PC 补充报告附录 C 更正。）
2. **「网页端降低安装门槛」目前无入口证据。**
   官网首页没有浏览器开始游戏入口；`play.shtml` 仍是 Flash 引导。因此“网页端可行”不能作为既定前提，必须先由你提供可用的游戏 URL（或确认是否只有微端/客户端）。否则网页端路线应先标记为**未证实**，不进入 P0。
3. **反节流启动参数属于缓解、不是承诺。**
   `--disable-background-timer-throttling` 等只影响部分节流路径；真正决定是否停帧的是页面 `requestAnimationFrame` 与 Chromium 的 occluded 判定。P0 必须实测“最小化/被遮挡”两态，不能用参数存在推断可用。
4. **「同一套 `Win32Backend`」的前提是客户区能归一化到 16:9。**
   浏览器有标题栏、`--window-size` 是外框尺寸；若客户区不是 16:9，必须先裁剪/黑边处理，否则模板与绝对像素阈值全部偏移。本文 P3 已提到，但 P1 就应落地裁剪，而不是留到最后。
5. **登录验证码是硬阻断项，不是“风险”。**
   官网加载 `turing.captcha.qcloud.com`；若每次启动都触发验证码且无法人工介入，网页端自动化在无人值守场景下直接不成立。应作为 P0 的一等停止条件。
6. **网页端与 PC 微端共享同一套前端约束（这是好消息）。**
   两者在设备层是同一类问题，真正的新增工作量是**浏览器启动器 + 独立 profile + 页面级启动链**（URL、刷新、公告、会话过期），而不是截图/输入。建议把网页端实现为 PC 方案的一个 `launcher` 变体，而不是第三条平行架构。

### C.3 结论（修正后）

- **网页端入口已确认存在，且是 Unity WebGL，不是 Flash**（2026-12-07 实抓首页源码）：
  `hua.61.com` 首页含 `container-webgl` 区块，内嵌 `<iframe src="https://webgl-hua.61.com/">`；
  该页为 Unity WebGL 构建（`<canvas id="unity-canvas">`、`createUnityInstance`、`.loader.js/.framework.js/.wasm`），
  加载 `opensdk.61.com` 的淘米登录 SDK。因此现代 Edge/Chrome 可直接运行，**不需要 Flash 或 Ruffle**。
- 结论：网页端路线从“未证实”升级为**“入口已证实、可进入 P0”**；但必须实测 Unity WebGL 在
  Seize 输入下的命中率与帧率。
- 前台/光标约束与 PC 微端完全相同，网页端不会让你“边用电脑边挂机”。

### C.4 浏览器指纹与「直接操控真实浏览器」（2026-12-07 补充）

**结论：本项目设计本来就是操控你本机真实的 Edge/Chrome，不存在“agent 自带浏览器”。**

- 本方案不使用 headless、不使用 CDP/DevTools、不使用 Selenium/Playwright/Puppeteer、不注入页面脚本。
  `navigator.webdriver` 保持 `false`，也没有 CDP 可探测痕迹——这正是它与自动化框架最大的区别。
- 输入由操作系统 `SendInput` 产生，浏览器收到的是**真实用户级输入**，再由浏览器自己转成 DOM 事件；
  页面看到的事件 `isTrusted === true`，与真人操作无法区分。
- 截图是操作系统对**真实窗口**的抓取，对页面不可见，不产生任何指纹。

**仍需注意的差异（按风险从高到低）：**

| 差异 | 风险 | 说明与对策 |
|---|---|---|
| 独立 profile（全新用户目录） | 中 | 服务端看到的是“新设备首次登录”，可能触发验证。对策：首次人工登录一次，之后复用该 profile（Cookie/LocalStorage 持久化），使其成为稳定设备 |
| `--force-device-scale-factor=1` 改变 `devicePixelRatio` | 中 | 若你平时是 125%/150% 缩放，同账号突然变 1.0 属“设备变化”。对策：不强制，改为按实际 DPI 做坐标换算 |
| `--app` 模式窗口尺寸/无地址栏 | 低 | 只影响 `innerWidth/innerHeight`，属常见窗口差异，不是机器人特征 |
| 反节流参数 | 低 | 均为浏览器启动参数，JS 侧不可见；但可能增加资源占用 |
| 独立 profile 无浏览历史 | 低 | 真实新用户同样如此，不构成强信号 |

**比指纹更大的真实风险：**

1. **行为节律**：固定间隔、零鼠标移动、每次点击落在同一像素、连续运行数小时——这比任何指纹都容易识别。
   对策：点击间加入随机延迟与轻微坐标抖动（项目已有相对坐标与随机化空间），避免 7×24 连续运行。
2. **登录验证码**：官网加载腾讯验证码脚本；若每次启动都触发且无法人工介入，无人值守场景直接不成立。
3. **账号/设备绑定**：频繁切换 profile、切换分辨率、切换 IP 属高风险组合。建议固定一套环境。
4. **不要复用你日常使用的 Chrome profile**：Chrome 单 profile 只允许一个实例，会与你正常浏览冲突；
   且自动点击若落点错误，可能误操作你的真实网页。应使用独立 profile 目录。

**关于“直接用你的默认浏览器”的三种做法：**

| 做法 | 指纹一致性 | 冲突/风险 | 建议 |
|---|---|---|---|
| 独立 profile + 固定窗口 | 设备为“新设备”，登录后稳定 | 无冲突，安全 | **推荐** |
| 复制一份现有 profile 目录 | 与日常环境接近 | 复制后即分叉；可能复制敏感 Cookie | 可用，但不建议 |
| 直接用默认 profile | 完全一致 | 必须关闭你正在用的 Chrome；误点风险高 | 不推荐 |

**一句话**：你担心的“agent 浏览器环境特殊”在本方案里不存在——它就是你本机的真实 Edge/Chrome；
真正要管的是**登录设备一致性、行为节律、验证码**，而不是浏览器指纹。

### C.5 接入方式：不用插件，也不连「正在运行的浏览器」（2026-12-07）

**结论：不做 Edge 插件，不需要“连上”一个已运行的浏览器。** 本项目通过操作系统窗口层接入，
浏览器对游戏而言就是一块普通画布。

```text
本项目进程
  ├── 启动 Edge/Chrome（独立 profile，--app=<URL>）
  ├── Toolkit.find_desktop_windows() 找到该窗口 hWnd
  ├── Win32Controller(hWnd, Background截图, Seize输入)
  └── 截图 → RapidOCR/模板 → 决策 → SendInput 点击
                    ↓
              浏览器窗口（Unity WebGL canvas）
```

为什么不做插件：插件需要注入页面上下文、读取页面对象，属于“注入 + 协议级自动化”，
正是你要求排除的（也会带来 `navigator.webdriver` 之外的其他可探测痕迹与维护负担——
每次游戏前端更新都可能让插件失效）。

为什么不需要“连接正在运行的浏览器”：我们不使用 CDP（`--remote-debugging-port`）、
不使用 WebDriver，因此没有“连接”这个概念。程序只做三件事：

1. **枚举窗口**：`Toolkit.find_desktop_windows()` 返回 `DesktopWindow(hwnd, class_name, window_name)`；
   Chromium 窗口类名通常为 `Chrome_WidgetWin_1`，再用标题/启动 PID 精确锁定，避免误绑你的日常浏览器。
2. **截图**：对该 hWnd 调 `post_screencap()`，拿回 BGR 图；再走现有 OCR/模板/相对坐标。
3. **输入**：`Seize` 把相对坐标换算成客户区绝对坐标 → `SetCursorPos` + `SendInput` 左键。

**“手动点一下进入网页版”的处理**：这一步正是 P0 里的一次无害 Seize 点击，之后完全由 OCR 驱动，
不需要额外的人工干预。首页→`webgl-hua.61.com` 的跳转是 iframe 内嵌，点击后同一个窗口内切换画面，
窗口句柄不变，无需重新绑定。

**浏览器启动参数（P0 建议）**：

```text
msedge.exe / chrome.exe
  --user-data-dir=<FAA data/browser_profile>   # 独立 profile，登录一次后续复用
  --app=https://hua.61.com/                    # 无地址栏，减少干扰
  --window-size=1280,720
  --no-first-run --no-default-browser-check
  [可选] --disable-features=CalculateNativeWinOcclusion
```

注意：**不要**用 `--headless`、`--enable-automation`、`--remote-debugging-port`。
`--force-device-scale-factor` 也不建议强制，除非你的系统缩放本来就是 100%（见 C.4 指纹一节）。

**客户区校准**：`--window-size` 是外框尺寸，实际客户区会小一些（标题栏/边框）。P1 必须读取客户区
并归一化到 16:9；若客户区比例不符，截图后裁剪或补黑边，保证 `region_rel` 与模板尺度仍成立。

**仍需 P0 验证的网页端特有问题**：

| 问题 | 为什么重要 |
|---|---|
| Unity WebGL 在窗口失焦/遮挡时是否停帧 | 决定能否“截图后台、输入前台”混合运行 |
| 游戏 canvas 是否响应 Seize 的真实鼠标事件 | Unity 默认监听真实指针事件，通常可行，但需实测 |
| 首屏登录 SDK（`opensdk.61.com`）是否弹验证码 | 决定能否无人值守 |
| 游戏内分辨率是否随浏览器窗口缩放 | 影响模板尺度与相对坐标基准 |

### C.6 AnchoredTouch 能否参考到网页端 / 微端（2026-12-07）

**机制回顾**：在屏幕角落建一个微型锚点窗口，用第一个接触点吃掉「主指针」，真实操作点作为第二
接触点注入 `WM_POINTER`；注入走系统桌面 hit-test，所以按下前必须把目标窗口提到 topmost 并降透明度，
结束后还原。全程不移动光标、不改前台。

**PC 微端：技术上可直接用，但先要确认窗口类型。**

- MaaFw 5.16.1 已内置（`AnchoredTouch = 1 << 10`），目标是任意 Win32 顶层窗口，与 MAA 场景同构。
- 先查窗口类名：`UnityWndClass` = Unity 原生壳；`Chrome_WidgetWin_1` = Chromium/CEF 壳。
  若是后者，问题与网页端完全一致（见下）。
- 仍是合成指针注入（L3），与「坚持无注入」冲突，属排除项。

**网页端：系统层收得到，但页面层有三道门，结果不确定。**

1. **Chromium 用 WM_POINTER 表示触摸**：`ui/base/ui_base_features.cc` 的 `PointerEventsForTouch`
   自 M62 起默认开启，所以系统注入的触摸不会被 Chromium 直接丢弃。
2. **窗口是否接收触摸**：`render_widget_host_view_win.cc` 里 `RegisterTouchWindow()` 是条件调用，
   取决于系统是否被判定有触摸能力 / `--touch-events` 开关。合成设备是否让 Chromium 认为「有触摸」需实测。
3. **页面是否启用触摸事件**：桌面 Chrome 对无触摸设备的页面通常不开 touch events；
   若未启用，Chromium 会把触摸转成兼容鼠标事件。
4. **Unity WebGL 是否消费该事件**：官方文档写 `Input.touches` 仅在"支持触摸的浏览器/设备"实现；
   桌面版游戏通常只接鼠标。

因此有三种可能，必须 P0 实测才能确定：

| 结果 | 现象 | 可用性 |
|---|---|---|
| ① 转成兼容鼠标事件 | 游戏像被鼠标点击一样响应 | ✅ 最理想，且 `isTrusted=true` |
| ② 页面收到 touch 事件，但 Unity 只处理鼠标 | 无反应 | ❌ |
| ③ Chromium 未注册触摸 / 页面未启用 | 完全无事件 | ❌ |

**结论**：

- **可参考的是工程手法**（锚点吃主指针、Z 序借用与还原、命中校验），MaaFw 已实现且 LGPL 可用；
- **作为输入通道，它在微端与网页端都仍是注入**，与当前红线冲突；按既定决策不采用。
- 若将来放宽到 L2（ADB/CDP 同级），网页端更实际的是 CDP；若只允许 L1，则只有前台 Seize。
- 建议把它留作「技术储备/对照实现」，不进入当前 P0；除非红线调整，否则不测该实验。
