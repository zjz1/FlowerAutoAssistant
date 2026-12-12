# PC 微端 / 网页端适配：最终评估报告

> 日期：2026-12-07
> 状态：**最终结论：暂不开发**（技术预案归档，不进入主体）
> 范围：小花仙 PC 微端、网页端（Unity WebGL）
> 依据：`PC_CLIENT_FEASIBILITY.md`、`PC_CLIENT_MAA_SUPPLEMENT.md`、`WEB_CLIENT_FEASIBILITY.md`、`PC_CLIENT_PLAN.md`
> 主体影响：**无生产代码改动**；ADB / MuMu 保持默认方案

---

## 0. 结论摘要

1. **决定：PC 微端与网页端适配暂不开发。** 相关预研、补充分析与执行方案全部归档到
   `experiments/pc_client/`，不合并进主体，不进入发行包。
2. **原因不是“技术上完全不可行”**，而是三件事叠加：
   - 项目坚持“无注入”后，PC/网页端**只能前台运行并占用光标**，失去相对 MuMu+ADB 的核心优势；
   - 两条路线的关键未知（P0）都未验证，贸然开发会把风险带进当前稳定的 ADB 主线；
   - 需要新增设备后端、启动链、输入、坐标校准与双后端维护，成本显著高于当前收益。
3. **网页端入口已证实存在**：`hua.61.com` 首页内嵌 `https://webgl-hua.61.com/`，是 **Unity WebGL**，
   不是 Flash；但这只解决“能打开”，没有解决“能后台、能长期稳定挂机”。
4. **MaaFw 是开源库，LGPL-3.0**；本项目 MIT 可继续使用，按动态依赖 + onedir 分发即可，**不需要协议变更**。
5. **当前唯一成熟、可后台、可边用电脑的方案仍是 MuMu + ADB**；本次结论是“保留现状、暂不扩展”。

---

## 1. 决策与边界

### 1.1 最终决策

- **暂不开发** PC 微端与网页端。
- 不新增 `Win32Backend`、`BrowserLauncher`、设备模式配置、启动链改造。
- 不修改 `flows/`、`ocr_engine/`、`config/`、`webui/`、`daily.json` 等主体内容。
- 实验区文档保留，作为未来重启的技术预案；`probe/`、`evidence/` 为空（P0 未执行）。

### 1.2 决策日期与来源

- 2026-12-07：用户明确“微端适配和网页端适配的相关分析到此结束，评估后考虑为暂不开发”。
- 依据为三份预研/补充报告 + 本机与在线核实；所有“已核实”项见第 3 节，未验证项见第 8 节。

---

## 2. 三条路线对比

| 维度 | MuMu + ADB（现状） | PC 微端 + Win32 | 网页端 + Win32 |
|---|---|---|---|
| 安装门槛 | 高（模拟器） | 中（微端） | 低（浏览器） |
| 资源占用 | 高 | 中 | 中低（Unity WebGL 可能 0.5~1GB） |
| 截图 | ADB 原生 | FramePool / PrintWindow | FramePool / PrintWindow |
| 输入 | ADB 触摸（平台接口） | Seize（前台） | Seize（前台） |
| 能否后台/边用电脑 | **是** | 否（Seize 红线） | 否（Seize 红线） |
| 登录/验证码 | 游戏内登录 | 游戏内登录 | 网页登录 + 可能验证码 |
| 成熟度 | **高（已适配）** | 低（未开发） | 低（未开发） |
| 风控不确定性 | 中 | 中高 | 中高 |
| 本次结论 | **保留，继续使用** | **暂不开发** | **暂不开发** |

---

## 3. 已核实事实（A 级）

| 事实 | 证据 |
|---|---|
| 本机 MaaFw 5.12.3；CI 使用 5.16.1 | `importlib.metadata.version('maafw')`；CI 日志 `maafw-5.16.1-py3-none-win_amd64.whl` |
| `Win32Controller` 可用 | `maa.controller.Win32Controller(hWnd, screencap, mouse, keyboard)` |
| 窗口枚举可用 | `Toolkit.find_desktop_windows()` → `DesktopWindow(hwnd, class_name, window_name)` |
| `AnchoredTouch` 仅 5.16.1 有 | 5.16.1 `define.py`：`AnchoredTouch = 1 << 10`；本地 5.12.3 无该枚举 |
| 截图/输入枚举 | GDI=1 / FramePool=2 / PrintWindow=16 / ScreenDC=32 / Background=18；Seize=1 / PostMessage=4 / AnchoredTouch=1<<10 |
| 网页端入口 | `hua.61.com` 首页含 `container-webgl`，iframe 指向 `https://webgl-hua.61.com/` |
| 网页端技术栈 | Unity WebGL：`unity-canvas`、`createUnityInstance`、`.loader.js/.framework.js/.wasm`；登录 SDK `opensdk.61.com` |
| 老页游是 Flash | `hua.61.com/play.shtml` 仍引导安装 Flash 中心；`flash.html` 为旧入口 |
| MAA Win32 默认 | `PrintWindow + PostMessageWithWindowPos + SendMessage`（上游 `Win32Extra.cs`） |
| MAA 许可证 | AGPL-3.0；MaaFw 许可证为 LGPL-3.0 |
| 本项目许可证 | MIT（见 `LICENSE`） |
| 当前依赖约束 | `requirements.txt`: `maafw>=5.12.3,<6` |

