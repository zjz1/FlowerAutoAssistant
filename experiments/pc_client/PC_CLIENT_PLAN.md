# 小花仙 PC 微端支持：最终开发方案

> 日期：2026-12-06
> 状态：**暂不开发（2026-12-07 评估结论）**；本文保留为技术预案，重启条件见 `FINAL_REPORT.md`。
> 归档：`experiments/pc_client/`（实验区；不直接改主体）
> 依据：`PC_CLIENT_FEASIBILITY.md`（同目录预研报告）+ 本机核实（MaaFw 5.12.3 / 项目源码）
> 原则：先探测后改码；ADB 主线零回归；P0 不过即停；WebUI 冻结

---

## 0. 决策摘要

1. **有条件可行**：PC 微端作为“第二设备后端”接入，复用 OCR、模板、场景、flow 编排；新增 Win32 窗口/截图/输入适配。
2. **先 P0 只读探测**：P0 不碰生产代码，只枚举窗口、试截图、OCR 对比、一次无害点击。P0 的 Q1/Q2/Q3/Q5 是硬门槛。
3. **MaaFw 版本**：当前 `requirements.txt` 已收紧为 `maafw>=5.12.3,<6`（阻止 6.x）；P0 本地保持 **5.12.3**（Win32Controller 已可用），避免同时改两个变量；P1 基线通过后再单独升级 **5.16.1**。`pip index` 显示 6.0.0 已是最新稳定版，但本项目未做 6.x 兼容验证，不直接升级。
4. **后端最小切口**：复用现有 `DevicePort`，新增内部 `ControllerBackend`（ADB/Win32 两个实现），不新建平行业务协议；`_device.py` 改为委托。
5. **WebUI 冻结**：PC 设备选择只进配置/CLI/WPF；不改 `webui.py`/`webui.html`。
6. **合规边界**：只做识图 + 用户层鼠标键盘（Seize）；不做内存读取、抓包、协议逆向、内核注入、多开并发；不承诺不封号。
7. **P0 停止条件**：截图黑屏且不接受前台整机占用、Seize 点击不可用、客户区比例/登录链差异导致成本不可控 —— 任一成立即停止，不进入 P1。

---

## 1. 已核实事实与报告修正

### 1.1 A 级事实（本机已核实）

| 事实 | 证据 |
|---|---|
| MaaFw 5.12.3 已安装 | `importlib.metadata.version('maafw') == 5.12.3` |
| Win32 控制器可用 | `maa.controller.Win32Controller`，签名 `(hWnd, screencap=Background, mouse=Seize, keyboard=Seize)` |
| Win32 原生库存在 | `.venv/Lib/site-packages/maa/bin/MaaWin32ControlUnit.dll`（约 670KB） |
| 窗口枚举可用 | `maa.toolkit.Toolkit.find_desktop_windows()`，返回 `DesktopWindow(hwnd, class_name, window_name)` |
| 截图/输入枚举 | GDI=1 / FramePool=2 / PrintWindow=16 / ScreenDC=32 / Background=18 / Foreground=40；Seize=1 / SendMessage=2 / PostMessage=4 / Interception=512 |
| 项目依赖 | `requirements.txt` 为 `maafw>=5.12.3,<6` |
| ADB 耦合点 | `_device.py` 的 connect/分辨率/前台包名/launch/stop/restart/阶段判定/back 均属实 |
| 业务端口 | `core/ports.py` 的 `DevicePort` 暴露 `adb_path/address` |
| 配置现状 | `config/schema.py` 只有 `app_package/app_activity`，无 Win32 键 |
| 工作区契约 | MaaFw 截图缩放短边 720；实机运行为 1280×720；`region_rel` 体系可复用 |
| 当前基线 | 单测 402、闸门 480 步 / 51 种 / 未知 0、语法 137/137 |

### 1.2 对预研报告的修正

1. **版本信息过期**：报告称“最新稳定 5.16.1、6.0.0b4 是预发布”；当前 PyPI 的 LATEST 是 **6.0.0 稳定版**。仍建议锁 `<6`，但理由改为“6.x 未做兼容验证”，不是“6.0 还是 beta”。
2. **“5.12.3 Win32 无启停应用”不能只看版本**：5.12.3 的 `Win32Controller` 已继承 `post_start_app/post_stop_app`；原生单元是否实现，P0 必须实测。
3. **“Seize 是唯一合规方案”过于绝对**：改为“**默认唯一采用 Seize**”；AnchoredTouch 仅在 Seize 前台约束不可接受时单独评估，不预置结论。
4. **`DeviceBackend` 与现有 `DevicePort` 重叠**：不新建平行业务协议；采用内部 `ControllerBackend`，`DevicePort` 保持不变。
5. **“微端 UI 与 Android 基本一致”仍是 B 级前提**：PC 微端可能是 CEF/Electron/Flash 壳，截图黑屏、字体/DPI/比例都可能不同，P0 必须实测。
6. **`DesktopWindow` 不含 PID/窗口矩形/DPI**：P0 需补 `ctypes`（user32）读取进程、`GetClientRect`、DPI、前台窗口。
7. 报告行号接近但不完全精确；实施以代码为准。

