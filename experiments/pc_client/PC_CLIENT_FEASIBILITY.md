# 小花仙 PC 微端支持：可行性与实施计划

> 日期：2026-12-06  
> 性质：技术预研报告。本文未执行 PC 实机探测，未改动生产代码。  
> 归档：`experiments/pc_client/`（实验区）；最终执行方案见 `PC_CLIENT_PLAN.md`。  
> 关联：MaaFw 5.12.3 / 5.16.1 / 6.0.0；项目架构 Stage 0-5；P1 公共文案别名表；P2 入口多路径。  
> 注：预研时 MaaFw 6.0 尚未稳定；当前 PyPI 已有 6.0.0 稳定版，版本决策以 `PC_CLIENT_PLAN.md` 为准。

---

## 0. 结论摘要

1. **技术上可行，但不是“改一个连接参数”**。按用户提供的前提，微端与 Android 端 UI 基本一致（B 级，待 P0 核验），OCR、模板匹配、流程编排可复用；真正需要新增的是**设备后端层**（Win32）以及启动链、输入原语、坐标校准三处适配。
2. **本地已具备 Win32 能力**。当前环境 MaaFw 5.12.3 的 `maa/bin` 已包含 `MaaWin32ControlUnit.dll`，`Win32Controller` 可用；5.13 起补齐 Win32 启动/关闭应用、PrintWindow 弹窗合成、AnchoredTouch，5.16.1 是建议升级的稳定版。
3. **合规红线内推荐且唯一采用的是 Seize**。Seize 走 `SendInput`，属于用户层模拟鼠标；SendMessage/PostMessage 是窗口消息注入，Interception 是内核驱动注入，均不采用；LegacyEvent 过时，AnchoredTouch 不移动光标但仍属合成指针注入，需单独评估。
4. **Seize 必须让游戏窗口处于前台，不能后台挂机**。这是 PC 方案最大的使用约束：要么接受“专用机/虚拟机整机占用”，要么放弃 PC 端后台运行。
5. **建议按 P0→P5 分阶段推进**：先只读探测（窗口、截图、OCR、一次无害点击），再抽设备后端，再改启动链与坐标，最后逐模块回归。P0 不通过则不应进入生产代码改造。
6. **MaaFw 先升 5.16.1，6.0 beta 只观察**。6.0 的 BindTarget、游戏自有窗口焦点修复（#1644/#1646）对微端很有价值，但当前是 beta，且涉及 MaaAgent 协议 v9 与 ControlUnit SDK 拆分。

---

## 1. 目标与范围

### 1.1 目标

在不改变现有 Android/MuMu 能力的前提下，评估并规划“小花仙 PC 微端”接入：

- 用 MaaFw `Win32Controller` 完成窗口截图与鼠标/键盘输入；
- 继续使用项目自研 OCR、模板匹配、场景判定与 flow 编排；
- 保持“识图模拟人眼、点击模拟人手”的非注入、非抓包路线；
- 形成可执行的分阶段计划与验收口径。

### 1.2 不在本报告范围

- 不承诺 PC 端一定不会被封号；只做输入方式与实现路径的合规分析。
- 不涉及多开、多账号并发、协议逆向、内存读取、数据包抓取。
- 不包含本轮实际窗口探测与截图抓取（需用户确认后另行执行）。

### 1.3 证据等级

| 等级 | 含义 |
|---|---|
| A | 已在本仓库源码或 MaaFw 源码/发布说明中核实 |
| B | 用户提供的前提或既有实机观察，尚未在本轮复核 |
| C | 基于实现方式的推断，必须由 P0 实测确认 |

---

## 2. 项目现状

### 2.1 运行链路

```text
CLI / WebUI / WPF
      │
OCREngine（Device / Ocr / Locator / Action / Flow 五层）
      │  MaaFw AdbController + 自研 RapidOCR/OpenCV + flow JSON
      ▼
MuMu 模拟器（ADB 127.0.0.1:16384）
```

