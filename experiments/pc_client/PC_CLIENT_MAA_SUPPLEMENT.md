# PC 微端适配补充报告：不用第二台 PC/虚拟机时，MAA 实现能给我们什么

> 日期：2026-12-07  
> 性质：`PC_CLIENT_FEASIBILITY.md` 的补充报告，不修改原报告。  
> 归档：`experiments/pc_client/`（实验区，不进入主体）；执行方案见 `PC_CLIENT_PLAN.md`。  
> 审阅备注（2026-12-07，本仓维护者）：事实核对与修正见文末「附录 C · 审阅与修正」，修正优先于正文。  
> 新增前提：已确认**不使用第二台 PC、不使用虚拟机**，只能在同一台 Windows 主机的同一会话内运行。  
> 目的：基于 MAA 对明日方舟 PC 端的真实实现，重新分析小花仙微端在“单机单会话”约束下的可行路径。

---

## 0. 结论摘要

1. **原报告的核心结论仍然成立：在本项目“只用 Seize”的红线下，PC 微端必须前台运行。** 不用第二台 PC/虚拟机，就没有独立的会话、前台窗口和光标；Seize 会占用这台电脑的鼠标。
2. **但需要修正一个容易误解的点：MAA 的 PC 支持并不默认要求前台。** 当前 MAA 默认是 `PrintWindow + PostMsg-WindowPos + SendMessage`，其自带文案是“全后台，不抢鼠标，窗口会乱飞”。Seize 只是其中一个可选模式，文案明确写着“前台，完全抢鼠标”。
3. **MAA 的后台模式不是“非注入”。** `PostMsg-WindowPos` 通过窗口消息投递点击，并把游戏窗口移动到真实光标下方来骗过“只读真实光标”的游戏；`AnchoredTouch` 是合成触控注入。两者都不符合本项目“非注入”的红线。
4. **单机单会话下只有三条路**：
   - **S 严格路线**：只用 Seize，PC 微端前台独占；适合“挂机时人不用电脑”。
   - **B 放宽路线**：参考 MAA 的后台模式，允许窗口消息/合成触控；可以边用电脑，但属于注入，且窗口会乱飞/闪烁，风险需用户明确接受。
   - **A 回退路线**：继续 MuMu + ADB；这是目前唯一成熟、可后台的方案。
5. **建议先做 P0 输入模型探测**：小花仙微端到底读“真实光标位置”还是“消息里的坐标”，决定了 MAA 的 `PostMsg-WindowPos` 是否有参考价值。若只认 Seize，则 PC 微端在严格红线下只能前台独占。
6. **如果既不想前台独占、也不接受注入，PC 微端路线不成立**；这不是实现问题，而是输入模型与合规约束的硬冲突。

---

## 1. 背景与变更

### 1.1 原报告的前提

`docs/PC_CLIENT_FEASIBILITY.md` 按“Seize 是唯一合规输入”展开，因此结论是：

- PC 微端必须前台；
- 若要后台/并行使用电脑，需要专用机或虚拟机；
- 否则 PC 微端挂机价值有限。

### 1.2 本次新增的约束

用户明确：**不使用第二台 PC，也不使用虚拟机**。  
这意味着：

- 没有独立的 Windows 会话；
- 没有独立的前台窗口、光标和输入队列；
- 任何 Seize 操作都会占用用户正在使用的鼠标；
- Win11 虚拟桌面不能提供隔离（一个会话仍只有一个前台窗口/光标）。

### 1.3 本报告要回答的问题

1. MAA 的 PC 端到底用了哪些输入模式？默认是什么？
2. 这些模式里，哪些能在“单机单会话”下边用电脑边挂机？
3. 小花仙微端能否复用 MAA 的后台模式？
4. 在严格红线与放宽红线之间，项目应该怎么选？

---

## 2. MAA 的 PC 端实现拆解

### 2.1 输入模式矩阵

MAA 的 Win32 连接暴露了多种鼠标输入方式，界面文案已经写得很直白：