---

## 2. 范围

### 2.1 本次做

- Win32 窗口绑定、截图、鼠标/键盘输入（Seize）。
- 启动链目标从 Android 包名泛化为“设备目标”（ADB 包名 / Win32 exe+窗口）。
- 输入原语统一：文本输入、清空、按键、返回。
- 坐标/阈值/模板/登录页的 PC 校准。
- 逐模块 PC 回归（startup/plant/social/energy/claim/daily/idle）。
- 配置、CLI、WPF 设置、诊断、文档、发行包支持双后端。

### 2.2 不做

- 不读内存、不抓包、不逆向协议、不做内核驱动注入。
- 不做多开/多账号并发。
- 不承诺 PC 端不封号。
- 不改 WebUI（冻结）。
- P0 通过前不改任何生产流程/设备代码。

---

## 3. 总体设计

### 3.1 分层

```text
CLI / WPF
   │
OCREngine（现有 Device/Ocr/Locator/Action/Flow 五层）
   │
ControllerBackend（新增，内部）
   ├── AdbControllerBackend   ← 包装现有 AdbController 逻辑（行为等价）
   └── Win32ControllerBackend ← Win32Controller + 窗口选择 + Seize
   │
MaaFw
```

- `core/ports.py` 的 `DevicePort`/`UiPort` **不新增平行协议**；业务模块继续依赖 `EnginePort`。
- `_device.py` 保留公开能力（`connect/screenshot/click_abs/swipe_rel/launch_app/stop_app/restart_app/detect_startup_stage/back`），内部委托 `ControllerBackend`。
- `adb_path/address` 保留为兼容属性；Win32 模式下置空或填目标标识，不让业务层直接依赖。

### 3.2 内部 `ControllerBackend` 最小接口

```text
connect() -> bool
screenshot() -> ndarray | None
click_abs(x, y) / swipe_rel(...) / touch_down/move/up
input_text(text) -> bool
key_event(key) / clear_text()
launch(target) / stop(target) / restart(target)
foreground_target() -> str | None
client_size() -> (w, h)
back()
```

- `AdbControllerBackend`：把 `_device.py` 现有 ADB 逻辑原样搬入，先做行为等价迁移。
- `Win32ControllerBackend`：`Win32Controller(hWnd, ...)`；窗口通过 `Toolkit.find_desktop_windows()` + 配置匹配。
- 不在 `_device.py` 里写 `if win32` 分支；差异全部下沉到后端实现。

### 3.3 配置与目标标识

新增配置（默认值保持 ADB 不变）：

| 键 | 默认 | 说明 |
|---|---|---|
| `device_mode` | `adb` | `adb` / `win32` |
| `win32_exe` | `""` | 微端可执行文件（启动/停止/匹配） |
| `win32_window_class` | `""` | 窗口类名精确/前缀匹配 |
| `win32_window_title` | `""` | 窗口标题正则 |
| `win32_screencap` | `18` | Background（FramePool+PrintWindow） |
| `win32_mouse` | `1` | Seize |
| `win32_keyboard` | `1` | Seize |
| `win32_client_crop` | `""` | 非 16:9 时的客户区裁剪/黑边处理 |

- ADB 继续使用 `app_package/app_activity`；Win32 使用 `win32_*`。
- 不写死 hWnd/坐标；窗口每次连接时按配置重新匹配。

### 3.4 坐标、输入、启动链

- **坐标**：保持 1280×720 工作区契约；若 PC 客户区非 16:9，先在截图后裁剪/黑边处理到 16:9，再进入 OCR/点击；点击坐标再映射回客户区。
- **绝对像素阈值相对化**：`BIAS_MAX_PX/BIAS_HARD_PX`、`button_enabled` 的采样框、`_refine_hit` 的裁剪框，统一按 `screen_w/1280`、`screen_h/720` 换算或改成相对比例。
- **模板**：仍按 `screen_w/1280` 缩放；PC 渲染差异明显时重新采集同名模板。
- **输入**：ADB 保持 `adb shell input text`；Win32 用 `post_input_text`（SendInput Unicode），中文输入失败时回退游戏内输入/数字键盘；清空用 End/Backspace + OCR 复核。
- **启动链**：ADB 保持 dumpsys 包名；Win32 用 `GetForegroundWindow`/进程/exe 判定；`launch/stop` 优先 MaaFw，P0 验证 5.12.3 是否支持，不支持则用 `subprocess` 启停；`back` 用界面关闭按钮/ESC，不用 Android keyevent 4。
- **登录/更新/公告**：P0 实测后再决定是否加别名/区域；未实测不写数据。

