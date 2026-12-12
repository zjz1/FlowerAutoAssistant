# 兜底运行与断线恢复方案（文字版）

- 日期：2026-12-08
- 状态：**离线部分已实现**；实机断线弹窗采集与验收待模拟器可用后补做
- 触发背景：`faa_log_20261208_135657.txt`（19 分 19 秒）；社交任务好友采粉末段出现「提示」弹窗，疑似网络断线；模拟器随后被关闭，断线弹窗未能实时采集。

## 0. 决策落地（2026-12-08 用户确认）

1. 恢复预算：**单轮最多 2 次、单模块最多 1 次、间隔 ≥60s**；
2. **不设计**「手动停止后继续未完成」入口；
3. **只重启游戏客户端**，不自动重启 MuMu 模拟器；
4. **普通业务失败不触发重启**（只记 failed，继续其它任务）；
5. **不做**未完成/恢复相关的 WebUI/WPF UI（后端日志为准）。

已实现的离线部分：
- `ocr_engine/engine/_recover.py`：`RecoverRequired` + `RecoveryBudget`；
- `ocr_engine/engine/_progress.py`：任务级进度账本（原子落盘，仅本轮自动恢复使用）；
- `data/blockers.json` + `_blockers.py`：`network_lost`（severity=recover）与通用「提示」关不掉升级；
- 任务检查点：social/claim/plant/daily 的 `if_config` 分支 + 手账首轮 `claim_scroll`；
- `run_daily` 恢复编排：清理弹窗 → 启动链修复（need_restart 时关游戏重启）→ 重跑当前模块（跳过已完成任务）；
- 环境失败阈值：同一模块累计 2 次归位/导航失败升级恢复；
- 新增离线单测 `test_run_progress.py` / `test_blockers_network.py` /
  `test_checkpoint_resume.py` / `test_recover.py`。

待实机补做：
- ✅ 2026-12-09 断线弹窗已采集/校准：
  1) 变体一（1920×1080）：标题「提示」、正文「您已暂离拉贝尔大陆，是否重新连接？」、按钮「取消」/「确定」；
  2) 变体二（1280×720 引擎工作区）：标题「提示」、正文「拉贝尔大陆有些繁忙，请重新登录看看哦…」、按钮「确定」；
  `detect_blocker` 实帧命中 `network_lost`，干跑定位「确定」成功。
- ✅ 点击「确定」后去向：**回到登录页**；`_recover_game` 自动跑 `flow_startup`（登录 → 进入游戏 → 签到 → 归位），
  `_recover_game=True`（84.9s），最终 `stage=in_game`，该路径无需重启客户端。
- 剩余断线演练：`need_restart` 重启路径；social 采粉中断后的检查点续跑；停止优先；预算 2/2 耗尽。

---

## 1. 日志分析结论

### 1.1 时间线

| 阶段 | 时间 | 耗时 | 结果 |
|---|---|---|---|
| startup | 13:37:28 → 13:38:08 | 40s | 成功进入游戏并归位 |
| plant | 13:38:08 → 13:40:03 | 1m55s | 收获 + 种植 60 株白色桃花成功 |
| social | 13:40:03 → 13:56:47 | **16m44s（占 87%）** | 家族活动完成；好友采粉采到 11 次；第 9 页翻页连续失败；用户手动停止 |
| energy/claim/daily/idle | — | — | 未执行（social 被停止） |

### 1.2 关键证据

1. social 前半段（家族活动）正常：
   - 摇钱树浇水 0/3 → 1/3，计数复核通过；
   - 闪耀委托挑战领取后 `loop_text` 判定不可再领并退出；
   - 矿洞探险每日礼包领取成功，`明日再来` 判定正常；
   - 守望兔子因 `weekday=1`（周一）不在开放日 `[4,5,6]`，按设计跳过。
2. 好友采粉从 13:41 左右持续到 13:56：
   - 密友 0 次；好友 11 次；
   - 第 4、8 页各出现 1 个底行标记「点击被吞」，重试 3 次后如实记 fail；
   - 第 9 页翻页时 `friend_page_jump` 模板分数从常态 **1.000 跌到 0.435**，连续 3 次未命中；
   - 同帧 OCR 出现 `提示` 块 @(639,225)，此前各页均无该块；
   - OCR 仍能读到好友列表背景（密友/好友/黑名单、页码 50/245），说明是**半透明模态弹窗盖住底部「跳」按钮**，不是画面完全黑屏。