| 模式 | 前台 | 抢鼠标 | 后台 | MAA 文案/机制 | 对本项目 |
|---|---|---|---|---|---|
| **Seize** | 是 | 是 | 否 | “Seize（前台，完全抢鼠标）”；`SetCursorPos` + `SendInput` | 严格红线内唯一可用；独占电脑 |
| **PostMsg-WindowPos** | 否 | 否 | 是 | “推荐，全后台，不抢鼠标，窗口会乱飞，截图方式仅 PrintWindow，建议最小化”；把窗口移到真实光标下方，再 `PostMessage` 点击，最后恢复窗口位置 | 窗口消息注入，红线不允许 |
| **PostMsg-CursorPos** | 否 | 短暂 | 半后台 | “半后台，短暂抢鼠标”；短暂移动真实光标后还原 | 红线不允许 |
| **AnchoredTouch** | 否 | 否 | 是 | “全后台，不抢鼠标，合成触控注入，需 Win10 1809+，被遮挡时窗口短暂闪烁”；`WM_POINTER` | 合成触控注入，需单独评估 |
| 纯 PostMsg / SendMsg | 否 | 否 | 是 | “全后台，明日方舟仅按真实鼠标定位，无效” | 对读真实光标的游戏无效；且属注入 |

### 2.2 MAA 的默认配置

MAA 当前 Win32 默认值：

```text
截图：PrintWindow
鼠标：PostMessageWithWindowPos
键盘：SendMessage
```

因此：**MAA 的 PC 支持默认不是前台模式**，而是“后台消息 + 窗口位置对齐”。  
但这不是“非注入”：它仍然是 `PostMessage`，只是用移动窗口的方式让游戏读到正确的真实光标坐标。

### 2.3 截图模式矩阵

| 模式 | MAA 文案 | 含义 |
|---|---|---|
| **PrintWindow** | “后台，稳定，可最小化” | 窗口自绘到内存 DC；MAA 的 WindowPos 模式强制使用它 |
| **WGC / FramePool** | “后台，高效，不可最小化” | Windows.Graphics.Capture；窗口最小化后可能停帧 |
| **ScreenDC** | “后台，备用，不可最小化” | 屏幕 DC；依赖窗口可见 |
| **DesktopWindow** | “前台，不可遮挡” | 桌面复制后裁窗口；必须前台、无遮挡 |

### 2.4 MAA 的运行前提

MAA 对 PC 端的官方提示：

1. **需要管理员权限**（游戏客户端通常以管理员运行，UIPI 会拦截低权限输入）。
2. 游戏 UI 缩放设为 **100%**。
3. 游戏分辨率 **16:9**，推荐 1280×720 或 1920×1080。
4. 调小鼠标指针比例，减少对识别区域的遮挡。
5. PC 端由社区维护，稳定性不保证；**如非必要，建议优先使用 ADB 模拟器**。

### 2.5 关键结论

- MAA 的“后台”能力来自两种注入：窗口消息（`PostMsg-WindowPos`）或合成触控（`AnchoredTouch`）。
- MAA 的“前台”模式是 Seize，和本项目当前可接受的输入方式一致。
- **MAA 的实现不能同时满足“单机单会话 + 不注入 + 后台/边用电脑”这三个条件**；它必须牺牲其中一个。

---

## 3. 映射到小花仙微端

### 3.1 未知项

小花仙微端与明日方舟 PC 端不一定同构。P0 必须回答：

| # | 问题 | 影响 |
|---|---|---|
| Q1 | 微端读“真实光标位置”还是“窗口消息坐标”？ | 决定纯 PostMsg 是否有效 |
| Q2 | 微端是否接受 `WM_POINTER` 合成触控？ | 决定 AnchoredTouch 是否可用 |
| Q3 | 窗口最小化/被遮挡时是否继续渲染？ | 决定 PrintWindow/WGC 能否后台截图 |
| Q4 | 是否为独立顶层窗口？ | 决定窗口绑定与子窗口处理 |
| Q5 | 是否以管理员权限运行？ | 决定本项目是否必须提权 |
| Q6 | 客户区是否 16:9、UI 缩放是否可固定？ | 决定坐标与模板校准 |

### 3.2 P0 实验设计

> 以下实验只用于可行性判断，不进入生产代码；其中 B/C/E 属于注入测试，需用户明确同意后才做。

