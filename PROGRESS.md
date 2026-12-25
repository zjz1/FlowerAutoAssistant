# FlowerAutoAssistant (FAA) 项目进度与任务

> **用法（重要）**：这是项目的"活文档"。**每次运行/开始新任务前，先读本文件**了解当前状态与未完成任务；每次里程碑完成后更新它并勾选任务。保持本文件为当前真实进度的唯一权威来源。

***

> ## ✅ 开发流程约束（重要，自"从好友采粉"功能开发开始生效）
>
> **所有未经用户确认的新开发内容，一律暂存于临时工作区（如项目下新建 `workbench/` 或 `dev_work/` 目录），不直接更改主体项目（`flows/`、`webui/`、`webui.py`、`ocr_engine.py`、`daily.json` 等）。** 这样可避免新内容开发造成功能顺序混乱；只有用户确认了该新功能/逻辑后，才将其合并进主体项目（含对应 flow、开关、WebUI 子面板）。
>
> **开发工具沉淀规则**：开发过程中创建的新临时脚本，**尝试提取其可通用部分做成通用脚本**，存放在项目中专门的**开发工具部分**（`dev_tools/`，按类别分目录）。之后有需求时**先检索开发工具内是否已有相似功能脚本**再复用，而不是重复新建一次性临时脚本，以减少重复开销。

***

## 1. 项目目标

为页游《小花仙》实现一键挂机（收获/种植/浇水等）。长期对标 MAA 质量，但**技术路线已切换**（见下）。

### 📌 技术路线（2026-08-22 确定，已弃用 MAA 模板匹配路线）

**改为 "OCR 文字定位 + 相对坐标" 数据驱动方案**，与 MAA 模板匹配区分：

- **核心思想**：每次运行时用 OCR 识别界面文字 → 定位文字中心坐标 → 归一化为**相对坐标**（×屏宽高 / 屏高）。**相对位置不受屏幕尺寸变化影响**。定点时 `相对 × 当前屏尺寸` → 点击。

- **三通道回退**：`click_text()` 依次尝试 **① OCR 文字定位 → ② 颜色特征定位（无文字图形按钮）→ ③ 坐标锚点（click\_log 知识库）**。

- **知识库自积累**：每次点击成功后自动把「按钮名 → 相对坐标/绝对坐标 → 界面/场景 → 类别」写入 `data/click_log.json`（version2 按场景两层嵌套，同场景同名按钮只保留最新，跨场景互不覆盖）

### 技术栈

- Python 3.11+ / **MaaFw（新版 maa Python 接口，spawn+tasker）** / OpenCV / RapidOCR / MuMu 模拟器 12

- 当前模拟器：`127.0.0.1:16384`

- 画面坐标系：**1280×720 横屏**；截图 `shape=(720,1280,3)`；点击 `x∈[0,1280), y∈[0,720)`；相对坐标归一化 0\~1

***

## 2. 当前进度（AS OF 2026-08-22）

> ⚠ **本节为 2026-08 的早期历史留档，不代表当前状态**。最新进度请看**文件末尾的里程碑条目**
> （按日期倒序追加；里程碑编号最新的在末尾）；接手前的当前状态摘要见 `docs/PROJECT_GUIDE.md` §4。
> 当前基线（2026-12-14）：HEAD `056e699`、最近里程碑 118（工作区整理与文档同步）、Python 离线单测 465 通过、步骤类型 51 种。

### ✅ 已完成

1. **连接与截图链路**：Tasker 连接 `127.0.0.1:16384` 成功，截图 1280×720 成功。

2. **OCR 单例**（[ocr\_ui.py](ocr_ui.py)）：RapidOCR 引擎**进程内只初始化一次**（单例复用），避免每次调用重复加载模型/触发权限。

3. **核心引擎**（[ocr\_engine.py](ocr_engine.py)）：连接/截图/`ocr_image`/`find_text`/`locate`/`locate_color`/`click_abs`/`click_rel`/`click_text`(三通道回退)/`collect_ui`/流程执行(`--flow`)。

4. **三通道识别全部验证成功**：

   - OCR 定位并点击「家园」「一键种植」（种植箱→一键种植两按钮已靠坐标锚点正确区分）

   - **关闭按钮**（右上角粉色四瓣花形，**无文字**）→ 用**颜色特征**（HSV 粉色过滤 + 连通区域）定位点击成功，界面从种植面板返回家园 ✅

   - 坐标锚点回退：OCR 漏识别"一键种植"的"一"时，靠 click\_log 相对坐标仍稳定点击 ✅

5. **知识库自动采集**：`collect_ui()` 一键采集当前界面所有文字块（相对坐标）写入 `data/click_log.json`（当前含种植界面 50+ 按钮）。

6. **界面采集进度**：已进入家园、种植操作界面，识别到核心作业按钮（见第 3 节）。

7. **主循环** **`main.py`** **已构建并端到端验证成功**：

   - 连接 → 执行流程 → 多轮循环（`--loop 0`=无限）→ Ctrl+C 中断 → 断线自动重连

   - 每日挂机单轮实测跑通：**进家园→一键种植→浇水→施肥→收花→关闭**，退出码 0

   - 三通道识别（OCR/颜色/坐标锚点）在实机全部生效，点击日志自动积累

8. **✅ 模块化编排（六大模块）构建并端到端跑通**（AS OF 2026-08-22）：

   - `daily.json` 按序调度：启动 → 签到 → 种植 → 社交 → 挂机 → 领取奖励；核心模块 `on_fail=stop_round`，可选模块 `on_fail=skip`。

   - `ocr_engine.run_daily()/run_module()` 已实现编排；`main.py` 检测到 `modules` 键自动走编排（`main.py:84`）。

   - 单轮实机运行：**6/6 模块完成、退出码 0**，容错链路（顺序执行/失败终止/失败跳过）验证有效。

   - 新采集坐标：社交(0.331,0.949)、在线礼包(0.821,0.217)、家园快捷条「种植箱一键种植」(0.784,0.950)、「快捷操作」(0.692,0.950)。

9. **✅ 关闭按钮-特殊逻辑注册表**（AS OF 2026-08-22）：

   - 新增 `data/close_buttons.json`，以"关闭按钮-特殊逻辑"方式注册两种已知关闭按钮：

     - `anchor_color`：「提示」锚点右侧按颜色找关闭（弹窗式）

     - `corner`：整体画面右上角按颜色找关闭（种植面板式，region\_rel 相对区域）

   - `find_close_button()` 遍历注册表返回首个命中的关闭按钮；`close_dialog()` 改为调用它（`--flow`/`loop` 步骤 `close_dialog` 自动生效）。

   - CLI 扩展：`--close-test`（仅定位打印不点击）、`--add-close <名称> <corner|anchor_color>`（后续新增关闭按钮用）。

   - 实测：`--close-test` 当前画面右上角逻辑命中候选 (1265,107) rel(0.988,0.149)，是否真实关闭按钮需种植面板内肉眼复核。

10. **✅ 体力任务模块首链跑通**（AS OF 2026-08-22）：

- `--flow 体力任务 --loop 1` 实测（用 `-u` 无缓冲）：6 次 `close_dialog` 未命中弹窗（无「提示」，符合预期）；`if_text 闪耀变身 → HIT`，OCR 定位 (134,450) rel(0.1047,0.625) 并点击成功，流程退出码 0。

- 注意：进程无输出多为 Python 输出缓冲所致，命令需加 `-u`。

1. **✅ 新增步骤类型** **`if_fraction`** **+ 体力任务逻辑4**（AS OF 2026-08-22）：

- 引擎新增 `parse_fraction_at()`（OCR 找距 `region_rel` 最近的 `a/b` 数字块）/ `eval_fraction()`（用变量 a=分子、b=分母 求值 condition，如 `a<b`、`a>=20`），`run_step` 支持 `if_fraction` 分支。

- `flow_energy.json` 逻辑4：①顶栏 `(0.598,0.038)` 读到 `a/b`，`a<b` 才继续；②顶栏 `(0.860,0.038)` 读到 `c/d`，`c>=20` 才继续；③两项都满足则点「光偶像」(fallback\_rel \[0.0508,0.5417])。

- 实测：当前闪耀变身页 `(0.598,0.038)=342/600`→`a<b` TRUE、`(0.860,0.038)=100/100`→`a>=20` TRUE。

1. **✅ OCR 扫描开发工具** **`--ocr-screen`** **+ 区域文本判断 + 体力任务逻辑5**（AS OF 2026-08-22）：

- 新增 CLI `--ocr-screen`：连接→截图→一次OCR→打印当前画面**所有字符及相对坐标**（不写入知识库），替代临时脚本，供开发采集坐标用。

- `find_text()`/`locate()`/`if_text` 支持 `region_rel=[x1,y1,x2,y2]`：只在指定区域做文本判断（避免全局同名误命中）。

- `flow_energy.json` 逻辑5：①区域 `(0.05,0.86,0.18,0.94)` 含「成为最闪耀明星」则点 (0.817,0.893)「速通」；②点「确定」；③\*\*`wait_text` 等「确认/确定」出现后再点\*\*。

- ✅ 坐标已校准（实测 速通→确定→结算）：第②个「确定」=速通弹窗 `[0.497,0.644]`；第③个＝结算页「确认」`[0.638,0.858]`（OCR 文本是「确认」非「确定」，故 text 用 \["确认","确定"]）。点结算「确认」后回到星光偶像选择界面。

- ✅ 时序已修复：点「速通」弹窗确定后挑战进行数秒，第③部已用 `wait_text`（timeout 25s）等「确认」出现再点，避免在挑战界面过早误点。

1. **✅ 新增步骤类型** **`loop_fraction`：体力任务按需循环**（AS OF 2026-08-22）：

- 引擎新增 `_calc_int()`（受信公式安全求值，支持 a/b/ceil()/floor() 四则）与 `run_loop_fraction()`（读多个分数区域→各按公式算整数→取 min/max→夹到 max\_loop→重复执行 do）。

- `flow_energy.json` 重构：顶栏 `(0.598,0.038)` 算 `n=ceil((b-a)/57)`、`(0.860,0.038)` 算 `m=floor(a/20)`，`combine=min` 得循环次数，重复 do= \[点光偶像→若区域有「成为最闪耀明星」则点速通→点确定→等结算确认→点确认]。均<=0 则不循环（天然充当条件闸门）。

- 公式实测：`ceil((600-399)/57)=4`、`floor(52/20)=2`；现场画面 `342/600→n=5`、`62/100→m=3`、`min=3`。

1. **✅ 锚点偏移定位法 + 登录界面「切换账号」按钮知识库**（AS OF 2026-08-22）：

- **背景**：小花仙登录界面为**固定尺寸**（不随设备分辨率缩放），整体画面相对坐标(0\~1)在启动就绪/登录功能中**失效**；改用「锚点 + 像素偏移」法，偏移恒定不随分辨率变化。

- 引擎新增 [`locate_anchor_offset()`](ocr_engine.py)：按 `text_contains`（子串，如账号 `abc****de` 中的 `****`）或 `text`（关键字）找锚点块 → 锚点中心 + 像素偏移 → 目标点，支持多锚点依次回退。

- `click_text()` 回退链升级为四通道：**OCR → 锚点偏移 → 颜色特征 → 坐标缓存**（知识库条目含 `anchor` 字段即走锚点通道）。

- `_log_click()` 改为合并式写入：保留旧条目人工标注的 `anchor/color/scene/note` 扩展字段，不被自动日志覆盖。

- 「切换账号」按钮（灰色向下折角，无文字）已写入 `data/click_log.json`，三种方法实测均命中 (991,287)：

  1. 主锚点=账号文本 `****` + 偏移 (+351,+1)
  2. 次锚点=「登录」按钮 + 偏移 (+237,-107)
  3. 颜色特征：账号右侧 dy±20 / dx 150~~380 区域内浅灰块（HSV V 205~~245, S≤30, 面积 60\~100；收窄后唯一命中，排除干扰块 area 125/475）

- CLI 新增开发工具 `--ocr-anchor <锚点> [--exact]`：以指定文字为锚点打印各文字块像素偏移（固定尺寸界面采集用）。

- 登录界面其它锚点偏移（锚点=登录按钮）：切换(+475,-282)、公告(+474,-212)、登录其他账号(-1,+85)、账号文本(-114,-108)。

- **✅「切换账号」模块实机跑通**：`flow_switch.json`（可选模块，`daily.json` 已插到「启动就绪」之前，on\_fail=skip）→ ①`click_text("切换账号")` 锚点通道点折角图标展开列表(实机 992,287) ②新增步骤 `click_account_tail` 按账号文本尾部数字点目标账号(实机命中 195\*\*\*\*89 at 652,361)。目标账号用尾部数字识别（如 89），region\_rel 限定账号列表区避免误点底部数字。引擎新增 [click\_account\_tail()](ocr_engine.py)：OCR 在 region 内找 `****` 账号块且尾部==tail → 点击中心。（注：点击账号后回到目标账号登录页，由「启动就绪」后续点「登录」进游戏。）目标账号尾部已改为**可配置项**：`data/config.json` 的 `target_tail` 字段（默认 89），flow 步骤 `tail` 用 `${target_tail}` 占位符引用；引擎新增 `_load_config()`/`resolve()` 支持 `data/config.json` 加载与 `${key}` 占位符解析（仅替换 config 中非 `_` 开头字段）；CLI 可用 `--tail <数字>` 临时覆盖（`ocr_engine.py --flow 切换账号 --tail 61` / `main.py --tail 61`）。**切换账号已做成可选功能（UI 开关）**：`data/config.json` 增加 `enable_switch`（默认 false）；`run_daily` 在模块循环中，id=='switch' 且未启用时直接 skip；引擎新增 `_save_config()`/`update_config(**kw)` 持久化；Web UI「运行流程」面板新增「可选功能」区（勾选切换账号 + 目标尾部输入 + 保存），新增 API `GET /api/config` / `POST /api/set_config`。

1. **✅ 本地 Web UI（自测/使用模式）**（AS OF 2026-08-22）：

- [`webui.py`](webui.py)：标准库 `http.server` 实现，无第三方依赖；`python webui.py [--port 8765]` 启动，浏览器开 `http://127.0.0.1:8765/`。

- [`webui.html`](webui.html)：内嵌单页前端，功能齐全：

  - **实时画面 + OCR 标注**：每 1.5s 自动刷新，粉色框标出 OCR 文字块并显示相对坐标；点击画面任意位置即对模拟器发点击（转相对坐标）。

  - **连接 / 返回键 / 模式切换**：ADB「连接」、送「返回键」；「使用」/「测试」模式（测试周期切 `debug_click` 存点击截图到 `data/click_debug`）。

  - **运行流程**：下拉选 8 个 flow（含「每日挂机编排」）+ 一键运行，后台线程执行，日志经环形缓冲实时增量滚动（`/api/log?after=`）。

  - **流程/知识库浏览**：下方面板展示 `flows/*.json` 与 `data/click_log.json` / `data/close_buttons.json`（知识库按**场景树形分组**展示，可折叠，带类别标签）。

- API 一览：`/api/status` `/api/flows` `/api/kb` `/api/connect` `/api/set_mode` `/api/screen` `/api/click` `/api/back` `/api/run` `/api/log`。

- 已修复：[webui.html](webui.html) `refreshStatus()` 里未定义的 `rank()` 改为 `!!s.connected`（原先会抛 ReferenceError 致连接徽标刷新崩溃）。

1. **✅ Web UI 重构：使用 / 测试双界面（MAA 风格）**（AS OF 2026-08-22）：

- **拆分为两个界面，右上角「切换界面」按钮互切**：

  - **使用界面**（新，仿 MAA 主界面）：左栏「每日挂机任务」勾选列表（全选/清空/反选）+「完成后」下拉 +「开始一轮」大按钮；右栏「账号切换」（启用开关 + 目标账号下拉 + 立即切换）、“连接设置”（连接配置/ADB/地址/连接状态按钮）。**去除任何「必选」标记**——任务全部可由用户勾选决定是否执行。

  - **测试界面**（原单页能力全部保留）：实时画面 + OCR 标注、点击、运行流程、可选功能、运行日志、流程/知识库浏览。

- 前端 [webui.html](webui.html)：两视图容器 `#use-view` / `#test-view` 用 `.hidden` 切换，右上角 `#view-toggle` 切换按钮；共用同一条 `/api/log` 日志流。

- 后端 [webui.py](webui.py) 新增接口：

  - `GET /api/daily`：读 `flows/daily.json` 返回模块列表（id→中文名映射）+ config/enable\_switch/target\_tail。

  - `POST /api/run_daily`：接收勾选模块 id 列表，从 daily.json 过滤构造编排后跑，「开始一轮」使用；会**去掉必选标记**（统一 `on_fail=skip`）、空选择返回 400。

- 实机验证：页面 200、`/api/daily` 返回正确中文映射、`/api/run_daily` 空选择返回 400「未勾选任何任务」。

- **注意：端口 8765 曾被未关闭的旧 webui 进程（系统 Python313）占用**，导致新接口返回旧逻辑；用 `Stop-Process` 清掉旧进程、以 `.venv` 重启后一切正常。启动脚本 [start\_webui.bat](start_webui.bat) 仍适用（会优先用 `.venv`）。

1. **✅ 启动脚本增强 + UI 关闭服务按钮**（AS OF 2026-08-22）：

- [start\_webui.bat](start_webui.bat)：双击即用，启动后约 2 秒**自动打开浏览器**（内嵌 PowerShell `Start-Process`）；支持 `start_webui.bat [port] [--address xxx] [--adb xxx]`，沿用 `.venv` 优先；进程退出后自动关窗（`timeout 3s`）。

- 后端 [webui.py](webui.py) 新增 `POST /api/shutdown`：记录日志后用独立线程调用 `srv.shutdown()`+`server_close()`，优雅退出并释放端口（`main()` 里把 server 实例存入模块级 `_SERVER`）。

- 前端 [webui.html](webui.html)：header 右上角新增红色「⏻ 关闭服务」按钮（确认弹窗 → 请求 `/api/shutdown` → 页面提示已关闭）。为避免改变 `.view-link` 布局，`shutdown` 不加 `margin-left:auto`（`view-link` 上的 auto 已生效，默认间距不变）。

- 实测：POST `/api/shutdown` 返回 `{"ok":true,"message":"服务已关闭"}`，监听进程退出、端口释放（`LISTENERS_LEFT=0`）。

1. **✅ 架构调整：启动就绪→开始启动，切换账号并入作为可选功能**（AS OF 2026-08-22）：

- **「启动就绪」更名为「开始启动」**；**「切换账号」合并进开始启动**（不再是独立模块），作为启动内的可选功能存在。

- 引擎 [ocr\_engine.py](ocr_engine.py) 新增步骤类型 **`if_config`**（`eval_config()`）：流程内按 `data/config.json` 键值做条件分支（`key`/`value`/`op` ∈ == != >= <= > <；value 支持 `${key}` 占位符与 bool/int 自动转换）。

- [flow\_startup.json](flows/flow_startup.json)：更名为「开始启动」；步骤前方包一层 `if_config`（`enable_switch=true` 才执行：点切换账号 → `click_account_tail` 点目标账号），随后点「登录」→「点击进入游戏」。

- `flow_switch.json` **已删除**（逻辑并入 startup，不再独立）。

- [daily.json](flows/daily.json)：编排从 **9 → 8 模块**，移除独立 `switch` 模块；`startup` 描述为「开始启动(登录进游戏, 含可选切换账号)」。

- 后端 [webui.py](webui.py)：`id2name` 移除 `switch`、`startup` 改名「开始启动」，使用界面任务列表同步更新。

- `run_daily()` 中原先针对 `switch` 的 `enable_switch` 特判已删除（开关判断下沉到 startup 流程内部 `if_config`，逻辑等价的职责内聚）。

- 验证：daily 8 模块无 switch、startup 首步 if\_config、flow\_switch 已删、`eval_config` 对 enable\_switch true/false 判断正确。

1. **✅ 签到功能开发 + 新增右上角白色圆形关闭按钮类型**（AS OF 2026-08-22）：

- **签到面板**：游戏自动弹出（仅当日未签时）；「兔尔电波/双生签到」日历，8/23 位置 `点击签到(abs(624,327))`，21/22 已显示「已签到」，累计 9/41→10/41。

- [flow\_signin.json](flows/flow_signin.json)（`signin` 模块）：① `if_text` 全屏 OCR 找「点击签到」→ 命中才执行（不留存坐标，位置随日历每日变化）②点「点击签到」③点「点击任意处关闭」关『恭喜获得』弹窗 ④ `close_dialog only_types=["corner","corner_white"]` 退出签到面板。当日已签则不弹、OCR 找不到「点击签到」自动跳过（天然兼容）。

- 实测：签到+关弹窗成功、累计 10/41。

- **🔴 修复：签到面板右上角关闭按钮未能退出**——它是**白色圆形**（中心 abs(1228,71)，边缘粉色描边 HSV(172,42%,96%)），而旧逻辑用摇钱树坐标 `click_rel(0.938,0.125)=(1200,90)` 点到背景色，退不出。

  - `data/close_buttons.json` 新增第 3 种关闭类型 **`corner_white`**：右上角 rel 区域 `(0.9,0,1.0,0.16)` 内找白色块（HSV V>200,S<30,面积600\~3000），精确命中 (1228,71)。

  - `ocr_engine.py`：`_locate_close_by_entry` 支持 `corner_white`（与 `corner` 同走 region\_rel+color）；`close_dialog()`/`run_step` 新增 **`only_types`** 参数（按类型过滤遍历，退出整屏面板时避免误点「提示」锚点弹窗）。

  - 实测：`corner`→(1228,66)、`corner_white`→(1228,71) 双命中；`close_dialog(only_types=["corner","corner_white"])` 成功退出签到界面 → 回到主界面（寻梦童话/手账/在线礼包等）。

1. **✅ 新增功能2「花灵派对」独立流程（AS OF 2026-08-23）**：

- [`flow_party.json`](flows/flow_party.json)（`party` 候选，独立流程）参照「闪耀变身」进入结构，但**入口走「菜单」**（非更多活动）：①关弹窗(loop 6×close\_dialog anchor=提示) ②`if_text` 就近直达「花灵派对」→点 ③否则回主界面(点菜单, 若只有家园先点家园再点菜单) ④从菜单 OCR 找「花灵派对」→点。

- `--list` 已识别「花灵派对」流程；**暂未挂载 daily.json**（先独立测试，实机校准菜单内「花灵派对」坐标后再决定是否挂载）。

- ⚠️「花灵派对」在菜单内的相对坐标未校准，`fallback_rel` 暂用 \[0.105,0.625] 占位，需实机 `--ocr-screen` 校准。

1. **✅ 花灵派对·领取奖励（时长礼包）实机跑通（AS OF 2026-08-23）**：

- `flow_party.json` 扩展为完整领取流程：进花灵派对 → 点「派对时长礼包」rel(0.0539,0.4250) → 顺序领取6个在线时长礼包 → 关面板。

- **派对时长礼包面板校准**：6礼包分两行3列，标题「派对时长礼包」rel(0.5,0.0806)；第1行「1分钟/5分钟/15分钟在线礼包」(y=0.2167)，各「领取」按钮 rel(0.2750,0.4694)/(0.5000,0.4694)/(0.7242,0.4694)；第2行「30/60/90分钟在线礼包」(y=0.5806)，领取 rel(0.2758,0.8333)/(0.5000,0.8333)/(0.7242,0.8333)。

- **领取机制**：点「领取」→ 弹「恭喜获得」窗 → 点「点击任意处关闭」(0.5,0.9375)→ 该礼包「领取」按钮消失。已领的按钮消失后，固定坐标点击无效（自然跳过，流程健壮）。

- 实测领完1/5/15/30分钟，弹窗+关闭全程正常。

- **面板关闭**：派对时长礼包/爱心记录面板的关闭按钮 = `corner_pink_small` 类型，命中 (1108,80)。**注意每日任务/爱心记录面板被覆盖时** **`corner`/`corner_white`** **也测过无效，只有** **`corner_pink_small`** **有效**。

- 花灵派对场景：进入他人派对时顶部有「点赞」、左侧功能栏(时长礼包/每白任务/排行榜/爱心记录)；`corner_pink_small` 关闭面板回到派对场景。

- test flow JSON 23 步，`json.load` 合法。

- **✅ 已挂载为「领取奖励」功能2**：花灵派对领取流程合并进 [`flow_claim.json`](flows/flow_claim.json)（27步），在功能1在线礼包后顺序执行；`daily.json` 的 claim 模块不变，自动继承。`flow_party.json` 保留为独立流程便于单独测试。

1. **✅ 领取奖励·功能1/功能2 可选开关 + Web UI 模块 ⚙ 设置面板（AS OF 2026-08-23）**：

- **config.json** 新增 `claim_online`、`claim_party` 布尔开关(默认 true)，`_comment` 已说明。

- **flow\_claim.json** 重构为 2 个 `if_config` 块：`claim_online`(功能1, then=4步) 与 `claim_party`(功能2, then=23步)；任一关 skip 该整段。引擎已支持 `if_config`(见课内 eval\_config/run\_step if\_config)。

- **webui.py**：`/api/config` GET 新增返回 `claim_online`/`claim_party`；`/api/set_config` POST 支持写这两个开关并写日志；`/api/daily` 每个模块新增 `settings` meta——`claim` 模块含功能1/2 的 switch、`startup` 模块含 enable\_switch/target\_tail，其它模块为空数组。

- **webui.html**：使用界面改三栏布局(任务|设置|账号连接提示)；左栏任务行加 `⚙` 键(无独立设置的模块置灰禁用)；点击 ⚙ 展开该模块「模块设置」面板(在左栏面板内)，渲 switch/text 设置项，"保存设置"调 `/api/set_config`。

- **已验证**：`/api/daily` 返回 claim/startup settings、`/api/config` 含新字段、`set_config` 写回 config.json 正常；测试后已将 claim\_party 恢复为 true。

1. **✅ 新增** **`retry_loop`** **原语：把「批量关弹窗」改为「脱困式重试」**（AS OF 2026-08-23）：

- **问题背景**：旧流程一律在核心步骤前 `loop_times 6 × close_dialog(提示)` 批量连关弹窗。关闭按钮可能误识别/误触，且连点次数多易产生误触。优化目标：关弹窗不再是"开场必做"，而是"核心步骤无法进行时的最后一招脱困"。

- **引擎新增** **`retry_loop`** **步骤类型**（[ocr\_engine.py](ocr_engine.py) `run_step`）：`max_rounds`(默认3)+ `do`(每轮内容) + 可选 `fail_do`(脱困动作；不写则自动 `close_dialog()` 尝试**全部类型**关闭按钮)。

- **命中机制**：`click_text` 支持 `mark:true` 标记"目标命中"。retry\_loop 每轮开始把 `self._rr_hit` 置 False，执行 `run_steps(do)`；仅 when do 内**真实点击成功且该点击带** **`mark:true`** 时置 `_rr_hit=True`。轮末：`_rr_hit=True` → 本轮成功退出；`False` → 脱困(关全部类型弹窗) → 进入下一轮。跑满 `max_rounds` 仍无命中 → 放弃，继续流程后续步骤（不抛错）。

- **语义（方案B/A 融合）**：进入目标的**候选序列定位为前段**，只有"点到目标(带 mark)"才算本轮成功；「菜单/家园/社交/家族」等**导航层不 mark**，点它们后继续向下层探测；**后段核心步骤(领礼包/速通/浇水)不参与成败判定**，进门命中即本轮成功 → 避免"当日无事可做(如已领/次数已满)"时被误判失败而空转脱困。

- **四个流程统一改造**（删掉开头 `loop_times 6 × 关提示`，改由 retry\_loop 轮末脱困触发）：

  - [`flow_party.json`](flows/flow_party.json)：目标=「花灵派对」(mark)，导航=菜单/家园；后段领6礼包。

  - [`flow_energy.json`](flows/flow_energy.json)：目标=「闪耀变身」(mark)，导航=菜单/家园；后段 loop\_fraction 速通循环。

  - [`flow_social.json`](flows/flow_social.json)：目标=「家族活动」(mark)，导航=社交/家族(嵌套)；后段摇钱树浇水。

  - [`flow_claim.json`](flows/flow_claim.json)：功能2 花灵派对的`if_config claim_party` then 内，用同一 retry\_loop 结构替换原 loop\_times+if\_text 链（功能1在线礼包不变）。

- **模拟验证**（无设备，`locate`/`click_text` 打桩）：场景1(目标全 MISS)→3轮各脱困1次=3次、无异常退出；场景2(首轮命中)→0次脱困、首轮即退出。`json.load` 校验 4 流程合法。

1. **✅ 花灵派对·时长礼包领取改为** **`loop_text`** **动态循环（AS OF 2026-08-23）**：

- **问题背景**：花灵派对「时长礼包」面板内礼包分成两行三列（1/5/15 + 30/60/90 分钟）。旧版用**固定 6 个相对坐标**逐个点击领取（如 (0.275,0.47)/(0.5,0.47)/(0.724,0.47) 等）。实机发现：**这些坐标落在每张卡片的"种植/经验"作物区，不是"领取"按钮** → 点 6 次全程无「恭喜获得」、礼包面板也关不掉。

- **关键规则（用户确认）**：礼包一经领取，"领取"按钮即消失。因此：**能否识别到"领取"文字 == 是否还有可领的礼包**。

- **处理方案**：`领取`按钮相对坐标虽固定，但以**OCR 判定有无**为准更可靠 → 两者结合。

- **引擎新增** **`loop_text`** **步骤类型**（[ocr\_engine.py](ocr_engine.py) `run_step`）：只要还能识别到 `text`（如"领取"）就重复执行 `do`；识别不到即退出。参数 `text`/`min_score`/`max_loop`(守卫上限,默认20)/可选 `region_rel`。用于"有'领取'就点、领完按钮消失即自然停止"的领取循环。

- **[`flow_party.json`](flows/flow_party.json)** **/** **[`flow_claim.json`](flows/flow_claim.json)** **功能2 改造**：原 6 个固定领取坐标 → `loop_text(text=["领取"])` do=\[ `click_text("领取")` → 等1.2s → if\_text(「恭喜获得」)→点(0.5,0.9375)关闭 ]。面板内识别到"领取"就点，全部领完按钮消失即停，随后 `close_dialog` 关面板。

- **实机已确认**：`--ocr-screen` 验证点左侧栏「时长礼包」rel(0.0539,0.4250) 确实进入「派对时长礼包」面板（标题出现），面板内可识别到"领取"按钮（如 (0.5,0.8333)/(0.7242,0.8333)）。`json.load` 校验两流程合法。

- **注意（本次实机遗留）**：因当日在面板外截图时"领取"按钮已部分消失（领完即隐藏），实际"点进入面板→loop\_text 领取"的连贯性需下次整流程 `--flow 花灵派对 --loop 1` 复核；正常路径应全程零脱困，仅目标被挡时触发 retry\_loop 脱困。

1. **✅ 花灵派对·整流程实机跑通 + 「时长礼包」入口改为 OCR 驱动（AS OF 2026-08-23，未提交）**：

- **问题（用户指出，此前已确认）**：进入花灵派对后流程**没有点「时长礼包」按钮**，导致 `loop_text('领取')` 一开始就找不到按钮而直接结束。

- **实机定位**：`--ocr-screen` 确认登录「花灵派对」主面板左侧栏有「时长礼包」tab `rel(0.0531,0.425)=(68,306)`；点它进入「派对时长礼包」面板（标题 rel0.5,0.079），面板内当时有 **2 个「领取」按钮** `(0.499,0.833)`/`(0.723,0.833)`（其余已领完即消失）。

- **修复**（原 `flow_party.json` 步骤47-55，已合一进 [`flow_claim.json`](flows/flow_claim.json) 功能2）：把裸 `click_rel(0.0539,0.425)` 改为 **`if_text('时长礼包')`** **→** **`click_text('时长礼包')`（OCR 定位点）+ else 兜底** **`click_rel(0.0531,0.425)`**。

- **实机验证**（`--flow 花灵派对` 完整跑通）：retry\_loop 第3轮从脱困恢复→识别「菜单」(68,59)→点「花灵派对」(237,542)→mark 命中；`if_text('时长礼包')` 本轮 **MISS**（文字未识别到），靠**兜底坐标** `click_rel(67,306)` 点中面板；`loop_text('领取')` 连续点 2 次 `(639,600)/(926,600)`，每次→`if_text('恭喜获得')`→点 `(0.5,0.9375)` 关闭，直到按钮消失结束；最后 `close_dialog(corner_pink_small)` 关面板。**全程领取+关弹窗正常**。

- **残留注意**：①`if_text('时长礼包')` 实机有 MISS，当前靠兜底坐标救回的，OCR 对该字样识别不稳定，后续可再加强；② OCR 精度修复（`det_use_dilation=False`，见第 6 节）本次实机有效——`菜单` 干净识别 `(68,59)`，未误点「奇妙花宝」。

1. **✅ 领取奖励←合一 + 功能1 补 retry\_loop（AS OF 2026-08-23，未提交）**：

- **纠偏概念**：花灵派对 ≡ 领取奖励·功能2，是**同一实体**。原先 `flow_party.json` 与 `flow_claim.json` 功能2 各持一份几乎相同的代码 → 重复且易漂移（今日 flow\_party 的「时长礼包 OCR 驱动」修复就未同步到功能2）。

- **合一**：删除 `flow_party.json`（无任何引用），权威副本收敛到 `flow_claim.json` 功能2；将今日「时长礼包 OCR 驱动入口(`if_text('时长礼包')→click_text`+兜底 `(0.0531,0.425)`)+sleep」同步进功能2，坐标统一。

- **功能1 claim\_online 补 retry\_loop（入口脱困化）**：原开场直接 `click_rel(0.8258,0.2167)` 点「在线礼包」，可能停留在其它页面而点空。改为 `retry_loop=max3`：每轮 `if_text('在线礼包')` → `click_text mark:true`(fallback 0.8258,0.2167)，**无导航层**（功能1 入口固定可见）；未命中→失败→`close_dialog`(corner\_pink\_small/corner/corner\_white)脱困→下轮。后段(抽奖 loop×3 / 时间礼包 50→30→10 / 关面板)原样保留。

- flow\_claim.json `json.load` 校验通过。**待实机验证**（见待办 🟠）。

1. **⚠️ retry\_loop 改造点，仅「花灵派对/功能2」实机验证，其余待验证（AS OF 2026-08-23）**：

- 「retry\_loop 脱困式重试」（里程碑 23）改造的 retry\_loop 位置现共 **3 处**：`flow_claim` 功能1（在线礼包，本轮新增）、`flow_claim` 功能2（花灵派对，原 flow\_party 已合一）、`flow_energy`（闪耀变身）、`flow_social`（家族活动/摇钱树浇水）。

- **目前实机验证通过的仅「花灵派对」（功能2，原 flow\_party）**；功能1（本轮改造）、`flow_energy`、`flow_social` 均**尚未真机实测**，需逐一验证（见待办 🟠）。

1. **✅ 领取奖励功能1+功能2 端到端实机跑通（AS OF 2026-08-23，未提交）**：

- 配置：`config.claim_online` 从脱敏态 false 临时置 true 施测（`claim_party` 本就 true），`--flow 领取奖励` 全程一次跑通，退出码 0。

- **功能1 claim\_online**：retry\_loop 第1轮 mark 命中「在线礼包」(1058,155)→抽奖 `N:3→2→1`(每次 wait\_text『点击任意处关闭』→点(0.5,0.9375)关恭喜获得)→`count_text('已领取')=0<threshold=3`→if\_text「50分钟」HIT→点(0.166,0.692)领取→wait\_text→关闭→关面板 corner\_pink\_small(1105,97)。

- **功能2 claim\_party（合一后回归）**：retry\_loop 直达/脱困——首轮花灵派对MISS、菜单MISS→家园HIT(1115,684)→菜单(68,58)→花灵派对(237,542) mark命中；`if_text('时长礼包')` **MISS→兜底** click\_rel(67,306) 进时长礼包面板；`loop_text('领取')` 本轮 6 档全未领：连续领 6 个 `(352,337)/(639,338)/(926,338)/(351,600)/(639,600)/(926,600)`，每项 `if_text('恭喜获得')`→点(0.5,0.9375)关闭，**全部领完按钮消失**→loop\_text 自然退出→关面板 corner\_pink\_small(1108,80)。

- **结论**：功能1（新增 retry\_loop 入口脱困）、功能2（合一+时长礼包兜底+loop\_text 动态领取）均实测通过；retry\_loop 脱困式进入、抽奖耗尽、时间礼包按档领取、恭喜获得弹窗关闭、关面板各环节正常。剩 `flow_energy`/`flow_social` 待验证（见待办 🟠）。

1. **✅ 知识库/按钮库分类分组改造（两层嵌套）**（AS OF 2026-08-27）：

- **背景**：旧 `data/click_log.json` 为扁平 `{按钮名: 记录}`，同名按钮跨界面互相覆盖、无分类、难维护。按用户要求按「界面/场景」+「功能类别」两维度分组，磁盘采用**两层嵌套**。

- **磁盘格式（version 2）**：`{"version":2, "scenes": {场景名: {按钮名: {记录, "category": 类别}}}}`。记录内 `category` ∈ 导航/作业/活动/账号/弹窗/关闭按钮/状态/其他。

- **引擎改造**（[ocr\_engine.py](ocr_engine.py)）：

  - `_load_click_log()` 兼容**新嵌套 + 旧扁平**两种格式（旧格式自动归入「未分类」，带 `scene` 字段的按字段归组）；`_save_click_log()` 写 version2 嵌套。

  - 内存维护两级状态：`click_log_scenes`（场景→按钮→记录，权威）+ `click_log`（**扁平索引**，跨场景同名取最后一个，供既有查找回退链零改动使用）。

  - `_log_click()`/`collect_ui()` 按 `self._scene` 分组写入并自动打 `category`（`auto_category()` 按按钮名语义推断）；保留了旧条目人工标注的 anchor/color/scene/note/category 字段不被覆盖。

  - **场景声明**：流程步骤/流程顶层可写 `"scene"` 字段（如 `"scene": "家园主界面"`）声明当前界面，默认「未分类」；计划长期结合界面感知自动识别。

- **数据迁移**：旧 80+ 条记录按语义映射到 12 个场景（登录界面/家园主界面/种植界面/家族界面/家族活动界面/在线礼包界面/签到界面等）并逐个打类别；含「浇水」等跨场景同名示例（扁平索引按设计只留其一，分组不覆盖）。

- **close\_buttons.json**：4 条关闭按钮特殊逻辑全部补 `scene`+`category` 字段。

- **Web UI**（[webui.html](webui.html) 知识库面板）：按 **场景树形分组**展示（可折叠），每场景显示按钮数与类别标签（按类别着色），附关闭按钮库分组，旧扁平格式自动回退展示。

- **自测**：临时自测脚本验证——所有 JSON 解析正常（click\_log 为 version2+scenes）、新格式加载场景数=12、扁平索引条数=唯一按钮名数(106，107 条中含 1 个跨场景同名)、旧格式兼容归「未分类」、`_log_click` 分组写入+自动类别、关闭按钮全部带 scene/category。全部通过后临时脚本已删。

- **当前分布**：12 场景 / 107 按钮（唯一名 106）；类别：其他 37、状态 25、作业 20、活动 10、导航 5、关闭按钮 4、弹窗 3、账号 3。

1. **✅ 中优先-方案②：点击位置"立体化分级 + 均值 + 偏差复核"加固定位**（AS OF 2026-08-27）：

- **目标**：缓解 OCR 定位抖动/合并块中心偏移导致点偏（如「种植箱一键种植」合并块宽 148 把命中点带偏），让位置"越用越稳"。

- **立体化分级**：定位方式已由记录 `method` 分级——`ocr`/`color`=整体相对坐标（可跨分辨率复用）、`anchor`=锚点-像素偏移（固定尺寸界面如登录页，整体相对坐标不可比）、`fallback`=缓存回退（不产生新位置证据）。**分级的目的：均值样本只按"同类可比"累积，不混用**。

- **均值累积**（[ocr\_engine.py](ocr_engine.py) `_log_click`）：仅 `ocr`/`color` 命中时按场景更新记录 `mean_rel`+`sample_n`（运行均值，免存全量样本；与旧数据的 `rel` 字段独立，`rel` 保持"最近一次命中"）。anchor/fallback 不写入均值。

- **偏差复核**（`click_text` OCR 命中路径）：命中点与该按钮**当前场景**均值偏差 > `BIAS_MAX_PX=60px` 判为可疑 → 二次精细处理 `_refine_hit()`：以命中点为中心局部截取 60×40 区域放大 2x 重识别关键字子块；更靠近均值的子块**校准采用**，否则沿用原命中并仅打日志（不静默改点）。场景条目用 `_entry_for()` 优先当前场景、无则扁平索引。

- **均值点补齐**：OCR/锚点/颜色全 miss 的回退链顺序改为 **均值点(mean\_rel) → 进程缓存(last\_rel) → 知识库 rel**。

- **Web UI**：知识库面板相对坐标列显示样本数（`· 均N`），位置信任度可视化。

- **自测**：临时脚本验证 6 项全部通过——均值累积收敛、sample\_n 递增、anchor/fallback 不入样本、场景优先条目、偏差触发复核并点击校准点、回退优先均值点。临时脚本已删未入库。

- **生效方式**：无需配置，历史无 `mean_rel` 的条目在下次 `ocr`/`color` 命中时自动补齐首样本；后续每次成功点击自动累积。

1. **✅ 方案A·公共「进入目标界面」导航能力** **`navigate`（AS OF 2026-08-27）**：

- **背景**：`flow_energy`/`flow_social`/`flow_claim`(功能2) 各自内嵌一套几乎相同的 `retry_loop` 进入链（归位→导航→mark 命中→脱困重试），坐标各自硬编码、改一处不同步即漂移；且无"进入某界面"可复用子流程，新活动只能复制链或塞进现有 flow 越写越臃肿。

- **新增导航注册表** `flows/common/entries.json`：`{"targets": {目标名: {scene, mark_text, mark_fallback_rel, max_rounds, nav}}}`。已登记 **家族活动 / 闪耀变身 / 花灵派对** 三 target（nav 用引擎标准步骤 schema，内层点到目标的 `click_text` 带 `mark:true`）。子目录不被 `load_flows()` 扫入主流程（只 glob 顶层 \*.json）。

- **引擎新增** **`navigate`** **步骤类型**（[ocr\_engine.py](ocr_engine.py)）：`{"type":"navigate","target":"家族活动"}` —— `run_navigate()` 从注册表取进入链，复用 retry\_loop 语义：每轮 do=「顶层 mark\_text 探测点击」+「nav 导航链」；任一带 mark 的 `click_text` 真实命中即本轮成功并把 `self._scene` 切到 target 场景；未命中 `close_dialog()` 脱困、最多 `max_rounds` 轮（默认3，注册表可配）；target 缺失打印跳过、不抛错。

- **保留旧** **`retry_loop`** **不删**（向后兼容，已验证流程零改动）；三处进入链为**增量迁移**。

- **自测**（临时脚本打桩 locate/click\_text/close\_dialog，跑完即删）：四场景全过——A 顶层直接命中(脱困0次, scene切换)；B 全 miss→脱困 max\_rounds 次→放弃；C target 缺失→跳过不脱困；D 顶层看不到目标→走 nav 逐层(社交→家族→家族活动)点击后 mark 命中(scene=家族活动界面)。`py_compile` 通过，`--list` 不受影响（common/ 不列为主流程）。

- **✅ 迁移①/3** **`flow_energy`**（AS OF 2026-08-30）：`flow_energy.json` 原 43 行 retry\_loop 进入链压缩为单步 `{"type":"navigate","target":"闪耀变身","max_rounds":3}`；老链（顶层闪耀变身→菜单→家园 分支 + mark 命中）与注册表「闪耀变身」nav+顶层探测语义一致。`json.load`/`py_compile` 通过，`--list` 正常。✅ **实机回归通过**（退出码0）：selftest 后 `--flow 体力任务 --loop 1`——navigate 第1轮顶层 MISS→走 nav「家园→菜单→闪耀变身」mark 命中、0 脱困、`scene=体力界面` 切换；后段 loop\_fraction 5 次速通循环 1/5\~5/5 全跑完，点击记录正确归属体力界面。

- **✅ 迁移②/3** **`flow_social`**（AS OF 2026-08-30）：`flow_social.json` 原 47 行 retry\_loop 进入链压缩为单步 `{"type":"navigate","target":"家族活动","max_rounds":3}`；老链（顶层家族活动→社交→家族 分支 + mark 命中）与注册表「家族活动」nav+顶层探测语义一致。✅ **实机回归通过**（退出码0）：`--flow 社交任务 --loop 1`——navigate 第1/2轮全 MISS 各脱困一次(点右上角关闭)、第3轮经 nav「社交→家族→家族活动」逐层命中、`scene=家族活动界面` 切换；后段 if\_fraction 0/3→浇水→store\_fraction water\_count=1→右上角关闭 全跑通（脱困/逐层导航/scene 切换均验证）。

- **✅ 迁移③/3** **`flow_claim`** **功能2** **`claim_party`**（AS OF 2026-08-30）：`flow_claim.json` 功能2（花灵派对）原 43 行 retry\_loop 进入链压缩为单步 `{"type":"navigate","target":"花灵派对","max_rounds":3}`；老链（顶层花灵派对→菜单→家园 分支 + mark 命中）与注册表「花灵派对」nav+顶层探测语义一致。功能1 `claim_online`（在线礼包）为直接文本点击、无导航层，保持原样不变。✅ **实机回归通过**（退出码0）：`--flow 领取奖励 --loop 1`——功能2 navigate 第1轮全 MISS 脱困、第2轮经 nav「菜单→花灵派对」mark 命中、`scene=花灵派对界面` 切换；后段 时长礼包入口→loop\_text 依「领取」逐档领取6次(2×3)→领完按钮消失即停→关闭面板，点击记录正确归属花灵派对界面。

- **✅ 方案A 待办① 全部完成**：`flow_energy`(闪耀变身)/`flow_social`(家族活动)/`flow_claim`(功能2 花灵派对) 三处 retry\_loop 进入链均已迁移为 `navigate` 步骤并实机回归通过。旧 `retry_loop` 保留（向后兼容），公共进入能力收敛至 `flows/common/entries.json`。

- **待办**（见中优先级）：①后续「家族活动」下多活动子界面（浇水/矿洞/闪耀/守望）统一先进家族活动界面(`navigate` 复用)，不再重进。

1. **✅ 临时脚本归档约定（AS OF 2026-08-30）**：

- **原则**：临时/一次性脚本不再留在项目根（避免 `_tmp_*.py`/`_selftest_*.py` 堆积），**创建后即备份归档**到 `dev_tools/`，按功能分类子目录命名，按需检索复用、减少重复开发开销。

- **目录约定** `dev_tools/<类别>/<描述性文件名>.py`：

  - `self_test/` —— 离线引擎自测（不连设备，打桩）。例：`test_navigate.py`（navigate 四场景回归）。

  - `calibrate/` —— 实机坐标/按钮校准（需连模拟器）。例：`cal_quick_dialog_qd.py`（速通/确定 按钮相对坐标采集）。

  - 新类别出现时按功能新增子目录，在本文档登记。

- **归档脚本均自带 sys.path 引导**（`sys.path.insert(0, str(Path(__file__).resolve().parents[2]))`），确保从项目根任意位置 `python dev_tools/...` 可运行、`import ocr_engine` 生效；用法注释写在文件头。

- **已归档**：`_selftest_nav.py`→`dev_tools/self_test/test_navigate.py`（离线自测通过）；`_tmp_cal_qd.py`→`dev_tools/calibrate/cal_quick_dialog_qd.py`。原临时脚本与 `_probe*.png` 已删除。`dev_tools/` 不在 .gitignore，作为常驻开发工具可被版本跟踪。

1. **✅ 社交任务·家族活动·「闪耀委托挑战」功能（AS OF 2026-08-30，未提交）**：

- **目标**：家族活动下「闪耀委托挑战」挑战刷分，复用方案A的 `navigate` 公共导航进入「家族活动」。

- **config 开关**：`data/config.json` 新增 `enable_shine`（默认 false）；流程内用 `if_config` 读取，false 时整段跳过。

- **每日编排挂载**：`daily.json` modules 新增 `{id:"shine", flow:"flow_shine.json", required:false, on_fail:"skip"}`，与社交模块互不影响。

- **[`flows/flow_shine.json`](flows/flow_shine.json)** 流程（`if_config enable_shine` 包裹）：

  1. `navigate target=家族活动`（复用注册表公共进入链）；
  2. `click_text("闪耀委托挑战")`（fallback \[0.2727,0.8986]）进子面板；
  3. **`loop_text("参与挑战")`**（min\_score 0.4, max\_loop 8）主循环：

     - `click_text("参与挑战")`（fallback \[0.6828,0.8181]）发起挑战（**关键规则：家族满级分≠个人满分，点「参与挑战」即可继续个人挑战**）；

     - `wait_text("我换好了")` 等服装搭配界面出现 → `click_text("推荐/推荐搭配")`（fallback \[0.0523,0.8778]）**自动填装**服装（否则无可穿服装「我换好了」提交无效）→ `click_text("我换好了")`（\[0.2664,0.9181]）提交；

     - `wait_text("确认/确定")` 等结算 → `click_text("确认/确定")`（\[0.6383,0.8583]）确认返回挑战面板；`sleep 1s`。
  4. `click_rel([0.9375,0.125])` 右上角关闭返回主界面。

- **实测状态**：✅ **整轮闭环实机回归通过**（AS OF 2026-08-30，`config.enable_shine=true` → `--flow 闪耀委托挑战 --loop 1`，退出码0）：navigate 第1轮经 nav「社交→家族→家族活动」mark 命中（0 脱困）→点「闪耀委托挑战」(349,647)→loop\_text「参与挑战」**连刷 8 整轮全通**（参与→推荐搭配自动填装→我换好了提交→等/点确认→循环），每轮 mean\_rel 均值样本正常累积（参与挑战样本8）；达 `max_loop=8` 上限后 loop\_text 自然退出→右上角关闭 (1200,90)→流程完成。**注意**：本次 8 轮是触达 max\_loop 守卫上限而停（第8轮后「参与挑战」仍存在），非按钮消失；当日委托次数未耗尽即会一直刷到上限，若需耗尽当日次数可调大 max\_loop。

- **说明**：`loop_text("参与挑战")` 天然处理"服装部件耗尽/当日挑战上限时按钮消失即停"；家族"满分"显示不影响个人继续挑战，只要有「参与挑战」即可持续刷。

1. **✅ 全局「停止当前所有流程（不关闭服务）」功能（AS OF 2026-09-03）**：

- **需求**：Web UI 提供停止按钮，点击后**立即中断当前正在进行的所有流程/编排，但服务进程保持运行**，可再点「开始一轮」继续。也可由 CLI(main.py `--loop 0`) 复用同一机制。

- **停止机制（[`ocr_engine.py`](ocr_engine.py)** **模块级）**：新增 `_STOP_EV`(threading.Event) + `request_stop()/clear_stop()/stop_requested()`；`StopRequested(BaseException)` 异常（**继承 BaseException 而非 Exception**，从而穿透 `run_module` 的 `except Exception` 容错，直达顶层）。

- **检查点**：`run_step` 入口、`wait_text/wait_text_gone` 轮询循环内各 `_check_stop()`（命中即抛 `StopRequested`）；`run_flow`/`run_daily` **入口** **`clear_stop()`**（新一轮自动复位旧请求），并用 `try/except StopRequested` 统一打印"已由停止请求中断"后正常返回（不抛异常、不退出）。

- **Web UI**：新增 `/api/stop`(POST `-> request_stop()`, 不关服务) +「使用界面」`⏹ 停止当前流程` 按钮与 onlick 提示；与已有关闭服务按钮(`_shutdown`)区分。

- **main.py**：`_on_signal`(Ctrl+C) 同时 `request_stop()`；主循环条件改 `while _RUNNING and not stop_requested()`，`--loop 0` 亦响应停止。

- **验证**：`dev_tools/self_test/test_stop.py` 离线自测通过——sleep 流程运行中 `request_stop` 在步骤边界被中断（线程正常结束、标志仍置位），`clear_stop` 后可再运行。三个文件 `py_compile` 通过。

- **说明**：中断粒度为"当前步骤执行完后、下一个步骤/等待/模块边界"（最坏等一个 `wait_text` 的 timeout 或一次长 screenshot），非线程强杀，故不会中途破坏模拟器/知识库状态。

35. **✅ 新增模板匹配通道 `click_template` + 模板标注开发工具（WebUI）（补充，AS OF 2026-09-16）**：（上接445行里程碑35 底部）
   - **引擎**（[`ocr_engine.py`](ocr_engine.py)）：`locate_template()`（多尺度 0.7~1.0、`TM_SQDIFF_NORMED`、支持 `region_rel`）+ `click_template()`。
   - **模板标注工具（WebUI）**：独立页 [`/tpltool`](tpltool.html)（入口见 [`webui.html`](webui.html) 头部「模板标注」链接）。后端 [`webui.py`](webui.py) 新增 `tpl_init`(连接+截图+模板列表) / `tpl_probe`(区域内前景颜色连通域探测候选框→回填) / `tpl_save`(按框裁模板 + 可选画笔蒙版生成 `<name>.mask.png`)；前端载图、拖动/8角调框、自由画笔蒙版、橡皮、保存。**实机端到端验证通过**（截图→探测回填→保存模板+蒙版落盘正确）。
   - **实机采集落地**：A1 `close_corner_pink`、A3 `close_online_small`、A4 `close_family`、**B1 切换账号灰色折角** `b1_switch_down.png`（36×21px，箭头 bbox x975~1007·y279~296；`click_template` 实测登录界命中中心 abs(991,287)/rel(0.774,0.399)，score=1.000，已定稿）。
   - **动机**：纯图形/无文字按钮（关闭钮、切换账号灰色折角等）此前靠颜色特征/锚点偏移识别，稳定性有限；借鉴 MAA 增加**模板匹配**，增强图形识别，同时**有文字按钮仍保留 OCR**（`click_text` 不变）。
   - **引擎**（[`ocr_engine.py`](ocr_engine.py)）：`TEMPLATE_DIR = resource/template/`；`locate_template()`（**多尺度**模板缩放 0.7~1.0、`TM_SQDIFF_NORMED`（同源抠图最稳）、`score=1-sqdiff`、支持 `region_rel` 限定、返回模板中心 Point）+ `click_template()`（命中击点并记 `click_log` method=template；未命中可回退 `fallback_rel`）。
   - **步骤类型**：`{ type:"click_template", template:"xxx.png/g", threshold:0.8, region_rel:[..], scale_range:[..], fallback_rel:[..], delay:1.0 }`，支持 `mark`（嵌套在 retry_loop 内作成功标记）。
   - **采集工具**（[`dev_tools/explore/capture_template.py`](dev_tools/explore/capture_template.py)）：实机截图→相对中心±半宽高裁剪→存 `resource/template/<名称>.png`。
   - **自测**（[`dev_tools/self_test/test_template.py`](dev_tools/self_test/test_template.py)）：带噪背景合成图，多尺度命中模板中心≈(325,205)、不存在模板返回 None，通过。
   - **实现要点/坑**：① 多尺度应缩放**模板**去匹配原图（而非缩放截图）；② CCOEFF_NORMED 对近纯色/低方差模板退化，改用 SQDIFF_NORMED（同源自匹配 sqdiff=0）；③ 大片纯色背景在多尺度下可与模板背景误匹配，故真实采集模板应**尽量贴按钮本体**并配合 `region_rel` 收窄；④ Point 尺寸用 img 自身宽高（勿依赖可能为 0 的 self.screen_w/h）。
   - **接入与实机回归（✅ 完成）**：`close_buttons.json` 给 A1(通用corner)/A3(corner_pink_small)/A4(新增家族活动corner) 注册项加 `template` 字段，`_locate_close_by_entry` **模板优先**、未命中回退原颜色。`flow_claim.json` 在线礼包关闭重构为 `click_template close_online_small` 前置 + `close_dialog only_types=corner_pink_small` 兜底。实机回归：**A3 score=1.000→(1104,96)、A4 close_family score=0.946→(1245,27)；`--flow 领取奖励 --loop 1` 退出码 0**，在线礼包/花灵派对关闭均模板命中稳定生效。
   - **待办**：A2 签到白色圆关闭待下次登录签到弹窗补采；B2 删除按钮/B3 右上灰钮需多账号展开界面定位（规避用）。

#### 📥 纯图形按钮·拟采集清单（开发工具 `dev_tools/explore/capture_template.py` + `confirm_capture.py` 用，**非日程模块**）
- **A. 关闭按钮类**（程序化 `find_close_button` 定位 → 已采模板）：
  - ✅ A1 右上角花形粉色关闭｜种植面板｜**rel(0.9578,0.0458)**｜→ `close_corner_pink.png`(66×64px)
  - ⏳ A2 签到面板白色圆形关闭(corner_white)｜签到界面｜区(0.9,0~1,0.16) 采时定位｜待下次登录签到弹窗补采
  - ✅ A3 在线礼包小白色关闭块｜在线礼包界面｜**rel(0.8633,0.1347)**｜→ `close_online_small.png`(21×17px)｜**已实机验证：面板内模板 score=1.000 命中(1104,96)，`close_dialog(corner_pink_small)` 点击成功回主界面**
  - ✅ A4 家族活动右上角关闭｜家族活动面板｜**rel(0.9727,0.0361)**（原 hardcode 0.9375,0.125 已纠正）｜→ `close_family.png`｜**已实机验证：面板内模板 score=0.946 命中(1245,27)，点击关闭回主界面**
- **B. 登录/切换账号图形按钮**（登录界面固定尺寸、rel 失效 → 锚点采集）：
  - ✅ B1 切换账号灰色折角图标｜登录界面｜**rel(0.774,0.399)** 箭头中心｜→ `b1_switch_down.png`(36×21px, 已定稿+模板匹配实测命中)
  - ⏳ B2 删除账号按钮（条目右侧）｜登录界面｜仅作**规避定位**（防误触）⚠️
  - ⏳ B3 账号列表右上角灰色按钮｜登录界面｜仅作**规避定位**（防误触）⚠️
- **C. 面板功能按钮**（✅ 全部实机确认**均含文字标签→保留 OCR，无需模板**）：
  - ✅ C1 在线礼包抽奖按钮｜含"抽奖"文字｜**rel(0.6094,0.5681)**(原0.6102微调)
  - ✅ C2 花灵派对时长礼包入口｜含"时长礼包"文字｜rel(0.0531,0.4250)
  - ✅ C3 摇钱树入口卡｜含"摇钱树"文字｜rel(0.27,0.30)(树图形区)
  - ✅ C4 浇水按钮｜含"浇水"文字｜rel(0.845,0.685)(摇钱树子界面)
- 备注1：在线礼包/花灵派对「点击任意处关闭」(0.5,0.9375) 为文字提示保留 OCR，不采。
- 备注2：**模板匹配仅适用于纯图形按钮**（A组关闭钮、B组折角图标）；凡含文字标签的按钮一律保留 OCR 定位，采集结论与"有文字保留文字"原则一致。

36. **✅ tpltool 2.0 人机协同标注重构 + 三项 UI 修复 + 好友采粉模板标注（AS OF 2026-09-17）**：
   - **定位转变**：工具只产出**坐标标注 JSON**（`data/tplt_annotations.jsonl`），不直接保存模板；框选=缩小范围、画笔=重点提示层（不改像素）、描边=有序闭合点列供生成 mask。
   - **重构内容**：独立页 `/tpltool`（[`tpltool.html`](tpltool.html)）+ 后端 [`webui.py`](webui.py) 新增 `/api/tplt_init`(复用主界面全局单例 `get_engine()` 截图, 未连接返回503) / `/api/tplt_load` / `/api/tplt_submit`(追加 jsonl)；旧 `tpl_init/tpl_probe/tpl_save` 已删除。
   - **标记交互**：框选+画笔+描边可同标记内叠加后点「保存标记」进本地列表；列表可改 id/备注（备注 bug 已修：`card.onclick` 加 `if(ev.target.closest('input,button')) return` 守卫，输入不再被重建列表打断）、删除、复制 id、选中高亮。
   - **观察能力**：缩放 0.1~64（滚轮/±/重置），最高放大到可见单像素；**笔刷像素级**可调 `min=1 max=16`（默认2）；**裁剪功能**：`裁剪` 模式拖矩形确认 → 画面缩到裁剪区、已存标注整体平移、`offsetX/offsetY` 累计偏移，提交时绝对坐标加回偏移、相对坐标按原图完整尺寸 `fullW/fullH` 计算；新截图(`showShot`)自动把裁剪平移坐标加回并复位完整画面。
   - **好友采粉模板标注（进行中）**：用户已提交标注 `ann_1_63180`（1 rect + 25点 contour，可采粉图标）。`workbench/contour_to_tpl.py` 生成模板 `workbench/template/ann_1_63180.png` + mask + 复核图 `debug/contour_ann_1_63180.png`。**复核结论：黄线轮廓仍未完整包住图标顶部花簇（贴合约40~45%，顶部偏左内缩/花簇顶点遗漏）** → 待用户用改进后的工具（裁剪+单像素缩放+描边轮廓）重描 contour 后再次生成。
   - **开发规则**：本次起所有未经确认的新开发内容暂存 `workbench/`，确认后再并入主体（见顶部「开发流程约束」）。

37. **✅ 好友采粉可采粉图标轮廓重描 + tpltool 生成连续轮廓闭环（AS OF 2026-09-17）**
   - **连续轮廓重描**：用户改用裁剪+单像素缩放+「描边轮廓」模式提交闭合轮廓 `ann_1_30541`（48点，约25×23px，原图 rel(0.76,0.66~0.695)）。`workbench/contour_to_tpl.py` 生成模板 `workbench/template/ann_1_30541.png` + mask + 复核图 `debug/contour_ann_1_30541.png`。**复核：贴合约70~75%（较上次40%明显更好），仍三处可完善——顶部花簇右侧削顶、右下角向内折返路径、顶部直线段偏锯齿**。
   - **新增「生成轮廓」闭环**（工具功能，非主体流程）：
     - 后端 [`webui.py`](webui.py) 新增 `/api/tplt_contour`（POST）：复用 `get_engine()` 截图，在指定矩形(绝对像素)内均值漂移+OTSU+形态闭合找最大外轮廓，`approxPolyDP` 简化后返回有序闭合点列。
     - 前端 [`tpltool.html`](tpltool.html)：header 加「生成轮廓」按钮 → 基于当前 `working.rect`(+offset 转绝对) 请求后端 → 回填 `working.contour`(画面坐标) 显示黄线底稿 → 用户仍可「描边轮廓」重画覆盖微调 → 保存/提交。
     - 界面交互闭环：框选 → 生成连续轮廓 → 微调 → 保存 → 提交。
   - **🔴 复核图空白根因（重要）**：`contour_to_tpl.py` 用固定旧源图 `debug/friend_friend_list.png`(0:08) 裁剪，其 y≈474~502 是"念菱世殇(无图标)"行；而用户标注时该行是"悠清水(绿色图标)" → **同一坐标不同画面，裁剪必然空白/错位**。tpltool 提交只存坐标、未存当时截图，源图与标注画面无法对齐。
   - **✅ 方案A：提交自动存截图（已实现）**：tpltool「提交」时前端把**原始完整截图**（jpeg dataURL）随 payload 附带，后端 [`webui.py`](webui.py) `_tplt_submit` 解码保存到 `data/annot_shots/{annotation_id}.png` 并把相对路径写入 jsonl 的 `shot` 字段 → 坐标与画面严格绑定，后续模板/复核均用该截图，不再错位。
   - **核心设计理念（重要，后续贯彻）**：**tpltool 的核心产物始终是坐标标注**；**捕捉/采集脚本在真实截图上完成模板截取**。捕捉脚本**本身要有原生识别能力**（OCR/颜色/模板三通道），同时能**借助 tpltool 提供的人工确认坐标做强化**——即把"人工框选的正确位置"当作监督样本反馈给捕捉脚本/知识库，类似大模型的监督微调(SFT)：识别正确→强化当前特征分；识别错误→依据人工标注纠正阈值/锚点/特征，逐步逼近精确。tpltool 定位角色是"强化学习的标注接口"，不是去取代捕捉脚本的自动识别。
   - **开发工具沉淀（按新规则）**：新增 `dev_tools/explore/overlay_annotation.py`，把 jsonl 标注的矩形/轮廓叠加到任一源图生成整幅复核图(用法 `overlay_annotation.py [annotation_id] [src]`)。

38. **✅ 新增全项目「文字版流程手册」docs/FLOWS.md（AS OF 2026-09-19）**：
   - 新建 [`docs/FLOWS.md`](docs/FLOWS.md)，把全部模块/功能的**文字版流程**一次性沉淀为本地权威文档。
   - 覆盖：全局编排(daily)、开始启动/登录+可选切号、签到、种植/花田、社交(家族浇水+闪耀委托挑战+好友采粉完整闭环)、体力、每日任务、领取奖励(在线礼包+花灵派对)、挂机、公共导航系统(navigate+entries.json)、识别与关闭按钮兜底机制；并含引擎步骤类型全集。
   - **重要约定（写入文档开头）**：今后项目**新增任何功能，必须在本文档对应模块下追加一条文字版流程**，与代码、PROGRESS.md、JSON 任务链同步更新。`FLOWS.md` 记各功能文字版流程，`PROGRESS.md` 记进度/决策/踩坑，双文档同步维护。

39. **✅ 并入接管版（<旧工作区>）开发内容：好友采粉功能 + 全套代码改动（AS OF 2026-09-21，合并前备份于 `_backup_premerge_20260921.zip`）**：
   - **新增**：`pollin.py`（好友采粉闭环）、`resource/template/friend_pollin.png`、`resource/template/friend_page_jump.png`、`data/config.example.json`、`dev_tools/review/weekly_review.ps1`、客户端 `data/annot_shots/`（ann_1_44994/15768）及各 `workbench/` 采粉调试脚本。
   - **修改**：`flows/flow_social.json`（新增 `enable_pollin` 采粉段 + 浇水改 OCR 点「摇钱树/浇水」）、`flows/common/entries.json`（家族导航 exact/region 优化）、`ocr_engine.py`（新增 `friend_pollin` 步骤 + OCR 合并块纠偏 `_narrow_merged` + 采粉误命中硬阈值 `BIAS_HARD_PX` + 账号条目标记脱敏）、`webui.py`（`enable_pollin` 配置 + POST 白名单 `_POST_ROUTES` 安全修复）、`webui.html`（社交子面板「好友采粉」开关 `mp-social-pollin`）、`ocr_ui.py`/`tpltool.html`/`README.md`/`.gitignore`/`HANDOFF.md` 及 `dev_tools/`、`workbench/` 若干脚本。
   - **验证**：两版 `data/config.json` 运行态按用户确认保留——`enable_pollin=true`、`enable_shine=true`、`enable_switch=true`、`target_tail="61"`；`ocr_engine.py`/`pollin.py`/`webui.py`/`ocr_ui.py` 编译通过；新增模板落位于 `resource/template/`；flow_social 引用 `friend_pollin`、ocr_engine 引用 `run_friend_pollin`、webui 含 `enable_pollin`+`_POST_ROUTES` 均一致；WebUI「好友采粉」开关已挂接。
   - **实机全流程验证**（AS OF 2026-09-22，模拟器实机）：startup(登录成功，切号 tail=61 未命中账号条目但登录成功)→signin(签到成功，`BIAS_HARD_PX` 生效弃用 200px 偏差)→plant→social(浇水 if_fraction 未识别跳过、闪耀无「参与挑战」直接退出、好友采粉**端到端成功**：模板命中 0.994 进园→快捷操作→静默采粉成功，逐页扫描/连续失败跳页/ensure_home 兜底均工作)。发现**采粉过慢**，待办优化（见里程碑 40）。

40. **✅ 好友采粉提速优化：多命中模板匹配一次扫描 + 缩短固定等待（AS OF 2026-09-22）**：
   - **问题**：`pollin.scan_marks` 逐带(y 步进 0.03，约 30 次)调用 `locate_template`，而引擎每次做 4 尺度全图 matchTemplate → 一次扫描=120 次全图匹配；好友 30 页 × 每页一次，极慢。且多处固定 sleep 偏大。
   - **改动**：① `ocr_engine.py` 新增 `locate_template_all()`（一次匹配返回全部过阈值局部峰值，跨尺度 NMS 去重，返回 `list[Point]`，region/scale 语义同 locate_template）；② `pollin.py` `scan_marks` 改用 `locate_template_all` 一次取全（保留 y 聚类去重）；③ 缩短固定 sleep：wait_until 轮询 1.5→1.0、back 后 2.5→1.5、切页签 2.5→1.5、关对话框 2.5→1.5、跳页输入 4/2/2→2.5/1.5/1.5、采集收尾 1.5/2.0→1.0/1.5。
   - **验证**：`dev_tools/self_test/test_scan_marks.py` 离线对比新旧逻辑（用真实好友列表截图 `debug/friend_friend_list.png`）——**结果完全一致** `[(987,99),(987,196),(987,391)]`，耗时 **7.53s→0.25s（提速 29.6x）**；`test_template.py` 引擎回归通过；`pollin.py`/`ocr_engine.py` 编译通过。

### 🚧 进行中 / 待确认（实机作业校准）

- **种植模块作业未真正执行**：每日编排里对"一键种植/种植箱"MISS（8s 超时）→ 未进花田 → 浇水/施肥/授粉/收花循环全部空转。编排框架 OK，实机作业动作需校准。

- **离线诊断为有效线索**：`after_home.png` 上 OCR 把「种植箱一键种植」识别为**单一合并块**（box \[930,672,1078,698]，宽 148>90，score 0.82）；`ocr_find` 用严格方式能命中。**MISS 根因疑似与** **`find_text()`** **中"过宽块放大重识别"（宽>90 触发）有关**，需下个会话重点排查（见待办 🔴-1）。

### 🐛 本次会话发现的问题（待修复）

- **（记录，非重点）体力任务右上角误点**：某次测试开局停留在「世界聊天」界面时，清弹窗阶段 `corner` 右上角关闭逻辑连点 (1252,9)/(1245,26)/(1226,33) 5 次（该处为世界聊天入口小圆点），把画面带到世界聊天导致后续找不到「闪耀变身」、循环=0 提前结束。但**未能稳定复现**（另一次开局在齐他界面时全程干净），判断依赖开局画面状态，暂不作为重点任务，仅记录备查。corner 区域见 close\_buttons.json。

- **流程名关键字歧义**：`--flow 种植` 命中先载入的「进入种植界面」(enter\_garden.json) 而非「种植任务」(flow\_plant.json)。`main.py/ocr_engine.main` 用 `key in name` 取第一个，名称重合会选错流程 → 需改"精确名优先"匹配。

- **过期回退坐标**：enter\_garden.json 里「一键种植」回退缓存 (0.7508,0.9514)=(961,685)，已被新采集 (0.784,0.950)=(1004,684) 取代 → 应更新 click\_log / 流程 fallback\_rel。

- **旧流程与测试残留**：`flows/` 混有 `enter_garden/enter_home/login_verify/test_close.json` 与 `diag.py`、`validate_daily.py`、`debug/` 截图，与新的 `flow_*.json` 并存且会干扰 `--flow` 关键字匹配。

### ✅ GitHub 已同步（2026-08-22）

- 仓库：`https://github.com/zjz1/FlowerAutoAssistant`（Public）

- 已推送白名单：`main.py`、`ocr_engine.py`、`ocr_ui.py`、`requirements.txt`、`PROGRESS.md`、`flows/*.json`、`data/click_log.json`、`.gitignore`

- 因规避个人信息/IP风险，仓库级 `.gitignore` 排除了：`.venv/`、`debug/`（游戏截图）、`legacy/`（Unity 解包脚本）、`resource/`（旧模板/素材图）、`__pycache__/`

### 📤 提交 GitHub 方法（知识库 / MAA 工作流）

> 在本目录（`FlowerAutoAssistant/`）用 PowerShell 执行。所有命令不会改动全局/本地 git 配置。

1. **扫描是否含敏感信息**（提交前必做）：

   - 检查 `data/config.json` 是否内置了真实账号数据（如 `target_tail` 应为空 `""` 或由用户自行填写，不内置真实账号尾号）。

   - 检查 `data/click_log.json` 是否有账号类条目（键名或内容含 `195`/`186`/手机号模式/账号 `****` 尾号）。如发现，先脱敏（置空/删除该条目）再提交。

   - 检查是否混入临时/调试产物：`git status` 应只见真正要提交的文件；`data/click_debug/`、`_probe*.png`、`_tmp_*.py` 已被 `.gitignore` 排除。

2. **查看待提交状态**：

   ```powershell
   git status               # 看改动文件
   git diff data/config.json   # 逐一核对 config 差异, 确认无账号
   git log --oneline -3     # 看历史 commit 风格
   git branch -vv           # 确认分支与远程领先/落后
   ```

3. **暂存 + 提交**（身份用 `-c` 内联临时指定，与历史一致 `<GitHub 用户名> <GitHub noreply 邮箱>`；本仓库未落盘全局/本地 user.name/email，直接 `git commit` 会报 `Author identity unknown`）：

   ```powershell
   git add PROGRESS.md webui.py webui.html start_webui.bat data/config.json data/click_log.json
   git -c user.name="<GitHub 用户名>" -c user.email="<GitHub noreply 邮箱>" commit -m "feat: <一句话主题>

   <（可选）详细说明, 分点列出改动, 用空行分隔正文>"
   ```

   - 出现 `LF will be replaced by CRLF` 仅是换行符提示，无害，可忽略。

   - 提交失败时先停下排查：报 `Author identity unknown` 就补上面的 `-c`。

4. **推送**：

   ```powershell
   git push origin main
   ```

   - 推送成功尾部见               `  <旧hash>..<新hash>  main -> main`。

   - 若报 `Recv failure: Connection was reset`（多为临时网络/代理抖动）：提交已在本地（不丢），稍后重跑 `git push origin main` 即可。

   - **绝不** **`git push --force`**，不 `--force-with-lease`，不直接改 `git config`。

5. **验证**：

   ```powershell
   git status              # 工作树干净
   git log --oneline -1    # 最新 commit
   git branch -vv          # main 应显示 up to date
   ```

   - 仓库不纳入版本管理的文件：`.venv/`、`debug/`、`legacy/`、`resource/`、`__pycache__/`（已在 `.gitignore`）。

> ⚠️ 注意：`data/config.json` 的 `target_tail`、`data/click_log.json` 属坐标/配置数据，提交前严格筛查账号类信息；不能确定时先脱敏或暂不提交（讨论后再定）。

***

## 3. 关键按钮相对坐标（来自 click\_log / OCR 采集）

> 相对坐标 = 绝对坐标 ÷ 屏尺寸。屏幕尺寸变化时，`相对×新尺寸` 仍定位正确。

### 家园 / 世界界面

| 按钮       | 绝对          | 相对             |
| -------- | ----------- | -------------- |
| 家园(底部导航) | (1116, 684) | (0.872, 0.950) |
| 种植箱一键种植  | (1004, 684) | (0.784, 0.950) |
| 快捷操作     | (886, 684)  | (0.692, 0.950) |
| 离开       | (1117, 686) | (0.873, 0.953) |
| 园艺店      | (216, 59)   | (0.169, 0.082) |
| 菜单       | (69, 58)    | (0.054, 0.081) |
| 社交(底部导航) | (424, 683)  | (0.331, 0.949) |
| 在线礼包     | (1058, 157) | (0.827, 0.218) |
| 世界(底部导航) | (505, 679)  | (0.398, 0.943) |
| 勇气国花园    | (68, 688)   | (0.053, 0.956) |

### 种植操作界面（点「一键种植」后进入）

| 按钮     | 绝对          | 相对             |
| ------ | ----------- | -------------- |
| 种植(左栏) | (87, 165)   | (0.068, 0.229) |
| 照料(左栏) | (90, 255)   | (0.070, 0.354) |
| 授粉(左栏) | (90, 342)   | (0.070, 0.475) |
| 浇水(右栏) | (1233, 127) | (0.963, 0.176) |
| 施肥(右栏) | (1233, 212) | (0.963, 0.294) |
| 收花(右栏) | (1233, 297) | (0.963, 0.413) |
| 清理(右栏) | (1231, 382) | (0.962, 0.531) |
| 开花(右栏) | (1233, 466) | (0.963, 0.647) |
| 造型种植   | (843, 633)  | (0.658, 0.879) |
| 随机种植   | (1054, 633) | (0.823, 0.879) |

### 无文字图形按钮（颜色特征识别）

- **关闭按钮有"特殊逻辑"注册表**（[data/close\_buttons.json](data/close_buttons.json)），目前**四种**：①「提示」锚点右侧（弹窗式）；②整体画面右上角（种植面板式，region\_rel=\[0.93,0,1.0,0.1]）；③右上角白色圆形（签到面板 `corner_white`）；④在线礼包右上角粉色小圆（`corner_pink_small`）。每条已标注 `scene`/`category`。找关闭按钮时遍历注册表，可后续扩展。

- 原 `corner` 区域 \[0.82,0,1.0,0.18] 过宽会扫到中间偏右的其它粉色图标（如 (1100,89) 处误报、被循环连点），已收窄至 \[0.93,0,1.0,0.1] 消除误报。真实关闭按钮约 (0.973,0.036)。

- 原有"关闭"条目：右上角粉色四瓣花形，绝对 (1245,26)，相对 (0.973, 0.036)。颜色 `hsv_lower=[150,100,100], hsv_upper=[175,255,255], area 100~1000`（该坐标属旧采集，注册表 `corner` 逻辑为当前优先）。

***

## 4. 待办任务（按优先级）

> **权威台账（2026-11-17 起）**：本节保留早期（2026-08/09）历史条目，仅作沿革参考。
> 当前“待实机回归/遗留功能/日志分诊”以 `_collab/inbox/zcode-developing/`
> 的 **C 类（待实机回归）/ B 类（遗留观察）/ D 类（日志分诊）** 为唯一权威清单；
> 新增待办请写入对应台账，并在本节只保留指向说明，避免两处漂移。

### 🔴 高优先级（下一步）

- [x] **修正流程名匹配歧义**（**已修** — 2026-10-01 复核）：`select_flow`（[`ocr_engine.py`](ocr_engine.py#L1820-L1833)）现为“先精确名匹配（`name == key`），再关键字子串匹配”，`--flow 种植` 不再误选「进入种植界面」。`main.py` 与 `ocr_engine.main` 共用该函数。原 2026-09-23「仍未修」结论已过期。

- [ ] **修复「一键种植」MISS 根因**（影响面已收窄）：排查 `find_text()` 的"过宽块放大重识别"逻辑（宽>90 触发）对合并块「种植箱一键种植」的处理。离线证据：`after_home.png` 上该块 score0.82、`ocr_find`严格能命中，但补点后仍 MISS。可临时把 90 阈值调大 / 关闭合并块重识别 / 改用 exact 匹配验证。**注**：当前 [`flow_plant.json`](flows/flow_plant.json) 只点「家园」，一键种植已不在编排路径上，该 bug 只影响手动单跑，可与「花田作业」开发一起处理。

- [x] **更新过期回退坐标**（2026-09-23 核对完成）：全项目已无 `0.7508`；`data/click_log.json` 已是 (0.784, …)；旧流程 `enter_garden.json` 早已删除，无需同步。

- [x] **清理干扰文件**：`flows/` 已确认仅剩 `daily.json`+`flow_*.json`（enter\_garden/enter\_home/login\_verify/test\_close 早前已删）；根目录 `diag.py`/`validate_daily.py`/`debug/` 已不存在；本次删除根目录残留临时调试截图 `debug_menu_frame.png`、`debug_now.png`。`git status` 工作树干净。

- [ ] **种植花田作业（浇水/施肥/授粉/收花）待开发**：`flow_plant.json` 现仅"点家园"，[`docs/FLOWS.md`](docs/FLOWS.md) §3 已记为待开发。原「校准后重跑 `main.py --flow 每日` 验证种植作业真实执行（浇水/施肥/收花）」与实况不符（编排中无该作业），已按此更正。

### 🟠 中优先级

- [ ] **优化「切换账号」按钮识别 + 减少误触右上角灰色按钮与删除账号按钮**（`flow_startup.json` 可选切换账号，见里程碑1）：
  - **① 切换账号按钮识别优化**：该钮为"灰色向下折角、无文字"，当前靠锚点偏移 + HSV 颜色特征定位（[`locate_anchor_color()`](ocr_engine.py) + 账号文本 `****` 锚点 +351px）。需优化其识别稳定性（颜色阈值/锚点偏移的容差、region 收窄防干扰块），减少脱敏/截断账号块导致的定位偏移。

  - **② 减少误触右上角灰色按钮**：点击「切换账号」展开账号列表后，列表/界面右上角可能存在灰色功能按钮（关闭列表/账号管理类）；`click_rel`/`click_text` 定位偏右时可能误触。建议在点击前或展开后用 `region_rel` 明确避开右上角区域，或对这类"无文字灰色按钮"做专项规避。

  - **③ 减少误触「删除账号」按钮**：`click_account_tail` 目前 `region_rel=[0.45,0.35,0.58,0.56]` 圈定账号列表，但①账号条目可能被 OCR 成"账号文本 + 删除按钮"的合并块，`best["center"]` 点整块中心会落在删除钮上；②region 若偏大致带进右侧删除列。建议：账号块匹配时排除含"删除/删"字样块、点击点取账号文本左侧/中部而非整块中心、并把 region 进一步收窄避让删除列与右上角。**（误触删除有账号风险，需谨慎处理）**

- [x] **闪耀委托挑战·完整整轮实机回归**（原 `flow_shine.json`，里程碑33）：✅ 2026-08-30 实测 `config.enable_shine=true` + `--flow 闪耀委托挑战 --loop 1` 退出码0——navigate 进家族活动→闪耀委托挑战→loop\_text「参与挑战」连刷 **8 轮全通**（参与→推荐搭配→我换好了→确认→循环），达 max\_loop=8 上限后自然退出→右上角关闭。测试后已恢复 enable\_shine=false。⚠️ 注意 8 轮为 max\_loop 守卫上限而非按钮消失，若需耗尽当日次数可调大 max\_loop。**归属变更（里程碑44）**：`flow_shine.json` 已删除，该功能并入 [`flows/flow_social.json`](flows/flow_social.json) §4.1.2，复现命令改为 `--flow 社交`。

- [x] **实机验证 retry\_loop 其余 2 处**（里程碑 26/里程碑28 记录；功能1、功能2 已验证）：逐一跑 `--flow` 复核 `${mark}` 目标命中 / 脱困重试 / 后段逻辑。**2026-09-23 复核：4/4 全部实机通过，本项关闭。**
  - [x] **领取奖励·功能1 claim\_online**（`flow_claim.json` 功能1，本轮新增 retry\_loop）：`--flow 领取奖励` 实机跑通——retry\_loop 第1轮命中「在线礼包」(1058,155)→抽奖耗尽 N:3→2→1→时间礼包领取 50分钟档(cur (0.166,0.692))→关面板 corner\_pink\_small(1105,97)。✅ 2026-08-23

  - [x] **领取奖励·功能2 claim\_party**：`--flow 领取奖励` 实机跑通（合一后回归）——retry\_loop 家园(1115,684)→菜单(68,58)→`花灵派对`(237,542) mark命中；`if_text('时长礼包')` MISS→兜底(67,306)；`loop_text('领取')` 连续领 **6 个**(352,337/639,338/926,338/351,600/639,600/926,600)，每项→恭喜获得→关闭，全部领完按钮消失→关面板 corner\_pink\_small(1108,80)。✅ 2026-08-23（验证时 config.claim\_online 已置 true 实机测试）

  - [x] **体力·闪耀变身**（`flow_energy.json`）目标=「闪耀变身」(mark)，导航=菜单/家园，后段 loop\_fraction 速通循环。`--flow 体力` 实机跑通——从随机页面起跑，retry\_loop 第3轮命中「闪耀变身」(134,449) mark（前2轮菜单弹窗内无该钮，脱困后回到能见左侧快捷栏画面）；loop\_fraction 读数 a=570/600→1、a=47/100→2、取 min=1；once 光偶像(65,390)→速通(1046,643)→确定(636,464)→结算确认(817,618)。✅ 2026-08-24

  - [x] **社交·家族活动/摇钱树浇水**（`flow_social.json`）目标=「家族活动」(mark)，导航=社交/家族(嵌套)，后段摇钱树浇水（含 10 分钟冷却 + store\_fraction 计次）。`--flow 社交` 实机跑通——从体力任务残留画面起跑，前2轮全 MISS 脱困 close 回主界面，第3轮 社交(423,683)→家族(422,595)→家族活动(98,329) mark 命中→进入；if\_fraction 读「0/3」a\<b TRUE→浇水(1085,495)→关奖励(640,676)→store\_fraction water\_count=1→右上关闭(1200,90)。✅ 2026-08-24

- [ ] **每日礼包（在线礼包）进入方式重构**（2026-08-24 实机确认）：每日礼包**已领取时主界面不显示「在线礼包」按钮**，现行 `flow_claim` 功能1 retry\_loop 对此盲跳——3 轮「在线礼包」MISS 后仍脱困连点 close(corner/corner\_white/corner\_pink\_small)，既白白点改知识库，又把画面带离主界面，累及后续功能2（连「菜单」都 MISS）。现行逻辑"够用"，**暂不改动**；重构思路：入口不可见 → 判定"今日已领完" → 直接跳过该功能，不脱困、不点 close。

- [x] **✅ 方案②：点击位置"立体化分级 + 均值 + 偏差复核"加固定位**（2026-08-27 已实现，见里程碑 30）：按钮按定位方式分级（`method`: ocr/color 整体相对坐标 / anchor 锚点-像素偏移 / fallback），`_log_click` 仅对 ocr/color 命中按场景累积位置样本求运行均值（`mean_rel`+`sample_n`，anchor/fallback 不混入）；`click_text` OCR 命中与该场景均值偏差 > `BIAS_MAX_PX=60px` 判为可疑 → 二次精细处理（局部放大 2x 重识别校准子块）；OCR 全 miss 回退时优先**均值点补齐**。

- [ ] `main.py` 主程序入口：参数化（adb 地址、流程选择、循环次数/无限）、日志、状态反馈

- [ ] 循环机制：流程结束后自动回到起点反复执行至手动停止

- [ ] 界面状态感知：识别当前所处界面（家园/种植/登录），决定下一动作

### 🟢 低优先级 / 后续扩展

- [ ] 更多任务：施肥、领奖、社交、收花批量（跨模块动作深度联动）

- [ ] 颜色特征按钮扩展：如登录页"点击进入游戏"等无/弱文字元素

- [x] ~~安装 git 做正式版本控制~~（已同步 GitHub，见第 2 节）

- [ ] README.md 完善（补模块化编排说明）

***

## 5. 关键文件清单

| 文件                        | 作用                                                                                                                                               |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `ocr_ui.py`               | RapidOCR 单例：`ocr_image` / `ocr_find`（文字→块，含 center/score）                                                                                        |
| `ocr_engine.py`           | 核心引擎：连接/截图/OCR定位/颜色定位/点击/相对坐标/知识库回退/界面采集/关闭按钮遍历/区域文本判断/流程执行（CLI: `--flow`, `--collect`, `--list`, `--close-test`, `--add-close`, `--ocr-screen`） |
| `data/click_log.json`     | **按钮知识库**（version2 两层嵌套 `scenes: {场景: {按钮: {记录, category}}}`）：按钮名→相对/绝对坐标、识别方式(ocr/color/fallback)、类别与场景分组（自动积累，兼容旧扁平格式加载）                       |
| `data/close_buttons.json` | **关闭按钮-特殊逻辑注册表**：`corner`/`anchor_color`/`corner_white`/`corner_pink_small` 关闭按钮定位逻辑（带 scene/category），可扩展                                       |
| `flows/*.json`            | 数据驱动流程定义（`type: wait_text/click_text/click_rel/sleep/close_dialog/if_text/if_fraction/loop_fraction/loop_times`）                                 |
| `flows/daily.json`        | **编排**：按序调度 8 大模块（**startup→signin→plant→social→energy→daily→claim→idle**，2026-09-23 按文件实况校正），全部 `required:false`+`on_fail:skip`（单模块失败只跳过，不终止整轮）                                           |
| `flows/flow_*.json`       | 各模块流程：startup/signin/plant/**energy**/daily\_task/social/idle/claim。**已废止**：`flow_shine.json`（里程碑44 删除，闪耀委托挑战并入 `flow_social.json` §4.1.2）、`flow_party.json`（早前合一进 `flow_claim.json` 功能2）                                                                        |
| `legacy/`                 | 已弃用的旧 MAA 模板路线 & Unity 解包脚本**备份**（不参与运行）。**2026-12-13 已移出仓库**，归档到工作区 `_backup/20261213/repo/legacy/` |
| `.gitignore`（项目根）         | 已忽略 `.venv/`、`debug/`、`legacy/`、`__pycache__/` 等                                                                                                 |
| ✅ `flows/` 已清理            | 仅剩 `daily.json`+`flow_*.json`，无旧流程残留（enter\_garden\~test\_close 等已删，diag.py/validate\_daily.py/debug/ 已不存在，根目录临时调试截图已清）                          |

### 运行环境（务必用 venv）

- 系统 `python`(3.13) 无依赖 → **必须用** **`.\.venv\Scripts\python.exe`**。

- 实机模拟器：`127.0.0.1:16384`，adb=`D:\Program Files\Netease\MuMu\nx_main\adb.exe`。

- 常用命令（`cwd`=FlowerAutoAssistant/）：`.\.venv\Scripts\python.exe main.py --flow 每日 --loop 1`（单轮）`/ --list`（列流程）/ `--collect`（采集界面写知识库，在 ocr\_engine.py）。

***

## 6. 技术要点 / 避坑记录

- **MaaFw 是全新 API**（`maa` 包），非老版 `maa-core`。新版用 `Spawn → Future → tasker = Asst(role=App)`，连接、截图通过 `tasker.controller` / Toolkit。

- **关 OCREngine 单例**：`OCR_ENGINE` 实例全局复用，避免多进程反复加载模型（每次新进程 still 触发权限，应尽量同一进程内循环）。

- **相对坐标是核心**：所有定位最终转归一化相对坐标，屏幕尺寸变化不失效。

- **颜色识别**用于无文字图形按钮（如关闭）：HSV 过滤 + 连通区域取最大连通块。

- **点击即记录**：`click_text` 成功后自动 `_log_click` 写回 click\_log，知识库随使用增长。

- **合并文字块 <-> find\_text 冲突**：OCR 常把相邻按钮合并成一个块（如「种植箱一键种植」宽 148>90），`find_text()` 会触发"过宽块放大 2x 重识别"，可能反而丢命中 → 这是「一键种植」MISS 的疑似根因，改造后务必回归测试。

- **OCR 合并「菜单/奇妙花宝」⚠️（2026-08-23 已查根因）**：记录帧 `debug_menu_frame.png` 在任意参数下本就能分开两块；实时帧偶发合并是因**半透明按钮背后的背景变化**导致检测框粘为一个宽块，而 `ocr_find` 用**子串匹配**(`"菜单" in "菜单奇妙花宝"`)+**点整块中心** → 误点邻钮。**第 1 层修复已落地**：`ocr_ui.get_engine()` 单例初始化改为 `det_use_dilation=False` + `det_thresh=0.2`+`det_box_thresh=0.3`+`det_unclip_ratio=1.4`，从检测源减少膨胀粘连（传 `det_*` 参数时该库强制读 `det_model_path`，须显式传 `None` 沿用默认模型路径）。**第 2 层待实机验证**：若仍粘连，`click_text` 对"过宽合并块"按横轴分段分别重识别、取真正含关键字的子段点击，而非点整块中心。勿用"字符在块内占比"估算位置（不可靠）。

- **`--flow`** **名称匹配歧义**（**已修**，见 §4）：`select_flow` 已改为“精确名优先（`name == key`），子串次之”（`ocr_engine.py` L1820）。

- **运行依赖在 venv**：系统 python 无 numpy/maa → 一律用 `.\.venv\Scripts\python.exe`（其他终端也一样）。

- **PowerShell 重定向会破坏二进制 PNG**：`exec-out screencap` 输出必须用 Python `subprocess` 捕获原始字节，勿用 `>` 或管道。

- ~~MAA 模板匹配路线已废弃~~：原 4 个模板（quick\_ops/plant\_box/one\_click/map）与 `daily.json` 属旧方案，不再使用（备份在 legacy）。

---
## 2026-09-17 · 好友采粉-捕捉脚本三通道（workbench 暂存）
- **(恢复)好友采粉捕捉脚本** `workbench/capture_friend_pollin.py`：三通道①颜色(HSV 绿圈, 实测 HSV≈(47,82,170), x≈985)②模板(MAA 多尺度 `TM_CCOEFF_NORMED`+mask)③OCR(一键采粉/快捷操作)。含 SFT 监督比对接口(`load_gt_rect` 读 jsonl 人工 rect→命中率)。
- **实测结论**：纯颜色通道在粉紫 UI 上不可靠(图标白芯使绿成"环"、圆度<0.45 枚举卡掉；背景海滩绿噪)，已降为回退通道；**主打模板通道**。
- **MAA 匹配实测退化 inf**：当前模板 `friend_pollin.png` 是旧源误裁(尺寸 37×37 掩膜有效区过小→CCOEFF 除零 inf)，**必须用方案A新提交的绑定截图重裁模板**才能验证算法。
- **WebUI 8765 曾堆 4 个旧实例**导致方案A(shot 落盘)不生效；已清掉全部 PID 统一以当前 `webui.py` 单实例重启(PID 41792)。方案A现在会 `data/annot_shots/{annotation_id}.png` 落盘。
- **tpltool 画笔 UX 修**：画笔由"散点"改为**连续半透明红色粗描边**(线宽=brushR 图元px、随缩放放大、圆头圆角、远距自动断笔)；`addPtTo` 采样间距阈值放宽(1.0/brushR*0.4)；描边轮廓拖动实时细绿线。F5 生效。
- **MAA 模板通道验证通过**：修复 `maa_match()` NMS 的 `all()`空真 bug → 改用 `any()` 并过滤非有限(inf/nan)分数；用方案A绑定截图 `data/annot_shots/ann_1_44654.png` 生成的**干净模板/mask(30×28)** 复跑，检出 **3 个绿色可采粉图标**(score 0.92~1.0，abs(987,196)/abs(987,293)/abs(987,488))，叠加图 `debug/pollin_detect.png` 确认无漏检无误检(无敌莉莉丝/ノ姒淡洳夢/伊一) → **验证通过可并入 `flow_social.json`**。
- **tpltool 画笔"大像素"根因+修复（第3轮）**：根因是在高分屏(Windows显示缩放>100%, devicePixelRatio>1)下画布背板未乘 DPR，浏览器把整幅位图(含半透明矢量笔触)+`image-rendering:pixelated` 就近放大成"几个大方块像素"。修复：`applyZoom` 背板尺寸乘 `DPR`、绘制 `setTransform(scale*DPR,...)`、`brushPoly` 每顶点补画等径圆点保证圆头笔触、笔径仍按截图分辨率归一化 `brushIm()=round(brushR*fullH/720)`；删除死代码 `dot()`。node --check 通过。用户 Ctrl+F5 硬刷后试画验证。
- **待办(进行中)**：用户 Ctrl+F5 后按方案A 用新画笔重描校验(可采粉/进家园/一键采粉键) → 若可采粉图标定位达标识可并 `flow_social.json` → 再并 WebUI 子面板。勿忘挂账项:种植"一键种植/种植箱"MISS、在线礼包 A2 关闭钮补采。

---
## 2026-09-22 · 好友采粉实机校验 + 复核污染修复（里程碑 41）
- **if_time 时间窗口（补录上会话实现）**：`ocr_engine.py` 新增 `if_time` 步骤类型（1376-1388 行，按本地小时判断窗口，支持跨天）；`flows/flow_social.json` 闪耀委托挑战段外包 `if_time {from:10,to:21}`。**实机验证（3 时）**：不在 [10,21] → 闪耀段整体跳过，不影响其它模块。
- **🔴 复核场景污染根因（本会话最核心 bug）**：好友"岁岁"花园内完成家族活动后，close_family 关面板但 `_scene` 仍为「家族活动界面」；该场景 `scenes["家族活动界面"]["离开"]` 被误录到左上角 rel [0.2071,0.1778]（2026-09-22 01:31 录得），`_entry_for("离开")` 取到该条目，把正确 OCR 命中 (1115,686)（rel 0.871,0.953）判为**误命中** → 回退点 (265,128) 错位 → ensure_home 死循环卡 75s。
  - **修复①（数据清理）**：删除 click_log.json 中 `scenes["家族活动界面"]["离开"]` 误录条目。
  - **修复②（代码加固）**：`pollin.py:leave_garden` 主路径改为**底部栏区域限定**直接定位「离开」（region [0.70,0.88,1.0,1.0]）并 `click_abs`，不依赖场景缓存复核；`click_text` 仅作兜底。
- **`家族` mean_rel 污染重置**：`scenes["家族活动界面"]["家族"]` 均值被 4 个坏样本污染为 [0.1176,0.2785]（曾致复核偏差 479px）→ 重置为 rel 本身 [0.3297,0.825]（sample_n 1）。
- **pollin.py 三处修复（全部实机验证通过）**：
  ① **进园「点-等-重试」**（`collect_one` 376-412 行）：模拟器输入延迟/积压可达数十秒，单次点击常被吞（实测多次 75s 超时）→ 改为 3 次循环「点→wait_until 45s→2s 宽限→复查」，点后若仍在列表视为点击被吞继续重试；未进园未在列表则存诊断图 `debug/_enter_garden_fail.png` 并退出由外层重开列表。
  ② **离开底部栏定位**（`leave_garden` 171-189 行）：见上「修复②」。
  ③ **假标记槽位跳过**（`run_category` 484-518 行）：进园失败/无粉的行 `failed.add(target[2])` 本页不再重采只继续看其它标记，避免整页被跳过丢真实标记；删除死变量 `retried`。
- **假标记根因确认**：绿花模板 `friend_pollin.png` 会**误匹配绿色家园图标本身**（绿色圆底+白色房屋图案，score 0.994，出现在每页底部槽位如 (987,585)）；点其偏移坐标 (965,615) 无效。实机：假标记一次 fail 后直接翻页，不再整页二次重试。
- **系统邮件对话框阻塞处理**：第二轮跑时弹出「花香垂钓返还结算」邮件（未读邮件通知），ensure_home 无法识别（back 关不掉整屏）→ `dev_tools/explore/probe_close_mail.py` 白色连通块定位：右上角 X (1030,67) 关详情、(1128,81) 关列表。
- **端到端验证结果**：`编排结束: ok=1 skip=0 fail=0`；好友采粉**采到 4 次**（第7页1个+第8页3个），密友 0；假标记快速跳过；翻页全流程（跳转对话框+数字键盘）正常；if_time 3 时→闪耀跳过。收尾瑕疵：模拟器停在好友列表（`回自己家园 -> False`），下次运行 ensure_home 自动处理，不影响 ok 结果。

## 2026-09-22 · 停用返回键 + 项目清理（里程碑 42）
- **停用返回键**：小花仙里 Android 返回键无效（整屏面板关不掉，实测邮件对话框/家族面板 back 均无效）。
  - `pollin.py`：`ensure_home` 两处 `eng.back()` 兜底改为 `click_top_right_close()`（新增辅助：右上角关闭区依次试 close_family/close_corner_pink/close_online_small/close_signin 模板，未命中则点区域中心）。
  - `webui.py` + `webui.html`：手动「返回键」按钮及 `/api/back` 路由、_POST_ROUTES 白名单、`_back()` 方法全部删除。
  - 保留 `dev_tools`/`workbench` 调试脚本内的 back（仅调试非主干）。
- **项目清理（用户确认范围：归档 workbench、清理 data/click_debug、清理 debug 临时截图与日志）**：
  - `workbench/` → 归档副本到 `dev_tools/explore/pollin_workbench/`（含 template/ 子目录，内部相对路径失效不影响，作历史存档；原 workbench 目录按用户决定保留）。
  - `data/click_debug/`：42 个 test 模式点击存图全部删除（引擎运行时按需重建）。
  - `debug/`：删除 96 个临时截图/日志（含 _probe*/_repro*/_nav*/_a4*/icon_*/contour_* 调试图），**保留 `friend_friend_list.png`**（test_scan_marks/capture_friend_pollin/overlay_annotation 引用）。
  - 注：`debug/maafw.log` 被运行中 MaaFw 进程占用无法删除，引擎释放后可再删。
- **备份与缓存整理（里程碑 43）**：
  - **备份归档到备份区**（上级 git 根目录，与既有备份同区）：`FlowerAutoAssistant_templates.zip` → `e:\my_project\trae project\6a87d545e1df38ada361ca1c\`。备份区现含 3 个稳定可恢复版本：`_backup_premerge_20260921.zip`（合并前全量）、`FlowerAutoAssistant_handoff.zip`（接手版）、`FlowerAutoAssistant_templates.zip`（模板资源集）。
  - **清理 `__pycache__`**（字节码缓存，可自动重建）：主目录 `FlowerAutoAssistant/__pycache__`、`workbench/__pycache__`、`dev_tools/explore/pollin_workbench/__pycache__` 全部删除。
  - **保留 `.venv/`**：虚拟环境内部 `__pycache__` 及依赖为运行必需，不清理。
  - 说明：本次清理仅涉及备份与缓存，`__pycache__` 删除后 Python 运行时自动重建，不影响运行。

## 2026-09-22 · 社交结构重构 + 领取奖励 7.3 奇妙花宝（里程碑 44）
- **社交任务结构重构**（flow_social.json + FLOWS.md 同步，用户给定三级结构）：
  - 4.1 家族活动：4.1.1 摇钱树浇水（已实现）/ 4.1.2 闪耀委托挑战（enable_shine + if_time 10-21点）/ 4.1.3 矿洞探险礼包（占位 enable_mine=false）/ 4.1.4 守望兔子（占位 enable_rabbit=false）。
  - 4.2 好友采粉（enable_pollin，friend_pollin 闭环）。
  - 4.3 社区点赞（占位 enable_like=false）。
  - 占位实现：`if_config(key, value=false)` + 空流程，config 未定义该 key 时走 else 空分支跳过，不报错不空转；`_note` 字段作纯注释供阅读，引擎不读取。
  - 矿洞/守望/社区开关**未**加入 config.json 与 WebUI（用户决定：后续开发时再处理）。
- **引擎新增 `if_color_count` 步骤类型**（7.3 需要）：按 HSV 颜色统计连通域个数，与阈值比较（默认 `n<threshold`）决定 then/else；配套新增 `count_color()` 工具方法（HSV 过滤 + connectedComponents 统计，返回个数而非最大块中心）。
- **领取奖励 7.3 奇妙花宝（claim_hb 开关，初步开发）**（flow_claim.json）：
  - 点「家园」→ 点「奇妙花宝」→ 点「奇妙特权」→ `if_color_count` 统计已领取绿色勾号数，`<3` 则 `loop_text('领', max_loop=8)` 点领并 `if_text('恭喜获得')` 关闭弹窗，满 3 个跳过 → close_dialog。
  - ⚠ **待实机校准**：绿色勾号 HSV 阈值当前用通用绿 [35,40,40]-[85,255,255]，需定标；「奇妙花宝/奇妙特权」入口坐标与底部「领」按钮文字是否稳定待验。
  - FLOWS.md 已加 7.3 节及步骤类型说明。
- 编译校验：flow_claim.json / flow_social.json JSON 合法，ocr_engine.py 语法 OK 且 OCREngine 可导入，count_color 方法存在。
- **新增 `docs/DEV_PROMPT.md`**（继续开发提示词）：含开工口令（指定必读文件顺序）、JSON 任务链核心原则、最新功能结构、硬性约束/踩坑清单、PowerShell+venv 常用命令、交付规范。下次交给 AI 继续开发时复述其中的「交给 AI 的口令」整段即可。

## 2026-09-23 · 文档同步整理（里程碑 45）

> 本轮为**只读核对 + 文档同步**（用户选定范围），**未改任何代码/flow/数据坐标**；仅改 `PROGRESS.md`、`HANDOFF.md`、`data/config.json` / `data/config.example.json` 的注释文本。

- **核对方法**：逐项对比文档声明与文件实况（flows/data/目录树、git HEAD 与工作区差异、`config.json` 开关值）。
- **已同步（本轮改动）**：
  1. **§4 待办校正**：「更新过期回退坐标 (0.7508→0.784)」→ 勾选（全项目已无 `0.7508`，click_log 已是 0.784，旧流程 `enter_garden.json` 早已删除）；「修正 `--flow` 名称匹配歧义」标注为**当前唯一确认未修的代码缺陷**（`select_flow` 仍 `key in name`）；「一键种植 MISS」标注**影响面收窄**（`flow_plant` 现仅点家园）；「实机验证 retry_loop」标为 **4/4 全通过、关闭**；原「重跑 --flow 每日 验证种植作业」与实况不符 → 改为「种植花田作业待开发」。
  2. **§5 文件清单校正**：`daily.json` 模块顺序改为**文件实况** `startup→signin→plant→social→energy→daily→claim→idle`（原写 energy 在 social 前，且漏记全部 `required:false`）；`flow_shine.json` / `flow_party.json` 标注**已废止**及归属（并入 `flow_social` §4.1.2 / `flow_claim` 功能2）。
  3. **`config.json` / `config.example.json` 注释**：`enable_shine` 说明由「流程 flow_shine.json 内用 if_config 读取」改为「flow_social.json §4.1.2 内读取（原 flow_shine.json 已于里程碑44 并入并删除）」。
  4. **`HANDOFF.md`**：顶部标注为 **2026-09-19 历史快照、已被 `docs/DEV_PROMPT.md` 取代**（开工以 PROGRESS + DEV_PROMPT 为准）；§6 / §9 各加一行 **2026-09-23 状态更新**（哪些挂账项仍开放、哪些已解决）。
- **核对结论：与文档一致、无需改动**：`docs/FLOWS.md` §0 编排顺序与 §4.1.2 归属、`README.md` 模块表顺序、`docs/DEV_PROMPT.md` 功能结构——均已与代码一致。
- **⚠️ 本轮发现、未处理（留给后续决策）**：
  1. **git 未提交**：HEAD 停在 `0e61c34`（2026-09-19），里程碑 41–44 的全部改动未 commit（`docs/`、`pollin.py`、`workbench/`、`dev_tools/*` 仍 untracked）。
  2. **`data/config.json` 已被 git 跟踪且在 HEAD 中**，其 `target_tail: "61"` 已随历史 push 到 GitHub；`.gitignore` 后补的 `data/config.json` 规则对**已跟踪文件无效**（与第 2 节"不得内置真实账号尾号"自相矛盾）。
  3. **`enable_shine` 当前为 `true`**，与里程碑33"测试后已恢复 false"不符；`enable_switch` 亦为 `true`。
  4. **备份区路径失效**：里程碑43 称备份已归档到 `e:\my_project\trae project\6a87d545e1df38ada361ca1c\`，该目录**现不存在**；3 个备份 zip（含 181MB `_backup_premerge_20260921.zip`）现留在 `FAA_basis\` 根。
  5. **目录冗余**：`FAA_basis\_stage_faa\`（2026-09-17 整项目旧副本）、失效 `_compare.py`（指向两个已不存在的路径）、`workbench/` 与 `dev_tools/explore/pollin_workbench/` 内容重复、3 处 `__pycache__`、`data/` 混放标注截图与证据图、`config/maa_option.json` 与 `resource/template/` 3 个 GBK 乱码名文件属旧 MAA 路线残留。

## 2026-09-23 · 7.3 奇妙花宝实机验证 + 采集优先级规则（里程碑 46）

- **采集优先级规则确立（用户提出并确认有效，已写入 `docs/DEV_PROMPT.md` 硬性约束）**：实机验证/采集一律**先执行功能代码**（`main.py --flow <模块>`；只看某段时用 `if_config` 开关隔离其它段），由引擎日志定位失败/卡住的**那一步**；**仅当功能代码确实无法执行**时才对该步做定向采集（截图 + `--ocr-screen` + HSV）。禁止一上来就逐层手动点击采集——本例一次运行即暴露入口文字不存在，而人工采集需先逛一遍界面才可能发现。
- **验证过程**：① 临时置 `config.claim_hb=true` 跑 `main.py --flow 领取奖励`（7.1 通过 → 7.2 自旋 → 手动停止）；② 改用隔离法（`claim_online=false`/`claim_party=false` 只留 `claim_hb`）重跑，日志见 `workbench/hb_run1.log` / `hb_run2.log`。
- **7.3 实机结果（真实失败点）**：
  1. `click_text['家园']` → OCR MISS，走缓存回退 (0.8711,0.95)，点击成功；
  2. `click_text['奇妙花宝']` → **MISS**（当前家园/世界画面无此文字）；
  3. `click_text['奇妙特权']` → **MISS**；
  4. `if_color_count` 绿色块数=**2** < 3 → TRUE —— **未进入任何面板时就已返回 2**，证明「通用绿 HSV + 全图统计」无区分度；
  5. `loop_text['领']` 在**残留的花灵派对面板**上命中 (339,337) 并触发「恭喜获得」→ 证明入口失败后流程**不中止、继续在错误界面误点**（`click_text` fail 只打日志）。
  → 结论：7.3 的入口假设「家园→奇妙花宝→奇妙特权」与实况不符，**须先采集真实入口**；勾号计数须加区域限定 + 实测 HSV 定标。
- **新发现共性缺陷（同时影响 7.2 / 7.3）**：**场景均值复核把真实命中判为误命中**。`领`/`领取` 属「多按钮同名文本」，场景均值（往往仅 1 个样本）不构成有效锚点。日志原文：`[复核] 领 OCR命中(627,338) 与场景均值(0.265,0.468) 偏差289px > 60px … 超硬阈值 180px … 判为误命中` → 弃用后走缓存回退反复点同一坐标 (338,337)；7.2 因此连续 5+ 次空点自旋。**待修方向**：同名多按钮文本跳过场景均值复核，或改用 `region_rel` 限定定位（需给 `click_text` 步骤补 `region_rel` 支持——引擎已有 `locate(region_rel)`）。
- **⚠️ 知识库污染（已清理，2026-09-23）**：两轮运行以 `scene=未分类` 写入 7 条记录（在线礼包 / 弹窗关闭 / 家园 / 菜单 / 花灵派对 / close_online_small.png / 领）。清理动作：① 删除本轮新建的垃圾条目「领」（来自错误界面误点，会成为误导性回退锚点 → 未分类 30→29 条）；② 按写入公式 `mean_new=(mean_old*n_old+rel)/(n_old+1)` **反解复原**被均值累积拉偏的 5 条（家园 均值0.8716→0.8715/样本5→4；菜单 0.081→0.0811/7→6；在线礼包 0.8264→0.8263/5→4；花灵派对 0.7525→0.7524/7→6；弹窗关闭 均值(0.9136,0.0989)→(0.9119,0.0979)/46→41）；③ 还原 `close_online_small.png` 被 fallback 覆盖的 rel → [0.8633,0.1347]。JSON 校验通过。
- **新增工具**：`workbench/probe_hb.py`（分步探针：`--click rX,rY` 点击后 dump OCR+框体、`--hsv` 绿色连通域采样、`--crop x1,y1,x2,y2[,scale]` 局部放大）；本轮配置改动：`data/config.json` 增加 `claim_hb`（测完已回落 **false**），`data/config.example.json` 同步补 `claim_hb: false`。
- **下一步**：① 采集「奇妙花宝」真实入口（等用户给入口线索后验证）；② 修同名多按钮文本框的复核误杀；③ 定标绿色勾号 HSV + 区域；④ 入口跑通后回写 flow_claim + 开关 + WebUI 子面板 + FLOWS.md。

## 2026-09-26 · 7.3 入口定位 + 点击链路验证（里程碑 47）

- **点击功能确认有效（用户提出"是否点击无效"的疑问，已用本体代码证伪）**：单次 `click_text['家园']` 后**场景完全不变**（仍在古灵仙地，NPC 聊天文字在变→画面是活的）；**同一坐标连点第 2 次即生效**进入家园。→ 印证「点击会被吞、必须点-等-重试」，**禁止用单次点击判死活**。验证方式：本体 `run_steps([{type:click_text}])` + 关键字监视（`workbench/probe_hb.py --text 家园 --retry 4 --watch 奇妙花宝,快捷操作,种植箱,离开`）。
- **入口链确认（用户提供线索 + 实机验证）**：① 先进**家园界面** → ② 界面顶部工具栏「**奇妙花宝**」**rel(0.1125,0.0819) abs(144,59)**（OCR s0.79，紧邻「菜单」(0.0523,0.0806) 右侧；同行还有 园艺店(0.1688,0.0819)/访客(0.2281,0.0819)）→ ③ 打开「奇妙花宝」界面（左上粉色飘带标题、右上**粉色 X**、左侧竖排 3 页签）→ ④ 左侧页签「**奇妙特权**」**rel(0.0961,0.5319) abs(123,383)**（带红色「!」角标→有可领）。另两页签：限时充值(0.0938,0.2139)、花神之契(0.0953,0.3736)；底部档位 1/3/6/12 个月 (0.2602/0.3547/0.4969/0.7805, 0.926)；「前往充值」(0.9164,0.8903)。
- **⚠️ 同名歧义（必须防，本轮实机亲历）**：家园界面会浮出**同名的「奇妙花宝」充值/活动面板**（左上标题同为「奇妙花宝」）。本轮该面板恰在最前时，引擎 OCR 取到的是**面板标题 (69,26)** 而非家园入口 (144,59)——复核已报「偏差82px > 60px」但仍「沿用 OCR 命中」并点击。→ **7.3 入口必须做区域限定/位置校验**（如限定顶部工具栏区 `region_rel` [0,0,1,0.12]、或要求命中 rel≈0.1125±0.02），否则弹窗遮罩下必点错。这是第 4 节待办「流程名匹配歧义」的同类实例（同名不同位置）。
- **绿色勾号形态（初步实拍）**：**绿底 + 白色对勾的圆形徽章**；「限时充值」页在底部 4 个档位节点上各 1 个（约 abs (331,587)/(444,587)/(625,587)/(994,587)）。因为画面绿植/绿色元素极多（本轮全图泛绿命中 48 个连通域、最大 1850px），**勾号计数必须 region 限定 + 按徽章底色实测 HSV 定标**——里程碑46 已证「未进面板时泛绿计数=2」，通用阈值零区分度。「奇妙特权」页内的勾号形态待采集。
- **引擎 OCR 阈值疑点**：`click_text['家园']` 报「未OCR到」走缓存回退，但**同帧**我的全图 dump 能看到「家园」s0.63；本体 `find_text` 阈值把 s0.63 判为未命中。本轮低分命中频发（世界 0.52/0.67、家园 0.63、奇妙花宝 0.77/0.79）→ **待确认阈值是否偏高**（影响所有 OCR 步骤）。
- **工具增强**：`workbench/probe_hb.py` 新增 `--text`（走本体 `run_steps` 的 click_text，与 flows 完全同一代码路径）、`--retry N`（点-等-重试）、`--watch`（关键字判定场景是否真的切换）。
- **污染清理**：本轮测试又写入 `未分类`（家园 样本+1；奇妙花宝 误点面板标题写进 (0.0539,0.0361)）→ 已复原（家园 样本8→7、均值回 [0.8715,0.9504]；奇妙花宝 回 rel/mean [0.1125,0.0819] 样本1）；JSON 校验通过。
- **7.3 文字版流程 v2（修正入口后）**：
  1. 守卫在家园：`if_text ['奇妙花宝']`（区域限定顶部工具栏）→ 不在则 `click_text ['家园']`（**外层必须 retry_loop 点-等-重试**，因点击常被吞）
  2. `click_text ['奇妙花宝']`（**区域限定 y<0.12**，避开同名面板标题）
  3. `click_text ['奇妙特权']`（左侧页签 rel≈0.0961,0.5319）
  4. `if_color_count` 勾号计数（**region 限定特权列表区 + 实测 HSV**）op `<` threshold N
     - then：`loop_text ['领取']`（exact、区域限定）→ `click_text ['领取']` → sleep → `if_text ['恭喜获得']` → 关闭
     - else：已领满，跳过
  5. `close_dialog`（**右上粉色 X**，待验证落到哪一类：corner_pink_small / template）
- **下一步**：① 点「奇妙特权」进特权页 dump 结构与勾号（仍用本体代码）；② 定标勾号 HSV + 区域；③ 修「点击被吞→重试」与「同名歧义→区域限定」；④ 回写 flow_claim + 开关 + WebUI + FLOWS.md。

## 2026-09-26 · 7.3 奇妙花宝生产代码 + 实机跑通（里程碑 48）

- **特权页结构（实机 dump，参 `debug/hb_hb_priv.png`）**：左侧竖排 3 页签「限时充值」(0.0938,0.2139)/「花神之契」(0.0961,0.375)/「奇妙特权」(0.0938,0.5306，带红「!」)；**右侧竖排「奇妙礼包」栏**（x≈0.90）三档：**每日礼包**(标签 0.9555,0.2208) / **每周礼包**(0.9523,0.4069) / **每月礼包**(0.9492,0.6139)；底部「奇妙之羽兑换」(0.8984,0.7931)、左上「剩余天数 276」；右上**粉色 X** abs(1245,25) rel(0.9731,0.0356)。
- **7.3 的真实领取对象 = 右侧「奇妙礼包」三档**（不是特权格子）。判据实拍确认：
  - **可领**：图标右上带**红色「!」角标**，下方圆形按钮为**粉色**、内含「领」。
  - **已领**：图标上覆盖**灰底绿色对勾徽章**，下方圆形按钮转**灰**。
- **绿勾定标（关键）**：勾号 = 亮春绿，实测 abs(1154,456) meanHSV=(81,168,232)、面积≈316px。**用引擎现有通用绿阈值 HSV[35,40,40]-[85,255,255] 即可命中**，但全图泛绿干扰 48 个连通域（绿植/装饰）→ **必须区域限定**。限定到单档区间后实测：每日 0 / 每周 0 / 每月 1，与画面（仅每月已领）完全一致，area_min=100 可滤掉每周礼盒的青色盒盖(area 29)。绿勾在档位图标中心，与「领」按钮圆心恒差 63px。
- **「领」按钮坐标（霍夫圆检测定标，红圈已目视套准）**：每日 abs(1159,205) rel(0.9055,0.2861)；每周 abs(1157,353) rel(0.9039,0.4903)；每月 abs(1152,519) rel(0.9000,0.7208)。**「领」字 OCR 取不到**（放大 2.5x 仍认不出，是低对比艺术字）→ 只能用 `click_rel`，旧的 `loop_text('领')` 方案不可行。
- **⚠️ 引擎 bug 已修（`ocr_engine.py` `run_step` 的 `if_color_count` 分支）**：原先把 `step["region_rel"]`（0~1 浮点）**原样**当绝对像素传给 `count_color` → `mask[y1:y2, x1:x2]` 抛 `slice indices must be integers or None or have an __index__ method`。该分支此前从未被真实使用（旧 7.3 没写 region）故一直潜伏。已在 run_step 内先转绝对坐标再传入。
- **7.3 重写（已写入 `flows/flow_claim.json` 的 claim_hb 段）**：
  1. `retry_loop(max_rounds=6, fail_do=[sleep 2.0])` 包住**整条入口链**：`if_text('奇妙特权')` 命中→`click_text('奇妙特权', mark=true)` 本轮回成退出；否则 `if_text('奇妙花宝', region_rel=[0.06,0.05,0.22,0.12])` 命中→`click_text('奇妙花宝')`，未命中→`click_text('家园')`。
     - **区域限定 [0.06,0.05,0.22,0.12] 专治同名歧义**：画面左上「奇妙花宝」面板标题 (69,27) x=0.0539 落在区域外，工具栏入口 (144,59) 在内 → 弹窗遮罩下不会再点错标题（里程碑 47 的坑）。
     - **`fail_do` 只能 sleep、绝不能 close_dialog**：否则「本轮刚点开面板→判未命中→关掉面板」形成开/关死循环，永不收敛（已推演确认）。
  2. 三档各自 `if_color_count`（区域限定 + 通用绿阈值 + area_min 100，`op="<"` `threshold=1`）→ 未领则 `click_rel` 点该档「领」→ sleep → `if_text('恭喜获得')` 则点 (0.5,0.9375)。
  3. `if_text('奇妙特权')` 命中则 `click_rel(0.9731,0.0356)` 关面板。**不用 `close_dialog(only_types=['corner'])`**：注册表里「整体画面右上角关闭」与「家族活动右上角关闭」同为 `corner` 类型，会被**各点一次**（实机日志已见双击 1246,25 + 1245,27）。
  - 场景声明：`奇妙花宝`/`家园` 点击 → scene「家园主界面」；`奇妙特权` → scene「奇妙花宝界面」。
- **实机验证结果（`main.py --flow 领取奖励`，隔离态 claim_online/claim_party=false、claim_hb=true）**：第 1 轮在家园→点「奇妙花宝」开面板（未命中，进下一轮）；第 2 轮 `奇妙特权` HIT→点击→本轮回成退出；三档 `if_color_count` 均 =1 → 全部跳过；末尾守卫命中→ `click_rel` 关面板。**流程完整跑完、无异常、画面确实退出面板回到家园**（事后续截图确认工具栏「菜单/奇妙花宝/园艺店/访客」）。
- **⚠️ 未验证分支（必须说明）**：本次实机时三档**均已领取**（红「!」消失、按钮转灰、图标全挂绿勾），所以只验证了「已领→跳过」路径。点已领档位的「领」实测弹出的是**无关闭钮的半透明奖励预览浮层**（列出小粉兔狸藻/派对豆/神叶碎片/奇妙之羽等），并非「恭喜获得」。**「未领 → 点领 → 恭喜获得 → 关闭」这一段仍待出现未领取档位时校准**。
- **知识库清理**：删 `未分类/奇妙特权`（probe 未声明 scene 写入的错位条目，值本身正确）；`家园主界面/奇妙花宝`、`奇妙花宝界面/奇妙特权`、`奇妙花宝界面/弹窗关闭` 三条为正确记录予以保留。JSON 校验通过（16 场景）。
- **新增临时工具（workbench/，未并主体）**：`scan_gift.py`（右栏放大 OCR + 逐档绿勾统计 + 坐标标注 + 霍夫圆定标）、`probe_priv.py`（本体步骤复现入口链后逐档采样）、`clean_clicklog.py`（按日期列出 click_log 条目 / `--del 场景/按钮` 删除，供污染核对）；原 `probe_hb.py` 继续用。
- **配置回落**：`data/config.json` 已复原（claim_online=true / claim_party=true / claim_hb=false）。
- **点击功能再确认（用户质询「点击是否失效」，本轮复验）**：改用**状态变更**判据（不再用「场景是否已存在」这种易假阳性的判据）——面板已开在「限时充值」页时，本体 `run_steps` 的 `click_text('奇妙特权')` **一次**命中 abs(121,382) → 右侧立即切换为特权内容（dump 新出现 专属特权/专属技能/种植特权/奇妙礼包栏 每日(0.9555,0.2194)/每周(0.9523,0.4069)/每月(0.9492,0.6139) + 剩余天数 276）；随后 `click_abs(1245,25)`（rel 0.9731,0.0356）**一次**点中右上粉色 X → 画面回到家园主界面（工具栏 菜单/奇妙花宝/访客 + 蒲公英花园 + 离开）。**结论：点击链路正常、并非失效**；历史上「点不动」是模拟器输入被吞（须点-等-重试）与知识库污染叠加造成的误判。
- **新暴露风险：`click_text` 不支持 `region_rel`**。同一文字存在两处实例时可能点错：`click_text('奇妙花宝')` 实测命中**面板标题** abs(69,26)/rel(0.0539,0.0361)（而非家园工具栏按钮 abs(144,59)/rel(0.1125,0.0819)）；引擎复核已发现偏差 82px（**< 180px 误命中阈值**）仍「沿用 OCR 命中」→ 直接点了标题，并把该错位写入 `未分类/奇妙花宝`。7.3 目前靠 `if_text` 的 `region_rel=[0.06,...]` 守卫规避（标题 x=0.0539 刚好在区域外，**余量仅 8px**）。**根治需给 `click_text` 补 `region_rel` 支持**（主体改动，须确认 + 回归旧流程）。本轮该条目已再次删除并复核。
- **WebUI 加 `claim_hb` 开关（本轮完成并实机验证）**：在 4 处同步 —— 后端读 `GET /api/config`、后端写 `POST /api/set_config`（含 `功能3奇妙花宝=开/关` 日志行）、后端⚙面板 meta `_module_settings("claim")`（第三个 switch，「功能3 · 奇妙花宝」）、前端 `webui.html` 静态面板 `mp-claim-hb` 复选框 + `MP_FIELDS.claim.check`。前端两个面板都是「按 `data-key`/`MP_FIELDS` 收集 → POST set_config」的通用逻辑，后端补 key 即自动生效。
  - 验证：`py_compile` 通过；起真实服务 `webui.py --port 8766` → `GET /api/config` 回显含 `claim_hb:false`；`POST {"claim_hb":true}` → `data/config.json` 落盘为 `true`；再 POST `false` 复原 → 落盘 `false`；测试服务已停止。
  - 同步：`docs/FLOWS.md` §7 标题文案「两个」→「三个」。
- **下一步**：① 待每日/每周礼包出现「未领取」时校准点领分支（弹窗形态、是否需要「点击任意处关闭」）；② 评估 `click_text` 补 `region_rel`（根治同名文本点错）；③ 遗留工程项（git 未提交、target_tail 入库、enable_shine=true、备份区失效、目录冗余）仍待处理。

## 2026-09-27 · WebUI「保存日志」+ 实机日志问题清单（里程碑 49）

### A. 新增功能：WebUI 保存日志（已完成并验证）
- 后端 `webui.py`：`GET /api/log_download` → `_log_download()`，导出 `_LOGS` **全量缓冲**（含页面打开前的历史，非前端 DOM 已收到的部分），加 UTF-8 BOM + 头部元信息（导出时间/总行数），`Content-Disposition: attachment; filename="faa_log_YYYYmmdd_HHMMSS.txt"`。
- 前端 `webui.html`：「运行日志」标题右侧加 `保存日志` 按钮 → `location.href = "/api/log_download"`。
- **踩坑**：`_route()` 用 `api = p[len("/api/"):]`（**整段**），所以 `/api/log/download` 会解析成 `log/download` 而 404；**必须用单段扁平名** `/api/log_download`（与 `set_config`/`run_daily` 风格一致）。
- 验证：`py_compile` 通过；起真实服务 `webui.py --port 8766` → `/api/log_download` 返回 200 + 正确 `Content-Type`/`Disposition`/`Length`（130B，0 行）+ BOM 与头部正常；`/` 页面含 `id="log-save"` 与下载 URL。服务已停。

### B. 用户实机日志（17:54:43→18:15:15，5 模块）问题清单——**仅记录，未修**
**P0 危险（盲目点击/误触）**
1. **7.3 入口失败后仍盲点三个「领」坐标**（L883-951）：retry_loop 6 轮 `奇妙特权`/区域限定 `奇妙花宝` 全 MISS，每轮只重复点「家园」缓存 (1115,684)；6 轮耗尽后**无「是否已在奇妙花宝面板」守卫**，直接在未知界面跑三档 `if_color_count` → 色块数全 0 → 判「未领」→ 连点 (1159,205)/(1156,353)/(1152,518)。末尾 `if_text('奇妙特权')` MISS 故未关面板。**本缺陷由 7.3 设计缺失引入**（面板未打开就采样+盲点），必须在三档前补面板守卫。
2. **`close_dialog` 一次连点 4 处**（L559-577 / L688-717 / L772-787）：注册表 4 条关闭项各点一次，且 corner×2 / corner_white / corner_pink_small 的模板在**非目标界面仍命中**（0.838/0.866/0.824）→ 每次脱困真的误点 3~4 处（(1227,71)(1228,66)(1228,71)(1145,84)…）。

**P1 功能失效/空转**
3. **好友采粉整段失败**（L204-551）：`[列表] 第1/2/3次: 场景未知, 先回自己家园` → `打开好友列表失败`，密友+好友两类皆失败；期间 `[主界面] 未识别场景, 点右上角关闭区` 出现 **30+ 次**，每次 `close_family score=0.860 -> (1218,132)` 反复点同一无效坐标，空转约 8 分钟；`回自己家园 -> False`，结果 `{'密友': None, '好友': None}`。根因：场景识别不了 + `close_family` 0.860 属**背景误匹配**（同分恒值）→ 点不掉 → 死循环。
4. **7.2 花灵派对 `loop_text('领取')` 自旋 8 轮**（L804-875）：画面有**两个「领取」**(639,337) 与 (926,337)，场景均值 (0.499,0.641)≈(639,461)；右侧每次 `偏差307~314px > 180px 硬阈值 → 判误命中 → 弃用` 改点缓存 (640,599)，中间每次偏差 113~131px（>60 但<180）→ 沿用命中点 (639,337) → 两位交替点，均未命中真正按钮，`if_text('恭喜获得')` 8 次全 MISS。均值亦被污染（样本19→22，mean_rel 0.6515→0.6179 持续漂移）。
5. **摇钱树浇水未执行**（L114-122）：`[if_fraction] 区域[0.888, 0.7847] 未识别到 'a/b' 数字块` → 跳过浇水。
6. **闪耀委托挑战空跑**（L181-190）：`loop_text('参与挑战') 不存在` → 一次未做即退出。

**P2 知识库污染**
7. **`弹窗关闭` 均值严重污染**：`体力界面/弹窗关闭` 样本 4→15、`家族活动界面/弹窗关闭` 样本 9→12，把 **4 个不同按钮**的坐标混进同一 key，均值被拉成无物理意义的中间值（mean_rel≈0.92,0.09）→ 后续复核会按假均值判误命中。
8. **`未分类` 分组继续被写入**（L20/26/43/60）：`切换账号`/`账号条目#1`/`登录`/`点击进入游戏`（flow_startup 步骤未声明 `scene`）——DEV_PROMPT L46 已警示的坑仍在发生。

**P3 结构性 / 噪音**
9. **`[未知步骤] None`**（L72/73/137/198/200/202/553）：根因已定位 = `flow_social.json` 的 `{ "_note": "..." }` **注释步骤没有 `type` 字段**（共 7 条，与日志出现次数吻合）。引擎对未知步骤只打印不报错。
10. **占位开关未入库**：`config[enable_mine]=None == False -> FALSE`（同 enable_rabbit / enable_like）——靠 `None == False` 恰好为假，语义脆弱。
11. **编排层吞掉失败**（L953）：`ok=5 skip=0 fail=0`，但实际 social（含采粉）与 claim_hb 均彻底失败。模块返回值不参与成败判定 → **失败被记成成功**，属最需修的结构问题（否则无人察觉已坏）。
12. **日志被访问日志淹没**：954 行中约 **700 行**是前端 `GET /api/screen` 轮询行（Handler 仍 `super().log_message()`）。建议顺手抑制访问日志。

**正常（对照）**：7.1 在线礼包全程正常（抽奖 N=3→2→1 递减、50 分钟领取成功、关闭用模板 score=1.000 一次命中）；体力任务 5 轮速通全正常；登录+切号成功（`abc****de` 匹配尾号 61）。

- **状态**：以上 B 节问题**均未修改**，等用户指令。

### C. 用户补充观察：「家族活动一直识别不到按钮、全走缓存」（核验为真，建议单列 P0-3）

- **事实（日志 L74-195）**：家族活动段 5 次 `click_text` **全部** `[回退缓存]`（社交 L84 / 家族 L94 / 家族活动 L104 / 摇钱树 L114 / 闪耀委托挑战 L181），OCR 命中 **0 次**；两次 navigate 的 `if_text['家族活动']`、`if_text['家族' 区域]` 全 MISS（L78/81、L143/146）。
- **机制缺陷（源码已证实）**：`ocr_engine.py` L1326-1330 `ok = self.click_text(...)`，而 **`click_text` 的缓存回退分支同样 `return True`**（L1071-1076），于是 `if ok and step.get("mark"): self._rr_hit = True` → `run_navigate`（L1545）判定「命中进入」。而 `flows/common/entries.json` 家族活动进入链的 3 步都写死 `fallback_rel`（L14/19/21/23）→ **这 3 次点击在任何画面下都必然 return True**，该进入链**永不失败**。故 `[navigate] 《家族活动》 第 1 轮命中进入` 是**缓存回退伪造的假阳性**。
- **后果**：① 识别层整体失效却零告警（模块「看起来成功」）；② 进入失败时模块仍按「已在家族活动界面」继续执行 —— 好友采粉整段失败（P1-3）就是在错误前提下继续跑的。
- **同源判定**：与 **P0-1**（7.3 面板未打开就盲点三档）本质相同 —— **把「缓存回退成功」当成「识别命中」**。建议合并为同级 P0-3：*「缓存回退不得作为命中判据」*。
- **根因待定（两类候选）**：① 这些文字本身读不出（半透明面板/艺术字体/描边/低对比）；② 截图时机（点击发生在画面未就绪或动画中）。
  - 判别要点：日志中「家园」「菜单」等文字有时 HIT 有时 MISS（L581/586 HIT vs L560/769 MISS），但逐条核对 MISS 时刻该文字**本就不在画面上**（画面语义不同，属正常 MISS），因此**不能**据此判定为并发/时机问题；**目前尚无「同一可见元素时好时坏」的确证**。
- **附带可疑项（未证实）**：`ocr_ui.get_engine()` 是**无锁单例**，流程线程与 WebUI 的 `/api/screen` 线程共享同一 RapidOCR 实例；而 `webui._screen()` **每次轮询都跑全帧 OCR**（L460 `_ocr_boxes(img)`），日志显示运行期间每 1~2 秒一次 → 并发调用同一 onnxruntime 会话 + CPU 争抢，是 OCR 偶发失败的可疑因素，需验证。
- **仪表缺口**：`find_text` 未命中时**不打印 OCR 原始文字块**，无法区分「没检出」与「检出但文字不符」。建议加 debug 开关：未命中时 dump 前 N 块的 `text/score/center` —— 下次运行即可自证，无需额外采集。
- **状态**：**未修改任何代码/流程**，等用户指令。

## 2026-09-27 · 修 P0-3 + 增加 OCR 诊断输出（里程碑 50）

- **诊断输出（新增）**：`find_text` 未命中时调用新增 `_log_ocr_miss()`，打印本次 OCR **实读**文字块摘要 —— 前 10 块 `text@score(center)` + 总块数（`ocr_engine.py` L494-511）。用于区分两种失败：「该文字根本没被检出」与「检出了但文字不符/被合并」。**这是上轮无法定性的直接原因**（原日志不打印 OCR 原始结果）。
- **P0-3 修复**：新增实例属性 `_last_locate_source`（取值 `ocr`/`anchor`/`color`/`template`/`fallback`/`none`），在 `click_text`、`click_template` 的每条返回分支赋值；`run_step` 的 `mark` 判定改为 **仅当来源非 `fallback` 时才置 `_rr_hit`**，否则打印 `[mark] … 本次为缓存回退, 不计入命中(无法证明已在目标界面)` → `navigate`/`retry_loop` 的「命中进入 / 命中目标」不再被缓存回退伪造。
- **验证（用项目本体代码，未连模拟器、未产生任何点击）**：`py_compile` 通过；离线直调 `run_steps` 两条用例 —— 缓存回退 → `_rr_hit=False` ✅、OCR 命中 → `_rr_hit=True` ✅；`_log_ocr_miss` 两种形态（有块/无块）输出正常。
- **影响面**：只改「成功判定」，不改任何点击行为与坐标，旧流程无需改动。副作用 = 家族活动这类「全程缓存回退」的进入链**由「永不失败」变为会失败**（跑满 `max_rounds` 后放弃并在日志显式暴露识别失效）—— 这正是本次修复的目的。
- **状态**：已完成并验证。**下一步（待办）**：按 6 区架构整理项目（见下条）。

## 2026-09-27 · 按 6 区架构整理项目（里程碑 51）

- **决策**：用户定义 6 区 —— 代码区（主体代码）/ 资源区（模板等依赖资源）/ 开发区（未并入主项目的功能代码+工具+脚本）/ 测试区（日志与 tpltool 截图，**手动保存**）/ 备份区 / 其他区（交接、提示词等内部文档）。硬要求：**只有代码区+资源区同步 GitHub**（类似 release / debug 区分）。经确认采用**方案 C**：`FlowerAutoAssistant/`（代码区+资源区）**原地不动、零路径改动**；开发区/备份区物理归集到工作区根新目录。
- **同步契约（`.gitignore` 重写）**：放开 `resource/` —— 原被整目录忽略，导致 **release 克隆下来缺模板、模板匹配全废、根本跑不起来**；出仓 `dev_tools/`、`workbench/`、`PROGRESS.md`、`HANDOFF.md`、`docs/DEV_PROMPT.md`；`data/*` 出仓、仅留 `data/config.example.json`；保留 `debug/`、`legacy/`、`data/click_debug/`、`data/annot_shots/` 忽略。
- **git 索引调整（未 commit）**：
  - 出仓 `git rm --cached`：`dev_tools/`(10 个)、`PROGRESS.md`、`data/{click_log,close_buttons,config}.json`、`config/maa_option.json`（旧 MAA 残留、全项目零引用）。
  - 入仓 `git add`：`pollin.py`（26KB 主体模块，此前 untracked → **release 跑 `friend_pollin` 必崩**）、`resource/template/*.png`(15)、`data/config.example.json`、`docs/FLOWS.md`、`flows/flow_shine.json` 的删除（里程碑 44 已并入 `flow_social.json` §4.1.2，删除属有意）。
- **物理归集**：新建 `FAA_basis/_dev/`（workbench、dev_tools、_stage_faa、_compare.py、faa_basis_config、_stale）、`_test/`（faa_basis_debug ← 原 `FAA_basis/debug/`，11.5MB）、`_backup/`（3 个 zip，含 172.7MB `_backup_premerge_20260921.zip`）。
- **死文件清理（移入 `_dev/_stale/` 留档，未删除）**：`resource/tasks/`（全项目零引用，实际用的是 `flows/daily.json`）、`resource/template/` 3 个 GBK 乱码名 PNG（实为「种植/快捷操作/地图」，与 `plant_btn.png`/`quick_ops.png`/`map.png` 重复且零引用）、`config/maa_option.json`。
- **不可搬迁项（实测约束）**：`FlowerAutoAssistant/debug/` 虽属测试区但**不能动** —— `webui.py` 的 `/api/tplt_load` 以 `BASE/"debug"` 为唯一允许载图目录（L319），`pollin.py`(L446) 向该目录写 `_enter_garden_fail.png`。
- **文档**：`docs/DEV_PROMPT.md` 新增「项目分区与同步契约（6 区）」章节，并修正开发区路径（`workbench/` → `_dev/workbench/`，`dev_tools/` → `_dev/dev_tools/`）。
- **影响面评估**：主代码**零改动** —— `ocr_engine.py` 的 7 个路径常量全为 `Path(__file__).parent / …` 相对形式，代码区+资源区同级关系未变，搬迁不影响运行。开发区脚本内的相对路径（`BASE/debug`、`resource/template`）在搬到 `_dev/` 后不再自洽，属预期副作用（需用时按现路径手工传参）。`data/click_log.json` 内本就存有**早已失效的旧机器绝对路径**（`…\<旧工作区>\…\workbench\template\*.png`），出仓同时消除了这类污染。
- **待办**：git **尚未 commit**（HEAD 仍 `0e61c34`）；开发区脚本路径未修（不急用）；P0-1 / P0-2 / P1-3~6 / P2-7~8 / P3-9~12 仍未修。

## 2026-09-27 · 修 P0-1 + P0-2（里程碑 52）

**用户确认方案**：P0-1 走「流程层 `if_text` 守卫」（只改 JSON，零引擎改动）；P0-2 走「单选 + 顺手修认错」（引擎单选 + 阈值收紧 + 收窄 only_types）。

### P0-1 · 7.3 面板未打开仍盲点三档「领」
- **根因**：入口 `retry_loop` 6 轮耗尽后**无「是否已在面板」守卫**，直接在未知界面跑三档 `if_color_count`；面板没开 → 绿块数恒 0 → `0 < 1` 恒 TRUE → 判「未领」→ 连点三个「领」坐标。
- **修复**（`flows/flow_claim.json`，纯流程层）：`retry_loop` 之后插入
  `if_text(["奇妙特权"], min_score=0.4)` 守卫，把**三档 `if_color_count` + 关闭面板 `if_text/click_rel`** 整段移入其 `then`；无 `else`。
- **效果**：入口失败时打印 `[if_text] ['奇妙特权'] -> MISS`，**不采样色块、不点任何「领」坐标、不关面板**（宁可不领，绝不盲点）。

### P0-2 · `close_dialog` 一次脱困连点 4 处
- **根因两层**：① `close_dialog` 把命中的**每个**关闭钮各点一次（4 条命中 = 点 4 下）；② 注册表模板阈值过松，在非目标界面也命中（0.838/0.866/0.824 全过线）。
- **修复 ①（引擎 `ocr_engine.close_dialog`）**：由「`for h in hits` 全点一遍」改为**只点 `hits[0]`**（注册表顺序即优先级：明确锚点 > 右上角兜底），其余候选仅打印 `跳过 N 个次要候选: …` 便于诊断；`find_all_close_buttons` / `--close-test` 仍返回全部。
- **修复 ②（`data/close_buttons.json` 阈值收紧，滤掉背景误匹配）**：`close_corner_pink.png` 0.75→**0.85**（挡 0.838）、`close_family.png` 0.75→**0.88**（挡 0.866）、`close_online_small.png` 0.65→**0.85**（挡 0.824）；同源模板真实命中约 1.000，余量充足。
- **修复 ③（`flows/flow_claim.json` 7.2）**：`close_dialog` 的 `only_types` 由 `[corner_pink_small, corner, corner_white]` 收窄为 `[corner_pink_small, corner]`（花灵派对为粉 X，去掉跨场景的「签到白圆」）。
- **验证（离线，用项目本体代码、不连模拟器、无真实点击）**：`py_compile` 通过；两 JSON 解析通过；monkeypatch `find_all_close_buttons`+`click_abs` 直调 `close_dialog` —— 4 候选 → **只点 1 次** ✅、`only_types` 过滤后仍只点 1 ✅、无候选 → `False` 且 0 点击 ✅；断言注册表三阈值与 flow_claim 守卫结构（3×`if_color_count` 嵌套在守卫内、7.2 `only_types` 已收窄）✅。
- **待实机校准**：三处阈值抬高后需真机跑 7.1/7.2/社交脱困，确认正常关闭仍命中（真实分数应 ≥0.95，风险低）；P0-1 守卫在真机上应看到 `全 HIT 才进三档`。
- **未动**：P1-3~6 / P2-7~8 / P3-9~12；git 仍**未 commit**。

## 2026-09-27 · 日志总行数修复 + OCR 区域诊断 + 日志分诊工具（里程碑 53）

### 1. WebUI「保存日志」总行数计数错误
- **根因**：`_LOGS` 存的是 `_TeeOut.write()` 的**写入分片**（`print` 的正文与 `\n` 分两次 write），`len(_LOGS)` 是分片数而非行数（实测 2113 分片只对应 1202 行）。
- **修复**（`webui.py` → `_log_download`）：`# 总行数` 由 `len(lines)` 改为 `text.count("\n")`。
- **验证**：该真机日志物理 1202 行、原 header 却写 2113；修复后与实际行数一致。

### 2. `_log_ocr_miss` 增加区域诊断
- **目的**：原实现文本未命中时只打**全屏前 10 块**，无法区分三种失败：① 文字根本没检出；② 检出了但文字不符/被合并；③ 检出了但落在 `region_rel` 之外（即**区域坐标写错**）。7.3 就卡在无法区分后两者。
- **修复**（`ocr_engine.py` → `_log_ocr_miss`）：区域限定时分两行输出 —— 「区域内实读」+「⚠ 区域外含同字块(疑似区域坐标不对)」，并附区域**绝对像素范围** `x…-… y…-…`；无区域限定保持原全屏摘要。
- **验证**：`py_compile` 通过；用真机日志（含 `区域[0.06,0.05,0.22,0.12]` 的 7.3 未命中）核对输出格式与调用点 `if not hits: self._log_ocr_miss(...)` 未变。

### 3. 新增日志分诊工具 `_dev/dev_tools/analysis/log_triage.py`
- **目的**：把「完全正常运行」的日志筛走、只留相对不正常的部分，降低逐行读日志的开销。
- **做法**：逐行四分类（异常 / 噪音 / 结构 / 其他）→ 噪音只统计占比，异常按**归一化签名**（坐标、数量、轮次抹成 `#`）聚类 → 输出次数 + 模块归属 + 行号范围。
- **模式**：`digest`（默认：模块序列 + 编排结果 + 滤噪明细 + 异常签名 Top N）；`sections`（按模块列异常、连续重复合并 `×N`、`--context N` 带原文）；`raw`（只滤噪保原文）；`--grep <正则>`（含上下文）；`--module` / `--top`；**多文件或目录 → 批量分诊表**（每份一行「行数/异常数/判定/主要异常」），`--detail` / `--all` 展开详情。
- **验证**：真机日志 1202 行 → 滤除 **712 行(59.2%)** 例行噪音，**436 行异常聚成 57 种签名**，一眼可见 `[OCR未命中] ['社交']×46`（社交整段反复失败）与 claim 的 7.3 入口链失败；另造一份「完全正常」日志（23 行）→ 工具判定 `✅ 正常`、0 异常、列出可直接跳过。
- **归属**：开发区文件，**不入 git**（符合交付规范第 4 条）；后续分析日志 **先跑本工具**。

### 待办
- 跑真机复验 7.3，用新的 `_log_ocr_miss` 区域输出判断是「界面没进去」还是「文字识别不到」。
- P1-3（好友采粉）/ P1-4（花灵派对 `loop_text('领取')` 自旋）/ P1-6（闪耀委托挑战回退缓存）/ P2-7 / P3-9 / P3-11 仍未修。
- git 仍**未 commit**（HEAD `0e61c34`）。

## 2026-09-28 · 修 BUG1 领取点击 + BUG2 花灵派对收尾（里程碑 54）

真机日志 `faa_log_20260927_231325.txt`（418 行，本轮只跑了 claim 模块）实证两个 bug。

### BUG2（7.3 失效的真正病根）：7.2 花灵派对收尾没离开面板
- **证据**：L322 `loop_text` 退出后走 `close_dialog`，只有「在线礼包」的模板 `close_online_small.png`(0.908) 命中 (1117,87)，
  它只关掉了「时长礼包」**子面板**；L333 的画面仍是花灵派对**主面板**（左侧 `时长礼包@(68,306)`/`每日任务@(68,384)`、右侧 `商店@(1221,374)`）。
  于是 7.3 的 6 轮 `retry_loop` 全在错误界面上跑，`奇妙特权`/`奇妙花宝`/`家园` 全 MISS，只剩兜底坐标 (1115,684) 空转。
- **修复**（`flow_claim.json` 7.2 新增收尾守卫）：`if_text(['时长礼包','每日任务'])`（说明还在主面板）→ `close_dialog()` 关主面板 → sleep →
  `if_text(['菜单','离开'])` 判断是否已回到家园，没回去则点右上角兜底坐标。
- **判据按要求用「菜单」「离开」**（家园页面特征），**不用「奇妙花宝」** —— 花灵派对与奇妙花宝是两个分立功能，前者结束不代表后者可进入。
- ⚠️ 主面板关闭按钮实际位置**未实机校准**，兜底坐标 (0.9731,0.0356) 是占位，下一次实机日志即可确认/收敛。

### BUG1（识别到领取但没实际领取）：正确的 OCR 命中被均值复核误杀
- **证据**：L140-142 OCR 已读到 `领取`@(352,337)，但场景 `花灵派对界面` 的 `领取` `mean_rel`=(0.4992,0.6179)→(639,445)
  （`sample_n=22`，而它的 `rel` 是 (0.4992,0.4681)），偏差 305px 超硬阈值 → 判误命中弃用 → 走**错误的**硬编码兜底 (0.5,0.8333)→(640,599) 点了 8 次。
- **根因**：同一个「领取」在面板里出现多次（不同高度），单一均值必然对不上 → 复核把真实命中一票否决。
- **修复**：
  1. `click_text()` 新增 `region_rel` 参数，给定时**跳过均值复核**（区域限定本身已是可信来源；缓存不得 veto 真实 OCR 命中）；
  2. `click_text` 步骤补上 `min_score` / `region_rel` 透传（此前流程 JSON 里写的 `min_score: 0.4` 被**静默忽略**）；
  3. 7.2 的 `loop_text('领取')` 与内层 `click_text('领取')` 都加 `region_rel=[0.20,0.38,0.80,0.72]`，删掉错误兜底 (0.5,0.8333)。

### 顺带修的日志诚实性（同一类问题：用缓存当判据 + 日志撒谎）
- `click_text` 的回退日志原先一律打印「未OCR到」，实际是「复核弃用」→ 现在如实区分 `复核弃用后回退` / `未OCR到`。
- `loop_text` 跑满 `max_loop` 时原先打印「不存在, 领取/操作完成」（把**放弃**谎报成**成功**：L305 还「存在」、L322 就「不存在」）
  → 现在打印「已达上限 N 次仍在, 放弃本轮循环(未确认真已领完)」。

### 验证
- `py_compile` 通过；离线断言 16 项全绿：区域限定→跳过复核且点 OCR 命中点、无区域限定→复核回归生效、回退日志如实、
  `loop_text` 上限文案、flow_claim.json 结构（region_rel / 收尾守卫 / 菜单+离开判据 / 无错误兜底）。
- 日志分诊工具 `_dev/dev_tools/analysis/log_triage.py` 已交付可用：本次即先用它筛（418 行 → 滤噪 262 行，113 行异常聚成 22 种签名，
  一眼看到 8 次「复核弃用→回退缓存」）。

### 待办
- 实机复验 claim 模块：确认 7.2 收尾能回到家园（据日志校准主面板关闭坐标）、7.2 领取真的点到按钮上、7.3 入口链恢复。
- 跨场景误匹配：`close_online_small.png` 在**家园**(0.923) 与**花灵派对主面板**(0.908) 都会误命中，需收窄 `region_rel` 或给每个面板配专属关闭模板。
- P1-3 / P1-6 / P2-7 / P3-9 / P3-11 仍未修；git 仍**未 commit**（HEAD `0e61c34`）。

## 2026-09-28 · BUG2 复验通过 + BUG1 换根因重修（里程碑 55）

真机日志 `faa_log_20260928_011528.txt`（533 行，只跑 claim）。先用 `log_triage.py` 筛：滤噪 446 行(83.7%)，52 行异常聚成 20 种签名。

### BUG2：**收尾已生效**（上一轮修复得到实证）
- L433 `if_text(['时长礼包','每日任务'])` HIT（阶段一只关掉了子面板，主面板还在）→ L439-444 阶段二 `close_dialog` 命中
  `close_corner_pink.png`(0.851) → 点 (1243,28) → **L449 `if_text(['菜单','离开'])` HIT** → L454 的 OCR 确认画面已是**家园主界面**
  （`菜单@(68,58)`、`奇妙花宝@(144,59)`）→ 7.3 入口链一次成功（L478 `奇妙特权` HIT）。
- 主面板关闭按钮实测位置 = (1243,28)，即 rel (0.9711,0.0389)，与占位值 (0.9731,0.0356) 仅差 3px。**兜底坐标已按实测值收敛**，
  并补了「兜底点完再确认一次 `菜单/离开`，仍没回家就再 `close_dialog`」的最后手段，不再假装成功。

### BUG1：区域限定修好了「点在哪」，但按钮本身不可领（换根因）
- **证据**：`loop_text('领取')` 8 次全部点在同一坐标 (926,337)，8 次都**没有**「恭喜获得」，
  且 OCR 每轮实读都是同一份 39 块（`派对时长礼包@(639,58)`、`今日参与派对时长：0@(640,109)`、
  `5分钟在线礼包@(638,154)`/`1分钟在线礼包@(352,155)`/`15分钟在线礼包@(926,155)`）——画面**完全没变化**。
  L410 如实报「已达上限 8 次仍在, 放弃本轮循环」。
- **根因（两条，都是"点不动还硬点"）**：
  1. 关键字是**子串匹配**，`领取` 会命中 `已领取`（游戏里确实有「已领取」：7.1 就在 `count_text('已领取')`，
     日志 L79/L117 都有实测块）。点了已领的按钮当然什么都不会发生 —— 这正是「识别到领取，但没有实际领取」。
  2. `loop_text` 只要还能 `locate('领取')` 就一直循环，**不管上一次点击有没有产生任何变化**，于是空转到 `max_loop`。
- **修复**：
  1. `find_text` / `locate` / `click_text` 新增 `exclude` 参数，剔除「文字里含排除词」的块；命中块被全部剔除时
     打印 `[排除] ... 命中N块但均含排除词['已领取'], 不点击`（如实报出，避免被误读成"点击不准"）。
  2. `loop_text` 新增**无进展守卫**：这一轮定位到的点与上一轮相同（≤4px）即判定该按钮当前不可领，**提前退出**并如实说明。
  3. `[OCR命中]` 日志补打**实际命中的原始文字**（`命中块文字'已领取'`），下次一眼就能分辨。
  4. 7.2 的 `loop_text('领取')` 与内层 `click_text('领取')` 都加 `exclude: ["已领取"]`。
  5. `click_text('时长礼包')` 加 `region_rel=[0.0,0.36,0.16,0.60]` 限定在左侧导航带（防止命中子面板标题「派对时长礼包」，
     它含「时长礼包」子串且位于 (639,58)）。

### 验证
- `py_compile` 通过；`flow_claim.json` JSON 解析通过；离线断言 **14/14 全绿**（exclude 过滤与日志、locate 返回 None、
  无进展守卫（同坐标停 1 次 / 坐标变化正常跑满）、7.2 接线与坐标校准）。

### 待办
- **用户新提**：修正部分**资源模板图片错误**，并采集其他需要的模板（未开始）。
- 用户新报疑点：**点击花灵派对时可能误点到「每日礼包」** —— 本次日志中 `navigate(花灵派对)` 成功（第 2 轮 OCR 命中
  `花灵派对@(237,542)` 进入），**没有复现误点**；需要用户提供出现该现象的时机/截图才能定位。
- 跨场景误匹配仍在：`close_online_small.png` 在花灵派对子面板命中 0.891、主界面 1.000、家园 0.923，需专属模板。
- 实机复验：7.2 领取是否真点到可领按钮、`[排除]`/无进展守卫是否如期触发。
- git 仍**未 commit**（HEAD `0e61c34`）。

## 2026-09-29 · 三模块脱困归位 + 4.1 共用预界面实机复验 + 社区点赞并入主项目（里程碑 56）

本轮三件事：①按审计清单修 1/2/3 号模块的脱困与归位；②实机跑一次社交模块复验共用预界面；③社区点赞并入主项目并接线 WebUI。

### ① 1/2/3 号模块脱困与归位（三份 JSON 均已 `json.load` 通过）

> 设计受两处引擎硬约束支配：**(a) `mark` 只对 `click_text`/`click_template` 生效**（`if_text`/`wait_text` 不能当
> retry_loop 的命中证据）；**(b) `navigate` 的 `mark_text` 同时是探测器与点击目标**，无法表达「已经在那儿→什么都不做」。
> 故守卫统一写成「外层 `if_text` 守卫 + `retry_loop`（mark 落在真实会命中的点击上）+ `wait_text` 等加载 + 内层 `if_text` 复核」。

- **1 号 `flow_plant.json`**（原「点家园 + sleep」，卡子界面时既不重试也不脱困、无归位判据）：
  加「已在家园则整段跳过」的外层守卫（左上 `['菜单','离开','奇妙花宝']`，region `[0.0,0.0,0.25,0.16]`，
  与 `entries.json` 闪耀变身链、§7.3 判据一致）→ `retry_loop(3)` 进入链（`click_text('家园', mark:true)`，
  失败轮自动 `close_dialog` 脱困）→ `wait_text` 等加载 → 内层复核（脱困一次-尝试-不行再脱困）→ 两轮未到**如实报出**。
- **2 号 `flow_startup.json`**（原三步全是 `if_text` 条件触发，无「确认已进主界面」的守卫）：保留原登录三步，
  其后追加 `wait_text(['社交','家园','仙境花园'], timeout=25)` → `if_text` 复核（region `[0.0,0.80,1.0,1.0]`，
  实测「社交」@(424,683) / 「家园」@(1116,685) / 「仙境花园」@(62,687)）→ 未中则脱困 + `click_text('点击进入游戏/进入游戏')`
  重试，两层，仍不中如实报出。
- **3 号 `flow_energy.json`**（原 `navigate(闪耀变身)` 循环后**不归位**）：`loop_fraction`（once/do 原样保留）之后加收尾归位，
  到位态接受**户外主界面 或 家园**两种（嵌套 `if_text` 表达「或」），脱困手段 `close_dialog` + `wait_text`，共两层，最后如实报出。

### ② 社交模块实机复验（共用预界面逻辑）——**4.1 通过**

01:49 起 `main.py --flow 社交`（后台 + `Tee-Object` 落盘 `debug/social_run.log`）。证据链：
- `navigate《家族活动》第 1/3 轮` → 点 `社交`(423,682) → `家族`(423,595) → `家族活动`(98,329) → **第 1 轮即命中进入**（只导航一次）。
- `retry_loop 第 1/3 轮`：`摇钱树` OCR 命中 (349,354) → `if_fraction` a=0/b=3 → TRUE → `浇水` (1064,564) → `store_fraction ... water_count=0` → **第 1 轮命中退出**。
- 只关摇钱树子面板：`close_online_small.png` 0.951 → (1202,64) ← **没有 close_family**（正确，留在预界面）。
- `if_config enable_shine=True` 但 `[if_time] 当前 1 时, 窗口 10-21 -> FALSE` → **时段守卫生效，跳过 4.1.2**。
- **`[if_text] ['家族首页','家族排行'] -> HIT`** ← 关键证据：此刻仍停在家族活动预界面。
- `close_family.png` 0.946 → (1245,27) ← 新增的「4.1 收尾」正确清掉残留面板。

→ **结论：共用预界面逻辑（4.1.1 不退出预界面 / 4.1.2 复用 / 4.1 收尾兜底）实机验证通过。**
4.2 好友采粉为已知长耗时模块（密友 0 个可采；好友 9 页逐页扫描），本轮不需要验证它。

### ③ 社区点赞并入主项目（全部接线完成）

- `community_like.py` 由 `_dev/workbench/` 正式拷入项目根，**已删暂存引导块、改文件头**（去掉 `_FAA` 路径引导与 `# noqa: E402`）。
- 引擎 `ocr_engine.py` 新增 `community_like` 步骤类型分支（紧跟 `friend_pollin` 之后）；步骤总数由 21 增至 22。
- `flows/flow_social.json` 4.3 段：占位 `sleep` → `if_config(enable_like)` → `community_like` 步骤；description 同步改写。
- 开关落盘：`data/config.json` + `data/config.example.json` 新增 `"enable_like": false`（默认关闭，
  每日任务模块就绪前用开关兜住「误耗每期 20 次点赞额度」的风险）。
- WebUI 接线：`webui.py` 的 `/api/config` GET 响应、`/api/set_config` POST 与响应各加 `enable_like` 字段 + 日志；
  `webui.html` ④ 折叠面板标题改「④ 社交 + 闪耀挑战 + 好友采粉 + 社区点赞」并加 `mp-social-like` 复选框，
  注册进 `MP_FIELDS.social.check`（三个社交开关同一处）。
  > 曾一度把开关加到 ⚙ `_module_settings('social')` 面板，**已主动撤回** —— 社交开关的既有落点是 ④ 面板 + `MP_FIELDS`，两套入口会造成重复。

### 验证

- `py_compile community_like.py ocr_engine.py webui.py main.py pollin.py` → **OK**。
- `json.load` 七个文件（flow_social / flow_plant / flow_startup / flow_energy / flow_claim / data/config / data/config.example）→ **全部 OK**。
- 社区点赞**离线自测 20/20 全过**（`_dev/dev_tools/self_test/test_community_like.py`，合成图 + 假 eng，不连模拟器）。
- 社区点赞**零额度消耗实机链路**（`enter → state → leave`）：`ENTER True`、`PAGE (1,1953)`、`QUOTA (16,20)`（本期剩 4）、
  第 1 页 `LIKES []`（3 张卡今天都已点过）、左箭头 `None`（首页正常）/右箭头 `(1204,345)`、
  `community_close` 命中 1.000 @(1246,26) → `LEAVE True`。
- 文档同步：`docs/FLOWS.md` 改 §0、§1、§3、§4.1（含 4.1.1/4.1.2/收尾）、§4.3（占位→真实流程）、§5、§10（步骤表 + 新增 §10.1 退出/脱困/归位约定）。

### 待办

- 社区点赞**完整实机 `run`** 尚未跑（会消耗 2 次点赞额度，本期剩 4 且 09-29 23:59 换期）。→ **已由里程碑 57 完成**。
- `already_liked_today` 仍是占位（恒返回 False），待**每日任务模块**能识别「点赞」任务状态后替换实现。
- 审计清单第 4 条（`flow_claim.json` 7.3 入口链 `fail_do` 只有 `sleep`）与第 5 条（`flow_signin.json` 无收尾守卫）**本轮未修**（用户只要求修 1/2/3）。→ **已由里程碑 57 完成**。
- `{"_note": "..."}` 这类无 `type` 的注释步骤会走到 `run_step` 的 `else` 分支打印 `[未知步骤] None`（日志噪音，未修）。
- 跨场景误匹配仍在：`close_online_small.png` 在花灵派对子面板 0.891 / 主界面 1.000 / 家园 0.923，需专属模板。
- `find_arrow` 在主界面会把「种草社区」入口圆钮误判成右箭头（流程里只在社区页内调用，暂无实际影响；若要更稳可收窄 `ARROW_Y_RANGE`）。
- git 仍**未 commit**（HEAD `0e61c34`）。

---

## 2026-09-29 · 审计 4/5 号修复 + 脱困链加固（模态对话框）+ 社区点赞完整 run（里程碑 57）

本轮两件事：①补审计清单第 4/5 条；②跑一次社区点赞 4.3 段**完整实机 run**。另含一处**关键脱困链修复**。

### ① 审计第 4 条：`flow_claim.json` 7.3 入口链 `fail_do` 条件脱困

- 原 `fail_do` 只有裸 `sleep 2.0`：卡在未知界面（弹窗/别的面板）时 6 轮全空转（2026-09-27 日志实证）。
- 改为**条件脱困**：`if_text('奇妙特权')` → 只 sleep（已在目标界面）；否则
  `if_text('奇妙花宝', region_rel=[0.06,0.05,0.22,0.12])` → 只 sleep（已在家园）；两者都不是 → `close_dialog` 脱困一次 + sleep。
- **关键约束**：**不能在已打开面板时无条件 `close_dialog`** —— 会把自己刚打开的面板关掉，形成开/关死循环，故必须条件化。

### ② 审计第 5 条：`flow_signin.json` 加收尾归位复核

- 原文件 `steps=1`（`if_text(点击签到)` 内三连），**无 retry、无归位守卫**（点完就结束，不确认是否真退出签到界面）。
- 重写为：`if_text(点击签到)` 找不到即跳过（天然兼容已签）→ `retry_loop(3)` 点签到（`mark:true`，点击常被吞）→
  `wait_text` 等奖励框 → 点「点击任意处关闭」→ `close_dialog(only_types=[corner,corner_white])` 退出 →
  **收尾归位复核**（底部导航带 `['社交','家园','仙境花园']` region `[0.0,0.80,1.0,1.0]`）：未中则 `close_dialog` 脱困一次 +
  `wait_text` + 再复核；两轮仍未归位**如实报出**（日志可见 MISS），不在错误界面上假装成功。

### ③ 关键修复：模态对话框会吞掉一切点击（脱困链加固）

- **现象**：社区点赞首次端到端 run 失败（`未能进入种草社区`）。根因是模拟器画面残留在**好友列表 + 「跳转页签」模态对话框**上。
- **实测结论**：该模态框状态下点右上角 (1245,25)、点「社交」(423,681)、点关闭模板**全部无效** —— 实测 4 条路径全空转、
  画面一字未变（`close_corner_pink.png` 0.538 < 0.85；注册表原先无「跳转页签」锚点）。
- **修复**：
  1. `data/close_buttons.json` **数组首位**新增 `anchor:"跳转页签"` 的 `anchor_color` 条目（dx 150–400 / dy 60 / min_score 0.4 /
     粉色 HSV[150-175,80-255,90-255] area 300~3000）。实测锚点 @abs(639,225)、关闭钮 @abs(889,232)、dx=250 dy=7 面积≈504。
  2. `community_like.py` 新增 `escape_to_main(eng)`：**① `close_dialog()` 先关模态框**（否则后面点击全被吞）→
     ② `pollin.ensure_home(eng)` 复用既有归位链（关提示框/离开好友花园/关家族面板/右上角兜底）→
     ③ **仅当 ② 未成功**才用「菜单 → 家园」相对坐标兜底（避免在主界面上空点菜单）。`enter_community` 重试块改调它。
- **验证**：`[关闭弹窗] 选中 '弹窗标题右侧关闭（跳转页签等模态框）' (anchor_color) -> 897,232` → 模态框消失（OCR 块数 24→33）→
  `ensure_home` 归位 → `种草社区@(1229,329)` → `enter_community -> True`。

### ④ 社区点赞 4.3 段完整实机 run —— **通过**（消耗 2 次额度 16/20→18/20）

日志（`debug/like43_run.log`）证据链：
- `[if_config] config[enable_like]=True -> TRUE`（驱动临时内存置 true，**未落盘**）。
- `已在种草社区（第 1 轮）` → `本期点赞数 16/20`。
- `随机向右 11 次（总页数=1958, 上界=25）` → 11 次 `向右翻页 -> (1204,346)`。
- `本页候选 3 个, 随机取 2 个` → 点 (737,552) **胶囊已消失, 确认点中**（3→2）→ 点 (1061,552) **胶囊已消失, 确认点中**（2→1）→ `第 1 轮结束, 还差 0 次`。
- `community_close score=1.000 -> (1246,26)` → `社区页特征已消失, 视为已退出` + `重新看到主界面右侧导航入口, 归位确认`。
- 结果 `{'ok': True, 'entered': True, 'liked': 2, 'reason': ''}`。

### 验证

- `flow_claim.json` / `flow_signin.json` `json.load` 通过；结构复核（signin 顶层 1 步 / 内层 6 步 / 末步 else 3 子步；claim fail_do 结构正确）。
- 部署脚本 `py_compile community_like.py` OK；脱困链实机验证（见 ③）。

### 待办 / 新发现

- ✅ **已修**：`pollin.click_top_right_close` 的 `close_family` 阈值原统一取 **0.65**，在「非家族面板」的任意画面上
  以 0.72~0.84 分误命中右上角并空点（escape_probe2.log: 0.823@(1229,32) / 0.839@(1183,119)；escape_probe.log: 0.726@(1174,110)），
  而真命中为 0.946 → 改为 `CORNER_CLOSE_TEMPLATES` 按模板分阈值字典，`close_family` 取 **0.88**（对齐注册表 `data/close_buttons.json`），
  其余三个模板暂无实测误命中、维持 0.65 不动。
  离线复核（真实模板匹配，非仿真）：`friendlist_now.png` 残局里 close_family 最高 **0.726 < 0.88 → miss**（原先会命中空点），
  四个模板全 miss → 走「点右上角区域中心」的既有兜底；`py_compile pollin.py` OK。
  注：`cur_state.png` 里 `close_online_small.png` 仍以 0.953 命中（跨场景误匹配已列待办，需专属模板；该分支仅在
  `ensure_home` 的**未识别场景**兜底处，主界面/家园会在前面提前 return，实际无影响）。
- `already_liked_today` 仍是占位（恒 False），待每日任务模块就绪后替换。
- `[未知步骤] None` 日志噪音未修；`find_arrow` 主界面误命中未修；git 仍未 commit。
- ✅ **`close_online_small.png` 跨场景误匹配：已修（2026-09-30，见里程碑 58）**。以下为 09-29 的调查记录：
  - **根因**：该模板仅 **17×21 px**，内容就是「粉底白✕」——**游戏里所有面板共用的关闭字形**，故在哪里都像。
    实测（区内最高分）：注册表区域 `[0.84,0.11,0.89,0.16]` → cur_state **0.942**@(1097,111)、家园 **0.897**@(1143,121)、
    like_exp_before **0.941**@(1096,92)；pollin 区域 `[0.90,0,1.0,0.16]` → 普遍 0.94~0.98。
    → **靠收窄区域/提高阈值治不了**（真值就是这么高）。
  - **既定方案（与已成功的「跳转页签」同款）**：改用 `anchor_color`，以面板**标题文字**为锚，
    在右侧 dx_range 内按颜色找关闭钮 —— 锚点文字不同 → 天然不会被其它面板的同形 ✕ 误命中；
    随后把这个 17×21 通用小模板从注册表 + `flow_claim.json`(L78) + `flow_social.json`(L27) 一并**退役**。
    摇钱树子面板同理（用「摇钱树」做锚或收窄 region）。
  - **阻塞原因**：2026-09-29 10:06 定向采集时，模拟器 `127.0.0.1:16384` 跑的是**《明日方舟》**（OCR 读到
    「ARKNIGHTS / 鹰角网络 / 开始唤醒」），不在《小花仙》上，拿不到「在线礼包」面板的标题/✕ 几何。
    （已知 ✕ 约 @abs(1105,97)（= `flow_claim` fallback_rel 0.8633,0.1347）；标题位置需面板实拍才能定 dx_range/dy_tol。）
  - **待办**：游戏切回《小花仙》后 → 打开「在线礼包」面板实拍 + OCR 量标题/✕ 几何 → 加 anchor_color 条目 →
    退役旧模板 → 跨场景复测（要求：面板内命中，cur_state/家园/好友列表残局均不命中）。

---

## 2026-09-30 · close_online_small 跨场景误匹配修复（改走「场景锚点」，里程碑 58）

用户切回《小花仙》后完成。**方案：不再靠那个 17×21 的通用字形，改用与「跳转页签/提示」同款的 `anchor_color`。**

### 实拍取证（打开「在线礼包」面板，源 debug/z_panel2.png）
- 面板标题「在线礼包」@abs(202,90)（OCR score 0.784）；关闭钮（粉花+白✕）@abs(1105,97)（与 `flow_claim` 旧 fallback 0.8633,0.1347 完全一致）。
- ⚠ **dx_range 必须显式给 [700,1100]**：用默认 [150,400] 会命中标题栏里的**装饰粉块** @abs(553,96)（错位）。

### 改动清单
1. **`data/close_buttons.json`**：新增 `anchor_color` 条目「在线礼包面板标题右侧关闭（在线礼包界面）」
   （anchor `在线礼包` / dx_range [700,1100] / dy_tol 60 / min_score 0.4 / 粉色 HSV[150-175,80-255,90-255] area 300~3000），
   插在「提示」条目之后、corner 类之前（**锚点优先于 corner**）。
2. **`flows/flow_claim.json`**（7.1 退出，原 L78-79）：
   `click_template(close_online_small.png)` + `close_dialog(only_types=[corner_pink_small])`
   → **`close_dialog(only_types=['anchor_color'])` ×2**（锚点 + 复核再关一次）。
3. **`pollin.py`**：`CORNER_CLOSE_TEMPLATES` 剔除 `close_online_small.png`（通用兜底里的"随机误点生成器"）
   与 `close_signin.png`（资源文件根本不存在，死条目）；只留 `close_family`(0.88) / `close_corner_pink.png`(0.65)。

### 为何**不删**注册表的 `corner_pink_small` 条目
它是**共享型**定位：花灵派对「时长礼包」(flow_claim L115) 与「爱心记录」等面板**只有它有效**
（`_dev/_stage_faa/PROGRESS.md` 记录：这些面板 `corner`/`corner_white` 均无效）。故保留，靠**注册表顺序**（排在锚点类之后）保证在线礼包场景优先走锚点。

### 验证（`find_all_close_buttons` 实跑，非仿真）
- **面板 z_panel2.png**：新条目 **HIT (1105,97)** ✓（同场景 corner_pink_small 亦命中 (1104,96)，但锚点排在前面 → 被选中）。
- **噪点场景全部无锚点命中**（新条目名不在命中列表）：`z_before2`(主界面) / `hb_home`(家园) / `cur_state` / `L_first`(花灵派对?) / `like_exp_before`(社区页) / `friendlist_now`(好友列表残局)。
- `json.load` 8 份 flow/注册表全过；`py_compile pollin.py` OK。

### 复测/顺带发现（→ **两条均已于 09-30 处理，见里程碑 59**）
- 注册表 `corner_pink_small` 仍是共享型小✕，在 主界面 0.957@(1112,100) / 家园 0.897@(1143,121) / cur_state 0.942@(1097,111) 也能命中；
  但它**排在锚点类之后**且一般不是首个候选，实际影响小（保留原因见上）。
- `flow_social.json` 4.1 关摇钱树子面板仍用 `close_online_small.png`（tight region `[0.84,0,1.0,0.30]` + th 0.65）：
  它紧随「摇钱树面板已打开」之后执行，风险低；若要彻底根治可同样改为「摇钱树」锚点（需再实拍一次该子面板）。
- `like_exp_before` 场景里 `close_family` 模板以 **0.896** 命中 (1245,27)（> 现阈值 0.88，真命中 0.946）——
  阈值余量偏小，若要更稳可提到 0.92（仅 1 个真命中样本，暂未动）。

---

## 2026-09-30 · 摇钱树子面板关闭加守卫 + close_family 阈值提到 0.92（里程碑 59）

承接里程碑 58 结尾的两条「顺带发现」，用户「执行吧」批准后落地。

### 1. `flow_social.json` 4.1 摇钱树子面板关闭 → 改为「区域守卫 + 模板」

**实拍取证**（打开摇钱树子面板，源 `debug/z_yaoqian.png`）：
- 面板内容 OCR 仅 11 块（`家族等级LV.8` / `浇水奖励` / `个人资金` / `浇水` / `今日浇水次数：`@abs(1067,565) / `0/3`@(1188,565) …）；
- **标题栏 y<130 无任何文字块** → **无法照搬里程碑 58 的 `anchor_color` 锚点方案**（没有文字可当锚）；
- 旧关闭 fallback (1200,64) / 实测模板命中 (1202,64) 0.951。

**改动**（原 `click_template(close_online_small.png, 0.65, region [0.84,0,1.0,0.30])` 外面套一层 `if_text`）：
```json
{ "type": "if_text", "text": ["今日浇水次数"], "min_score": 0.4,
  "region_rel": [0.78, 0.74, 1.00, 0.84],
  "then": [ { "type": "click_template", "template": "close_online_small.png", "threshold": 0.65,
              "region_rel": [0.84, 0.0, 1.0, 0.30], "fallback_rel": [0.938, 0.089], "delay": 2.0,
              "name": "关闭摇钱树子面板(守卫:今日浇水次数)" } ] }
```
> 偏差说明：里程碑 58 设想的是「同样改『摇钱树』锚点」，实拍后发现该面板标题栏无文字、锚点方案不可行，
> 故改为**用它独有的「今日浇水次数：X/3」做门禁**（等价于「收紧到专属区域」，符合 §10 的教训口径）。

**为何必须加守卫**（离线真实模板匹配实测）：
- `close_online_small.png` 在**家族活动预界面**上以 **0.980**@(1245,25) 命中 —— 比真关闭钮 `close_family` 的 0.946 **还高**，
  且落点 (1245,25) 正是预界面的关闭钮 → **无守卫时的点击会把预界面一起关掉**，4.1.2 又得重新 `navigate`（里程碑 56 修过同类问题）。

**实机验证**（`debug/z_verify_*.png`，真实引擎 + 真实模拟器）：
| 场景 | 守卫 | 结果 |
|---|---|---|
| 摇钱树子面板开着（`[if_text] ... -> HIT`） | HIT | `close_online_small` 0.951@(1202,64) 点击 → 面板消失、**停在家族活动预界面** ✓ |
| 家族活动预界面（`[if_text] ... -> MISS`） | MISS | **一次都不点**，画面不变、预界面仍在 ✓ |

### 2. `close_family` 模板阈值 0.88 → 0.92（两处）
- `pollin.py` 的 `CORNER_CLOSE_TEMPLATES["close_family"]`：0.88 → **0.92**
- `data/close_buttons.json`「家族活动右上角关闭」的 `template_threshold`：0.88 → **0.92**
- 依据：社区页 `like_exp_before` 以 **0.896**@(1245,27) 误命中（> 0.88）；假命中样本 0.726 / 0.823 / 0.839 / 0.896，真命中 0.946。
- ⚠ **已记录的风险**：真命中目前**只有 1 个样本**（0.946），提到 0.92 后余量仅 **0.026**；若日后家族面板出现漏关，先怀疑此值。
- **实机复核**：家族活动预界面收尾 `close_family` 仍以 **0.946**@(1245,27) 命中 ✓（提到 0.92 后照常关得掉），随后正确回到户外主界面。

### 文档同步
`docs/FLOWS.md`：§4.1 共用预界面说明、§4.1.1 第 4 步（重写为守卫结构 + 为何要守卫）、§10 右上角兜底阈值段落（0.92 + 风险）。

---

## 2026-09-30 · 首次推送（里程碑 60）—— 发现远端历史曾被重写，改以「重挂」方式入仓

用户指示「提交代码并推送」。执行中发现**远端 main 已被重写并强推过**，本轮据此调整了推送方式。

### 关键事实（务必记住）
- 本地 `origin/main` 引用原停在 `0e61c34`；`git fetch` 报 **forced update `0e61c34...b1456cd`**。
  远端同里程碑的提交 message 相同但 **hash 全不同**（本地 `0e61c34` ↔ 远端 `f581bec`）= 历史被重建过。
- 远端多出两个提交，理由写在 commit message 里：
  - `9d35117 fix(security): 取消跟踪 data/config.json, 清除硬编码真实账号与账号写库键名`
  - `b1456cd docs: 记录敏感数据清除过程与验证证据, 补充 config.example.json 用法`
- 即：**远端是「已净化」的历史，本地这条线是净化前的旧谱系**；两边已分叉（本地独有 10 提交 / 远端独有 11 提交，merge-base `cb358eb`）。

### 为什么既不能 force push 也不能 rebase/merge
- force push 会用旧谱系覆盖远端 → 把已清除的真实账号数据重新发布到 GitHub。
- rebase/merge 本地的 10 个旧提交 → 同样把含真实账号的 `data/config.json` 内容重放进历史（**advisor 曾建议 rebase，核对后否决**）。

### 实际做法（已成功推送）
1. 先建安全分支 `local-old-lineage-20260930`（= 旧谱系提交 `a125497`）兜底。
2. `git reset --soft origin/main`（只移动 HEAD，不动工作区/索引），再 `git restore --staged` 撤回四组**出仓删除**
   （`PROGRESS.md` / `dev_tools/` / `data/click_log.json` / `config/maa_option.json`）——**用户裁定：这批删除本次不推，远端保持跟踪**。
3. 结果提交 **`8bef259`（父提交 = `b1456cd`，35 文件，+2507/-200）**，`git push origin main` 为 fast-forward，
   远端 `main` = `8bef259`，**未改写远端任何历史**。
4. 安全复核：`data/config.json` 两侧都不存在（净化的 `9d35117` 成果保留）；本地 README / `config.example.json`
   均为净化后的版本（内容更新且不含真实账号），已作为最新版入库。

### 遗留 / 待办
- **过渡态**：本轮入库的 `.gitignore` 已宣布六区契约出仓 `dev_tools/`、`PROGRESS.md`、`HANDOFF.md`、`docs/DEV_PROMPT.md`、
  `data/` 运行状态、`config/`，但**远端仍跟踪这些文件**（删除未提交）。要不要真删，待用户定夺。
- 本地工作区常驻三处「未提交差异」（属正常，勿误提交）：`PROGRESS.md`（本地版含里程碑 52~60，远端版含安全清除记录）、
  `data/click_log.json`（本机运行知识库，比远端新，**含账号类键名风险，切勿提交**）、`dev_tools/*`（已物理移出仓库到 `_dev/dev_tools/`，显示为 deleted）。
- 网络：GitHub 连通性不稳（推送途中出现过 `Connection was reset` / 502），重试后成功。

---

## 2026-09-30 · 日志工具时间预分析 + 修「采粉被记成家族活动界面」（里程碑 61）

用户提供 `faa_log_20260930_092739.txt`（1785 行），提出两件事：① 日志分析工具加**时间预分析**；
② 反馈「好友家园采粉时显示识别到家族活动界面」。

### 1. `_dev/dev_tools/analysis/log_triage.py` 新增 `-m timing`（时间预分析）

时间戳来源：日志里**只有 WebUI 的 `/api/screen` 访问日志带时间戳**（引擎几乎每步都拉截图 → 天然是「操作时钟」）。
本次日志 1785 行中 408 行带时间戳（覆盖率 23%，全部是 `/api/` 行）。

- `scan_timeline()`：按 `>>> 模块执行` / `<<< 模块完成` 切模块，把时间戳归到所属模块，算
  **模块耗时 = 末时间戳 − 首时间戳**、**相邻时间戳最大间隔 = 卡点候选**（附行号 + 向上跳过访问日志取到的前置原文行）。
- `print_timing()` 输出模块耗时表（开始/结束/耗时/占比/采样数/最大间隔/行号）+ 全局卡点 Top N。
- 速览（`digest`）新增「运行时长」行；argparse 加 `timing`，docstring/`DEV_PROMPT.md` 同步用法。
- **如实标注局限（重要）**：`energy`/`claim` 整段无 `/api/` 行（本次日志 03:05:09 之后时间戳就断了）→ 工具显式打印
  「无时间戳模块」与「耗时只是下限的模块」，不假装测到了。

**本次实测结论**：`social` 25分45秒（占观测时长 85%）是绝对大头；总时长 30分25秒中 `startup` 4分27秒、`signin` 6 秒。
卡点 Top6 全是 **60 秒 / 61 秒**的整齐间隔（L737→L871 连着 6 处），前置原文分别是
`[等待] 进入好友花园(第3次) 超时 45s`、`[OCR未命中]['抱歉']`、`[等待] 社交面板 命中 (4s)`……
→ 这不是"偶发卡顿"，而是**「请求/页面等待」按固定 60 秒档位超时**的地带，是后续优化的第一目标（对应 4.2 采粉的等待链）。

### 2. 修「采粉点击被记成 `家族活动界面`」——根因是场景从不复位

**证据**（本次日志）：**63 次点击被记进 `[家族活动界面]`**，全部发生在 4.2 采粉阶段，含 `快捷操作 23 / 采粉 16 / 弹窗关闭 12 / 社交 11 …`。
原文样式：`[记录] [家族活动界面] 按钮[快捷操作] 相对[0.6945, 0.95] 均值[…](样本40) 已存入 click_log.json`。

**根因**：`OCREngine._scene` 只在三处被赋值 —— flow 的 `scene` 字段、单步骤的 `scene` 字段、`navigate` 命中进入时置为目标场景。
**界面真的切换后没有任何地方复位**，于是 `navigate(家族活动)` 把场景钉在「家族活动界面」，之后同模块里的采粉/点赞点击全被误归。

**改动**：
1. `ocr_engine.py` 新增 public `set_scene(name, quiet=False)`（打印 `[场景] -> X`，同名静默）。
2. `pollin.py` 在界面切换点声明：`ensure_home`/`leave_garden` 确认归位 → `家园主界面`；
   `open_friend_list` 进入列表 → `好友列表`；`collect_one` 成功进园 → `好友花园`。
3. `community_like.py`：`enter_community` 进入 → `种草社区`；`leave` 确认退出 → `家园主界面`。
4. **数据清理**：`data/click_log.json` 的 `家族活动界面` 分组删掉 8 条采粉期误归条目
   （`快捷操作`(0.6906,0.9514, n=60) / `采粉`(n=35) / `社交`(n=28) / `在线礼包` / `菜单` / `花灵派对` / `家园` / `闪耀变身`），
   删前逐条比对了同名按钮在 `家园主界面`/`未分类` 的 rel（同一物理按钮）→ 27 条降到 19 条（余下均为家族活动功能自身按钮）。
   备份：`%TEMP%\click_log_before_scene_fix.json`。**保留** `浇水 n=13`（摇钱树浇水真实样本，只是场景本身偏）、`弹窗关闭`、
   `close_family.png`、`家族` 等，避免误删真样本。
5. 离线自检通过：引擎加载清理后 KB（16 场景）、`set_scene` 生效、场景优先未命中时正确回退扁平索引。
6. 文档：本文件 + `docs/FLOWS.md`（§4.2 / §4.3 各加「场景声明」段，写清根因）+ `docs/DEV_PROMPT.md`（工具用法 + 局限）。

### 待办 / 未处理（如实记录）
- **`家族活动界面` 的 `浇水`/`close_online_small.png` 仍是场景偏位的条目**（真按钮但记错场景），本次未动，待后续按需处理。
- **`未分类` 分组仍是脏的**（含把 Windows 全路径当按钮名、`采粉`/`快捷操作` 等跨场景重名条目）；
  `体力界面` 分组也残留 `社交/家族/家族活动/在线礼包/花灵派对/菜单` 各 n=1 的误归。均未处理。
- **`flow_social.json` 没有 flow 级 `"scene"` 声明**（对比 `entries.json` 的 navigate 目标与 `flow_claim.json` 的步骤级声明）：
  该模块进入 `navigate` 之前的点击会落在上一模块遗留的场景里。本次未改（需先确认 social 起始段到底应是哪个场景）。
- 本次改动**未实机验证**（需连模拟器跑一轮 social 才能看到 `[场景] ->` 与逐场景归类效果）。
- `log_triage.py` 的 60 秒档超时卡点已定位但**未优化**（属 4.2 等待链改造，待用户定夺）。

---

## 2026-09-30 · 修「闪耀委托挑战卡住」+ WebUI 日志落盘 / 关闭确认（里程碑 62）

用户提供 `faa_log_20260930_130955.txt`（707 行）反馈两问题：① 社交任务-闪耀委托挑战卡住；
② 误关 WebUI 后无法下载日志、重开 html 变新页面。代码修复已落地；**问题②已实机验证通过**（详见下方「验证（WebUI 问题②）」），问题①待连模拟器复验。

### ① 闪耀委托挑战卡住的根因：委托全屏子页**右上角没有关闭 X**

**证据链**（`faa_log_20260930_130955.txt`）：
- L162-186 委托挑战执行成功（`参与挑战` → … → 确认）。
- L188-201 退出失败：`close_family` 模板**恒 0.683 < 0.75 不命中**，回退 (1245,27) 点在空白处 ——
  **委托挑战是全屏子页，右上角没有关闭 X**；真实出口是**左上角「返回」箭头**（OCR `家族@(45,27)` 在左上角）。
- L209-242 因未退出，后续 pollin 空转约 12 分钟；L607-668 energy `《闪耀变身》` 3 轮全 miss；L708 用户手动停止。

**判据区分**（子页 vs 家族 2×2 网格，实机确认）：
- 委托子页独有文字：**「委托排行」「距离结束」**（家族网格不显示）。
- 家族网格独有文字：**「家族首页」「家族排行」「摇钱树」**。
- 网格右上角有关闭 X（`close_family.png` 真命中 0.946 / 阈值 0.92）；子页右上角**无**。

**改动**：
1. `flows/flow_social.json`（2 处）：
   - 4.1.2 刷完委托后：**新增两段式退出** —— ① `if_text(['委托排行','距离结束'])` 命中则 `click_rel(0.035,0.038)`
     点左上角返回 → 回家族网格；② `if_text(['家族首页','家族排行','摇钱树'])` 命中则
     `click_template('close_family.png', 0.92, region [0.90,0,1.0,0.15], fallback (0.9727,0.0375))` 关网格回主界面。
   - 4.1 收尾同样改造：先管子页分支（左上角返回），再管网格分支（右上角 X），close_family 阈值 0.75→**0.92**。
   - `json.load` 通过（21 steps）。
2. `pollin.py`：
   - 新增 `in_delegate_subpage(eng, img=None)`：`['委托排行','距离结束']` 任一命中即判为委托全屏子页。
   - `ensure_home` 在 `in_family_panel` 分支**前**加委托子页脱困分支：命中则 `click_rel(0.035,0.038)`
     （点左上角返回）后 `continue`（下一轮再关网格）；`close_family` 阈值 0.75→**0.92**（对齐注册表与里程碑 59）。
   - `py_compile` 通过。

### ② WebUI 关闭后无法下载日志 / 重开变新页面

**根因**：`_LOGS` 是 webui.py **服务端进程内存环形缓冲**，浏览器关掉只是失去「查看端」，服务端还在所以日志还在；
但 ① **服务端进程一旦重启/崩溃，历史日志永久丢失**；② 用户**误用 file:// 直接打开 webui.html** 得到全新静态页，
不连服务端 → 没有状态、也点不到下载（`/api/log_download` 在服务端）。

**改动**：
1. `webui.py`（日志落盘 + 运行状态）：
   - `_LOG_FILE = data/webui_runtime_log.txt`；`_log_persist(text)` 追加写盘；`log_append` 与 `_TeeOut.write` 都落盘；
     `_log_reload_history()` 在服务启动时读回内存 → **重启不丢历史日志**。
   - `_RUNNING_LOCK/_RUNNING` + `_set_running/_running`；`_run_daily_sel.job`/`_run.job` 开头置 True、finally 置 False；
     `_status()` 返回 `running` 字段。
   - `main()` 在 `serve_forever` 前 `_log_reload_history()` + `_set_running(False)`。
   - `py_compile` + import 测试通过（`import OK False True`）。
2. `webui.html`：
   - `location.protocol === 'file:'` → `showFileProtocolNotice()` 提示改用 `http://127.0.0.1:8765/`，
     并把**后续顶层代码整体包进 `else{}`** 使其干净退出（详见下方「顺带修的稳健性问题」）。
   - `beforeunload`：`runningFlag` 为真时弹确认「任务正在运行中, 关闭页面将失去实时监控。确定要离开吗?」。
   - `refreshStatus` 里 `runningFlag = !!s.running`；初始化 IIFE 加 file: 提前 return；刷新间隔改为 `setInterval(...,1500)` 同时刷截图+状态。

### 验证（WebUI 问题②：已实机验证通过）

首轮验证发现**日志文件根本没生成**，由此挖出落盘链路的最后一处缺口并补齐：

- **缺口**：启动阶段的横幅走**裸 `print()`**（此时 `_TeeOut` 还没挂到 stdout，它只在 `_run.job`/`_run_daily_sel.job` 内部安装）
  → 服务启动后 `data/webui_runtime_log.txt` **永远不生成**，整条落盘链路无从验证。
  另 `_log_persist` 未保证 `data/` 目录存在（全新克隆可能缺 → 静默 `except` 吞掉，无人知晓）。
- **补丁**：① `_log_persist` 首次写盘前 `_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)`；
  ② `main()` 在 `_log_reload_history()` 后 `log_append("[webui] 服务启动 <时间> -> <URL>")`，让启动即有落盘内容。
- 证据链（全部实跑，非仿真）：
  1. 启动服务 → `data/webui_runtime_log.txt` **生成**，内容为 `[webui] 服务启动 2026-09-30 23:58:32 -> http://127.0.0.1:8765/`。
  2. `GET /api/log?after=0` → `next=1`，1 条分片，内容同上（**分片下标语义**与 `_log_reload_history` 把整段历史当 0 号分片相容）。
  3. `GET /api/log_download` → **HTTP 200**、`Content-Disposition: attachment; filename="faa_log_*.txt"`，
     正文 `# 总行数: 1` + 启动行。
  4. **核心诉求验证（关掉 webui 再重开）**：停服务 → 文件**仍在磁盘**（8765 只剩 TIME_WAIT）→ 重启 →
     `/api/log?after=0` 返回 **2 条分片** = 上一会话那行 + 本次启动行；`/api/log_download` 报 `# 总行数: 2`，两行俱全。
     → 证明「服务重启后历史不丢、重开仍能查看与下载」。
  5. **浏览器实测**（正常 HTTP 访问）：页面正常渲染、**控制台零报错**、控件齐全（切换界面/关闭服务/截图区/日志区）、
     自动刷新正常、日志区可见 `[webui] 服务启动 ...` 行。
- **顺带修的稳健性问题**：`showFileProtocolNotice()` 会清空 `document.body`，但同一 `<script>` 顶层后续还有
  `$("view-toggle").onclick` 等语句 → file:// 模式下必然空引用抛错。已把后续顶层代码整体用 `else{}` 包住，
  使 file:// 分支**干净退出**（HTTP 模式行为完全不变）。`node --check` 校验 script 块 **SYNTAX OK**。

### 验证（问题①：待实机）

- `flow_social.json` JSON 校验 OK（21 steps）；`pollin.py`/`webui.py` `py_compile` OK；`webui.py` import 测试 OK。
- 问题①（委托子页两段式退出 + `ensure_home` 子页脱困）**仍未实机验证**——本机 `adb` 不在 PATH、模拟器未连接，
  需连上模拟器跑一轮 social 才能看到真实退出效果。

### 待办 / 未处理

- 问题①**待实机验证**：连模拟器跑一轮 social，确认「委托排行/距离结束」判据命中 → 点左上角返回 → 关家族网格 → 回主界面；
  以及 `ensure_home` 在委托子页残局下的脱困走向。
- file:// 提示与关闭确认弹窗的**浏览器实景**未逐项复现（file:// 不在浏览器子agent 支持范围内；关闭弹窗需真实关闭动作），
  但代码已通过 `node --check` + 正常模式零报错实测。
- 上一轮遗留（里程碑 61）不变：`家族活动界面` 残留 `浇水`/`close_online_small.png` 场景偏位条目；`未分类`/`体力界面` 脏分组；
  `flow_social.json` 无 flow 级 `scene` 声明；set_scene 效果未实机复验；4.2 等待链 60 秒档超时未优化；git 未 commit。

---

## 2026-10-01 · 登录后「公告」窗口的关闭逻辑（里程碑 63）

用户上传 `faa_log_20261001_021736.txt`（163 行）反馈：登录界面**会不定期弹出「公告」**需要关掉，
当前界面正卡在公告页，弹出顺序在点「登录」之后。

### 日志证据链

- L39-105：切号 → 选账号 → 点「登录」@(754,394) 成功。
- L122：`if_text(['点击进入游戏','进入游戏']) -> MISS`；此时登录页页脚「健康游戏忠告」仍可读 → **公告还没弹**。
- L124：`[未知步骤] None` —— 流程里的 `{"_note": ...}` 文档节点被当成步骤执行（噪音）。
- L163：`wait_text(['社交','家园','仙境花园'])` 读到的正是**公告面板**：`公告@(175,91) | 版本公告@(173,180) | 维护公告@(172,273) | 9月30日版本更新@(382,359) | 防沉迷说明@(173,365)`。
- L166：`[等待超时] (25s)`；L140 用户已先按停止，收尾脱困分支没机会跑到。
> 时序结论：**公告是延迟弹出的**（登录后 19s 未弹、48s 已弹），固定 25s 的 `wait_text` 必然被它吃掉。

### 实测采集（走本体定位器，不靠猜）

- 守卫文字可识别：`版本公告@(173,181)`、`维护公告@(172,273)`、`防诈骗提示@(173,457)`。
- 关闭钮：通用 ✕ 模板 `close_online_small.png` 在区域 `[0.80,0.05,0.92,0.20]` 内 **score=1.000 → (1104,96) = rel(0.8625,0.1333)**。
- `find_all_close_buttons` 在本画面**唯一命中**就是注册表既有的 `corner_pink_small（在线礼包右上角粉色圆形关闭）`
  → 说明 `close_dialog` 本来也能关掉公告，只是日志里没跑到。
- ⚠ **`公告` 不能当锚点**：关键字是子串匹配，会撞上「版本公告」——实测 `locate('公告')` 落在 (199,180)，即版本公告那一行。

### 改动

1. `flows/flow_startup.json`：原单条 `if_text(['点击进入游戏','进入游戏'])` → 换成
   **「主界面快速跳过 + 有限轮询关公告」**：`if_text(主界面底部导航)` 命中则整块跳过（不退化成空转），否则
   `retry_loop(max_rounds=8)` —— 每轮先 `if_text(['版本公告','维护公告','防诈骗提示'])` 命中就
   `click_template('close_online_small.png', 0.85, region_rel=[0.80,0.05,0.92,0.20], fallback_rel=[0.8625,0.1333])` 关公告；
   再 `if_text(['点击进入游戏','进入游戏'])` 命中就 `click_text(..., mark=true)`；两都没中则 `fail_do: sleep 3` 进下一轮。
   → 边关公告边等按钮，覆盖实测约 48s 的延迟弹出。`json.load` 通过（8 steps）。
2. `ocr_engine.py`：`run_step` 开头加 `if not s_type: return` —— 纯文档节点（`{"_note": ...}`）不再落到末尾
   `[未知步骤] None` 刷噪音（本流程与 `flow_social.json` 都在用 `_note`）。`py_compile` 通过。

### 验证

- **点击目标**：在**真实公告画面**上用本体 `locate_template` 实测 score=1.000 @(1104,96)（探针脚本，已删）。
- **负向路径（实跑）**：在真实设备上单独执行新步骤。此时公告已不在（画面已是「双生签到/童话邮差」活动页），
  守卫正确判 MISS → 连续 8 轮**一次坐标都没点**、`_note` 也不再打印 `[未知步骤]`，复核「公告不存在」。
  → 证明无公告时该逻辑**不会误点**。
- **正向路径（未实机）**：公告在时点 (1104,96) 能否真正关掉面板，尚未端到端跑到（公告不定期，本次未复现）。
  > `close_online_small.png` 在本项目属「通用 ✕ 字形」，单用会跨场景乱命中（见里程碑 59）；这里靠
  > **唯一文字守卫 + 紧区域**约束，正是 memory 里记录的推荐方案。

### 待办

- 公告真弹出时跑一轮 startup，确认点 (1104,96) 确实关闭面板、并随后点到「点击进入游戏」。
- `retry_loop` 最后一轮仍打印「未命中, 脱困重试」（其实已无下一轮），与项目「如实打印」约定略有出入，本轮未改。

---

## 2026-10-01 · WebUI 日志保存改造：离线快照 + 停轮询（里程碑 64）

用户提问「关闭服务后，日志似乎不会刷新，是有意为之吗？」→ 追问「为什么」→ 提出自己的 4 条改造设想 → 拍板。
结论：**不是有意为之**，是两个独立实现副作用叠出来的；日志数据一条未丢（`_LOG_FILE` 只追加）。

### 两个独立机制（都定位到行）

1. **点「关闭服务」= 整页被替换**：`webui.html` 关闭成功后执行 `document.body.innerHTML = "Web UI 服务已关闭…"`，
   整体覆盖 → 日志区 `#log` 连同 header、按钮一起被销毁。看起来像「日志不刷新」，实为**承载日志的页面没了**。
   服务端 `_shutdown()` 那边照常 `log_append` 并落盘。
2. **服务重启后分片游标失效**：`_LOGS` 存的是 `_TeeOut.write()` 的**写入分片**（`print("abc\n")` 产生 2 个分片），
   `logCursor` 是**分片下标**。重启后 `_log_reload_history()` 把整个磁盘文件当成 **1 个**分片塞回 → `len(_LOGS)=1`，
   而前端游标仍是旧的大数 N → `_log()` 判 `after >= len(_LOGS)` → 长期返回 `{"next": N, "lines": []}`；
   `pollLog` 只在 `lines.length>0` 时更新游标、`catch(e){}` 又静默 → **无自愈出口**，观感即「冻住」。
   > ⚠ 关键洞察：重启后 `/api/log` 是 **HTTP 200 + 空数组**，**不是报错**，所以不能靠 `catch` 判断「服务重启过」。

### 用户拍板的边界（本轮据此实施）

- **关页面不关服务** → **已经是现状，零改动**：新页面 `logCursor=0`，`/api/log?after=0` 返回 `_LOGS[0:]` 全量。
  两个备选均否：a) 浏览器端缓存 —— 与现状重复、localStorage 仅 5~10MB 且同步写会卡 UI；b) 「挂机标记起点」—— 非必需。
- **服务已停（ctrl+c / 误关控制台）但页面还开着** → 保存日志必须仍可用 → 新增**客户端离线导出**。
- **点按钮关服务 = 主动行为** → 保持整页替换，**不做**非破坏式改造（防护只为误操作准备）。
- **第 4 条「启动时清空日志缓存」自动失效**：其前提是采纳浏览器端缓存方案，已否；服务端文件保持 append-only
  —— 这恰好保证「服务端导出 ⊇ 页面快照」，「用户可选保存旧日志」零成本成立。
- **「服务重启但页面仍开着」的盲区不做 epoch resync**：用户判定旧页面此时即**用户自控的快照**（可自行选择保存），
  新页面/刷新则天然完整（`after=0`），无需额外机制。

### 改动（全部在 `webui.html`）

1. 新增 `const logChunks = []`，`pollLog` 内 `logChunks.push(line)` 留存**原始分片**。
   > 离线导出必须 `logChunks.join("")` 才与服务端 `"".join(_LOGS)` 等价；按 DOM 的 div 拼行会多出空行、断行错位。
2. `$("log-save").onclick` 由 `location.href = "/api/log_download"` 改为 `saveLog()`：
   服务端可达 → `fetch` 后转 Blob 下载（**页面不跳转**）；不可达 → 用 `logChunks.join("")` 生成快照 txt（带 BOM + 头部注释）。
   > 顺带干掉旧隐患：原 `location.href` 在服务已死时会把浏览器**导航到打不开的地址**，为保存反而丢掉页面与页面上的日志。
3. `pollLog` 开头加 `if(!logPolling) return`；`shutdown-btn` 成功回调里 `logPolling = false` + `clearInterval(autoTimer)`。
4. `run-btn` 重置处补 `logChunks.length = 0`（原处已有 `$("log").innerHTML=""` + `logCursor = 0`），保持快照与页面显示一致。
5. 「保存日志」按钮补 `title` 说明双模式行为。

### 验证（实跑）

- `node --check` 校验 script 块 **SYNTAX OK**（临时 js 写在 `%TEMP%`，已删）。
- 起服务 → `/api/status` 200；`/api/log?after=0` → `next=2`（历史分片 + 本次启动行）。
- **路径①（关页面再重开，服务在跑）**：浏览器新加载页面后，日志区即出现服务启动记录 → 确认 `after=0` 拉回全量。
- **路径②（服务端可达时保存）**：切到测试界面 → 点「保存日志」→ `/api/log_download` **HTTP 200**、地址栏 URL **未变**（无整页跳转）、
  控制台**无新增 JS 异常**。
- **路径③（服务已停时保存）**：停掉服务（8765 无监听）后**不刷新页面**、在同一页面再点「保存日志」→
  `/api/log_download` 请求失败、URL 仍未变、页面**未被替换成浏览器错误页**、**无新增 JS 异常**（新增 3 条均为
  `net::ERR_CONNECTION_REFUSED`，指向 `/api/log`、`/api/screen`、`/api/status`）→ 证明 `catch` 分支被走到、离线快照路径已执行。
  > 诚实注明：自动化浏览器无法观测 blob 下载动作本身，**未端到端确认落盘文件**（见待办）。
- **路径④（点按钮关服务）**：重启服务 → 刷新页面 → 点「⏻ 关闭服务」并确认 confirm/alert → 页面变为
  「Web UI 服务已关闭。重新启动请运行 start_webui.bat 或 python webui.py」、URL 未变；随后**静置 6 秒**
  控制台消息数 **10 → 10 未增长** → 证明轮询与自动刷新定时器确实已停。

### 待办

- 自动化浏览器观不到 blob 下载落盘：建议在真机浏览器上、**服务已停**的状态下点一次「保存日志」，
  确认 `faa_log_snapshot_*.txt` 落盘且内容与页面一致（分片拼接保真）。
- 旧页面在缓冲重新长过旧游标后会自行「解冻」，那时起点落在某分片中间，页面顶部可能冒出一个半行片段
  （仅影响该页显示，不影响服务端导出与新页面；刷新即消失）。

---

## 2026-10-01 · 多 agent 协作接口：项目总纲 + 合并闸门（里程碑 65）

用户需求两条：①「给项目留一个其他 agent 可以开发本项目的**接口**」——能访问项目文件与文档、调用项目代码、
做日常开发事务，并使其成果易于合并；②「在原有分区架构基础上整理项目，形成一个**新文档**」——含项目基本信息、
架构、技术方案、进度、待办，以及其他 agent 接手的必要信息与开发标准。

### 决策（按用户"工作量最低 / 效果最优 / 最不破坏架构"口径）

- **不新增 HTTP API、不建 MCP server、不加新依赖**。「接口」= **文档契约 + 一个校验脚本**：
  - **入口契约** = `docs/PROJECT_GUIDE.md`（接手 agent 的唯一入口）；
  - **可执行约定（合并闸门）** = `tools/check_project.py`。
- 合并方式：**不引入复杂 git 流程**，靠「文件归属分区表 + 校验脚本」让并行成果干净落到同一项目。
- 归属判定：`PROJECT_GUIDE.md` 与 `DEV_PROMPT.md`/`PROGRESS.md` 同级 → **其他区（出仓）**；
  `tools/` 是"克隆后即需"的闸门 → **代码区（入仓）**。

### 改动

1. **新增 `docs/PROJECT_GUIDE.md`（其他区）** —— 项目总纲 / 接手接口，共 10 节：
   基本信息、架构（双层 + 目录树 + 6 区 + 入口）、技术方案（三通道/知识库/关闭钮注册表/navigate/脱困/22 种步骤）、
   进度摘要（指向 PROGRESS.md）、待办、**接手须知（必须阅读顺序+环境）**、开发标准（硬性约束/踩坑）、
   **日常开发工作流**（修 bug / 加功能 / 采集 / 交付四套流程）、**文件归属分区表（A~J 区，谁能改哪些文件）**、
   合并闸门与检查清单。
2. **新增 `tools/check_project.py`（代码区）** —— 合并闸门，静态三查 + 地图：
   ① `flows/**/*.json` 与 `data/*.json` 全部可解析；② 递归比对流程里所有 `type` 是否在
   **从 `ocr_engine.py` 实时提取**的步骤类型集合内（防 typo/未支持步骤，避免硬编码漂移）；
   ③ 代码区全部 `.py` 用内置 `compile` 做语法校验（不落 `.pyc`）；④ 文档同步软提示。
   附 `--map` 打印项目地图（目录职责/常用命令），供接手 agent 秒级定位；`-v` 逐项明细；退出码 0/1。
3. **同步 6 区契约**：`docs/DEV_PROMPT.md` 的 6 区表——代码区补 `community_like.py` 与 `tools/`、
   其他区补 `PROJECT_GUIDE.md`；「必须阅读」加为第 0 条；「交付规范」加第 0 条"过合并闸门"。
   `.gitignore` 其他区加 `docs/PROJECT_GUIDE.md`；`README.md` 目录树补 `tools/`。

### 验证

- **实跑（闸门）**：`& ".venv\Scripts\python.exe" tools\check_project.py` →
  JSON **14/14** 可解析；步骤类型 **22 种**、流程中检查 **220 处**、未知 **0** 处；语法 **7/7** 通过；**退出码 0**。
- **负向测试**：临时造 `flows/_gate_selftest.json`（含错字 `click_txt`）→ 闸门精确报
  `[步骤] 未知步骤类型 'click_txt' @ flows\_gate_selftest.json.steps[0]`、**退出码 1**；测毕已删该临时文件。
- **归属校验**：`git check-ignore -v docs/PROJECT_GUIDE.md` 命中（出仓）；`git status` 显示 `tools/` 为
  待跟踪（入仓）——与设计一致。
- **`--map`**：正常打印项目地图。

### 待办

- 无（本里程碑为接口/文档类，无实机项）。后续里程碑请按 `PROJECT_GUIDE.md` §8 工作流执行，收尾过 §10 闸门。

---

## 2026-10-01 · 其他 agent 协作开发区 + 闸门预检（里程碑 66）

用户需求：新增一个**协作开发区** —— 其他 agent **只能在该区域内开发**，之后**等待合并**（新区域）。

### 决策

- 物理位置 `FAA_basis/_collab/`（工作区根，与代码区同级，**出仓**），与 `_dev/` `_test/` `_backup/` 同属出仓区；
  这样"其他 agent 只能在此写文件"是**物理约束**（不在 git 仓库内，不会直接改到代码区）。
- 区内结构：`inbox/`（待合并，一人一子目录）+ `merged/`（已合并归档）+ `README.md`（规则/格式/流程）。
- 提交格式：`inbox/<agent>/files/` 按**仓库相对路径**放拟合并文件（`files/flows/x.json` → `flows/x.json`）
  + `REPORT.md`（改动/验证/待定标项）+ `evidence/`（可选）。
- 分区契约由 **6 区 → 7 区**。

### 改动

1. **新建 `FAA_basis/_collab/`**：`inbox/`、`merged/`、`README.md`。README 写明硬性规则
   （只在本区写文件 / 可读可跑主项目 / 完成后停下等合并 / 主项目开发标准同样适用 / 新步骤类型须随引擎补丁）、
   提交格式、**合并流程（主 agent 执行）**、提交前自检清单。
2. **`tools/check_project.py` 增加第 5 项「协作开发区预检」**：`_collab/inbox/**` 的 JSON **硬判**可解析
   + 步骤类型**软提示**（其他 agent 可能随引擎补丁一并合并）+ 打印「待合并清单」（缺 `files/` 或 `REPORT.md` 标 ⚠）；
   `--map` 与模块文档串补上 `_collab`。
3. **契约同步**：`docs/DEV_PROMPT.md`（标题 6 区→7 区 + 新增「协作开发区」行 + 新增约束条）、
   `.gitignore` 头注释；`docs/PROJECT_GUIDE.md`（§2.3 分区表 + §6 新增「其他 agent」段 + §8.5 协作开发流程 +
   §9 新增 **K 区** + §10 第 4 项与检查清单）。
4. **顺手更正 + 销项**：`PROJECT_GUIDE §5 待办` 中「修正流程名匹配歧义」经查**代码已实现**
   （`ocr_engine.select_flow` 已是“精确名优先 + 子串次之”，L1820），标为已完成；同时把 `PROGRESS.md`
   §4 该条**销项**（`[ ] → [x]`，附实现位置 L1820-L1833），并把 §5 技术要点中的同项描述同步为“已修”。

### 验证

- **闸门实跑**：`.venv\Scripts\python.exe tools\check_project.py` → JSON **14/14**、步骤 **22 种 / 220 处 / 0 未知**、
  语法 **7/7**、协作区「**待合并 0 份 / 已归档 0 份**」、**退出码 0**。
- **负向测试**：在 `_collab/inbox/_selftest/bad.json` 造非法 JSON → 闸门精确报
  `[协作区] JSON 解析失败: …\_collab\inbox\_selftest\bad.json -> Illegal trailing comma …`、
  同时列出「待合并 1 份」、**退出码 1**；测毕已删该目录（`_collab/` 现仅 inbox/ merged/ README.md 三项）。
- **越界自证**：`_collab/` 位于仓库之外，主仓 `git status` 不会因其他 agent 在协作区写文件而变化 —— 物理隔离成立。

### 待办

- 无。后续其他 agent 的成果按 `_collab/README.md` §4 的合并流程处理（读 REPORT → 落位 → 过闸门 → 归档 `merged/`）。

---

## 2026-10-02 · 协作区合并：日志生命周期修复 + 全项目 Bug 修复（里程碑 67）

**来源**：协作开发区 `_collab/inbox/` **两支**其他 agent 提交，按 `_collab/README.md` §4 合并流程评审后合并。

### 提交内容

1. **`trae-log-20261001`（日志生命周期）** —— 需求#4：服务每次启动**清空**日志缓存，
   修「重开 webui 仍看到上一次会话残留日志」。改 `webui.py`：
   `_log_reload_history()`（启动载回历史）→ **`_log_reset_history()`**（`_LOGS.clear()` + 磁盘 `data/webui_runtime_log.txt` 以 `"w"` 截断重建）；
   同步更新 `_LOG_FILE` 注释与 `_log_download` docstring；`main()` 调用点改名。
2. **`trae-bugfix-20261001`（全项目审查 Bug 修复）** —— 通读代码区全量 Python/HTML/flows 后产出 BUG-1~6 修复（BUG-7~10 仅记录）：
   - `webui.py`：**BUG-1** `_run`/`_run_daily_sel` 加并发守卫（`if _running(): 409`）；**BUG-3** `_tplt_load` 由 `startswith` 前缀比较改为 `Path.relative_to`（防 `debug_evil/` 兄弟目录绕过）。
   - `webui.html`：**BUG-1** `refreshStatus` 按 `s.running` 同步 `run-btn`/`maa-start` 的 disabled，onclick 立即禁用、失败恢复；**BUG-4** 点「运行」不再重置 `logCursor`/`logChunks`（只清 DOM 显示），避免 `cursor=0` 把服务端全量历史重新拉回。
   - `ocr_engine.py`：**BUG-2** `run_module` 找不到流程文件时 `return "fail"`（原只打警告仍误报 "ok"）；**BUG-6** `click_text` 回退链改用 `.get("rel")`（防旧格式条目 `KeyError`）。
   - `community_like.py`：**BUG-5** `like_some` 去重 `gap` 由硬编码 `1280` 改为 `eng.screen_w`，与 `like_at` 判定统一按实际屏宽。

### 冲突处理

- 两支**都改 `webui.py`**，但改动区域**互不重叠**（log 改日志生命周期 4 处 / bugfix 改 `_tplt_load`、`_run`、`_run_daily_sel` 3 处）。
  合并为同一文件后，分别对两支原件做 `git diff --no-index` 复核：`merged↔log` 仅剩 bugfix 的 9 增 1 删、`merged↔bugfix` 仅剩 log 的改动 —— 两边改动均已完整保留、无覆盖。

### 验证

- **闸门（合并后实跑）**：`& ".venv\Scripts\python.exe" tools\check_project.py` →
  JSON **14/14**、步骤类型 **22 种 / 220 处 / 0 未知**、语法 **7/7**、协作区「待合并 2 份」、**退出码 0**。
- **日志行为（合并后的 webui.py 落入隔离测试台 `_collab/…/evidence/testbed`，桩引擎）** → **10/10 PASS**：
  预置磁盘残留 JUNK → 启动后 `/api/log?after=0` 与磁盘文件均无 JUNK（截断生效）；会话中日志在页面重开时能全量拉回；**重启后无上一会话日志**、仍见本次启动横幅。
- **BUG-1 / BUG-3（合并后的 webui.py 起真实 HTTP 服务，临时测试台 `%TEMP%\faa_merge_verify`）** → **8/8 PASS**：
  运行中二次 `/api/run`、`/api/run_daily` 均 **409**；结束后可再次提交；`../ocr_engine.py` 与兄弟目录 `debug_evil/x.png` 均 **400「仅允许载入 debug/」**；`debug/nope.png`、`debug`（目录本身）报 **「文件不存在」**。
- **BUG-2 / BUG-6（导入真实 `ocr_engine.py`）** → **4/4 PASS**：`run_module({"flow":"flow_not_exist.json"})` 返回 `'fail'`；`click_text` 源码已无裸 `["rel"]` 取值。
- **BUG-5（静态）**：`eng.screen_w` 确实存在（`OCREngine` L110 初始化、L403 按截图尺寸赋值），gap 与 `like_at` 现已统一按实际屏宽。

### 待办 / 遗留

- **仅记录未修**（bugfix REPORT 中 BUG-7~10，本轮**未纳入**提交，保持提交范围不扩）：
  BUG-7 `pollin.collect_one` 快捷操作 toggle 重试可能把已开菜单点关；BUG-8 `flow_social.json` 占位 `if_config` 与正式功能写法相反；
  BUG-9 `webui.html` `pollLog` 成功行样式三元两分支皆空串（死代码）；BUG-10 `/api/log` 的 `after` 参数未防御负数。
  待用户决定是否另起修复。
- **待真机复核（未连 MuMu/浏览器）**：BUG-1 前端按钮 disabled 的实际观感、BUG-4 点「运行」后旧日志确不复现 —— 属前端行为，建议真机各复核一次。
- `docs/FLOWS.md` 本次**无需改动**（未改任何 flow；BUG-2 使 `run_module` 缺文件返回 `fail`，与 §0 已述「模块失败仅跳过(on_fail:skip)」语义一致，是代码向文档收敛）。

### 归档

- `_collab/inbox/trae-log-20261001/`、`_collab/inbox/trae-bugfix-20261001/` 已整体移入 `_collab/merged/`。

---

## 2026-10-02 · 性能收敛 + 采粉提速 + 奖励领取归位 + 失败提醒（里程碑 68）

**来源**：用户对一次真实运行日志（`faa_log_20261002_234848.txt`，22:41:39→23:40:00 = 58m21s）提出三个问题：
① 单轮平均 CPU >50%（R9 7845HX / 12C24T / 4.6GHz）不可接受，**要求把「优化性能开销」写成项目长期目标**；
② 好友采粉耗时太长（本轮 social 47m36s 占 81%，其中采粉约 46 分钟）；
③ 奖励领取功能几乎全未触发，并**要求加两个调试设置**（失败即提醒 / 每步截图）。

上一轮经 `AskUserQuestion` 确认的三项决策：预览轮询 → **按需 OCR**；每步截图 → **暂时记为待办、先不实现**；失败提醒 → **运行时弹窗**。

### ① 性能：预览按需 OCR（「CPU >50%」主凶）

- **根因**：WebUI `GET /api/screen` 每帧都做一次**全屏 OCR** 并返回文字框，前端每 1.5s 拉一次 → 单轮 **1183 次全屏 OCR**，
  且与引擎抢同一把 `ENGINE_LOCK`（串行等待放大卡顿）。
- **修复**：
  - `webui.py`：`_screen()` 只回 `jpeg/w/h`（去掉 `boxes`）；新增 `_ocr()`（截图 + `_ocr_boxes`）与路由 `GET /api/ocr`。
  - `webui.html`：`refreshScreen()` 只取图像；文字框走新增的**按需** `refreshBoxes()`（仅勾选「OCR标注(按需)」或手动「取框」时调一次）；
    `ocr-chk` 默认不勾选；`visibilitychange` 后台暂停预览与日志轮询；`pollLog` 后台降频 1500ms。
- **长期目标落文档**：`docs/PROJECT_GUIDE.md` 新增 **§11 性能目标与基准**（基准表 / 预算表 / 五条硬性设计原则），
  §5 🔴 高优先级与 §7 开发标准同步加入；`docs/DEV_PROMPT.md` 硬性约束加性能预算条目。

### ② 好友采粉提速（`pollin.py`）

- **同页重复全页扫描**：旧版内层 `while True` **每采一个好友就重扫一次本页全页模板**（单轮共 24 次，相邻两次常隔 130~295s）。
  → 改为 `run_category` **每页只 `scan_marks` 一次**，候选按 y 升序 + `seen` 槽位去重后逐个 `collect_one`；
  仅在「后续还有候选」时才回列表翻页（去掉末尾多余的开列表+翻页）。
- **点「采粉」后固定等 45s**：→ 改为取一帧 `base`，用新增 `frame_diff`（缩到 96×54 灰度 absdiff 均值）等画面变化、
  **变化即返回**（上限 20s），变化后只做**一次**确认 OCR。20s 无变化如实报「点击可能被吞」并跳过本槽位。
- **判据强化 + 离开好友列表**：`in_home` 先 `in_list`（『删除好友』/『好友设置』）判否再看「社交」；
  `ensure_home` 若仍在列表则走新增 `leave_friend_list`。根因是好友列表底部导航同样有「社交」，旧 `in_home` 把列表误判成主界面。

### ③ 奖励领取归位（`flow_claim.json` + 引擎新步骤）

- **现象**：本轮奖励领取几乎全未触发。根因：social 采粉结束停在**好友列表**，`in_home` 误判为主界面 → `ensure_home` 直接收工 →
  领取奖励三个入口（在线礼包/花灵派对/奇妙花宝）都只在家园主界面可见 → 整段空跑。
- **修复**：`flow_claim.json` `steps` **首步**新增 `{"type":"ensure_home"}` 归位守卫；
  引擎 `ocr_engine.py` 新增步骤类型 **`ensure_home`**（调 `pollin.ensure_home`，失败 `report_failure` 如实报出），步骤总数 **22 → 23**。

### ④ 失败即提醒（运行时弹窗）

- **引擎侧**：新增模块级失败登记 `report_failure(module, detail)`（打印 `[失败] [模块] 详情` → 日志可搜，同时进内存清单 `get_failures(after)` / `clear_failures()`）。
  已埋点：`wait_text`/`wait_text_gone` 超时、`loop_text` 达上限、`retry_loop` 跑满未命中（可 `"report_fail": false` 免打扰）、
  `navigate` 未找到目标/轮数耗尽、`run_module` 流程缺失/异常、`friend_pollin` 有类别未跑通、`ensure_home` 未归位。
- **WebUI 侧**：新增 `GET /api/failures?after=<id>`（增量，`after` 用 `max(0,...)` 防负）与 `POST /api/failures_clear`；
  前端右下角新增「功能失败提醒」弹窗，`refreshStatus` 顺带轮询、有新失败即弹出，可「已知悉，清空列表」。

### ⑤ 每步截图调试 —— 仅记为待办（用户决策：暂不实现）

- 已写入 `docs/PROJECT_GUIDE.md` §5 🟠 中优先级：「调试：每步截图（环形缓冲 + 可开关）…用户 2026-10-02 定为待办、暂不实现」。

### 验证

- **闸门（实跑）**：`& ".venv\Scripts\python.exe" tools\check_project.py` →
  JSON **14/14**、步骤类型 **23 种 / 221 处 / 0 未知**、语法 **7/7**、协作区「待合并 0 份」、**退出码 0**。
- **文档同步**：`docs/FLOWS.md` §4.2（每页只扫一次 / 变化即返回 / 判据强化+离开列表）、§7.0（归位守卫）、
  §10（步骤表 22→23 + `ensure_home` 说明 + 失败上报/弹窗 + 预览按需 OCR）、§10.1（「社交」不足以判定主界面）；
  `docs/PROJECT_GUIDE.md` §11；`docs/DEV_PROMPT.md`。

### 待办 / 待实机校准

- **待实机验证**（本轮未连 MuMu）：采粉提速后的实际耗时、`frame_diff` 阈值 0.02 是否合适、领取奖励归位守卫是否真归位、
  WebUI 失败弹窗观感与 `/api/ocr` 按需取框。
- **`leave_friend_list` 的关闭出口是推断**（右上角关闭区 / 底部栏「离开」），好友列表真实关闭钮位置**尚未采集**，代码注释已标「待实机校准」。
- `RapidOCR` 参数（未设线程数 / 检测边长，目前全分辨率）未调，属性能长期目标后续项（见 PROJECT_GUIDE §11）。
- BUG-10（`/api/log` 的 `after` 未防负数）仍未修；`[未知步骤] None` 噪音未修；git 仍**未 commit**。

---

## 2026-10-03 · 切换账号误登录修复：禁止缓存回退 + 主动判失败 + startup 终止本轮（里程碑 69）

**来源**：用户报告 BUG ——「切换账号按钮没有检测到，点击缓存位置时，会直接点击登录，从而影响后续的全部检测」，
附运行日志 `faa_log_20261003_004410.txt`（00:42:45 启动，00:44:03 用户手动 `POST /api/stop` 中断）。

**用户决策（`AskUserQuestion`）**：① 折角图标改版后的真实形态/坐标 → **用户自己用 `/tpltool` 采集**；
② 若「切换账号」失败（未展开列表/未找到目标账号）→ **如实上报并中止 startup**（不继续点「登录」；
宁可当天不跑，也不能用错误账号跑完当天全部任务）。

### ① 根因：三层链式失效

1. **图形按钮 OCR 永不可达**：「切换账号」是无可读文字的灰色折角图标，`click_text(['切换账号'])` 的 OCR 通道每轮必 MISS。
2. **回退链命中毒坐标**：OCR 未命中 → 走缓存回退 → 用历史坐标 rel(0.7727,0.3944) → 绝对 **(989,283)**；
   而 2026-08-23 定稿的 `b1_switch_down.png`（36×21px）当时命中的正是这一点 —— **登录页改版后该点已变成「登录」按钮**
   （日志 L56–59：点击成功 → 实际误登录）。
3. **毒坐标自我强化**：`_log_click` 原来只挡「已有 ocr/color/anchor 条目」的情形；旧条目本身就是 `fallback` 时**会再次落库**，
   于是「认不到 → 盲点 → 盲点坐标被写回知识库 → 下次继续盲点」形成闭环。
   直接后果：误登录后公告/进入游戏/收尾守卫全部空转（`if_text(['登录']) -> MISS`，公告 retry_loop 8 轮全 MISS），
   且 `daily.json` 里 startup 是 `on_fail:skip` → **后续 7 个模块继续跑**，即用户所说的「影响后续的全部检测」。

### ② 引擎修复（与坐标无关的缺陷，`ocr_engine.py`）

- **`_log_click`：`method=="fallback"` 一律不落库**（回退坐标永远不是位置证据，不得据以续传）。
- **回退查找跳过 `method=="fallback"` 的历史条目**（否则一次「没识别到就盲点」会把错坐标反复续传）。
- **新增 `no_fallback` 步骤选项**（`click_text` / `click_template`）：OCR/锚点/颜色全未命中就直接如实返回失败，
  不采信任何历史坐标盲点。用于「点错后果严重」的高危按钮。
- **新增 `FlowFailed` + `fail_flow` 步骤类型**：`{"type":"fail_flow","reason":"..."}` 抛 `FlowFailed`（继承 `Exception`），
  `run_module` 新增 `except FlowFailed` 分支 → 收成 `"fail"` + `report_failure`（单跑流程时 `run_flow` 也接住）。
  用于「前置条件不满足时主动中止，避免带着错前提继续跑出一整轮假结果」。步骤总数 **23 → 24**。
- **新增 `abort_on_fail` 步骤选项**（`click_text` / `click_template` / `click_account_tail`，前者可配 `abort_reason`）：
  该步骤失败即 `raise FlowFailed` 中止本模块，不再往下执行。
- `click_account_tail` 找不到目标账号时改为 `report_failure` 如实上报（此前只 print，不进失败清单）。

### ③ 知识库清理（`data/click_log.json`）

- `登录界面` 的「切换账号」anchor 条目（rel 0.7742,0.3986 + anchor 基于 `****` 与「登录」偏移）**已过时且有害**：
  改名 `切换账号_已失效_待重采` 并置 `method=disabled`，使其退出可复用键名（引擎只按原键名索引，不会再被任何通道取用）；
  `未分类` / `体力界面` 两条 `method=fallback` 的「切换账号」毒条目删除。

### ④ 流程改造

- **`flows/flow_startup.json`**：切号链改为 fail-safe ——
  `click_text(['切换账号','切换'], region_rel=[0.85,0.05,1.0,0.30], min_score=0.5, no_fallback=true, abort_on_fail=true)`
  → `click_account_tail(tail=${target_tail}, region_rel=[0.80,0.03,1.0,0.65], min_score=0.4, abort_on_fail=true)`。
  关键词给新旧两种：2026-10-03 日志显示改版后该处可 OCR 到「切换」@(1227,111)=rel(0.959,0.154)。
- **`flows/daily.json`**：`startup` 的 `on_fail` 由 `skip` 改为 **`stop_round`** —— 登录/切号没做成时直接终止本轮，
  不再让后续模块在登录页/错误账号上空跑。

### 验证

- **闸门（实跑）**：`& ".venv\Scripts\python.exe" tools\check_project.py` →
  JSON **14/14**、步骤类型 **24 种 / 221 处 / 0 未知**、语法 **7/7**、协作区「待合并 0 份」、**退出码 0**。
- **文档同步**：`docs/FLOWS.md` §0（startup 必须 stop_round）、§1（切号 fail-safe + 故障复盘）、
  §10（步骤表 23→24 + `fail_flow`/`no_fallback`/`abort_on_fail` 说明）。

### 待办 / 待实机校准

- **`region_rel` 与关键词「切换」是据 2026-10-03 日志推断**（登录页右上入口区、改版后账号列表区），
  **待用户用 `/tpltool` 采集新折角图标模板后复核**，届时把 `click_text` 换成 `click_template`。
- `click_account_tail` 目前**只认含 `****` 的脱敏账号块**（防误点普通数字，是安全性设计）；
  若改版后账号列表改为显示完整 ID（2026-10-03 日志里玩家 ID/昵称均未脱敏），则切号必然失败 → 如实中止 startup。
  是否放宽匹配待实机确认，**不放宽之前不会误点**。
- 本轮**未连 MuMu 实跑**；未 git commit。

---

## 2026-10-03 · 「记录按钮位置 / 使用缓存位置」做成开关（默认关闭）（里程碑 70）

**来源**：用户请求 ——「把记录按钮位置、使用缓存位置这两个设置做成可开关的，然后默认关闭，
目前这两个设置 bug 有一点多。把完善这两个设置记入待办。」

**背景**：里程碑 69 的「切换账号误登录」根因正是「运行时把点到的坐标写进知识库」+「认不到就用历史坐标回退盲点」
这两条链路互相咬合（错坐标被反复放大）。故先把它们各自做成全局开关、**默认关闭**，
让运行时只认本次实时识别，坐标样本改由用户显式开启后再积累。

### ① 新增两个全局开关（`data/config.json`，均默认 `false`）

| 键 | 名称 | `false`（默认）时的行为 |
|---|---|---|
| `log_click_pos` | 记录按钮位置 | `_log_click` 直接返回，运行时不把点击坐标写入知识库 `data/click_log.json` |
| `use_cache_pos` | 使用缓存位置 | `click_text` 不做均值复核，回退链不查自动缓存（`mean_rel`/`last_rel`/知识库 `rel`）→ 认不到就如实失败 |

- **`log_click_pos=false` 只挡「引擎运行时的自动记录」**：人工标注（`/tpltool` 提交后写库）或直接编辑
  `data/click_log.json` 是用户显式动作，不受此开关影响。
- **`use_cache_pos=false` 只挡「自动学习到的历史坐标」**：步骤里**显式手写的 `fallback_rel` 仍生效** ——
  flows 中有数十处人工兜底（`flow_claim` / `common/entries` / `flow_startup` / `flow_plant` / `flow_energy` / `flow_social`），
  全局开关**不得静默禁用**它们；步骤级 `no_fallback=true` 才是更严格的一档（连显式 `fallback_rel` 一并禁用）。
- 两个「已关闭」提示各**只打印一次**（`_logpos_notice_done` / `_cachepos_notice_done`），避免每次点击刷屏把日志淹掉。

### ② 实现落点

- **`ocr_engine.py`**：
  - `_log_click` 开头加 `log_click_pos` 门控（+ 一次性提示），docstring 同步；
  - `click_text` 拆成两段式门控 —— `no_fallback`（禁一切回退坐标）与 `use_cache_pos=false`（只禁自动缓存查找）分离；
    OCR 命中段的「均值复核」按 `use_cache` 门控并加一次性提示；docstring 同步说明「显式 `fallback_rel` 仍生效」。
  - `click_template` 保持**只判 `no_fallback`**（其 `fallback_rel` 全是人工手写兜底，不接全局开关）。
- **`webui.py`**：`GET /api/config` 与 `GET /api/daily` 回显两个键；`POST /api/set_config` 接收并 `update_config`
  （日志打印「记录按钮位置=开/关, 使用缓存位置=开/关」）。
- **`webui.html`**：右栏「连接设置」与「今日小提示」之间新增**「识别设置」面板**（两个复选框 + 说明），
  `refreshMaa()` 回显，`onchange` 即时 `POST /api/set_config` 持久化。

### 验证

- **闸门（实跑）**：`& ".venv\Scripts\python.exe" tools\check_project.py` →
  JSON **14/14**、步骤类型 **24 种 / 221 处 / 0 未知**、语法 **7/7**、协作区「待合并 0 份」、**退出码 0**。
- **离线实跑**（无设备）：`OCREngine` 载入 `data/config.json` 后两开关读到 `False`；
  关闭态下 `_log_click` 不落库（打印一次性提示）、`click_text` 未命中时打印
  `(use_cache_pos=false: 不用自动缓存的历史坐标, 交调用方处置)` 并返回 `False`（不盲点）。

### 待办

- 「完善这两个设置」已记入 `docs/PROJECT_GUIDE.md` §5（中优先级）：
  ① fallback 不落库/回退跳过 fallback 条目的防御是否覆盖全部"错坐标续传"路径；
  ② 「记录」关掉后 `mean_rel` 均值样本不再更新 → 再开「使用缓存位置」会用到过期均值；
  ③ 知识库 `method="disabled"`（如「切换账号_已失效_待重采」）只靠改名退出索引，语义太脆弱，需正式失效标记；
  ④ 两开关 × 步骤级 `no_fallback` × `mark_fallback_rel`/`fallback_rel` 的交互矩阵补文档与用例。
- 本轮**未连 MuMu 实跑**；未 git commit。

---

## 2026-10-03 · 合并协作区 zcode-20261003：OCR 性能收敛（线程上限 + 同帧复用 + 预览零截图）（里程碑 71）

**来源**：协作 agent `zcode` 提交 `_collab/inbox/zcode-20261003/`（任务来源「项目启动后占用 CPU 过高」），
对应 §5 🔴「性能开销优化」原收敛点 ①②③。

### ① 审阅（合并前）

- `REPORT.md` 与 `files/` 一致（4 个文件：`ocr_ui.py` / `ocr_engine.py` / `webui.py` / `data/config.example.json`）。
- **冲突核对**：`git diff --no-index` 逐文件比对 zcode 版本与当前主仓库版本 —— zcode 快照**已包含里程碑 69/70**
  （`FlowFailed`/`fail_flow`/`abort_on_fail`/`log_click_pos`/`use_cache_pos`/`_logpos_notice_done` 全部在），
  差异**纯增量**（`ocr_ui.py` +29/−0；`webui.py` 仅 `_screen`；`ocr_engine.py` 为 `_ocr_frame` 重构），
  **不回退既有修复**，可按相对路径覆盖。
- ⚠ `files/__pycache__/*.pyc` 属构建产物，**不合并**（已删除）。
- ⚠ `evidence/` 两个基准文件末尾各有一段 traceback（离线无 ADB 时脚本收尾所致），
  报告称「`detect_scene` 同帧复用 ✓」在证据中未跑完 → **由主 agent 自行复验**（见下）。

### ② 合并内容

- **`ocr_ui.py`（最大头）**：RapidOCR 1.2.3 的 `OrtInferSession` 内部自建 `SessionOptions`、未暴露线程配置，
  默认吃满全部物理核。改为在 `get_engine()` 首次建引擎前对 `rapidocr_onnxruntime.utils.SessionOptions` 做
  **受控包装**（`intra_op_num_threads=2` / `inter_op_num_threads=1`，det/cls/rec 三个 ONNX 会话全部生效），
  并新增 `set_thread_limit(n)`；可用环境变量 `FAA_OCR_THREADS` 或 `data/config.json` 的 `ocr_threads` 调整，
  **`0` = 不限制（天然回滚开关）**。
- **`ocr_engine.py`**：新增 `_frame_hash` + `_ocr_frame(img) -> (全图块, 过宽块子块)`（blake2b-128 全帧指纹，
  同帧直接复用上次结果；画面一变指纹必然失效，语义与逐次 OCR 完全一致），原 `find_text` 的
  「全图 OCR + 过宽块 2x 拆分」整段移入，并把 `locate_anchor_offset`/`click_account_tail`/`parse_fraction_at`/
  `parse_count_at`/`count_text`/`detect_scene` 一并接入；`screenshot()` 记录 `last_frame`/`last_frame_ts`；
  `__init__` 读取 `ocr_threads` 并调 `set_thread_limit`；新增 `_frame_lock` 串行化缓存读写（引擎被 WebUI 线程并发调用）。
- **`webui.py`**：`_screen()` 优先返回引擎 **2s 内**的 `last_frame`（只花 JPEG 编码、不碰 ADB），过期才自己截 ——
  空闲期行为不变、运行期预览零额外截图；同时**修正原 docstring 的错误说法**（`ENGINE_LOCK` 只用于引擎单例创建，
  预览的真实代价是自己 `post_screencap` 与引擎争抢 ADB 控制器）。
- **`data/config.example.json`**：新增 `ocr_threads`（默认 2）+ 注释（只增不改）。
- **`data/config.json`**（本机配置）：同步加入 `"ocr_threads": 2` 并在 `_comment` 说明（行为与代码默认一致）。

### ③ 主 agent 复验（离线，合并后实跑）

- **闸门**：`tools/check_project.py` → JSON **14/14**、步骤类型 **24 种 / 221 处 / 0 未知**、语法 **7/7**、退出码 **0**。
- **线程上限真的生效**：`ocr_ui._thread_limit` 默认 = 2；实际 `RapidOCR` 实例化成功；
  包装后的 `SessionOptions()` 返回 `intra_op_num_threads = 2 / inter_op = 1` ✓
- **同帧复用**（桩计数 `ocr_image` 调用次数）：同帧 `find_text` ×2 → **1 次**；换帧 → 2 次；
  **回旧帧 → 3 次**（单槽缓存被覆盖后正确重识别，无误用陈旧结果）✓
- **`detect_scene` 两标识同帧** → **1 次** OCR（原为 2）✓ —— 补上诉证据缺口。
- **里程碑 69/70 未被回退**：`log_click_pos=false` 下 `_log_click` 不落库；`use_cache_pos=false` 未命中**不盲点**；
  显式 `fallback_rel` 仍生效 ✓

### ④ 预期效果 / 待实机核对

- OCR 瞬时占用 **≈13 核 → ≈2 核**、CPU 时间 **−81%**；识别块与默认**逐块完全一致**（**不下调检测边长** ——
  实测 960/max 会在好友列表丢 5 块，影响采粉）。
- **待实机**：① 跑一轮核对单轮平均 CPU / 总耗时（对照 §11.1 的 58m21s）；② WebUI 运行期预览观感；
  ③ `last_frame` 若因截图库返回内部缓冲复用而花屏 → 改持 `img.copy()`（+1ms/次）；
  ④ 个别界面识别偏慢可调 `ocr_threads`（4 ≈ 4 核；`0` = 完全回旧行为）。

### ⑤ 文档同步

`docs/PROJECT_GUIDE.md` §5（原 ①②③ 销项 + 后续收敛口径）、§11.1（修正 `ENGINE_LOCK` 错误说法）、
**§11.4（新增：里程碑 71 收敛结果 + 基准表 + 待实机项）**、§11.3-6（新增「勿裸调 `ocr_image`」原则）；
`docs/DEV_PROMPT.md`（OCR 链路走 `_ocr_frame`、`ocr_threads` 开关）；`docs/FLOWS.md` §10（引擎侧性能优化说明 + 修正 `ENGINE_LOCK`）。
`flows/*.json` 未改动 → 无需同步流程章节。

- 本轮**未连 MuMu 实跑**；未 git commit。协作区目录已归档至 `_collab/merged/zcode-20261003/`。

---

## 2026-10-03 · 测试界面新增「清除日志」按钮（里程碑 72）

**来源**：用户请求 ——「给测试界面增加一个清除日志按钮，放在保存日志按钮旁边。」

### 实现

- **`webui.html`**：「运行日志」标题栏新增 `#log-clear`「清除日志」，`float:right` 放在「保存日志」**左侧**（同栏相邻）；
  `clearLog()` 先 `confirm`（清空不可恢复、且日志是排查主要依据 → 与「关闭服务确认」同一套谨慎口径），
  成功后清 `logChunks` + 把 `#log` 复位为「暂无日志」，并**把 `logCursor` 复位**。
- **`webui.py`**：新增 `POST /api/log_clear`（已同步 `_POST_ROUTES` 白名单）→ 复用 `_log_reset_history()`
  清空**内存缓冲 + 磁盘备份** `data/webui_runtime_log.txt`，再补一条标记日志，返回 `{"ok":true,"next":0}`。

### 为什么三处必须一起清（本次改动的关键设计点）

「保存日志」导出的是**服务端缓冲全量**（含页面打开之前的历史），所以：
- **只清前端 DOM** → 页面空的、导出却还是旧的（假清空）；
- **只清服务端** → `_LOGS` 下标归零，而前端 `logCursor` 还停在旧下标，下次 `GET /api/log?after=旧下标`
  会从**新缓冲中部**开始取 → 日志凭空缺一段（且不会自愈）。
故服务端清空后**回 `next=0`**、前端必须同步复位游标；补一条 `[webui] 运行日志已被手动清除 <时间>` 标记行，
让"清理确实生效、何时清理"可被验证（否则清空后一片空白，无从判断）。

### 验证（真机 WebUI + 浏览器实点）

- **接口级**（临时端口 8799 实跑）：清空前 `next=1`；`POST /api/log_clear` → `ok=True, next=0`；
  `?after=0` 取到标记行、`?after=1` 取 0 行（游标语义正确）；磁盘备份已截断且仅含标记行；
  `GET /api/log_clear` → 404（不会被误触发）。
- **浏览器实点**（browser_use 子代理）：两按钮并排顺序正确（清除在左/保存在右）→ 点击弹出 `确定清除日志？` 确认框 →
  确认后「服务启动」行消失、出现「运行日志已被手动清除」行 → **控制台零 JS 报错**。
- **闸门**：`tools/check_project.py` → JSON 14/14、步骤类型 24 种/221 处/0 未知、语法 7/7、退出码 0。

- 仅前端 + WebUI 后端，**未动 flows / 引擎**；未 git commit（WebUI 相关按约定只入 PROGRESS）。

---

## 2026-10-03 · 合并协作区两批提交（codeart A1–A3 + zcode A4/A5/A6/B + 卡死根因坐标回填）（里程碑 73）

**来源**：用户 ——「对协作agent-codeart和zcode提交的更新进行代码审阅与合并，其中 zcode 提交的内容是基于 codeart 进行的进一步开发」
（`_collab/inbox/codeart/` 与 `_collab/inbox/zcode-20261003-2/`，基线均为 `8586814` 里程碑 68-72）。

### 合并内容（两批补丁 + 一个整文件，共 8 处）

| 编号 | 作者 | 目标 | 内容 |
|---|---|---|---|
| A2 | codeart | `ocr_engine.run_module` | 去掉 `print(desc)`，模块 `description` 不再流入运行日志（治日志首屏污染） |
| A1 | codeart | `ocr_engine.run_module` | 收尾比对 `get_failures()` 增量：流程内 `report_failure` 软失败 → 如实返回 `fail`，交 `on_fail` 处置（治「`fail=0` 却有 8 条 `[失败]`」） |
| A3 | codeart | `ocr_engine` | 新增 `_ts()`；`run_daily`/`run_module`/`run_flow` 关键节点打 `[HH:MM:SS]`（energy/claim 耗时不再依赖 WebUI 轮询） |
| A4 | zcode | `ocr_engine._log_ocr_miss` | 同画面（帧指纹+exact+区域）重复 `[OCR未命中]` 折叠为「首条 + 每 10 次一行」，命中/换帧复位 |
| B | zcode | `ocr_engine.locate_template`/`_all` | **模板尺度自适应**：`scale_range` 按 `screen_w/1280` 缩放（720p 完全兼容，1080p 自动 ×1.5） |
| A6 | zcode | `pollin.ensure_home`/`leave_friend_list` | 三条**实测出口坐标** + `wait_screen_change` 画面变化复核 + 连续 2 次无变化快速如实失败 + `debug/escape_fail_*.png` 存证 |
| A5 | zcode | `flows/flow_social.json` | 浇水 `click_text(['浇水'])` 加 `exclude:['浇水次数']`（防子串命中「9浇水次数：」标签） |
| B1 | zcode | `flows/flow_social.json` | 委托子页退出 `(0.035,0.038)`→`(0.9010,0.1065)`；家族外壳 `close_family 模板`→`click_rel (0.9833,0.0509)`（各 2 处，含 `_note` 同步） |

### 冲突与取舍（审阅结论）

- **两批补丁无 hunk 冲突**：A2 与 A1/A3 在同一函数但改不同行（A1/A3 刻意避开 A2 的 `>>> 模块执行` 行），5 个补丁按
  A2→A1A3→A4→B→A6 顺序叠加 `git apply` 全部 `rc=0`、无 offset/fuzz；`flow_social.json` 为整文件替换，逐行比对为**纯增量**（9 增 17 删）。
- **保守取舍**：所有改动**均为纯增量**，未触碰里程碑 69/70 的门控区（`no_fallback`/`abort_on_fail`/`FlowFailed`/
  `log_click_pos`/`use_cache_pos`/`_logpos_notice_done`/`_cachepos_notice_done` 及 `method=="fallback"` 不落库逻辑）——
  离线断言逐项复核仍在。
- **A6 只做了 codeart 列表中的 ②③**（画面无变化守卫 + 退出后复查 `in_home`）；①「抬高 `if_text` `min_score` / `exact`」**未采纳**，
  因为 zcode 已用**实机实测出口坐标**消除根因（子页上 `['家族首页','家族排行']` 仍会假 HIT，但已先被 ①「委托排行/距离结束」退出，
  顺序保证不误点），抬阈值反而可能误伤正常命中。
- **A2 补丁文件缺末行换行符**（`git apply` 报 `corrupt patch at :13`）：合并时用补 Temp 副本追加 `\n` 后应用；
  **inbox 原件未改动**（保留提交原貌），已在 `merged/` 归档与下方「遗留」中记录。
- **`git apply` 受本机全局 `core.autocrlf=true` 影响会把 LF 补丁写成 CRLF**：应用后已把 `ocr_engine.py`/`pollin.py` 归一化回 **LF**
  （与仓库既有工作区一致；`flows/flow_social.json` 用字节拷贝保持 LF）。

### 验证（闸门 + 离线桩测，全绿）

- **合并闸门** `tools/check_project.py`：JSON **14/14**、步骤类型 **24 种 / 221 处 / 0 未知**、语法 **7/7**、退出码 **0**。
- **独立离线桩测（自写，不依赖提交方脚本）**：A2（`description` 不入日志、标题行保留）；A1（软失败 → `fail`；无软失败仍 `ok`）；
  A3（`_ts()` 形如 `HH:MM:SS` + 收尾行带时间戳）；里程碑 69/70 门控逐项断言仍在。
- **提交方桩测复跑（已审阅脚本，只读主仓库 + FakeEng）**：`faa_a4_test.py` 5 断言全过；`faa_a6_test.py` 3 场景全过
  （死出口 4 次点击即停并存证）；`faa_final_test.py` 三出口常量 = 实测值、**1080p 尺度自适应 `close_family` score 0.999 命中**
  （旧 scale 必 MISS）、`leave_friend_list` 主路径 = `rel(0.4313,0.4694)`。
- 均为离线验证；`debug/` 为出仓测试区，桩测存证图不纳入版本控制。

### 待实机回归（合并后跑一轮即可销项）

1. `--flow 社交`：委托子页退出链、好友列表退出、浇水 `water_count` 应从 0 变 1/3、A4 折叠生效；
2. 完整每日编排：`energy`/`claim` 应随卡死根因消除而恢复（B4–B6）；汇总 `fail` 数应与 `[失败]` 登记一致（A1 行为收紧：
   登记过软失败的模块会按其 `on_fail` 处置，`stop_round` 将终止本轮 —— 这是修复目标，非回归）；
3. `log_triage.py -m timing` 复核耗时 + CPU（对比 §11 基准）；
4. 若模拟器保持/切回 720p：相对坐标与尺度自适应均自动兼容。

### 归档与文档

- 两份 inbox 归档至 `_collab/merged/codeart-20261003/` 与 `_collab/merged/zcode-20261003-2/`（`inbox/` 已清空，剔除 `__pycache__`）。
- 同步 `docs/FLOWS.md` §4.1.1/§4.1.2/§4.1 收尾/§4.2/§10/§10.1；本地更新 `docs/PROJECT_GUIDE.md` §3.1/§3.5/§5 与 `docs/DEV_PROMPT.md` 硬性约束/常用命令。
- 未处理（非本轮范围）：P2-02/P2-03/P2-04 中的日志工具覆盖与 `data/click_log.json` 失效条目清理；B7 搭配界面语义待人工确认。

---

## 2026-10-03 · 合并协作区 zcode-20261003-3（浇水 exact 终修 + BUG-10 + 末轮措辞 + 切换账号链实机重修）（里程碑 74）

**来源**：用户 ——「对协作agent-zcode提交的新补丁进行全面审阅…合并到主分支…执行必要的集成测试」
（`_collab/inbox/zcode-20261003-3/`，基线 `68c20e1` 里程碑 73）。

### 合并内容（2 补丁 + 2 整文件，共 6 处）

| 编号 | 目标 | 内容 |
|---|---|---|
| C | `webui.py` | **BUG-10**：`GET /api/log` 的 `after` 加 `max(0, int(...))` 防负（负数触发 Python 负切片 → 返回错行日志且 `next` 变负 → 前端增量轮询错乱） |
| D1 | `ocr_engine` | `retry_loop`/`navigate` **末轮措辞如实**：末轮改打「未命中(已达最大轮数)」，不再谎称「脱困重试」；脱困动作保留（**行为零变更**） |
| D2 | `ocr_engine` | `locate_template`/`click_template` 新增可选 `metric`（默认 `sqdiff` 与旧版一致；`ccoeff` 保留给「模板与背景明暗相反」场景）；`run_step` 透传 `step.metric` |
| D3 | `ocr_engine` | 新增步骤 **`if_account_tail`**（条件原子：画面含 `****` 账号块尾部数字==tail → then/else；解析与 `click_account_tail` 同一套） |
| A5′ | `flows/flow_social.json` | 浇水 `click_text(['浇水'])`：`exclude:['浇水次数']` → **`exact:true`**（次轮又误点「浇水奖励」→ 子串匹配的通用终修） |
| D4 | `flows/flow_startup.json` | 切号链重写：`if_account_tail` **同号跳过** + `click_template b1_switch_down.png`（入口=账号行右端 ˅，实测 rel(0.7745,0.3995)）+ `click_account_tail` region 改**中央纵列** `[0.30,0.30,0.80,0.90]`；`abort_on_fail` 保留 |

### 审阅结论与主 agent 修正（★ 两处）

- **步骤类型 24→25**：`if_account_tail` 与 FIX-D **必须一并合并**（闸门实时从 `run_step` 提取类型，合并后软提示消除）。
- **★ 修正 1 —— `ccoeff` 分支 min/max 绑定错误**：提交版 `mval, _, _, mlo = cv2.minMaxLoc(sub)` 取的是 **minVal** 却配 **maxLoc**
  （注释写「max=最佳」与代码不符，违反「注释须反映实际逻辑」）。主 agent 改为 `_, mval, _, mlo`。
  **重要连带发现**：修复后实测 `ccoeff` 对 `b1_switch_down.png` 在同一位置**正相关命中 0.977**，证明提交 REPORT 中
  「ccoeff 对该模板负相关(-0.3)、不可用」的结论**本身源自同一 min/max 误用**（读到的是 minVal）；默认 `sqdiff` 路径
  行为完全不变（仍 score 0.999 @(1487,431)）。→ 提交方桩测 `faa_switch_test.py` 的 `assert pt_cc is None` **编码的是 bug 行为**，
  不作为合并判据。
- **★ 修正 2 —— `flow_startup.json` 的 `description` 与步骤不符**：正文写「模板 `metric=ccoeff` 防低对比假阳性」，但步骤未设 `metric`
  （默认 `sqdiff`），与 REPORT §2「本流程不启用」矛盾 → 改为「默认 `sqdiff` 实测 score 0.99+ 精确命中」。
- **未回退既有门控**：里程碑 69/70 的 `no_fallback`/`abort_on_fail`/`FlowFailed`/`log_click_pos`/`use_cache_pos`/`method=="fallback"`
  不落库逻辑逐项断言仍在（`ocr_engine.py` 命中 62 处）。
- **设计变更（已记录）**：切号入口由「`click_text(['切换账号','切换'])` + `no_fallback=true`」改为「`click_template` + `abort_on_fail`」——
  回退从「完全禁止」降级为「仅 `abort_on_fail`」（同日实测坐标作 `fallback_rel`，非历史自我强化坐标）。fail-safe 主体（认不到即中止本轮）不变。

### 验证（闸门 + 主 agent 独立复验）

- **合并闸门**：JSON **14/14**、步骤类型 **25 种 / 222 处 / 0 未知**、语法 **7/7**、退出码 **0**。
- **主 agent 独立复验 8/8**（`%TEMP%\faa_merge\verify_z3.py`，**只 import 主仓库**，不 import 提交方 temp 副本；测试图取 inbox `evidence/`）：
  ① 浇水 `exact` 语义（子串 4 块 bug 复现 / exact 只中真按钮）；② `retry_loop` 末轮措辞；③ `navigate` 末轮措辞；
  ④ `/api/log` after 防负；⑤ 模板 `sqdiff` 命中真钮 (1487,431) / **`ccoeff`(修复后)同位置命中 0.977**；
  ⑥ `if_account_tail` 同号跳过（61 HIT / 89 MISS）；⑦ `click_account_tail` 新区域命中 (978,540)；⑧ 旧右缘区域复现当晚失败。
- 补丁 `git -c core.autocrlf=false apply` 逐一 `--check` rc=0（无 offset/fuzz）；应用后 `git ls-files --eol` 四文件均 **w/lf**（本次未再出 CRLF）。

### 待实机回归（合并后）

1. `--flow 开始启动`（`enable_switch=true`, `target_tail=61`）当前账号即 61 → 应见 `[if_account_tail] … -> HIT` 并**直接登录**；
   改 `target_tail=89` 再跑 → 模板命中展开**中央**列表并点中 `abc****de`；
2. 浇水：日志应见「命中块文字'浇水'」且 `water_count=1/3`；
3. BUG-10：WebUI 日志轮询在 `after` 被置负/异常时不再错行。

### 归档与文档

- inbox `zcode-20261003-3` 归档至 `_collab/merged/zcode-20261003-3/`（`inbox/` 复归清空）。
- 同步 `docs/FLOWS.md` §1（切号链重写）/§4.1.1（浇水 exact）/§10 步骤表（24→25、+`metric`/`if_account_tail`）；
  本地更新 `docs/PROJECT_GUIDE.md` §2.2（22→25 种）/§3.6（步骤表）/§5（销项「切换账号」「retry_loop 末轮」+ BUG-10、待实机项⑤）
  与 `docs/DEV_PROMPT.md` 硬性约束（子串→`exact` 条目）。
- 未处理（非本轮范围）：提交方 REPORT 第 7 节建议的其余文档细节；`b1_switch_down.png` 模板若随登录页再改版需重采。


## 2026-10-04 · 用户新增硬性规则：严禁直接坐标点击（规则入库，非功能里程碑）

用户规则（原文口径）：**严禁在项目里面直接使用任何坐标（相对/绝对）！必须通过 OCR 识别或者
template 识别，获取到实时相对坐标或者绝对坐标，然后点击。**

- 规则已同步写入 `_collab/README.md` §1（硬性规则 6）、`docs/DEV_PROMPT.md`（硬性约束）、
  `docs/PROJECT_GUIDE.md` §7（开发标准 14）—— 补丁见 `_collab/merged/zcode-20261004-2/`。
- 影响面：存量 flows/pollin 中的 `click_rel` 步骤、`fallback_rel`、`*_REL` 常量均属直坐标用法，
  需按清单限期改造（OCR 可达 → OCR；纯图形 → 裁模板走 `click_template`；缺模板 → 实机采集）。
  存量清单与改造方案见 `_collab/merged/zcode-20261004-2/REPORT.md` §2；未完成项已归档至
  `_collab/inbox/zcode-developing/`（A 类模板化改造等，含进度/后续步骤/依赖）。
- 说明：本条为规则入库；存量改造完成前，里程碑 73/74 已合并的实测坐标点击属**过渡态**，
  由改造批次统一消化。


## 2026-10-04 · 合并协作区 zcode-20261003-4 + zcode-20261004（页码 Otsu 根治 + 知识库清理 + 实机回归问题修复）（里程碑 75）

合并协作区两批功能修复（zcode 交付，基线 eb8c1aa），主 agent 独立复验 6/6 通过。

- **页码 9→6 根治（pollin.py FIX-E）**：`read_page` 固定阈值 200 在变暗画面（模态框压暗，crop 灰度 60~119）
  整片全黑 OCR 必空 → 改 **Otsu 自适应**（二值/反相/纯灰度三连，首个解析成功即返回）；
  `PAGE_CROP` x 半宽 0.484~0.547 会截断多位数页码（实测 1080p「1/105」读成「1/1」误判单页漏采好友）→ 放宽
  `[0.44,0.90,0.60,0.97]`。真样本复验：变暗 720p「2/9」（旧逻辑必空）与干净 1080p「1/1」均直接命中。
- **知识库脏分组清理工具（tools/clean_click_log.py 新增）**：逐条人工核定的静态清单（每条带理由可审计），
  默认 dry-run、`--apply` 先备份再写盘、写盘前后 JSON 双校验。合并后已实跑 `--apply`：删 31 条 + 整组
  「测试场景」，备份 `click_log.backup-20261004-111210.json`；未分类 30→10（死路径/错位/完全重复）、
  体力界面 13→5（跨场景杂入）、家族活动界面 19→16（**浇水误点标签的 17 样本污染** rel(0.8313,0.7833) 等）；
  两个「家园」/「在线礼包」双位置记录保留（活动图标每日轮换均真实）。
- **flow_social 顶层 `scene: 社交界面`**：独立跑 `--flow 社交` 时导航点击不再落「未分类」拉偏均值。
- **每日礼包已领完跳过（flow_claim 重构）**：旧 `retry_loop(3)` 找入口在已领完日 3 轮全 MISS + 假失败弹窗 +
  close_dialog 空跑 → 改单次 `if_text ['在线礼包'] (region [0.62,0.12,0.90,0.30])` 入口守卫，入口不在直接跳过；
  顺带删过期 `fallback_rel(0.8258,0.2167)`（该位置实测已是「寻梦童话」，盲点会点错图标）。
- **闪耀委托时段外零探测（flow_social）**：4.1 收尾两步（委托子页/家族外壳退出）由 if_time 之外无条件执行
  并入 `if_time.then` 尾部 —— 时段外/开关关闭不再空探测（当晚 23 时两探测空跑，用户报告问题 1a）。
- **摇钱树面板✕改直点（flow_social）**：close_online_small（17×21）在面板顶部 ?/✕ 同款粉圈上无区分度、
  以 0.822 误命中 (1082,181) 关不掉面板 → 改 `click_rel [0.938,0.089]`（2026-10-03 adb 实测有存证），
  「今日浇水次数」守卫保留。属新规则 **A 类过渡态**，模板化已归档 zcode-developing A3。
- **采粉归位点-验-重试（pollin.py FIX-F）**：`leave_garden` 重写为「截图→已不在花园则跳出→定位离开→点击→
  wait_screen_change 验证」，吞点击立即重点（至多 3 次），回家等待 75s→30s（当晚 3×75s≈4 分钟大卡点根因）；
  `open_friend_list` 点「社交」同样点-验-重试（5s 无变化即重点），面板等待 30s→15s。
- **采粉判定放宽（pollin.py FIX-F）**：「一键采粉」点击后菜单**不自动关闭属正常态**，旧判据「菜单仍在→fail」
  把成功当失败（当晚 7 槽位全 fail、0 收获）→ 改「画面已变化即采集生效」+ 统一收菜单。
  **是否真采到需实机核对花粉数**（zcode-developing B3）。
- **花灵派对只领 3/6 修复（flow_claim）**：`loop_text`/内层 `click_text` region y 下限 0.72→**0.92**
  （第二排 3 个领取钮 rel y≈0.833 在旧区域外，当晚日志「区域外含同字块」明示）。
- 验证：三补丁 `git -c core.autocrlf=false apply` 全 rc=0（无 offset/fuzz）；闸门全绿（步骤 25 种/0 未知，
  语法 7/7→8/8 含新工具）；主 agent 独立复验 6/6（编译/JSON/read_page 双样本/leave_garden 三场景桩测/
  collect_one 判定/四文档规则）。**遗留待实机回归见 `_collab/inbox/zcode-developing/C类_待实机回归.md`**
  （C1-C8：切号/浇水/页码/归位耗时/时段外/花灵派对 6/6/清理后复核/OCR 未命中行为）。
- 归档：两批 → `_collab/merged/`；未完成 TODO（A 类模板化 12 项、B 类观察 4 项、待实机回归 8 项）归档至
  `_collab/inbox/zcode-developing/`（**用户新规则首次执行**，`_collab/README.md` §6 落库）。
- 同步 `docs/FLOWS.md`（§1/§3/§4/§5/§7）、本地 PROJECT_GUIDE §5 销项 + §3.2 清理工具。


## 2026-10-04 · 合并协作区 zcode-20261004-3（B 类直坐标合规改造：flows fallback_rel 清零 + click_rel 转 OCR）（里程碑 76）

- **`fallback_rel` 全部清零（20 处，5 个 flow）**：social 7（摇钱树/浇水 exact/闪耀委托挑战/参与挑战/推荐搭配/
  我换好了/确认确定）、claim 4（时长礼包/奇妙花宝特权×3，在线礼包已随里程碑 75 重构删除）、energy 4
  （光偶像/速通/确定/确认确定）、plant 2（家园×2）、startup 2（b1_switch 箭头/公告 close_online_small）。
  按新规则（见上「用户新增硬性规则」条）OCR 未命中 = 如实失败，由既有 retry_loop/navigate 轮询重试，不再盲点。
- **OCR 可达的 click_rel 直坐标 → OCR 点击（7 处，flow_claim）**：恭喜获得/领取弹窗关闭 ×5 改
  `click_text ['点击任意处关闭']`；时长礼包 50/30/10 分钟三档领取改 `click_text ['领取']` + 行区域限定
  （50/30/10 分钟标签守卫已锁行）；时长礼包入口 else 直坐标兜底删除（靠 navigate 轮询重试）。
- **pollin.py 无需改动**：核查确认跳转页签「确认」点击本来就是 OCR（`locate(['确认'], region_rel=...)`→click_abs）；
  剩余直坐标全部为 A 类纯图形控件（pollin `*_REL` 6 常量 + flows 残留 click_rel），**清单与方案归档至
  `_collab/inbox/zcode-developing/A类_直坐标模板化改造.md`**（可离线裁 4 项：委托✕/外壳花形✕/摇钱树✕/好友列表»箭头，
  证据图在 `merged/zcode-20261003-2/evidence/`；需实机采集 6 项：抽奖钮/花宝圆钮×3/花宝✕/花灵派对✕兜底/浇水确认弹窗/跳转页签数字条）。
- **并集交付**：本批 5 个 flow 文件为 03-4/04/04-3 三批改动并集，按 RUNBOOK 顺序 ①→②→③→④ 合并无丢失；
  inbox flow 文件为 CRLF，覆盖后已统一转回 LF（与仓库 w/lf 惯例一致）。
- 验证：闸门全绿（JSON 14/14、步骤 25 种/216 处/0 未知、语法 8/8）；五 flow grep 确认 `fallback_rel` 键为 0；
  残留 10 处直坐标逐一核对均为 A 类纯图形钮。**待实机回归**：全模块 OCR 未命中应「如实失败+重试」
  （zcode-developing C8）、切号模板未命中即中止（C1）。


## 2026-10-04 · 合并协作区 zcode-20261004-4（A 类模板化批：7 新模板 + pollin/community_like/flows 直坐标清零）（里程碑 77）

**来源**：协作 agent `zcode` 提交（基线 `4d72af2` 里程碑 75/76），响应规则 6「严禁直接坐标点击」A 类整改主线；
素材来自今晨组2实机采集（14 张 1080p 截图）与 10-03 实机存证。A 类 12 项完成 9 项。

- **7 新模板入库（`resource/template/`，1280 基准）**：`delegate_close.png`（委托子页✕ 0.90/0.999源图）、
  `shell_close.png`（家族外壳✕ 0.90/0.995，**弃 close_family 旧模板**）、`tree_close.png`（摇钱树✕ 0.90/0.998，
  「今日浇水次数」守卫保留）、`friendlist_exit.png`（好友列表»钮 0.95）、`party_close.png`（花灵派对主面板✕ 0.97）、
  `dlg_close.png`（跳转页签对话框✕ 0.97）、`num_bar.png`（数字条 0.90，仅对话框上下文）。
- **pollin.py（FIX-H，9 hunks）**：`DELEGATE_EXIT_REL`/`FAMILY_SHELL_EXIT_REL`/`FRIENDLIST_EXIT_REL`/
  `NUM_BAR_REL`/`DLG_CLOSE_REL`/`IME_OK_REL` 六直坐标常量全部删除 → 模板 `locate_template`（未命中不点、
  走既有兜底/重试链，不再盲点）；键盘「确定」实采有文字（s=0.60）→ OCR 化 `click_text(["确定"])`+`IME_OK_REGION`；
  `read_total`/`_jump_once` 对话框✕/数字条模板化。
- **community_like.py（FIX-I，6 hunks）**：`ENTRY_FALLBACK_REL`/`MENU_FALLBACK_REL`/`HOME_FALLBACK_REL`/
  `CLOSE_FALLBACK_REL` 四直坐标删除；入口未命中走归位重试、escape 兜底「菜单→家园」纯 OCR、
  关闭模板未命中不点由退出判据如实处理。
- **flows**：`flow_social.json` 三处 `click_rel`（树✕/委托✕/外壳✕）→ `click_template`；
  `flow_claim.json` 抽奖钮实采发现**自带文字「抽奖」**（s=0.67）→ 直接 OCR 化 `click_text ["抽奖"]`+region
  （A6 由 A 类转 B 类，比模板更优）、花灵派对主面板✕兜底 → `click_template party_close`。
- **「跳」按钮 OCR 化实测不成立（已记录）**：裁切×3/灰度/二值化三档预处理 RapidOCR 均读不出（金色圆钮艺术字体），
  维持模板方案 —— 教训：识别预处理对美术字体未必有效，判据以实测为准。
- **主 agent 独立复验**：7 模板走主仓库引擎真实路径（`locate_template`+尺度自适应）× **1080p/720p 双档** 15/15 全过
  （坐标偏差 ≤8px）+ delegate_close 在主界面帧 region 限定下不误命中；两补丁 `git -c core.autocrlf=false apply`
  rc=0；pollin `click_rel` 调用零残留（剩余 `*_REL` 均为几何换算常量）；编译通过；闸门全绿（JSON 15/15、
  步骤 25 种/216 处/0 未知、语法 8/8）。
- **归档**：A1-A7/A11/A12 共 9 项已在 `zcode-developing/A类_直坐标模板化改造.md` 标 ✅（里程碑 77）；
  剩 A8/A9（奇妙花宝，需实机采集）、A10（浇水确认弹窗，组2未捕获，待冷却连拍定案）、
  **A13（新发现：entries.json 花灵派对 `mark_fallback_rel` 过期违规 —— 主界面活动图标每日轮换，纯配置可改）**；
  C 类回归新增 C9-C12（7 模板实机/抽奖 OCR/翻页链模板化/community_like）。
- 同步 `docs/FLOWS.md`（§4.1.1/§4.1.2/§4.2/§7.2/§10）、本地 PROJECT_GUIDE §3.1/§5。
- 待实机：C9-C12 + A10 定案（见 `zcode-developing/C类_待实机回归.md`）。


## 2026-10-05 · 合并协作区 zcode-20261005（A 类收官 + 场景判断引擎功能 + 矿洞探险 + 时间礼盒重构 + 29 处等待定值）（里程碑 78）

**来源**：协作 agent `zcode` 提交（基线 `2fa4d1b`），响应 10-05 日志（15m18s，ok=2 fail=3）五问题 + S1/S2/S3/S7 实机闭环。
主 agent 独立复验 **21/21 全过**；闸门全绿（JSON 16/16、步骤 **27 种**/235 处/0 未知、语法 8/8）。

- **A 类 13 项全部闭环（规则 6 达成）**：A8/A9 奇妙花宝实采模板化（`hb_claim.png` 三档复用 th0.90/`hb_close.png` th0.95，
  「领」为美术字但图形与领取状态解耦）；A10 浇水弹窗连拍定案（**延迟 ~4s 弹出、不自动关**——删无效
  `click_rel(0.5,0.9389)` + N1 三处「恭喜获得」守卫，关键字与实拍逐字一致）；A13 entries.json 3 处
  `mark_fallback_rel` + nav 链 12 处 `fallback_rel` 全删。**flows+common 内直坐标步骤全项目清零。**
- **S7 在线礼包时间礼盒重构（修复 10-04-3 引入的回归）**：领取按钮=礼盒本体纯图形（面板无「领取/已领取」文字，
  旧 `click_text`/`count_text` 双双永远 MISS）→ 三档 `click_template og_gift10/30/50.png th=0.985`（可领 0.998~0.999/
  已领灰盒 ≤0.970，行 region 下移包住礼盒——旧区域是标签带根本不含礼盒）；关弹窗点标题区（防点击穿透）。
- **引擎新功能·场景判断（第三种判定）**：`flows/common/scenes.json`（v2）声明式 rule 条件树
  （hit/any/all/count/absent/and/or/not + region_rel，兼容 legacy markers 简写）；`ocr_engine.py` 新增
  `_load_scenes`/`judge_scene`/`if_scene`/`wait_scene`（步骤 25→27）；pollin `in_list/in_home/in_garden`
  迁移注册表（签名与语义不变；in_home 宽语义「社交可见且非列表」忠实保留）。流程侧暂无调用方，待后续采用。
- **新功能·4.1.3 矿洞探险（enable_mine 默认 false）**：用户定稿流程（双「每日礼包」=可领任点其一/
  「明日再来」+单礼包=已领跳过/状态未识别诚实跳过）；当日已实领验证；发现并防御**点击穿透**
  （弹窗关闭改点「恭喜获得」标题区）。
- **N2/N3/S3 修复**：花灵派对 navigate 后 3s 载入守卫（修 89% 加载中全屏 2 块误判 MISS）；体力 once 改
  retry_loop×3（修「暂未开启」实为加载占位致 135s 白等）；采粉好友花园/自己家园**统一**点-验-重试开列表
  （「社交」被气泡临时遮挡靠重试自然恢复，不再绕路回家，单次最坏 105s→~60s）。
- **全项目 29 处等待定值（用户三轮裁决）**：wait_text/wait_until 收敛为 3s/5s/10s/15s 四档
  （重点三处：回家 10s、startup 主界面 10s、进花园 15s）；community_like ENTER_WAIT 15→5s。
- **N5**：`locate_template` docstring 换失效证据（b1_switch_down→里程碑 77 七模板）+ minMaxLoc 取分教训。
- **主 agent 修正 1 处**：pollin 点采粉失败打印「20s 画面无变化」与定值 5s 不符 → 改「5s…被吞/被气泡遮挡」。
- **文档同步**：FLOWS §4/§5/§7/§9/§10、PROJECT_GUIDE §3.1/§5；归档 A 类收官至 zcode-developing、
  C 类扩至 19 项（C17 首个可领日强制检查点）。
- 待实机：C13-C19（矿洞首跑/时间礼盒全链/场景判断/花宝可领态），观察项：存量弹窗穿透（F4）、
  矿洞 count_text 无 region（F5）、时间礼盒「未到在线时长」形态（F7）。


## 2026-10-06 · 合并协作区 zcode-20261006（滤色精识 + 按钮区域缓存 + 登录流程改造：签到并入启动）（里程碑 79）

**来源**：协作 agent `zcode` 提交（基线 `4bc3a75`），两部分：①响应 10-06 日志（好友花园「社交」110 次
OCR 0 命中 → 10 页采粉放弃，用户定性彩底压置信度并给滤色方案）；②用户三项登录决策（A1/B/C/D）落地。
主 agent 独立复验 **9/9 全过**；闸门全绿（JSON 15/15、步骤 27 种/235 处/0 未知、语法 8/8）。

- **引擎 `locate_fine()`（滤色精识定位器）**：裁剪 region → 放大 ×2 → 白字滤色（HSV 高亮 V≥170 +
  低饱和 S≤70 提取白字转黑字白底）→ OCR → 坐标映射回全图。开销约束达成：仅常规定位未命中后对
  小裁片运行（毫秒级瞬态），命中路径零额外开销。主 agent 复验：合成干扰帧（色相+60°+对比度 0.75）
  命中偏差 **0px**、原始矿洞帧 rel(0.954,0.400) 精确命中。
- **pollin `click_btn_fine()`（运行期按钮区域缓存）**：社交/快捷操作/采粉真实命中时缓存相对区域
  （命中点 ±6%宽/±8%高，内存字典不落盘）；未命中 → 对缓存区域 `locate_fine`（min_score 0.30）。
  应用 4 处（社交/好友/快捷操作/采粉）；`_panel_friend_pt` 加固定 region 精识兜底。
  **合规（规则 6）**：区域来自本次运行真实识别命中动态推导、最终点击仍是精识实时命中，非盲点历史坐标。
- **日志措辞修正**：区分「常规+精识均未命中，未产生点击」与真吞点击（10-06 有 83 次误记吞点击）。
- **页级失败止损**：连续 3 页「无法回到好友列表」→ 如实中止该类别（10-06 曾 10 页 × 3 尝试 ≈ 25 分钟空转）。
- **登录流程改造（用户决策 A1/B/C/D）**：flow_startup 重构——A1 删「已在主界面?」预检 + 公告/进入游戏
  循环 8→3 轮（用户定值）；B/C 主界面等待与收尾复核改 `wait_scene`/`if_scene 户外主界面`；
  D **签到整段并入 startup**（daily.json 8→7 模块，`flow_signin.json` 删除——签到窗显示即启动成功）。
- **主 agent 修正 2 处描述性错误（里程碑 74 教训）**：①description「≤8 轮」与实际 `max_rounds=3` 不符；
  ②决策 B 注「签到判定前置以覆盖软失败」措辞误导——实际签到判定在 wait_scene **之后**，软失败已登记、
  stop_round 仍会中止（与旧 wait_text 风险等价非回归；彻底消除需引擎「静默等待」变体，待另行评审）。
- **10-06 运行顺带验证（C 类 4 项闭环）**：C13 浇水守卫生效、C14 光偶像重试 ✓、
  **C17 hb_claim 可领态 0.961 真实领到（F3 强制检查点过关）**、C18 时间礼盒领 50→级联→30/10 正确 + 花灵派对 6/6。
- **归档**：C 类新增 C20-C23（滤色核心验收/误命中观察/页级止损/startup 重构回归）；B 类新增 B5/B6/B7
  （energy 收尾场景判断、claim 已领态跳过消噪、签到弹窗清理待确认）。
- 文档同步：FLOWS §0/§1/§2/§4.2、PROJECT_GUIDE §3.1/§5。
- 待实机：C20（好友花园 `[精识] 社交` 出现且采粉翻页恢复——核心验收；提交方诚实声明合成干扰
  未能复现实战失败形态）、C21-C23。


## 2026-10-06 · 合并协作区 zcode-20261006-2 ~ -8 七批（16:35 日志九项处置：等待语义/场景判据迁移/底行补救/消噪/日志分流）（里程碑 80）

**来源**：`_collab/inbox/` 七批（-2~-8）+ `zcode-handover` 交接文档，全部响应 10-06 16:35 运行日志
（`faa_log_20261006_163559.txt`）九项 bug 清单。主 agent 独立复验 **30/30 全过**；闸门全绿
（JSON 15/15、步骤 27 种/**249** 处/0 未知、语法 8/8）。

- **合并顺序与累计版（★ 关键）**：4 个文件被多批先后修改，交付的是整文件副本，**必须按 -2→-8 顺序**
  合并，否则后批覆盖前批会丢改动（例：先 -6 后 -3 会用不含 `swipe_rel` 的 -3 引擎覆盖 -6 累计版）。
  交方已把后批副本升级为**累计版**，主 agent 逐文件 diff 独立核实 4/4 累计性成立：
  `webui.py`(-8 = -2 日志分流 + -8 on_fail)、`ocr_engine.py`(-6 = -3 多场景 + -6 swipe/尺寸)、
  `flow_claim.json`(-7 = -5 判据迁移 + -7 静默守卫)、`flow_energy.json`(-5 = -4 片段匹配 + -5 判据迁移)。
- **bug#1 启动等待 A/B 语义（-3，用户决策）**：点完「进入游戏」有 A(未签→签到窗)/B(已签→底栏) 两终态，
  原只等「户外主界面」单选 → A 形态下底栏被签到窗盖住 → 10s 超时软失败 → `stop_round` 中止整轮
  （16:35 实弹，当日仅因勾选路径统一 skip 才幸免）。修法：`wait_scene` 支持**场景列表**（一帧共用、
  逐场景判定、任一命中即成功，单场景行为逐字节不变）+ scenes.json 新增「**签到中**」`any[点击签到]`
  + startup 等待改 `["户外主界面","签到中"]`（timeout 10 不变）。**原「静默等待」引擎变体需求就此关闭。**
- **bug#2 光偶像片段匹配（-4，用户诊断）**：判标太大被 OCR 拆块 → 单块永不完整含「光偶像」，
  入口 3 轮全空、后续 5 轮在主页空转（「暂未开启」为下游症状）→ 关键字放宽
  `["光偶像","光偶","偶像","像"]`（用户明示授权片段匹配；限定该页上下文）。
- **bug#3 B1 场景判据迁移（-5）**：核查确认场景判断代码零问题（16:35 日志 127 次判定全对）；
  误判源是三流程残留的**旧文本判据**（`if_text[菜单/离开/奇妙花宝]` 任一命中 → 闪耀变身页左上自带
  「菜单」即过）。全量迁移 10 处判定步 → `if_scene`/`wait_scene 家园界面`
  （energy 3+描述 / plant 3+2+描述 / claim 2），零引擎改动；区域约束改由「锚点+8钮≥3」结构化替代。
- **bug#4 好友列表底行死区补救（-6，用户方案一）**：底行（槽位5）角标可见但家园图标点击落视口裁切死区
  （16:35 底行 2/2 失败、3 次×15s 全吞）→ 常规采集跳过槽位 >4；页尾**上滑一行**（距离=相对行高
  `ROW_STEP_REL`）→ 停稳重扫 → 采集已入安全区者；预算 3 次/页、失败 y 聚类拉黑、位置以最近重扫为准
  （不依赖页码视图模型）。配套引擎新原语 **`swipe_rel`**（手势，**规则 6 边界经用户裁定**：手势参数
  非点击坐标；仅在已确认 `in_list` 时调用）+ `connect()` **连接即读实机尺寸**（先清零再探帧）
  + WebUI 实机参数**三态显示**（待读取/读取中…/实机值）。
- **bug#5 软失败消噪（-7，用户确认定性）**：噪声=不指向真实故障的失败登记（16:35 claim 3 项
  「今日礼盒不可领」+ social 1 项「确认弹窗慢半拍但紧随点击照样命中」）→ 时间礼盒三档
  `wait_text[恭喜获得] 3s`（无条件、超时即登记）改**静默守卫**（`sleep 2` + `if_text` → then 点标题防穿透
  / else `sleep 1.5` 复查，覆盖窗口 3.5s ≥ 原 3s）；social 委托确认 `wait_text 5s` 改静默等窗
  （sleep 3 + if_text 放行 / else 2.5s，覆盖 5.5s ≥ 5s），后续 click_text 保留。不可领日零登记。
  「我换好了」同型**暂缓**（晚间未开放无法验证，入面板 C24）。
- **bug#6 摇钱树模板（-8 前离线诊断）**：`tree_close.png` 经 10-05 连拍帧复检 **0.942 命中=有效**，
  16:35 的 0.785 属当日面板形态差异 → 不重裁，入面板 C25 实机核对。
- **bug#7 HTTP 日志分流（-2）**：`Handler.log_message` 原走 `super()` 写 stderr，运行期被 `_TeeOut`
  收进运行日志 —— 16:35 一次运行 3555 行中 **1993 行(56%)** 是 `GET /api/*` 噪声 → 改为落专用文件
  `data/webui_http_log.txt`（带锁、每次服务启动随 `_log_reset_history` 清空；`/api/log*` 仍不记）。
- **bug#8 on_fail 方案A（-8，用户拍板）**：WebUI 勾选运行原把**所有**勾选模块 on_fail 无条件改写为 skip
  → startup 的 `stop_round`（10-03「宁可当天不跑」决策）在勾选路径**从未生效**（16:35 实弹靠它才没中止，属侥幸）
  → 改为**按声明保留**（`if m.get("on_fail") != "stop_round"` 才改写），两条运行路径的启动保护自此一致。
- **主 agent 独立复验 30/30**：① wait_scene 多场景控制流（A 路/B 路/超时软失败恰 1 次/单场景向后兼容）；
  ② 「签到中」判据正负路；③ 五 flow 结构核验（energy 4 片段 + if_scene×3 + 旧文本清零；plant 3+2；
  claim 静默守卫×3、wait_text 清零、if_scene×2；social 确认静默 + 「我换好了」保留；startup 列表 timeout=10）；
  ④ webui.py 分流常量/super 移除/on_fail 保留条件 + 勾选改写语义模拟；⑤ pollin 常量 + `_rescan_skip_failed`
  拉黑过滤。规则 6 核查：批内 JSON **零**直坐标键。
- **归档**：7 批 + `zcode-handover`（活文档，含恢复指引/技术事实/决策时间线）→ `merged/`；
  C 类新增 C26-C31（HTTP 分流/光偶像片段/B1 迁移/底行补救+滑动校准/消噪回归/on_fail 方案A），
  B 类 B1/B5/B6/B7 标 ✅（里程碑 80）。
- 文档同步：FLOWS §1（启动等待 A/B + 签到中场景）、§3（plant 场景判据）、§4.1.2（委托静默等窗）、
  §5（光偶像片段 + 收尾判据）、§7.1（时间礼盒静默守卫）、§10（wait_scene 列表 + swipe_rel）。
- 待实机：C26-C31（**C29 底行补救+滑动量校准为核心**）、C24/C25 复核。


## 2026-10-07 · 合并协作区 zcode-20261006-9/-10/-11（C25 摇钱树模板重裁 + 底行补救力学验证 + 实机分辨率显示修正）（里程碑 81）

**来源**：`_collab/inbox/` 三批（-9/-10/-11），均为 10-06 深夜~10-07 凌晨**实机核对**产物（用户配合、
授权代操作）。主 agent 独立复验：模板实帧双分辨率 + 区域安全属性 + 代码路径，**全过**；
闸门全绿（JSON 15/15、步骤 27 种/249 处/0 未知、语法 8/8）。**-10 为纯验证记录批，无代码改动**。

- **-9 C25 摇钱树模板重裁（bug#6 收口）**：实机图证根因 = 旧 `tree_close.png` 56×56 把**粉色呼吸光晕**
  裁了进去（动画相位波动 0.937~0.998，16:35 的 0.785 即此因；「按钮移位 38px」推测被否定 ——
  无光晕模板跨日同位 0.996）。重裁 **44×44 无光晕** + `threshold 0.90→0.95` +
  `region [0.85,0,1,0.25] → [0.90,0,1,0.20]`（把左邻「?帮助圈」整出搜索域）。用户授权代点功能验证 ✓。
- **主 agent 复验（-9，实帧实测）**：运行空间 1280×720（当前 MAA 配置，含 1080p 实机）双帧真钮
  **0.9999/0.9853** 命中、region 内无其它 ≥0.95 位置；⚠ **修正报告一处失实**：REPORT 表称「?位
  0.58~0.76」，实测 ? 位原始分仍 **0.982**（目视图证 ?/✕ 仅内芯不同、外圈同款主导）—— 防线实为
  **region 截断**（截断后 ? 最高 0.63，需右移约 30px 才可能越阈）；1920 工作区路径（非当前配置）真钮
  仅 0.92x<0.95 → **会 MISS 而非误点（fail-safe）**；家庭页 region 内 0.944 元素因本步在守卫 then 内不可达。
  该复验结论已补进 flow_social `_note`（避免误导后续维护者）。
- **-10 底行补救力学验证（C29 前半闭环，纯证据批）**：用户手滑构造「跳转无法复刻」的底行可采态 +
  授权代操作，四阶段全部证实 -6 批设计前提：① slot5 角标 y 与 `ROW_STEP_REL` 差 2.2px（常量确认）；
  ② 底行图标连点 2 次零反应 —— **死区实锤**（元凶 = 底部横条遮挡末行）；③ 上滑一行实测滚动 188px
  （预期 145，1.30 倍过冲无害，`SWIPE_MS=300` 保持）；④ 补救后图标**第 1 次点击即进园**；
  列表为连续滚动（页码随动、跳转对话框不受影响）+ 滑动后新角标出现 =「滑动后重扫」设计必要且正确。
- **-11 实机分辨率显示修正（用户反馈）**：连接后 WebUI 显示 1280×720 而实机 1920×1080 → 三管道诊断
  定位 **MAA 截图管道长边 1280 缩放上限**（`set_screenshot_target_long_side`）—— `screen_w/h` 是
  **引擎工作区**（OCR/点击自洽，运行不受影响）非实机分辨率。修：`display_w/h` 字段（连接前有定义防
  AttributeError）+ `connect()` **双读取**（工作区=MAA 首帧清零重探；实机=**adb 原生截图直读**
  `exec-out screencap -p`，二进制安全、不经 MAA 缩放；失败置 0 仅影响显示）+ `webui.py _status`
  `screen`=实机值（回退工作区）、新增 `work` 字段 + `webui.html` 实机≠工作区时悬停提示。设计取舍：
  不调 MAA 长边到 1920（OCR 成本 2.25×）。真机测试 ALL PASS（1920×1080 / 1280×720 双值正确）。
- **主 agent 复验（-11）**：`display_w/h` 连接前默认 0 ✓、`exec-out` 二进制安全 ✓、异常捕获仅影响
  显示 ✓、旧日志串全库零残留 ✓、`_status` 语义与悬停逻辑 ✓。
- **归档**：-9/-10/-11 → `merged/`；C 类 C25 标 ✅（待浇水实机销项）、**新增 C32**（实机分辨率显示，
  重启 webui 即验）；C29 力学验证标 ✅（完整流待计划运行）。
- 文档同步：FLOWS §4.1.1（模板重裁 + 安全论证 + 1280 工作区口径）、§10（connect 双读 + 工作区 vs 实机）；
  PROJECT_GUIDE §3.1（工作区口径警示 + 模板表 tree_close 行更新）、§5 待实机项 ⑩。
- 待实机：C32（重启 webui 即验即销）、C25 销项（下次浇水）、C29 完整流，其余同里程碑 80 清单。


## 2026-10-07 · 合并协作区 zcode-20261006-12/-13/-14（WebUI ⚙ 全量可点 + startup on_fail 改 skip + 等待「纯等待时钟」）（里程碑 82）

**来源**：`_collab/inbox/` 三批（-12/-13/-14），均源自 10-07 用户报障与 22:49 运行日志分析；
其中 -13/-14 是用户拍板的两个决策（C 方案 / 甲方案）。主 agent 独立复验 **23/23 全过**；
闸门全绿（JSON 15/15、步骤 27 种/249 处/0 未知、语法 8/8）。

- **-12 WebUI「使用界面」模块 ⚙ 全量可点（用户报障）**：根因 = 后端 `_module_settings(mid)` 只给
  claim/startup 定义了面板元数据，其余返回 `[]` → 前端 `hasSettings=false` → 齿轮渲染 `disabled`
  （disabled 按钮不可点，而齿轮 onclick 本身早已支持无设置情形）。修：补 `social` 分支（5 个真实
  if_config 开关，默认值与 config.example 一致）+ 齿轮移除 `disabled`、无设置时 title 提示可点、
  opacity .55。plant/energy/daily/idle 经 grep 核实**无任何 if_config**，如实返回 `[]`（不造假设置）。
  主 agent 复验：调 `Handler._daily` 实测 social 5 键齐全且 pollin=true/shine=true（按注入 config 回显）、
  四模块 `[]`、startup 2/claim 3 不变；5 键与 flow_social.json 的 if_config **一一对应**。
- **-13 startup `on_fail` stop_round→skip（用户决策 C）**：22:49 实弹 —— 冷加载 >10s 撞 wait_scene 10s 窗口
  → 软失败 → 整轮终止，而行 34 `if_scene 户外主界面 HIT` 证明**其实已进入游戏**（同号直登、账号正确）。
  等待超时属「慢加载」类失败；**错误账号风险已由切号链 `abort_on_fail` 结构性兜底**（认不出入口/账号
  即在点「登录」前中止），与是否超时无关 → 用户拍板改 skip。daily.json 一处 + 决策链 `_note` + description 同步。
  主 agent 复验：7 模块全 skip、`_note` 含 abort_on_fail 依据、description 已更新。
  ⚠ 与 10-03「宁可当天不跑」决策的**关系已在文档中写明**（风险覆盖面变化：从"账号风险"到"仅慢加载"）。
- **-14 等待「纯等待时钟」（用户决策 甲）**：`wait_text`/`wait_text_gone`/`wait_scene` 三处循环骨架
  统一改为 `timeout` **只累计纯等待**（每轮探测后的 sleep），截图/OCR 耗时不计入 → 探测数与机器快慢解耦，
  恒定 ≈ `ceil(timeout/interval)`（10s/1.5s → 7 次；3s/1s → 3 次）；日志携带探测计数
  （`[等待超时] … (纯等待10s, 探测7次)` / `[等待成功] … (第N次探测)`）。改因：22:49 实测登录页轮播动画
  打死帧缓存 → 单轮全图 OCR 5.6s → 旧墙钟语义下 10s 窗口被 OCR 吃掉 83%（仅 2 次探测），冷加载即误报。
  主 agent 复验（mock 实测）：探测数=ceil 语义 4 例、OCR 耗时不计入（墙钟 3.31s > 纯等待 1.0s 而探测 11 次）、
  命中早退、失败文案、wait_scene 单/多场景、`deadline` 全文件清零。
  > **主 agent 备注（非缺陷）**：`waited += interval` 为浮点累加，interval 取 0.1 这类二进制不可精确
  > 表示的值时可能多 1 次探测（实测 11 而非 10）—— 良性（只会多探测、不会少），项目实际只用 1.0/1.5（精确）。
- **主 agent 补齐入仓模板**：`data/config.example.json` 补登 **`enable_rabbit`** 键及其说明
  （flow_social.json §4.1.4 早已用 if_config 读取，-12 将其曝光到 WebUI 却无模板登记 → 按项目约定补齐）。
- **性能优化路线图归档**：-14 REPORT §4 的 4 项优化（`ocr_threads` 配置 / 相邻同词步骤定位复用 /
  区域化 OCR / 挂机时段 720p）连同实测基线（全图 OCR 5.6s/轮、动画帧缓存永 miss）归档为
  B8（四要素齐备，逐项待用户点头后出批）—— 回应用户「优化性能与提升速度是始终的要求」。
- **归档**：-12/-13/-14 → `merged/`；C 类新增 C33（WebUI ⚙）/C34（纯等待时钟 + startup skip），
  C31 预期随之修订（原「制造启动失败应立即停轮」作废 → 新预期「失败跳过、汇总如实」）。
- 文档同步：FLOWS §0（7 模块一律 skip + startup 修订历程）、§1 §10（纯等待时钟语义 + 日志新格式 + 步骤表）、
  PROJECT_GUIDE §3 步骤表、§5（⑨ C31 修订 + ⑪ 里程碑 82）。
- 待实机：C33（重启 webui + F5 即验）、C34（下次计划运行观察慢加载与探测计数）。


## 2026-10-07 · 合并协作区 zcode-20261007-15（性能批A：过宽块拆分结果缓存，单轮 OCR 提速 91%）（里程碑 83）

**来源**：`_collab/inbox/zcode-20261007-15`（用户已批准的 B8 性能路线图批A）。主 agent 独立复验 **8/8 全过**
（含缺陷复现），闸门全绿（JSON 15/15、步骤 27 种/249 处/0 未知、语法 8/8）。

- **改动（ocr_engine.py，1 处机制 + 2 字段）**：`__init__` 新增 `_split_cache`/`_split_lock`；
  `_ocr_frame` 的过宽块（宽>90px）拆分环节加缓存 —— 命中直接复用拆分子块（跳过 2x 放大重识别），
  未命中才真拆入库；命中重插 = LRU 续期，上限 400 条。**背景**：该环节实测 **7.5~9.6s/帧
  （占单轮 OCR 60~85%）**，而过宽块多为静态 UI 碎片（顶栏簇/花园名/横幅）逐帧原样重现却帧帧重拆。
  **提交方真机证据**：首帧冷拆 7.48s → 二帧 **0.69s（提速 91%）**，两次拆分子块文本与坐标完全一致。
- **⚠ 主 agent 修订（正确性缺陷，已复现）**：缓存键原为**纯裁片像素指纹**，而缓存值存的是
  **全帧绝对坐标**（`/2 + origin`）—— 若同一像素内容出现在**不同位置**（重复 UI 元素 / 移动中的横幅，
  且 10px 边距恰好一致），复用会把上一位置的**陈旧坐标**当结果返回 → 定位错误
  （正是本项目反复警惕的"陈旧坐标"类风险，与历史 fallback 自我强化事故同源）。
  主 agent 用合成帧**离线复现**：提交版两块均返回 (100,100)（第二块被错误复用）；修正为
  **键含裁片位置 `(origin_x, origin_y, blake2b16)`** 后 → (100,100)/(600,400) 各自正确。
  **速收益不受损**：静态碎片（同位+同内容）照旧全命中（跨帧 2 帧仅 2 次拆分，等价幂等）；
  移动/重复内容自动重拆（安全优先）。
- **主 agent 独立复验 8/8**：① 提交版缺陷复现 + 修正版坐标正确（同一合成帧对照）② 拆分次数
  （提交 1 = 缺陷症状 / 修正 2）③ 帧指纹变+裁片未变 → 复用（拆分不增）④ 裁片内容变 → 真重拆
  ⑤ 冷热子块一致 ⑥ LRU 上限 400 且最旧驱逐 ⑦ 新条目计数 ⑧ 两版对照。
- **路线图状态更正**：B8 的 ① `ocr_threads=0` **已收回**（提交方 24 核实测无收益，
  此前「快 ~30%」预估不成立，PROJECT_GUIDE §11.4 同步更正）；批A ✅ 完成；
  批B（相邻同词步骤定位复用，21 处对）/批C（区域化 OCR + 模块级计时汇总）/④（挂机时段 720p）待用户点头。
- **归档**：-15 → `merged/`；C 类新增 C35（拆分缓存实机回归：整轮耗时/CPU 对照 §11.1 基准
  58m21s + 定位无异常）。
- 文档同步：FLOWS §10（第 4 条：拆分结果缓存 + 键含位置的修订说明）、PROJECT_GUIDE §11.4 更正 +
  新增 §11.5（里程碑 83 拆分缓存）。
- 待实机：C35（下次计划运行核对整轮耗时/CPU 与定位正确性）。


## 2026-10-10 · 合并协作区 zcode-20261007-16（性能批B：相邻同词步骤定位复用）（里程碑 84）

**来源**：`_collab/inbox/zcode-20261007-16`（B8 路线图批B，用户已批准动工）。主 agent 复验：
提交方离线验收 26/26（**重定向到主仓库合并版执行**，修正其 sys.path 指向交付副本的陷阱）+ 主 agent
独立补充 8 项全过；闸门全绿（JSON 15/15、步骤 27 种/249 处/0 未知、语法 8/8）。
**提交中夹带 `__pycache__/*.pyc` 构建产物，已按硬性规则剔除不入库。**

- **改动（ocr_engine.py 6 处，+119/−3 + config.example 1 键）**：挂机流程高频存在「if_text/wait_text
  刚判到某文字 → 紧邻 click_text 点同一文字」的相邻对，同一帧上却各自截图+全图 OCR。本批让紧邻的
  `click_text` 在**查询兼容**时直接复用上一步 OCR 真实命中点位，免二次截图 + 免全图 OCR。
  机制：`_step_seq`（run_step 单调序号，纯文档节点不消耗）+ `_guard_hit`（if_text/wait_text 命中时登记
  关键字/区域/阈值/exclude/命中块 score+text）；`_take_guard_point` 六重守卫全过才复用（**一次性消费**）：
  ①仅紧邻下一步 ②未显式传 img ③关键字 ⊆ 守卫且守卫 exact=False ④区域 ⊆ /阈值 ≥ /exclude ⊇
  ⑤use_cache 均值复核路径不复用 ⑥复用点自证（score 达标/文字满足语义/不含 exclude/落在区域内）。
  全局开关 `guard_reuse`（默认 true）一键退化为旧行为。
- **主 agent 静态核查**：复用路径 `_log_click(kw0, keywords, pt, "ocr", category=_step_category)` 与
  原命中路径签名逐字一致（真实 OCR 命中入 KB 合规）；`_last_locate_source="ocr"` 一致；`kw0` 在插入点
  前已定义；`loop_text`/`loop_times` 内部**不直调 click_text**（do 子块经 run_steps 消耗序号）→
  循环前守卫不会泄漏进循环体；`mark` 语义保持（复用=真实命中，retry_loop 判回成正确）；
  `no_fallback` 不受阻（复用是本次运行的实时命中，非历史坐标回退）；批A 拆分缓存 origin 键修正保留（累计性 ✓）。
- **时序局部性反而改善（主 agent 论证）**：旧路径 click 在截图后 ~5.6s（OCR 耗时）才点；复用路径
  点击距截图仅毫秒级 —— 按钮位移窗口更小，点击时准性不降反升。跳过的 12 处相邻对（关键字/区域非子集、
  阈值更严等）保守不动，照旧各自识别。
- **复验结果**：①端到端真实 flow_startup `if_text(登录)→click_text(登录)` 对：locate 仅 1 次、
  点击坐标=守卫点、零隐藏截图；②中间隔步不复用（locate 2 次）；③`guard_reuse=false` 完全退回旧版；
  ④批A 拆分缓存回归（位置键坐标正确）；⑤config.example `guard_reuse` + `enable_rabbit` 两键齐。
  提交方 26 项（等价 A1-A6 / 守卫链回归 B1-B11 / 区域真值表与 seq 单测 C1-C6）在合并版上全过。
- **相邻对审计（提交方只读扫描）**：26 对中可复用 14（claim 9 / energy 1 / social 1 / startup 3，
  均为每轮必跑热点）、保守跳过 12（行为不变）。
- **归档**：-16 → `merged/`（剔除 pyc）；B8 批B 标 ✅（离线验收级，实机冒烟建议见 C36）；
  批C（区域化 OCR + 模块级计时）仍待用户点头。
- 文档同步：FLOWS §10（第 5 条：相邻定位复用 + 六重守卫）、PROJECT_GUIDE §11.5（路线图状态）。
- 待实机：C36（非阻塞冒烟：跑一轮 startup/claim，日志应现 `(复用上一步守卫定位, 免重扫)` 且后续点击
  与旧版一致；异常时 `data/config.json` 置 `guard_reuse: false` 一键回退）。


## 2026-10-10 · 协作架构整改：三层隔离 + 新增 `_coagent` 工作空间（治理项，非功能里程碑）

**背景**：用户指出协作架构缺陷 —— `FAA_basis` 根目录被同时当作"其他 agent 的工作空间"，
导致根目录文件混杂（`AGENT.md`/`docs/`/`memory/`/`agents/`/`todo/`/`.zcode/` 等散落）。

**勘察结论（根因，非"乱放文件"）**：两个协作 agent 框架把 `FAA_basis` 当成了自己的**根**：
- **office-claw 治理包**：`.office-claw/governance-bootstrap-report.json` 内 `"projectPath"` 写死
  `<工作区根>`（packVersion 2.0.0）→ 在根生成 `BACKLOG.md`、`docs/SOP.md`、
  `docs/{features,decisions,discussions}/`。
- **DeepAgents 风格 agent home**：`AGENT.md` 首句「This folder is home.」，引用
  `SOUL.md`/`IDENTITY.md`/`skills/`/`agents/`/`todo/` → 在根生成 `AGENT.md` `SOUL.md` `IDENTITY.md`
  `USER.md` `HEARTBEAT.md` + `agents/` `skills/` `todo/` `memory/` `context/` `messages/`
  `prompt_attachment/` `coding_memory/` `.agent_history/`。
- **zcode**：`.zcode/plans/`、`.zcodeignore`。
> ⚠ **关键判断**：只新建 `_coagent/` 目录**不能收口** —— 必须把各框架的 workspace/project 根
> 指向 `_coagent/<agent>/`，否则下次运行仍在根目录重建脚手架。

**本次落地（非破坏性）**：
1. 新增工作空间区 **`_coagent/`**（含 `README.md` 规则 + `zcode/`、`officeclaw/` 两个子目录）。
   层级 = `FAA_basis` 下仅允许 `FlowerAutoAssistant/`（代码区 git）`_collab/`（正式提交区）
   `_coagent/`（草稿工作空间）`_dev/ _test/ _backup/ .trae/`（既有）；**其余一律不得落在根**。
   本区位于 git 仓库之外 → 天然出仓，无需改 `.gitignore`。
2. 更新协作协议 `_collab/README.md`：§1 增硬性规则 7（工作空间在 `_coagent/`）、§2 目录树补注、
   新增 **§7 三层隔离**（代码区／工作空间／正式提交区，含"谁写/入 git/参与合并"三列对照表）。
3. 更新 `docs/PROJECT_GUIDE.md` §0「30 秒上手」：工作区根说明改为只列允许的固定区域 + 三层警示。

**迁移执行（2026-10-11 用户手动完成，主 agent 复核通过）**：
- 项目根已收敛为白名单 7 项：`FlowerAutoAssistant/` `_coagent/` `_collab/` `_dev/` `_test/` `_backup/` `.trae/`；
  全盘搜索确认**无残留**。
- `_coagent/` 实际落位（用户命名规范 = `<项目名>-<agent>`）：
  - `FAA_basis-officecAce/` —— office-claw 治理包 + DeepAgents home，**39 项已迁入**；
  - `FAA_basis-zcode/` —— `.zcode/`、`.zcodeignore`，**4 项已迁入**；
  - `FAA_basis-codeart/` —— 空置待用（第三个协作 agent codeart 的工作空间）。
- 按判定结论**删除 4 项**：`.agent_history/`、根 `config/maa_option.json`、根 `debug/maafw.log`
  （agent 以根为 CWD 跑 MAA 的产物）、根 `.gitignore`（根非 git 仓库，本就不生效）。
- 新增跨项目参照文本：`_coagent/多agent协作架构_经验与模板.md`（问题/根因 → 三层架构 → 目录模板 →
  两份 README 必备章节 → 配套机制 → 迁移 SOP → 8 条坑 → 复核清单 → 本项目实例 → 新项目 5 步落地）。

**仍待用户完成（只有人能改）**：各 agent 框架的工作区/项目根配置必须指向 `_coagent/<项目>-<agent>/`
（office-claw 的 `projectPath`、DeepAgents 的 home、zcode 的工作目录）；未改配置前，框架下次运行
仍会在项目根重建脚手架。


## 2026-11-03 · G1 v2：花宝道具受控真实购买 `buy_item` + 手套两态阈值加固（里程碑 111）

**来源**：用户明确授权真实花费仙豆，要求 pat/touch 链走通「购买道具 → 确认 → 获得道具」；同时区分
0 库存「挠痒痒」与有库存手套两种相似图标。**未提交**（只写工作区，遵守本轮约束）。

### 111.1 引擎：新原子 `buy_item`（步骤类型 41→42）

- **安全链（缺一不可）**：① 单轮硬上限（`baobao_buy_max` 默认 1，失败尝试也计数，达限即软失败退出）；
  ② 确认框 **OCR 全文 AND** 核对（标题/商品名/消耗/仙豆/说明，跨行按 y 分桶拼接去空白）+ 数量行纯数字=1、
  价格行数字=22（分区域读，不接受「只有确认按钮」）；③ 开跑读余额 B0，`B0 < max(10000,22)` 立即停；
  ④ OCR 点「购买」（exact + 区域 + `no_fallback`，禁用缓存回退）；⑤ 点击后 0.12s 起多次快照读 B1，
  **差额必须 -22** 才 PASS；B1 不可读 → `balance_unverified` WARN（不伪造差额），到手与否交到货复核；
  ⑥ 弹窗 5s 未消失/差额不符 → 关 ✕ → `report_failure` → `BranchAborted`（只中止本道具分支，继续收尾归位，
  **不追加购买**）。
- **配置缺键安全**：`eval_config` 支持步骤 `default`；`enable_baobao_buy` 缺键按 **true**，
  `baobao_buy_floor` 默认 10000、`baobao_buy_max` 默认 1（`data/config.example.json` 已带注释）。
- 弹窗区域按 11-01 取证件实测：标题(380,148)/数量(625,423)/价格(647,469)/购买(634,526)/余额(1084,27)/
  ✕(923,157)；`dialog_region [0.22,0.17,0.78,0.82]`（面积 0.364≤40%，可走裁片 OCR）。

### 111.2 流程：touch 段购买门 + 到货复核（不改任何 `touch_drag`）

- 点击 `tpl_touch_glove` 后插 `if_text['购买道具']`：命中=0 库存 → `if_config(enable_baobao_buy, default:true)`
  → `buy_item` → `reward_dialog` → 到货复核 A（仍弹框 → 关 ✕ + `fail_flow`）→ 重选 `tpl_touch_glove` →
  到货复核 B；开关关闭 → 关 ✕ 跳过使用段。**else**（未弹框=有库存）→ 原使用段（计数→拖拽→复核→有界重试）。
- **实机修订（2026-11-03 当晚）**：0 库存时**首次点击只选中、不弹框**，拖拽到花宝身上后才弹「购买道具」
  （实机会话逐步观察；`click_touch_t0..t2` 三帧 md5 全等=弹窗出现后持续在屏，证明它**不会自动关闭**，
  故门 2 可稳定读 `if_text`）。故把购买门副本插到 `touch_drag` **之后**：
  `count_probe → touch_drag（原样未改）→ if_text['购买道具']`；命中即受控购买并跳过使用段，未命中走原
  `reward_dialog/计数/复核`。链首门保留为「入口已开弹窗」守卫。两道门共用同一 `buy_item`。
- **手套两态阈值** 0.90→**0.95**（4 处原步骤 + 新增 1 处到货重选）：实测自身 0.990/0.993、对其它行
  0.870~0.884（分离 ≥0.106），保留 `region_rel` + `no_fallback`。
- D19（两处 `wait_text_gone` 无 `require_seen`）与 D21（2 处 `buy_popup_close` = 0.97 + region + no_fallback）
  **原样保留**；新增 2 处 ✕ 步骤复用同参数（现共 8 处，全部同参数）。

### 111.3 两态分离度实测（2026-11-03，1280×720 实帧，真实 `locate_template` scale 0.9~1.1）

| 项 | 帧(角标) | region 最佳 | 位置 | 全屏最佳 | 全屏次优(排除本图标) |
|---|---|---|---|---|---|
| touch 正样本(有库存) | `buy_post`(5) | **0.9949** | (160,350) | 0.9949 | 0.9131 |
| touch 正样本(有库存) | `buy_verify_reclick`(4) | 0.9949 | (160,350) | 0.9949 | 0.9131 |
| touch **对方(0 库存, 无遮罩)** | `touch_instock`(**0**) | **0.9949** | (160,350) | 0.9949 | 0.9131 |
| touch 对方(0 库存, 弹窗遮罩) | `buy_pre`/`buy_popup_zero_stock`(0) | 0.6828 | (295,185)假点 | 0.9601 | 0.9271 |
| touch 对方(0 库存, 遮罩 **亮度归一**) | `buy_pre`/`click_touch_t0`(0) | 0.9390 | (160,350) | 0.9390 | 0.9049 |
| pat 正样本 | `buy_post` | **0.9932** | (160,139) | 0.9932 | 0.9167 |
| pat 对方(0 库存, 遮罩) | `buy_pre` | 0.7304 | (295,187)假点 | 0.9186 | 0.9185 |
| touch 对同行其它道具 | `buy_post` 局部裁 110px | 0.8760(食物) / 0.8692(清洁) | — | — | — |

- **结论：两态模板完全不可分** —— 0 库存（角标 0、无遮罩 `touch_instock`）与有库存（角标 5/4）
  **同分 0.9949**；亮度归一后两态像素差仅 16/12100 px（角标数字+抗锯齿），模板 73×53 **未含角标**。
  → 只能靠行为判据 `if_text['购买道具']`，不做模板硬判。弹窗遮罩下 0.6828/0.9390 是**亮度**而非形态。
- **阈值取实测分离值**：region 内正例 0.9949 / 区内负例最高 0.9131 → 取 **0.95**（两侧余量 0.037/0.045）；
  `region_rel=[0.05,0.12,0.2,0.62]` 收窄已保留，禁止缓存回退的 `no_fallback` 仅在本链的高危步（购买/关闭）启用。
- ⚠ **全屏负样本风险**：0 库存遮罩帧全屏最佳 0.9601（>0.95）落在假位置 → 若去掉 region 会误命中；
  region 收窄是硬前提，不得移除。

### 111.4 实机真实成交（2026-11-03，用户授权，仅 1 次）

- **购买前**：角标 `0`；确认框 OCR 全文（跨行拼接）=
  `购买道具挠痒痒用于小花宝婴儿、成长阶段，奇妙花宝1、2阶段，可使用5次。增加3点年龄点数。最小最大消耗22仙豆购买`；
  价格区读数 `[22]`；余额 **B0 = 5,248,050**（右上角 1084,27）；「购买」OCR 命中 (633,525)。
- **执行**：`buy_item` 单轮第 1/1 次 → 全文 AND 通过 → OCR 点「购买」→ 弹窗第 1 次探测即消失。
- **购买后**：角标 **0→5**（`buy_post_1280.png`）；重开弹窗只读复核余额 **B1 = 5,248,028**，
  精确 **-22**（`balance_after_purchase_1280.png`）。道具计数 5→4（`buy_verify_reclick_1280.png`）证明可用。
- **诚实边界**：点击瞬间 B1 采样为空（弹窗关闭过快）→ 引擎按 `balance_unverified` WARN 不伪造；
  -22 来自事后重开弹窗的只读复核。**本轮未再成交第二次**（预算上限 1 次已用）。
- **未验证**：整条 `flow_daily_task` 端到端购买路径未重跑（再跑即第二次花费，超出用户本轮预算）；
  结构+原子已在实机分别验证，流水线调用为离线/结构验证（闸门 42 种/371 处/未知 0）。

### 111.5 闸门

- JSON 15/15、**42 种 / 371 处 / 未知 0**、语法 9/9；`click_rel`/`fallback_rel` 新增 0。

## 2026-11-07 · 修日志暴露的 4 个实际 bug：好友列表出口阈值 / 假兜底 / 归位静默 / 门控日志（里程碑 112）

**来源**：`faa_log_20261107_223541.txt`（social 22:03–22:23、卡死窗口 22:22:12–22:33:53 共 11m41s）。
用户裁定：回溯方案作废，本轮只修实际 bug，不设计新机制、不加锚点栈、不改模块编排与 `on_fail`。**未提交**。

### 112.1 `friendlist_exit.png` 阈值 0.95 → 0.92（真实存证帧重定标）

- **现象**：日志里该钮 24 次调用 / 48 次尝试**一次都没点下去**，实帧恒 **0.9411**（各尺度 0.9320~0.9411）。
- **正样本（好友列表展开态）**：24 张 `debug/escape_fail_friendlist_*.png`（同一冻结画面，**同分** 0.9411 @(548,336) 尺度 0.9）
  + `data/annot_shots/ann_1_15768.png` **0.9824**(552,338) + `ann_1_44654.png` **0.9494**(546,336) → **26 帧最低 0.9411**。
- **负样本（非好友列表整屏，同区域 [0.37,0.35,0.52,0.60]）**：

| 负样本 | 区域最高分 |
|---|---|
| 世界聊天面板 `ann_1_44994`（同一枚 »，箭头朝左） | **0.9071** |
| 家园过场 `_enter_garden_fail`（云帆帆雨雨正在飞向家园 50%） | 0.8960 |
| 花宝页/购买弹窗（6 张 `escape_fail_unknown_scene_*` 等） | 0.8439~0.8900 |
| 花宝两态手套样本 11 张 | 0.8403~0.8900 |

- **结论阈值 = 0.92**：正样本余量 **+0.0211**，负样本余量 **-0.0129**（离误命中还差 0.013）。
- **模板未重裁（有数据支撑）**：从失败帧重裁 44x62 / 52x70 紧框后，正样本升到 0.9905~1.0000，但花宝页同区域也升到
  **0.9581~0.9602**、过场帧 0.9814~0.9839 —— **分离度从 0.047 掉到 0.024**，故 0.941 定性为「模板里带了少量背景，
  背景随场景变色」造成的分数下移，**不是模板漂移**；保留原 83x83 模板。
- （`_badge_zoom`/`_icon_contact`/`_row3_zoom` 是放大裁片非整屏，不进负样本统计。）

### 112.2 删除好友列表的假兜底 `OCR ['离开']`

- 旧次路径固定搜底部栏右区 `[0.70,0.88,1.0,1.0]`，而该区域在好友列表里只有「删除好友@0.78(1052,671) /
  添加好友@0.70(1223,689) / 好友设置」——全项目从无「离开」二字，**结构上永不可能命中**；
  日志 48 次 `leave_miss` 全部来自它，且每次还要先白等 5s。
- 现改为：模板未命中 → 打印实际阈值 + 「不盲点」→ 换新帧重试一轮；两轮仍不中 → 如实报出 + `save_escape_evidence`。
  **不留永不可能命中的假路径。**

### 112.3 归位失败不再静默（软失败登记）

- 旧 `run_friend_pollin` 最后一行 `print(f"[好友采粉] 回自己家园 -> {ensure_home(eng)}")` **丢弃返回值**，
  日志第 1180 行 `回自己家园 -> False` 之后第 1186 行仍 `<<< 模块完成: social`，energy/claim/daily 三个模块
  在同一个卡死画面上连累空跑。
- 现：`home_ok = ensure_home(eng)` → 写入 `summary['_home_ok']` → False 时 `pollin.report_failure(模块名, ...)`
  （只登记软失败并打印 `[失败]`，**不中止编排、不改 `on_fail`**）。返回结构变为 `{'密友':n,'好友':m,'_home_ok':bool}`，
  `ocr_engine` 的 `friend_pollin` 分支原有 `any(v is None ...)` 判定不受影响。

### 112.4 `close_dialog` 门控只说排除谁（不改点击逻辑）

- 日志第 1238 行读到 `close_online_small score=0.942 -> (1124,85)` 后被主界面门控排除，但日志只写
  「共享小✕/纯白圆不参与」，**没写被排除的是谁/什么分/在哪**。
- 现在门控命中时追加打印 `排除候选: '名字'(类型, 通道 分数) | ...`。门控本身**正确且保留**：好友列表真出口是左缘 » 钮，
  这里的小✕本就是误命中，**不为绕过门控放开小✕点击**。

### 112.5 验证与闸门

- **离线（真实引擎 `locate_template` + 24 张存证帧 + 3 张标注帧）**：正样本 **26/26 命中**（最低 0.941 ≥ 0.92）；
  负样本（19 张整屏：花宝页/购买弹窗/过场/世界聊天/花宝样本）**0/19 误命中**。
- **流程级（假引擎注入帧）**：`leave_friend_list` 返回 True，点击 **(548,336)** 落在 » 钮像素范围
  x[524,557]/y[300,365] 内；**幂等**：已在非列表画面再调用 → 0 次点击。
- **闸门**：JSON 15/15 可解析、步骤类型 **42 种 / 371 处 / 未知 0**、语法 9/9 通过。
- ⚠ **未做真机复跑**：发起时 MuMu 未连接（`adb devices` 空、实例 `is_android_started=false`），
  用 `MuMuManager control -v 0 launch` 拉起后 4 分钟仍无 adb 设备（窗口已开、Android 未启动），已 `shutdown` 收尾。
  故本轮验证**只到离线存证帧 + 流程级**，真机「能关列表 / 能回自己家园」仍待下一次实机回归。

## 2026-11-09 · 原生窗口外壳（WebView2 / pywebview）+ zcode 下载桥修复（里程碑 113）

**来源**：另一开发线程提交 `714a919`（新增 `webui_app.py` / `start_webui_app.bat`，`requirements.txt` 加
`pywebview>=6.0`），该提交**未同步文档**；协作区 `zcode-20261109-15` 随后提交了针对新外壳的 bug 排查与修复。
本条为**事后同步**，并把审阅通过的交付**落位到工作区**（未 commit）。

### 113.1 外壳本体（commit 714a919）

- **定位**：`webui_app.py` 只做窗口外壳，`webui.py` / `webui.html` **一行不改**；`start_webui_app.bat`
  双击启动（`--port` 缺省 8765，优先用 `.venv`）。
- **端口策略**：启动先探测 `127.0.0.1:<port>` —— ①已有 FAA 实例（`/api/status` 同时含 `flow_dir` + `ui_build`）
  则**直连、不重复起服务**；②空闲则在本进程内用 `webui.Handler` 起同款 `ThreadingHTTPServer`
  （同步 `webui._SERVER`，页面「关闭服务」照常生效）；③被其它程序占用则原生提示后退出（返回码 2），不静默失败。
- **与旧 `start_webui.bat` 的关键差异**：**启动不自动打开浏览器**（旧 bat 会开）；只在菜单「🌐 切回浏览器」
  手动打开，且同进程只开一次（`_STATE["browser_opened"]`）。正好对应 2026-11-09「反复弹窗」排查后的诉求。
- **关窗**：`closing` 事件先返回 False 拦下（不能在 FormClosing 里直接弹模态框），后台线程弹原生 MessageBox；
  确认后 `_stop_server()` + `os._exit(0)`（pywebview 6 + WebView2 关窗后消息循环可能僵留，硬退出兜底）。
  确认策略与页面 `confirm_page_close` 同口径，流程运行中**始终确认**。
- **降级**：pywebview 缺失 / WebView2 建窗失败 → 原生提示 + 默认浏览器打开，进程不崩。

### 113.2 zcode-20261109-15：WebView2「保存日志」失效（已落位）

- **根因**：`webui.html` 的「保存日志」两条路径（`/api/log_download` 服务端导出、停服后页面快照）都经
  `_downloadBlob()`（webui.html:926，`Blob + a.download + click`）。**WebView2 没有浏览器下载管理器**，
  pywebview 6.2.1 默认不处理 `DownloadStarting` → 下载被**静默丢弃**（无文件、无提示）；浏览器内同一功能正常。
- **修法（壳层接管，页面/服务零改动）**：
  ① `_Bridge.save_file(filename, data_b64)` 经 `js_api` 暴露；优先 `webview.SAVE_DIALOG` 原生另存为，
  取消/异常分别返回 `__cancelled__` / `__error__`；对话框不可用时兜底写 `~/Downloads`（重名自动 `_1` 序号）。
  ② `events.loaded` 每次导航后注入 JS 覆盖 `window._downloadBlob`（`__FAA_DL_BRIDGE__` 幂等标记）：
  blob→arrayBuffer→分块 base64→`pywebview.api.save_file`，页面右上 toast 反馈；**桥未就绪时回落原实现**。
  ③ 覆盖一个全局函数即同时覆盖两条保存路径；「切回浏览器」走真浏览器下载，不受影响。
- **落位指纹**：`webui_app.py` md5 `6050303699f0d9b07718269945927e92`（16709 B / 425 行），与交付一致；
  diff **+110 / −0**，既有函数零改动（`review_batch` R10 语义差异 0 处）。

### 113.3 审阅与验证（主 agent）

- `tools/review_batch.py --batch zcode-20261109-15`：**PASS**（R1 基线 md5 一致 / R6 模板引用全在 / GATE 全绿 /
  语义差异 0）。注：脚本按路径分级判为 **T0**（`webui_app.py` 不在 T2 清单），故本次**按 T2 口径人工逐 hunk 复核**：
  只新增 `_Bridge` / `_inject_download_bridge` 两个符号与 `create_window` 两个参数，无既有函数修改，
  无 `click_rel` / `fallback_rel` / 阈值类新增。
- 离线：`py_compile` PASS；无窗口环境 `import webui_app` OK；交付方桩测
  （`evidence/test_bridge_output.txt`）兜底写入 / 重名序号 / 坏 base64 防护 / 空窗安全均 PASS。
- 环境核对：`.venv` 已装 `pywebview 6.2.1`；`webui.py` 被复用的内部符号
  （`Handler` / `_SERVER` / `_set_running` / `_running` / `log_append` / `_log_reset_history`）**全部存在**。
- 闸门：`tools/check_project.py` **全绿**（JSON 15/15、步骤类型 42 种 / 371 处 / 未知 0、语法 9/9）。

### 113.4 未验证 / 待实机（C63）

- **WebView2 窗口内**的另存为对话框、JS 注入时序、`pywebview.api` 就绪时机**均未实证**（本机无 WebView2 自动化环境）；
  `confirm()` / `alert()`（关闭服务 / 清理缓存截图确认流）在 WebView2 下是否可用也未实证；
  运行中经菜单切页会触发页面 `beforeunload` 确认（与浏览器一致，观察项）。
- 真机验收清单见 `_collab/inbox/zcode-developing/C类_待实机回归.md` **C63**。

## 2026-11-16 · 全项目静态审查修复批（里程碑 114）

**来源**：`debug/review/runs/20261116-005153/summary.md`（23 findings：高 1 / 中 6 / 低 15 / info 1）。
本轮只修 `implementation-defect`；`needs-device` / `design-decision` / 历史兼容项不动，列在 §114.4。

### 114.1 P0

- **WebUI 运行互斥 TOCTOU**（W2-001）：新增 `_try_start_running()` 在 `_RUNNING_LOCK` 内原子检查+占位；
  `_run_daily_sel` / `_run` 先占位再起线程，job 全程 `try/finally` 释放，线程启动失败回滚。
- **依赖清单**（W5-001）：`requirements.txt` 增 `rapidocr_onnxruntime>=1.2.3,<2`；README 依赖说明改为显式列出。

### 114.2 P1

- **pollin 翻页输入**（W2-005）：`adb_text/adb_key` 接受 `eng`，使用 `eng.adb_path` / `eng.address`；`_jump_once` 传入当前引擎。
- **fail_cache 状态轮询**（W2-003）：`_fail_cache_stat` 结果缓存 10s；清理/归档 `force=True`，清理后失效重算。
- **日志缓冲无上限**（W2-002）：服务端 `_LOG_MAX_LINES=20000` 分片上限 + `_LOG_BASE` 全局游标；
  `/api/log` 兼容落后游标；前端 `logChunks` 与 DOM 同步 20000 上限。
- **本地写入路径**（W2-004）：`_tplt_submit` 的 `annotation_id` 只保留 `[A-Za-z0-9_-]`；
  `webui_app.save_file` 取 basename + 扩展名白名单。
- **OCR 单例初始化**（W2-007）：`get_engine` / `get_engine_region` 双检锁，避免并发建两份模型。

### 114.3 P2

- `claim_scroll` / `dump_text` 达 `max_rounds` 补 `report_failure`（W1-001）。
- `if_greater` 的 `min_score` 接通 `parse_count_at` 过滤（W1-003）。
- `run_flow` 改走 `run_steps`，顶层 `BranchAborted`/嵌套 list 语义与模块一致（W1-004）。
- 条件/等待步骤 `scene` 只在命中/到位后切换；`wait_scene` 不再把列表写进 `_scene`（W1-002）。
- `claim_online` / `claim_party` / `enable_pollin` 三处 `if_config` 补 `default:true`（W3-003）；
  手套说明 0.90→0.95（W3-002）。
- 工具：`check_project` 的 `PY_SOURCES` 加 `webui_app.py`；`review_batch` T2 加 `webui_app.py`/`main.py`；
  R3 识别 `template_threshold`；`REVIEW_RULES` T2 清单同步（W4-001/W4-002）。
- 文档：README/FLOWS/PROJECT_GUIDE 改 42 种并补 `buy_item`；README 修正 resource 入仓/知识库默认关闭；
  DEV_PROMPT/.gitignore 说明分区与已跟踪文件（W6-001/W6-002/W6-003）。

### 114.4 验证与未处理

- `tools/check_project.py`：**exit 0**，JSON 15/15、步骤类型 42 种/371 处/未知 0、语法 **10/10**。
- 离线桩测（仓外 `_coagent/.../analysis/test_fixes_20261116.py`）：运行位 CAS、日志上限、ADB 参数、
  fail_cache 缓存、R3 `template_threshold`、路径净化、场景命中、`min_score`、`run_flow` 全部 PASS。
- **未处理（需实机/样本）**：W1-005（`claim_scroll` 是否命中「已领取」）、W2-006（community_like 1280 绝对像素）、
  W3-001（`b1_switch_down=0.8` / `close_online_small=0.85` 正负样本）、W5-002（历史 `back()`/`click_rel` 死代码）。

### 118.3 仙豆任务补购买种子闭环（2026-11-17 05:09 实机）

- 用户补充：仙豆兑换花种未完成时，点任务行「兑换花种」→ 购买种子界面（默认白色铃兰种子，OCR 命中即无需搜索）
  → 每次买 1 个、共补 `3-n` 次 → 关购买界面回花仙乐园 → 点「获取骰子」→「每日任务」→ 3/3 → 领取 → 关奖励。
- 实现：`fairyland._handle_bean` 的 `n<3` 分支改为调用 `buy_seed.buy_seed_in_shop` 循环补购；
  `_return_to_daily` 处理“购买界面关闭后回主界面→获取骰子→每日任务”。
- 实机：任务起始 **2/3**（此前测试购买已计数），补买 1 个白色铃兰（已拥有 151→152）→ 关闭购买界面 →
  `获取骰子` → `每日任务` → 进度 **3/3** → 领取按钮 S=44.5 可点 → 领取 → 恭喜获得关闭 → 关闭花仙乐园回园。
- 0/3 时按 `need=3` 买 3 次；本次因已有 2/3 只买 1 次，属正确补差。
- 证据：`debug/fairyland_bean_full_20261117.log`、`debug/plant_buy_confirm_20261117_050910.png`。

## 2026-11-17 · 购买种子（独立功能，里程碑 119）

**用户要求**：购买种子暂不属于种植任务；以白色铃兰种子测试 1 次（免费）。

### 119.1 实现

- 新增 `buy_seed.py` 与步骤 `buy_seed`（参数 `seed` / `count`），不挂进 `flow_plant.json`。
- 流程：家园 → 左上「园艺店」→ 购买种子页 → 搜索全名（清空旧内容 + `adb input text`）→ 右侧详情名精确校验
  → 数量（默认 1；>1 以「最大」为锚点相对定位数量框）→ 购买 → 二次确认 → 精确「确定」→ 关「恭喜获得」→ 已拥有 +count。
- 二次确认坑：子串匹配「确定」会命中「确定要花费0仙豆」句，弹窗不关；改为**精确匹配 `确定/确认` 并取最右按钮**。

### 119.2 实机（2026-11-17 04:54）

- 白色铃兰种子 x1（免费）：搜索/详情校验通过；数量默认 1；二次确认实读
  `物品购买 / 确定要花费0仙豆 / 购买1个白色铃兰种子吗？ / 取消 / 确定`。
- 精确「确定」按钮 (776,470)；购买后 **已拥有 150→151**，出现「恭喜获得」并关闭。
- 首次运行因误点 (639,296) 的「确定要花费…」句导致弹窗未关；已修正选择器并用真实弹窗块做离线断言
  （`_pick_confirm_button` 返回「确定」[776,470]）。
- 步骤注册：`STEP_TYPES` 46 种，`buy_seed` 已通过 `_step_buy_seed` 分派；`check_project.py` 通过。
- 证据：`debug/shop_00_entry.png`、`debug/plant_buy_confirm_*.png`、`debug/buy_seed_test_20261117.log`。
- **未覆盖**：~~`count>1`、多次连续、切换种子、付费价格/余额~~ → 已于**里程碑 120** 实机覆盖。

## 2026-11-17 · 里程碑 120：P0-2/P0-3 收尾 + 一致性问题修复 + P2 小批（实机）

**范围**（用户指令：P0 做 2/3、P2 做、一致性问题修复）：购买种子收尾、种植名称库/关面板、
6 项一致性修复、性能小批、原生 UI 关窗停服、claim/daily 回归。

### 120.1 一致性问题（6 项）

1. `flow_claim.json` 花仙乐园 `_note` 阈值 30→**40**（实机采样 灰 7~11 / 模糊 37 / 可点 47~48）。
2. `README.md`：claim 行补 `claim_fairyland`；plant 行改「桃花系花种可选」；配置示例补 plant/claim 键；
   步骤表 `plant_flower`/`plant_harvest`/`buy_seed` 说明同步（`buy_seed` 参数 `seed/count/times`）。
3. `PROGRESS.md` §4 顶部加「权威台账指向 `_collab/.../B/C/D 类`」说明。
4. `tools/check_project.py`：新增 `COLLAB_LEDGER_DIRS={zcode-developing,zcode-handover}`，
   常驻台账不再计入「待合并」和缺 `files/REPORT.md` 告警（本轮输出：待合并 0 / 台账 2）。
5. `data/config.json` 补齐显式键：`plant_pollinate/plant_buy_seed/claim_fairyland/enable_water/enable_baobao_buy`。
6. 文档同步：`docs/FLOWS.md` §3.2（名称库/粉色实机）、§3.3（关面板）、§3.4（购买种子补测）更新。

### 120.2 P0-2 购买种子收尾

- 新增 `flows/flow_buy_seed.json`（独立手动流程，不挂 `daily.json`）；步骤参数 `seed/count/times`。
- `run_buy_seed` 支持 `times` 连续购买；每次重设数量并复核详情。
- **价格/余额**：读顶部余额与详情「消耗」，但**详情价常被金币图标多读一位**（6→69）；
  故预检只记录，真正闸门在二次确认：解析「确定要花费N仙豆」为权威价，余额不足则关闭弹窗、不点确定。
- **搜索框三态**：占位符 → 旧关键字（点框内文字）→ 全空（「购买工具」锚点相对定位）。
- **详情精确匹配**：搜索无结果时右侧保留旧种子，子串会误判；改为去空白/标点后**全等**，并新增
  `_select_seed` 在网格中显式点选目标种子。
- **已拥有**：只取「已拥有」同排右侧数字，避免误取下方「消耗」；读不到时如实返回 None。

### 120.3 P0-3 种植收尾

- `plant.SEED_LIBRARY`：白色桃花（cost=2）、粉色桃花/绿色桃花（cost=None，未标定不校验肥力）。
  `plant_flower_type` 支持「桃花/白色桃花/粉色桃花/绿色桃花」，搜索词取基础花名「桃花」。
- 数量角标全图读不到时，对名称块邻近区域 2x 精识（绿色角标仍 None，如实不选）。
- `run_plant_flower` / `run_plant_harvest` 改为 try/finally：结束（成功/失败）若面板仍开则关闭归位；
  `_close_plant_panel` 先检测面板特征，未打开时零动作。

### 120.4 P2 小批

- 性能：拆分缓存 LRU 400→**1000**（`_ocr.py` + `_findtext.py`）；`click_account_tail` 改
  `need_split=False`（该调用从不使用子块，原拆分纯浪费）。**整轮 OCR 统计度量待下次 daily 补**。
- 原生 UI：`FAA.WpfGui.exe` 默认模式 3s 起监听 8765；`CloseMainWindow()` 后 WPF 与后端进程均退出、
  8765 释放（约 20s 完成优雅停服）。

### 120.5 实机证据

- 购买种子（`debug/buy_seed_verify_20261117.log`、`buy_seed_multi_20261117_b.log`、`buy_seed_paid_b_20261117.log`）：
  白色铃兰 x1 `152→153`；x2×2 `153→155→157`；蓝色牵牛花 x1 两次各 `余额 -6`（权威价 6，详情误读 69）；
  不存在种子拒绝购买；空/旧搜索框与切换种子均通过。
- 粉色桃花（`debug/plant_pink_verify_20261117.log`）：搜索 白459/粉448/绿None → 精确选粉 → 1/60 →
  详情「粉色桃花花种 1/60」→ `可种 60→59、肥力 354→352、已选 0` → 面板关闭；流程完成无失败。
- 领取奖励回归（`debug/claim_regression_20261117.log`）：时间礼盒 50 领取、30/10 置灰跳过；花灵派对 6/6；
  奇妙花宝每日领取、周/月已领；花仙乐园在线置灰跳过、兑换/浇水/仙豆已完成项正确跳过；关闭回园。
- 每日任务回归（`debug/daily_regression_20261117.log`）：手账 8 轮到顶、两段各领 1 个；热卖套装翻页→前往→关闭；
  社区点赞 2 次、退出并归位；全流程无失败登记。
- 离线桩测（`_coagent/FAA_basis-trae/analysis/test_p0_20261117.py`）：**21/21 PASS**。
- 闸门：`check_project.py` exit 0（JSON 16/16、步骤 46 种/385 处/未知 0、语法 42/42）。

### 120.6 仍未覆盖

- 付费种子 `count>1`（本轮付费只测 x1）；蓝色牵牛花「已拥有」不显示，库存复核走余额兜底。
- 绿色桃花角标仍读不到（保持 strict，不选中）；更多花名入库。
- 真实收花奖励弹窗、浇水 5/5、12-01 月礼包（C61）、花宝 0 库存购买（C62，本轮主动关闭）。
- 整轮 daily 的 `[OCR统计]` 性能对照（拆分缓存 1000 的收益）。

## 2026-11-17 · 里程碑 121：P0 重构（UI 原语抽离 + 详情单次 OCR + 常量收敛 + config 键门禁）

**范围**：用户指定开发上一轮梳理的 P0 全部 4 项；目标是把近期三个业务模块的重复原语与
校验缺口清掉，行为保持等价。

### 121.1 P0-1 共享 UI 原语 `ui_ops.py`

- 新增 `ui_ops.py`：`save_shot` / `texts` / `fine_blocks` / `click_text_fine` /
  `clear_focused` / `focus_input` / `input_text_ime`。
- `plant.py` 删除本地定义，改为 `from ui_ops import ... as _save_shot/_texts/_fine_blocks/_click_text_fine`
  （内部调用零改动）；`buy_seed.py` / `fairyland.py` 不再 `from plant import` 私有函数，
  依赖链从 `fairyland -> buy_seed -> plant -> ocr_engine` 变为
  `fairyland -> buy_seed -> ui_ops` / `plant -> ui_ops`。
- 日志前缀统一：截图 `[截图]`、精识/输入 `[UI]`；截图文件名仍保持 `plant_*` 前缀，
  既有 `debug/plant_*.png` 证据路径不变。精识的 OCR 统计来源标签由 `plant_fine`
  改为 `ui_fine`（仅统计归属变化，不改变识别结果）。

### 121.2 P0-2 购买种子详情单次 OCR

- 新增 `_read_detail(eng)`：一次 OCR 返回 `{blocks, texts, owned, cost}`。
- `_verify_detail_name` / `_read_owned` / `_read_detail_cost` / `_select_seed` / `_precheck_affordable`
  支持传入 detail 复用；每次购买由「标题 1 次 + 已拥有 1 次 + 消耗 1 次」降为
  「标题/选中 1 次 + 数量后 1 次」，少 1~2 次区域 OCR。

### 121.3 P0-3 常量收敛

- `IME_OK_REGION`、`REWARD_REGION_WIDE` 统一到 `ui_ops.py`（plant 仍保留自己的
  收获奖励小区域，语义不同不混用）。
- 拆分/精识缓存上限统一为 `ocr_engine/_constants.py: SPLIT_CACHE_MAX = 1000`，
  `_ocr.py` / `_findtext.py` 不再各写一个 1000。

### 121.4 P0-4 config 键门禁 + 闸门补漏

- `check_project.py` 新增 `check_flow_config_keys`：遍历 flow 的 `if_config.key`，
  与 `config.example.json`（缺键=FAIL）、WebUI ⚙ 面板、WPF `SetConfigKeys`（缺控件=WARN）对账。
- `PY_SOURCES` 补 `plant.py` / `buy_seed.py` / `fairyland.py` / `ui_ops.py`
  —— 此前这四个业务文件不在语法闸门内（语法数 42→46）。
- `tools/review_batch.py` T2 标记与 `docs/REVIEW_RULES.md` 增加 `ui_ops.py`。

### 121.5 验证

- `check_project.py` exit 0：JSON 16/16、步骤 46 种/385 处/未知 0、语法 **46/46**；
  config 键：flow 18 键全部存在于 example（面板 20 / WPF 28），零缺口。
- 离线桩测 `test_p0_20261117.py`：**21/21 PASS**。
- 实机冒烟（`debug/p0_refactor_buy_20261117.log`）：购买白色铃兰 x1，
  `[UI] adb input text` + 精识「确定」正常；详情单次 OCR 命中；`已拥有 157→158`；
  二次确认花费 0、奖励弹窗关闭。日志前缀已变为 `[UI]`/`[截图]`，截图文件名不变。

## 2026-11-17 · 里程碑 122：P1-5/6/7（导航/奖励弹窗收敛 + 长函数拆分）

**范围**：用户指定开发 P1 的 5-7；**P1-8 不做**（用户明确：调试截图保存不应嵌进工作逻辑，
调试可依赖工作逻辑、工作逻辑不能依赖调试，且性能收益有限）。

### 122.1 P1-5 花园归位统一 `navigation.py`

- 新增 `navigation.py: ensure_any_garden(eng)`：右下角有「离开」即在家园，否则点「家园」等 8s。
- `buy_seed._ensure_garden` / `fairyland._ensure_garden` 改成薄封装（保留各自失败日志前缀）。
- plant 的「必须自己家园」三态语义不同，仍在 `flow_plant.json` 阶段0，不混用。

### 122.2 P1-6 奖励弹窗关闭统一

- `ui_ops.close_reward_popup(eng, keywords, region_rel, tag, confirm, fallback_close, fine_fallback)`：
  - 收获奖励：`("确定","点击任意处关闭")` + `fine_fallback=True`（保留旧精识兜底）
  - 花仙乐园：`("恭喜获得","点击任意处关闭")` + `confirm=True`（点后复检）
  - 购买种子：`("恭喜获得","点击任意处关闭","确定")`
- 三个模块的重复循环/回退 `close_dialog` 收敛到该原语；按模块保留不同关键词与复检强度。

### 122.3 P1-7 长函数拆分

- `plant.py`：
  - 新增 `PlantTarget` dataclass（seed/detail/search_kw/cost），`_resolve_seed` 返回该对象。
  - `_run_plant_flower`（原 134 行）拆为：
    `_open_plant_panel`（进面板）/ `_search_target`（阶段1）/ `_plant_target`（阶段2编排）/
    `_choose_quantity`（选种+数量）/ `_random_plant_and_confirm`（随机+详情）。
- `buy_seed.py`：
  - `_buy`（原 89 行）拆为：`_confirm_purchase`（购买+二次确认+点确定）/
    `_wait_and_close_reward`（奖励弹窗）/ `_verify_purchase`（库存+余额复核）/
    `_buy`（8 行编排）。
- 所有阶段函数保留原日志、原 `_save_shot` 证据点与返回语义；拆分只做结构，不改判据。

### 122.4 验证

- `check_project.py` exit 0：JSON 16/16、步骤 46 种/385 处/未知 0、语法 **47/47**；
  config 键 18 个 flow 键全部在 example/面板/WPF 中。
- 离线桩测：**21/21 PASS**（`_resolve_seed` 断言已改为 `PlantTarget` 属性）。
- 实机购买（`debug/p1_refactor_buy_20261117.log`）：白色铃兰 x1，`已拥有 158→159`；
  导航/输入/奖励关闭/拆分后的 `_buy` 全链正常。
- 实机种植（`debug/p1_refactor_plant_20261117.log`）：白色桃花 x1，阶段1 `白459/粉447/绿None`，
  精确选白 → 1/59 → 详情核对 → `可种 59→58、肥力 352→350、已选 0` → 面板关闭；
  拆分后的阶段函数与 `PlantTarget` 全链正常。

## 2026-11-19 · 里程碑 137：服务不可达时「重启后端」不可用修复

**现象**：原生 UI 仍在运行，但后端 8765 不可达时，设置页「重启后端」按钮被禁用，
状态栏只显示「服务不可达, 重试中…」，无法恢复服务。

**根因**：
- `SettingsViewModel.CanRestartBackend` 要求 `OwnsService && IsServiceConnected` ——
  服务断开后 `IsServiceConnected=false`，按钮反而被禁用，恰好失去恢复入口。
- `StatusLoopAsync` 只重试 HTTP `/api/status`；不会重启托管服务。
- 普通恢复路径只能等外部服务回来；托管服务进程退出/卡死后无入口。

**修复**：
- `CanRestartBackend => OwnsService && !_restarting`：服务不可达时仍可点；
  仅在重启执行期间禁用防连点。
- 状态栏文案区分托管/外部：托管服务提示「可在设置 → 重启后端恢复」；
  外部服务提示「等待外部服务恢复」。
- `RestartBackendAsync` 加 `_restarting` 守卫；`FaaProcessHost.RestartAsync`
  对已退出/卡死进程走 StopAsync 兜底后同端口重新探测自启。

**验证**：
- WPF 构建 0 警告 0 错误；单元测试 **65/65**；`native/dist` 已更新。
- 实机：停掉 8765 → 状态轮询连续失败 → 「重启后端」按钮 `enabled=True` →
  UI Automation 触发 → `health2=faa`（新 service pid），trace
  `settings.restart-backend: success=True`；随后通过资源管理器启动的新 UI
  （PID 32996）与服务（pid 2200）保持运行。
- 说明：这是**手动恢复**，未加自动重启（避免崩溃循环）；外部服务仍只能等待其恢复。

## 2026-11-19 · 里程碑 136：等级提升全屏弹窗卡死修复 + 诊断工具升级

**日志分析**（`faa_log_20261119_181737.txt`，17:24:20–17:56:01）：
- 编排 `ok=4 skip=0 fail=2`；claim 4 项、daily 8 项软失败。
- 17:52:25 起画面仅 4 块 OCR：`等级提升(642,159)` / `147→148` / `已全部解锁` /
  `点击任意处关闭(640,676)`；`reward_dialog` 无「恭喜获得」标题，点页脚 (640,676)
  两次仍不关（页脚穿透）；`close_dialog` 无候选；`ensure_home` 未识别场景 →
  连续 2 次退出无变化 → 放弃；daily 重复 4 轮直至编排结束。

### 136.1 修复

- `ocr_engine/engine/_reward.py`：新增 `REWARD_LEVELUP_KW="等级提升"`，标题优先序；
  升级弹窗改为点标题 `(642,159)`（弹窗内部），不再点页脚。
- `ocr_engine/engine/_closebtn.py`：`close_dialog` 无常规关闭按钮时，检测
  「点击任意处关闭」覆盖层并交给 `reward_dialog` 关闭。
- `pollin/navigation.py`：`_ensure_home_walk` 每轮先检测奖励/升级弹窗，关闭后重判场景。
- `flows/flow_startup.json`：签到奖励 keywords 增补「等级提升」。
- 新增 `tests/test_upgrade_overlay.py`：标题优先、close_dialog 回退、无覆盖层不误点。

### 136.2 诊断工具升级（不新增旁路脚本）

- `_dev/dev_tools/analysis/log_triage.py`：
  - 新增「全屏升级/解锁覆盖层」异常签名（本次日志 30 次，claim/daily，L1504 起）；
  - `make_sig` 对覆盖层优先归类，避免被 `[OCR未命中]` 的「实读到」截断吞掉；
  - 速览末尾新增根因提示：后续 close_dialog/ensure_home/navigate 的 MISS 多为此连锁。
- `_dev/dev_tools/explore/overlay_probe.py`：实机覆盖层探针/关闭工具
  （默认只读；`--close` 点击复检；`--image` 离线帧；`--json`）。
- `debug/upgrade_popup_live.py` 改为薄入口，委托 `overlay_probe.py`，不再复制引擎逻辑。

### 136.3 验证

- 离线：**80/80** 测试；闸门 **100/100**。
- 实机：`has_reward True` → `point (642,159)` → 一次点击 → `已关闭`，`still False`
  （`debug/upgrade_popup_live.log`）。
- 工具：`log_triage` 复跑输出 `30次 全屏升级/解锁覆盖层 [claim, daily]` + 根因提示；
  `overlay_probe.py --image` 在卡死截图上输出 `has_reward=true`、`point=[643,159]`。

## 2026-11-19 · 里程碑 135：原生「关于」页改为真实项目地址

- 项目文档 → `https://github.com/zjz1/FlowerAutoAssistant/tree/main/docs`
  （流程手册 / 架构路线 / API 契约目录）。
- GitHub 仓库 → `https://github.com/zjz1/FlowerAutoAssistant`。
- 移除「关于」页及导航入口的「占位链接」tooltip / 提示文案，改为真实地址说明。
- 验证：WPF 构建 0 警告 0 错误；单元测试 65/65；`native/dist` 重新发布。

## 2026-11-19 · 里程碑 134：最小化到托盘改为可开关（默认关闭）

**需求**：将「最小化自动收进托盘」做成可开关功能，默认关闭；设置界面可手动开关，
位置放在「关闭时弹窗确认」下面。

### 134.1 改动

- 设置页「界面」卡片新增「最小化时自动收进托盘」复选框（位于「关闭窗口时弹出确认」
  下方），默认关闭。
- 后端 `minimize_to_tray`（bool，默认 false）入 `config/schema.py`、`config.example.json`、
  `/api/status` 回显与 `set_config` 白名单。
- WPF：`FaaProxy.SetConfigKeys` / `StatusSnapshot` / `AppSession` / `MainViewModel` /
  `SettingsViewModel` 全链回显与保存；`MainWindow.OnStateChanged` 仅在
  `MinimizeToTray && TrayIcon.IsAvailable` 时 `Hide()`，否则最小化保留在任务栏。
- `SettingsViewModel` 切换时立即更新 `Session` 并走 `set_config`，状态轮询回显不反写。

### 134.2 验证

- Python：**77/77** 测试；闸门 **99/99**（`白名单死键(无面板控件, 仅提示)` 含
  `finish_action, minimize_to_tray` —— 后者是 WPF 专属设置，WebUI 无面板属预期）。
- WPF：构建 **0 警告 0 错误**；单元测试 **65/65**；`native/dist` 重新发布。
- UI 自动化（dist 实机）：
  - 默认 false：最小化后 `IsWindowVisible=true`，trace `keep in taskbar`；
  - `set_config minimize_to_tray=true` 后：最小化 `IsWindowVisible=false`，
    trace `hidden to tray`；
  - 二次启动：`signaled activate event` → `restore requested`，窗口恢复可见；
  - 重置 false：最小化回到任务栏；退出后 8765 端口释放。

## 2026-11-19 · 里程碑 133：修复原生窗口最小化后失踪/无法恢复

**现象**：`start_faa_native.bat` 启动 WPF 原生窗口后点击「最小化」，窗口消失，
任务栏与托盘均无图标，进程仍在运行；再次启动 bat 也无法把窗口找回。

### 133.1 根因（两层）

1. `TrayIconService` 用代码创建 `TaskbarIcon`（不在可视树），只设
   `Visibility=Visible`，没有 `ForceCreate()` —— `Loaded` 不触发，图标可能从未
   真正注册。`MainWindow.OnStateChanged` 无条件 `Hide()`，于是任务栏按钮消失且
   托盘无图标。
2. 单实例激活只靠 Win32 `ShowWindow(SW_RESTORE)`；WPF `Hide()` 后 `Visibility`
   仍为 `Hidden`，`ShowWindow` 不会恢复 WPF 窗口；`Process.MainWindowHandle`
   对隐藏窗口为 0，兜底也失效。

### 133.2 修复

- `TrayIconService`：构造后调用 `ForceCreate(true)`，`IsAvailable = IsCreated`；落 trace。
- `MainWindow`：仅当 `IsAvailable=true` 才 `Hide()`，否则保持最小化在任务栏
  （可恢复兜底）；新增 `RestoreFromTray()`（Show + Normal + Activate + trace）。
- `App`：命名事件 `Local\FAA.WpfGui.Activate` —— 首实例后台监听并
  `RestoreFromTray`，第二实例优先 `Set` 事件（失败再回退 Win32）；
  退出时唤醒/释放监听。

### 133.3 验证

- 构建：**0 警告 0 错误**；单元测试 **65/65**；`native/dist` 重新发布成功。
- UI 自动化（dist 实机）：
  - trace `tray: ForceCreate -> IsCreated=True`（托盘图标已注册）；
  - 最小化后 `IsWindowVisible=false` + `tray: minimized -> hidden to tray`；
  - 二次启动：`single-instance: signaled activate event` →
    `tray: restore requested`，`IsWindowVisible=true`（窗口成功找回）。
  - 结束后进程退出，8765 服务由父进程看护停止（port free）。
- 说明：Windows 11 可能把新托盘图标放进「^ 隐藏图标」溢出区；即使找不到图标，
  再次运行 `start_faa_native.bat` 也会恢复窗口（已验证）。

## 2026-11-18 · 里程碑 132：采粉 5s 超时假 fail 修复

**背景**：2026-11-18 实机日志（`stage5_social_regression`）第 1 页槽位 4：
点采粉后 `[等待] 点采粉后画面变化 超时 5s` → `结果=fail`；紧接着
`open_friend_list` 发现「没有花粉」提示框并点「确定」。说明点击已生效，
只是小/半透明弹窗的帧差可能 <0.02，或弹窗晚于 5s 窗口出现，导致 empty 被误记 fail。

### 132.1 改动

- `pollin/collect.py` 新增 `_no_pollen_after_timeout`：5s 无显著帧差时先复核
  「没有花粉」提示框；在屏则关闭并按 **empty** 处理，否则仍按 fail。
- 超时分支与正常 empty 分支共用收菜单 / 奖励弹窗 / escape 兜底。
- 新增 `tests/test_pollin_fake_fail.py`：弹窗在屏→empty、无弹窗→fail 零点击、
  `collect_one` 超时+弹窗→empty 的集成用例。

### 132.2 验证

- 离线：**76/76 PASS**；闸门 **99/99**。
- 实机复核（2026-11-18，`debug/fakefail_regression_20261118_real.log`）：
  第 1 页补救标记 `(987,473)` 精确触发新分支：
  `[采集] 5s 无显著帧差, 但「没有花粉」提示框在屏 -> 按 empty 处理`
  → `结果=empty`（修复前同类场景记 fail）；本轮密友 1 / 好友 12 / 空花粉 2，
  `回自己家园 -> True`，无类别中止 / Traceback。另 1 个 `结果=fail` 是第 3 页
  进园点击连续 3 次被吞（C49 提前失败），与本修复无关。

## 2026-11-18 · 里程碑 131：WPF 编译/自测补验 + fail_cache_info 缓存污染修复

### 131.1 WPF 编译与自测

- dotnet SDK **8.0.427**（用户级安装 `%LOCALAPPDATA%\Microsoft\dotnet`，未进 PATH）。
- `dotnet build native/FAA.WpfGui/FAA.WpfGui.sln -c Release`：**0 警告 0 错误**。
- `dotnet publish ... -r win-x64 --self-contained true -p:PublishSingleFile=true`：成功，
  `native/dist/FAA.WpfGui.exe` **154,360,900 字节（约 147 MB）**；发布产物
  `--probe-test`（8794=faa / 8793=free）**SELFTEST PASS**。
- `dotnet test native/FAA.WpfGui.Tests`：**65/65 PASS**。
- `run_selftest.ps1 --probe-test`：8794=`faa`（`/api/health service=faa`）、
  8793=`free` → **SELFTEST PASS**。
- `run_selftest.ps1 --host-selftest 8793`：venv-check / probe before / spawn(1.1s) /
  probe after spawn(faa) / graceful shutdown / probe after stop(free) → **全 PASS**。
- `run_selftest.ps1 --api-selftest get-only`：首轮 27/28（见 131.2），修复后 **28/28 PASS**。
- `run_selftest.ps1 -RunUnitTests` 路径修正（测试工程与 `FAA.WpfGui` 同级）；
  `.ps1` 改为 **UTF-8 BOM + LF** —— PowerShell 5.1 对无 BOM 的 UTF-8 脚本按 ANSI 解码，
  中文注释会导致解析异常（实测丢变量赋值，报 `Test-Path` 空路径）。

### 131.2 fail_cache_info 缓存污染修复

- 根因：`/api/fail_cache_info` 里 `st = _fail_cache_stat(); st["files"] = sorted(...)`
  原地改写 stat 缓存；之后 `/api/status` 的 `cst["files"] <= arc["files"]` 变成
  `list <= set` → `TypeError`；`/api/tplt_init` 未连接分支调用 `_status()` → 500。
- 修复：`st = dict(_fail_cache_stat())` 复制后再排序，缓存保持 set 语义。
- 回归：`tests/test_http_handler.py` 新增
  `test_fail_cache_info_does_not_mutate_stat_cache`（临时 fail_cache 目录 + 缓存类型断言）。
- 验证：**73/73** 离线测试、闸门 **98/98**、WPF API 自测 **28/28 PASS**。

## 2026-11-18 · 里程碑 130：修复「快捷操作」收菜单区域

**背景**：2026-11-17 23:25 实机日志暴露：`[采集] 收「快捷操作」菜单` 使用的是
`BOTTOM_BAR_REGION`（社交区 x0.28~0.55），而「快捷操作」实测中心 x≈0.69，
区域外导致该步永不命中（日志自带 `⚠ 区域外含同字块(疑似区域坐标不对)`）。
该问题为分包前既有缺陷，与 Stage 5 无关。

### 130.1 改动

- `pollin/constants.py` 新增 `QUICK_ACTION_REGION = [0.55, 0.86, 0.78, 1.0]`：
  完整覆盖按钮文本、排除「社交」区；右侧合并块「快捷操作种植箱」由 `exact=True` 拒绝。
- `pollin/collect.py` 抽出 `close_quick_action_menu`：使用新区域；未命中 / 点击后
  仍在屏均如实打印，交后续奖励弹窗与「社交」点击兜底，不盲点。
- 新增 `tests/test_pollin_quick_action.py`：区域命中并点击 / 菜单未开零点击 /
  几何断言（按钮中心在带内、且在社交区右侧）。
- `tests/test_pollin_symbols.py` 公共符号清单加入 `close_quick_action_menu`。

### 130.2 验证

- 离线：**72/72 PASS**；闸门 `check_project.py --with-tests` exit 0，语法 **98/98**。
- 实机（`debug/stage5_quickaction_regression_20261118.log`）：
  `[采集] 收「快捷操作」菜单 (886,685)` 命中（旧区域永不命中），
  「区域外含同字块」警告消失；点击后 1.5s 菜单仍在屏（输入延迟/菜单不响应），
  按设计如实返回 False 并交后续弹窗/社交点击兜底；本轮采到 1 次、`_home_ok=True`，
  流程无阻塞。结论：区域 bug 已修复；收菜单点击本身可能被吞，不重试点击（防重新点开）。

### 130.3 客户端生命周期验证（Stage 4 收尾）

- pywebview 壳（8766）冒烟：启动后 `/api/health` 返回 `service=faa`；
  服务日志出现 `[webui] 已登记父进程看护 (pid=66216)`；强杀壳进程后 5s 内
  服务退出、端口释放，无孤儿监听（无 `webui.py --port 8766` 残留）。
- WPF：2026-11-18 已补验（dotnet 8.0.427 用户级安装、不在 PATH；用全路径构建），
  编译/单元测试/自测见里程碑 131。此前“预构建 exe 早于源码改动”的记录保留作历史参考。
- pywebview 定位：冻结保留为轻量备用/开发壳；主推 WPF；不再为 pywebview 增加新功能。

## 2026-11-17 · 里程碑 129：Stage 5 `pollin.py` 分包

**范围**：按 `docs/ARCHITECTURE_ROADMAP.md` Stage 5，把 1500 行的 `pollin.py`
按职责拆为 `pollin/` 包；`pollin.py` 保留兼容 shim，`python pollin.py state|all` 仍可用。

### 129.1 包结构与依赖

- `pollin/constants.py`：全部模板名/阈值/相对区域/行结构/滑动参数（含标定注释）。
- `pollin/primitives.py`：`has` / `has_social` / `wait_until` / `frame_diff` /
  `wait_screen_change` / `wait_stable` / `click_btn_fine` / `save_escape_evidence` / `adb_*`。
- `pollin/popups.py`：`no_pollen_popup` / `dismiss_no_pollen_popup` /
  `dismiss_reward_popup` / `escape_overlay`。
- `pollin/navigation.py`：场景判据 / `wait_enter_garden` / `click_top_right_close` /
  `ensure_home` 归位链 / `leave_garden` / `leave_friend_list`。
- `pollin/list_panel.py`：`open_friend_list` / `switch_tab` / 翻页 /
  `scan_marks` / `slot_of` / `_rescan_skip_failed`。
- `pollin/collect.py`：`collect_one`。
- `pollin/runner.py`：`run_category` / `run_friend_pollin` / `main`。
- 依赖单向：constants → primitives → popups → navigation → list_panel → collect → runner；无循环。
- `pollin/__init__.py` facade 再导出全部旧公开符号；根 `pollin.py` 13 行 shim。
- 失败存证/诊断路径从 `__file__` 改为仓库根 `BASE/debug`（拆包后 `__file__` 层级变化）。

### 129.2 验证

- 离线测试：**68/68 PASS**（`test_pollin_symbols.py` 改为 facade 契约：
  公共符号/常量/瘦 shim/子模块存在性）。
- 闸门：`check_project.py --with-tests` exit 0；语法 **97/97**；
  步骤类型 46 种、385 处 0 未知。
- 导入面：`import pollin` / `from pollin import ensure_home` 正常；
  `run_friend_pollin` 的 `EnginePort` 标注保留；
  `pollin.run_friend_pollin.__module__ == "pollin.runner"`。
- 实机回归（2026-11-18 02:11–02:33，`debug/stage5_social_regression_20261118.log`）：
  `[好友采粉] 闭环结束 {'密友': 0, '好友': 9}`、`回自己家园 -> True`、
  `_home_ok=True`；无类别中止/Traceback；`friendlist_exit 0.951`；
  底行补救 3 次（第 2/3/6 页）；2 个槽位级 fail（采粉画面 5s 无变化、
  进园点击连续被吞），均为已知输入延迟/时序问题，未阻塞类别。
  结构与 2026-11-17 23:25 基线一致（采集次数差异来自好友花粉状态）。

## 2026-11-17 · 里程碑 128：Stage 4 客户端与服务生命周期统一

**范围**：按 `docs/ARCHITECTURE_ROADMAP.md` Stage 4，把“一个后台服务进程 + 多客户端”
落地；壳只连接，不持有引擎。

### 128.1 服务生命周期单源

- 新增 `app/lifecycle_service.py`（只依赖标准库，不 import 引擎 / `http.server`）：
  `probe`（faa/other/free，health 优先、status 回退）、`health`、`wait_ready`、
  `spawn`（`webui.py --port N --parent-pid P`，stderr 尾行留诊断）、
  `ServiceProcess.stop`（POST `/api/shutdown` → 等待 → `taskkill /T /F` 兜底）、
  `wait_stopped`、`ensure_service`（并发拉起竞态收口）、`watch_parent`。
- 端口绑定即单实例锁；并发拉起时落败方重探后按“复用已有实例”返回，不产生双服务。

### 128.2 服务端 health/ready

- 新增 `transport/http/meta.py`：`GET /api/health`、`GET /api/ready`；
  两者只用 `peek_engine()`，探测绝不创建引擎。
- `health` 字段：`service="faa"`、`pid`、`port`、`uptime_s`、`running`、`engine_loaded`。
- `transport/http/server.py`：新增 `--parent-pid`；绑定失败退出码 2；
  正常退出补 `server_close()`。

### 128.3 壳改为独立进程

- `webui_app.py` 不再 `import webui` / 不建 `OCREngine`：
  `ensure_service` 拉起后台进程并等 health 就绪；关窗只停自己拉起的服务；
  复用已有实例时不动它；启动失败展示子进程 stderr 尾行。
- WPF `ProbeService` 改为 health 握手（status 回退）；`FaaProcessHost` spawn 加
  `--parent-pid`。

### 128.4 验证

- 离线测试：**65/65 PASS**（新增 `test_lifecycle_service.py` 9 项、health/ready 契约 2 项）。
- 闸门：`check_project.py --with-tests` exit 0；语法 **89/89**；WPF 键 28 一致。
- 生命周期冒烟：
  - 拉起 8767 → health/ready 正常 → shutdown → 端口释放；
  - 并发 8769：A 拉起、B 复用（`("faa", None)`），无双服务；
  - 父进程退出 8768 → 3s 内服务自动停、端口释放（父进程看护生效）；
  - `webui.py --help` / `webui_app.py --help` 正常。

## 2026-11-17 · 里程碑 127：Stage 3 第二阶段（引擎分层 + Handler 路由 mixin）

**范围**：按用户要求，先拆 `OCREngine` Mixin，再把 Handler 拆为路由 mixin、
`webui.py` 收薄为兼容入口；API 路径/字段不变。

### 127.1 OCREngine 职责分层

- 新增 `ocr_engine/engine/_layers.py`，把原 19 个 Mixin 收敛为 5 层：
  - `DeviceLayer`：Registry/Config/ClickLog/Device；
  - `OcrLayer`：Ocr/Collect；
  - `LocatorLayer`：CloseButton/Reward/FindText/Judge/Template；
  - `ActionLayer`：Guard；
  - `FlowLayer`：FlowExec/StepHandlers/Buy/BuySeed/Plant/Fairyland/Orchestrate。
- `OCREngine` 基类由 19 个降为 5 个；`__init__` 与公有方法面不变。
- 已核对 19 个 Mixin 无方法重名、无 `super()` 协作调用，分层不改变 MRO 可见方法。

### 127.2 Handler 路由 mixin

- 新增 `transport/http/`：
  - `base.py`（send/read/query/SSE/do_GET/do_POST/log_message）；
  - `router.py`（`_route` 路由表）；
  - `pages.py` / `template.py` / `device.py` / `status.py` / `run.py` / `log.py`；
  - `handler.py`（组合 Handler）；`server.py`（启动入口）；`common.py`（共享依赖面）。
- `webui.py` 880 → **31 行**兼容入口：导出 `Handler`/`main`/`_POST_ROUTES`/
  `_CONFIG_KEYS`/`_MODULE_SETTINGS`/`_LOG_MAX_LINES`，保留 `set_server` 与
  `_SERVER` 只读兼容；`webui_app.py` 改为 `webui.set_server(srv)`。
- `check_project.py` 契约解析源改为 `transport/http/router.py`（`_route`）与
  `transport/http/common.py`（`_POST_ROUTES`），`transport/**` 纳入语法闸门。

### 127.3 验证

- 离线测试：**54/54 PASS**（新增 `test_engine_layers.py` 3 项、
  `test_http_handler.py` 3 项）。
- 闸门：`check_project.py --with-tests` exit 0；语法 **86/86**；
  webui 契约 27⊆28、POST 15↔15、WPF 28 键一致；config schema 通过。
- HTTP 冒烟（8766）：`/`、`/tpltool` 200；`/api/status`/`flows`/`daily`/`log`/
  `set_config`/`stop` 正常；`screen`/`tplt_init` 503；`tplt_load` 路径穿越 400；
  `tplt_submit` 缺尺寸 400；`/api/stream` 正常推送 `event: log`。
- 未跑实机：本阶段为结构性迁移，HTTP 冒烟已覆盖适配器；引擎分层无逻辑变更。

## 2026-11-17 · 里程碑 126：Stage 3 第一阶段 EnginePort 端口化

**范围**：按 `docs/ARCHITECTURE_ROADMAP.md` Stage 3，定义核心端口并让业务模块
依赖 Protocol 而非具体 `OCREngine`；运行时行为不变。

### 126.1 `core/ports.py`

- `UiPort`：screenshot / ocr_blocks / ocr_direct / locate / locate_fine /
  click_abs / click_text / close_dialog；
- `TemplatePort`：locate_template / locate_template_all / click_template；
- `JudgePort`：judge_scene / set_scene / parse_count_at / parse_fraction_at /
  pink_ratio_at / has_reward_popup / reward_dialog / get_ocr_stat；
- `DevicePort`：connect / swipe_rel / click_rel / screen_w/h / adb_path / address；
- `ConfigPort`：config / update_config；
- `FlowPort`：run_flow / run_daily；
- `EnginePort`：以上能力的组合，`runtime_checkable`。

### 126.2 业务模块标注

- plant/buy_seed/fairyland/pollin/community_like 的 `eng` 参数统一标注
  `EnginePort`（共 129 处）；
- ui_ops/navigation 标注 `UiPort`（8 处）；
- 仅类型标注，不改任何调用、判据或日志；`from __future__ import annotations`
  保证运行时零开销。

### 126.3 验证

- 离线测试：**48/48 PASS**（新增 `test_engine_port.py`：
  FullFake 结构化匹配 / 半实现不匹配 / 业务入口标注 / UI 原语标注 /
  OCREngine 端口方法完整性）。
- 闸门：`check_project.py --with-tests` exit 0；语法 **70/70**；
  webui 契约、config schema、WPF 对账均保持通过。
- 未跑实机：本阶段无运行时逻辑变更；后续拆 OCREngine Mixin 时再做帧集回归与实机冒烟。

## 2026-11-17 · 里程碑 125：Stage 2 配置 schema 单源

**范围**：按 `docs/ARCHITECTURE_ROADMAP.md` Stage 2，把配置键从
`app/config_service.py` 抽到 `config/schema.py`，让示例配置、flow `if_config`、
WebUI ⚙、WPF `SetConfigKeys` 全部对照同一份 schema。

### 125.1 `config/schema.py` 唯一事实源

- 原 `_CONFIG_KEYS`/`_MODULE_SETTINGS`/日志键序/日志后缀原样迁入；
- 新增 `FILE_ONLY_KEYS`：`baobao_buy_floor/baobao_buy_max/guard_reuse/region_ocr`
  （只存在 config.json/example，不进 set_config 白名单）；
- 新增 `DEFAULTS`、`EXAMPLE_ORDER`、`example_config()`、`validate_example()`；
- 统计：32 个配置键（28 可 set + 4 文件级）、31 个示例键、20 个 ⚙ meta 键。
- 提供 `python -m config.schema --check` / `--print`。

### 125.2 config_service 只保留应用逻辑

- `app/config_service.py` 235 → **109 行**：只保留 `set_mode`、
  `_apply_config_key`、日志文案、回显；数据全部从 schema import。
- `webui.py` 的 `_CONFIG_KEYS`/`_MODULE_SETTINGS` 兼容别名保持不变。

### 125.3 闸门与示例

- `check_project.py` 优先 import `config.schema`：
  - webui 白名单 28 / ⚙meta 20 均由 schema 提供；
  - `config.example.json` 做键集/类型/默认值校验（缺键、多余键、默认漂移均 FAIL）；
  - flow `if_config` 键必须存在于 `ALL_KEYS`；
  - WPF `SetConfigKeys` 继续与 28 个可 set 键对账。
- `data/config.example.json` 补 `ocr_execution_provider` / `use_angle_cls` 两键
  （31 个示例键），与 schema 完全一致。

### 125.4 验证

- `python -m config.schema --check`：✓ 一致。
- 离线测试：**43/43 PASS**（新增 `test_config_schema.py` 5 项）。
- 闸门：`check_project.py --with-tests` exit 0；语法 **67/67**；
  webui 契约 27⊆28（schema）、POST 15↔15、WPF 28 键一致；example 31 / flow 18。
- HTTP 冒烟（8766）：`/api/status`、`/api/daily` 7 模块、`/api/set_config` 正常。

## 2026-11-17 · 里程碑 124：Stage 1 服务层提取

**范围**：按 `docs/ARCHITECTURE_ROADMAP.md` 的 Stage 1，把 `webui.py` 的模块级
状态/逻辑迁到 `app/` 应用服务层，HTTP 适配器只保留路由与序列化；API 路径/字段不变。

### 124.1 新增 app/ 服务层

- `engine_service.py`：`ENGINE` 单例、`get_engine/peek_engine/configure_engine`、
  `is_connected`、`img_to_jpeg_b64`、`ocr_boxes`。
- `log_service.py`：日志环形缓冲、磁盘备份、增量游标、`TeeOut`、`HTTP_LOG_FILE`。
- `failcache_service.py`：缓存统计、清理、归档、提示状态。
- `config_service.py`：`_CONFIG_KEYS`/`_MODULE_SETTINGS`、校验应用、日志文案、回显、
  `set_mode`。
- `status_service.py`：`/api/status` 聚合与 `ui_build`。
- `run_service.py`：运行互斥门、后台线程、stdout/stderr 换轨、单流程/每日编排启动。

### 124.2 webui.py 适配器化

- 模块级重复实现删除，改为 import 服务层；保留 `_SERVER`/`_POST_ROUTES`/Handler。
- `webui.py` 1671 → **879 行**；Handler 856 → **755 行**（路由/页面/模板工具仍在，
  下一阶段可继续按路由组拆 mixin，但不再承载日志/配置/运行/状态逻辑）。
- `_log`/`_stream`/`_log_download`/`_log_clear` 改走 `log_service`；
  `_run`/`_run_daily_sel` 改走 `run_service`；`_status` 改走 `status_service`；
  `screen/ocr/connect` 改走 `engine_service`。
- `check_project.py` 契约解析源改为 `app/config_service.py`（`_CONFIG_KEYS`/
  `_MODULE_SETTINGS`），并纳入 `app/*.py` 语法闸门。

### 124.3 验证

- 离线测试：**38/38 PASS**（新增 `test_run_service.py`：互斥门/冲突/流程与编排启动；
  `test_log_service.py`：增量游标/SSE 原子增量/缓冲重置）。
- 闸门：`check_project.py --with-tests` exit 0；语法 **64/64**；webui 契约 27⊆28、
  POST 15↔15、WPF 28 键一致；config 键 18/18。
- HTTP 契约冒烟（8766）：`/api/status` 字段完整、`/api/flows` 9 个、`/api/daily` 字段完整、
  `/api/log` 增量、`/api/fail_cache_info`、`/api/set_config`、`/api/run_daily` 空选择 400、
  `/api/run` 不存在流程 400、`/api/stop` 正常。
- ⚠ 冒烟调用 `/api/log_clear` 时按既有语义同时清理了 `data/fail_cache` 截图像素
  （被清理项进入系统回收站；如需保留请手动还原）。

## 2026-11-17 · 里程碑 123：Stage 0 测试基线与 API 契约清单

**背景**：用户明确「`webui.py` 不能反复做治标式文件拆分，必须做长期架构规划」。
据此新增 `docs/ARCHITECTURE_ROADMAP.md`（目标架构：核心 → 应用服务 → 适配器 → 客户端），
并把 P2 重新定位为 Stage 0/1/5。本里程碑只做 Stage 0，不改生产行为。

### 123.1 架构计划

- 新增 `docs/ARCHITECTURE_ROADMAP.md`：
  - 问题定性、目标分层、四条依赖规则、契约三件套；
  - 短期 Stage 0-2、中长期 Stage 3-5；
  - 架构护栏：不再向 `webui.py` 加业务逻辑、提取必须建契约、不以行数拆文件。

### 123.2 测试基线（tests/）

- 新增 `tests/`（stdlib `unittest`，不联网、不连 ADB）：
  - `fake_engine.py`：假引擎（ocr_blocks/click_text/locate/click_abs/close_dialog）。
  - `test_plant_buy_helpers.py`：花种解析、详情精确匹配、已拥有/消耗同行读取、
    权威价格解析、二次确认精确按钮。
  - `test_ui_ops.py`：文本清洗、输入框三态聚焦、奖励弹窗关闭/回退。
  - `test_navigation.py`：任意家园归位三分支。
  - `test_webui_contract.py`：POST 路由集合、配置键元数据、模块设置归属。
  - `test_config_contract.py`：flow `if_config` 键 ⊆ `config.example.json`。
  - `test_pollin_symbols.py`：pollin 公共符号清单（为后续分包兜底）。
- 共 **30 个用例**，`Ran 30 tests ... OK`。
- 测试发现一个真实边界：`_cost_from_blocks` 原按 x 距离排序，可能取到上一行
  「已拥有」数字；已改为 `(y 距离, x 距离)` 同行优先，测试覆盖。

### 123.3 API 契约清单

- 新增 `docs/API_CONTRACT.md`：
  - 页面路由、状态/配置、运行控制、日志/SSE、失败清单、截图缓存、画面/OCR、模板工具；
  - 通用错误约定（409 运行互斥、503 未连接、502 连接失败）；
  - SSE 四类事件（log/status/failures/frame）与心跳；
  - 全局状态清单（ENGINE/_RUNNING/_LOGS/fail_cache/...）与生命周期（CLI/pywebview/WPF）。
- 定位为 v0 现状清单，Stage 1 提取服务时逐项对照。

### 123.4 闸门接入

- `tools/check_project.py` 新增 `--with-tests`，运行 `unittest discover -s tests -t .`；
- `PY_SOURCES` 纳入 `tests/*.py`，语法闸门 47→**55**；
- `check_project.py --with-tests` exit 0，唯一 WARN 仍是本机 dotnet 不在 PATH。

## 2026-11-17 · 领取奖励·花仙乐园（里程碑 118）

**用户定稿流程**：家园(自己/好友均可) → 菜单 → 花仙乐园 → 在线领取 → 每日任务（雪绒花/月季花兑换、
浇水5/5、仙豆3/3）→ 关闭花仙乐园回家园。

### 118.1 实现

- 新增 `fairyland.py`（业务闭环）与步骤 `fairyland_claim`；`flow_claim.json` 增加 `claim_fairyland` 开关段。
- 入口兼容两种 UI：菜单直接开奖励面板；或先到花仙乐园主界面棋盘，再点左侧「获取骰子」。
- 按钮置灰=底色变灰：按钮文本块中心裁片取 HSV 平均饱和度，`S<40` 判置灰/不可领。
  实机采样：置灰「领取」S≈7~11；已领/不可领「一键领取」S≈37；可点「兑换/一键领取」S≈47~48。
- 每日任务按“任务名行锚定 + 同行进度/按钮”，禁止写死坐标；完成任务（对勾）无按钮时跳过。
- 仙豆任务未完成：记录“需购买花种 3-n 次”，购买花种占位，不点击。
- 结束：`close_dialog` 关奖励面板 → 再关主界面棋盘 → 复核回家园。

### 118.2 实机（2026-11-17 04:10–04:29）

- 在线领取：`累计在线时间 20:00`，手动「一键领取」成功 → 「恭喜获得」→ 点标题关闭；领完后按钮消失，
  再次运行读到按钮 `S=37` → 按置灰跳过。
- 每日任务：白色雪绒花 `100/100`、蓝色月季花 `10/10`，兑换按钮 `S≈47` 可点 → 各兑换一次并关闭奖励弹窗；
  兑换后两行变对勾、按钮消失，复跑正确跳过。
- 给他人浇水5次 `0/5` → 不领取；园艺店仙豆兑换花种3次 `0/3` → 购买占位（需 3 次），不点击。
- 关闭：奖励面板 X 实机命中 (1148,106)，主界面棋盘 X 实机命中 (1239,20)，复核回到家园。
- 步骤集成：`{"type":"fairyland_claim"}` 单步流程跑通，流程正常结束；`claim_fairyland` 已接入 claim ⚙/WPF/配置示例。
- 证据：`debug/fairy_02_fairy.png`、`debug/fairy_04_daily.png`、`debug/fairy_05_after_claim.png`、
  `debug/fairyland_full_test2_20261117.log`、`debug/fairyland_step_test_20261117.log`。
- **未覆盖**：浇水 5/5 与仙豆 3/3 的领取分支（需进度到达）；购买花种（占位）；「兑换」置灰态（当前完成态显示对勾，无按钮）。

## 2026-11-16 · 种植模块四功能拆分：阶段0 自己家园归位（里程碑 117）

**用户定稿**：种植模块四功能 = ①种植花朵（当前仅桃花）②花朵授粉 ③收获花朵 ④购买种子。
本轮只开发①的**归位段**；①的种花动作与②③④先占位。旧 `ensure_home` / `if_scene('家园界面')`
只能保证「在家园（自己或好友均可）」，**不保证是自己家**，故按用户口述重写为三态判定。

### 117.1 阶段0：确保在自己家园

- 判据区域：右下角操作带 `region_rel=[0.78,0.85,1.0,1.0]`（历史实测 家园/离开 ≈ rel(0.873,0.951)），
  只作 OCR 判据，点击仍走实时命中 + `no_fallback`，不写死坐标。
- 三态：
  - 无「离开」有「家园」= 户外 → 点「家园」→ `wait_text('离开', 8s)`；
  - 有「离开」→ 点「离开」→ `sleep 3.0`（待实机校准）→ `wait_text(['离开','家园'], 8s)`：
    - 仍有「离开」= 刚在好友家园，现在自己家园 → 完成；
    - 无「离开」有「家园」= 刚在自己家园，现在户外 → 点「家园」→ `wait_text('离开', 8s)` → 完成；
    - 两者都无 → `fail_flow`；
  - 两者都无 = 未知界面 → `fail_flow`，不盲点。
- 完成判据统一为「右下角存在『离开』」，不把点击返回 ok 当成功。

### 117.2 配置与占位

- 新增 5 键（WebUI/WPF ⚙ 面板同步）：`plant_flower`（种植花朵，默认 false）、`plant_flower_type`
  （花种，默认「桃花」，当前仅支持桃花）、`plant_pollinate`（授粉，默认 false）、`plant_harvest`
  （收获，默认 false）、`plant_buy_seed`（购买种子，默认 false）。
- 阶段1「进种植页→采集信息→搜索桃花」已实现（见 117.4）；选种/种植/关面板待下一段。
- ②③④仍为 `_note` 占位（沿用 `enable_rabbit` 约定：默认关闭，开启暂无实际动作）。

### 117.3 验证

- `tools/check_project.py`：**exit 0**，JSON 15/15、步骤类型 **43 种/380 处**/未知 0、语法 **40/40**；
  webui 契约（⚙ 面板键 26 ⊆ set_config 白名单 27、POST 15↔15、WPF SetConfigKeys **27 键一致**）。
- 离线分支桩测（`_coagent/FAA_basis-trae/analysis/test_plant_flow_20261116.py`，真实步骤执行器 + 状态机假引擎）：
  **4/4 PASS** —— 户外→自己家园、自己家园→户外→家园、好友家园→离开→自己家园、未知界面→FlowFailed 且零点击。
- **实机（2026-11-16 23:26–23:32，MuMu 1920×1080 / 工作区 1280×720）**：
  - 阶段0：自己家园 → 离开 → 户外 → 家园 → 自己家园，完成判据「离开」；与离线桩测一致（好友家分支由离线覆盖）。
  - 阶段1：一键种植命中 (1038,685) → 种植页 2.4s 就绪 → 页面信息 **天气=晴天13℃-16℃ / 肥力=120/120 / 已选=0/60**
    → 点「请输入关键字」→ `adb input text 桃花` **成功**（MuMu 支持中文）→ 精识点键盘「确定」(1218,682)
    → 结果 **白色桃花=214 / 粉色桃花=256 / 绿色桃花=None**（绿色小字数量 OCR 未读到，不用邻近数字顶替）。
  - 名称→数量偏移实测：白 `[0.0148,-0.0389]`、粉 `[0.0156,-0.0375]` → 常量取 `[0.015,-0.040]`，半径收紧 0.02。
  - 区域实机标定：状态栏 `[0.35,0.10,0.75,0.15]`、已选区 `[0.16,0.82,0.35,0.91]`、结果区 `[0.27,0.15,0.95,0.82]`；
    小字号必须 2x 裁片精识（全图 OCR 会把顶部合并成一块并把 120/120 误读成 120/20）。
  - 完整 `flow_plant.json` 经 `run_flow` 跑通，流程正常结束、无失败登记；测试后 `plant_flower` 已恢复 false。
  - 证据：`debug/plant_panel_*.png`、`debug/plant_result_*.png`、`debug/plant_test_20261116_c.log`、
    `debug/plant_flow_integration_20261116.log`。
- **阶段2 实机（2026-11-17 02:08–02:23，仅白色桃花）**：
  - 干净基线 356/356、d=58；数量窗口 1/58；确认后 c=1、a=354/356；随机种植→详情
    「白色桃花花种 / 已选择：1/58 / 确认种植」；确认后 **354/354、d=57、c=0**。判据
    **d-1、a/b 各-2、c=0** 全部 OK。
  - 详情窗口单种子布局：名称在顶部，数量在底部「已选择：m/n」块内，与名称不同行；确认按钮文字为「确认种植」。
  - 数量窗口标定 `[0.23,0.20,0.77,0.80]`；此前 `[0.28,0.28,0.78,0.72]` 漏掉 y≈0.729 的「确认」；
    窗口内还会读到背后状态栏 `358/358`，已改为取距窗口中心最近的 a/b。
  - 代码修正：`_verify_detail` 优先解析「已选择：m/n」；`_confirm_detail` 优先「确认种植」；
    `_wait_after_quantity` 兼容“数量确认后已直接种植”状态。
  - **注意**：本轮测试共种下 **2 颗白色桃花**（第一次在遗留数量窗口的污染态确认，第二次为干净全流程验证）；
    当前面板 **354/354、d=57**。用户示例单颗后期望 356，账户因多测一颗而少 2 点。
  - **附带修复（包化路径漂移）**：`engine/_findtext.py`（fail_cache）、`engine/_collect.py`（collect）、
    `engine/_device.py`（click_debug）的 `Path(__file__)` 锚点少一层，实际落盘到 `ocr_engine/data/`；
    已改为 `parent.parent.parent` → 仓库根 `data/`，并删除测试产生的 `ocr_engine/data/`。
- **未做**：造型种植；种子颜色/名称数据库；关面板归位；绿色变体数量精识；好友家园实机分支（离线覆盖）。

### 117.6 花朵收获跳过路径实机（2026-11-17 03:16–03:19）

- 照料页实读：`可收获(1)`、`可授粉(1)`、`需照料(10)`、`全部(11)`、`成长中(0)`。
  - 标签带裁片 2x 会把 5 个标签粘成一块并误读（`全部(m)点可收获)…`）；改为**全图 OCR 后按标签带中心过滤**，逐块读准。
- 授粉页实读：`选择花粉颜色`；左侧 `粉色桃花花 4121`、`绿色桃花花 0`、`白色桃花 1`。
- 判定 `可授粉=1 > 0` → 按用户规则**跳过收花**，`close_dialog` 命中模板 `close_corner_pink.png 0.853`，面板关闭并复检成功。
- 完整 `flow_plant.json`（`plant_harvest=true`、`plant_flower=false`）经 `run_flow` 跑通：阶段0 → 收获步骤 → 跳过 → 流程正常结束，无失败登记。
- **未测**：`y=0` 且实际有花可收的「一键收花 → 奖励弹窗」路径（当前无可收花；奖励弹窗关闭逻辑已实现但无实机样本）。
- **无花可收失败弹窗（2026-11-17 03:2x 已实机）**：`可收获=0` 时点「一键收花」→ 3.4s 后弹
  「提示 / 花园中目前没有能收获的花朵啦！ / 确定」→ `_wait_harvest_result` 判 `no_harvest` →
  点「确定」关闭 → 面板关闭，按“无可收花”结束，**不算失败**。
- 判据：授粉页左侧是花粉库存，右侧才是待授粉列表；“是否有待授粉”以照料页 `可授粉(y)` 为准。
- 本轮未收花，游戏状态未变（`可收获` 仍为 0）。
- 证据：`debug/harvest_care.png`、`debug/harvest_pollinate.png`、`debug/harvest_test_20261117_b.log`、`debug/harvest_flow_20261117.log`。

## 2026-11-16 · 合并试验性 OCR 引擎包化重构 + 原生 WPF UI（里程碑 116）

**前置**：第二轮实机复跑（native UI 启动，后端 8766，配置同上一轮：不跑 plant/idle、`enable_switch=false`、
`use_cache_pos=false`）。03:26–04:01，**ok=5 / skip=0 / fail=0**：startup 89s · social 23m55s（好友两栏 24 页、
采集 11 次）· energy 82s · claim 3m17s · daily 5m11s。上一轮 claim「花灵派对」软失败未复现（判据与正式版同源，
属游戏状态）；社交有 1 个好友行点击被吞，3 次重试后如实跳过（未登记失败）；本轮未出现「没有花粉」弹窗。
故判定**无重要缺陷**，执行合并。

### 116.1 OCR 引擎包化（E01）

- 根 `ocr_engine.py` 改为 CLI shim + 全量符号再导出；新增 `ocr_engine/` 包（26 个 `.py`，Mixin 纵切：
  `engine/_core` / `_ocr` / `_findtext` / `_template` / `_steps` / `_orchestrate` / `_reward` 等），
  `import ocr_engine` 与 `STEP_TYPES`（42 种）不变。
- 新增 `metrics_recorder.py`（每轮度量落盘）与 `tools/api_contract_selftest.py`、`tools/collect_frames.py`。
- 三方合并（base `714a919`）解析并保留里程碑 114 审查修复：`webui.py` 采用重构包 `_try_claim_running`
  （锁内换轨 + connect 失败回滚）并保留线程启动 try/except；`webui.html` 保留重构 `appendLogLines` 并补回
  20000 分片/DOM 上限；`pollin.py` 采用 lab 的「连续 2 轮关框失败如实放弃」；`ocr_ui.py` 采用 Q02 单例补丁
  + 双检锁；`webui_app.py` 保留 `save_file` basename + 扩展名白名单；`check_project/review_batch` 合并
  `ocr_engine/` 与 `native/` 覆盖，同时保留 `webui_app/main` T2 口径。
- flows/requirements 自动合并零冲突，`default:true` 与手套 0.95 均保留。

### 116.2 原生 WPF UI（壳 2）

- `native/FAA.WpfGui/`（53 源文件）+ `native/FAA.WpfGui.Tests/`（6 文件）+ `native/README.md` 入仓；
  根新增 `start_faa_native.bat`。`dist/`（154MB）本地复制可用但按 `.gitignore` 不入库。
- 实机链路：`--api-base http://127.0.0.1:8766` → 勾选 5 模块 → 开始一轮 → SSE 日志实时刷新 →
  `ok=5/fail=0` → 回空闲。连接徽章已按 `--api-base` 显示实际端口（修复前显示缺省 8765，见 §116.4）。

### 116.3 验证

- `tools/check_project.py`：**exit 0**，JSON 15/15、步骤类型 42 种/371 处/未知 0、语法 **39/39**；
  webui 契约（面板键 ⊆ set_config、POST 分派 15↔15、WPF SetConfigKeys 22 键一致）；native csproj/sln 存在；
  dotnet 不在 PATH → 构建硬判降级 WARN。
- 导入冒烟：`import ocr_engine/pollin/ocr_ui/metrics_recorder/webui/webui_app` OK，`STEP_TYPES=42`；
  `main.py --list` 8 个流程正常。
- 正式版 8765 冒烟：`/api/status`、`/api/daily`（7 模块）、`/api/stream` SSE、`/api/connect`（1920×1080 /
  工作区 1280×720）、`/api/shutdown` 全部正常，端口已释放。
- 无花粉守卫离线桩测：正式版 / `_lab` / 上游重构包三份 PASS。
- **未验证**：WPF 关窗停服与 `finish_action=close_client`；dotnet build（本机 PATH 无 dotnet，闸门降级 WARN）。

### 116.4 原生 UI 连接徽章端口修复

- **根因**：`--api-base` 分支只设置 `Proxy` / `OwnsService`，未同步 `Session.Port`（保持缺省 8765）；
  1.5s 后状态轮询 `PollStatusAsync` 按 `Session.Port` 重绘徽章，覆盖启动时的「已连接 (--api-base)」。
- **修复**：从 `Session.Proxy.BaseUrl` 解析端口写入 `Session.Port`；状态轮询在 api-base 模式下显示
  `已连接 (--api-base :{port})`，不可达提示同样使用实际端口。
- **验证**：`dotnet test` **65/65 通过**；`dotnet publish` 重发布 `native/dist`；实机 `--api-base :8766`
  徽章显示「已连接 (--api-base :8766)」。
- **附**：dotnet 8.0.427 位于 `%LOCALAPPDATA%\Microsoft\dotnet`（未加入 PATH）；`build_native.bat` 自带
  用户级目录自举可正常构建；`check_project.py` 的 `shutil.which("dotnet")` 找不到时构建硬判降级 WARN。

## 2026-11-16 · 实机发现「没有花粉」提示框吞点击（里程碑 115）

**来源**：lab 试验包实机跑 social（8766）在好友花园点「采粉」后中止。存证帧 OCR（`_lab/ocr/reports/abort_ocr_20261116_020434.json`）
识别为「提示 / **很抱款**, 这人花园里没有花粉可以采哦 / 确定」——旧判据 `has("抱歉") + has("确定")` 因 OCR 把「抱歉」
读成「很抱款」而漏判；提示框留在屏上吞掉后续「社交」点击，`open_friend_list` 重试 3 次后失败。

### 115.1 修复（正式版 / `_lab` / 上游重构包三处同步）

- 新增 `NO_POLLEN_KWS = ("没有花粉", "没有花粉可以采", "抱歉")` 与按钮带 `NO_POLLEN_CONFIRM_REGION=[0.35,0.58,0.65,0.72]`。
- 新增 `no_pollen_popup(eng, img)`：**带内「确定」+ 任一文案** 双条件（避免世界聊天「花粉」误判）；
  `dismiss_no_pollen_popup(eng, img, tries=2)`：带区域 `no_fallback=True` 点「确定」并复核已关闭。
- 调用点：`collect_one` 采粉后先判弹窗（不再只认「采粉」消失）；`ensure_home` / `_ensure_home_walk` 归位时先关框
  （lab/上游保留连续 2 轮关闭失败 → 如实放弃并落 escape 存证）；`open_friend_list` 每次 attempt 截图后先关框再找社交。

### 115.2 上游重构包导入缺失（实机启动即崩的运行时缺陷）

- `ocr_engine/engine/_orchestrate.py`：补 `from .._exceptions import FlowFailed, StopRequested, clear_stop`
  （缺 `StopRequested`/`FlowFailed` → 停止或判失败时 `NameError`）。
- `_closebtn.py` / `_findtext.py` / `_judges.py` / `_template.py`：补 `import numpy as np`（均实际使用 `np.`）。
  拆分时「逐行原文」未带模块级导入，`py_compile` 查不出，只有运行到该分支才炸。

### 115.3 验证

- `py_compile`：正式版/lab/上游 `pollin.py` + 上游 5 个引擎模块全 PASS。
- `tools/check_project.py`：**exit 0**，JSON 15/15、步骤类型 42 种/371 处/未知 0、语法 10/10。
- 离线桩测（`_coagent/FAA_basis-trae/analysis/test_no_pollen_20261116.py`，用中止帧真实 OCR 坐标假引擎）：
  三份代码均 **PASS** —— 新判据命中、旧「抱歉」判据确为 False、点击落在按钮带内、关闭后不再判弹窗、
  只有聊天「花粉」无「确定」时不误判。
- lab 与上游重构包 39 个 `.py` 逐文件哈希一致（仅 `webui_app.py` 为外壳版本差异，非本批范围）。
- **待办**：真机复跑 social 验证弹窗可关、好友列表可继续打开；上游修复需随下一批次/补丁交付给 zcode 登记。

### 115.4 实机复跑（lab 8766，2026-11-16 02:19–02:47）

- 配置：MuMu 1920×1080（工作区 1280×720），`enable_switch=false`、`use_cache_pos=false`、`log_click_pos=false`；
  勾选 startup/social/energy/claim/daily，**不跑 plant/idle**。
- 结果：**ok=4 / fail=1 / skip=0**，整轮 28m26s。startup 58s · social 15m41s · energy 1m25s · claim 3m52s · daily 6m30s。
- social：好友列表 10 页全翻完，采集生效 8 次；`open_friend_list` 在好友花园内重开列表均 1s 命中，未再出现上次
  「弹窗吞点击→重试 3 次失败」。**本轮未出现「没有花粉」弹窗**（0 次），但守卫每轮都在探测（日志可见
  `['确定'] 区域[0.35,0.58,0.65,0.72]` 命中 0 块的检查），调用链已生效。
- 真实引擎离线复核：对上次中止帧 `abort_screen_20261116_020434.jpg` 跑真 OCR（须先置 `screen_w/h=1280,720`，
  否则 region 裁片为 0×0）→ `no_pollen_popup=True`、旧判据 `抱歉=False`、带内 `确定=True`。
- **新发现（claim 软失败）**：花灵派对面板「今日参与派对时长：0」但有 6 个「领取」钮；前 5 次点击后通用奖励守卫
  均判「见到领取成功界面」并关闭 (639,171)，第 6 次无弹窗 → `[失败] [claim] 花灵派对礼包: 未见到「领取成功」界面`。
  疑似通用奖励守卫把「无法领取/时长不足」类提示（含「点击任意处关闭」页脚）当成奖励弹窗，点击关闭本身无害，
  但「领取成功」判据失真。**待办：抓取该弹窗帧确认文案后再决定是否收紧判据**（未改代码，避免无样本臆改）。
- 整轮 OCR：全图 336 次 402s · 区域 272 次 211s · 拆分 146 次 135s · 缓存命中 236 次 · 拆宽 139 次 124s ·
  精识 7 次 10s；社交面板「好友」粗识 18/19（95%）。
- 收尾：lab 后端已 `/api/shutdown`，8766 已释放；本机无 WPF 进程。

## 2026-11-03 · 实机核验：花神之契月礼包 / 奇妙特权每月礼包（已有实现，无代码改动）

**背景**：协作任务要求补上「花神之契·月礼包」「奇妙特权·每月礼包」。核对当前工作树：两项**自里程碑 104
已在 `flow_claim.json` 完整实现**（绿勾守卫 → 徽标/领按钮模板 → reward_dialog → 复核），docs/config 注释也已覆盖。
故本次**不新增步骤/参数**，只做实机核验与文档收口。

- **未领态证据（11-03 实拍，1280×720）**：
  - 奇妙特权·每月：绿勾区 0 组件；红「!」徽标 (1184,481)；`hb_claim` **0.9586 @(1153,518)** ≥0.90。
  - 花神之契·月：绿勾区 0 组件；`hsq_badge` **0.9939 @(1087,505)** ≥0.95。
- **已领态证据**：奇妙每月绿勾 (1154,456)、花神月绿勾 (1013,543)，均落 `if_color_count` 区域内；
  实机干跑三档 + 月档守卫全部 `色块数=1 → FALSE`（**零「领」点击**），重复领取保护成立。
- ⚠ **未归因**：两次未领态截图后、实际点击前，画面均变为绿勾（页面停留期间由外部操作领取），
  未观察到「恭喜获得」；因此**不能把领取成功归因于本代码点击**。因果复核登记 **C61**（下月初未领态）。
- 闸门：JSON 15/15、41 种 / 347 处 / 未知 0、语法 9/9。

## 2026-11-03 · 合并协作区 zcode-20261101-14（里程碑 110）：D21 花宝购买弹窗链中二次判定 + 关闭模板（主 agent 加固）

**来源**：`_collab/inbox/zcode-20261101-14`（flow + 1 新模板；无引擎/pollin 改动）。
**分级 T1**（flows + resource/template，按审阅协议 v2）；基线 md5 核对：flow 交付基线 `a6c2cb79…`（= -11 落位版）。

### 110.1 批次内容

- **D21 根因**：11-01 全功能轮，touch 段误触 **0 库存「挠痒痒」图标**（与有货手套同图案）→ 数量 221→221
  有界重试仍不减 → 点 0 库存触发「购买道具」弹窗（22 仙豆）→ G1 v1 只在链首判一次 → 链中无判定 →
  `ensure_home` 无该弹窗出口 → 13 轮循环 ~4 分钟 → daily fail（**未点购买、零消耗**）。
- **修法**：pat/touch 两处内层 `if_count` 的 `else` 尾部各插
  `if_text['购买道具'](0.4, need_refine:false)` → `dump_frame('花宝道具购买弹窗取证(链中)')` →
  `click_template(buy_popup_close.png)`；关闭后按既有收尾链继续，任务如实未完成。
- 新模板 `buy_popup_close.png`（32×32，md5 `5f16a055…`，自 11-01 取证帧 124943_005 裁切，源位 (923,157)）。

### 110.2 主 agent 修订（模板/阈值加固，3 处）

交付版两态分离度仅 **0.036**（全屏负样本 0.9599 > 阈值 0.95；真实引擎 region 内负样本 0.9504），
全屏匹配存在误点其它粉色✕风险。修订：
1. `region_rel=[0.66,0.17,0.78,0.27]`（按实测 ✕ rel(0.721,0.218) 收紧）；
2. `no_fallback: true`（close 高危动作禁缓存回退）；
3. 阈值 **0.95→0.97**（真实引擎复验：正例 1.000 @(923,157) 命中；区内负例最高 0.9504 全部 MISS）。
> 误点主防线仍是前置 `if_text['购买道具']`（负样本帧 OCR 实读无此文本）。未实现 G1 v2 真实购买。

### 110.3 复验与闸门

- **独立复验（不依赖提交方脚本）**：用主仓库真实 `OCREngine.locate_template` + `scale_range`，
  源帧 1.000 命中、负样本 0.9504→0.97 MISS；全量本地存证帧扫描正/负两态一致。
- 结构断言：`if_text['购买道具']` 3 处（含既有链首 1 处）/ `dump_frame` 标签 3 处（链首取证 1 + 链中 2）/
  `buy_popup_close` 2 处均为 `0.97 + region + no_fallback`；`click_rel`/`fallback_rel` = 0；危险点击候选（购买/确认/货币）= 0。
- 闸门：JSON 15/15、**41 种 / 347 处 / 未知 0**、语法 9/9。

### 110.4 ⚠ 合并中发现已提交版本回退（D19 修复缺失）

审阅本批时发现主仓库 `flow_daily_task.json` = `63604CB9…`（v2.8，**含 `require_seen`**），
而 `HEAD 4b75a3a`/远端提交版也是该内容 —— **里程碑 109 的 D19 修复（-11 交付 `a6c2cb79…`）未进入提交**，
与已发布的 PROGRESS 109 记录不符（原因：提交期间工作树被外部进程/快照还原，`git status` 曾显示 clean）。
处置：已用 `_collab/merged/zcode-20261031-11` 交付件恢复工作树（`a6c2cb79…`），**尚未提交**；
本批合并在恢复后的正确基线上进行。**下次提交必须包含该文件**（否则远端仍缺 D19 修复）。

### 110.5 待实机（C60）

- 摸/点失败触发购买弹窗时：应见 `[if_text]…购买道具 -> HIT` → `[故障存证] 花宝道具购买弹窗取证(链中)` →
  `[模板匹配] buy_popup_close.png score=1.000` → 弹窗关闭 → 归位（不再 13 轮循环）。
- 反例：弹窗未出现时 `if_text['购买道具']` MISS → 不执行模板步（零点击）。
- 观察：`tpl_touch_glove` 与 0 库存「挠痒痒」图标区分度问题**本批未动**（无两态样本，另批重裁）。

## 2026-11-01 · 合并协作区 zcode 3 批（里程碑 109）：D19 `require_seen` 误报 / D6 残余收口 / det 裁片实例（闸门默认关）

**来源**：`_collab/inbox/zcode-20261031-11`（flow）、`-12`（引擎 1 行）、`-13`（引擎 + `ocr_ui.py`，性能实验）。
基线 md5 逐一核对一致（daily `63604CB9…` / engine `9DDBF7CC…` / ocr_ui `3BCA4B75…`），落位后 md5 与交付件一致。
**步骤类型仍 41 种 / 341 处 / 未知 0**。

### 109.1 D19：每日任务两链 `require_seen` 误报（`flow_daily_task.json`）

- **实锤（10-31 全功能轮 daily fail=1 的唯一根因）**：`click_row_button` 点「前往」(1047,339) **真实生效**，
  画面立即切过场（全屏仅 2 块：`6%` + `正在飞向家`）；`wait_text_gone` **首探即未见**（文字早于首探消失）
  → `require_seen` 判「前置动作可能没生效」→ `required` 抛 `BranchAborted` → 照顾动作未执行 → 任务 0/1 → fail。
- **修法**：两链（浏览热卖 + 花宝照顾）**移除 `require_seen`，保留 `required`**（共 3 处 diff：description + 2 字段）。
  理由：「行未命中」已由前置 `click_row_button{required:true}` 短路兜住；`require_seen` 在快速过场链上是冗余且会误报；
  保留 `required` 仍能在“点了却没离页”时如实失败。**非快速过场的其它 `require_seen` 不动。**

### 109.2 D6 残余：`run_navigate` 自造顶层探测补 `min_score: 0.4`（`ocr_engine.py`）

`run_navigate` 里由代码构造的 `if_text(0.4) → click_text` 此前未写 `min_score`（走默认 0.5）—— score∈[0.4,0.5)
时「判有却拒点」白跑一轮。补 `"min_score": 0.4`（+3 行注释）。至此该口径窗口全项目清零（entries 15 处 + 引擎 1 处）。

### 109.3 性能实验：det 反向放大修复（`ocr_ui.py` + `ocr_engine.py`，**闸门默认关**）

- **机制**：新增裁片专用实例 `get_engine_region()`（`det_limit_side_len=32` / `limit_type=min`，线程限制同默认）；
  `_timed_ocr` 仅 **`kind=="region"` 且 `det_region_limit=true`** 时传该实例（传 `engine` 参数），
  全图/split/direct 一律仍走默认实例（**全图严禁动 limit**：960/max 实测在好友列表丢块）。
- **默认关 = `engine=None`，与旧版逐字节等价**。
- 离线微基准（v9_popup）：标题带 896×216 **1329→782ms（−41%）**、页脚带 768×108 **1971→445ms（−77%）**，
  「恭喜获得」两实例均检出（0.79→0.74，仍高于 0.4 判据）。代价=开闸多一个 ONNX 会话（内存/首载）。
- 处置：机制在内、默认关，待实机 A/B 后定默认值。

### 109.4 主 agent 审阅与验证

- 审阅：daily 仅 3 处语义差异；engine 累计 4 行（min_score + 3 注释）+ 7 行（import/裁片分支）；ocr_ui 69 行 diff
  （新单例 + `ocr_image(engine=)`），调用方缺省即旧行为。无直坐标/新步骤/低阈值兜底。
- **独立离线验收 9/9**：`require_seen` 全 0 / `click_row_button.required` ×2 / `wait_text_gone.required=true` ×2 /
  `run_navigate` 0.4 两处 / 闸门关 region 传 None / 闸门开 region 传专用实例且 full 仍 None /
  `get_engine_region` 存在 / `ocr_image` 接受注入实例。
- 闸门全绿：JSON 15/15、41 种 / 341 处 / 未知 0、语法 8/8。

### 109.5 待实机（C59）

- 花宝照顾/浏览热卖：点「前往」后 `wait_text_gone` 应正常返回，**不再出现** `[消失跳过]` + `[失败] … (required)`；
  若“点了却没离页”，仍应如实失败（`required` 保留）。
- `navigate`：家族活动/闪耀变身/花灵派对命中率不回归（0.4 已覆盖判有→点击全链）。
- 性能（可选）：`det_region_limit=true` 单跑，对比 `[OCR统计]` region 耗时与识别块数；确认无丢块再考虑默认开。

## 2026-10-30 · 合并协作区 zcode 3 批（里程碑 108）：D18 社交防气泡 + 聊天面板出口 / D6 导航阈值统一 / `reward_dialog` 区域化闸门

**来源**：`_collab/inbox/zcode-20261028-8`（pollin + 新模板）、`-9`（引擎，性能实验批）、`-10`（entries.json）。
基线 md5 逐一核对一致（pollin `2766AF19…` / engine `441E3A1C…` / entries `A3AD0682…`），落位后 md5 与交付件一致。
**步骤类型仍 41 种 / 341 处 / 未知 0**（本批无新类型）。

### 108.1 D18：底栏「社交」防气泡误定位 + 聊天面板出口（`pollin.py` + `chat_collapse.png`）

- **事故链（2026-10-27 22:45 实锤）**：聊天气泡文本含「社交」@rel(0.441,0.906) 落在底栏区域内，
  被 `click_btn_fine(["社交"])` 当按钮点击 → 打开**聊天面板** → `ensure_home` 锚点/角区/服装三档全无动作
  → 诚实空转 ≈8 分钟至关服。真钮实测恒在 (0.331,0.949)（10-22/10-24/10-27 三份日志同位）。
- **①防气泡**：`click_btn_fine` 新增可选 `expect_region`（按钮**实测常住带**，判据非点击坐标）：
  主定位先按带过滤；滤色精识命中也须落带内，出界弃用并如实返回 None（不点击、不写缓存）。
  社交调用点传 `SOCIAL_BTN_BAND=[0.26,0.92,0.46,1.0]`（y 带排除气泡 0.906）。缺省 None = 旧行为逐字节不变。
- **②聊天面板出口**：`ensure_home` 未识别分支前插入塌陷舌台分支 —— `chat_collapse.png`（30×34，
  region `[0.38,0.30,0.52,0.62]`，阈值 **0.995**）→ 点其自身坐标 → `wait_screen_change` 复核 → 失败落回原分支。
  正例两存证帧 **1.0 同位** / 区域负例 0.950~0.975 / 好友列表 0.993（同款舌台，且 `in_list` 分支先于本分支）。
- ⚠ **用户领域知识已内化**：聊天面板左下粉圆 ✕≈(0.033,0.933) 是**「屏蔽聊天」钮，禁点**（内部红色，
  粉环可能骗过粉色校验）；**≪ 收起箭头是唯一关闭钮**。本分支区域远离该钮，且不为其建模板。

### 108.2 D6：`entries.json` 导航链 `min_score` 口径统一（15 处）

nav 链内 15 处 `click_text` 显式补 `min_score: 0.4`，与同链 `if_text` 的 0.4 一致 —— 消除
「if_text 0.4 判有、click_text 默认 0.5 拒点」的灰带白跑一轮。结构 diff 仅此 15 个字段（其余逐字等价）。
⚠ **静态判断生效**，0.4 是否引入误命中待实机（C58②）。

### 108.3 性能实验：`reward_dialog` 两段式区域化（`ocr_engine.py`，**默认关**）

- 机制：调用方未显式限定 `region_rel` 且 `reward_region_ocr=true` 时，标题「恭喜获得」在
  `[0.15,0.10,0.85,0.40]`、页脚「点击任意处关闭」在 `[0.20,0.85,0.80,1.0]` 搜索；其它关键字/显式 region 不变。
- **提交方离线实测推翻了收益前提**：本项目 det（`limit_type=min/736`）会把宽扁裁片**反向放大**，
  标题带冷耗时 ≈0.8~1.3×全图、页脚带 ≈1.1~2.4×全图 ——「小裁片更快」不成立，负判定路径净收益为负。
- **处置**：接受「机制在内、闸门默认关」（默认关时与旧版全图路径逐字节等价，落位零行为风险）；
  是否开闸待**实机 A/B**（开 `reward_region_ocr` 跑一轮看 `[OCR统计]`）后再定。
- 提交方验证 28/28：显式 region 改前=改后、区域零命中回退全图挽回、同帧区域 LRU 命中、微基准比值。

### 108.4 主 agent 审阅与验证

- 审阅：pollin diff 4 处 hunk（expect_region / 常量 / 聊天分支 / 社交调用点）；engine diff 仅 `_reward_popup_point`
  一个方法（+2 区域常量 + 闸门分支）；entries 仅 15 个 `min_score` 字段。无直坐标、无新步骤类型、无低阈值兜底。
- **独立离线验收 8/8**：带内命中即点 / 带外气泡零点击弃用 / 缺省旧行为 / 模板可读(30×34) / 出口常量 /
  闸门关=全图路径 / 开闸=标题+页脚带 / entries 24 个 0.4（15 click + 9 if_text）。
- **回归**：pollin 桩测 6/6（含 0.35-only 不放行；测试桩已同步支持 `expect_region` 形参）。
- 闸门全绿：JSON 15/15、41 种 / 341 处 / 未知 0、语法 8/8。

### 108.5 待实机（C58）

- 采粉底栏：聊天有气泡时应见 `[按钮] 社交 … 在常住带外 … 弃用不点击`，且随后仍能点到真钮 / 走精识；
  不应再打开聊天面板。若已打开：应见 `侧栏面板塌陷舌台(≪)命中 -> 点其收起` 并回主界面；
  **不得**出现点击左下「屏蔽聊天」钮。
- 导航：`navigate(家族活动/闪耀变身/花灵派对)` 正常命中；观察 0.4 阈值是否出现误命中（同屏其它块）。
- 性能（可选）：`reward_region_ocr=true` 单跑一轮，对比 `[OCR统计]` 全图/区域次数与耗时，再决定默认值。

## 2026-10-27 · 合并协作区 zcode 8 批（里程碑 107）：每日任务 v2.8 + 场景区域化 + 分支短路 + 归位加固 + WebUI 三件

**来源**：`_collab/inbox/zcode-20261027-1` + `zcode-20261028-1 … -7`（8 批，其中 7 批含代码）。
**合并顺序**（累积依赖，均按 REPORT 声明）：27-1 → 28-1 → 28-2 → 28-3 → 28-4 → 28-5(独立 pollin) →
28-6(独立 webui) → 28-7。**每批基线 md5 与当时工作树逐一核对一致**，最终落位文件 md5 与交付件完全一致。
改动 8 个文件：`ocr_engine.py`、`pollin.py`、`webui.py`、`webui.html`、`flow_daily_task.json`、
`flow_energy.json`、`common/scenes.json`、`data/config.example.json`；**零新模板**。

### 107.1 每日任务 v2.4 → v2.8（`flow_daily_task.json`）

1. **位置前移（v2.4）**：浏览热卖/花宝照顾原排在 `community_like` 归位**之后** —— 手账已关、人在户外主界面，
   `click_row_button` 在世界视图空滑 8 轮 ×2 链必然「行未命中」（10-26 双日志 + 存证帧实锤）。
   现移到 **①.5（手账仍开着时）**；② 改 `if_scene(手账界面)` **条件化关手账**；花宝链前加「若不在手账 →
   重开手账」兜底。
2. **独立开关（v2.5）**：`enable_hot_sale` / `enable_baobao`（点赞仍 `enable_like`）；config.example 补两键，
   WebUI ⚙ daily 面板 3 开关 + `set_config` 白名单 + `[config]` 日志两态。
   ⚠ **默认 false（缺键=关）**：此前靠 `enable_like=true` 联动的用户需在 ⚙ 勾选两个新开关 —— **行为变化，已告知用户**。
3. **required 短路（v2.6）**：`click_row_button` / `wait_text_gone` 加 `required`；`wait_text_gone` 加
   `require_seen` —— 首探即未见判失败，杜绝「行未命中后 wait_text_gone 首探就报消失成功」的伪装完成。
4. **花宝收尾加固（v2.7）**：手套段后关页 → 「照顾花宝」仍在再关 → 「我的花宝/跟随中」→ 点左上「服装」退出 →
   场景复核 → `ensure_home`。
5. **无货态取证（v2.8）**：道具页读到「购买道具」→ `dump_frame` 取证 + `close_dialog(only_types:anchor_color)`
   → **跳过手套段**（当日如实未完成）。**v1 不点任何购买确认键**；货币守卫（仅仙豆且累计 ≤10000）留 v2。

### 107.2 引擎（`ocr_engine.py`）

- **`dump_frame` 新步骤（第 41 种）**：手动故障存证，走 `dump_full_frame` 既有通道（`data/fail_cache/` +
  `index.jsonl` 墓碑），**纯观测零点击**，`tag` 可自定义；占 fail_dump 预算（20/进程、帧指纹去重）。
- **`BranchAborted` 分支短路（E2）**：`required` 步骤失败抛此异常，`run_steps` 就地捕获并中止**当前层**
  then/else 剩余步骤（打 `[分支短路]`），上层继续；与 `FlowFailed`（模块级）严格区分。
- **`wait_text_gone(require_seen)`**：首探未见 → False + `[消失跳过]`，不再打误导性 `[消失成功]`。
- **场景级 `region_rel`（E1）**：`_scene_blocks(img, min_score, region_rel)` + `judge_scene` 透传；
  `region_ocr` 总闸开启时走区域识别（坐标映射回全图），**区域 MISS 即最终判定、不回退全图**
  （场景判定的大头是轮询负判定，回退会变成裁片+全图两次识别）。`region_ocr:false` 可一键回退。

### 107.3 场景注册表（`scenes.json`）

- `户外主界面` → `[0.2,0.85,0.6,1.0]`（8%，锚点「社交」实测 x∈[423,424]@y683-688）。
- `好友列表` → `[0.6,0.8,0.95,1.0]`（7.5%）。**初版 `[0.55,0,1.0,0.85]` 被实机核验否决**
  （锚点「删除好友/好友设置」实测在面板**底部** y≈0.933，区域外 → 实帧判 False 会弄坏采粉开列表），
  已按实测修正；两场景均注明「区域 MISS 即最终判定」。

### 107.4 体力 D3（`flow_energy.json`）

收尾两处 `wait_text(['社交','家园'])`（8s/5s，**结果被丢弃**且超时登记软失败=10-14 E1 误报源）→
**`wait_scene(["户外主界面","家园界面"], timeout=5)`**：结果真实消费（命中=归位完成），判据走场景注册表，
8s 档回收为 5s 标准档（对齐里程碑 82 纯等待时钟收紧）。

### 107.5 采粉/归位加固（`pollin.py`，E3 + P1）

- **角区候选粉色校验**：`click_top_right_close` 复用引擎 `_pink_ratio_at`（同 HSV/2% 阈值）——
  10-26 资料页 `close_corner_pink 0.748@(1195,99)` 低阈值误命中 → 弃用、交下一模板。
- **删除「无模板命中则盲点右上角区域中心」**（写死 ≈(0.95w,0.08h)，规则 6 禁止）→ 无候选如实 False。
- **新增「服装圣殿系」出口**：左上 `[0,0,0.12,0.10]` 读到「服装」→ 点它整页返回（实采：伙伴页覆盖在
  服装圣殿上，右上粉✕被模态层吃点击、模板 0.96~0.98 命中却点不动）。
- **`escape_overlay` 节奏（P1）**：非末轮清弹层等待 1.0 → **3.0s**（遮挡消散需要时间）；**末轮不再做
  锚点探测+复查**（无 settle 的探测纯属白花），结果交紧随终判。

### 107.6 WebUI 三件（`webui.py` / `webui.html`，W1）

1. **OCR 线程数控件**：识别设置新增 number（0-8，0=不限制）+ 回显（非焦点才覆写）+ 即时保存；
   `set_config` 白名单 int 化并夹取 [0,8]；`/api/daily` 回显 `ocr_threads`。**ONNX 会话级 → 改后需重启 webui**。
2. **connect 走 `log_append`**：手动连接成功/失败各写一行（含引擎工作区分辨率），排障有上下文。
3. **死代码清理**：删除 `GET /api/config`（前端 0 引用）；删除 `/api/daily` 顶层 `enable_switch/target_tail`
   （消费方已被 M105 的 codex-4 删除，现网唯一回显 = startup ⚙）。

### 107.7 主 agent 审阅结论（与交付版无差异）

- 逐批核对基线 md5 → 审 diff → 按累积顺序整体落位；**8 个文件最终 md5 与交付件逐一一致**。
- 检查项：无 `click_rel`/`fallback_rel`/直坐标新增；关闭动作仍走注册表/`close_dialog`；无新模板引用；
  M105/M106 既有修订（corner 兜底、0.40 单档、归档提示）全部保留。
- ⚠ **一处文档口径**：E1 REPORT 称「区域面积须 ≤40% 才生效」，代码未实现面积闸（现配 7.5%~38.25%，无实际差异），
  FLOWS 已按实际行为描述。

### 107.8 验证

- **闸门全绿**：JSON 15/15、**步骤 41 种 / 341 处 / 未知 0**、语法 8/8。
- **主 agent独立离线验收 20/20**：`dump_frame` 分发；`BranchAborted` 同层短路 + 嵌套列表后上层继续；
  角区粉色 0% 弃用/35.8% 点击；flow v2.8 状态、开关键、required×2/require_seen×2、无直坐标；
  webui 白名单/删除 config/M106 归档保留；scenes 两区域；webui.html OCR 控件。
- **回归**：pollin 桩测 6/6（含 0.35-only 不放行）；M106 归档提示桩测 3/3。
- 提交方证据：E1 6/6、E2 8 项、E3 6/6、W1 HTTP 沙箱 5/5（均离线，未实机端到端）。

### 107.9 待实机（C57）

- 浏览热卖/花宝照顾**位置修订后的首个完整 daily 轮**：应见两链在手账内执行、`click_row_button` 命中行；
  行未命中时 `[分支短路]` 且链内 close/ensure_home 不再空跑；`wait_text_gone` 不再首探「消失成功」。
- 花宝无货日：`dump_frame` 存证帧落盘 + 手套段跳过（v2 依据）。
- 采粉/归位：资料页/伙伴页 `ensure_home` 能归位；家族面板/委托子页角区路径不回归（真钮粉色应放行）。
- energy 收尾不再出现「等待文本 超时」软失败；场景判定区域化后 `[场景判断] 好友列表` 仍能正确 HIT/MISS。

## 2026-10-26 · WebUI：「保存日志」归档状态贯通，清除日志提示按事实改口径（里程碑 106）

**来源**：用户反馈「点保存日志后再点清除日志，仍提示『将删除截图缓存』；截图缓存不应该在保存时
已变成归档数据了吗？」

### 106.1 事实核对

- 「保存日志」= `GET /api/log_download` → `_fail_cache_archive(ts)`：把**缓存中现存的全部截图复制**到
  `data/fail_archives/<ts>/` 并写 `manifest.txt`（设计 ⑥，遵循用户原话「复制到一个归档文件夹」）。
- 「清除日志」= `POST /api/log_clear` → 清日志缓冲/磁盘备份 + `_fail_cache_clean("all")` 删**缓存像素**
  （里程碑 94 用户裁决：日志没了截图也不需要），`index.jsonl` 墓碑保留。
- **缺陷在文案而非数据**：归档是复制、缓存仍留副本，清除时删的确实只是副本；但确认框固定写
  「同时删除截图缓存 N 张…不可恢复，如需留档请先点保存日志」，**在保存之后已成误导**。

### 106.2 修复（`webui.py` + `webui.html`）

1. `_fail_cache_stat()` 增加 `files`（现存像素相对路径集合）。
2. `_fail_cache_archive()` 成功后记录模块级 `_LAST_ARCHIVE = {ts, count, bytes, files}`（异常不记）。
3. `_status()` 的 `fail_cache` 增加 `archived = {ts, count, mb, all}`，`all = 现存文件集合 ⊆ 归档集合`。
4. `clearLog()` 按状态分三档：
   - **全部已归档**：`截图缓存 N 张 / X MB 已归档到 data/fail_archives/<ts>，本次只删缓存副本，归档副本不受影响`（不再写「不可恢复」）；
   - **有未归档新图**：保留原警告，并补一行「最近一次归档 <ts>（M 张）之后新增的截图尚未归档」；
   - **无缓存**：直接写「当前无截图缓存」。
5. `saveLog()` 成功下载后 `await refreshStatus()`，归档状态即时生效；
   `clearLog()` 结束后同样刷新（顶栏与下次提示按新状态）。
6. **未改变**：保存仍是**复制**（缓存留副本，用户可自行用缓存提醒弹窗清理）；清除仍删缓存像素。

### 106.3 验证与生效

- `tools/check_project.py` 语法校验 8/8；JSON/步骤类型不受影响。
- **需重启 webui 服务**（`webui.py` 改动）；`webui.html` 由 `no-store` 直读，重启后 F5 即生效。

## 2026-10-25 · 合并协作区 codex 8 批（里程碑 105）：步骤原子 33→40 + 浏览热卖 / 花宝照顾 / 守望兔子 + 采粉区域化 + WebUI 收敛

**来源**：`_collab/inbox/codex-20261025-2 … -8`（7 个代码批）+ `codex-20261025-log-analysis`（纯分析批）。
**性质**：引擎新原子 + 3 条业务链 + 采粉性能 + 前端删除批；主 agent 逐批核对基线 md5 → 审 diff →
`git apply`/手工增量落位 → 修订 → 闸门与桩测。**-3 批累积包含 -2 批**（-2 的问题 3/4 原样在内），
故 pollin 按 -3 整体落位，**-2 归档时标注「已被 -3 取代」**，不重复落位。

### 105.1 新增步骤类型 7 种（33 → **40**）

| 类型 | 作用 | 关键实现 |
|---|---|---|
| `click_row_button` | 行锚定点击（手账「前往」等） | 当前帧全图 OCR → `_group_task_rows` 按 `keywords` 找行 → 用**本帧**行中心 y 开窄带（半高 0.028 ≈ 行距 0.189 的 1/7）→ 带内实时识别目标钮并点其命中点；行不在屏则上下翻屏找，**连续两屏行集合不变即反向**，最多 `max_rounds=8`，找不到 `dump_full_frame` 如实放弃 |
| `wait_text_gone` | 等文本消失（原为函数，本批步骤化） | 轮询 OCR；超时走 `report_failure`，可选 `required` |
| `if_weekday` | 周几门控 | `days` 列表 + `datetime.now().weekday()`（0=周一）；非开放日走 `else` 零开销 |
| `count_probe` | 数量读数存探针 | `parse_count_at(region_rel, tol)` → `self._count_probes[as] = n` |
| `if_count` | 数量角标比较 | `plus1` / `minus1` / `==`；**`minus1` 兼容「减一后尾位被遮挡、只剩前缀」**（`len(sc)<len(sb) and sb.startswith(sc)`） |
| `touch_drag` | 分段慢速拖拽 | `post_touch_down` → 多段 `post_touch_move`（每段 `step_pause`）→ `post_touch_up`，可配 `press_pause`/`end_pause` |
| `slide` | 快速滑动 | 复用 `swipe_rel(start_rel, end_rel, duration_ms)`，纯手势参数 |

> **规则 6 边界**：`click_row_button` 的点击仍**实时 OCR 定位本次命中坐标**（非直坐标）；
> `touch_drag`/`slide` 属手势参数（沿用 2026-10-06 裁定），不产生「按钮坐标」语义。

### 105.2 每日任务 v2.3：浏览热卖 + 花宝照顾

- **浏览热卖**（`-5`）：`if_config(enable_like)` → `if_collected` 判热卖套装未完成 → `click_row_button(['热卖套装'], ['前往'])`
  → `wait_text_gone(热卖套装, 8s)` → `close_dialog` → `if_scene(家园界面)` 用则收尾，否则 **`close_dialog(only_types=["corner"])`**
  （主 agent 修订，见 105.6）→ `ensure_home`。
- **花宝照顾**（`-7` + `-8`）：`click_row_button(['照顾小花宝'], ['照顾'])` → `wait_text_gone` → `if_text(['服装'], exact)`
  → 服装页 → 跟随 → 照顾 → 在页守卫（`照顾花宝` / `奇妙花宝等级`）→ `道具` → `tpl_pat_glove.png`
  → `count_probe` → `touch_drag` → `reward_dialog` → `count_probe` → `if_count(minus1)`
  → 未减一则**有界重试一轮** → `tpl_touch_glove.png` 同理 → `handbook_close` → `ensure_home`。
  新模板：`tpl_pat_glove.png`(58×73, md5 `629D5181…`)、`tpl_touch_glove.png`(60×73, md5 `23A21123…`)。
  > ⚠ **落位事故（本轮自查发现并修正）**：两个手套模板此前只存在于 inbox `files/`，**未复制进主仓库**，
  > 而 flow 已引用 → 运行时会模板 MISS。已按 REPORT md5 逐一校验后补落位；随后对**全部 16 个 flow 模板引用**
  > 做了存在性全扫描，无其它缺失。

### 105.3 社交 4.1.4 守望兔子实装（`-6`）

`if_weekday([5,6,0])`（周五/六/日）→ `navigate(家族活动)` → 点「守望兔子」→ P0 守卫（`开始游戏`/`今日剩余游戏次数`）→
三档 `if_greater`（7200 / 20000 / 72000）各自点「N奖励」+ `reward_dialog` → `mine_close.png` 关子页 → `close_dialog`。
非开放日零点击跳过。主 agent 修订：删除旧 `enable_rabbit:false` 占位块；`if_greater` 的区域由 4 元素改
**2 元素中心** `[0.94, 0.965]`（`parse_count_at` 只取 `[0]`/`[1]`，4 元素写法会被当成中心点误读）。

### 105.4 采粉性能收敛（`-2` → `-3` 取代）

- `wait_enter_garden` 前先 `wait_garden_frame_settled(eng)`（纯帧差 <0.01，上限 1.5s），窗口耗尽后**终末探测一次**
  —— 消除「画面刚变但首个探测已超时」的误报。
- 「社交」改**底栏区域化复读**：`BOTTOM_BAR_REGION=[0.28,0.86,0.55,1.0]`，`has_social()` 统一入口。
- `open_friend_list` 新增 `panel_may_open` 标志：**仅上一轮确认面板可能开着**才探测 `_panel_friend_pt`，
  消除全新进入时 16 次结构性精识 MISS。
- **主 agent 修订**：codex 为灰带场景另加了 0.35 低闸门分支，我**只保留 0.40 单档**（0.35 会放大白底/遮挡误命中），
  并在桩测 T5b 固化「0.35-only 不放行」的反例。故 pollin 与交付版 md5 存在这一处有意差异。

### 105.5 WebUI 收敛（`-4`）

删除右栏重复的「账号切换」面板（+3/−31，纯前端删除，同 M85 先例）：切号设置只保留在 startup 模块 ⚙ 面板；
`refreshMaa` 回显与两个 handler 一并删除，原位留注释说明已并入。

### 105.6 主 agent 修订（与交付版的有意差异）

1. **浏览热卖的关闭兜底**：codex 用 `click_template(0.72)` 兜底 → 白箭头分 0.865 会高于真✕ 0.763，
   **会重新触发「误点收起菜单」**（M103 同一根因）→ 改为 `close_dialog(only_types=["corner"])`
   （颜色通道命中 (1245,25) 且点后复检通过）。
2. `ensure_menu` 的粉色否决：模板分 ≥0.96 视为高置信白箭头，**跳过粉色否决**（codex-7 实机反馈 14.9% 误否决）。
3. `corner_white` 纳入主界面场景门控（首页「推荐活动」白色图标同源误点）。
4. 上述 105.3 / 105.4 的两处修订。

### 105.7 越权事故（-5/-6 批）与处置

codex 在 `-5`/`-6` 开发中**直接写主仓库**（`ocr_engine.py` / `flow_daily_task.json` / `flow_social.json`），
违反「主仓库只读」红线。经用户特批后按**开发前快照**恢复三文件（引擎 `1F414513…` / daily `4F03845D…` /
social `5CF867C0…`，逐一 md5 核对一致，恢复后闸门全绿），再以 inbox 交付件重新落位。
`-7` 起改为工作空间草稿 → inbox 的合规流程，写权限红线写入其 HANDOFF 头部。**事实记录，不追究交付质量**。

### 105.8 验证

- **闸门全绿**：JSON 15/15、**步骤 40 种 / 326 处 / 未知 0**、语法 8/8。
- **pollin 桩测 5/5 PASS**（T1 全新进入零面板探测、T2 恢复路径、T3 终末探测、T4 帧停稳、T5 灰带放行）。
- **新原子离线测试**：`touch_drag` 手势序列（down→多段 move→up）、`if_weekday` 周日 TRUE、
  `count_probe=597`、`if_count` 597→59 前缀减一 TRUE。
- **实机/静态图**：首页 `close_dialog` **0 候选 0 点击**（门控生效）；首页白箭头 `verify_pink` 拒绝；
  活动页 `close_dialog` 选中 (1245,25) 并复检关闭；道具页实拍图两手套模板命中、数量角标读数正确。

### 105.9 归档与待办

- 8 个 codex 目录归档 `_collab/merged/`（-2 标注被 -3 取代；log-analysis 为纯分析、`files/` 空）。
- 新增 **C56**：守望兔子（开放日/三档）、浏览热卖、花宝照顾（手套/拖拽/计数）、采粉区域化、WebUI 收敛的实机回归。
- 文档同步：`docs/FLOWS.md`（步骤表 40 种、§4.1.4、§6.4/§6.5、红线）、`README.md`、`docs/PROJECT_GUIDE.md` §3.6。

## 2026-10-24 · 新功能：奇妙花宝·花神之契 周/月礼包领取（里程碑 104）

**来源**：用户提出「奖励领取-奇妙花宝-花神之契领取」，授权连接 MuMu 实机采集。
起始时游戏停在奇妙花宝→限时充值；探针点击左侧「花神之契」进入后采集。

### 104.1 实机事实（1280×720 工作区）

- 左侧导航：限时充值 (119,154) / **花神之契 (122,270)** / 奇妙特权 (123,383)。
- 花神之契页右栏两张卡：特权2「每周领取付费货币礼包（仅限当周领取）」→「周礼包」；
  特权3「专属的种植礼包（仅限当月领取）」→「月礼包」。
- **已领态** = 礼包盒上出现**绿色勾**（实测周 524px / 月 530px 连通域）；
  **未领态** = 无绿勾 + 礼包盒右上**红色「!」徽标**（实测 19×19 @(1087,241)）。
- 点「周礼包/月礼包」**标签**弹出的是**奖励预览浮层**（粉色/蓝色/白色/紫色夕雾花种子、折雨符、生长符），**不是领取**。
- 领取后弹 **恭喜获得 · 金话筒×25 · 点击任意处关闭**（无关闭钮，点任意处即关）。
- 探针期间周礼包从未领变为已领（绿勾出现 + 上述弹窗）；两次候选点击（顶部规则说明区的误命中、礼包盒 (1060,250)）
  无法事后区分是哪一次触发 → 「点击目标」列入 **C55**，下周一/下月未领态复核。

### 104.2 实现（`flow_claim.json` §7.3 之后，仍在 `claim_hb` 开关内）

1. `click_text('花神之契', exact=true, region_rel=[0.05,0.33,0.22,0.42], delay=2.5)` 切页签 ——
   **必须 `exact`**：顶部「花神之契规则说明？」会被子串匹配命中（探针实测 `locate` 返回了它）。
2. `if_text(['周礼包','月礼包'], region_rel=[0.78,0.24,0.93,0.72])` 页面守卫：无该页/无特权时整段跳过。
3. 两卡各自 `if_color_count`（绿 HSV，`area_min=200`）判已领；**无绿勾**才领取：
   周区域 `[0.755,0.35,0.835,0.435]` / 月区域 `[0.755,0.715,0.835,0.795]`。
4. 领取：`click_template('hsq_badge.png', th=0.95)` 点红!徽标（未领 1.000 / 已领 0.901）；
   领后复核仍无绿勾 → `offset_rel=[-0.033,0.033]` 点礼包盒体（徽标命中点 + 偏移，**实时推导，规则 6 合规**）。
5. `reward_dialog{wait:3.0, tries:2, required:false}` 关「恭喜获得」。
6. 两张卡处理完，沿用 `hb_close.png` 关整个奇妙花宝面板（左侧导航仍在，原守卫成立）。

### 104.3 支撑改动

- `click_template` 新增 **`offset_rel`**：命中后按屏幕相对比例偏移再点，日志标注「偏移点由本次命中推导」。
- 新模板 `resource/template/hsq_badge.png`（25×25，未领态红!徽标）。

### 104.4 验证

- 离线：页签 exact+区域 → **(122,270)**（不命中顶部规则说明）；绿勾计数 未领 周0/月1、已领 周1/月1；
  徽标 未领 **HIT** / 已领 **MISS**（两卡）；偏移点击 徽标 (1087,240) → **(1044,263)**。
- 闸门全绿：JSON 15/15、步骤 33 种/**267 处**/未知 0、语法 8/8。

### 104.5 待实机

- **C55**：下周一/下月未领态验证点击目标（徽标 vs 盒体）与月礼包徽标位置；
  当前两卡均已领，只能验「已领跳过」与页签定位。

## 2026-10-24 · 修复：关闭按钮误点右上角「收起菜单」/「推荐活动」白色图标（里程碑 103）

**来源**：用户提供 12:59 一轮运行日志（`data/webui_runtime_log.txt`，31m11s，daily fail）并指出
「会误点右上角『收起菜单』（纯图标、无文字），造成很多依赖右上角按钮的功能失效」。

### 103.1 日志证据（`close_dialog` 右上角候选链上的两条独立误命中）

- **收起菜单**（用户指认的 bug）：`energy` 归位链 `close_dialog()` 中
  `close_corner_pink.png score=0.865 -> (1228,45)`（阈值 0.85）→ 点击后同帧 OCR
  `手账/乐园上新/闪耀之夜` 全部消失（点击前 L1276 有，点击后 L1285 无）= 右侧菜单被收起。
  后果：`claim` 的 `if_text(在线礼包)` MISS（L1448）→ **在线礼包静默跳过**；
  `daily` 的 `手账` 3 轮 MISS → `[失败] [daily] retry_loop 跑满 3 轮仍未命中`（整模块 fail）。
- **推荐活动**：`corner_white`（纯色块：白 S<30 / V>200）在户外主界面把「推荐活动」白色小狗图标
  `(1170,52)` 当成签到面板白色圆形关闭钮，连点 2 次（L1647/L1716），每次打开活动页，
  再靠 `corner` 0.845@(1245,26) 关回去 —— 白烧 2 轮 OCR。
- **正例对照**：签到真关闭钮 `close_corner_pink 0.973@(1228,71)`、闪耀变身页 `0.850@(1243,28)`、
  家族面板 `close_family 0.946@(1245,27)` —— 真关闭钮都**带粉色**（粉花/粉圆钮）。

### 103.2 修复（只动右上角关闭候选，最小改动）

1. `data/close_buttons.json`「整体画面右上角关闭」新增 `verify_pink:true` + `verify_pink_ratio:0.02`；
   引擎 `_locate_close_by_entry` 在模板命中后统计**命中点 ±5%h 窗口内粉色像素占比**，
   不足即弃用、交回原有颜色兜底（新增 `_pink_ratio_at`）。
   实测分离度：纯白收起菜单箭头 **0.0%** / 模板本体（真关闭钮）**5.6%**，阈值 2% 两侧各约 2.8×。
   > 不能只提阈值：闪耀变身页真关闭钮只有 **0.850**，与误命中箭头 **0.865** 无法用单一阈值分开。
2. 「右上角白色圆形关闭（签到面板）」（`corner_white`）`region_rel` x1 `0.90 → 0.94`：
   排除首页「推荐活动」白色小狗图标（x≈0.914）；签到真关闭钮实测 x≈0.959，不受影响。

### 103.2b 同批修复（2026-10-24 用户裁定，P1-1 / P1-3 / P2-5 / P3-6）

3. **P1-1 `close_dialog` 的 `only_types` 改为遍历前白名单**：`find_all_close_buttons(img, only_types)`
   在遍历前跳过非白名单条目；原先「先全表定位、后按类型丢弃」导致每次指定类型仍白跑 3 次锚点 OCR
   + 2~4 次无关模板（全轮 `['跳转页签']` 无效探测 **30 次**）。
4. **P1-3 新增 `ensure_menu` 步骤 / `ensure_menu_expanded`（收起态自愈）**：
   判据 = `推荐活动` 在屏 **+** `手账`/`在线礼包` 都读不到 **+** 右上角 `collapse_menu.png`
   （阈值 0.95，区域 [0.94,0.035,1.0,0.10]）命中 **且** 命中点附近粉色占比 <2% → 点箭头展开 → 1.5s 后复检；
   失败只告警不登记失败。插入 `flow_claim.json`（在线礼包守卫前）与 `flow_daily_task.json`（手账 retry_loop 前）。
   模板 `collapse_menu.png`(31×39) 从本轮实机首页截图裁取；分离度实测：
   收起态白箭头 **1.000 / 粉色 0.0%**（3 张截图一致）；推荐活动页候选 **0.970 / 粉色 8.9%**、
   展开态证据图 **0.905 / 粉色 71.7%** → 三重闸门只放行收起态。
5. **P2-5 删除地点名判据「勇气国花园」**：该地名在当前版本 **89 次探测 0 次命中**（全是 MISS）；
   `pollin.in_garden` 现 = 「家园界面」场景命中（自己/好友花园都算），`at_home_main` = 底栏可用 且 非家园界面
   （语义更正为「主线/户外主界面」）；`scenes.json` 删除未使用的「自己家园」场景（唯一使用地点名的判据）。
   全仓复查：地点名判据共三处 —— 上述两处 + `flow_energy` 的「仙境花园」（见 §103.2c-10，已删）；
   其余出现「花园/国」的地方只是底栏按钮名、文案或注释举例，不参与判定。
6. **P3-6 更新进度回跳日志**：`wait_update_done` 遇到 `82.6% -> 8%` 这类回跳时改打
   「进度读数回跳 …（识别误差/多进度源, 仅记录, 不改变完成判据）」，不再伪装成正常推进。

### 103.2c 同批：P2-5 日志治理 + 地点名判据清理（2026-10-24 用户裁定）

7. **②「好友列表 MISS」×104 → 折叠为出口汇总**：`judge_scene` 增 `quiet`（只累加
   `[OCR健康] 场景判断 N 次(折叠 M)`）；`wait_enter_garden` 轮询内静默，命中/提前失败/超时
   三种出口都带一行分布（`探测N次: 好友列表x/其它y`）；`open_friend_list` / `leave_friend_list`
   的 `wait_until` 轮询同样折叠。信息不丢（次数+分布保留），只去掉每秒一行的负判定。
8. **④「社交 MISS」×28 → 同②**：`social_usable` / `in_list` 增 `quiet` 参数，仅**重试循环内**静默，
   一次性判定（`ensure_home`）仍逐条打印。
9. **③「好友」粗 OCR MISS ×75 → 不折叠，只量化**（用户裁定：这是「粗 OCR 技术待改进」的提醒）：
   `_panel_friend_pt` 新增 4 个计数，模块/整轮收尾打印
   `[粗OCR] 社交面板「好友」: 粗识 x/y (p%) · 精识兜底 a/b (q%) · 综合 …`。
   本轮基线：粗识 **0/75**，精识兜底成功——列 B 类观察，先攒数据再决定优化。
10. **删除过时地点名「仙境花园」**：`flow_energy` 5 处 `wait_text`/`if_text` 关键字 → `["社交","家园"]`；
    `scenes.json` 描述与 `FLOWS.md` 两处判据说明同步。它是**当前地图名**（换图即变），不是稳定按钮。

### 103.2d P1-2 关闭按钮选择重构（2026-10-24 用户确认方案 C）

11. **选择逻辑（`close_dialog`）**：
    - **Tier 1 锚点**（标题文字自证，注册表顺序先试）→ **Tier 2 其余按分数降序**
      （模板分 1−sqdiff；纯色块用 `score_base`：`corner_white` 0.70 / 默认 0.60）→ 每次点击后
      `_verify_close_candidate` 复检 → 未关闭才试下一个（**至多 2 次**）。
    - **同点去重**：不同条目命中同一坐标（corner 色块 / corner_white 白圆 / family 色块）只保留排名最高者，
      防重复点击同一按钮（离线实测：推荐活动页 3 个候选里 2 个同点，会变成连点两次）。
    - **共享小✕**：JSON 加 `rank_last:true`，**永久排在 Tier 2 末尾**——它全游戏同形、任意画面 0.89~0.96，
      拿原始分会压倒独立关闭钮（推荐活动页实测 0.911 > corner 色块 0.60）；但它是多数面板唯一可用关闭钮，
      **不剔除**。通用链在当前帧为 **户外主界面 / 家园界面 / 好友列表** 时整体跳过它
      （这三处有右上角「收起菜单」且无面板可关，正是空白/横幅误命中源）；**显式 `only_types` 不受门控**。
    - **返回值不变**：`True=至少点击过一次`（不表示已验证关闭），`False=没有可用候选`。
12. **复检**：`_verify_close_candidate` 只复核**该候选自身**（锚点标题消失 / 同模板不再命中 / 同色块消失），
    `quiet=True` 不刷常态 MISS；等待 1.2s（`verify_wait` 可覆盖）。
13. **支撑改动**：`locate_template(return_score/quiet)`、`locate_anchor_color(quiet)`；
    `find_all_close_buttons` 的候选带 `channel/score/score_base/rank_last/entry`；
    `close_buttons.json` 新增 `score_base`(corner_white 0.70) 与 `rank_last`(corner_pink_small)。
14. **离线验证（5 例）**：首页通用链 → 门控生效、**0 点击 / False**；显式点名小✕ → 绕过门控；
    合成画布 corner 1.000 → 复检成功、1 次点击；静态画布 → 2 次后如实告警；
    推荐活动页 → 首选 corner 色块 (1245,25)（真出口），小✕排最后；同点去重合并 1~2 个候选。
    闸门全绿：JSON 15/15、步骤 33 种/253 处/未知 0、语法 8/8。

### 103.3 验证

- 离线回放（`data/fail_cache/20261024_125918/fail_20261024_132856_001_miss.jpg`，1280×720 实机首页）：
  修复后右上角**无** `corner`/`corner_white` 命中（修复前箭头 0.865、小狗白块均会命中）。
- 正例回放：把 `close_corner_pink.png` 贴入干净画布 → `score=1.000` 通过粉色校验并命中。
- `collapse_menu.png` 跨 5 张实机截图回放：收起态三张均 1.000@(1233,46)；活动页/展开态被粉色+模板双重否决。
- 闸门全绿：JSON 15/15、步骤 **33 种/253 处**/未知 0、语法 8/8。

### 103.4 遗留 / 观察

- `corner_pink_small`（17×21 `close_online_small`）在首页**空白背景**仍 0.929@(1145,99) 命中 ——
  已记录的「共享型小✕」噪声，该点无交互、不改变状态；用户 2026-10-24 要求先**详细评估**是否改为
  「仅显式点名才参与」（P1-2，待定）。
- `close_dialog` 在「无弹窗」画面仍会点注册表第一个候选并返回 True（结构性语义，用户裁定暂不修，列入观察）。
- 同一轮日志的启动更新守卫表现正常（C50 的「点确定→立即下载」路径本次**首次实测通过**：
  提示在屏→点确定→8.6%→94%→登录页）；进度回跳按 P3-6 已改日志口径。

## 2026-10-23 · 开始启动模块：资源更新守卫（实机探测 + `wait_update_done`）（里程碑 102）

**来源**：用户要求优化 `startup` 对「游戏打开后需要更新」的处理。用户授权连接 MuMu 探测（只点击一次「确定」，
其余全程观察）。探测时更新已在进行（20.7%），因此本次未执行点击；完整观测了
`20.7% → 90.9% → 自动登录页` 的全过程。

### 102.1 实机事实（2026-10-23）

- 更新提示：弹窗「有需要更新的内容，共57个，109.4MB」+「确定」（rel≈0.499,0.653），右上角粉花✕，页面底部
  「正在检测资源更新.. 0%」。
- 下载期：底部「**开始更新资源..(N/57)**」+ 一位小数百分比（20.7%/89.6%）+「736KB/S (22.3MB/109.4MB)」。
  20.7%→90.9% 约 33s，109.4MB 全程约 1 分钟量级。
- 完成态：**自动进入登录页**（登录 / 登录其他账号 / `abc****de`），**无完成弹窗、无重启**；中间只经过
  Taomee 启动页（健康游戏忠告 / CADPA / Ver:1.0.2）。
- ⚠ OCR 区域：底部进度带取 `0.78~0.93`（108px@720p）时 RapidOCR **完全检不出**；取 `0.70~0.98`（202px）
  可稳定读出（含百分比与速度）。

### 102.2 引擎：`wait_update_done`（`ocr_engine.py`）

- 新增步骤类型（第 28 种）：提示在屏时自己点「确定」（最多 `confirm_tries=3`，区域限定弹窗，`need_refine:false`）
  → 按底部进度带等待 → 以**登录页正向判据**（登录/登录其他账号/账号掩码正则）为完成。
- 进度日志：首次 `下载中 20.7%`、变化 `20.7% -> 45%`、连续 `stall_warn=120s` 无变化打「进度停滞」警告（继续等）。
- 过渡/异常：底部无进度时每 2 次探测做一次全屏 OCR；启动页只打印不误判；`更新失败/网络异常/下载失败`
  → 点等文本「重试」（`exact:true`，避免误点「请重试」说明文字），最多 2 次；仍失败如实上报。
- 超时：**墙钟** 600s（与 `wait_text` 的纯等待时钟不同，因为进度/点击要算预算），超时附最后百分比并 dump 帧。
- 失败语义：提示点不掉 / 定位不到「确定」/ 更新异常 / 超时 → `report_failure`，流程侧 `abort_on_fail` 中止 startup。
- `wait_text` 增加可选 `need_refine` 与 `min_score`（默认 true / 0.5，既有调用行为不变）；`min_score` 此前在
  JSON 里会被静默忽略（同 `click_text` 旧坑），本次接通。
- `if_text` 增加可选 `log_miss`（默认 true）；启动守卫的两次存在性检查设 `false`，避免每个正常启动都刷
  两段 `[OCR未命中]` 明细（与 E1 同一静默口径，计入 `miss_silent_n`）。

### 102.3 流程：`flow_startup.json` 更新守卫（置于切号之前）

1. `wait_text(["有需要更新的内容","开始更新资源","正在检测资源更新","登录","点击进入游戏"], timeout=30,
   need_refine:false)`：等启动页任一状态先出现。
2. `if_text["有需要更新的内容"]`（区域 `[0.25,0.24,0.75,0.82]`）→ `wait_update_done`。
3. `if_text["开始更新资源","正在检测资源更新"]`（区域 `[0.00,0.70,1.00,0.98]`）→ `wait_update_done`（已在下载）。
4. 之后回到原切号/登录链。
- **为什么必须在切号之前**：更新页没有账号行，`if_account_tail` 会 MISS → `b1_switch_down` 不在 →
  `abort_on_fail` 直接中止整轮（今天这屏若跑旧流程即此结果）。
- **不点右上角✕、不走 `close_dialog`**：更新提示属「应更新」场景，避免误取消。

### 102.4 验证

- 桩测 15 项全过：提示→点确定→下载→过渡→登录；已在下载；提示点不掉（2 次后失败）；异常→重试→恢复；超时。
- 实机冒烟：在真实登录页跑 `wait_update_done` → 1 次探测即判完成，**零点击**。
- JSON 15/15、步骤 31→32 种/未知 0、语法 8/8；闸门全绿。
- ⚠ 待实机：`C50` —— 本次更新已提前启动，「点击确定→立即开始下载」这一段未验证；弱网/失败弹窗、
  「更新完成/重启」变体尚无实机实例。


## 2026-10-22 · E1：弹窗守卫未命中日志静默（方案 A，长期观察项 B9）（里程碑 101）

**来源**：10-22 日志分析 —— `reward_dialog` 在 `required=false` 链路上逐帧输出 `[OCR未命中]`，
而「没有奖励弹窗」是常态（用户确认），这些行属纯噪声，把真正的失败证据淹没。用户裁定方案 A：
**保留可审计性，去掉重复噪声**，并加入长期观察名单。

### 101.1 引擎改动（`ocr_engine.py`）

- `find_text(..., log_miss: bool = True)`：未命中时 `log_miss=True` 走原 `_log_ocr_miss`；
  `False` 则**不打印**，只累加 `_ocr_stat["miss_silent_n"]` 并存末帧证据 `_last_miss_blocks/_last_miss_keywords`。
- `locate(..., log_miss=True)` 透传；`_reward_popup_point(..., log_miss=True)` 透传。
- `has_reward_popup` **固定 `log_miss=False`**（调用点都是「有弹窗才做事」的高频守卫）。
- `reward_dialog`：
  - `log_miss = required and not quiet` —— **required=true 保留全量逐次证据**（点击前已确认领取按钮，
    未见弹窗是异常）；required=false 逐次静默。
  - 新增 `probes` 计数，required=false 无弹窗时输出一行 `[弹窗] {label}: 无(检查 N 次)`。
  - 新增 `_near_miss_hint(kws)`：从末帧 blocks 找**与关键字互为子串、分数 0.2~0.4** 的块，
    输出 `疑似低分块 '…'@0.xx(低于 0.4 阈值, 未计为命中)` —— 用于发现「真弹窗被 OCR 读残」。
    只提示、不改变判定。
  - `quiet=true` 语义收紧为**完全静默**（不打日志、也不登记失败）。
- 模块级与整轮 `[OCR健康]` 追加 `静默未命中 N 次(弹窗守卫确认无)`。

### 101.2 验证

- 桩测 23 项全过：required=false 静默+摘要+计数 / required=true 保留 `[OCR未命中]` 与失败登记 /
  quiet 完全静默 / `has_reward_popup` 静默 / 低分提示命中且不误报 2 字块 / 命中路径行为不变。
- `py_compile` 通过；闸门全绿（JSON 15/15、步骤 31 种/246 处/未知 0、语法 8/8）。

### 101.3 长期观察（B9）

- 观察项：①是否有**真弹窗被静默漏判**（看 `疑似低分块` 与 `[弹窗]` 摘要）；②日志条数下降幅度；
  ③`required=true` 链路日志是否不受影响。详见 `_collab/inbox/zcode-developing/B类_遗留功能与观察项.md` B9。


## 2026-10-22 · 10-22 日志批：领取等待校准 + 弹窗判定不拆 + 进园提前失败 + 判据改名 + if_text 惰性拆分（里程碑 100）

**来源**：`faa_log_20261022_122015.txt`（优化后首轮，`ok=3 fail=2`）。归因结论：拆分已从 1331 次降到 498 次，
但 3 个失败均为**等待窗口/点击被吞**导致的假失败；进园 5 组 × 3×15s = 225s 空转；`reward_dialog` 仍有 73 次白拆。

### 100.1 D13 参数校准（A1/A3）

- `_claim_scroll` 的 `reward_dialog`: `wait 0.5 → 2.0`（10-22 L2265-2269 点击后同帧仍读到「领取」，0.5s 内误报）。
- `flow_claim` 花灵派对载入守卫 `wait_text ['时长礼包','每日任务']`: `timeout 3 → 5`（过场动画 >3s，紧随其后的 if_text 立即 HIT）。
- **A2 不改**：用户确认奇妙花宝会弹标准奖励窗；该次失败是真实点击被吞/弹窗未出现，`required=true` 保留。

### 100.2 reward_dialog 判定不拆分（B1）

- `reward_dialog` 的**存在性探测与关闭后复查**全部 `need_refine=False`（标题为中心点、页脚横贯全屏，关闭点足够）。
- 预期：整轮 −40~60s（10-22 实测 `拆分: reward_dialog 73`）。

### 100.3 进园稳定性（C1b / C3；C2 观察、C4 不动）

- 新增 `wait_enter_garden`：连续 2 次探测仍在好友列表 → 判定点击被吞**提前失败**，不再干等 15s；
  失败标记从 45s 压到 ~12–15s（每次探测 ~1.9s，抽帧共用，第二次判定零 OCR）。
- 新增 `wait_stable`：点击家园图标前等连续两帧帧差 < 阈值（纯帧差无 OCR；静态 ~0.3s、上限 1.5s）。
- C2（换点点击）只登记观察 C49；C4（离开）已有逐次 `wait_screen_change`，不改。

### 100.4 判据改名：`social_usable` + `at_home_main`（D）

- `in_home` → **`social_usable`**：语义 = 底栏可用/可点社交（自己家园、户外主界面、**好友花园均为 True**；好友列表 False）。
- 新增 **`at_home_main`** = `social_usable and not in_garden`，供 `ensure_home` / `leave_garden` / 回家等待使用。
- `open_friend_list` 改用 `social_usable or in_garden`；日志文案改「已回到主界面(户外)」。
- **D1/D2 不做**：把“可点底栏”误变成“必须在家”反而会多触发归位；FLOWS.md 四处、`scenes.json` 描述、`flow_claim` 注释同步。

### 100.5 `if_text` 惰性拆分（B2/B3/B4）

- 引擎 `if_text` 支持步骤级 `"need_refine": false`（默认 true）。
- **审计方法**：守卫复用只允许**紧邻下一步**（`_guard_hit.seq == _step_seq`），且 `_note` 不消耗序号 ⇒
  只检查 then/else 的**首个可执行步骤**与顶层后继（跳过 `_note`）。全项目 25 个 if_text 中，
  9 个的邻接步骤会点同词（必须保留拆分），**17 个为纯分支**：
  - startup 2：公告、点击签到（then 首步是 retry_loop）
  - energy 5：成为最闪耀明星、社交/家园/仙境花园 ×3、闪耀变身/星光偶像
  - social 7：今日浇水次数、委托排行、家族首页、矿洞“每日礼包”else 分支、每日礼包×3
  - claim 3：时长礼包载入判定、奇妙特权 P0-1 守卫、奇妙特权关闭前判断
- 预期：`if_text` 拆分 73 → ~30–45 次，整轮再省 ~25–40s。

### 100.6 验证

- 桩测：C1b/C3/B1 9 项 + D 改名 8 项，全过；JSON 15/15、步骤 31 种/246 处/未知 0、语法 8/8。
- 严格审计 17 个 `need_refine:false` 步骤：邻接同词点击 **0 个危险项**（已修正首次落位时 2 处错标）。
- 闸门全绿。
- ⚠ 实机：C48（D13 误报率 / D14a）、C49（进园提前失败 + 点前稳定）；`[OCR来源] 拆分: if_text` 应显著下降。


## 2026-10-21 · O3：命中块定向精识（拆块从“全帧预拆”改为“按需精识”）（里程碑 99）

**来源**：用户方案 —— 精确等值命中直接使用；模糊命中在合并块内时，只对**该块所在区域**做一次
精细区域 OCR（留适当余量），而不是把整帧所有过宽块都拆一遍。O5 暂缓。

### 99.1 三级策略（`find_text`，`ocr_engine.py`）

1. **精确等值**：命中块文本归一化后等于关键字 → 直接用该块中心，零额外开销；
2. **合并块模糊命中**（文本比关键字长且宽>90）→ 只对**命中的这一块**调用 `_refine_wide_block`
   做一次定向精识，再在“子块 + 合并块”中重匹配（子块优先，合并块兜底）；
3. **仍未命中且 `need_refine=True`** → 兜底 `_split_wide(img, blocks)` 全量拆分一次
   （保持旧召回，防“只在子块可读”的极端情况；`split_only_hit` 持续监控）。
4. `need_refine=False`（判断/计数类，O2）→ 完全不拆分，也不做精识。

### 99.2 `_refine_wide_block`：为什么参数与 `_split_wide` 不同

| 参数 | `_split_wide`（旧） | `_refine_wide_block`（新） | 理由 |
|---|---|---|---|
| 横向留白 | 10px | **3px** | 横向放宽会把隔壁按钮的字重新纳入裁片 → det 又合并（越拆越合） |
| 纵向留白 | 10px | **max(6, 0.35×块高)** | 纵向放宽防上下切掉笔画/标点 |
| 放大倍率 | 固定 2× | 块高<16px 用 3×，否则 2× | 小字需要更高倍率；大块避免无谓开销 |

- 缓存与 `_split_wide` 共用 `_split_cache`，键含 `(origin, pad_x, pad_y, scale, 像素指纹)`
  —— 不同参数不会串用；同块二次精识直接命中缓存（实测 0 额外 OCR）。
- `_is_merged_hit` 必须在 `_narrow_merged` **之前**判断（窄化后 box 已缩到关键字本身，宽度失去意义）。

### 99.3 独立验证

- 桩测 12 项全过：①精确命中零拆分/零精识；②合并块只精识 1 次且子块优先；③一帧多过宽块只拆命中的；
  ④未命中+need_refine=True 兜底全量拆分 2 块；⑤need_refine=False 完全不拆；⑥`_is_merged_hit`
  归一化/宽度门槛；⑦裁片参数（186×34 → 2× 放大 372×68）、二次缓存命中、坐标映射 (107,98)。
- 真实帧冒烟（`debug/_enter_garden_fail.png`，无合并命中）：miss 帧走兜底拆分 4 块（10.41s，与旧行为一致）；
  随后的命中路径全部为帧缓存 0.00s；`need_refine=False` 新增拆分 0。
- 闸门全绿。

### 99.4 生效判据（下一轮）

- `[OCR来源] 拆分` 应从“每帧所有过宽块”降为“仅命中的合并块 + 未命中兜底”；
- 点击后重试次数不应上升（若上升，说明 `_narrow_merged`/定向精识的落点精度不足，需回退该链路）；
- `[OCR健康] 仅子块命中` 仍应为 0（>0 表示确有“只有子块可读”的词，兜底拆分要保留）。
- ⚠ 现有真实帧里没有“合并块被点击”的样本；下一轮需在日志中核对 `_refine_wide_block` 的实际触发与落点。


## 2026-10-21 · O2 判断类惰性拆分 + O4 弹窗优先判据（里程碑 98）

**来源**：用户批准 O2、O4；O6 明确推迟/放弃。

### 98.1 O2：只判存在/计数的调用不再拆分

- **参数链**：`locate/find_text/_ocr_candidates/_ocr_frame_region` 全部新增 `need_refine=True`；
  `False` 时只做全图/区域 OCR，不做过宽块 2× 拆分。区域缓存用 `None` 表示“子块未算”，
  同一裁片后续需要精度时补算一次并写回（与 O1 的惰性策略一致）。
- **改为 False 的调用点**（均只读 blocks、不使用子块）：
  `pollin.has()`（含所有等待探测/可读性检查；`exact=True` 仍保留拆分）、
  `has_reward_popup()`、`wait_text_gone`、`count_text`、`_dump_text` 的页签守卫与行采集、
  `_claim_scroll` 的页签守卫与行采集、`dump_full_frame`（故障存证）、`locate_anchor_offset`、
  `parse_fraction_at`/`parse_count_at`、`if_account_tail`。
- **刻意保持 True 的调用点**：`click_text`/`navigate` 等点击路径、`wait_text` 与 `if_text`
  （它们会把命中点登记为相邻守卫，供下一步点击复用 —— 精度必须保留）、`loop_text` 存在性判定
  （与随后的点击强绑定）、`click_account_tail`（点击点）。
- **理由**：拆分的唯一用途是给**点击**提供精确子块坐标；判断类只需布尔/计数。
  `exact=True` 例外保留：合并块会让 exact 失配，拆分可能是唯一命中途径。

### 98.2 O4：`open_friend_list` 改为「先判弹窗」

- **原判据是反的**（用户 2026-10-20 指出）：弹窗半透明时「社交」**仍然可读**，但点击会被弹窗吞掉；
  原 `if in_garden and not has(社交): escape_overlay` 因此**永远抓不到真正的问题**。
  日志佐证：大量 `点「社交」后未见社交面板(点击被吞)`，而 `[弹窗] 社交不可读` 仅 10 次。
- **新逻辑**：`in_garden` 后先 `eng.has_reward_popup(img)` —— 有弹窗 → `dismiss_reward_popup` 再继续；
  没有弹窗 → 仍保留旧「社交不可读 → escape_overlay」兜底（覆盖面板/其它遮挡）。
- **零额外 OCR**：`has_reward_popup` 在 `in_garden` 已 OCR 过的同一帧上做字符串匹配（帧缓存命中）。

### 98.3 独立验证

- 桩测 9 项全过：O2 五组（全图/区域不拆、同帧补拆一次且不重复、`has` 的 need_refine 传递、
  `has_reward_popup` 不拆）；O4 三组（有弹窗→dismiss 且不进 escape、无弹窗可读→两者都不触发、
  无弹窗不可读→走旧 escape 兜底）。
- 闸门全绿（JSON 15/15、步骤 31 种/246 处/0 未知、语法 8/8）。

### 98.4 生效判据（下一轮）

- `[OCR来源] 拆分` 中 `friend_pollin` 显著下降（其等待/可读性探测全部不再拆分）；
  `[OCR健康] 仅子块命中` 应仍为 0（若 >0，说明判断类确实存在“只有子块可读”的词，需回退该开关）。
- O4：`[列表] 花园画面存在半透明奖励弹窗…` 出现后，`点「社交」后未见社交面板(点击被吞)`
  与 `[弹窗] …清弹层` 的次数应下降。
- O6 推迟/放弃（用户裁定）。


## 2026-10-21 · O1：场景判断不做拆分（惰性拆分）（里程碑 97）

**来源**：O0 基线确认 `judge_scene` 只读 `blocks[0]`、子块从未被使用，却触发整帧所有过宽块的 2× 重识别
（social 单轮拆分 1093s / 占模块 41%）。用户批准实施。

### 97.1 改动（`ocr_engine.py`）

- `_ocr_frame(img, need_split=True)`：`need_split=False` 时只做全图 OCR；帧缓存先存 `(blocks, None)`，
  同一帧后续若需要坐标精度再补算子块并写回缓存 —— **同帧仍只拆一次**。
  补算写回前校验帧指纹，防并发串帧（引擎会被 WebUI 线程调用）。
- `_scene_blocks` 传 `need_split=False`；`find_text`/`_ocr_candidates` 保持默认 True（点击/判断路径不变）。
- 行为语义：`judge_scene` 的判据本就只用合并块，**判定结果零变化**。

### 97.2 独立验证

- 桩测 4 组全过：①`need_split=False` → `split_n=0`、缓存子块为 `None`；②同帧后补拆 1 次并写回、
  第三次调用不重复拆；③`judge_scene` 期间 `need_split=False`；④真实花园帧：场景判断后 `split_n=0`、
  仅 1 次全图 OCR；随后点击路径补拆 4 块（6.11s，即原场景判断路径白白付出的成本）。
- 闸门全绿。

### 97.3 生效判据（下一轮）

- `[OCR来源] 拆分: scene 0`（原应为 200 量级）；`[OCR统计]` 拆分次数/耗时显著下降；
  social 时长预计 −4~8min（取决于 judge-only 帧数）。
- 若同一帧“先场景判断、后点击”，拆分被推迟到点击瞬间：总账不变、峰值后移（已知且可接受）。


## 2026-10-21 · O0：OCR 观测扩展（来源/仅子块命中/拆分缓存/直调）（里程碑 96）

**来源**：social 44min 归因分析发现原 `[OCR统计]` 只有 4 个聚合数，无法回答「这笔 OCR/拆分是谁发起的」；
用户批准先做 O0（纯观测），作为后续 O1–O7 优化的测量基线。

### 96.1 新增内容（`ocr_engine.py`，零判定行为变化）

- **结构**：新增模块级 `_new_ocr_stat()` / `_stat_add()`。计数器在原有 4 项外增加：
  `direct_n/t`（流程外直调 OCR）、`split_cache_hit`（拆分缓存命中，无 OCR）、
  `split_only_hit`（关键词**只在拆分子块里**命中 —— O2 惰性拆分的安全指标）、
  `scene_calls`、`by_src`（kind → 来源 → 次数）。
- **来源归属**：`run_step` 进入时把 `self._ocr_src` 置为步骤类型；`_scene_blocks` 期间临时置 `scene`
  （拆分/全图都能量出「场景判断花了多少」）；pollin 的 [read_page](pollin.py) 与失败诊断改走
  `eng.ocr_direct(img, src=...)`，把原本**完全不计时**的直调 OCR 纳入总账。
- **日志**：模块出口与整轮汇总各增 2 行 ——
  `[OCR来源] 全图: … | 区域: … | 拆分: …`、
  `[OCR健康] 拆分缓存命中 … · 仅子块命中 … · 场景判断 … · 直调 …`。
- **连轮清零**：改用 `_new_ocr_stat()`（含嵌套字典）；原 `dict.fromkeys` 会把 `by_src` 置 0。

### 96.2 独立验证

- `py_compile` + 闸门全绿（JSON 15/15、步骤 31 种/246 处/0 未知、语法 8/8）。
- 桩测 6 组全过：①按步骤类型归属；②`judge_scene` 期间 src=scene 且退出恢复；③仅子块命中计数
  （合并块可命中时不计数）；④拆分来源计数 + 二次拆分缓存命中；⑤`ocr_direct` 归属与恢复、
  模块→整轮累计（嵌套字典正确合并）；⑥整轮清零后全零/空字典。
- 内存：仅新增十几项 `source→int` 小字典（键数=步骤类型数量级），可忽略。

### 96.3 待办

- 下一轮正常运行后读 `[OCR来源]/[OCR健康]`，得到 social 各步骤的**精确** OCR/拆分占比，
  并确认 `仅子块命中` 是否为 0（O2 的开启前提）。
- 里程碑 95（D13/D14a）与本条均**尚未提交**（用户明确「先不提交」）。


## 2026-10-20 · D13「领取成功界面」统一原语 + D14(a) 手账首成功后停止空转（里程碑 95）

**来源**：用户 2026-10-19 裁定（「所有领取奖励逻辑缺少『领取成功』判断，应抽成单独函数/接口」+
「手账点任一已完成任务的领取后全部一并领取」），2026-10-20 用户选定 **D13 方案A + D14 策略(a)**。

### 95.1 D13 方案A：引擎统一原语 `reward_dialog`

- **新增（`ocr_engine.py`）**：
  - `reward_dialog(step)`（公开方法 + 步骤类型 `reward_dialog`）：轮询等弹窗出现（`wait` 秒，0=只判定一次）
    → **标题「恭喜获得」优先点击**（落在弹窗内，无穿透风险）→ 页脚「点击任意处关闭」仅兜底
    → 每次点击后复查，最多 `tries` 次 → 如实打印「见到/未见到/仍关不掉」。
  - `has_reward_popup()` / 私有 `_reward_popup_point()`：供 pollin 守卫复用；常量 `REWARD_TITLE_KW`/`REWARD_FOOTER_KW`。
  - **判据/收尾/上报三统一**：`required=true` 时「未见成功界面」或「仍关不掉」→ `report_failure`（
    这才是「点领取 ok ≠ 真领到」的判断）；`quiet=true` 供「本就可能没有弹窗」的守卫静默。
- **13 处调用点全部替换（flows）**：在线礼包抽奖 ×1、时间礼包 50/30/10 ×3、花灵派对 ×1、奇妙花宝 ×3、
  矿洞每日礼包 ×1、浇水即时/延迟/委托清理 ×3、签到 ×1；`_claim_scroll` 内部弹窗关闭也改调原语。
- **穿透风险清零**：原 10 处「页脚优先/关键字同列（命中顺序不定）」的落点全部改为**标题优先**；
  页脚仅在标题读不到时兜底（矿洞页曾因点页脚穿透误开「我的背包」）。
- **required 口径（防误报）**：只挂「该步执行时确实点过领取按钮」的链路 —— 花灵派对、奇妙花宝、
  矿洞、`_claim_scroll`（点击前 OCR/模板已确认按钮存在）。**时间礼包 3 档刻意 required=false**：
  它与 `og_giftXX` 模板是**同级兄弟**，模板 MISS（已领/未到时长）时该步照样执行，若 required=true
  会把「不可领」记成故障（正是里程碑 80 消噪要避免的）；浇水/抽奖/签到同理用 false。
- **去重**：`pollin.dismiss_reward_popup` 改为委托引擎原语（保留「本就无弹窗=True」的守卫语义），
  删除本地副本与 `REWARD_POPUP_KWS` 常量 —— 原「5 种写法」收敛为 1 个实现。

### 95.2 D14(a)：`claim_scroll` 首成功后不再空转

- **新增参数 `stop_claim_after_first`**（默认 false，不改变其它调用点）：某轮**确认领取成功**
  （原语返回 True，非仅点击）后 —— ①本屏立即停止继续找「领取」（已完成任务一并领取，用户领域知识）；
  ②后续轮次只做「采行 + 滑动到底」，不再扫领取区。**行采集全程保留**（`if_collected`/留档不受影响）。
- 落点：`flow_daily_task.json` 的 ①`daily_tasks` 与 ④`daily_tasks_after` 均开启。
- 未成功前（本屏无「领取」）行为不变：仍逐轮扫描，不会因参数存在而误跳过。

### 95.3 独立验证（不采信提交方，全离线桩测）

- `py_compile`（ocr_engine/pollin）+ 4 个 flow JSON 解析 **全过**；闸门 `check_project.py` **全绿**
  （步骤类型 31 种、246 处、未知 0）。
- 桩测 11 项全过：①无弹窗→False 且 required 登记 1 条；②required=false→零登记；③见到→点 1 次即关；
  ④两次关不掉→False + 登记；⑤`keywords` 把页脚写在前面仍**先问标题**；⑥仅页脚→兜底点击；
  ⑦pollin 守卫「无弹窗=True / 弹窗仍在=False」语义保持；⑧首成功后只点 1 次「领取」；
  ⑨`reward_dialog` 只调 1 次；⑩总 OCR 3 次（第1轮 领取+行、第2轮 仅行）；⑪未开启参数时仍逐轮扫描。
- **边界如实声明**：成功判据仍是 OCR 读到弹窗文字 ⇒ 存在「真领到但 OCR 未读到 → required 误报」的假阴性；
  故 required 仅挂已确认可领的链路。花灵派对礼包弹窗是否属标准奖励弹窗族待实机（C48）。

### 95.4 影响文件与待办

- `ocr_engine.py`（+原语 + `_claim_scroll` 改造）、`pollin.py`（去重委托）、
  `flows/flow_claim.json` / `flow_social.json` / `flow_startup.json` / `flow_daily_task.json`、
  `docs/FLOWS.md`（§1/§4.1.3/§6/§7）、本文件。
- 台账：`_collab/inbox/zcode-developing/D类_日志分诊缺陷清单_20261010.md` D13/D14 标已实施（待实机）。
- **待实机**：C48（各领取点 required 误报率 + 手账首成功后「跳过定位」日志）—— 建议下一轮正常日志分诊核对。


## 2026-10-18 · 故障存证截图重构：磁盘缓存 + 用户决策清理 + 日志归档（里程碑 94，**用户设计**）

**来源**：用户提案并逐轮裁定（2026-10-17~18）——「截图存缓存目录、保存日志时复制到归档文件夹、日志记录文件夹路径与截图对应关系」，
后改为「**不写死上限**，改为服务启动时统计 + 页面首次加载超阈值弹提醒、由用户选清理范围」。**3 文件**：
`ocr_engine.py`（dump_full_frame 重写）+ `webui.py`（缓存/清理/归档/接口）+ `webui.html`（徽标/弹窗/按钮/设置项）+ `data/config.example.json`。

### 94.1 设计（用户定案，逐条落地）

| 用户裁定 | 落地 |
|---|---|
| ①截图**当场同步写盘**、不占运行内存 | `data/fail_cache/<会话戳>/fail_<日期>_<时刻>_<序号>_<slug>.jpg`（会话戳=引擎实例创建时刻 ⇒ 一次服务运行一个目录）。进程内**零图片数据驻留**（只写 index），代价是该点阻塞若干毫秒~百毫秒（全量 OCR 为大头），用户明示接受 |
| ②**不写死上限**、避免落盘路径的统计开销 | dump 路径**无任何大小/张数守卫**；`fail_dump_budget`(20/进程) 与同帧去重维持不变 |
| ③**服务启动统计 + 页面首次加载超阈值弹提醒** | `_status()` 带 `fail_cache{mb,count,sessions,oldest,threshold_mb,exceed,prompt}`；`prompt` 只在**本次会话第一次** status 为 True（服务端记 `_CACHE_PROMPT_PENDING`，刷新页面不重复弹）。阈值 `fail_cache_prompt_mb` 默认 100，**可在 WebUI 改**（已进 set_config 白名单 + POST 路由白名单） |
| ④清理**由用户选粒度**、系统永不自动删 | 弹窗 5 选项：全部 / 清理 30 天前 / 7 天前 / 1 天前 / 暂不。「天数」按**文件名内嵌时间戳**判定（不用 mtime），以**会话目录**为单位整目录清理 |
| ⑤「浏览截图」打开**缓存根目录** | `POST /api/fail_cache_open` → `os.startfile(data/fail_cache)` |
| ⑥「保存日志」时把**缓存目录的截图**复制到归档 | `data/fail_archives/<导出时刻>/<会话戳>/…`（保留会话结构）+ `manifest.txt`（文件名↔中文tag↔时刻）；日志头段写明**归档路径/张数/字节/会话数**，正文 `[故障存证]` 行已自带文件名 ⇒ 天然对应 |
| ⑦「清除日志」同时清截图 + 弹窗文案同步 | `_log_clear` 调 `_fail_cache_clean("all")`；confirm 文案含「同时删除截图缓存 N 张 / X.X MB（存证记录仍保留）」 |
| ⑧跨服务重启**保留**、启动不清 | `_log_reset_history()` **不动**缓存（与日志的"启动即清"哲学**故意不同**：崩溃现场必须留到重启后） |
| ⑨不静默丢失信息/记录 | **元数据墓碑** `data/fail_cache/index.jsonl`：每张图登记 时间/会话/中文tag/文件名/字节/帧指纹/**全量 OCR 文本**；清理只删像素并标 `evicted:true + evicted_at`，**记录永久保留**；归档 manifest 对已删条目标 `← (已淘汰) …不是导出出错`；清理动作写运行日志 |

### 94.2 连带修掉两个既有观察项（里程碑 91/92 登记）

- **O2 修掉**：文件名一律 **ASCII slug**（`未命中→miss`/`等待超时→wait_timeout`/`消失超时→vanish_timeout`，其余非 ASCII→`_`），
  彻底消除 Windows 下 `fail_绛夊緟瓒呮椂___…png` 乱码；中文原文保留在日志与 index/manifest。
- **O3 缓解**：**JPEG(q85)** 替代 PNG ⇒ 单张 ≈8KB~200KB（原 1.3~1.6MB）。
- 旧 `data/collect/fail_*.png`（3 张，乱码名）按用户「删除迁移均可」**删除**（同场景像素已在
  `debug/escape_fail_unknown_scene_*.png` ×13 与 merged 批次 evidence 中留存；其 OCR 文本亦在那两轮的导出日志中）。

### 94.3 主 agent 独立验证（**三层，共 35 项断言全绿**）

| 层 | 手段 | 结果 |
|---|---|---|
| 离线逻辑 | 真实引擎 `dump_full_frame` + 真实 `webui` 函数（桩测） | **17/17**：会话目录+ASCII 名+JPEG、同帧去重、index 含中文 tag/OCR 文本、统计、按会话粒度清最早 N 天、**墓碑 evicted 且记录仍在**、归档含子目录与 manifest（逐张对应 + 已淘汰标注）、全清幂等、**清理后 index 记录全部保留** |
| HTTP 沙箱 | 真实起服务 `--port 8899` 走真实 HTTP | **12/12**：status 暴露 fail_cache 且首次 `prompt=True`、二次 False（刷新不重复弹）、fail_cache_info、清理 7 天不动今日、**保存日志→新建归档目录+头段契约+manifest**、POST 白名单 405 生效、全清删净 |
| 浏览器端到端 | browser 子代理实跑页面 | **6/6**：顶栏「截图缓存 0.9MB」**红色加粗**、弹窗标题/摘要/5 按钮齐全、点「暂不清理」遮罩消失、界面设置项显示 0.5、运行日志右侧三按钮（浏览截图/保存日志/清除日志）、**控制台无 JS 错误** |

- 闸门全绿；`py_compile` 通过；测试残留（config 临时键/测试缓存/测试归档）已全部还原清除。

### 94.4 需要实机/人工的一步（C46）

「浏览截图」按钮的**服务端弹资源管理器**副作用未做自动化（会在用户桌面弹窗）—— 请在 WebUI 点一次确认；
其余行为已由浏览器 E2E 覆盖。**需重启 webui**（引擎 + webui.py 均改）。


## 2026-10-17 · 修复 Bug②/Bug③（`escape_overlay` 误点开面板 → `ensure_home` 未识别分支 12 次空转）（里程碑 93）

**来源**：2026-10-16 运行日志事故链（opencode 的 BUG3 分析报告 + 其 Bug② 提案），**用户 2026-10-17 批准方案**。
单文件 `pollin.py` **+25/−1**，两处改动；**引擎零改动**（`close_dialog` 已支持 `only_types`）。

### 93.1 事故链（主 agent 复核确认）

1. `escape_overlay` 第②步调**全类型** `eng.close_dialog()` → 遍历整个注册表 → 条目 7 `corner_pink_small`
   （专为「在线礼包界面」设计，模板 `close_online_small.png` 仅 17×21）在**好友花园画面**误命中
   `(1097,111)`（L1184/L1196 `选中 …(corner_pink_small)`）→ 该点落在花园横幅上 → **把「在线礼包」面板误打开**。
2. 面板盖住花园 → `open_friend_list` 判「场景未知」→ `ensure_home` **未识别场景分支**只会在右上角角区
   `[0.90,0,1.0,0.16]` 试模板（`close_family 0.705<0.92` / `close_corner_pink 0.647<0.65` 全 MISS）→
   盲点角区中心 `(1216,57)` —— 而**面板真关闭钮 (1105,97) 在角区之外**且需标题锚点 → 12 次空转 ≈4.5min
   → 「连续 3 页无法回到好友列表」→ 采粉类别中止。
3. **同轮 energy 用一次 `close_dialog`（锚点档）即关掉该面板** ⇒ 是**选型**缺口，非引擎能力缺失。

### 93.2 改动（`pollin.py`）

- **改动 A（Bug②）**：`escape_overlay` 第②步 → `eng.close_dialog(only_types=["anchor_color"])`。
  锚点档**须 OCR 读到面板标题才动作** → 花园画面无「跳转页签/提示/在线礼包」标题时**零动作**；
  读不到标题 → **如实返回 False**（不伪装成功），交上层。第①步 `dismiss_reward_popup` 不变。
- **改动 B（Bug③）**：`ensure_home` 未识别场景分支在角区档**之前**插入锚点档：
  `close_dialog(only_types=["anchor_color"])` + `wait_screen_change` 复核 → 画面真变才 `continue`（stale 归零）；
  不动作/无变化则**落回存量角区档**；**放弃阈值「连续 2 次」不变**、`click_top_right_close` 行为不变。
- **不动**：`close_buttons.json`（阈值禁盲改，D5/R3）、`escape_overlay` 第①步、引擎。

### 93.3 主 agent 独立离线验证（**8/8 通过**）

| # | 验证 | 结果 |
|---|---|---|
| A | **纯花园帧** `debug/_enter_garden_fail.png`（真实无面板画面） | 锚点档 **0 候选** ⇒ 改动**零误点风险**；**角区档有 2 个候选 (1230,45)/(1143,121)** ⇒ **Bug② 误点源实证** |
| B | **13 张面板存证帧** `debug/escape_fail_unknown_scene_*.png` | 锚点档 **13/13 精确命中真钮 (1105,97)** ⇒ 改动 B **一次即可关掉**，不必 26 次盲点 |
| C | 桩测（主仓库真实 `pollin` 代码） | 第②步只传 `anchor_color`；社交不可读→如实 `False`；锚点档成功→**全程不调角区档(ctrc=0)**；锚点档无候选→落回角区档且放弃阈值仍为 2 |
| — | `py_compile` + 闸门 | ✅ 全绿（JSON 15/15、30 种步骤/272 处/未知 0、语法 8/8） |

### 93.4 台账 / 归档 / 待办

- D 类：**D10/D11 → ✅ 已修（里程碑 93）**（工作项由 opencode 提案、主 agent 实施）；
  **D12 = 方向 B 登记为待办**（用户 2026-10-17 裁定：写入待办、另立批次）——引擎级统一退出链
  （锚点档→角区档→盲点档→放弃）+ `close_dialog` 用 `self._scene` 门控注册表条目
  （**已读码核实 L1913-1917：现只按 `only_types` 过滤、从不看 `scene` 字段** ⇒ 这是本次误命中的直接根源）。
- C 类：新增 **C45**（复现该面板态验收：未识别分支一次性关掉、花园画面零误点）。
- 通报：`_collab/审阅通报.md` 追加「2026-10-17（里程碑 93）」节。
- **生效：需重启 webui**（`pollin.py` 属运行期模块）。

### 93.5 ⚠ 顺带纠正 BUG3 的一处前提错误（已入通报）

BUG3 §6 建议「用 13 张存证帧验证**花园画面**下调 `anchor_color` 应 0 动作」——但实测那 13 张**其实是
「面板已盖在花园上」**的画面（锚点可读、真钮可定位），**与其自身 §7「首张即面板全貌，含真关闭钮 (1105,97)」
自相矛盾**。真正的纯花园帧是 `debug/_enter_garden_fail.png`；**用它才同时验出「零动作」与「角区档误点源」**。
（教训：验证用的样本必须先**自证其分类**，不能采信报告里对样本画面的描述 —— 对应通报 R2/R7。）


## 2026-10-17 · 合并协作区 opencode-20261017-1（`_last_dump` 每轮覆盖 → 每日任务点赞被误跳过）（里程碑 92）

**来源**：`_collab/inbox/opencode-20261017-1` —— **新协作 agent `opencode` 首批**（已完成其在
`_coagent/README.md` §3 的登记：`_coagent/FAA_basis-opencode/`）。针对 2026-10-16 运行日志
（`faa_log_20261016_213116.txt`）的 Bug①。**1 个代码修复 + 1 份分析报告（纯文档）+ 1 条观察项**。
不改 flow/JSON/阈值/等待/坐标，**不动 `pollin.py`**。

### 92.1 Bug①（已合并）：`_last_dump` 每轮覆盖 → 点赞门槛查不到行 → 点赞被跳过

- **缺陷**：`_last_dump[label]` 原在**每轮覆盖**，滚动采集扫到底后**只留末屏行**；`if_collected`
  （每日任务点赞门槛）查「献上点赞」行查不到 → 走 else → **社区点赞被跳过**（2026-10-16 实锤：
  8 轮曾采到「为精美搭配献上点赞吧=0/2」，门控仍判「命中行=None」，该日点赞任务完全未执行）。
- **修复**（`ocr_engine.py` +33/−5，净 +28 行）：新增 `_merge_rows(acc, rows)`（按 `(desc, progress)`
  **去重、先见先留、保序**）；`_dump_text`/`_claim_scroll` 在**调用开头重置** `_last_dump[label]` 为
  本次累计列表，轮间并入各屏行；轮小结日志追加「 (累计 N)」。**`_write_collect` 留档仍按每屏原样**（未变）。
- **附带收益**：该「调用开头重置」同时消除了里程碑 90 登记的 **C42**（跨次调用残留）→ **C42 结案**。

### 92.2 主 agent 独立复验（不采信其自带「同逻辑复演」脚本）

提交方提供的 `bug1_replay_merge_rows.py` 是**自实现同逻辑模拟**（不加载引擎），故主 agent 改用
**主仓库真实引擎代码**驱动 2026-10-16 **真实留档**（`data/collect/daily_tasks.jsonl`，8 轮 23 行）复验：

| 项 | 结果 |
|---|---|
| 真实 `_merge_rows`（8 轮） | 累计 **17 行**（各屏合计 23 → 去重 17）；**无重复**、**先见序稳定**（T1–T3 全过） |
| 真实 `_if_collected`（累计 17 行） | `命中行=0/2 条件'a<b' -> TRUE`（**放行社区点赞**） |
| 对照：仅末屏 3 行（旧行为） | `命中行=None -> FALSE`（**复现缺陷**，与 10-16 日志行为一致） |
| 重置语义（静态） | 两处采集均在调用开头 `= acc_rows`（新列表），旧写法 `= rows` 已删 |
| 基线/提交版核对 | 基线 `cdeabca2…`/176133B/3157 行/LF 与其声明**完全一致**；提交版 `bc39d5ae…`/178453B/3185 行/LF 一致 |
| 落位 | 字节级一致；`py_compile` 通过；闸门全绿（JSON 15/15、30 种步骤/272 处/未知 0、语法 8/8） |

### 92.3 提交质量评价（对照《审阅通报》R1–R9）

**本批是迄今最合规的一批**：R1 零点击零坐标、R2 未加界面断言、R3 未动等待阈值、R4 作用域写出且与实现一致、
R5 自述与内容一致、**R6 `files/` 整文件**（diff 仅作 evidence）、R7 基线 md5/size/行数/EOL 可核验且路径前缀
= 仓库根、R8 根因由真实留档可复现、R9 无结论对冲 + 主动声明「未做实机验证」。**已作为提交范本写入通报。**

### 92.4 主 agent 另外登记的观察项（另立批次处置，本批不动）

- **O2 · 里程碑 91 的 `dump_full_frame` 文件名在 Windows 乱码**：现网 `data/collect/` 实见
  `fail_绛夊緟瓒呮椂___绀句氦____…png`（tag 中文被 `cv2.imwrite` 路径编码破坏）→ 排查不便（功能仍可用）。
  建议：tag 非 ASCII 统一替换为 `_`，或改 `cv2.imencode` + `write_bytes`。**→ ✅ 里程碑 94 已结案**（ASCII slug + tofile）。
- **O3 · 单张 PNG 1.3–1.6MB**（现网 3 张 ≈4.4MB；预算 20/进程 ⇒ 最坏 ≈30MB）→ 可接受，建议后续评估降采样/JPEG。
  **→ ✅ 里程碑 94 已结案**（改 JPEG(q85) + 缓存由用户决策清理，不再无上限累积）。
- **O1（提交方主动声明）**：`_merge_rows` 去重键 `(desc, progress)` 全串相等 → OCR 轻微变体（尾标点/近形字）
  可能重复入列；对现有点赞门槛无影响（先见序取第一条）；若后续有「按行计数」用途再定模糊归并。**认可，暂不处理**。

### 92.5 本批未含的提案（待用户裁决，材料已归档）

- **Bug②**：`pollin.py::escape_overlay` 第②步 → `close_dialog(only_types=["anchor_color"])`
  （**已核实引擎 `close_dialog` 支持 `only_types` 参数**）。
- **Bug③**：`ensure_home`「未识别场景」分支只在右上角角区试模板，而「在线礼包」面板真关闭钮 `(1105,97)`
  在角区外且需标题锚点 → 12 次空转 ≈4.5 分钟直至采粉类别中止（同轮 energy 一次 `close_dialog` 即成功，
  证明是**选型**问题而非能力缺失）。
- ⚠ **诚实披露（主 agent 自查）**：2026-10-16 事故链中把「在线礼包」面板**误打开**的两次误点
  （`corner_pink_small -> 1097,111`）源自 `escape_overlay` **第②步 `eng.close_dialog()`**，即
  **里程碑 91 主 agent 修订引入的路径**（原版盲点虽违反规则 6 但落在空白处）。修订本身仍必要，
  副作用在**模板选型**；已登记 **D11**，**本批未擅自改动**（会影响 `ensure_home` 等共用调用点）。

### 92.6 台账 / 归档

- 归档：`opencode-20261017-1` → `_collab/merged/`（含 BUG3 报告与 evidence）。
- D 类：新增 **D10**（ensure_home 未识别分支选型）/ **D11**（escape_overlay 第②步模板选型）。
- C 类：**C42 结案**（作用域改单次调用）；新增 **C44**（点赞门槛修复实机验收）。
- 通报：`_collab/审阅通报.md` 追加「2026-10-17（里程碑 92）」节（含 R1–R9 逐项对照 + O2/O3 + 待裁决）。
- 生效：**需重启 webui**（引擎改动）。


## 2026-10-14 · 合并 2026-10-14 运行日志四批修复（codeart 采粉补丁 + officeAce flow/引擎；**初步修复**，主 agent 三处修订）（里程碑 91）

> **性质声明（用户告知，已核实）**：本批是针对 `faa_log_20261014_171416.txt`（31m02s / ok=3 fail=2）的
> **初步（未完成）修复**；用户同时提示「质量较差，需严格审核与既有理念/规则的差异」。主 agent 逐项复核后
> **合并可用部分、修订 3 处违规/错误、退回 0 处**，并在下方如实列出未决项。

**来源四批**：`codeart-20261014-log-analysis`（纯分诊）／`codeart-20261014-pollin-popup-fix`（`pollin.py` 补丁）／
`officeAce-20261014-log-analysis`（分诊 + `dump_full_frame` 引擎补丁）／`officeAce-20261014-bugfix-2`（两份 flow 补丁）。

### 91.1 已合并内容

| 文件 | 改动 | 来源 |
|---|---|---|
| `pollin.py` | 新增 `dismiss_reward_popup`（**OCR 定位弹窗文字后点其自身**：标题「恭喜获得」优先、页脚「点击任意处关闭」兜底）+ `escape_overlay` + `BOTTOM_BAR_REGION`；`collect_one` 尾部**补关采粉奖励弹窗**、收菜单改 `locate(exact=True, region_rel=BOTTOM_BAR_REGION)`；`open_friend_list` 回合开头加「弹层残留」守卫 | codeart |
| `ocr_engine.py` | 新增 `dump_full_frame`（**故障现场存证**：离散错误点全量 OCR + 存 PNG 到 `data/collect/fail_*.png`；预算 20 + (tag,帧指纹) 去重；纯观测）— 用户明确要求 | officeAce |
| `flows/flow_daily_task.json` | 手账入口 ①/④ 由单次 `click_text['手账']` 改为 `retry_loop(max_rounds=3, do[click_text mark], fail_do[close_dialog])` | officeAce F1 |
| `flows/flow_energy.json` | 收尾第 1 轮 close 后补 `if_text['闪耀变身','星光偶像'] → close_dialog`（**主 agent 加 region 限定**） | officeAce F2 |
| `data/config.example.json` | `_comment` 补 `fail_dump_budget` 说明（未新增键，零行为变化） | 主 agent |

### 91.2 缺陷与证据（一手日志复核确认）

- **收菜单点击越界（真缺陷，已修）**：L245 `[OCR命中]['快捷操作'] -> 883,773 命中块文字'快捷操作种植箱'`
  —— 合并块取中心落在**屏高 720 之外**，菜单实际没收起；同模块 `click_btn_fine` 在同帧能取到正确 (882,685)。
  `exact=True + 底栏 region` 双保险修正（与既有「同屏多含关键字块用 exact」范式一致）。
- **采粉后奖励弹窗确实在屏（已修缓解）**：L290 `⚠ 区域外含同字块: 好希望点击任意处关闭@0.89(661,675)`；
  L250/265/284/289 好友钮区实读 `白色夹竹桃花粉白色铁@0.91(424,496)`（弹层内容压住该区）。
- **E1 energy 误报（已缓解）**：L696-705 首轮三模板全 MISS → corner 兜底点 (1245,26) 无效 → 画面未变 →
  `wait_text['社交','家园','仙境花园']` 5s 超时 + `[失败]`；L715-720 第 2 轮 `close_corner_pink 0.850` 才关掉。
  注：**根因是关钮阈值零余量（T1/D5）而非「嵌套二层」**——首轮并非"只关了一层"，而是**什么都没关掉**。
- **daily 首跑软失败真因（新登记 D9）**：L994-996 `[主界面] 已在自己家园主界面` + `ensure_home -> ok`，
  而**同帧实读 `云帆帆雨雨@0.83(639,217)` = 好友花园** → 在**错误界面**点「手账」→ 手账界面 16 次 MISS。
  即 **`ensure_home` 误判**，不是「手账 OCR 低分/无重试」单一说。

### 91.3 主 agent 修订（3 处，均已在文件内注明 + 里程碑留痕）

1. **`escape_overlay` 写死坐标盲点击 —— 违反用户 2026-10-04 硬规则 6**
   原 `eng.click_abs(int(0.5*w), int(0.22*h))` 是「相对坐标盲点画面空白处」，规则 6 原文明确涵盖相对坐标；
   且其 REPORT §8 自称「未硬编码任何游戏坐标」，属**不成立的合规声明**。已改为**合规原语链**：
   ① `dismiss_reward_popup`（OCR 定位弹窗文字→点该文字自身坐标）② 仍不可读退 `eng.close_dialog()`
   （引擎既有机制）。本函数**不再自带任何坐标**；AST 复核两个新函数体内零写死坐标。
2. **F2 前提与日志不符**：其声称「户外主界面不含『闪耀变身』，不会误触发」——但**同一份日志**导航段
   L613/614 在主/家园界面读到 `[OCR命中]['闪耀变身'] -> 134,449`（活动入口图标）。无区域限制时，
   归位后可能被该入口误触发**第二次 close_dialog**。已加 `region_rel=[0,0,0.22,0.14]`（活动页左上标题区；
   实读 `闪耀变身@(67,26)`/`星光偶像@(70,28)` 均落此区，入口 @(134,449) y=0.62 被排除）。
3. **fail_dump 预算语义文档不符实**：文档称「每轮预算」，实现是 `__init__` 设值、**从不重置**（引擎单例 ⇒
   实际跨轮累计）。已在代码注释如实标注当前为进程级（上限 20），并提示若需每轮重置可在 `run_daily` 加一行。

### 91.4 格式违规点名（`_collab/README.md` §3）

- 两家**均以 `changes/` 代替规定目录 `files/`**；`officeAce-20261014-bugfix-2` 与
  `officeAce-20261014-log-analysis` **只给 diff、无整文件**（§3 要求 `files/` 放拟合并文件）。
  本次主 agent 以 `git -c core.autocrlf=false apply` 落位（三份均 `--check` exit 0、应用后 JSON/编译通过），
  但**后续批次请按 §3 出 `files/`**（否则合并侧无法用现有流程核对）。
- `officeAce-20261014-log-analysis/REPORT.md` 首行自称「**不含任何代码改动**」，而该批实际携带
  `changes/ocr_engine.fail_dump.diff`（引擎补丁）——**批次自述与内容不符**。
- codeart 的 `pollin.py.diff` 路径前缀为 `a/FlowerAutoAssistant/pollin.py`（比仓库根多一层），
  其 `apply --check` 通过的环境无法复现；本次改用**整文件落位**并独立核对（基线 md5 与其声明
  `d5438b33…` **完全一致**，落位后 md5 `904d0a46…` 与其声明一致，字节级比对通过）。

### 91.5 主 agent 独立复验

- **基线核对**：主仓库 `pollin.py` md5 = `d5438b33d757af0d04b62dec7b986b41`（与其声明一致）；
  独立逐 hunk diff（4 opcode，内容与其 3 hunk 等价）；`changes/pollin.py` 无 CR、UTF-8。
- **静态（AST）**：`dismiss_reward_popup`/`escape_overlay` 函数体内**无含乘法的算式坐标、无纯数字坐标、
  无 fallback_rel/click_rel**（修订后）。
- **桩测 5/5 PASS（主 agent 自建）**：①有弹窗（标题可读）→ 点 1 次、坐标为 OCR 命中的 (640,171)、返回 True；
  ②无弹窗 → 零点击返回 True；③标题不可读 → 退页脚兜底（2 次点击）且关不掉时**如实 False**；
  ④`escape_overlay` 修订后所有点击**均来自 OCR 定位**、清不掉时退 `close_dialog` 兜底、仍不可读如实 False；
  ⑤「社交」可读 → 立即 True、零点击零 close_dialog。
- **引擎**：`dump_full_frame` 1 定义 + 4 调用点；走 `_ocr_frame`（**帧缓存复用，同帧不增加全量 OCR**）；
  纯观测不改判定路径（已读码确认调用点均在失败分支尾部）。
- **闸门**：`check_project.py` 全绿（JSON 15/15、**步骤类型 30 种 / 272 处 / 未知 0**、语法 8/8）；
  `py_compile` 通过（`ocr_engine.py` / `pollin.py`）；两份 flow + config.example JSON 可解析。

### 91.6 未决项（如实列出，需用户裁决 / 实机）

1. **D1 根因仍未定罪**（**首要**）：codeart「奖励弹窗遮挡「社交」」 vs officeAce「好友花园本无可定位的
   「社交」」，**两侧均有日志支撑**（L290 弹窗在屏 / L254+258 同帧底栏 8 词全可读而「社交」0 命中）。
   主 agent 复核认为二者非互斥（居中弹层恰可解释），但**无法排除「花园底栏本无社交」**。
   ⇒ **定罪实验仍是根治闸门**：复跑采粉到「点社交」处截图跑 `ocr_engine.py --ocr-screen`；
   在屏读不出=遮挡（已缓解）；不在屏=**须回头修订 2026-10-05「按钮一致」裁定**。
2. **待裁决（2 项紧迫）**：①是否允许 3 次 attempt 全败后 `ensure_home()` 再开列表（与 2026-10-05
   「不做先回家再开」潜在冲突，建议先做定罪实验）；②是否修订 2026-10-05「好友家园与自己家园按钮一致」。
3. **D3 根治候选**：energy 收尾那个 `wait_text['社交','家园','仙境花园']` 是**结果被丢弃的纯等待**
   （紧随 `if_text`+`if_scene` 已做判定），且「社交」在自家家园也常读不到 ⇒ 建议改 `wait_scene 家园界面`
   或去掉该纯等待（避免 5–8s 空等 + 误报）；本次 F2 的 `wait_text 5→8s` **与里程碑 82「纯等待时钟收紧
   （15s→5s）取向相反**，已保留但建议实机后回收为 5s。
4. **D9（新）**：`ensure_home` 在好友花园误判「已在自己家园主界面」——与 D1/D4 同源（自家 vs 好友花园不可分）。
5. **D5/T1 + D4/S2**：关钮阈值（真命中 0.850 vs 未命中 0.838，**间隔仅 0.012**，无样本禁改）与
   「自己家园」锚点（「勇气国花园」本轮 25/25 MISS）均需实机采样。
6. **D8/N1**：`log_triage.py` 的 `timing` 档在本轮**两批均报完全失效**；`_dev/` 走主仓库流程，**主 agent 承接**。
7. F1 手账 `retry_loop` 属**缓解**：D9 未修前，入口点错界面的问题仍在（重试只是多给几次机会）。

### 91.7 归档 / 台账

- 归档：四批 → `_collab/merged/`；`codeart-20261014-log-analysis` 为纯分诊（无代码）随批归档。
- 台账：D 类 **D1/D3 更新为「部分缓解」+ 新增 D9 + 新增「未决冲突」节 + 待裁决收敛为 2 项紧迫**；
  C 类新增 **C43**（本批实机验收 5 条，含故障存证）。
- 生效：**需重启 webui**（引擎 + `pollin.py` 改动）。
- **发布《审阅通报》**（用户指令「整理为文档，发包告知各协作 agent」）：新建 **`_collab/审阅通报.md`**
  （主 agent 维护的常驻文档，按批次追加）——内容=本次 9 条**必须避免的写法**（R1 违规盲点击…R9 结论对冲须给
  判别实验，逐条附日志证据行号）+ 4 条**值得沿用的正例** + 主 agent 3 处修订表 + 未决项分工 + 8 条
  **提交前自检新增项**。入口已挂两处：`_collab/README.md` §2（目录树 + 说明）、
  `_coagent/协作agent通用提示词.md` §四 上手顺序（列为第 2 必读）。


## 2026-10-14 · 合并协作区 zcode-20261012-2/-3（每日任务/手账 v1 采集 + v2 四步闭环 + 社区点赞迁移）（里程碑 90）

**来源**：`_collab/inbox/zcode-20261012-2`（v1：`dump_text` 步骤 + 采集流程 + 2 模板）与
`zcode-20261012-3`（累积版：v2 四步闭环 + 点赞迁移，含 -2 全部引擎内容）。**合并 = -3 全部 7 文件 +
-2 独有 2 模板 PNG**（-3 的引擎/流程覆盖 -2，但 -3 流程引用 -2 交付的 `handbook_close.png`，须一并落位）。
基于 2026-10-12 实机侦察 v1-v12（用户全程协作勘误：任务总数 14、滑动 700ms/0.25-0.30、坑#1-#6 逐条确认）。

### 90.1 引擎新增（+249/−0，3 hunk 纯插入；含 -2 的 +108 与 -3 增量）

- `dump_text`（v1）：区域 OCR 采集 → 行分组 `_group_task_rows`（`(a/b)` 进度块向上 Δy∈[0.01,0.09] 配对
  最近描述块，desc 去装饰前缀）→ `[采集]` 日志 + 追加 `data/collect/<save>.jsonl`；可选滚动采集
  （页签守卫在 `tab_region_rel` 小区域独立检测；行分组指纹连续两屏一致=到底）；`max_rounds` 如实登记。
- `claim_scroll`（v2）：每屏点尽「领取」（OCR 实时定位，`max_claim_per_screen=8`）→ 关奖励弹窗
  （「点击任意处关闭」优先，全图 OCR）→ 上滑；同屏采集+领取一趟完成，写 `_last_dump` 供 `if_collected`。
- `if_collected`（v2）：按 label 查 `_last_dump` 行分组，desc 关键字找行、进度 `(a/b)` 求条件
  （**白名单映射，无 eval**）；行缺失/无进度 → else。
- `_write_collect`：dump_text/claim_scroll 共用留档抽取。滑动 700ms/0.25 为用户裁定（规则 6 手势边界沿用）。

### 90.2 流程/编排/资源（用户三项决策落地）

- **flow_daily_task.json**：v2 四步闭环（①开手账 claim_scroll 领+采 → ②`if_collected` 判断 →
  ③`community_like` 完成剩余 → ④二次 claim_scroll 留档 daily_tasks_after）；**范围红线：只点「领取」
  与弹窗关闭词**，不点「前往/交付」，神秘订单不展开。
- **flow_social.json**：4.3 社区点赞段移除（description 同步「已迁移」；if_config 键余 5 个）。
- **daily.json**：`claim` 与 `daily` **交换**（每日任务倒数第二；用户裁定：其它模块顺带完成任务减小判断量）。
- **scenes.json**：新增「手账界面」（锚点 `我的秘密手账|MIMISHOUZHANG` 且任一特征
  `神秘订单|月活跃度奖励|每日任务|每B任务`——艺术字「日」常被读成「B」）。
- **webui.py**：⚙ 开关 `enable_like` 自 social 迁至 **daily 面板**（键名不变；`set_config` 白名单不受影响）。
- **community_like.py**：`ENTER_WAIT` 5→10（见 90.4 追认项）。
- **2 新模板**：`handbook_close.png`（44×44 ✕，region+0.95 双防线）；`done_stamp.png`（64×44 已完成斜章，
  有章 0.9992-1.0/无章地板 0.9940，阈值 0.998 零误报；**备用未接线**——门槛判据定为 `(n/m)` 进度，
  与斜章 OCR 漏读解耦）。

### 90.3 主 agent 独立复验

- **落位保真**：9 文件与交付副本字节级一致（-2 模板 2 + -3 全部 7）；独立逐行 diff（engine 3 hunk +249/−0、
  webui 2 hunk +7/−1、community_like 1 hunk +3/−1、daily_task 重写、social −10、daily 换序、scenes +7）；
  UTF-8 无 BOM、LF（`\r`=0）；批内无杂物。
- **累计性**：-3 引擎含 `_group_task_rows`/`_dump_text`/`dump_text` 分派（-2 全部）**且含里程碑 88 的
  `dict.fromkeys` 修订**（基线正确，无覆盖回退）；-2→-3 增量 diff 与 REPORT 逐项吻合（`_last_dump` +
  `_write_collect` 抽取 + `_claim_scroll` + `_if_collected` + 2 分派，无外溢）。
- **提交方测试重定向主仓库后复跑**：`test_dump_text.py` **6/6 PASS**、`test_v2_daily.py` **4/4 PASS**
  （T4 结构断言改为**直接读主仓库已落位 flows** —— 比读交付副本更强的断言）；测试 jsonl 落临时沙箱，
  不污染主仓库 `data/`。
- **结构核对**：v2 步骤序列 18 步（两段 claim_scroll 夹 if_collected/community_like）；flow_social 已无
  `community_like` 步骤、if_config 键=5；daily 顺序 `…claim→daily→idle`；webui social 面板无
  `enable_like`、daily 面板有、白名单仍在；`enable_like` 用 `value:true`——现网 config **含该键**（false），
  无里程碑 87 类缺键风险（缺键→FALSE=跳过，亦符合「默认关」语义，无修订必要）。
- **闸门**：全绿（JSON 15/15、**步骤类型 30 种 / 266 处 / 未知 0**——新增 dump_text/claim_scroll/if_collected
  均被白名单识别、语法 8/8）；3 py 编译通过；`data/collect` 运行期产物已被 `.gitignore data/*` 覆盖。

### 90.4 提请用户追认 / 已知边界

- **`ENTER_WAIT` 5→10s**：修订了 2026-10-05 用户定值（15s→5s）。实机证据：v10 首次真机 5s 时社区页未
  渲染完→超时误判未进入→逃回重试循环；v11 改 10s 后全流程通过（entered=True liked=2）。10s 与
  startup/进花园档位一致。**提交方提请追认，主 agent 认可证据、代为合并**——如不同意请指出，回退只需改一个常量。
- **`_last_dump` 跨轮残留边界**：引擎内存不随模块结束清空——若第①步 claim_scroll 首轮即被页签守卫拦截
  （未写入），第②步 `if_collected` 会读到上一轮旧行（最坏多跑/少跑一次点赞判定）。已登记 C42 观察，
  如实机复现再评估「模块入口清空」。
- `done_stamp.png` 备用未接线；神秘订单/活跃度轨道未展开（日志如实可见）。

### 90.5 文档同步与台账

- FLOWS.md：§0 编排顺序 + 交换理由；§4.3 迁移通告；**§6 每日任务整节重写**（v2 闭环/新步骤/新场景/新模板/
  边界登记）。
- `zcode-developing/C类` 新增 **C41**（每日任务 v2 冒烟）与 **C42**（`_last_dump` 残留观察）。
- 归档：-20261012-2 / -20261012-3 → `_collab/merged/`。
- 生效：**需重启 webui**（引擎/webui 改动）；新 `dump_text`/`claim_scroll`/`if_collected` 步骤类型随引擎生效。


## 2026-10-12 · 合并协作区 zcode-20261012-1（ui_build 版本戳 + 页面过期横幅 + 关服后豁免关闭确认）（里程碑 89）

**来源**：`_collab/inbox/zcode-20261012-1`。响应两个用户反馈：①「关闭页面确认」在使用界面不弹；
②「关闭服务」确认成功后关标签页仍弹确认（重复提醒）。**2 个文件**：`webui.py`（+18/−0）、`webui.html`（+34/−2）。
**纯前端+WebUI 后端批**，引擎/flows 零改动；合并后**需重启 webui**。

### 89.1 问题①：根因是「页面代际差异」，本批根治其载体

- **诊断结论（提交方，主 agent 认可）**：`beforeunload` 是 window 级唯一监听（与使用/测试视图无关），
  `confirmPageClose` 初始 true、服务端缺省 true、现网 config 顶层亦 true → **当前代码本身无缺陷**。
  不弹的那次关闭发生在**「webui 重启前就已打开、未刷新」的旧标签页**上（旧版语义=仅流程运行中才确认，
  不弹的时刻恰是流程结束后的空闲态）。用户能点到「关闭页面时弹出确认」开关，说明操作时页面已是新代码
  ——「切开关才恢复」是页面代际差异的表观。
- **载体根治**：webui.html 的 **mtime_ns 即版本戳**（单次 stat，无需人工维护版本号）。
  - `webui.py`：新增 `_ui_build()`（异常容忍→`""`）；`/api/status` 增 `ui_build`；
    `_serve_page()` 用 `body.replace(b"__UI_BUILD__", …)` 注入页面「出生版本」。
  - `webui.html`：`<head>` 注入 `<meta name="ui-build" content="__UI_BUILD__">`；顶层 `MY_UI_BUILD`；
    `refreshStatus()` 比对 `s.ui_build !== MY_UI_BUILD` → 顶部琥珀色横幅 + **[立即刷新]** 按钮。
    **只提示不强刷**（流程运行中用户可能正盯实时画面/日志）；横幅出现后不消失。
- 效果：无论「升级后重启」还是「html 被原地修改」，旧页面都在一个轮询周期（1.5s）内自查并提示；
  后台标签页因 visibilitychange 暂停轮询，回前台即出现。

### 89.2 问题②：关服后豁免关闭确认

- `beforeunload` 条件改为 `if(!shutdownDone && (runningFlag || confirmPageClose))`；
  `shutdownDone` **只在 `/api/shutdown` 请求成功返回后**置位（try 内、alert 之前）——请求失败（catch）
  不置位，服务可能仍在运行，照常确认，**不牺牲稳健性**；置位后页面已被整页替换为「服务已关闭」终态页，
  无可丢失信息，豁免安全；刷新/重开后自动复位（页面实例级）。

### 89.3 主 agent 独立复验（HTTP 沙箱 + 真实浏览器双轨）

- **落位保真**：2 文件与交付副本**字节级一致**；独立逐行 diff（webui.py 3 hunk +18/−0；webui.html 9 hunk +34/−2）；
  UTF-8 无 BOM、LF（`\r`=0）。
- **关键点读码核查**：①`_serve_page` 的 `Content-Length` 在 **replace 之后**按 `len(body)` 计算
  （版本戳比占位符长约 7 字节，顺序错会截断整页 —— 此处正确）；②`__UI_BUILD__` 在 html 中**仅出现 1 次**；
  ③`_serve_page` 只服务 `/`，`/tpltool` 走 `_serve_tpl_page` **未被改动**；
  ④`_ui_build()` 缺文件返回 `""` 且前端有 `MY_UI_BUILD &&` 守卫 → **不会误弹横幅**（file:// 直开也不误报）；
  ⑤`shutdownDone = true` 位于 `await api(...)` 成功之后、catch 之外 ✓。
- **主 agent 自建 HTTP 沙箱断言（9/9 通过）**：GET / 整页可读（Content-Length 与替换后长度一致）、
  占位符零残留、meta 为 ≥16 位数字、`/api/status.ui_build == meta`、同页重复请求版本戳稳定、
  **变更 mtime 后 `/api/status.ui_build` 变化（旧页面据此检出）**、刷新后新页 meta 为新戳、
  `confirm_page_close`/`current_module` 字段仍在（**里程碑 87 未回归**）。
- **真实浏览器端到端（主 agent 用 browser 子代理实跑，最强制证据）**：
  沙箱服务 + 「首次加载后 12s 自动变更 mtime」→ **加载瞬间无横幅 → 页面不刷新、等待后横幅自动出现**
  （文字「⚠ 服务端页面已更新，当前页面是旧版本 …」+「立即刷新」按钮，样式琥珀色）→ **点击后横幅消失、
  页面确认重载（navigation type=reload）、各分区正常渲染**。→ 本批核心用户可见行为**已独立实证**。
- **⚠ 主 agent 修订（1 处，仅注释、零行为影响）**：`shutdownDone` 旁注释写「beforeunload 监听先于本声明注册」，
  实为**声明在前、注册在后**（无论哪种都无 TDZ 问题）→ 已更正注释，避免未来读者据此误判。
- **闸门**：`tools/check_project.py` 全绿退出码 0；`py_compile webui.py` 通过。

### 89.4 生效方式 / 边界（提交方诚实声明，主 agent 确认）

- **需重启 webui**（webui.py 改动）；**合并前就已打开的旧页面没有检测代码**（它不认识版本戳）——
  重启后请**手动 F5 一次**，之后打开的所有页面才被版本戳机制接管（一次性过渡动作）。
- 原生 `beforeunload` 弹窗观感/文案无法自动化验证（浏览器固定文案，与 -3 同一限制）→ 人工验收（C40）。
- 仅 `webui.py` 更新而 html 未变时版本戳不变 → 不弹横幅（页面 JS 本就没变，属设计取舍）；
  `tpltool.html` 未加版本戳（模板标注工具，改动面另算）。

### 89.5 台账与归档

- 归档：-20261012-1 → `_collab/merged/`。
- `zcode-developing/C类` 新增 **C40**（本批人工验收 4 步：旧页横幅 / 关闭确认 / 关服豁免 / 开关不干扰）。
- `docs/FLOWS.md` 无需改（无流程改动）；WebUI 相关文档惯例记于 PROGRESS。


## 2026-10-11 · 合并协作区 zcode-20261011-4（性能批C：区域化 OCR + 模块级 OCR 计时汇总）（里程碑 88）

**来源**：`_collab/inbox/zcode-20261011-4`（用户已批准批C 开工；**外扩 pad 用纯比例，region 宽/高各 5%**，
不用固定像素）。**2 个文件**：`ocr_engine.py`（+212/−54，21 处 hunk）、`data/config.example.json`（+`region_ocr`）。
**纯引擎批**，flows/webui 零改动；**合并后需重启 webui**。

### 88.1 批C-① 区域化 OCR（`region_ocr` 开关，默认 true）

- 判定入口新增 `_ocr_candidates(img, region_rel)`：带 `region_rel` 且**区域面积 ≤40% 全图**时走
  `_ocr_frame_region`（只 OCR 裁片，**外扩 region 宽/高各 5%**，`max(1, int(rw*0.05))`，clamp 图界）→
  坐标按**当次 origin** 映射回全图；否则回落全图 `_ocr_frame`。
- 调用方接线 4 处：`find_text`（覆盖 locate/click_text/wait_text 等全部文本定位）、`count_text`、
  `parse_fraction_at`/`parse_count_at`（点+tol → 半径 `tol*1.25` 小方框，浇水计数/抽奖次数读取受益）。
- **区域内未命中自动回退一次全图**（`if hits or not used_region: break` 的二次尝试），
  结果照常入全图单槽帧缓存 —— **只省命中路径耗时，不制造新 MISS**。
- 裁片走**独立 LRU（200 条）**，键=裁片像素指纹，值=**裁片相对坐标**块 → 同内容不同位置不会错位
  （与批A 不同：批A 值存全帧绝对坐标故键必须含 origin；此处键无需含位置，映射时用当次 origin），
  不占用全图单槽帧缓存（避免全图/区域交替互相顶掉）。`_split_wide` 自 `_ocr_frame` **原样抽出**，
  全图/区域两路径共用，其缓存键含裁片内 origin（批A 修订语义不变）。
- `region_ocr: false` 一键回退全图路径（旧行为）。

### 88.2 批C-② OCR 计时统计（纯观测，零行为变化）

- `_timed_ocr(img, kind)` 封装（kind: full/region/split），模块级 `_ocr_stat` + 整轮 `_ocr_stat_total`；
  `run_module` **四类出口各打一行** `[OCR统计] 模块 X: 全图 N 次 T s · 区域 … · 拆分 … · 缓存命中 …`；
  `run_daily` 的 `finally` 打整轮汇总（停止请求中断也如实打到中断点）。

### 88.3 主 agent 独立复验

- **落位保真**：2 文件与交付副本**字节级一致**；独立逐行 diff（ocr_engine 21 hunk +212/−54、
  config.example 2 hunk +2/−1）；UTF-8 无 BOM、LF（`\r`=0）；批内无杂物。
- **提交方测试重定向主仓库后复跑**：`evidence/test_region_ocr.py` 原为 import `_coagent` 草稿引擎，
  主 agent 改为 import **主仓库已落位** `ocr_engine` → **11/11 PASS**（区域命中+坐标映射 T1、
  缓存命中 T2、pad=5% 比例 T3 裁片 140×77、面积门槛 T4、回退 T5、开关关闭 T6、count_text T7、
  `parse_fraction_at` T8、统计行 T9、miss 如实 T10）。
- **语义等价性核对（读码）**：区域路径返回块后，调用方**照常执行原有区域过滤**（`find_text` 按 center
  过滤、`count_text` 按 box 包含过滤），映射回全图坐标系后过滤语义与全图路径一致；`parse_fraction_at`
  的区域框半径 `tol*1.25 > tol`，故任何「中心距目标 ≤tol」的块必在框内 —— 命中集与全图路径一致。
- **缓存正确性**：`_frame_hash` 是**全字节 blake2b（16 字节摘要，无降采样）** → 不同裁片碰撞概率可忽略；
  命中路径**返回副本与存储副本分离**（`dict(b)` 浅拷贝），不会叠加两次偏移（提交方 T2 已抓出并修复该缺陷）。
- **统计无重复累计**：`_print_ocr_stat` 在 `run_module` 的软失败/完成/FlowFailed/异常**四条路径各调一次**，
  无双重打印；`run_module` 入口清零 `_ocr_stat`。
- **三方开关一致性**：`region_ocr` 走 Python `config.get(..., True)`（**非 flow `if_config`**），
  缺键即默认开 —— 不重演里程碑 87 的「if_config 缺键 → 静默跳过」类缺陷（已实测确认现网 config 无此键仍生效）。
- **⚠ 主 agent 修订（1 处，已在文件内注明）**：`run_daily` 开头原写
  `self._ocr_stat_total = dict(self._ocr_stat)`，但 `_ocr_stat` 只在 `run_module` **入口**清零、出口不清 →
  **同一进程连跑第 2 轮时，整轮汇总把上一轮末模块的残留当本轮初值**。主 agent 用**真实 `run_daily`**
  驱动实测复现（伪造 10 次/轮：第 1 轮 10、第 2 轮 **20**），改为 `dict.fromkeys(self._ocr_stat, 0)`
  后两轮输出一致。该行正是 C39「整轮耗时对照」的度量依据，故必须准确。
- **闸门**：`tools/check_project.py` 全绿退出码 0（JSON 15/15、步骤 252 处/未知 0、语法 8/8）；
  `py_compile` ocr_engine.py 通过。

### 88.4 文档同步与路线图

- `docs/PROJECT_GUIDE.md` §11.5 路线图：**批C ✅ 结项**（离线验收 11/11，实机度量见 C39）+ 批C 要点小节。
  （注：`PROJECT_GUIDE.md`/`DEV_PROMPT.md` 在 `.gitignore` 中属**本地文档**，该同步不入库；`docs/FLOWS.md` 才是入库文档，本批无需改。）
- `zcode-developing/B类` B8：批C 行由「0%（待点头）」改为 ✅ 已完成并合并（里程碑 88）；统一依赖收窄为④。
- `zcode-developing/C类`：新增 **C39**（区域化 OCR 实机度量：无新 MISS / 区域单次 < 全图 / 整轮对照
  10-11 基线 / 连跑两轮统计独立 / `region_ocr:false` 回退演练）。
  > 基数值 **31m02s** 源自提交方对 10-11 21:53 轮日志的推算（见其工作空间方案/HANDOFF，**主 agent 未独立复核
  > 该数值**）；C39 验收时以当轮实测 `[OCR统计] 整轮` 行为准。
- 归档：-4 → `_collab/merged/`。

### 88.5 生效方式 / 边界（提交方诚实声明，主 agent 确认）

- **必须重启 webui**（引擎改动）；`region_ocr` 默认 true，异常时 `data/config.json` 置 false 即回退（下轮生效）。
- **离线合成帧不能证明真实加速比**：测试帧文字稀疏（全图 0.83s vs 区域 0.87s 接近）—— 收益与画面文字
  密度成正比，真实游戏帧须靠 `[OCR统计]` 度量（这正是 ② 先行的意义）。
- 小图 det 上下文差异理论上可造成「区域与全图块形态不同」→ 由**未命中回退全图**兜底；
  「区域命中而全图会 miss」的镜像差异概率极低但无法离线排除，随实机对照观察（C39①）。
- `locate_fine`（滤色精识）内部 `ocr_image` **未计入统计**（独立小图路径，使用频率低）；统计覆盖=
  `_ocr_frame` 主/拆分/区域化三类。


## 2026-10-11 · 合并协作区 zcode-20261011-3（WebUI 设置链路修复 + UX 重构 + 浇水可靠性；含 -2 的委托时段门修复）（里程碑 87）

**来源**：`_collab/inbox/zcode-20261011-2`（委托时段门边界，单文件 JSON）+
`zcode-20261011-3`（累计版，含 -2 全部改动 + 4 文件）。**合并采用 -3**（其 flow_social 幂等覆盖 -2，两批无冲突），
-2 归档标注「已并入 -3」。响应同日用户三条反馈（保存不生效 / 自动保存+运行锁定 / 关闭页面确认）+ 委托时段 + 浇水。

### 87.1 设置保存链路（用户反馈 1）

- **实锤缺陷 A**：`/api/set_config` 键白名单**缺 `enable_mine`/`enable_rabbit`**（里程碑 82 加 ⚙ 面板时漏了处理器）
  → 勾选被**静默丢弃**（config.json 无该键，`if_config` 读 None 跳过）= 用户「勾了矿洞却不跑矿洞」。
  修复：webui.py 补 `enable_mine`/`enable_rabbit`/`enable_water`/`confirm_page_close` 4 个分支。
- **实锤缺陷 B**：浇水**没有开关**（4.1.1 原为无条件段）→ 新增 `enable_water`（默认 true 不改变既有行为）：
  flow_social 4.1.1 包 `if_config`、⚙ 面板第 6 个开关、config.example 补键。

### 87.2 设置 UX 重构（用户反馈 2）

- **自动保存**：删除「保存设置」按钮，每控件 `change` 即 POST 单键；面板提示「改动即时保存」+ 瞬时「已保存 ✓」。
  顺带修既有小缺陷：开关旁「开/关」文案缺 `cfg-sw-txt` span（刷新选择器永远找不到，文案从不更新）→ 已包上。
- **运行中锁定**：引擎 `run_daily` 维护 `self.current_module`（进/出模块置值、`finally` 清空，**引擎 +5 行，纯新增**）；
  `/api/status` 暴露 `current_module`；前端 1.5s 轮询变化即重渲染 —— 运行中模块的勾选框与 ⚙ 禁用、
  已打开面板整体只读 + 横幅「🔒 模块正在运行…结束后自动解锁」。单跑流程（测试界面）无「模块」概念，不设锁（如实声明）。

### 87.3 关闭页面确认（用户反馈 3）

- `beforeunload` 由「仅运行中确认」改为**默认每次关闭都确认**；新键 `confirm_page_close`（默认 true），
  右栏新增「界面设置」面板（自动保存）；**流程运行中即使设了不再提醒仍确认**。
  ⚠ 浏览器原生限制：弹窗文案/按钮由浏览器固定，差异化文案无法呈现（面板文案已如实写明）。

### 87.4 闪耀委托时段门边界（-2 批次）

- **根因非「缺判断」而是端点差一小时**：引擎 `if_time` 为**含边界小时**语义（`start<=hour<=end`），
  `window:[10,21]` 实际放行到 **21:59**；而游戏「10-21 点」的 21:00 是**截止**时刻。2026-10-11 21:53 运行实证
  21 时 TRUE 进了已关闭的委托页（实读「距离开始还有 12:03:34」=次日 10:00）→ `我换好了` 5s 超时 = social 唯一软失败。
- 修复：`window [10,21]→[10,20]`（等效 10:00–21:00）+ `_note` 防后人改回；引擎若含边界语义**刻意不动**。
- **同型风险（已裁定：不改）**：`flow_claim.json` 抽奖门 `if_time window:[8,23]` —— 用户 2026-10-11 裁定
  **该门本身就是 8:00–23:59，含边界语义正确，保持不动**（不按委托门那样收一小时）。

### 87.5 浇水生效复核（连带落地，用户已确认方案）

- 点「浇水」后新增 `if_fraction(condition='a==0')` 复核：命中=本次点击被吞（2026-10-11 21:53 实证：日志 ok 但
  计数 0/3 未变、弹窗也未弹）→ 重试点 1 次（预算共 2 次）。判据用 `a==0` 而非 `a<b`（成功后 `a=1`，`a<b` 仍 TRUE
  无法区分）；两次均被吞则如实存 0/3、次日 `a<b` 自然重浇；**特意不用 fail_flow**（会株连采粉/社区点赞）。

### 87.6 主 agent 独立复验

- **落位保真**：5 文件与交付副本**字节级一致**；逐行 diff 独立复核（-2 flow_social 3 hunk +4/−3；-3 flow_social
  5 hunk +55/−41、webui.py 6 hunk +22/−1、ocr_engine.py +5/−0、webui.html 15 hunk +54/−25、config.example 3 hunk +3/−1）；
  UTF-8 无 BOM、LF（`\r`=0）；批内无 `__pycache__`/MAA 残渣。
- **结构复核**：flow 顶层 20 步序列正确，`enable_water` 正确包住 4.1.1（retry_loop + 关面板守卫），
  `if_fraction a==0` 位于「弹窗守卫」与 `store_fraction` 之间（顺序正确）。
- **if_fraction 白名单**：`re.fullmatch(r"[ab0-9+\-*/<>!= ().,]+")` 含 `=`/`!` → `a==0` 合法（独立实测）。
- **三方键一致性（反向核对白名单类缺陷）**：flow `if_config` 6 键 / ⚙ 面板 11 键 / `set_config` 白名单 ⊇ 二者 /
  config.example ⊇ flow 键 —— **零缺口**。
- **⚠ 主 agent 修订（1 处，已在文件内注明）**：提交方 `enable_water` 写 `value:true`，但引擎 `eval_config` 对
  **缺失键取 None** → `None==true` 为 **FALSE** ⇒ 会让**尚未含该键的既有 `data/config.json`（用户现网即无此键）
  静默停掉浇水**，与「默认 true 不改变既有行为」声明及 ⚙ 面板显示（默认 true）**不符**。改 `op:'!='` + `value:false`
  后语义等价且缺键安全（实测：缺键→TRUE 照常浇水 / true→TRUE / false→FALSE）。其它 `value:true` 开关
  （shine/pollin/like）因现网与模板均含键，本次不动。
- **闸门**：`tools/check_project.py` 全绿退出码 0（JSON 15/15、步骤 252 处/未知 0、语法 8/8）。
- **文档同步**：FLOWS.md §4.1.1（浇水开关 + 生效复核）、§4.1.2（`[10,20]` 与 21:00 截止，防改回）、
  §4.1.3（白名单修复口径）；README 无需改（无「保存设置」描述）。

### 87.7 生效方式与用户动作（重要）

- **必须重启 webui**（webui.py + ocr_engine.py 有改动；webui.html 部分 F5 即可但引擎单例不换代码）。
- 重启后**建议在 ⚙ 重新勾选一次「矿洞探险」**（上次保存被白名单丢弃）；浇水**无需**重勾（主 agent 已修订为缺键安全）。
- ⚠ **beforeunload 原生弹窗无法自动化验证**（自动化浏览器不触发 unload 确认）：代码路径与 `confirm_page_close`
  读写链已验证，真实弹窗请 F5 手动验收。⚠ 浇水复核的重读在点击后 ≥4.5s，若游戏计数更新更慢会多发一次浇水点击
  （游戏冷却应拒绝，最坏一次无效点击；随下次浇水日日志观察）。
- 归档：-2/-3 → `_collab/merged/`；-2 目录内标注「已并入 -3」。
- 台账：zcode-developing C 类新增 **C37**（本批实机回归项）；C24 口径按 21:00 截止修订。


## 2026-10-11 · 合并非 zcode 3 批（codearts 日志分析 + officeAce-logfix 代码修复 + officeAce 交接文档）（里程碑 86）

**来源**：`_collab/inbox/` 三批非 zcode 提交。唯一代码改动 = officeAce-logfix 的 `pollin.py`
（+16/−7 单 hunk）；另两批为纯文档（分析报告出仓留档，交接文档不入主项目）。

### 86.1 officeAce-20261010-logfix：`open_friend_list()` 判据修正（唯一代码批）

- **缺陷实锤**（依据 codearts 分析的 10-10 18:10 运行日志 L183-196）：`wait_screen_change` 用**整屏**
  帧差（96×54 灰度阈值 0.05）判定「社交」**小面板**是否弹出，原理上不敏感 —— 3 连报「点击被吞」后
  `[等待] 社交面板 命中(3s)`，面板其实早已弹出；危害=每轮误报空等 5s + 多余重点可能把刚弹出的面板又关掉。
- **修法**：帧差之外追加一次**正向复核** `_panel_friend_pt(eng) is not None`（面板内「好友」钮出现即视为
  点击生效）break；删除循环末尾多余 `wait_until(_panel_friend_pt, 5)`；`pt_btn is None` 改 `continue`
  区分文案。**重试预算不变**（3 点击 × 3 attempt）；`wait_screen_change` 其它调用点
  （ensure_home/leave_garden/leave_friend_list 等整屏切换）刻意未动。
- **主 agent 独立复验**：①diff 仅 1 处 hunk +16/−7；②累计性保留（locate_fine×3/BTN_REGION_CACHE×3/
  click_btn_fine×4/SAFE_SLOT_MAX×4/_rescan_skip_failed×3）；③UTF-8 无 BOM、LF（`\r`=0）；
  ④桩测三场景全过（主 agent 自建，复验目标重定向主仓库）：ⓐ帧差 0+面板已现 → 正向复核生效只点 1 次
  （旧版会误报重点 3 次）→ ok=True；ⓑ真被吞 → 9 次点击（3×3 预算）后如实失败，不死循环；ⓒ社交不可读
  → 0 次点击（continue 不产生点击）。日志文案与代码逐行比对一致。
- **边界如实声明**：本修只消除误报与多余点击，**不解决**「社交不可读」残留（见 86.3 D1）。
- 闸门全绿（退出码 0）。

### 86.2 codearts-20261010-log-analysis（纯分析批）与 officeAce-20261010-handoff（交接批）

- codearts 六项缺陷清单（B1/C1/E1/S2/T1/N1）+ officeAce 逐项回复，**并入 zcode-developing 面板新
  D 类**（`D类_日志分诊缺陷清单_20261010.md`，D1-D8 + 待用户裁决 5 项）；**B2 已与 logfix 修正对齐**
  （注明误报已修、B1-残留与 B2 同源由 zcode 统一出批，勿重复实现兜底绕路）。
- 基线声明采纳：该日志生成于批B 合并（b983d98，18:26）之前，凡涉及守卫复用失效的推断不得当新 bug 重复修。
- handoff 交接文档不入主项目（出仓留档）；**5 项待用户裁决已列给用户**（B1 失败兜底 vs 2026-10-05
  裁定冲突 / 是否修订 10-05 裁定 / S2 是否现在改 / T1 实机采样 / N1 转交）。

### 86.3 归档与待办

- 3 批已归档 `_collab/merged/`；闸门全绿；本批同提交含 2026-10-10 治理条目（见上节）。
- **待用户**：①handoff §6 五项裁决（见上）；②B8 批C 区域化 OCR 待点头；③各 agent 框架工作区根
  配置改指向 `_coagent/<项目>-<agent>/`。
- **待实机**：D1 定罪实验（复跑采粉至点「社交」处截图跑 `ocr_engine.py --ocr-screen`，10 分钟定方向）。


## 2026-10-11 · 合并协作区 zcode-20261011（WebUI 子模块设置二合一：删底部 `.mod-panels`，保留 ⚙ 弹出式 `#mod-settings`）（里程碑 85）

**来源**：`_collab/inbox/zcode-20261011`，响应用户任务「webui 有两种子模块设置且内容不一致……倾向于
保留 `#mod-settings`」。**纯前端删除批**：webui.html 单文件 **+0/−100**，引擎/flows/webui.py 零改动。

- **背景**：使用界面左栏长期并存两套模块设置 UI —— 旧 `.mod-panels`（底部 8 个 `<details>` 堆砌，
  social 仅 3 开关、其余模块「待补充」死占位）与新 `#mod-settings`（里程碑 82 动态渲染，social 5 开关
  与 flow_social if_config 一一对应）。
- **功能并集核对（主 agent 独立实锤）**：webui.py `_module_settings()` 实际声明 **10 键**
  （enable_switch/target_tail/claim_online/claim_party/claim_hb/enable_shine/enable_mine/enable_rabbit/
  enable_pollin/enable_like）**⊇ 旧面板全部 8 键** → 删除旧面板零功能损失，顺带修复 social 3↔5 不一致。
- **主 agent 独立复验**：①numstat +0/−101（含 diff 头；净删 100）全落在 CSS(−11)/HTML(−55)/JS(−33)/init(−1)
  四块，与 REPORT 完全一致；②交付版残留引用 8 类（`mod-panels|mod-panel|mod-body|mod-desc|MP_FIELDS|
  loadModulePanels|data-save|data-status`）**全 0**；③保留系统完整：`#mod-settings` ×1、
  `showModuleSettings` ×2（定义+齿轮调用）、保存链 `set_config` ×5、`data-gear` ×2；④`<div>` 71/71
  平衡、`<details>` 归零；⑤F5 生效依据实锤（webui.py:377-384 每请求读盘 + `Cache-Control: no-store`，
  合并后浏览器刷新即生效，无需重启）。
- **提交方验证**：mock 服务冒烟（桩 /api/daily、/api/set_config）——底部面板消失、social ⚙ 5 开关
  保存「已保存 ✓」、startup ⚙ 回显正确、无设置模块如实提示、页面脚本零报错；evidence 含删除 diff
  与 2 张冒烟截图。诚实声明：⚙ 物理点击未在 mock 完成（14px 小按钮 actionability 超时，改 DOM click
  验证同一处理器），但该按钮本批未动一行且 C33 已实机验证过。
- **归档**：-20261011 → `merged/`；无新增 TODO（C33 验收面即本批保留的新系统，不受影响）。
- **生效方式**：浏览器 F5 即生效（webui.html no-store 直读）。
- 本批同提交包含 2026-10-10 治理条目（三层隔离 + `_coagent` 工作空间，见上一节）。

## 2026-11-20 · 1.0 发布准备 Phase 2/3（可分发 + 质量基座）（里程碑 105）

- **Phase 2 可分发**：`tools/faa_webui.spec`（PyInstaller one-folder，含 maa/bin、MaaAgentBinary、RapidOCR 模型、flows/template/blockers）+ `tools/build_release.ps1`（WPF 自包含 exe + backend + 文档 + SHA256 的便携 zip）。WPF 宿主路径解析新增 `FAA_BACKEND_EXE` 与便携包布局 `backend/faa_webui.exe`；实测「解压 zip → 宿主自测」全链 PASS（spawn/probe/shutdown 均通过）。
- **冻结包编码修复**：管道输出统一 UTF-8（`transport/http/server.py:_force_utf8_pipes`），修复 .NET 壳中文乱码。
- **CI/Release**：`.github/workflows/ci.yml`（Python 闸门 + WPF 单测）、`release.yml`（workflow_dispatch 干跑 / tag 发 Release）。
- **#12 flow 结构校验**：`check_project` 新增 name/steps 必填、modules 引用存在、region_rel 2|4 元 0~1、text/exclude/kws 列表、fallback_rel、数值字段校验；当前 11 个 flow JSON 0 违规。
- **#13 配置版本化**：`schema_version: 1` + `config.schema.migrate_config`（只补缺失键/版本号，不覆盖用户值、保留未知键与注释键；幂等），引擎加载时自动升级并写盘。
- **#11 阻断层 registry**：新增 `data/blockers.json`（等级提升 / 领取成功 / 无标题奖励 / 资源更新 / 通用提示五类），`_BlockersMixin` 一次 OCR 匹配全表并复用 reward/click_text/close_dialog 关闭；接入 `close_dialog`（无常规关闭按钮时）与 `ensure_home`（每轮开始）。
- **#10 verify_action**：`_VerifyMixin` 五分类（failed/empty/blocker/changed/no_change），`click_text` 支持步骤级 `"verify": true` 做点后校验（默认关闭，零行为变化）；`no_change` 才否决战果。
- **#9 离线回放**：`tools/replay.py` + `tools/replay/cases/*.json`，用真机 fail_cache 帧跑真实 OCR，比对文本/定位/阻断层/场景（升级弹窗×2、家园底行、好友花园共 4 case，实跑 4/4 PASS；帧不入库，缺帧默认 SKIP）。
- **验证**：Python 109/109；`check_project --with-tests` 通过；WPF 70/70；便携包 zip 解压实跑宿主自测 PASS。
- **Phase 4 用户支持**：#14 `--check-env`（11 项检查 + WARN/FAIL 建议；WPF 设置页「环境检查」+ 首启启动失败自动附带结果）；#16 `--export-diag` 脱敏诊断包（manifest/env/脱敏配置/日志尾部/流程清单，不含截图；WPF「导出诊断包」）；#15 `docs/SUPPORTED_ENV.md`；#18 `docs/ERRORS.md` + `diagnostics/errors.py`（测试校验码集一致）；#17 README 快速开始/FAQ/故障排查 + `CONTRIBUTING.md` + Issue/PR 模板。测试 118/118。
- **Phase 5 安全与维护**：#19 本地 HTTP POST 增加 Origin 白名单（无 Origin / http://127.0.0.1|localhost|[::1] 放行，其余 403；含 9 项 HTTP 测试）；#20 日志与诊断统一脱敏（`diagnostics/redact.py` 接入 `log_service` 与诊断包，账号/用户路径/ADB 路径/密钥）；#23 `SECURITY.md` + `.github/dependabot.yml`（pip/nuget/actions）；#6 复扫：当前树 0 命中（真实账号掩码统一 `abc****de`、`clean_click_log.py` 死路径改占位符）。验证：Python 122/122、WPF 70/70、闸门通过。
- **Phase 6 实机验证（2026-11-20，MuMu 已启动）**：发行包后端连接成功（实机 1920×1080 / 引擎 1280×720）；「开始启动」模块 130s 全通过（资源更新守卫 58 个 131.7MB → 登录 → 签到，ok=1 fail=0）；「领取奖励」模块首次 310s 出现 1 项软失败（花灵派对今日时长=0 仍点领取），补 `if_text` 0 时长闸门后源码模式复跑 331s **ok=1 fail=0**。干净目录解压 zip → 后端 health=faa、页面 200；离线回放 4/4 PASS；真实个人标识扫描 0 命中（PROGRESS 中历史账号掩码/旧工作区名一并清理）。
- **Phase 6 未完成门槛**：CI 工作流尚未在 GitHub 运行（分支 `release/prep` 未推送）；无干净 Windows VM（仅干净目录）；因此**未打 v1.0.0 tag**。
## 2026-11-20 · 种植增强：预设选种 / 数量 1~360 / auto / 缺种购买（里程碑 106）

- **数据库**：新增 `data/plant_presets.json`（桃花：白/粉/绿，肥力消耗均 2，绿色 rare），引擎与 WebUI/WPF 共用；名称合法性唯一来源，库缺失/重复/cost 越界均如实报错。
- **配置**：新增 `plant_seed_mode`/`plant_seed_preset`/`plant_count_mode`/`plant_count`/`plant_buy_missing`/`plant_auto_buy`/`plant_rare_confirm`；`schema_version` 升至 2（旧配置自动补键）。`plant_count` 1~360，超界服务端 400 拒绝。
- **引擎**：`plant.py` 新增预设解析、`compute_target_count`（fixed clamp / auto=min(槽位,360,肥力/2)，auto 未开购买时再取库存）、`_adjust_quantity`（± 图标批量点击+复读）、`_buy_shortfall`（园艺店分批 ≤99 购买后返回重开面板）、稀有种子强制关购买 + 日志头部标注；回读改按 Q 校验（d-Q、肥力 -2Q）。
- **界面**：WebUI 种植 ⚙ 面板支持 enum/int、花名→颜色下拉、稀有保存确认；设置页新增「稀有种子二次确认」；「开始一轮」前再确认（仅勾选种植且目标稀有）。WPF 设置页新增「种植」卡片（同套控件）、界面卡新增稀有确认开关、首页开始前确认；WPF 模块 ⚙ 隐藏已迁移的种植键。
- **流程**：`flow_plant.json` 顺序改为 授粉（占位）→ 收获 → 种植 → 购买（占位）。
- **验证**：API 实测（非法种子/数量 400；preset 绿色 → `plant_seed_rare=true`；配置已恢复）；WebUI 内联脚本 `node --check` 通过；Python 全量测试 + 闸门通过；WPF 编译 0 警告、单测 70/70。**真机验收待用户指令**。

## 2026-11-20 · 收获保护 / 运行前统一确认 / 原生种植设置面板（里程碑 107）

- **收获规则**：`植物可授粉(y)>0` 时读取右侧待授粉列表（`HARVEST_PENDING_REGION`），按「待授粉集合 ⊆ 允许不授粉收获集合」判定 —— 全部允许才一键收花；任一不允许或列表不可读 → 保守跳过。稀有种子（绿色桃花 `rare=true`）强制保护、界面不可勾选、服务端保存时剔除。
- **配置**：新增 `plant_harvest_allowed`（list，默认 `["白色桃花","粉色桃花"]`）；`schema_version` 升至 3，旧配置自动补键。该键无 `meta`、不进 `_MODULE_SETTINGS`，冻结 WebUI 不渲染，仅 WPF 种植面板编辑。
- **接口**：新增 `POST /api/preflight`（请求 `{"modules":[ids]}`，返回 enabled/disabled/risks/text）；`/api/daily` 顶层回显 `plant_harvest_allowed`；`_POST_ROUTES` 同步至 16。
- **WPF**：种植设置从设置页移回种植模块 ⚙，分组为 选种 / 数量与购买 / 收获保护（花名一级、颜色二级，稀有置灰）；设置页仅保留「稀有种子二次确认」；「开始一轮」统一调用 preflight 并在单弹窗展示，取不到时降级确认；`FaaProxy.SetConfigKeys` 补 `plant_harvest_allowed`（否则保存被静默过滤）。
- **测试**：新增收获判定（全允许/混入保护/稀有/空集合/名称匹配）、preflight 契约与未知模块 400、允许列表校验用例；Python 全量闸门通过（`plant_harvest_allowed` 无 meta 已在契约测试登记豁免）；WPF 单测 70/70，Release 发布 0 警告 0 错误。
- **产物**：`native/dist/FAA.WpfGui.exe` 已重新发布（自包含单文件，约 147 MB）。**真机验收待用户指令**。

## 2026-11-20 · 全项目静态审查修复（30 findings，里程碑 108）

- **基线**：审查报告 `debug/review/runs/20261120-194409`（HEAD 6577edd，30 条：高 2 / 中 13 / 低 15）。
- **高优先级**：SSE 日志游标统一全局序号，缓冲满后不再每 0.8s 重放全量；诊断包 `env.json` 全字段脱敏 + 程序根替换，`[config]` 日志账号尾号改 `***`。
- **引擎/流程**：`wait_text` 接通 `region_rel`；`if_text` 接通 `exact`；`if_greater` 接通 `min_score`；条件步骤 `scene` 仅命中登记；`run_flow` 改走 `run_steps`；守望兔子开放日改 `[4,5,6]`；`claim_scroll` 默认排除「已领取」，采集/领取达上限登记软失败。
- **服务/HTTP**：连接失败不再启动 runner；配置落盘加锁 + `os.replace` 原子替换；body 上限 1MB、Host 回环校验、`after` 非法 400；bool 配置仅接受 JSON 布尔值，回显缺键用 schema 默认值。
- **业务模块**：花仙乐园领取函数返回 bool 并在主入口汇总（失败不再被关园成功掩盖），关闭兜底改用 `close_buttons.json` 角区条目；采粉翻页失败清理模态框；买种回好友家园改轮询等待。
- **WPF**：全选/清空/反选 CanExecute 修正为空闲可用；切换花名后首色立即保存，界面与实际预设一致。
- **工具/发布/测试**：发行包补 `licenses/`；日志与 HTTP 测试改用临时目录（不碰真实 config/日志）；`diagnostics/` 纳入语法闸、`app/` 纳入 T2 分级；`api_contract_selftest` 更新为 28 端点并覆盖 preflight/plant_presets/种植面板。
- **验证**：Python 单测 154 项全绿、`api_contract_selftest` 129/129、`check_project --with-tests` 通过、WPF 单测 70/70、Release 编译 0 警告 0 错误。**需实机复核**：`HARVEST_PENDING_REGION`、花仙乐园失败样本、周五/周一守望兔子、翻页模态残留。

## 2026-11-21 · W3-003 / W5-004 收尾（里程碑 109）

- **W3-003 阶段0 门控**：`if_config` 扩展 `keys` 列表 + `any`/`all` 组合（旧 `key` 写法不变）；`flow_plant.json` 阶段0 外包 `if_config`，门控键 `plant_flower` / `plant_harvest` / `plant_pollinate`，任一开启才归位，全关则整段跳过。`plant_buy_seed` 是独立手动流程，不参与门控。`check_project` 的 flow 配置键扫描同步支持 `keys`。
- **W5-004 失败清单与日志**：失败清单上限与日志缓冲共用 `core/limits.py: SESSION_BUFFER_MAX=20000`；`/api/log_clear` 同时清空失败清单（失败 id 保持单调，前端游标不漏报）。
- **日志大文件保护**：运行日志与 HTTP 访问日志各加 100MB 单会话写盘上限；到上限后停止追加并提示一次，**不删除已有内容**；启动/清空日志时重置计数并恢复写入。下载仍走内存快照，不受磁盘上限影响，暂不做分卷。
- **验证**：Python 单测 166 项全绿、`api_contract_selftest` 129/129、`check_project --with-tests` 通过（步骤 387 处 / 语法 114/114）、WPF 单测 70/70。本轮仅后端/流程变更，未改原生 UI，`native/dist` 无需重发。**实机验证待用户指令**。
- **实机验证（2026-11-21，MuMu 已启动）**：
  - 「开始启动」：更新页（4 个/24.6MB）→ 点确定 → 更新完成进登录页 → 登录 → 公告关闭 → 进入户外主界面；全流程无失败。
  - 种植门控（全关）：`if_config keys` 输出 `ANY -> FALSE`，阶段0与三个功能分支全部跳过，流程约 1s 完成，无失败。
  - 种植门控（开启）+ 花园满：阶段0执行；收获因待授粉列表无法识别花朵全名而保守跳过；种植检测到 `可种槽位=0` 后跳过，模块 ok、无失败。
  - 实机发现并修复：花园满时固定数量模式仍规划 1 颗，数量窗口 0/0 导致「阶段1/2失败」；已在 `_plant_target` 增加槽位/肥力/库存守卫并补单测。
  - 遗留校准项：`HARVEST_PENDING_REGION` 读到的待授粉列表仍是 `浇水/75/色桃花/...` 等界面词，未识别出花朵全名；当前安全侧跳过收花，区域与“颜色+花名”匹配待后续实机校准。

## 2026-11-21 · 种植/收获精细 OCR（里程碑 110）

- **待授粉卡片精识**：粗 OCR 定位「选择花粉颜色」→ 按 y 行与 x 间距切分横排卡片 → 每卡 3x 精识；名称只做确定性归一化（去空白/标点、去固定后缀）与种子库**精确匹配**，禁止模糊匹配。
- **未知卡保护**：卡片有文字但无法精确匹配（如 `紫色康乃馨` 不在种子库）→ `unknown=True`，收花直接跳过，防止漏保护未知花种；`色桃花` 等已匹配种子的后缀碎片不误判。
- **爱心地确认**：一键收花后若弹「是否同时收获爱心地的花朵？/ 不收取 / 收取」，点精确「收取」（排除「不收取」）后再等奖励弹窗。
- **种植精识**：种子网格先粗识、未命中再区域 2x 精识；名称/角标、状态栏、数量窗口分开识别；数量窗口 `0/0` 返回 skip，不记失败。
- **离线帧回归**：`143722` 粉卡 → `{粉色桃花}, unknown=False`；`151128` 粉+紫卡 → `{粉色桃花}, unknown=True`，紫色触发保护。
- **实机**：手动点「收取」后花园清空；再跑种植模块：收获 0（无可收）、种植白色桃花 x1 完成（可种 70→69、肥力 358→356），**失败 0**。
- **验证**：Python 单测 170 项全绿；全量闸门通过。**剩余**：授粉功能（库存读取/兼容选择/点击）按用户决定暂缓。
- **CI 修复**：GitHub Actions windows-latest 的 cp1252 控制台下测试打印中文触发 `UnicodeEncodeError`（5 个 ERROR）；`tests/__init__.py` 统一将 stdout/stderr 重配置为 UTF-8。本地用 `PYTHONIOENCODING=cp1252` 模拟 CI，170 项与全量闸门均通过。

## 2026-11-21 · P0–P2 实机问题修复（里程碑 111）

- **P0 收花误阻断**：待授粉卡片上方的纯数字数量块（实机「60」）不再被当成未知花种；只有含中文且精确匹配失败的卡片才设 `unknown=True`。新增 fake engine 回归用例：`粉色桃花 + 白色桃花 + 数量60` → `unknown=False`、允许收花。
- **P1 国家花园=户外场景**：`scenes.json` 的「家园界面」增加 `absent 国家花园`，新增独立「国家花园」场景；`at_home_main` 在国家花园按户外主线处理，social 收尾不再软失败。**自己家园精确确认不实现，记 TODO**（用户 2026-11-21 决定）。
- **P1 服务不可达防误报**：WPF 状态轮询连续失败时追加 `GET /api/health` 复核；health 正常显示「状态接口超时, 服务仍在运行」并保持连接入口，health 失败才显示「服务不可达」。
- **P2 claim_scroll 提前收敛**：连续两轮「无新领取 + 任务描述集合不变」即判到底；新增 `tests/test_claim_scroll.py`，fake engine 8 轮上限下第 2 轮停止。
- **P2 社交 OCR 低风险复用**：`open_friend_list` 复用同帧 `in_garden` 结果（弹窗清理后刷新），减少重复场景判断；好友采粉分页深度缓存仍记待办。
- **失败存证**：`escape_fail_garden_*.png` 继续落 `debug/` 供模板校准，不并入故障归档（设计说明）。
- **验证**：Python 单测 173 项全绿；全量闸门通过（步骤 387 / 语法 114）；WPF 单测 70/70；Release 构建 0 警告 0 错误。**待办**：自己家园精确确认、好友采粉分页 OCR 深度缓存。

## 2026-11-22 · 小工具页 + 购买种子迁移（里程碑 112）

- **WPF 一级页面「小工具」**：与主页/日志/设置/调试/流程/关于并列；首期一张「购买种子」卡片，种子来自 `data/plant_presets.json`（排除稀有），数量/次数 1~99，运行状态与「运行日志」联动；支持 `--page tools`。
- **后端新接口**：`POST /api/run_buy_seed {seed,count,times,mode}`；校验非稀有种子与 1~99 参数，构造 `buy_seed` 步骤并复用 `run_service` 的运行互斥/日志/后台线程；已有运行返回 409。
- **种植模块解耦**：`flow_plant.json` 删除 `plant_buy_seed` 空占位；WPF 种植 ⚙ 不再显示旧「购买种子」开关；种植缺种/auto 自动购买仍直接调用 `run_buy_seed`，不受旧开关或小工具影响。旧配置键兼容保留（WebUI 冻结）。
- **顶栏运行状态修复**：`run_service` 记录当前运行名，`/api/status.current_module` 在 `engine.current_module` 为空时以其兜底；单流程/小工具运行时不再显示「运行中: 未知」，结束后清空。
- **验证**：Python 全量离线测试通过；项目闸门通过（POST 分派 17 ↔ 白名单 17、步骤 389、语法 116）；WPF Release 0 警告 0 错误，单测 70/70。

## 2026-11-22 · 启动模块自动打开小花仙（里程碑 113）

- **`launch_app` 首步**：`flow_startup` 在更新守卫前新增 `launch_app`，读 `app_package` / `app_activity`；优先 MaaFw `post_start_app`，回退 `adb shell monkey` / `am start -n`；轮询前台包名（`dumpsys window/activity`）最多 20s，不截图、不 OCR、不点图标。
- **配置/CLI**：启动模块 ⚙ 新增「应用包名」「启动 Activity（可选）」；`main.py` 支持 `--app-package` / `--app-activity` 覆盖；示例配置与 WPF `SetConfigKeys` 同步。
- **兼容**：包名为空 → 跳过并保持旧行为（手动开游戏）；已在前台 → 不重复启动；启动失败如实登记但不中止，原更新守卫继续兜底；后续登录/切号/签到不变。
- **验证见下一轮全量闸门/实机记录**（实现批次自测：`test_launch_app` 6 项、flow/config/webui 契约测试通过）。

## 2026-11-23 · 平台硬化 P1–P5 合并（里程碑 114）

- **P1 契约钉子**：新增 `transport/http/contracts.py`（纯 stdlib TypedDict；34 端点 = 页面 2 + `/api` GET 15 + POST 17）与 `tests/test_api_contract_golden.py`（72 例逐端点断言字段名集合与类型）；端点总数、`_POST_ROUTES` 17、WPF 39 键三处对账一致。
- **P2 日志与 SSE**：`tests/test_log_service.py` 7→26 例（环形缓冲、全局游标、100MB 封顶、TeeOut 脱敏）；新增 `tests/test_sse_timing.py` 5 例（心跳、增量、缓冲替换不重放）；运行时无改动。
- **P3 HTTP 边界**：POST 显式非 JSON `Content-Type` → 415、非空畸形 JSON → 400（空 body 仍按 `{}`）；判定顺序 Host 403 → Origin 403 → 405 → 415 → 413 → 路由；`test_http_handler.py` 新增 11 例、`test_config_write_concurrency.py` 4 例（并发 `set_config` 不丢键/不读半写）。
- **P4 隐私脱敏**：扩展 `diagnostics/redact.py`（JSON/单引号 dict 密钥键、`Authorization: Bearer`、`abc****de` 尾号、普通盘符路径、repr 双反斜杠路径、敏感键整键掩码）；`persist_http` 落盘前脱敏；GET/POST 500 与 `tplt_submit` 异常文案脱敏；`bundle.py` 对流程字符串递归脱敏；新增 `test_redact_privacy.py` 21 例。
- **P5 文档**：`docs/API_CONTRACT.md` 增补 contracts 镜像说明、§1 请求边界、§5 SSE 时序、§11 契约测试映射。
- **审阅与合并**：隔离副本按 P1→P5 顺序落位（P4 `base.py` 为 P3+P4 合并最终版），交付文件 SHA256 与 inbox 逐件一致；合并时仅修 `redact.py` docstring 非法转义 `\F` 的 SyntaxWarning（内容与行为不变）。
- **验证**：全量离线测试 **315 项 OK**；项目闸门 `check_project --with-tests` 全绿（JSON 18/18、步骤 390 处/47 种/未知 0、flow 11、语法 122/122、POST 分派 17 ↔ `_POST_ROUTES` 17、WPF 39 键一致）；唯一 WARN 为既有「dotnet 不在 PATH → 构建硬判降级」。
- **兼容**：`415` 仅拦显式非 JSON 类型（无 Content-Type 与 `application/json; charset=…` 放行），WebUI/CLI/WPF 现有请求不受影响；未知配置键仍按既有语义静默接受（未改为 400）。

## 2026-11-29 · 连接状态实时化与超时恢复（里程碑 115）

- **状态分层**：新增 `Services/ConnectionStateMachine.cs`（服务层 `Online/Degraded/Offline/Restarting`；设备层 `Unknown/Disconnected/Connecting/Connected/Failed`），设置为单一事实源，设置页连接卡片与主页/调试页连接按钮共用。
- **顶栏徽章**：保持纯信息展示，在线文案改为「服务在线 (…)」；点击徽章跳转「设置 → 连接」，不在顶栏堆恢复动作。
- **恢复入口**：设置页「服务状态」行新增「重试」（立即 `GET /api/status`，失败再 `GET /api/health` 复核并回写 Degraded/Offline）；服务不可达/托管实例继续用「重启后端」；Degraded 时 `IsServiceConnected` 保持 true（「关闭服务」仍可用）。
- **实时性修复**：`/api/status` 失败不再保留过期「已连接」；SSE status 事件收到即视为服务在线（清失败计数、徽章回绿），消除「数据在更新但徽章仍超时」；状态快照先落 `LastStatus` 再计算按钮可用性，运行开始/结束时按钮状态不再滞后一轮。
- **连接动作**：`POST /api/connect` 独立 60s 超时（后端 MAA 连接+首帧+adb 直读可能 >10s）；无 HTTP 响应时用 `/api/status` 复核 3×2s；连接中防连点，已连接且空闲时按钮为「重新连接」（二次确认），流程运行中禁用。
- **统一入口**：主页/调试页连接命令收敛到 `MainViewModel.ConnectDeviceAsync`；三处按钮文案「连接设备 / 连接中… / 重新连接」与 ToolTip 统一。
- **验证**：WPF Debug/Release 构建均 0 警告 0 错误；单测 **78/78**（新增 `ConnectionStateMachineTests` 8 项）；本轮无后端/契约改动，Python 闸门与 315 项离线测试不受影响。

## 2026-12-02 · 日志驱动稳定性修复（里程碑 116）

- **日志依据**：11-29 完整轮（45m22s，ok=6 fail=0；16 个好友槽 13 ok/3 fail）与 12-01 两次运行（第一次手动停止 0 ok；第二次 4 ok 后在 claim 手动停止）。
- **场景**：`flows/common/scenes.json` 的「家园界面」新增好友花园事件变体分支（`一键施肥` + 9 钮中 ≥5），修复 `爱心国花园` 类画面缺锚点导致的 MISS；新增 3 项规则回归。
- **点击被吞**：`pollin/collect.py` 三次同坐标失败后重扫当前页绿花标记，按最近标记重新计算家园图标并兜底一次；新增 3 项单测。
- **奖励弹窗**：`plant._close_reward_popup` 改用 `REWARD_REGION_WIDE`（覆盖标题 y≈0.239 / 页脚 y≈0.94），失败提示仍用原窄区；新增 2 项单测。
- **等待收敛**：快捷操作菜单 5s→8s；`leave_garden` 画面变化但仍在花园时继续退出尝试，3 次仍失败直接交 `ensure_home`，不再空等 10s。
- **验证**：Python 单测 **325 项 OK**；项目闸门 `check_project --with-tests` 全绿（JSON 18/18、语法 124/124、步骤 390 处/47 种/未知 0、POST 分派 17 ↔ `_POST_ROUTES` 17、WPF 39 键一致）；无后端/API/流程契约变更。
- **未做**：性能优化（social 的 OCR/截图占大头）与日志降噪另立批次；12-01 的两次 `[stop]` 为用户手动暂停，不作为故障。

## 2026-12-02 · 模块补齐与架构调整（里程碑 117）

- **启动模块阶段分流**：新增 `if_stage` / `restart_app` 原语与 `detect_startup_stage()`。六阶段：`in_game`（家园/户外，视为已签到 → 只 `ensure_home`）、`signin`（只跑签到段）、`update`（只在此等更新）、`enter_game`/`login`（直接登录链，省掉 30s 空等）、`need_restart`（前台包名≠目标 → 关掉重开）。目标包名取 `app_package`，空则回退 `com.taomee.hua`。登录链与签到段各只一份，五分支复用。
- **挂机模块第一部分**：`flow_idle.json` 由空流程改为「是否需挂机 + 估算剩余」。新增 `party_remain`：逐档判状态（黄钮「领取」=已解锁未领取 / 粉色对勾=已领取 / 灰钮=未解锁），已解锁档数=黄钮+已领取 → 最高档阈值（1/5/15/30/60/90）→ 剩余 = 90 − 阈值。需挂机停在花灵派对（面板保持打开）；已满先关子面板（关闭注册表 anchor_color 锚点「1分钟在线礼包」）与主面板（`party_close.png` 0.97）再 `ensure_home`。面板未就绪/截图失败保守按 90 分钟；满档时二次复核。**进阶（到点自动领取、精确读时长文本）不在本批**。
- **灰钮判断**：新增 `if_enabled`（按钮左右侧条带 HSV S 中位 ≥60 判可点，实机黄钮 S≈120）；花灵派对「领取」的点击 + 奖励弹窗检查整段包进 `if_enabled`，灰钮不再空点与误报 required。
- **收获爱心地**：确认弹窗日志补「待授粉已全部允许」证据；不做爱心地单独识别（维持既有 `P ⊆ A` 前置判定）。
- **小工具-每周活动**：ToolsPage 新增占位卡（下拉框按玩法归类 + 禁用按钮），不接后端、不改 API 契约。
- **验证**：Python 单测 **350 项 OK**（新增 25 项）；项目闸门 `check_project --with-tests` 全绿（JSON 18/18、语法 128/128、步骤 51 种/428 处/未知 0、POST 分派 17↔17、WPF 39 键一致）；WPF Debug 构建 0 警告 0 错误、单测 78/78。
- **2026-12-02 实机验证（挂机部分已通过）**：启动三阶段 login / in_game / need_restart 全部通过；`party_remain` 旧「数奶白灰块」口径被证伪（六档全黄误报灰钮 6 → 还差 90），已改为逐档状态判定；实机「1 已领取 + 5 黄钮」→ 已解锁 6 档 → 还差 0 → 关子面板 ✕(1108,63) → 主面板 ✕模板 0.999(1244,26) → `ensure_home ok`；子面板已开时首步守卫直接判定、不再空跑 navigate。claim 的 `if_enabled` 灰钮样本待未满 90 分钟时复验。

---

## 2026-12-03 · 12-03 运行日志修复（P1 / P2 / P3）

日志：`faa_log_20261203_000105.txt`（17m26s，startup → plant → social，23:55:06 手动停止）。

- **P1 种植回读肥力误判（已修）**：实机宽状态区把「当前为晴天9℃-12℃（肥力值：118/118）」2x OCR 合并成长行并丢掉前导 1 → 读成 `18/118`，`_verify_after_plant` 判 `肥力aFAIL`，60 株白色桃花已种下却报「阶段2失败」（同轮截图与库存 114→54 证明种植成功）。
  - 修法：新增 `PLANT_FERT_REGION=[0.52,0.10,0.72,0.17]`，`read_panel_info` 肥力优先读聚焦区，读不到再回退宽区；同轮截图复核：种植前 `238/238`、种植后 `118/118`，3 次重复一致。
- **P3 采粉例行负判定降噪（已修）**：`no_pollen_popup` 的「确定」检查传 `log_miss=False`；12-02 日志中该检查产生 22 次 `OCR未命中 ['确定']`（占异常行约 1/4），判定语义不变。
- **P2 收获奖励弹窗标题优先（已修）**：页脚「点击任意处关闭」**实际存在**，但弹窗底部为半透明、与世界聊天行重叠，OCR 把聊天前缀与页脚合并成一块（`世界甜栗：点击任意处关闭`，y≈677），命中位置/分数随聊天内容漂移，实机两次 MISS；兜底 `close_dialog` 点标题 (639,171) 正常关闭。标题「恭喜获得」框高约为屏高 **8.5%**（正文/聊天约 2.4%~3.3%），又大又稳且位于弹窗内部，故统一改为**标题中心优先**：
  - `plant._close_reward_popup` 改为 (`恭喜获得`,`确定`,`点击任意处关闭`)，并 `confirm=True` 点后复检；
  - `ui_ops.close_reward_popup` 增加 `_title_first` 归一化：关键词含「恭喜获得」时强制排首位，未来调用方写反也不会回归；
  - `fairyland`/`buy_seed` 原本已标题优先，引擎 `reward_dialog` 内部也会强制标题优先，均未改。
- **待办（暂不开发）**：奖励弹窗按**文字大小**筛选 —— 用**相对高度** `box_h / screen_h` 作特征（实机「恭喜获得」约 8.5%，正文/聊天约 2.4%~3.3%，阈值可按 ≥5% 起步），**不写死 px**；拟在 OCR 候选层增加“按相对框高优先/阈值”能力，先在离线帧集标定（多弹窗、多分辨率）再实机，避免把长合并块误当大标题。
- 新增 `tests/test_plant_fert_region.py`、`tests/test_pollin_popup_noise.py`，扩展 `tests/test_ui_ops.py`、`tests/test_plant_reward_region.py`；Python 单测 360→366 全 OK。

---

## 2026-12-03 · 好友采粉上限（pollin_max）

- **配置**：社交任务 ⚙ 新增「采粉上限」`pollin_max`（文本，默认 `""`=无上限）；`set_config` 校验
  「空或正整数」，非法值 400；config schema `3→4`（`migrate_config` 自动补键），WPF `SetConfigKeys`
  同步 40 键，`api_contract_selftest` 增加空/正整数/非法值断言。
- **执行口径**：密友+好友**合计成功采粉次数**（`collect_one` 返回 `ok` 才计数）；每轮重置。
  `run_friend_pollin` 按剩余预算逐类下发，`run_category` 在成功计数达到预算时立即返回
  （不翻下一页、不做底行补救）；随后现有 `ensure_home` 收尾，流程进入下一步。
  空/非法/0 按无上限处理（非法值仅日志提示），不阻断社交模块。
- **测试**：新增 `tests/test_pollin_limit.py`（11 例：解析、跨类别预算、首类触顶跳过第二类、
  单类别触顶不补救、set_config 校验、schema 接线）；Python 单测 366→377 全 OK；
  `check_project --with-tests` 全绿（schema 40 键 / example 44 键 / WPF 40 键一致）；
  WPF 构建 0 警告 0 错误、单测 78/78。

---

## 2026-12-04 · UI 改版适配（菜单字形漂移 + 花仙乐园入口）

日志：`faa_log_20261204_134050.txt`（2318 行，10:55-11:47，`ok=5 fail=2`）。

- **根因**：家园顶栏「菜单」在低分帧被 OCR 读成「莱单」(坐标仍 69,59) → `花灵派对`/`闪耀变身`
  nav 链第一步 MISS；claim 报 `navigate 花灵派对 3 轮未命中` + `等待时长礼包超时`，
  idle 报同样两项。花灵派对入口本身未移动（菜单面板内实测 443,429），菜单面板新增
  「活动」卡片入口属额外入口。
- **修复**：
  - `entries.json`（闪耀变身/花灵派对 nav）、`fairyland.py` 菜单候选统一 `["菜单","莱单"]`；
    `scenes.json` 家园界面 any/count 关键字加入「莱单」。
  - `fairyland._open_fairyland`：菜单已开（图鉴/精灵伙伴/玩法）不再重复点菜单；
    菜单弹出等待 1.5s→2.0s；「花仙乐园」改为轮询 5s（精识）后再点，修复首帧动画漏读
    导致的「未找到花仙乐园」。
- **实机验证（2026-12-04）**：
  - `navigate 花灵派对`：OCR 实读「莱单」→ 候选命中 → 点菜单 → 点花灵派对(443,429) → 进入成功；
  - `领取奖励` 整轮通过（无 `[失败]`）：花灵派对第 1 轮因归位过场帧（仅 2 块 OCR）未命中，
    第 2 轮经「莱单」命中进入；花仙乐园入口一次命中(134,335)，在线领取/每日任务 5/5 完成，
    关闭回园=True。
- **测试**：新增 `tests/test_fairyland_entry.py`（5 例：别名生效、菜单已开不重复点、动画后轮询命中、
  轮询耗尽如实失败、entries/scenes 别名接线）；Python 单测 377→382 全 OK；
  `check_project --with-tests` 全绿（语法 132/132、WPF 40 键一致）。

---

## 2026-12-05 · 公共文案别名表（P1）

- **背景**：12-04 的「菜单/莱单」修复要同时改 entries(4 处)、scenes(2 个列表)、fairyland.py 常量；
  同类字形漂移会重复扩散。按架构方案 P1 收敛为唯一事实源。
- **实现**：
  - 新增 `data/ui_texts.json`（5 组 / 12 别名，每条带 `source`）：菜单(菜单/莱单)、
    一键收花(一键收花/收花)、获取骰子(获取骰子/获取)、光偶像(光偶像/光偶/偶像/像)、
    参与派对时长(全角/半角冒号)。
  - 新增 `ocr_engine/ui_texts.py`：`alias_variants/expand_texts`，只做“精确等于组内别名”的展开。
  - `find_text` 入口展开；场景 `_kw_hits` 按组匹配但保留原关键字（不破坏 all/count 语义）。
  - entries/scenes/fairyland 删除重复的「莱单」；plant/fairyland/flow_energy/flow_claim 改回规范文案。
  - `check_project` 新增别名表结构/source/唯一性检查，并禁止 flows 重复写「莱单」。
  - `确定/确认` 不入表：调用点已显式并列，全局展开会增加误命中风险（如商店确认框）。
- **验证**：
  - 单测 382→387 全 OK；闸门全绿（别名 5 组/12 个，flows 无重复，语法 134/134）。
  - 实机 `navigate 花灵派对`：OCR 实读「莱单」→ 别名命中 → 第 2 轮进入（时长礼包@68,306），
    `ensure_home=True`。
  - 实机 `体力任务`：入口「光偶像」命中「星光偶像」，整轮完成。
  - `领取奖励` 本轮在花仙乐园「园艺店仙豆兑换花种3次」3/3 完成后疑似卡住。已于 2026-12-06 取证
    定位为**非死锁**（详见下节），与别名表无关。

---

## 2026-12-05 · 入口多路径 paths（P2）

- **实现**：`entries.json` 为花灵派对/闪耀变身新增 `paths`，只搬运原 `nav` 的 then/else 两条分支
  （`menu`/`home`），不新增路径；`run_navigate` 每轮先顶层目标探测，再按 `when` 过滤路径，
  路径内 marked 命中后做 `verify_text` 到达校验。无 `paths` 的家族活动继续走原 `do=顶层+nav`。
- **到达校验**：花灵派对 `verify_text ["时长礼包","每日任务"]` + `verify_region_rel [0,0.36,0.16,0.6]`，
  OR 语义、5s 轮询；依据 `flow_claim.json` L218-227 / `flow_idle.json` L12 的既有载入守卫，以及
  PROGRESS 记录的 2026-10-05 加载 89%、2026-10-22 过场 >3s 两次真实事故。闪耀变身不设 verify
  （`体力界面` 仅 scene 标签，scenes.json 未注册，不新增判据）。
- **测试**：新增 `tests/test_navigate_paths.py`（5 例：when 跳过、verify 失败换路径、全部失败脱困、
  无 paths 走原 nav、entries 结构）；Python 单测 387→392 全 OK；闸门全绿
  （步骤 454 处 / 51 种 / 未知 0）。
- **实机验证待补**：模拟器被占用，本轮未跑 `navigate 花灵派对` 与 `体力任务`；
  待环境空闲后回归（预期日志 `[到达校验] ['时长礼包','每日任务'] -> (68,306)`）。
- **待排查（12-05 新发现）**：领取奖励的「园艺店仙豆兑换花种3次」完成后（任务 3/3 打勾、
  无「领取」按钮）流程仍在等待/轮询。已于 2026-12-06 取证定位为**非死锁**（见下节），
  根因是 OCR 慢 + 管道日志块缓冲。

---

## 2026-12-06 · 「仙豆任务卡住」取证结论（非死锁）+ 控制台行缓冲

**结论**：12-05 的「园艺店仙豆兑换花种3次」并未卡死。该轮实际完成了 3 次补购、领取奖励并关闭面板；
观感上的“卡住”来自：① OCR 慢（单次截屏 4.5~6.7s，补购 1 次约 76s）；② stdout 经管道时块缓冲，
日志停在 `点击 兑换花种 @732,311`，后续进度未刷出。

**证据（只读，未连接模拟器）**：
- `debug/plant_buy_confirm_20261205_171318/171434/171550.png`：三次购买确认各一张，间隔 76~80s；
  `debug/plant_fairyland_daily_20261205_171009.png` 起始进度 0/3。
- `debug/maafw.log`（Px40528）点击时间线：17:16:01 二次确认「确定」(776,470) → 17:16:23 奖励标题
  (639,171) → 17:18:13 关购买界面(1245,26) → 17:18:50 花仙乐园「获取」(71,124) →
  17:19:02 每日任务页签(444,83) → **17:19:18 仙豆行「领取」(1031,325)** →
  17:19:38 恭喜获得(639,171) → 17:21:33 面板关闭(1140,103)。
- 截图裁剪核对：每日任务第二行「领取」按钮中心即 (1031,325)，与点击坐标一致。
- 同轮 `data/fail_cache/index.jsonl` 仅 17:02:17 `未命中:菜单`（加载过场），17:10 之后无失败登记。

**改动**：`main.py` 启动时 `stdout/stderr.reconfigure(line_buffering=True)`（与 `python -u` 等效；
WPF 壳已有同样处理），管道/重定向下每行日志实时可见；不改任何识别、判定与点击行为。

**验证**：新增 `tests/test_fairyland_bean.py`（2 例：3/3 无按钮直接跳过、3/3 可领只点一次领取）；
单测 392→394 全 OK；闸门全绿（语法 136/136、步骤 454 处 / 51 种、别名 5 组 / 12 个）。
实机回归待模拟器空闲（与 P2 一并补）。

---

## 2026-12-06 · 更多活动第二入口（菜单优先 + 更多活动兜底）

**来源**：用户 12-06 指明花仙乐园/花灵派对/闪耀变身另有右上「更多活动」入口；当天实机探针逐项确认。

- **实机标定**（1280x720 工作区）：
  - 「更多活动」(1153,156)；页签 缤纷乐园(168,121) / 福利中心(343,121) / 时光记忆(517,121)。
  - 第一屏：花仙乐园(214,225)、闪耀变身(927,225)；左滑一屏：花灵派对(337,225)（再左滑到底）。
  - 卡片**标题栏不是热区**；点标题下方约 0.25 屏高的卡片插图才进入（实测 214/927/337 + y400）。
  - 菜单展开时第一次点「更多活动」只关闭模态菜单，第二次才进页。
  - 关闭落点：花灵派对/闪耀变身 → 家园；花仙乐园关奖励面板 → 棋盘，再关棋盘 → 家园。
  - 菜单入口实测未变：花仙乐园(134,335)、花灵派对(443,429)、闪耀变身(338,336)，现有区域无需改。
- **实现**：
  - `click_text` 新增可选 `offset_rel`（OCR/守卫命中后按屏宽高比例偏移；默认 None 零行为变化），
    `_step_click_text` 接线，`check_project` 校验 2 个 -1~1 数字。
  - `entries.json` 花灵派对/闪耀变身各加 `more` 路径：菜单模态双击、缤纷乐园页签守卫、
    卡片体偏移点击、花灵派对左滑 / 闪耀变身右滑回第一屏；卡片点击 `no_fallback`。
  - `fairyland.py` 拆为 `_open_fairyland_menu`（主）+ `_open_fairyland_more`（兜底）+
    `_wait_fairyland_panel`；菜单失败后走更多活动，失败时关页或走 `_close_fairyland` 收尾。
- **验证**：
  - 离线：新增 `tests/test_click_text_offset.py`（4 例）；`tests/test_fairyland_entry.py` 新增 4 例
    （菜单成功不调 more / 菜单失败调 more / 菜单模态双击+卡片偏移 / 未开菜单单击+偏移）；
    entries 结构测试更新；单测 394→**402 全 OK**；闸门全绿（步骤 480 处 / 51 种 / 未知 0、
    语法 137/137）。
  - 实机（2026-12-06 19:34，户外起步）三条 more 路径 + 菜单优先回归全部通过：
    ① 花灵派对 more：更多活动 HIT → 缤纷乐园 HIT → 第一屏 MISS → 左滑 → 花灵派对(337,225)
       → 偏移点击(337,405) → 到达校验 时长礼包/每日任务 OK；
    ② 闪耀变身 more：闪耀变身(927,224) → 偏移点击(927,404) → 闪耀变身主界面
       (0/600、拉贝尔挑战、偶像) OK；
    ③ 花仙乐园 more 兜底：卡片(212,405) → 奖励面板就绪 1.4s；随后关闭面板→棋盘→家园 OK；
    ④ 菜单优先回归：`navigate 花灵派对` 走菜单(70,59)→(443,429)→到达校验(69,306)；
       `navigate 闪耀变身` 走菜单(70,59)→(338,336)→scene=体力界面；均未走 more 路径，收尾回园。

---

## 2026-12-06 · PC 微端实验区

- 新增 `experiments/pc_client/`：收纳 PC 微端可行性报告（`PC_CLIENT_FEASIBILITY.md`）与最终方案
  （`PC_CLIENT_PLAN.md`），并预留 `probe/`（P0 探测脚本）与 `evidence/`（探测证据）。
- 实验区规则：不进入主体 import/发行包；P0 只读、Q1/Q2/Q3/Q5 不过即停；
  用户确认后再以独立提交合并稳定部分；WebUI 冻结、ADB 保持默认后端。
- 当前状态：**P0 未开始**，等待微端 exe/启动方式/窗口信息，以及前台占用、无害点击、DPI 测试确认。

---

## 2026-12-07 · CI 修复：`data/ui_texts.json` 入仓

- **根因**：P1 新增的 `data/ui_texts.json` 被 `.gitignore` 的 `data/*` 排除，未进仓库；本地有文件所以测试全绿，
  CI 干净检出后别名表为空。CI 日志：`✗ 校验未通过：2 个问题`（`data/ui_texts.json 不存在` +
  `[tests] unittest 失败`），单测 `FAILED (failures=7, errors=1)`；`_Fake` 缺 `_frame_sig` 是别名 MISS
  后的连带路径。
- **修复**：`.gitignore` 增加 `!data/ui_texts.json`（与 close_buttons/blockers/plant_presets 同口径）；
  文件入仓；`tests/test_ui_texts.py` 的 `_Fake` 补 `_frame_sig=None`。
- **验证**：本地 `check_project.py --with-tests` 全绿（19/19 JSON、5 组别名、137/137 语法、402 测试）；
  推送后观察 main / release/prep 两条 CI。

---

## 2026-12-07 · 依赖约束收紧（maafw <6）

- `requirements.txt` 的 `maafw` 由 `>=1.4.0` 收紧为 `>=5.12.3,<6`：阻止 CI/新环境漂到 6.x；
  本地开发保持 5.12.3，5.16.1 待 P0/P1 基线通过后单独升级。
- `THIRD_PARTY_NOTICES.md` 同步版本范围；构建/开发依赖通过 `-r requirements.txt` 自动继承。
- 验证：本地 venv 5.12.3 满足约束；CI 将安装最新 5.x（当前 5.16.1）并跑全量 gate。

---

## 2026-12-07 · PC 微端 / 网页端适配：暂不开发（预研归档）

- **结论**：PC 微端与网页端适配**暂不开发**；主体继续 MuMu + ADB。相关预研、补充分析、
  P0-P5 预案与最终报告全部归档到 `experiments/pc_client/`，不进入主体/发行包。
- **依据**：
  - 坚持无注入后只剩 Seize，PC/网页端必须前台并占用光标，失去相对 ADB 的后台优势；
  - 网页端入口已证实（`hua.61.com` → Unity WebGL `webgl-hua.61.com`，非 Flash），但 Unity 停帧、
    登录验证码、UI 一致性均未验证；
  - 微端窗口类名、启动链、DPI、中文输入、管理员/UIPI 均未验证；
  - 新增设备后端与双后端维护成本高，P0 未执行，不能带风险进入 ADB 主线。
- **主体影响**：无运行代码改动；`maafw` 约束保持 `>=5.12.3,<6`；协议不变（MIT + MaaFw LGPL 动态依赖）。
- **重启条件**：MuMu/ADB 不可用、接受前台占用、放宽注入红线、具备专用机/虚拟机，或 P0 关键项通过；
  详见 `experiments/pc_client/FINAL_REPORT.md` §6。

---

## 2026-12-07 · 全项目静态审查修复（review 20261207-221732）

- **依据**：`debug/review/runs/20261207-221732/`（2 高 / 5 中 / 14 低）。
- **已修（高/中）**：
  - W4-001 发行包 `faa_webui.spec` 补 `data/ui_texts.json`；`env_check` 校验 4 个 data 文件；别名表读取失败打印 WARN。
  - W5-001 账号尾号在 `click_account_tail` / `if_account_tail` / 失败详情 / 日志统一 `***`；`redact_text` 增加 `tail=/尾部=/账号尾` 形态。
  - W1-001 `finish_action=close_client` 改读 `app_package`（原 `target_package` 不在 schema）。
  - W2-003 运行中 `POST /api/connect` 返回 409；引擎 connect 串行化。
  - W2-002 `fail_archives` 只保留最近 10 份。
  - W4-003 HTTP health/origin 测试统一 tempdir 隔离（含 `HTTP_LOG_FILE`）。
  - W4-002 补 H.NotifyIcon.Wpf 许可登记 + MIT 文本。
- **已修（低/静态）**：W2-001 顶层非对象 JSON → 400；W3-001 删除被忽略的灰钮字段并修正注释；W4-005 `api_contract_selftest` startup 键序补 app_package/app_activity；W6-001 README/WPF 数字、W6-002 data 清单、W6-004 步骤类型注释同步。
- **验证**：412 单测 OK（+10）；闸门 19/19 JSON、480 步/51 种/未知 0、语法 140/140。
- **仍待处理**：W3-002/W3-003/W3-004、W1-003、W1-004、W1-002、W4-004、W6-003（needs-device 或需 dotnet/设计确认）。

---

## 2026-12-08 · 未修复 Bug 清单（承接 review 20261207-221732 + 新日志）

| 编号 | 问题 | 待办/阻塞 |
|---|---|---|
| W1-002 | `community_like` 结果只打印，额度已满/真失败不区分 | 定语义后修 `_step_community_like` |
| W1-003 | 别名展开可能改变点击落点 / 放宽 exact 语义 | 实机核对「一键收花」「获取骰子」 |
| W1-004 | 社区点赞仍用 1280×720 绝对像素 | 实机跑非 1280×720 或显式限制 |
| W3-002 | entries menu/home 路径无区域/无菜单已展开守卫 | 实机抓菜单展开态后补 |
| W3-003 | 两条 more 路径 slide 方向依赖起始页态 | 实机跑两起始页 + OCR 漏读 |
| W3-004 | `close_family` 无 `verify_pink`，乐园兜底可能误点 | 实机抓面板/收起菜单两态 |
| W4-004 | WPF API 自测 26 端点，契约 34 | 需 dotnet + mock 策略 |
| W6-003 | PROGRESS/config 跟踪与 ignore 规则并存 | 仓库策略确认（建议 PROGRESS 保留跟踪、maa_option 移出） |
| NEW-01 | **停止请求不中断当前长步骤**：`fairyland_claim` 买种/关面板期间多次 `[stop]` 仍继续点击 | ✅ 2026-12-08 已修：`_stop.py` 模块化停止点 + 动作/观测原语 `@stop_guarded` + 可中断 sleep；见 CHANGELOG |
| NEW-02 | **采粉上限修改不生效/未落盘**：本次运行读到 `pollin_max=""`，`data/config.json` 也是空 | ✅ 2026-12-08 已修：WebUI `change+blur+input 防抖` 三路保存 + 服务端落盘日志；浏览器实测落盘 7 后还原；见 CHANGELOG |

### NEW-01/02 日志证据（`faa_log_20261207_235739.txt`）

- 23:23:07 开跑；social 23:25:25–23:50:00；claim 23:51:16 起。
- 23:26 左右 social 读到 `[好友采粉] 采粉上限=无上限`；`data/config.json` 的 `pollin_max` 为空，HTTP 日志只有 23:22:49 一次 `/api/set_config`（在开跑前）。
- 23:57 左右 claim/乐园买种第 3/3 次期间出现 `[stop]`；随后仍继续奖励弹窗、关闭面板、菜单/花仙乐园点击，并出现多次重复 `[stop]`，直到 `[webui] 收到关闭服务请求` 才结束。
- 结论：停止是协作式的，当前长 Python 步骤内部没有检查点；`pollin_max` 本次运行开始时就是空值，若修改发生在 social 运行中，WebUI 会锁定该模块设置（本次运行不生效）。

### 2026-12-08 修复记录（NEW-01/02）

- 停止改为模块化原语：`ocr_engine/engine/_stop.py`（`stop_point` / `@stop_guarded` / `stop_aware_iter` /
  `stop_sleep`）。动作原语（click/swipe/back）、观测原语（locate/find_text/ocr_blocks/judge_scene）
  全部统一守卫；`sleep` 步骤 0.2s 分片可中断；`run_module` 入口保留模块级检查点。
  `StopRequested` 继承 BaseException，业务层 `except Exception` 不会吞掉。
- 采粉上限保存：WebUI `change+blur` 统一提交，`pollin_max` 加 600ms `input` 防抖，面板重绘不丢值；
  服务端 `pollin_max` 落 `[config] 采粉上限=...` 日志；HTTP 落盘/清空/非法值已有回归用例。
- 验证：423 单测 OK；闸门全绿；临时后端起浏览器实测输入 7 → `data/config.json` 落盘 `"7"`，
  测试后已还原为 `""`。

---

## 2026-12-08 · 兜底运行 / 断线恢复（离线部分已实现）

背景：`faa_log_20261208_135657.txt` 社交采粉第 9 页出现「提示」弹窗（疑似网络断线），
翻页模板分数从 1.000 跌到 0.435；当时无环境级恢复机制，用户手动停止。

用户决策：预算 2/1/60s；不做手动停止续跑；只重启游戏客户端；普通业务失败不重启；不做 UI。

已实现：

- `ocr_engine/engine/_recover.py`：`RecoverRequired` + `RecoveryBudget`（单轮 2、单模块 1、间隔 ≥60s）。
- `ocr_engine/engine/_progress.py`：任务级账本（原子写）；`run_daily` 入口覆盖旧账本，手动停止 `finish("stopped")`。
- `data/blockers.json`：`network_lost`（`all=["提示"]` + 网络关键词 + `region_rel`，`severity=recover`）；
  2026-12-09 实机校准正文/按钮并新增 `network_away`（标题漏读时按正文「暂离拉贝尔大陆/是否重新连接」兜底）；
  通用「提示」关不掉 → `blocker_unclosable`。
- 检查点：`social.water/shine/mine/rabbit/pollin`、`claim.online/party/hb/fairyland`、
  `plant.harvest/flower`、`daily.scroll/hot_sale/baobao/like`。
- `run_daily`：`RecoverRequired` → 清弹窗 → `flow_startup` 阶段修复（need_restart 才重启游戏）→
  重跑模块（已完成任务自动跳过）；同一模块累计 2 次归位/导航失败 → `environment_stuck`；
  停止优先；恢复失败终止本轮。
- 接入点：`run_navigate`、`retry_loop`、`ensure_home`、`friend_pollin`、pollin 翻页/回列表失败。
- 测试：`test_run_progress.py`(6) / `test_blockers_network.py`(12) / `test_checkpoint_resume.py`(6) /
  `test_recover.py`(11)；全量 458 OK；闸门全绿（仅既有 dotnet 警告）。
- 方案文档：`docs/RECOVERY_PLAN.md`。

实机验证（2026-12-09）：

- ✅ 断线弹窗采集（1920×1080）：标题「提示」(959,338)、正文「您已暂离拉贝尔大陆，是否重新连接？」(956,505)、
  按钮「取消」(754,706)/「确定」(1164,705)。截图存于 `debug/network_lost_20261209.png`。
- ✅ 第二变体（1280×720 引擎工作区）：标题「提示」(639,226)、正文「拉贝尔大陆有些繁忙，请重新登录看看哦。
  反复登录不上请联系微信公众号…」、按钮「确定」(636,464)；已新增 `network_busy` 兜底。
- ✅ 点击「确定」后去向：**回到登录页**。`_recover_game` 自动执行 `flow_startup`：
  登录 → 点击进入游戏 → 签到中 → 点击签到/关奖励/关签到面板 → 户外 → `ensure_home`；
  `_recover_game=True`（84.9s），最终 `stage=in_game`。该路径**无需重启游戏客户端**。
- 剩余实机：`need_restart`（不可识别界面）重启路径、social 采粉中断后的检查点续跑、预算 2/2 耗尽、停止优先。

---

## 2026-12-11 · 两轮日志分析与归位失败兜底修复

分析对象：`faa_log_20261209_193225.txt`（健康基线）与 `faa_log_20261211_182218.txt`（失败轮）。

- 12-09：ok=7 / fail=0，39分31秒；15 个检查点全部完成；social 21分22秒、daily 7分10秒，无环境级异常。
- 12-11：ok=1 / fail=6，48分44秒；social 采粉 22 次后收尾 `_home_ok=False`，`social.pollin` 未完成；
  随后 energy/claim/daily/idle 被“归位失败短路”各 4~5 秒跳过；全程无 `[恢复]` 日志。
- 根因：
  1. pollin 内部 `ensure_home` 失败只置 `_home_recover_failed`，`run_module` 在下一个模块开头短路记 fail，
     **没有转成 `RecoverRequired`**；
  2. 画面停在花园/好友列表，`detect_startup_stage` 会判 `in_game`，轻量恢复无法真正清除卡死状态。
- 修复：
  - `run_daily` 新增 `_upgrade_home_recovery()`：模块结束后若 `_home_recover_failed=True`，
    升级为 `RecoverRequired("home_unreachable")`，进入恢复预算流程；
  - `_recover_game` 对 `home_unreachable` / `environment_stuck` **强制 `restart_app()`** 关闭并重启游戏客户端，
    再跑 `flow_startup`；`network_lost` / `blocker_unclosable` 保持轻量路径；
  - 恢复后重跑当前模块，检查点自动跳过已完成任务（12-11 场景会跳过 plant、social 家族活动等 6 项）。
- 测试：新增 7 条（归位升级 3 + 强制重启 4）；全量 465 OK；闸门全绿（仅既有 dotnet 警告）。
- 待实机：复现“采粉收尾卡在花园”并确认自动重启后继续 social.pollin；`need_restart` 独立演练；预算 2/2 与停止优先。

---

## 2026-12-14 · 工作区整理与文档同步（里程碑 118）

> 主题：四轮目录整理收口 + 文档与代码实况对齐。**无功能改动、无 API/流程契约变更**。

### 工作区整理（四轮，累计释放约 6.25 GB）

| 轮次 | 范围 | 结果 |
|---|---|---|
| 第二轮 | `FlowerAutoAssistant/build/{dist,ziptest,wpf,release/FAA-1.0.0}`、`native/FAA.WpfGui/bin` | 删除可重建构建产物，约 1.58 GB；保留 `build/release/FAA-1.0.0-win-x64.zip` 与 `native/dist` |
| 第三轮 | `_lab/` | 删除 `native_ui/dist`（155.1 MB）；`native_ui` 与 `ocr/refactor` 历史快照归档 `_backup/20261213/lab/`（约 7.6 MB）；`legacy/` 与 `build/config_backup.json` 归档 `_backup/20261213/repo/` |
| 第四轮 | `_coagent/FAA_basis-zcode/`（由 zcode 自行执行） | 释放 **4,371.0 MB / 49,823 文件**：`_merge_verify/`、10 份重复 `crops_dev_regen/`、原生 UI 与重构基线树构建产物；工作区 5.9 GB → 1.5 GB，证据/源码零删除 |
| 收尾 | `_collab/_scratch/` | 8 个旧探针脚本（22 KB）归档 `_backup/20261213/collab/_scratch/` |

- `_lab` 现仅 `ocr/`（已 no-go）+ README；`_collab` 仅 `README.md` / `审阅通报.md` / `审阅台账.jsonl` / `inbox/` / `handoff/` / `merged/`。
- 校验：每轮后 `git status` 干净、离线单测 465 通过、`check_project.py` 全绿。
- 任务书与回执：`_collab/inbox/zcode-developing/TASK_CLEANUP_20261213.md`、`_coagent/FAA_basis-zcode/_cleanup_20261213/CLEANUP_RECEIPT.md`。

### 文档同步（对齐代码实况）

- 步骤类型数：**46 → 51**（新增 `if_stage` / `if_enabled` / `party_remain` / `launch_app` / `restart_app`），
  同步 `README.md`、`docs/FLOWS.md` §10、`docs/PROJECT_GUIDE.md` §3.6；权威来源标注为 `ocr_engine/engine/_flowexec.py`。
- `docs/PROJECT_GUIDE.md` §4：状态行由 `AS OF 2026-10-24 / 里程碑 104` 更新为 `AS OF 2026-12-14 / 里程碑 117`，
  补齐 105-117 与 12 月里程碑速览；已完成能力补入种植/收获、花仙乐园、购买种子、WPF 客户端、环境级恢复。
- `docs/PROJECT_GUIDE.md` §5：种植待办改为「浇水/施肥/授粉待开发」（`plant_flower`/`plant_harvest` 已落地）；
  待实机项改为「C1-C65 以台账为唯一权威」。
- `docs/RELEASE_PLAN_1.0.md`：基线数由 `80/80 · 65/65 · 100/100` 更新为 `465 单测 · WPF 78/78 · 闸门全绿`；
  「46 种步骤」→ 51 种。
- `legacy/` 引用清理：`README.md`、`docs/PROJECT_GUIDE.md`（§2.2 目录树、§2.3 分区表、§9 J 区）、
  `docs/DEV_PROMPT.md`（分区表）、`PROGRESS.md`（§5 文件清单）均改为指向 `_backup/20261213/repo/legacy/`。
- `native/README.md`：删除指向 `_lab/ocr/refactor/` 的过时说明（该路径已归档，正式入口为仓库根 `webui_app.py`）。
- `PROGRESS.md` §2 增加历史留档提示，避免把 2026-08 的进度误当现状。

---

## 2026-12-14 · 截图加速（MuMu EmulatorExtras）· SC1（里程碑 119）

> 需求（用户 2026-12-14）：「截图时间可能仍然过长，是否能优化截图-OCR 耗时？我注意到，MAA 有专门的
> MuMu 模拟器加速截图模式，可以将 500ms 的截图优化到 20ms。」并要求**保留原方案作备用、设置里可切换、默认原方案**。

### 前置实测（P0 探针，只读，未改主仓）

- 脚本 `_dev/workbench/probe_mumu_screencap.py`；报告 `_dev/workbench/PROBE_MUMU_SCREENCAP_20261214.md`。
- 各 200 次独立进程实测：

| 配置 | 建连 | P50 | P95 | 失败 |
|---|---:|---:|---:|---:|
| 现状（默认位掩码，无 extras） | 4.7 s | **538.2 ms** | 602.0 ms | 0/200 |
| 单开 `EmulatorExtras(64)` | 2.1 s | 22.9 ms | 32.4 ms | 0/200 |
| 组合位掩码 `127` | 9.7 s | 22.7 ms | 33.0 ms | 0/100 |
| **默认位掩码 + extras config** | 4.6 s | **18.3 ms** | **19.9 ms** | 0/100 |

- **关键发现 1**：`MaaAdbScreencapMethodEnum.Default = −57 = 0xC7`，**bit6(64) 本就置位** ——
  加速只需额外传 `config`，不必改 `screencap_methods`；MAA 的 `speed_test` 会自选最快通道。
- **关键发现 2**：单开 `64` 时，错误 path / 错误 index / enable=false 三种情况均 `connected=True`
  但截图抛 `RuntimeError("Failed to get cached image.")` —— **静默硬失败**，绝不可用。
  而默认掩码 + extras config 在同样三种错误下**自动回落 ADB 通道**（约 590 ms），不硬失败。
- **帧一致性**：两通道均 `(720,1280,3)` uint8；跨通道 mean 差 0.52、`>8` 像素 1.99%，
  小于同通道连拍的自然抖动（mean 0.19~0.26、`>8` 0.80~1.22%）；交换 R/B 后差异升至 21.05，
  确认 BGR 顺序一致。可直接替换。

### 实现（默认 off，保留原方案）

- `config/schema.py`：新增 `screencap_accel`（enum `off\|auto\|on`，**默认 `off`**）与 `mumu_path`（text，默认空）；
  登记 `DEFAULTS` 与 `EXAMPLE_ORDER`。
- `data/config.example.json`：同步两键。
- `ocr_engine/engine/_device.py`：
  - `_resolve_mumu_root()` —— 定位含 `nx_main/sdk/external_renderer_ipc.dll` 的目录；
    顺序 = `config.mumu_path` → 从 `adb_path` 反推（adb 在 `<root>/nx_main/` 下）→ 常见安装位置；
    只做存在性判断，不加载 DLL。
  - `_screencap_config()` —— `off`→`{}`（与改动前逐字节等价）；`auto`→探测到才返回 extras 配置，否则 `{}`；
    `on`→同 auto，探测失败多打一行提示。
  - `_connect_locked()` —— 传 `config=self._screencap_config()`，**不传 `screencap_methods`**（保持 `0xC7`）。
  - 连接后按首帧耗时（P0 实测 extras ≈18ms / ADB ≈540ms）判定实际通道，写入 `_ocr_stat["shot_channel"]`；
    **仅在加速开启时**打印与统计，默认 off 时日志零漂移。
- `ocr_engine/engine/_core.py`：新增 `_shot_channel` 初始值 `""`。
- `ocr_engine/engine/_ocr.py`：`[OCR统计]` 截图段末尾按需追加 `· 通道 extras|adb`（无值时完全不追加）。
- `transport/http/status.py`：`/api/daily` 回显两键。
- `transport/http/contracts.py`：`DailyResponse` 补两字段（golden 测试随之对齐）。
- `webui.html`：识别设置新增「截图加速(MuMu)」下拉（off/auto/on，默认 off）与「MuMu 安装目录」输入框，
  附说明段落；回显与 `onchange` 提交走既有 `set_config`。
- WPF：`FaaProxy.SetConfigKeys` 加两键；`DailyPlan` 模型加两字段；`SettingsViewModel` 加
  `ScreencapAccel`/`MumuPath` 属性与 `CommitMumuPath()`；`SettingsPage.xaml` 加两行控件（含 ToolTip）。

### 验证

- 新增 `tests/test_screencap_accel.py` **9 项**：默认/显式 off 返回空 config、非法值回落 off、
  auto/on 探测不到时静默返回空、探测到时只含 `extras` 键、adb 路径反推 MuMu 根、手填路径优先。
- Python 单测 **465 → 474 全 OK**；闸门全绿（配置键 40→42、面板键 ⊆ 白名单、WPF 42 键一致、
  51 种步骤 / 480 处 / 未知 0、149 个 `.py` 通过）。
- WPF：`dotnet build` **0 警告 0 错误**；`dotnet test` **78/78 通过**。
- 本机实测三档输出：默认/off → `{}`；auto/on → 正确产出
  `{"extras":{"mumu":{"enable":true,"path":"D:\\Program Files\\Netease\\MuMu","index":0}}}`；
  手填错误路径时忽略并回落自动探测（仍成功找到 MuMu）。

- 使用方式

- **默认不改变任何行为**（`screencap_accel` 默认 `off`，走原 ADB 通道）。
- 需要加速时：WebUI 右栏「识别设置 → 截图加速(MuMu)」选 `auto` 或 `on`，或在 WPF「设置 → 识别」切换，
  然后**重启服务生效**（连接时读取配置）。
- 预期收益：按 12-14 日志截图 1,004 次 × 492 ms ≈ 494 s，加速后约 18 s，**整轮约省 7.9 分钟（-21%）**。

---

## 2026-12-15 · 文档收口 + F1/F2 修复 + 模板观测（里程碑 120）

> 主题：按 `docs/DEV_PLAN_20261215.md` 执行短期滚动计划。纯文档 + 流程缺陷修复 + 观测增强。

### 文档收口（阶段 A）

- `CHANGELOG.md`：`Unreleased · Added` 补 SC1（截图加速）条目。
- `docs/API_CONTRACT.md`：`/api/daily` 示例补 `screencap_accel` / `mumu_path` 两字段与说明。
- `docs/PROJECT_GUIDE.md`：状态行更新为 AS OF 2026-12-15、HEAD `9319918`、里程碑 119；
  根目录白名单补 `_lab/` 与保留项 `config/` / `debug/` / `debug.log`。
- `docs/DEV_PROMPT.md`：根目录白名单同步补 `_lab/` 与保留项说明。
- `docs/RELEASE_PLAN_1.0.md`：单测数 465 → 474；`148 个 .py` → 149 个。
- `_collab/inbox/zcode-developing/README.md`：平台硬化行状态改为 DONE · MERGED（里程碑 114）；
  C 类项数 64 → 65（实际 C1–C65）。
- `_dev/workbench/PERF_SCREENSHOT_OCR_20261214.md`：状态改为 P0/P1 已完成并提交。
- 删除 `FAA_basis/.screenshots/`（空目录，仅空 `.tmp`）。
- 新增 `_collab/inbox/zcode-developing/TASK_CLEANUP_20261215.md`（委托 zcode 清理
  `_fake_layout/` + `_fake_layout_r2/`，约 345 MB；`_fake_r3` 保留），并在 README 加 PENDING 行。

### F1 修复：startup 登录链词表

- `flows/flow_startup.json` 登录链首步 `wait_text` 词表补 `登录` / `登录其他账号`（保留 `exact: true`）：
  原词表缺这两个词，而 `detect_startup_stage` 判 login 的证据即此二者（整块等值）或含 `****`；
  12-14 日志登录页只有 `登录`@754,393 / `登录其他账号`@754,479，原词表导致 30 次探测全 MISS、白等 30 s（约 100 s）。
- `docs/FLOWS.md` §1 同步登录链入口等待词表说明。
- `tests/test_startup_stage.py` 新增 `test_login_wait_keywords_include_login_variants`：断言 exact wait_text
  词表含 `登录` 与 `登录其他账号`。

### F2 修复：click_row_button 找行方向

- `ocr_engine/engine/_collect.py` `click_row_button` 新增 `start_direction` 参数：
  默认 `-1`（先向上翻，保既有行为）；显式设 `1` 则先向下翻。
- `flows/flow_daily_task.json` `daily.baobao` 链的 `click_row_button` 加 `start_direction: 1` + `max_rounds: 12`：
  该链在重开手账后执行、手账位于列表上段，原向上翻 5 轮撞边后只剩 2 轮向下、到不了目标行
  （12-14 日志 8 轮未命中；采集留档第 5 轮确有「在花园中照顾小花宝一次 0/1」）。
- `docs/FLOWS.md` §6 同步花宝链方向修订。
- `tests/test_click_row_button_direction.py` 新增 3 项：缺省向上翻、start_direction=1 向下翻、
  baobao 链含 start_direction=1 且 max_rounds>=10。

### 模板耗时观测 + T6 标定

- `ocr_engine/_stat.py` `_new_ocr_stat()` 追加 `tm_n` / `tm_t`（纯新增键）。
- `ocr_engine/engine/_template.py`：`locate_template` / `locate_template_all` 加耗时观测包装，
  原实现下沉为 `_locate_template_impl` / `_locate_template_all_impl`（匹配数学/判定不变）。
- `ocr_engine/engine/_ocr.py` `_print_ocr_stat`：截图段后按需追加 `· 模板 N 次 Xs`（仅 `tm_n>0` 时输出）。
- 新增 `_dev/dev_tools/calibrate/template_calibration.py`（离线只读）：按引擎同款协议逐帧取最高分，
  输出 38 模板分数分布到 `_dev/workbench/template_calib_20261215.{json,md}`；运行中（16 分钟+，继续等待）。

### 验证

- Python 单测 **474 → 478 全 OK**（F1 +1、F2 +3）；闸门全绿（150 个 `.py` 通过；51 种步骤 / 480 处 / 未知 0）。
- SC1 轻量复验：`off` 下 config 为空；`auto` 下探测到 MuMu 并启用 extras；30 帧实测 P50 **22.1 ms / P95 26.9 ms**。
- 待补：T6 标定报告完成后回写；zcode 任务书回执后复核。

---

## 2026-12-25 · SC1 实机验证 + 通道统计修正 + 清理验收（里程碑 121）

> 主题：SC1 截图加速首次实机整轮验证；修正通道统计观测缺陷；zcode 清理验收；T6 标定报告结论。
> 承接里程碑 120 的两项「待补」（T6 报告回写、zcode 任务书回执复核）。

### SC1 实机验证（加速生效）

- `data/config.json` 的 `screencap_accel` 由 `off` 改为 `auto`（改前备份至 `%TEMP%\config_backup_20261225.json`）。
- 引擎 `connect()` 输出 `[截图加速] 首帧 39ms -> 实际通道=extras(加速)`；只截图不点击实测 30 帧：
  **P50 22.4 ms / P95 25.8 ms / mean 22.8 ms**，shape `(720,1280,3)`
  （P0 探针 ADB 通道基线 P50 538.2 ms / P95 602.0 ms）。
- 整轮实测（`_dev/workbench/run_20261225.log`）：`startup` 截图 16 次 0.30 s（**18.8 ms/次**）、
  `plant` 截图 42 次 1.00 s（**23.8 ms/次**）；12-14 日志基线为 1,004 次 494.3 s（492 ms/次）。

### 通道统计缺陷修正（提交 `4fd7c6d`，未推送）

- 现象：`[OCR统计]` 末尾的 `· 通道 xxx` 恒不输出。
- 根因：`ocr_engine/engine/_device.py` 连接时把通道写进 `self._ocr_stat["shot_channel"]`，
  而 `ocr_engine/engine/_orchestrate.py` 每个模块开头 `self._ocr_stat = _new_ocr_stat()` 重建统计，把该键冲掉。
- 修复：`ocr_engine/engine/_ocr.py` 改读引擎实例字段 `self._shot_channel`（连接时赋值，不随模块重置）；
  `getattr` 兜底保证默认 `off` 时输出零漂移。
- 验证：478 单测全 OK；冒烟双态 —— `extras` 输出 `· 通道 extras`，空通道不输出该字段。

### F1 离线验证（实机未覆盖）

- 用 `data/fail_cache/index.jsonl` 中 12-14 `等待超时:['切换','点击进入游戏','进入游戏']` 记录的 22 个 OCR 块复核：
  原词表 exact 命中「无」，新词表命中 `['登录', '登录其他账号']`（含 `****` 的块为 `186****61`）。
- 实机未覆盖：本次从户外主界面启动，`detect_startup_stage` 判 `in_game`，不走登录链。

### T6 标定报告结论：不可用，P3 暂缓

- 报告与实机分数对不上：实机 `chat_collapse.png` 0.978 / 0.988、`close_corner_pink.png` 0.866 / 0.873、
  `close_online_small.png` 0.898 / 0.960，而报告 max 分别为 0.0000 / 0.0943 / 0.0000。
- 根因（非口径问题：帧集与模板均为 1280 宽，`ref=1.0`，尺度与引擎一致）：
  ① 80 帧全部取自 `fail_archives` 排序前 80 个（27 个失败事件 × 3 帧），`debug/` 的 27 帧未进样本、`fail_cache` 无图片；
  ② 失败存档只覆盖「出问题的场景」，与模板命中判定所处的正常场景结构性错位；
  ③ 报告 MD 表头 7 列而数据行只有 6 个单元格（`p50` / `p90` 之间漏 `|`），p90 列整体错位；
  ④ `near_0.85` / `near_0.92` / `near_0.985` 临界档计数只写 JSON 未进 MD；脚本未实现 `region_rel` 与 `ref` 缩放。
- 结论：P3（T4 两帧投票 / T3 前置收窄）不基于该报告排期；需重做 T6，或改用实机日志的模板分数作分布源。
- 附带新数据：模板匹配单次约 **420 ms**（`startup` 4 次 1.68 s、`plant` 8 次 3.47 s），
  12-14 日志无此统计 —— 正是 T3 前置收窄可直接削减的成本。

### zcode 清理验收（承接里程碑 120 待补项）

- `_fake_layout/` 与 `_fake_layout_r2/` 已删除；`_fake_r3/` 完好（766 文件 / 202.2 MB）。
- zcode 工作区（主 agent 实测）：16,534 → **15,561 文件** / 1,427.5 → **1,082.2 MB**；
  zcode 回执报 974 文件 / 345.2 MB、0 错误。
- 验收：478 单测 OK、闸门全绿、主仓无本任务产生的改动；回执已回填 `TASK_CLEANUP_20261215.md` §4。

### 文档同步

- `_collab/inbox/zcode-developing/README.md`：12-15 清理任务行 PENDING → DONE。
- `docs/DEV_PLAN_20261215.md` 按其 §9 复位规则到期重写为 `docs/DEV_PLAN_20261225.md`（`git mv` 替换，不留多份历史版）。

### 验证

- Python 单测 **478 全 OK**；闸门全绿（JSON 20/20、51 种步骤 / 480 处 / 未知 0、11 个 flow JSON、
  150 个 `.py`、协作区 0 待合并 / 95 已归档、webui 契约与 WPF 42 键对账一致）；
  唯一 WARN：`dotnet` 不在 PATH（既有，非阻断）。

### 整轮结果（补录）

- 整轮 11:11:46 → 11:46:03，共 **34 分 17 秒**（12-14 基线 37 分 13 秒，−2 分 56 秒）；
  编排 **ok=5 / skip=0 / fail=1**（daily；12-14 为 fail=2）。
- 截图 **1,210 次 / 20.84 s（17.2 ms/次）**，12-14 基线 1,004 次 / 494.3 s（492 ms/次）→ **省 473.5 s（−95.8%）**。
- 模板 **124 次 / 49.64 s（约 400 ms/次）** —— 12-14 日志无此统计，属本轮新增可见成本。
- 整轮 OCR：全图 542 次 573.44 s · 区域 457 次 325.45 s · 拆分 251 次 218.16 s · 直调 64 次 48.87 s。
- 模块耗时：social 18 分 29 秒 · daily 7 分 50 秒 · claim 4 分 25 秒 · energy 1 分 29 秒 ·
  plant 1 分 14 秒 · startup 50 秒。
- **F2 实机验证通过**：`click_row_button` 以 `start_direction=1` 向下翻 5 轮命中「在花园中照顾小花宝一次」
  → 点「前往」(1047,372) → `[消失成功]` → `daily.baobao` 完成；同模块「热卖套装」链仍默认向上翻 4 轮命中（旧行为未变）。
- **F1 仍未定论**：环境恢复时走了完整登录链，18 次未命中**全部发生在客户端重启后的加载期**
  （`正在初始化 14.2%→85%` / `正在检测装扮资源` / `正在进入游戏 94%`），第 19 次探测命中；
  登录页出现时命中 `(1228,110)`，等待成功行不打词，无法判定命中的是新加的 `登录` 还是原有的 `切换`。
- **daily 失败原因已转移**（F2 修好后仍失败）：`at_home_main` 要求「不在任何花园」，而未识别场景的兜底动作
  「户外底栏『家园』在屏 → 点击回家」把引擎送进**自己家园** → 判据恒假 → 归位失败（L2197）→
  登记 `_home_recover_failed` → 重跑时模块开头轻验同样判否 → 短路跳过（L2206）→ daily 失败，
  并额外触发「重启客户端 + 重新登录」（约 8 分钟）。已登记为 **D22**。
- **用户裁定（2026-12-25）**：daily 判据放宽到「在家园即可」（自己 / 好友花园同等），其它判据一律不考虑；
  daily 归位改为**兜底性回归**——轮询点击可能的关闭按钮并探测是否在花园内，不做导航；
  失败如实记录但**不升级环境恢复、不重跑、不短路**；**不改 `at_home_main` / `ensure_home` 全局语义**。

---

## 2026-12-25 · daily 归位兜底回归（D22）+ 整轮观测补齐（里程碑 122）

> 主题：按用户裁定实施 D22 —— daily 判据放宽到「在家园即可」、归位改为兜底性回归；并补齐整轮统计口径。

### daily 归位兜底回归（D22）

- `pollin/navigation.py` 新增 `ensure_garden_fallback(eng, rounds=4)` 与 `_daily_close_candidates(eng, img)`：
  每轮截图 → `in_garden` 命中即成功（**自己 / 好友花园同等**）→ 否则 `clear_blockers` → 关闭候选
  （锚点档 `close_dialog(only_types=["anchor_color"])` → 右上角模板档 `click_top_right_close`
  → 已知 ✕ 模板 `shell_close` / `delegate_close` / `friendlist_exit`）→ `wait_screen_change` 复核；
  连续 2 次无变化即如实放弃。**不做导航、不盲点、不用 back**；失败**不**登记 `note_home_recover_failed`。
- `ocr_engine/engine/_steps.py` `_step_ensure_home` 新增 `mode="garden_fallback"` 分支：
  失败**不** `report_failure`、**不** `guard_recover_blockers`、**不** `_note_env_failure`（不升级恢复）。
- `flows/flow_daily_task.json`：全部 6 处 `ensure_home` 步骤加 `"mode": "garden_fallback"`。
- `ocr_engine/engine/_orchestrate.py`：`run_module` 入口轻验与 `_upgrade_home_recovery` 均豁免 `daily`
  （不短路、不升级环境恢复、不重跑）。
- **未改** `at_home_main` / `ensure_home` 全局语义 —— startup / plant / social / energy / claim 门控零变化。

### 整轮观测补齐

- `[OCR统计] 整轮` 行补 **截图 / 模板 / 通道** 三字段（`_stat_add` 早已累加 `shot_n` / `shot_t` / `tm_n` / `tm_t`，
  仅打印格式缺失；通道读引擎实例字段 `self._shot_channel`）。里程碑 121 的整轮截图/模板数据即手工加总模块行所得。

### 验证

- 新增 `tests/test_daily_garden_fallback.py` **9 项**：在花园即成功 / 关闭候选后进花园 /
  无候选连续 2 次如实放弃且零点击 / 轮数用尽如实 False / 兜底模式不记失败不升级 / 默认模式行为不变 /
  daily 不升级恢复而其它模块照旧 / daily 全部 `ensure_home` 带 `mode`。
- Python 单测 **478 → 487 全 OK**；闸门全绿（唯一 WARN：`dotnet` 不在 PATH，既有）。
- 提交 `c1a7bbc`（6 文件 +293 −7）；**未推送**。

### 实机验收（2026-12-25 16:01 轮，已补录）

- 整轮 16:01:11 → 16:20:33，共 **19 分 22 秒**；编排 **ok=7 / skip=0 / fail=0**（上轮 ok=5 / fail=1）。
- **daily 归位兜底回归生效**：4/4 `[daily归位] 已在花园内(自己/好友均可) -> ok`，无短路、无重启客户端、无 `[失败]`。
- **通道标签生效**：7/7 模块 `[OCR统计]` 末尾含 `· 通道 extras`（上轮因修复前已加载模块而缺失）。
- **整轮统计新字段生效**：`截图 678 次 11.77 s · 模板 100 次 36.09 s · 通道 extras`（无需再手工加总模块行）。
- 数据：截图 678 次 / 11.77 s（17.4 ms/次）；模板 100 次 / 36.09 s（361 ms/次）；
  OCR 整轮 全图 270 次 290.13 s · 区域 236 次 179.81 s · 拆分 198 次 172.24 s · 直调 53 次 35.42 s；
  粗 OCR 社交面板「好友」8/8 (100%)。
- 模块耗时：social 10 分 26 秒 · claim 3 分 0 秒 · daily 2 分 26 秒 · energy 1 分 18 秒 ·
  plant 59 秒 · startup 49 秒 · idle 24 秒。
- **口径提醒**：本轮是当天第二轮，手账任务已在 11:11 轮完成（`daily_tasks` 第 2~8 轮「已领取成功 → 跳过领取定位」；
  `热卖套装 1/1`、`照顾小花宝 1/1`、`献上点赞 2/2` 均判已完成）→ daily 仅 2 分 26 秒、OCR 次数明显少于上轮，
  **耗时 / OCR 与上轮不可直接对比**。
- **仍未覆盖**：① 好友花园起跑时 daily 各链行为（本轮 4 次归位均「已在花园内」直接成功，未遇该场景）；
  ② 兜底回归的「关闭候选点击」分支（本轮未触发，目前仅 9 项单测覆盖）。
- 日志：`_dev/workbench/run_20261225b.log`；分诊无 `[失败]` 行，异常签名全为常态负判定。