3. 用户 13:56:47 点击停止；日志最后一行 `编排已由停止请求中断 (2 ok)`。此后 MAA 日志仍能正常 screencap，直到 13:57:09 控制器销毁，说明**ADB/模拟器本身没有断**，是游戏内网络会话断开。

### 1.3 现有机制为什么没兜住

| 环节 | 现状 | 缺口 |
|---|---|---|
| 弹窗识别 | `data/blockers.json` 已有通用「提示」条目（`notice_prompt`），但只在 `close_dialog` 无常规关闭按钮、`ensure_home` 每轮开始时调用 | 好友采粉翻页失败路径、`retry_loop`/`navigate` 失败路径不查阻断层，弹窗一直没人处理 |
| 翻页失败 | `goto_page` 重试 3 次后仅打印并返回 False | 不区分「普通模板 MISS」与「被弹窗遮挡」，不升级恢复 |
| 模块失败 | `run_module` 收成 `fail`，`on_fail=skip` 跳过该模块继续下一个 | 没有「重启游戏后继续本模块」的能力 |
| 任务进度 | 无任何持久化进度 | 重启后只能整轮重跑，无法做到「跳过已采粉、补做家族任务」 |
| 网络断线 | 无专门判定与恢复阶梯 | 无法区分业务失败 / 环境不可用 |

### 1.4 诊断能力缺口（顺带改进项）

- `[OCR未命中]` 只打印前 10 个 OCR 块，本次弹窗正文很可能在被截断的 13 个块里；
- 建议在「翻页/入口连续失败、模板分数骤降」时自动落一张全帧截图 + **完整 OCR 文本**（tag 如 `network_suspect`），下次断线可直接拿到弹窗全文与按钮坐标。

---

## 2. 采集状态（重要）

- 分析时复查：MuMu 实例 `is_process_started=false / is_android_started=false`，ADB `127.0.0.1:16384` 拒绝连接，桌面无模拟器窗口 → **当前无法截取断线弹窗**。
- 本次先按「提示」标题 + 常见断线文案设计关键词，**上线前必须用实机截图/OCR 校准**（见 §9 P0）。
- 需要采集的内容：
  1. 弹窗标题、正文全文；
  2. 按钮文字（确定 / 重试 / 重新连接 / 重新登录？）及相对坐标；
  3. 点击按钮后的去向（回到游戏 / 登录页 / 进入游戏页）；
  4. 断线时是否仍可点击游戏内 UI（本次日志显示点击被弹窗吞掉）。

---

## 3. 方案目标与原则

### 3.1 目标

1. 遇到「无法继续」的环境问题时，**自动执行最终兜底：关闭游戏 → 重新启动 → 回到游戏 → 继续未完成任务**。
2. 继续任务必须是**任务节点级**的：
   - 已完成的节点跳过（如社交已采粉）；
   - 未完成的节点照常执行（如社交未完成的家族任务），不因顺序靠前/靠后被跳过。
3. 恢复行为有预算、有日志、可停止，绝不无限重启。
4. 普通业务失败（某个入口今天找不到）不触发重启，只记录并继续其它任务。

### 3.2 原则

- **数据驱动**：网络弹窗识别、任务节点清单尽量落在 JSON/配置，不写死在业务代码。
- **检查点前置**：任务完成即落盘，崩溃/重启后最多重跑当前节点。
- **幂等优先**：所有可重复执行的节点必须有「已做则不动」的判据；不满足幂等的节点（种植）额外加守卫。
- **恢复与业务解耦**：业务模块只抛 `RecoverRequired(reason)`，重启/续跑由编排层统一处理。
- **停止优先**：任何恢复动作前先检查 `stop_requested()`；用户停止时绝不重启游戏。

---

## 4. 总体设计

```
┌─────────────────────────────────────────────────────────────┐
│ run_daily（编排层）                                          │
│  ├─ RunProgress（data/run_progress.json，任务检查点）         │
│  ├─ RecoveryManager（恢复阶梯 + 预算 + 日志）                 │
│  └─ run_module（模块执行）                                   │
│       ├─ run_step（步骤分发）→ 检查点跳过/标记                │
│       ├─ blockers（网络/提示弹窗识别）→ RecoverRequired       │
│       └─ ensure_home / navigate / pollin.goto_page            │
│              └─ 失败升级：RecoverRequired                     │
└─────────────────────────────────────────────────────────────┘
```

### 4.1 网络断线识别（blockers 扩展）

在 `data/blockers.json` 新增条目（示例，文案待实机校准）：