| 实验 | 操作 | 判定 |
|---|---|---|
| A. Seize 基线 | 前台用 Seize 点击一个无害按钮（如开关菜单） | 确认坐标/截图/UI 正常 |
| B. 纯 PostMsg | 后台向窗口投递 `WM_LBUTTONDOWN/UP`，不移动光标、不移动窗口 | 有反应 = 读消息坐标；无反应 = 可能读真实光标 |
| C. PostMsg-WindowPos | 后台把窗口移到光标下，再投递消息，随后恢复 | 有反应 = MAA 的推荐模式可用 |
| D. 后台截图 | 最小化/被遮挡时，分别用 PrintWindow/WGC 连续抓 10 帧 | 画面是否更新、是否黑屏/旧帧 |
| E. AnchoredTouch | 后台注入合成触控点 | 微端是否接受 `WM_POINTER` |
| F. 权限 | 游戏以管理员运行时，本项目不提权能否输入 | 是否必须加管理员清单 |

### 3.3 结果决策矩阵

| P0 结果 | 严格红线（只用 Seize） | 放宽红线（允许 MAA 式注入） |
|---|---|---|
| 只有 Seize 有效 | PC 微端只能前台独占 | 无更好选择，仍需前台 |
| PostMsg-WindowPos 有效 | 不采用（注入） | 可后台，但窗口会乱飞，需用户接受 |
| AnchoredTouch 有效 | 不采用（合成触控） | 可后台，但可能闪烁，兼容性需实测 |
| 后台截图也不更新 | 只能前台 | 也只能前台 |
| 游戏必须管理员 | 本项目需提权 | 本项目需提权 |

---

## 4. 单机单会话下的三条路线

### 4.1 路线 S：严格红线，只用 Seize

**做法**：PC 微端 + Win32Controller + Seize，前台运行。

**优点**：

- 输入方式与当前项目红线一致；
- 实现简单，不需要消息注入/合成触控；
- 截图可用 PrintWindow/WGC，坐标体系可复用。

**缺点**：

- 运行时用户不能正常使用鼠标；
- 不能最小化/后台；
- 与“降低门槛、随时可用”的目标有冲突；
- 若用户要用电脑，只能安排在空闲时段（例如睡前挂机）。

**适用**：挂机时人离开电脑，或愿意让微端前台独占。

### 4.2 路线 B：放宽红线，参考 MAA 的后台模式

**做法**：允许 `PostMsg-WindowPos` 或 `AnchoredTouch`。

**优点**：

- 可以边用电脑边挂机（MAA 文案：“全后台，不抢鼠标”）；
- 不需要第二台 PC/虚拟机；
- 可直接参考 MAA 的成熟实现与参数。

**缺点**：

- 属于窗口消息/合成触控注入，与本项目“非注入”红线冲突；
- `PostMsg-WindowPos` 会让窗口“乱飞”，用户在动鼠标时体验很差；
- `AnchoredTouch` 需要 Win10 1809+，被遮挡时窗口短暂闪烁，且微端不一定接受 `WM_POINTER`；
- 仍需管理员权限；
- 风控不确定性高于 Seize。

**适用**：用户明确接受“PC 微端使用注入式后台输入”，并愿意承担相应风险。

### 4.3 路线 A：回退 MuMu + ADB

**做法**：继续当前模拟器方案。

**优点**：

- 唯一成熟、可后台、可边用电脑的方案；
- 项目已适配，风险与维护成本最低；
- 不涉及 PC 微端的窗口/输入/权限问题。

**缺点**：

- 资源占用高、安装门槛高；
- 这正是用户想避免的部分。

**适用**：后台/并行使用电脑是硬需求时。

### 4.4 路线对比

| 维度 | S 严格 Seize | B 放宽注入 | A MuMu ADB |
|---|---|---|---|
| 不用第二台 PC/VM | 是 | 是 | 是 |
| 能边用电脑 | 否 | 是（但窗口乱飞/闪烁） | 是 |
| 非注入 | 是 | 否 | 是（ADB 触摸） |
| 输入可靠性 | 高 | 取决于微端 | 高 |
| 截图后台能力 | 需实测 | MAA 用 PrintWindow | 原生后台 |
| 资源/门槛 | 低 | 低 | 高 |
| 风控不确定性 | 中 | 中高 | 中 |
| 项目成熟度 | 待开发 | 待开发 | 已适配 |

---

## 5. 如果选路线 B：实现要点