- 设备控制：`maa.controller.AdbController`，只使用 `post_connection/screencap/click/swipe/touch_down/move/up/start_app/stop_app` 等稳定接口。
- 识别：RapidOCR + 模板匹配（`resource/template/`，按 `screen_w/1280` 缩放）+ HSV 颜色判据。
- 编排：`flows/*.json` 的 51 种步骤原语，7 模块 `startup→plant→social→energy→claim→daily→idle`。
- 坐标：流程普遍使用 `region_rel` 相对坐标；引擎工作区由 MaaFw 截图缩放决定，默认短边 720。

### 2.2 Android 耦合点清单

这些位置是 PC 接入时必须抽象或替换的“硬耦合”。

| # | 位置 | 现状 | PC 端影响 |
|---|---|---|---|
| 1 | `ocr_engine/engine/_device.py` `connect()` L48-92 | 固定 `AdbController(adb_path, address)` | 必须支持 `Win32Controller(hWnd, ...)` |
| 2 | 同文件 L74-87 | 用 `adb exec-out screencap -p` 读实机分辨率 | Win32 需从客户区/窗口矩形读取 |
| 3 | 同文件 L94-119 | `dumpsys window/activity` 解析前台包名 | Win32 需 `GetForegroundWindow`/进程/窗口类名 |
| 4 | 同文件 `launch_app()` L122-181 | `post_start_app` → `monkey/am start` | Win32 需启动 exe（5.16.1 支持 Win32 start_app） |
| 5 | 同文件 `stop_app()/restart_app()` L187-223 | `post_stop_app` → `am force-stop` | Win32 需结束进程（5.16.1 支持 Win32 stop_app） |
| 6 | 同文件 `detect_startup_stage()` L225-278 | 阶段判定后按“前台包名 != 目标包名”判 need_restart | Win32 改为“目标窗口是否存在/是否前台” |
| 7 | 同文件 `back()` L364-380 | `adb shell input keyevent 4`，失败点左上角 | PC 无 Android 返回键，需改用界面关闭按钮/ESC |
| 8 | `plant.py` L339-350 | `adb shell input text` 输入种子名 | Win32 需 `post_input_text`（SendInput Unicode）并验证中文 |
| 9 | `ui_ops.py` L148-157 | `keyevent 123/67` 清空输入框 | Win32 需键盘事件（End/Backspace） |
| 10 | `ui_ops.py` L192-218 | `adb input text` + 点输入法“确定” | Win32 需处理无 Android 输入法面板的差异 |
| 11 | `pollin/primitives.py` L213-225 | `adb input text` / `keyevent` 翻页 | 同上 |
| 12 | `buy_seed.py` L275-278 | `adb input text` 输入购买数量 | 同上 |
| 13 | `main.py` L41-46 | CLI `--address/--adb/--app-package/--app-activity` | 需增加 `--device win32` 与窗口选择参数 |
| 14 | `app/engine_service.py` L20-38 | 引擎单例固定 ADB 参数 | 需支持设备后端配置 |
| 15 | `core/ports.py` L24-41 | `DevicePort` 暴露 `adb_path/address` | 需泛化为 `target_id` 或后端对象 |
| 16 | `config/schema.py` L29-32 | 仅 `app_package/app_activity` | 需增加窗口类名/标题、exe、截图/输入方式 |
| 17 | `diagnostics/env_check.py` L128-149 | ADB 路径/端口检查 | 需增加 Win32 窗口与 MaaFw DLL 检查 |
| 18 | `diagnostics/bundle.py`、`redact.py` | 诊断包含 ADB 路径脱敏 | 需增加窗口标题/exe 路径脱敏 |

### 2.3 坐标契约与分辨率风险