```json
{
  "id": "network_lost",
  "name": "网络断开提示",
  "severity": "recover",
  "match": {
    "all": ["提示"],
    "any": ["网络连接", "网络断开", "连接断开", "连接失败",
            "重新连接", "重新登录", "服务器连接"],
    "region_rel": [0.2, 0.1, 0.8, 0.9]
  },
  "dismiss": {
    "strategy": "click_text",
    "text": ["确定", "重试", "重新连接", "重新登录"],
    "region_rel": [0.2, 0.3, 0.8, 0.95],
    "tries": 2
  },
  "note": "标题『提示』+ 网络关键词双条件，降低世界聊天含『网络』字样误判；正文/按钮待实机采集校准。"
}
```

需要给 `_blockers.py` 增加的能力：

1. `match.all`：所有关键词都必须在屏（与 `any` 组合）；
2. `match.region_rel`：候选块限制在弹窗区域；
3. `severity` 字段：`info`（普通覆盖层）/ `recover`（环境级故障）；
4. `dismiss` 后复核：点击后等待 2~3s 重判；仍在 → 返回「未恢复」；
5. `clear_blockers` 返回 `severity`，调用方据此决定是否升级恢复。

调用点补齐：

- `retry_loop` / `run_navigate` 每轮失败、最终放弃前：先 `clear_blockers`；
- `pollin.goto_page` 3 次失败后：先 `clear_blockers`，命中 `network_lost` 且关不掉 → `RecoverRequired`；
- `pollin.open_friend_list` / `ensure_home` 现有失败路径：同样检查；
- `ensure_home` 失败仍按现状记 `_home_recover_failed`，但同时置「环境失败计数」。

### 4.2 任务进度账本（RunProgress）

新增 `app/run_progress.py`（或 `ocr_engine/engine/_progress.py`），持久化到 `data/run_progress.json`，原子写（临时文件 + `os.replace`，复用配置写盘模式）。

```json
{
  "schema_version": 1,
  "run_id": "20261208-135657",
  "date": "20261208",
  "plan": "每日挂机编排",
  "status": "running",
  "modules": {
    "startup": { "status": "done", "attempts": 1, "restarts": 0,
                 "tasks": {} },
    "social":  { "status": "partial", "attempts": 1, "restarts": 1,
                 "tasks": {
                   "social.water":  { "status": "done", "ts": "13:40:31" },
                   "social.shine":  { "status": "done", "ts": "13:40:52" },
                   "social.mine":   { "status": "done", "ts": "13:41:20" },
                   "social.rabbit": { "status": "skipped", "reason": "非开放日" },
                   "social.pollin": { "status": "done", "ts": "13:56:40" }
                 } }
  },
  "recovery": { "restarts": 1, "last_reason": "network_lost", "last_ts": "13:56:50" }
}
```

约定：

- `date` 按本地日期；跨天自动忽略旧账本；
- 新一轮「开始一轮」默认 `run_id` 新建、账本清空；
- 手动停止保留账本，状态置 `stopped`（是否下次可继续见 §10 待定项）；
- 任务状态：`done` / `failed` / `skipped`（配置关闭、非开放日/时段）/ `running`；
- 模块状态：`done` / `partial` / `failed`。

### 4.3 任务检查点（最小侵入）

不新增步骤类型，在现有 `if_config` 任务分支上加可选字段：

```json
{ "type": "if_config", "key": "enable_pollin", "checkpoint": "social.pollin", ... }
```

规则（在 `_step_if_config` 内实现）：

1. `checkpoint` 已 `done` → 打印「[续跑] 跳过已完成: 好友采粉」，整段不执行；
2. `eval_config` 为假 → 不标 done（配置关闭不算完成，避免用户中途打开后仍被跳过）；
3. 分支执行前后记录失败序号（`get_failures`）：
   - 无新增失败 → `mark done` 并落盘；
   - 有新增失败 → `mark failed(reason)`，继续后续任务；
4. 非 `if_config` 的独立节点（如手账首轮 `claim_scroll`）可用同样字段，由 `_step_claim_scroll` 或通用小包装处理；暂不改造最终清算段（可安全重跑）。

首期检查点清单：