> 仅当用户明确放宽红线时启用；默认不应开启。

1. **输入模式配置化**：`input_mode = seize | postmsg_windowpos | anchored_touch`，默认 `seize`。
2. **强制截图方式**：`postmsg_windowpos` 只允许 PrintWindow（与 MAA 一致）；`anchored_touch` 可用 PrintWindow/WGC。
3. **窗口位置保存/恢复**：每次点击前保存窗口矩形，移动后恢复；失败要中止，避免窗口留在屏幕外。
4. **窗口移动防护**：限制在原始显示器内，避免“窗口乱飞”到不可见区域；MAA 已有 `is_window_move_allowed` 类似逻辑。
5. **管理员权限**：如果微端以管理员运行，本项目也必须提权；否则消息会被 UIPI 拦截。
6. **固定 UI 缩放/分辨率**：16:9、UI 100%、鼠标指针小，减少识别干扰。
7. **显式风险提示**：配置中标注“注入式后台输入，可能增加风控风险”，并记录日志。
8. **不做默认**：即使实现，也应由用户显式开启，不能默认使用。

---

## 6. 实施计划（补充）

| 阶段 | 目标 | 工作 | 验收 |
|---|---|---|---|
| **P0-A 输入模型** | 确认微端读光标还是读消息 | 实验 A/B/C，记录点击是否生效、窗口/光标是否移动 | 明确输入模型与可用模式 |
| **P0-B 后台截图** | 确认最小化/遮挡时能否截 | PrintWindow/WGC 各 10 帧，检查黑屏/旧帧 | 至少一种方式可后台截图 |
| **P0-C 合成触控（可选）** | 确认 `WM_POINTER` 兼容 | 实验 E | 微端是否响应 |
| **P1 后端** | 支持选定模式 | `Win32Backend` + 配置；默认 Seize | 连接/截图/点击可用 |
| **P2 启动链** | 冷启动到家园 | 微端启动/窗口绑定/登录/更新/公告 | 自动进入家园 |
| **P3 校准** | 坐标稳定 | 16:9、DPI、UI 100%、模板重采样 | 关键按钮命中 |
| **P4 回归** | 全流程 | 逐模块回归 | 一轮完整日常 |
| **P5 发布** | 可交付 | 配置/文档/风险提示 | 默认 ADB，PC 模式显式开启 |

**P0 决策门**：

- 如果只有 Seize 有效，且用户不接受前台独占 → 停止 PC 微端，回到 MuMu。
- 如果用户接受前台独占 → 走路线 S。
- 如果用户接受注入 → 走路线 B，并优先验证 `PostMsg-WindowPos`（MAA 推荐）与 `AnchoredTouch`。

---

## 7. 决策点

| # | 决策 | 选项 | 建议 |
|---|---|---|---|
| D1 | 是否接受 PC 微端前台独占 | 接受 / 不接受 | 若不接受，严格红线内 PC 微端不可行 |
| D2 | 是否放宽“非注入”红线 | 放宽 / 不放宽 | 默认不放宽；放宽则参考 MAA |
| D3 | 若放宽，选哪种 | PostMsg-WindowPos / AnchoredTouch | 先测微端输入模型；两者都需实测 |
| D4 | 是否保留 MuMu | 保留 / 放弃 | 保留；它是唯一成熟的后台方案 |
| D5 | 是否继续 PC 微端项目 | 继续 / 暂停 | 先做 P0-A/B；不通过则暂停 |

---

## 8. 与已有报告的关系

- `PC_CLIENT_FEASIBILITY.md`：原 PC 微端报告，按“Seize 唯一合规”展开，结论是“前台独占，或专用机/虚拟机”。本报告补充了“不用 VM”后的 MAA 实现分析。
- `WEB_CLIENT_FEASIBILITY.md`：网页端报告，同样受 Seize 前台约束；网页端降低安装门槛，但不能后台并行使用电脑。
- 本报告不修改上述两份报告；只补充 MAA 的 PC 实现细节与单机单会话下的路线选择。

---

## 附录 A：证据来源

### MAA

- 中文文案（Seize/PostMsg/AnchoredTouch/截图模式/运行前提）：
  https://github.com/MaaAssistantArknights/MaaAssistantArknights/blob/dev-v2/src/MaaWpfGui/Res/Localizations/zh-cn.xaml