| 机制 | 现状 | PC 端判断 |
|---|---|---|
| 工作区 | MaaFw 默认截图**短边 720**；16:9 即 1280×720 | Win32 截图同样经过 ControllerAgent 缩放，16:9 客户端仍是 1280×720 |
| 相对坐标 | `region_rel`、`click_rel` 按 `screen_w/screen_h` 换算 | 可复用 |
| 模板尺度 | 模板按 `screen_w/1280` 缩放，搜索尺度 0.7~1.0 | 16:9 可复用；非 16:9 需重新采样 |
| 绝对像素阈值 | `BIAS_MAX_PX=60`、`BIAS_HARD_PX=180`（工作区像素） | 工作区宽度不是 1280 时会偏，需要改成相对阈值 |
| 按钮底色判据 | `button_enabled` 取文字左右 `x±40~85`、`y±8` 像素条带 | 同上，属于 1280 宽校准值 |
| 局部精识 | 以命中点为中心 ±60/±40 像素裁剪放大 | 同上 |
| 登录界面 | 固定尺寸，使用“锚点 + 像素偏移” | PC 登录页尺寸未知，需 P0 实测；若不同则重新标定 |
| 派对按钮 | 采样框 ±4.3%W × ±3.1%H | 已是相对尺寸，风险较低 |

结论：**相对坐标体系可复用；绝对像素假设是 PC 端校准的主要工作项**。

### 2.4 架构与近期更新状态

- 架构演进 Stage 0-5 已完成：`app/` 服务层、`config/schema.py` 单源、`core/ports.py`、`pollin/` 分包、`webui.py` 薄入口。
- 2026-12-04：菜单/莱单别名、花仙乐园入口加固、种植肥力聚焦、奖励标题优先、采粉上限。
- 2026-12-05：P1 公共文案别名表（`data/ui_texts.json`）；P2 入口多路径 + 到达校验（`entries.json` 的 `paths`/`verify_text`，`run_navigate` 已消费）。
- 2026-12-06：确认“仙豆任务卡住”为非死锁（OCR 慢 + 管道块缓冲），`main.py` 增加行缓冲。
- 待补：P2 的实机回归（花灵派对/体力任务）。

---

## 3. MaaFw Win32 实现调研

调研对象：MaaFramework `v5.16.1` 源码与 `main`（6.0.0-beta.4）差异。实现位于 `source/MaaWin32ControlUnit/`。

### 3.1 控制单元与选型

`Win32ControlUnitMgr` 持有：

- `hWnd`：目标窗口句柄；
- `screencap_method`：截图方式位掩码；
- `mouse_method` / `keyboard_method`：输入方式（可相同复用）。

`connect()` 的关键动作：

1. 设置 **Per-Monitor DPI Aware V2**，确保 `GetClientRect` 等返回物理像素；
2. 校验窗口句柄；
3. 构建所有候选截图器，逐个预热并计时，**选择最快的可用方式**；
4. 创建输入器，标记连接成功。

默认枚举（5.12.3 与 5.16.1 一致）：

| 枚举 | 值 | 含义 |
|---|---|---|
| `GDI` | 1 | `GetDC` + `BitBlt` |
| `FramePool` | 2 | Windows.Graphics.Capture |
| `DXGI_DesktopDup` | 4 | 桌面复制整屏 |
| `DXGI_DesktopDup_Window` | 8 | 桌面复制后裁窗口 |
| `PrintWindow` | 16 | `PrintWindow` |
| `ScreenDC` | 32 | 屏幕 DC |
| `Background` | 18 | `FramePool` + `PrintWindow`（按位或） |
| `Foreground` | 40 | `DXGI_DesktopDup_Window` + `ScreenDC`（按位或） |

### 3.2 截图实现要点