| 模块 | 检查点 ID | 对应配置键 / 节点 |
|---|---|---|
| plant | `plant.harvest` | `plant_harvest` |
| plant | `plant.flower` | `plant_flower` |
| social | `social.water` | `enable_water` |
| social | `social.shine` | `enable_shine` |
| social | `social.mine` | `enable_mine` |
| social | `social.rabbit` | `enable_rabbit` |
| social | `social.pollin` | `enable_pollin` |
| claim | `claim.online` | `claim_online` |
| claim | `claim.party` | `claim_party` |
| claim | `claim.hb` | `claim_hb` |
| claim | `claim.fairyland` | `claim_fairyland` |
| daily | `daily.scroll` | 首轮 `claim_scroll` 步骤 |
| daily | `daily.hot_sale` | `enable_hot_sale` |
| daily | `daily.baobao` | `enable_baobao` |
| daily | `daily.like` | `enable_like` |
| energy | 模块级 | 无子检查点，模块完成即 done |
| idle | 模块级 | 无子检查点，模块完成即 done |
| startup | 不设检查点 | 恢复时按阶段重新执行（in_game 会自动跳过登录） |

> `plant_pollinate` 为占位、`enable_baobao_buy` 是花宝辅助开关，不单独设检查点。
> `flow_daily_task` 末尾的二次清算段不设检查点，重跑幂等。

### 4.4 恢复编排（RecoveryManager）

新增 `ocr_engine/engine/_recover.py`（或并入 `_orchestrate.py`）：

```python
class RecoverRequired(Exception):
    """环境级故障：需要重启/重登后继续（非普通业务失败）。"""
    def __init__(self, reason: str, detail: str = ""): ...
```

`run_module` 捕获 `RecoverRequired` 后返回 `"recover"`；`run_daily` 处理：

1. `stop_requested()` → 直接停止，不恢复；
2. 预算检查（默认：单轮最多 2 次重启、单模块最多 1 次、两次重启间隔 ≥60s）；
3. 恢复阶梯（从轻到重）：
   - **L0 弹窗**：`clear_blockers(max_rounds=1)`；网络弹窗若可关且场景恢复 → 直接重试当前模块；
   - **L1 归位失败/环境卡死**：`home_unreachable` / `environment_stuck` **跳过 L0，强制 `restart_app()`**
     关闭并重启游戏客户端（`detect_startup_stage` 会把花园/好友列表误判 in_game，不能只做轻量复核）；
   - **L2 阶段修复**：运行 `flow_startup.json` 的 steps（`detect_startup_stage` 决定走 in_game / signin / update / enter_game / login / need_restart）；
   - **L3 重启游戏**：由 `restart_app` / `flow_startup` 的 `restart_app` 执行（`stop_app → sleep 3 → launch_app → 等前台 → 登录链`）；
   - **不重启模拟器**（用户决策）：ADB/模拟器整体掉线不在本方案内自动处理。

   > 实现约定：恢复时直接 `run_steps(flow_startup.steps)`，**不要调用 `run_flow`/`run_daily` 入口**
   > —— 二者会 `clear_stop()` 并重置模块名/度量，可能吞掉用户刚刚按下的停止请求。
4. 恢复成功后：
   - 清 `_home_recover_failed`、`_scene`、当前模块 OCR 临时态；
   - **重跑刚才失败的模块**（利用检查点自动跳过已完成节点）；
5. 恢复失败/预算耗尽：
   - 记 `[恢复失败] reason=...`，模块记 `failed`，终止本轮（不再继续其它模块，避免在坏画面上空转）；
   - 最终汇总里列出已恢复次数、跳过节点、失败节点。

触发条件矩阵：

| 现象 | 判定 | 动作 |
|---|---|---|
| 网络断线弹窗，点击后恢复 | 可恢复 | L0，重试当前模块 |
| 网络断线弹窗，点不掉/反复出现 | `RecoverRequired("network_lost")` | L0→L2 + 续跑模块 |
| 普通「提示」弹窗关不掉 | `RecoverRequired("blocker_unclosable")` | L0→L2 + 续跑模块 |
| 模块结束 `_home_recover_failed=True`（如采粉收尾卡在花园/好友列表） | `RecoverRequired("home_unreachable")` | **强制重启客户端** + 续跑模块 |
| 同一模块累计 2 次 ensure_home / navigate 失败 | `RecoverRequired("environment_stuck")` | **强制重启客户端** + 续跑模块 |
| 单个任务入口 MISS（如兔子） | 业务失败 | 记 failed，继续其它任务，**不重启** |
| 用户点击停止 | `StopRequested` | 立即停止，**不重启** |

### 4.5 续跑语义（对应用户的例子）

场景：社交模块中「好友采粉」已完成，「家族活动」未完成（或失败），随后断线重启。