---

## 4. 阶段计划

### P0 只读探测（不改生产代码）

- **目标**：回答 Q1-Q7：
  - Q1 截图是否黑屏（6 种方式 × 10 帧，≥95% 非黑、尺寸稳定）；
  - Q2 Seize 一次无害点击是否命中（±20px，且需前台）；
  - Q3 客户区是否 16:9（否则裁剪/重标定）；
  - Q4 DPI 100/125/150 坐标是否一致（≤20px）；
  - Q5 登录/更新/进入游戏页是否与 Android 一致；
  - Q6 中文输入是否生效；
  - Q7 是否独立顶层窗口（子窗口/嵌入窗口需特殊处理）。
- **交付**：`experiments/pc_client/probe/pc_probe.py`（只读，无害点击需用户确认）、`experiments/pc_client/PC_PROBE_REPORT.md`、`experiments/pc_client/evidence/*.png`。
- **验收**：Q1/Q2/Q3/Q5 通过；Q4/Q6/Q7 有明确结论和回退方案。
- **停止**：Q1/Q2/Q3/Q5 任一不可接受 → 停止，不进入 P1。

### P1 设备后端最小抽象

- **改动**：新增 `ocr_engine/device/{base,adb,win32,factory}.py`；`_device.py` 改委托；`AdbControllerBackend` 先行为等价。
- **验收**：402 单测 + 闸门全绿；ADB 实机冒烟（连接/截图/点击/`navigate 花灵派对`/一轮领取）零回归；Win32 能连接/截图/点击。
- **停止**：ADB 出现任何回归 → 回退 P1。

### P2 启动链与窗口目标

- **改动**：`_device.py`、`app/engine_service.py`、`config/schema.py`、`main.py`、诊断；启动目标从包名泛化为设备目标；Win32 前台/启停/back。
- **验收**：手动打开微端后能自动登录/更新/进入游戏/签到/归位；ADB 启动链不变。
- **停止**：启动链差异大到需要单独维护一套模块且成本不可控 → 重新评估。

### P3 输入原语与坐标校准

- **改动**：`_device.py`、`ui_ops.py`、`plant.py`、`pollin/primitives.py`、`buy_seed.py`；`_constants.py`、`_judges.py`、`_clicklog.py`、`_template.py`；登录页锚点偏移。
- **验收**：DPI 100/125/150、16:9/裁剪后关键按钮命中；中文输入；模板匹配；登录页可进。
- **停止**：坐标偏差无法通过裁剪/相对化收敛 → 重新评估 PC 端价值。

### P4 模块回归

- **改动**：PC 特有差异修复；flow 别名/区域只在实机证据后增补。
- **验收**：一轮完整日常无 `[失败]`，或每个差异有明确记录；ADB 同时回归。
- **停止**：某模块在 PC 端不可用且无合规替代 → 记录为“PC 不支持”，不强行绕过。

### P5 配置、UI 与发布

- **改动**：`config/schema.py`、`app/config_service.py`、`main.py`（`--device`/`--window`/`--exe`）、WPF 设置页设备选择、`diagnostics/env_check.py`、`diagnostics/redact.py`、`docs/SUPPORTED_ENV.md`、`THIRD_PARTY_NOTICES.md`、`tools/check_project.py`、测试。
- **WebUI**：冻结，不改。
- **验收**：源码模式与发行包均可选 ADB/Win32；ADB 默认；WPF 构建/单测通过；文档与契约一致。

---

## 5. P0 详细清单

1. 启动微端，`Toolkit.find_desktop_windows()` 枚举全部窗口；记录 hwnd/类名/标题，并用 `ctypes` 补 PID、窗口/客户区矩形、DPI、是否前台。
2. 对目标窗口依次尝试 `GDI / FramePool / PrintWindow / DXGI_DesktopDup_Window / ScreenDC / Background`，各 10 帧；统计黑屏率、尺寸、耗时，保存首帧。
3. 用现有 RapidOCR 对家园/种植/花灵派对三屏识别，输出文字块与 Android 基线的差异。
4. 用户确认后，用 Seize 做一次无害点击（开/关菜单）；记录是否需要前台、点击偏差。
5. 实测 `post_input_text` 中文、`post_start_app/post_stop_app` 在 5.12.3 的行为（API 存在 ≠ 原生实现）。
6. 在 100%/125%/150% DPI 下重复一次截图+点击，记录偏差。
7. 输出 `experiments/pc_client/PC_PROBE_REPORT.md`；Q1/Q2/Q3/Q5 不过则停止。