| 方式 | 实现 | 对微端的含义 |
|---|---|---|
| GDI | `GetDC(hwnd)` → `BitBlt` → `GetBitmapBits` | GPU 直出窗口通常黑屏（C 级推断，需实测） |
| PrintWindow | `PW_CLIENTONLY` + `PW_RENDERFULLCONTENT` → `GetDIBits` | 5.13 起会把 `GetLastActivePopup` 的活动弹窗按屏幕偏移合成回主图，适合游戏内弹窗 |
| FramePool | WGC + D3D11 取帧，等待新帧最多 2s；尺寸变化重建 | 适合 Win10/11 常规窗口；最小化时配合伪最小化 |
| 伪最小化 | 临时加 `WS_EX_LAYERED` + `WS_EX_TRANSPARENT`、alpha=0、`SW_SHOWNOACTIVATE`，截完恢复并重新最小化 | 可在窗口最小化时继续截图，但会短暂改窗口样式 |
| DXGI_DesktopDup_Window | 先确保前台（5s 冷却）、挪回屏幕内，整屏复制后按客户区裁剪 | 必须前台，且会被其他窗口遮挡影响 |
| ScreenDC | 抓屏幕 DC | 同样依赖可见、无遮挡 |

### 3.3 输入实现与红线判定

| 方式 | 实现 | 是否可用 |
|---|---|---|
| **Seize** | `ensure_foreground_and_topmost` → `ClientToScreen` → `SetCursorPos` → `SendInput(LEFTDOWN/UP)`；默认 `block_input=false`，不阻断用户输入 | **推荐**：用户层模拟人手；会抢前台/光标，不能后台 |
| SendMessage / PostMessage | 直接发 `WM_LBUTTONDOWN/MOUSEMOVE/UP` 或键盘消息；可选 `WithCursorPos`/`WithWindowPos` | 不采用：窗口消息注入 |
| LegacyEvent | `mouse_event` 旧 API | 不采用：过时且仍为事件注入 |
| AnchoredTouch（5.13+） | `CreateSyntheticPointerDevice` + `InjectSyntheticPointerInput` → `WM_POINTER`；锚点窗口吃掉主指针；不移动光标、不改前台；临时提升/降透明度避免遮挡 | 需单独评估：非内核驱动，但仍是合成指针注入；仅鼠标 |
| Interception | 内核驱动注入 | **明确不采用** |

补充：Seize 的 `click/swipe` 已被标记 deprecated；`get_features()` 返回 `UseMouseDownAndUpInsteadOfClick`，上层 ControllerAgent 会改用 `touch_down/touch_up` 组合。

### 3.4 启动/关闭与焦点

- 5.13 起 Win32 支持 `start_app`（`CreateProcessW`，失败时 `ShellExecuteExW` 提权）与 `stop_app`（按 hwnd 或 exe 结束进程）。
- 5.16.1 的 `SeizeInput` 在每次按下/移动/抬起前都会 `ensure_foreground_and_topmost`。
- 6.0 的 `ForegroundUtils` 新增 `is_foreground_or_owned()`：前台窗口是目标窗口本身，或与其同属一个 `GA_ROOTOWNER`（游戏自己的登录框、下拉框）时，不再抢前台，避免把弹窗顶掉。
- 6.0 的 PrintWindow 保留子窗口 HWND（#1644）；Win32 控制单元内部出现 `bind_target`（按类名/标题正则选窗口，支持 Desktop 模式与运行中重绑），但当前 Python `Win32Controller` 构造签名未变。

### 3.5 版本差异与本项目关系

| 版本 | 与本项目相关的变更 |
|---|---|
| 5.12.3（当前） | 已有 `Win32Controller` 与 `MaaWin32ControlUnit.dll`；Win32 无启停应用 |
| 5.13.0 | Win32 启停应用（#1376）、PrintWindow 弹窗合成（#1451）、AnchoredTouch（#1456）、前台截图激活修复（#1438）；MuMu display id 缓存修复 |
| 5.14.0 | TouchDown/KeyDown `auto_up`（#1484） |
| 5.15.0 | ADB 读超时丢弃不完整输出（#1592） |
| 5.16.0 | Win32 全屏窗口豁免（#1587）；ADB 拒绝空 gzip 截图（#1599） |
| 5.16.1 | RawByNetcat 崩溃修复（#1616）、识别图缓存释放（#1618） |
| 6.0.0b4 | 子窗口 HWND 保留（#1644）、游戏自有窗口不抢前台（#1646）、BindTarget、PI V2、MaaAgent v9 |