- Win32 默认配置（PrintWindow + PostMsg-WindowPos + SendMessage）：
  https://github.com/MaaAssistantArknights/MaaAssistantArknights/blob/dev-v2/src/MaaWpfGui/Configuration/Single/Settings/ConnectionExtra/Win32Extra.cs
- Win32 输入方式说明与禁用原因：
  https://github.com/MaaAssistantArknights/MaaAssistantArknights/blob/dev-v2/src/MaaWpfGui/Models/EmulatorConnectionExtra/Win32Extra.cs

### MaaFw

- Win32 控制单元：
  https://github.com/MaaXYZ/MaaFramework/tree/v5.16.1/source/MaaWin32ControlUnit
- SeizeInput：
  https://github.com/MaaXYZ/MaaFramework/blob/v5.16.1/source/MaaWin32ControlUnit/Input/SeizeInput.cpp
- MessageInput（WithWindowPos 移动窗口、PrintWindow 约束）：
  https://github.com/MaaXYZ/MaaFramework/blob/v5.16.1/source/MaaWin32ControlUnit/Input/MessageInput.cpp
- AnchoredTouch：
  https://github.com/MaaXYZ/MaaFramework/blob/v5.16.1/source/MaaWin32ControlUnit/Input/AnchoredTouchInput.h

### 本仓库

- `PC_CLIENT_FEASIBILITY.md`
- `WEB_CLIENT_FEASIBILITY.md`
- `ocr_engine/engine/_device.py`
- `core/ports.py`
- `config/schema.py`

## 附录 B：术语

| 术语 | 含义 |
|---|---|
| Seize | 前台 + 光标 + `SendInput`，用户层模拟输入 |
| PostMsg-WindowPos | 把窗口移到真实光标下，再投递窗口消息；MAA 的默认后台模式 |
| AnchoredTouch | 合成触控注入（`WM_POINTER`），不移动光标 |
| UIPI | Windows 用户界面权限隔离；低权限进程不能向高权限窗口发送消息/输入 |
| 前台独占 | 运行时游戏窗口必须前台，用户不能用鼠标做别的事 |

---

## 附录 C · 审阅与修正（2026-12-07，本仓维护者）

本节为独立核对结果，**冲突时以本节为准**。

### C.1 已核实为真

| 结论 | 核实方式 | 结果 |
|---|---|---|
| MAA Win32 默认 = PrintWindow + PostMessageWithWindowPos + SendMessage | 抓取上游 `Win32Extra.cs` | ✅ 字段默认值逐字匹配 |
| PostMsg-WindowPos 强制 PrintWindow | 同上，`OnDeserialized()` | ✅ 代码里显式赋值 |
| 纯 SendMessage/PostMessage 鼠标在 MAA 界面被禁用 | 同上 | ✅ 历史配置会回落 |
| MAA 的“后台”依赖窗口消息/合成触控，不是非注入 | 机制推导 | ✅ 与正文一致 |
| Seize 需前台并抢光标 | 官方 SeizeInput 语义 | ✅ |

### C.2 需要修正

1. **【2026-12-07 二次核对，推翻本条初稿】`AnchoredTouch` 在 MaaFw 5.16.1 中可用。**
   初稿只查了本地 5.12.3 绑定，误判为“MaaFw 没有”。二次核对结果：
   - `maa/define.py`（v5.16.1）枚举完整包含 `Interception = 1 << 9`、**`AnchoredTouch = 1 << 10`**；
   - 原生实现存在且完整：`source/MaaWin32ControlUnit/Input/AnchoredTouchInput.cpp`（约 48KB）与
     `AnchoredTouchInput.h`（约 8.7KB）；
   - `Win32ControlUnitMgr::make_input()` 有 `case MaaWin32InputMethod_AnchoredTouch:
     return std::make_shared<AnchoredTouchInput>(hwnd_);`。

   边界：**本地 venv 5.12.3 没有该枚举**（`hasattr(...,'AnchoredTouch') == False`），必须升级到 5.16.1
   才可用。`requirements.txt` 已为 `>=5.12.3,<6`，CI 装 5.16.1 有；本地需 `pip install -U maafw==5.16.1`。

   实现要点（据其头文件注释）：`CreateSyntheticPointerDevice` + `InjectSyntheticPointerInput` 注入
   `WM_POINTER`；用一个屏幕角落的微型锚点窗口吃掉「主指针」，操作点作为第二接触点注入，
   因此**不移动系统光标、不改变前台**；但为保证命中，会在按下前把目标窗口提到 topmost 并降到
   最低不透明度，序列结束后还原（**目标窗口可见地闪一下**），且借用期间会截走矩形内的鼠标点击。
   另需 Win10 1809+ 与合成指针 API 支持。