1. 账本：`social.pollin=done`，`social.water/mine/shine=failed/缺失`；
2. 重启后运行 startup（已在游戏内则只归位）；
3. 重跑 social 模块：
   - `social.water` → 未完成，执行；
   - `social.shine/mine/rabbit` → 按开关/时段执行；
   - `social.pollin` → 已 done，**跳过**；
4. 最终 social 状态 `partial→done`；不会从采粉继续，也不会跳过家族任务。

### 4.6 幂等性审计（续跑安全前提）

| 任务 | 已完成时的重复执行行为 | 风险 |
|---|---|---|
| 摇钱树浇水 | 读 X/3，已满不点 | 无 |
| 闪耀委托 | `loop_text` 无「参与挑战」即退出 | 无 |
| 矿洞礼包 | 「每日礼包」计数/「明日再来」判定 | 无 |
| 守望兔子 | 已领档位有绿勾；重复点击可能弹提示 | 低 |
| 好友采粉 | 绿花角标已消失，不再采集 | 无 |
| 在线礼包/花灵派对/奇妙花宝/乐园 | 按钮消失或已领标记 | 无 |
| 手账领取 | 行按钮消失/已领取 | 无 |
| 社区点赞 | 已赞行无按钮；每期额度上限 | 无 |
| 浏览热卖/花宝照顾 | 手账进度 `a<b` 门控 | 无 |
| 收获花朵 | 可收获=0 则关面板 | 无 |
| 种植花朵 | 已完成仍重跑可能**再次种植** | 中 |
| 体力任务 | 按顶栏计数算次数，已做则为 0 | 无 |
| 挂机判定 | 只读状态 | 无 |

种植幂等（已具备）：

- `plant.py` 在进入种植前已判「可种槽位为 0（花园已满），跳过种植」与「auto 计划为 0，跳过本次种植」；
- 检查点标记在 `_step_if_config` 分支返回后立即落盘，缩小「已种下但未标记」窗口。

### 4.7 可观测性（本期不做 UI）

- 日志统一前缀：`[恢复]`、`[续跑]`、`[检查点]`；
- 结束汇总：`[恢复] 进度汇总: 已完成/跳过 N 项 · 未完成 M 项 · 失败 K 项`；
- **不新增** `/api/status` 字段，**不改** WebUI/WPF（用户决策 #5）；
- 账本文件 `data/run_progress.json` 仅供本轮自动恢复与诊断，不提供“继续未完成”入口。

---

## 5. 需要改动的文件（预估）

| 文件 | 改动 |
|---|---|
| `data/blockers.json` | 新增 `network_lost`；扩展 `all/region_rel/severity` 语义 |
| `ocr_engine/engine/_blockers.py` | 支持 `all/region_rel/severity`；dismiss 后复核 |
| `ocr_engine/engine/_recover.py`（新） | `RecoverRequired` + 恢复阶梯 + 预算 |
| `app/run_progress.py`（新） | 账本读写、原子落盘、日期/run 作用域 |
| `ocr_engine/engine/_orchestrate.py` | `run_daily` 支持 resume；处理 `"recover"` 结果 |
| `ocr_engine/engine/_steps.py` | `_step_if_config` 检查点；失败路径触发恢复 |
| `ocr_engine/engine/_flowexec.py` | retry/navigate 失败前的阻断层检查与升级 |
| `pollin/list_panel.py` / `pollin/runner.py` | 翻页/回列表失败时检查网络弹窗 |
| `flows/flow_social.json` 等 | 给任务分支加 `checkpoint` 字段（纯数据） |
| `app/run_service.py` / `transport/http/run.py` | 续跑模式参数（可选） |
| `app/status_service.py` / `webui.html` / WPF | 恢复/进度展示（可选） |
| `tests/test_run_progress.py` 等（新） | 账本/检查点/恢复预算/续跑顺序 |

---

## 6. 分阶段实施建议

### P0：实机采集与诊断增强（✅ 采集/校准已完成）

1. ✅ 已采集断线弹窗（两种变体）：
   - 变体一（1920×1080）：标题「提示」@(959,338)、正文「您已暂离拉贝尔大陆，是否重新连接？」@(956,505)、
     按钮「取消」@(754,706)/「确定」@(1164,705)；
   - 变体二（1280×720）：标题「提示」@(639,226)、正文「拉贝尔大陆有些繁忙，请重新登录看看哦…」、
     按钮「确定」@(636,464)；
   - `detect_blocker` 实帧命中；点击「确定」→ 登录页；`_recover_game` 自动登录/签到/归位成功。