---

## 4. PC 端可行性判断

### 4.1 可直接复用的部分

- OCR、模板匹配、HSV 判据、场景注册表、`entries.json` 导航、flow 编排。
- 相对坐标与 `region_rel`。
- 失败登记、日志、WebUI 状态、WPF 壳、诊断包框架。
- MaaFw 的截图缩放与 `post_*` 调用方式（Win32Controller 与 AdbController 接口同构）。

### 4.2 必须由 P0 实测回答的问题

| # | 问题 | 判定标准 | 不通过的后果 |
|---|---|---|---|
| Q1 | 微端窗口能否用 `FramePool/PrintWindow` 截到非黑画面？ | 连续 10 帧 ≥95% 非黑、尺寸稳定 | 只能前台 + DesktopDup，后台能力消失 |
| Q2 | Seize 点击能否命中游戏 UI？ | 一次无害点击（如开关菜单）落在预期位置 ±20px，且窗口到前台 | PC 端输入路线不可行 |
| Q3 | 客户端客户区比例是否 16:9？ | `GetClientRect` 宽高比 16:9，无黑边 | 模板/绝对像素阈值需重新标定 |
| Q4 | DPI 100%/125%/150% 下坐标是否一致？ | 三种 DPI 下同一按钮点击偏差 ≤20px | 需强制 DPI 或改坐标换算 |
| Q5 | 登录/更新/进入游戏页是否与 Android 一致？ | OCR 能读到 `登录/点击进入游戏/开始更新资源/点击签到` | 启动链需单独适配 |
| Q6 | 中文输入（种子名/数量）是否生效？ | `post_input_text` 后 OCR 能读到输入内容 | 需改用游戏内数字键盘/候选方案 |
| Q7 | 微端是否为独立顶层窗口？ | 枚举到独立 hWnd；`GA_ROOTOWNER` 稳定 | 子窗口/嵌入窗口需 6.0 或特殊处理 |

### 4.3 风险清单与对策

| 风险 | 等级 | 对策 |
|---|---|---|
| 封号（PC 端风控策略未知） | 高 | 只用 Seize；不读内存、不抓包、不注入；控制频率与随机延迟；小号验证 |
| Seize 抢前台，无法后台 | 高 | 专用机/虚拟机；或明确接受“运行时整机占用” |
| 窗口被遮挡导致截图错误 | 中 | 优先 FramePool/PrintWindow；失败再前台；加截图有效性检查 |
| 最小化/隐藏时无法截图 | 中 | 依赖 MaaFw 伪最小化；P0 验证；否则要求窗口保持显示 |
| DPI/分辨率导致坐标偏差 | 中 | P3 统一相对阈值；P0 覆盖 100/125/150% |
| 登录/更新/公告 UI 差异 | 中 | 启动链只读探测 + 如实失败；OCR 文案入别名表 |
| 中文输入法差异 | 中 | `post_input_text` 验证；失败则用游戏内输入控件/数字键盘 |
| 微端更新导致窗口类名/标题变化 | 低 | 配置化窗口选择（类名/标题正则），不写死 |
| 与 Android 双后端维护成本 | 中 | 设备后端接口统一；ADB 保持默认后端 |

### 4.4 可行性结论

**有条件可行**：

- 满足 Q1/Q2/Q3/Q5 时，可以把 PC 端作为“第二设备后端”接入，复用现有识别与流程；
- 若 Q1 失败（只能前台截图）且用户不能接受整机占用，则 PC 端只能做“前台人工陪跑”，不适合挂机；
- 若 Q5 失败（登录/更新链差异大），PC 端需要单独维护启动模块，成本上升但仍可做。

---

## 5. 实施计划

> 原则：先探测后改码；每个阶段独立验收；不破坏 ADB 主路径。

### 5.1 阶段总表