2. **因此“路线 B 只剩 PostMsg-WindowPos”也不成立**：路线 B 有两条可选通道——
   `PostMessageWithWindowPos`（窗口乱飞）与 `AnchoredTouch`（窗口闪一下、不抢光标不抢前台）。
3. **P0 实验 E（AnchoredTouch）应保留**，但前置条件是本地升级 5.16.1；实验内容为“微端是否接受
   `WM_POINTER` + 是否触发窗口闪烁问题”。
4. **Q2「微端是否接受 WM_POINTER」是有效问题**，不是无效项；它直接决定 AnchoredTouch 是否可用。
5. **P0-B 的“后台截图”要区分窗口状态。**
   `FramePool` 不可最小化、可被遮挡；`PrintWindow` 可伪最小化。官方枚举注释已写明，P0 应按“最小化 / 被遮挡 / 前台”三态分别记录，而不是笼统说“后台”。
6. **需补一条 P0 前置：微端是否以管理员运行。**
   官方枚举注释中 `SendMessage/PostMessage/AnchoredTouch` 的 Admin 列均为 **Maybe**，`Seize` 为 No。
   若微端提权而本项目不提权，UIPI 可能拦掉消息/合成指针输入；应作为 P0-F 必测。
7. **许可证边界**：MaaFw 为 **LGPL-3.0**（可动态链接使用）；MAA 上游仓库为 **AGPL-3.0**。
   本项目只需依赖 MaaFw，**不要从 MAA 仓库复制 AnchoredTouch 代码**，否则会把 AGPL 传染进 MIT 项目。

### C.4 用户决策：坚持无注入（2026-12-07）

用户明确：**不采用 MaaFw 的任何模拟注入，坚持无注入方案。**

因此以下输入方式全部排除：

- `SendMessage` / `PostMessage` 及其 `WithCursorPos` / `WithWindowPos` 变体（窗口消息注入）；
- `AnchoredTouch`（合成指针 `WM_POINTER` 注入，即使不抢光标也不用）；
- `Interception`（内核驱动注入）；
- `LegacyEvent`（过时事件注入）。

**唯一保留：`Seize`**（`SetCursorPos` + `SendInput`，操作系统用户层真实输入）。

由此产生的硬结论（不随实现优化而改变）：

1. **PC 微端与网页端都必须前台运行、占用光标**；不能用电脑做别的事，也不能最小化。
2. 路线 B（后台注入）整体关闭，包括此前讨论的 `PostMsg-WindowPos` 与 `AnchoredTouch`。
3. 若既要求“无注入”又要求“边用电脑边挂机”，**只有 MuMu + ADB 满足**；PC/网页端均不成立。
4. 截图不属于注入，可用 `FramePool` / `PrintWindow`；但截图能否后台取到新帧仍需 P0 实测。
5. 因为不再需要 `AnchoredTouch`，**无需为输入能力升级到 5.16.1**；升级到 5.16.1 仅作为截图稳定性改进的可选项。

### C.3 结论（修正后）

- 严格路线（只用 Seize）：仍只有前台独占，结论不变。
- 放宽路线：有 `PostMsg-WindowPos` 与 `AnchoredTouch` 两条，后者不抢光标/前台，代价是窗口闪烁与被遮挡时需提窗口 —— **比初稿判断的选项更多**。
- 若“不接受前台独占 + 不接受任何注入”，PC 微端仍不成立；但若可接受“合成触控（非内核驱动、非消息注入）”，AnchoredTouch 是最接近“后台可用”的折中。
- 建议维持：默认 ADB；PC 微端作为实验性路线，P0 先回答“输入模型 + 权限 + 三态截图 + AnchoredTouch 闪烁影响”。