---

## 6. 文件级影响（计划）

| 区域 | 文件 | 阶段 |
|---|---|---|
| 设备后端 | `ocr_engine/device/{base,adb,win32,factory}.py`（新增）、`ocr_engine/engine/_device.py` | P1/P2 |
| 端口 | `core/ports.py`（原则上不改；如改只做向后兼容扩展） | P1 |
| 启动/配置 | `app/engine_service.py`、`config/schema.py`、`app/config_service.py`、`main.py` | P2/P5 |
| 输入 | `ui_ops.py`、`plant.py`、`pollin/primitives.py`、`buy_seed.py` | P3 |
| 坐标/模板 | `ocr_engine/_constants.py`、`engine/_judges.py`、`engine/_clicklog.py`、`engine/_template.py` | P3 |
| 诊断 | `diagnostics/env_check.py`、`diagnostics/bundle.py`、`diagnostics/redact.py` | P5 |
| 流程 | `flows/flow_startup.json`、`flows/common/entries.json`（仅实机证据后） | P2/P4 |
| UI | WPF（C#）设置页/设备选择；**WebUI 不动** | P5 |
| 闸门/测试 | `tools/check_project.py`、`tests/*`、`tools/replay.py` | 全程 |
| 文档 | `experiments/pc_client/PC_PROBE_REPORT.md`、`docs/SUPPORTED_ENV.md`、`PROGRESS.md`、`CHANGELOG.md` | 全程 |

---

## 7. 测试与证据

- **离线**：每个阶段跑全量单测 + `tools/check_project.py`；P1 起保持 402 不下降；新增后端/配置/坐标单测；必要时用 `tools/replay.py` 做帧集回归。
- **ADB 实机**：P1/P2/P4 各做一次冒烟（连接、截图、点击、`navigate 花灵派对`、一轮领取），确保主线零回归。
- **PC 实机**：P0 探测报告；P2 冷启动到家园；P3 DPI/比例/中文输入；P4 一轮完整日常。
- **证据**：`experiments/pc_client/evidence/` 截图、`experiments/pc_client/PC_PROBE_REPORT.md`、运行日志、失败登记；没有证据不写“通过”。

---

## 8. 风险与停止条件

| 风险 | 等级 | 对策/停止条件 |
|---|---|---|
| 截图黑屏（GPU 直出/CEF） | 高 | P0 Q1；只能前台且不接受 → 停止 |
| Seize 抢前台 | 高 | 专用机/整机占用；不接受 → 停止 |
| 封号/风控 | 高 | 只用 Seize；不读内存/抓包/注入；小号验证；不承诺 |
| 客户区非 16:9 | 中 | 裁剪/黑边处理；Q3 不过则重标定，成本不可控则停 |
| DPI 坐标偏差 | 中 | 相对阈值 + 强制 DPI；Q4 不过则重新评估 |
| 登录/更新链差异 | 中 | Q5；差异大则单独维护启动模块 |
| 中文输入失败 | 中 | Q6；回退游戏内输入/数字键盘 |
| 窗口类名/标题变化 | 低 | 配置化正则匹配，不写死 hWnd |
| 双后端维护成本 | 中 | `ControllerBackend` 薄接口；ADB 默认；回归矩阵固定 |
| MaaFw 6.x 兼容 | 中 | 锁 `<6`；升级 5.16.1 单独提交并回归 |

---

## 9. 分支与提交

1. **Step 0 已完成**：Android 改动已提交（`ed710ef`），与 PC 工作隔离。
2. **实验区**：`experiments/pc_client/`；P0 只加 `probe/`、`evidence/` 与报告，不改主体。
3. 稳定部分合并时再开 `feature/pc-win32` 分支；每阶段一个提交；提交前跑单测 + 闸门。
4. 不擅自推送；推送须用户明确要求。不泄露本机路径/账号。
5. 回滚：P1/P2 出回归直接回退分支；MaaFw 可回退 `pip install maafw==5.12.3`。

---

## 10. 需要确认/提供

1. 微端的可执行文件/启动方式/窗口标题（是否已安装并可运行）。
2. 是否接受 Seize 的“前台/整机占用”使用姿势（否则 PC 挂机价值有限）。
3. 是否允许 P0 做一次无害点击（开/关菜单）。
4. 是否允许切换 100/125/150% DPI 做坐标测试。
5. 当前 Android 改动已提交（`ed710ef`），无需再确认。
6. MaaFw 升级时机：P0 保持 5.12.3，P1 后单独升 5.16.1（建议）。