### 3.1 已纠正的早期误判

- 初稿曾判断“MaaFw 没有 AnchoredTouch”。二次核对后确认：**5.16.1 有，5.12.3 没有**；错误来自只查了本地旧版本。
  该更正已写入 `PC_CLIENT_MAA_SUPPLEMENT.md` 附录 C 与 `WEB_CLIENT_FEASIBILITY.md` 附录 C。

---

## 4. 为什么暂不开发

### 4.1 无注入红线的硬约束

- 项目当前可接受的真实输入只有 **Seize**（`SetCursorPos` + `SendInput`）。
- Seize 要求目标窗口前台并占用光标，因此 PC/网页端**不能后台挂机、不能边用电脑**。
- `PostMessage` / `AnchoredTouch` / CDP / Interception 均属注入或协议级自动化，按用户决定排除。
- ADB 是 Android 平台调试接口（L2），与宿主窗口注入（L3）不同；项目一直依赖它，本次保留为现状例外。
- 结论：在没有专用机/虚拟机的前提下，PC/网页端无法提供比 MuMu+ADB 更好的“挂机”体验。

### 4.2 网页端的关键未知

- Unity WebGL 在窗口失焦/被遮挡/最小化时可能停帧（`requestAnimationFrame` 节流），启动参数只能缓解。
- 页面登录 SDK（`opensdk.61.com`）可能弹验证码；无人值守场景下无法自动完成。
- 桌面 Chrome 对无触摸设备的页面通常不开 touch events；AnchoredTouch 即使注入，也可能被降级/忽略。
- 网页端 UI 与模拟器端是否一致仍是 B 级前提，未做 P0。
- 结论：入口已证实，但“能否稳定挂机”完全未证实。

### 4.3 微端的关键未知

- 微端窗口类名未知（`UnityWndClass` / `Chrome_WidgetWin_1` / 其他），直接决定输入与截图路径。
- 启动/更新/登录/公告链未实测；DPI、客户区比例、中文输入未实测。
- 管理员权限与 UIPI 未实测；若微端提权，低权限输入可能被拦截。
- 结论：技术上“有条件可行”，但 P0 未执行，不能作为开发依据。

### 4.4 成本与收益

- 需要新增：`ControllerBackend`、Win32 实现、窗口选择、启动器、输入原语、坐标相对化、配置/schema/诊断/WPF/CLI、双后端回归。
- 收益：降低安装门槛（网页端）或减少模拟器占用（微端），但**不能后台**，与当前主场景不匹配。
- 风险：双后端维护、PC 特有的窗口/DPI/权限差异、风控不确定性；可能拖慢并影响 ADB 主线。
- 结论：当前阶段收益不足以覆盖成本与风险，**暂不开发**。

---

## 5. “暂不开发”的具体含义

- 不写 PC/网页端生产代码；不创建 `feature/pc-win32` 主分支合并。
- 不改 `requirements.txt` 之外的运行依赖；`maafw>=5.12.3,<6` 继续保留（防止漂到 6.x）。
- 实验区文档保留；`PC_CLIENT_PLAN.md` 作为未来重启的 P0-P5 预案。
- 主体继续使用 MuMu + ADB；日常编排、修复、发布节奏不变。
- 若未来重启，先按第 8 节补 P0，再决定是否进入 P1。

---

## 6. 重新开启的条件

满足以下任一“环境变化”或“证据通过”，才建议重启评估：

### 6.1 环境变化

1. MuMu/ADB 不可用、被封、或用户明确不想再用模拟器。
2. 用户接受 PC/网页端“运行时前台、占用光标”（例如睡前挂机、专用机、虚拟机）。
3. 用户愿意放宽红线到 L2（CDP/ADB 同级）或 L3（PostMessage/AnchoredTouch），并接受相应风险。
4. 有第二台 PC、虚拟机或远程会话可用，能提供独立前台/光标。