| 阶段 | 目标 | 主要改动 | 验收 | 前置 |
|---|---|---|---|---|
| **P0 只读探测** | 回答 Q1-Q7 | 独立探测脚本（不接生产流程）：枚举窗口、6 种截图、OCR 对比、一次无害点击 | 输出探测报告 + 截图；Q1/Q2 至少各有一个可行组合 | 用户启动微端并确认 |
| **P1 设备后端抽象** | ADB/Win32 双后端 | 新增 `DeviceBackend` 接口；`AdbBackend` 包装现有逻辑；`Win32Backend` 用 `Win32Controller`；`_device.py` 改为委托 | ADB 全量单测 + 实机冒烟零回归；Win32 能连接/截图/点击 | P0 通过 |
| **P2 启动链适配** | 冷启动到家园 | 目标从“包名”改为“窗口/进程”；Win32 启停应用；`need_restart` 判据改为窗口存在性；`back()` 改为关闭按钮/ESC | 手动打开微端后可自动登录/进入游戏/签到/归位；失败有明确日志 | P1 |
| **P3 坐标校准** | 1280×720 契约稳定 | 绝对像素阈值改相对；模板按 PC 截图重采样；DPI/非 16:9 适配 | 100/125/150% DPI 与 16:9 下关键按钮命中；偏差 ≤ 阈值 | P1/P2 |
| **P4 模块回归** | 全流程可用 | 逐模块跑 startup/plant/social/energy/claim/daily/idle；修复 PC 特有差异 | 一轮完整日常无 `[失败]`，或差异有明确记录 | P3 |
| **P5 发布与合规** | 可交付 | 配置 schema/CLI/WebUI/WPF 增加设备选择；文档、支持矩阵、第三方 NOTICE | 源码模式与发行包均可选 ADB/Win32；文档一致 | P4 |

### 5.2 P0 探测清单（建议）

1. `Toolkit.find_desktop_windows()` 枚举全部可见窗口，记录 hWnd、类名、标题、PID、窗口/客户区矩形。
2. 对目标窗口依次尝试 `GDI / FramePool / PrintWindow / DXGI_DesktopDup_Window / ScreenDC / Background`，每种连续抓 10 帧，保存首帧并统计黑屏率、耗时、尺寸。
3. 用现有 OCR 对家园/种植/花灵派对三屏做识别，输出文字块与 Android 基线对比。
4. 在用户确认后，用 Seize 做一次无害点击（如打开/关闭菜单），记录点击前后截图与偏差。
5. 输出 `docs/PC_PROBE_REPORT.md`（探测报告），不修改生产代码。

### 5.3 P1 设备后端接口（建议）

```text
DeviceBackend
├── connect() / connected
├── screenshot()
├── click_abs(x, y) / swipe_abs(...)
├── input_text(text) / key_event(code) / clear_text()
├── launch() / stop() / restart()
├── foreground_target() -> str | None
├── client_size() -> (w, h)
└── back()
```

- `AdbBackend`：把 `_device.py` 现有 ADB 逻辑原样搬入。
- `Win32Backend`：`Win32Controller(hWnd, screencap, mouse, keyboard)`；`input_text` 用 `post_input_text`；`back` 用 UI 关闭按钮或 ESC。
- `OCREngine` 只依赖 `DeviceBackend`，不直接 import `maa.controller`。
- 配置新增：`device_mode=adb|win32`、`win32_window_class`、`win32_window_title`、`win32_exe`、`win32_screencap`、`win32_mouse`、`win32_keyboard`。

### 5.4 P3 坐标校准要点

- 若 PC 客户区不是 16:9（工作区宽度不是 1280），把 `BIAS_MAX_PX/BIAS_HARD_PX`、`button_enabled` 的 ±40~85/±8、`_refine_hit` 的 ±60/±40 改为“按工作区宽高的比例”，或按 `screen_w/1280` 换算。
- 模板仍从 1280×720 截图裁切；PC 端若渲染差异明显，重新采集同名模板。
- 登录页继续用“锚点 + 像素偏移”，但偏移量需按 PC 实际登录页重新标定。
- 对非 16:9 客户区，先确认游戏是否黑边/拉伸；必要时在截图后做内容区裁剪，统一到 16:9 工作区。