2. ✅ `network_lost` 已按实机校准；新增 `network_away`（标题漏读）与 `network_busy`（繁忙变体）。
3. ✅ 命中环境弹窗时 `dump_full_frame` 落全量 OCR + 截图（tag `环境弹窗:...`）。

### P1：进度账本 + 检查点（✅ 离线已完成）

- 新增 `ocr_engine/engine/_progress.py`；
- social/claim/plant/daily 的任务分支与手账首轮 `claim_scroll` 已加 `checkpoint`；
- 单测：跳过/标记/配置关闭/失败重试。

### P2：恢复编排（✅ 离线已完成）

- `RecoverRequired` + 恢复阶梯 + 预算；
- `run_daily` 恢复后重跑模块；
- 单测：in_game 不重启、need_restart 跑启动链、预算、停止优先。

### P3：接入网络检测点（✅ 离线已完成）

- `network_lost` / `blocker_unclosable` / `environment_stuck`；
- 翻页/回列表/导航/归位失败路径已接入；
- **待实机**：断线演练校准触发阈值与弹窗文案。

### P4：文档同步 + 实机验收（进行中）

- `docs/RECOVERY_PLAN.md`、`CHANGELOG.md`、`PROGRESS.md` 已同步；
- 全量单测 + 闸门已通过；
- **待实机**：断线/重启/续跑/停止优先验收。

---

## 7. 测试与验收

### 7.1 单元/离线

- 账本：并发写、原子替换、跨天失效、run_id 隔离；
- 检查点：done 跳过、配置关闭不标 done、软失败标 failed；
- 恢复：网络弹窗可关 → 不重启；关不掉 → 重启一次；预算耗尽 → 停止；
- 续跑：social 采粉 done、家族任务 failed → 只跑家族任务；
- 停止：恢复过程中请求停止 → 不重启、立即退出。

### 7.2 实机

1. social 采粉中制造断线 → 弹窗被识别 → 重启 → 从第 9 页/未完成家族任务继续；
2. 断线后网络恢复，点「确定」即可回游戏 → 不应重启游戏；
3. plant 种植后立即断线 → 检查点已落盘，重启后不重复种植；
4. 用户手动停止 → 绝不重启；
5. 连续两次断线 → 预算 `2/2` 用尽后如实停止并汇总。

### 7.3 验收标准

- 断线后无需人工干预，≤3 分钟内回到游戏并继续；
- 已完成节点零重复（采粉不重采、奖励不重领、种植不重种）；
- 未完成节点不被跳过；
- 所有恢复/跳过/失败均有日志与最终汇总；
- 停止按钮全程有效。

---

## 8. 决策与剩余风险

已确认（2026-12-08）：

1. 预算：单轮 2 次、单模块 1 次、间隔 ≥60s；
2. 手动停止不提供“继续未完成”；
3. 只重启游戏客户端，不重启模拟器；
4. 普通业务失败不触发重启；
5. 不做未完成/恢复 UI。

剩余风险：

1. **断线弹窗文案已校准**（2026-12-09）：标题「提示」/正文「您已暂离拉贝尔大陆，是否重新连接？」/按钮「取消」「确定」；正文读不到时由「普通提示关不掉 → `blocker_unclosable`」兜底。
2. **误判成本**：环境失败累计 2 次即恢复；若某模块确实有 2 个入口暂时不可用，可能触发一次游戏重启（预算内，可接受）。
3. **种植窗口**：极端情况下「已种下但检查点未落盘」仍可能重种；已确认 `plant.py` 在可种=0 时会跳过，重复执行风险低。
4. **设备级掉线**：ADB/模拟器整体不可用不在本方案内，按用户决策不自动处理。
5. ✅ **点「确定」后的去向已实机验证**：回到登录页，由 `flow_startup` 自动登录/签到/归位；
   `need_restart`（不可识别界面）的重启路径仍需单独演练。

---

## 9. 附：本次日志分诊摘要

- 规模：1037 行 / 63.1 KB；模块序列 startup → plant → social；运行 19 分 19 秒。
- 异常签名 33 种；高频为场景判断 MISS（家园 25 次、好友列表 22 次）、`跳转页签` OCR 未命中 15 次，多为既有导航噪音。
- 真正的异常集中在末尾：`friend_page_jump` 模板 3 次未命中（0.435），同帧出现 `提示` 弹窗。
- 结论：本次不是脚本点击坐标错误，而是**网络断线弹窗遮挡 + 无环境级恢复机制**。