### 6.2 证据通过（P0）

- 网页端：Unity WebGL 在窗口被遮挡/最小化时仍持续渲染；Seize 点击命中；登录验证码可人工完成且会话可持久；三屏 OCR 与模拟器端一致。
- 微端：独立顶层窗口；FramePool/PrintWindow 至少一种稳定非黑；Seize 命中；启动/更新/登录链可自动通过；DPI 100/125/150 坐标一致；中文输入可用。
- 任一核心项不通过，则继续维持“暂不开发”。

---

## 7. 归档清单

```text
experiments/pc_client/
├── README.md                      实验区说明（已更新为“暂不开发”）
├── FINAL_REPORT.md                本报告（最终结论）
├── PC_CLIENT_FEASIBILITY.md       PC 微端预研（原始报告）
├── PC_CLIENT_MAA_SUPPLEMENT.md    MAA 输入模式补充 + 审阅修正
├── WEB_CLIENT_FEASIBILITY.md      网页端预研 + 审阅修正
├── PC_CLIENT_PLAN.md              P0-P5 执行方案（技术预案，未执行）
├── probe/                         P0 探测脚本（空）
└── evidence/                      P0 证据（空）
```

- 相关主体文档：`THIRD_PARTY_NOTICES.md` 已补「许可证边界」；`PROGRESS.md` 记录本次结论。
- 未提交内容以工作区状态为准；本报告不改变任何运行代码。

---

## 8. 未验证清单（未来重启从这里开始）

| # | 问题 | 判定标准 |
|---|---|---|
| Q1 | 截图是否黑屏 | 6 种方式各 10 帧，≥95% 非黑、尺寸稳定 |
| Q2 | Seize 点击是否命中 | 无害点击偏差 ≤20px，窗口可前台 |
| Q3 | 客户区是否 16:9 | 比例正确或可裁剪/补黑边 |
| Q4 | DPI 100/125/150 是否一致 | 同一按钮偏差 ≤20px |
| Q5 | 登录/更新/进入游戏链是否一致 | OCR 能读到关键文案，流程可复现 |
| Q6 | 中文输入是否生效 | `post_input_text` 后 OCR 可读回 |
| Q7 | 是否独立顶层窗口 | `find_desktop_windows` 可稳定绑定 |
| W1 | Unity 失焦/遮挡/最小化是否停帧 | 连续 10 帧画面是否更新 |
| W2 | 网页登录验证码是否可人工完成 | 首次登录可完成，会话可保持 |
| W3 | 网页三屏 UI 是否与模拟器一致 | OCR 文字块/按钮位置可比对 |
| P1 | 微端是否管理员运行 | 低权限输入是否被 UIPI 拦截 |
| P2 | 微端窗口类名 | `UnityWndClass` / `Chrome_WidgetWin_1` / 其他 |

---

## 9. 风险与合规备注

- **不承诺不封号**：PC/网页端风控策略未知；即使只用 Seize，也不能保证账号/IP 安全。
- **许可证**：本项目 MIT；MaaFw LGPL-3.0（动态依赖、可替换、onedir 分发）；MAA AGPL-3.0，未复制源码。
- **打包**：发行包禁止 onefile 或把 MaaFw DLL 合并进 exe；当前 `tools/faa_webui.spec` 为 onedir，符合 LGPL。
- **数据**：不读内存、不抓包、不逆向协议；实验区不收集账号/路径等敏感信息。

---

## 10. 决策记录

| 日期 | 决策 | 说明 |
|---|---|---|
| 2026-12-06 | PC 微端进入实验区，先 P0 | 用户要求实验性开发，建立 `experiments/pc_client/` |
| 2026-12-07 | 收紧 `maafw` 至 `>=5.12.3,<6` | 防止 CI/新环境漂到 6.x |
| 2026-12-07 | 网页端入口确认为 Unity WebGL | `webgl-hua.61.com`，非 Flash |
| 2026-12-07 | 坚持无注入，排除 AnchoredTouch/CDP 等 | 只保留 Seize；ADB 作为现状例外 |
| **2026-12-07** | **PC 微端 / 网页端暂不开发** | 本报告；保留技术预案，主体继续 MuMu+ADB |

---

**最终结论：PC 微端与网页端适配暂不开发。相关分析、证据与预案归档于 `experiments/pc_client/`，待环境或红线变化后再评估。**