---

## 6. 项目更新路径（次级目的）

### 6.1 MaaFw 版本升级路径

**现状**：`requirements.txt` 为 `maafw>=5.12.3,<6`，实际安装 5.12.3；5.16.1 可用（CI 使用）；6.0.0 已是最新稳定版，但本项目未做 6.x 兼容验证。

**兼容性证据**：

- 本项目只使用 `AdbController` 与 9 个 `post_*` 方法；5.12.3/5.16.1/6.0 三版签名逐字一致。
- 三版 ControllerAgent 默认截图短边均为 720，16:9 下工作区仍是 1280×720。
- 5.16.1 的 Windows wheel 为 `py3-none-win_amd64`，要求 Python ≥3.9，兼容当前 Python 3.13。

**建议步骤**：

1. 当前已收紧为 `maafw>=5.12.3,<6`；P0 通过后再单独升级到 5.16.1（避免同时改两个变量）。
2. `pip install -U "maafw==5.16.1"`。
3. 跑全量单测 + `check_project --with-tests`。
4. MuMu 实机冒烟：连接、截图、点击、`navigate 花灵派对`、一轮 `领取奖励`。
5. 更新 `THIRD_PARTY_NOTICES.md` 的版本号与 `docs/RELEASE_PLAN_1.0.md` 的 G1 记录。
6. 保留回滚：`pip install "maafw==5.12.3"`。

**6.0 观察项**：

- 游戏自有窗口/子窗口焦点修复（#1644/#1646）→ 直接影响微端弹窗与下拉框；
- BindTarget（按类名/标题正则绑定窗口）→ 可减少自写窗口枚举；
- MaaAgent 协议 v9、ControlUnit SDK 拆分 → 与当前项目无关，但升级包结构需复核。

### 6.2 项目代码改造路径

按现有架构护栏（Core 不依赖适配器、契约单源、分批迁移、闸门全绿）推进：

```text
Step 1  MaaFw 升 5.16.1（独立提交，不动业务代码）
Step 2  DeviceBackend 抽象（AdbBackend 先行为等价迁移）
Step 3  Win32Backend + 窗口选择配置（P0 通过后）
Step 4  启动链目标抽象（包名 -> 目标标识）
Step 5  输入原语统一（input_text/key_event/clear_text/back）
Step 6  坐标阈值相对化 + 模板/登录页校准
Step 7  逐模块回归与文档/发布
```

与当前进展的关系：

- P1 别名表、P2 入口多路径已完成，说明“先数据后代码、先契约后实现”的路径有效；
- PC 接入应复用同一模式：**先 P0 探测固化事实，再抽接口，再改实现**；
- 不要在 `_device.py` 里直接写 `if win32` 分支，否则会重蹈“单文件多处硬编码”的旧问题。

### 6.3 与 MAA 实现对照

| 能力 | MaaFw/MAA 的实现 | 本项目现状 | 改造方向 |
|---|---|---|---|
| 窗口绑定 | `find_desktop_windows()` 枚举 + hWnd；6.0 BindTarget 支持类名/标题正则 | 无窗口概念 | P1/P2 增加窗口选择与目标标识 |
| 截图 | GDI/FramePool/PrintWindow/DesktopDup/ScreenDC，测速选最快 | MaaFw AdbController 截图 | 直接用 Win32Controller |
| 输入 | Seize/消息/AnchoredTouch/Interception | ADB 触摸 | 只用 Seize |
| 启停 | 5.13+ Win32 `CreateProcessW`/`TerminateProcess` | `adb monkey/am force-stop` | 用 MaaFw 或 subprocess |
| 前台判定 | `GetForegroundWindow` + `GA_ROOTOWNER` | `dumpsys` 包名 | P2 改为窗口/进程判定 |
| 分辨率 | 客户区 + DPI Aware V2 | adb 原生截图 | P1 读客户区 |
| 文本输入 | Seize 的 `KEYEVENTF_UNICODE` | `adb input text` | P1 验证中文输入 |
| 返回 | 无 Android 返回键 | `keyevent 4` | 用界面关闭按钮/ESC |

---

## 7. 决策点

| # | 决策 | 选项 | 建议 |
|---|---|---|---|
| D1 | 是否立即升级 MaaFw | 升 5.16.1 / 留 5.12.3 / 上 6.0b4 | 升 5.16.1；6.0 等正式版 |
| D2 | 是否执行 P0 探测 | 执行 / 暂缓 | 执行；只读 + 一次无害点击，不改生产代码 |
| D3 | PC 端使用姿势 | 前台专用机 / 后台（放弃 Seize） | 前台专用机；否则 PC 挂机价值有限 |
| D4 | 是否保留 ADB 后端 | 双后端 / 只 PC | 双后端；ADB 保持默认 |
| D5 | 是否接受 AnchoredTouch | 接受 / 不接受 | 暂不接受；先以 Seize 为唯一输入 |

---

## 附录 A：证据来源

### 本仓库

- 设备层：`ocr_engine/engine/_device.py`
- 坐标与阈值：`ocr_engine/_constants.py`、`ocr_engine/engine/_judges.py`、`ocr_engine/engine/_clicklog.py`
- 模板匹配：`ocr_engine/engine/_template.py`
- 流程执行：`ocr_engine/engine/_flowexec.py`
- 设备端口：`core/ports.py`
- 配置 schema：`config/schema.py`
- 启动流程：`flows/flow_startup.json`
- 支持矩阵：`docs/SUPPORTED_ENV.md`
- 架构路线：`docs/ARCHITECTURE_ROADMAP.md`
- 进度记录：`PROGRESS.md`（2026-12-05/12-06）

### MaaFw

- Releases：https://github.com/MaaXYZ/MaaFramework/releases
- Win32 控制单元：
  - `source/MaaWin32ControlUnit/Manager/Win32ControlUnitMgr.cpp`
  - `source/MaaWin32ControlUnit/Input/SeizeInput.cpp`
  - `source/MaaWin32ControlUnit/Input/MessageInput.cpp`
  - `source/MaaWin32ControlUnit/Screencap/PrintWindowScreencap.cpp`
  - `source/MaaWin32ControlUnit/Screencap/FramePoolScreencap.cpp`
  - `source/MaaWin32ControlUnit/Screencap/PseudoMinimizeHelper.cpp`
  - `source/MaaWin32ControlUnit/Input/AnchoredTouchInput.h`
  - `source/MaaWin32ControlUnit/Base/ForegroundUtils.h`
- Python 绑定：`source/binding/Python/maa/controller.py`、`define.py`
- 控制器默认缩放：`source/MaaFramework/Controller/ControllerAgent.h`（`image_target_short_side_ = 720`）

### 版本

- 已安装：MaaFw 5.12.3（Python 3.13.15）
- 最新稳定：5.16.1（2026-11-13）
- 最新预发布：6.0.0b4（2026-12-03）

## 附录 B：术语

| 术语 | 含义 |
|---|---|
| Win32Controller | MaaFw 的 Windows 窗口控制器，按 hWnd 截图/输入 |
| Seize | 抢占式输入：前台 + 光标 + `SendInput` |
| FramePool | Windows.Graphics.Capture 帧池截图 |
| PrintWindow | 通过 `PrintWindow` 让窗口自绘到内存 DC |
| AnchoredTouch | 合成触控注入（WM_POINTER），不移动光标 |
| PseudoMinimize | 窗口最小化时的“伪最小化”截图辅助 |
| 工作区 | MaaFw 缩放后的引擎画面，默认短边 720 |
