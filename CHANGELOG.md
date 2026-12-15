# Changelog

本文件记录 FAA 的发布变更。1.0 之前不建立版本号；发布准备阶段统一记录在 `Unreleased`，1.0 发布时整理为 release notes。

## Unreleased

### Fixed

- 归位失败兜底升级（2026-12-11，依据 12-09 / 12-11 两轮运行日志）：
  - `run_daily` 在模块结束后检查 `_home_recover_failed`，升级为 `RecoverRequired("home_unreachable")`，不再直接记 fail 并短路后续模块；
  - `_recover_game` 对 `home_unreachable` / `environment_stuck` 强制 `restart_app()` 关闭并重启游戏客户端，再跑 `flow_startup`；`network_lost` / `blocker_unclosable` 保持“关弹窗→复核场景”的轻量路径；
  - 修复 12-11 日志中 social 采粉收尾卡在花园/好友列表后，energy/claim/daily/idle 被全部短路、且未触发重启的问题；
  - 新增 7 条测试；单测 458→465；闸门全绿。

### Added

- 截图加速（MuMu EmulatorExtras，2026-12-14，SC1 / 里程碑 119）：
  - MAA 的 `EmulatorExtras` 通道经 MuMu 的 `external_renderer_ipc.dll` 直接取帧，P0 实测 200 次：ADB P50 538.2 ms → extras P50 **18.3 ms**（约 30×）。
  - 新增 `screencap_accel`（`off`/`auto`/`on`，**默认 `off` = 保留原 ADB 方案**）与 `mumu_path`（留空=自动探测：配置 → adb 路径反推 → 常见安装位置）。
  - 只给 `AdbController` 传 `config`，**不改 `screencap_methods`**（默认 `0xC7` 已含 bit6），让 MAA `speed_test` 自选最快通道；extras 失效时自动回落 ADB（只设 64 会导致「连接成功但截图必失败」的静默硬失败）。
  - WebUI「识别设置 → 截图加速(MuMu)」与 WPF「设置 → 识别 → 截图加速(MuMu)」均可切换，**改后需重启服务生效**。
  - 连接后按首帧耗时判定实际通道，`[OCR统计]` 按需追加 `· 通道 extras|adb`（默认 off 时日志零漂移）。
  - 新增 `tests/test_screencap_accel.py` 9 项；单测 465→474；WPF build 0 警告 0 错误、test 78/78；闸门全绿。
- 兜底运行 / 断线恢复（2026-12-08 离线部分 + 2026-12-09 实机弹窗校准）：
  - 新增 `ocr_engine/engine/_recover.py`：`RecoverRequired` + `RecoveryBudget`（单轮 2 次、单模块 1 次、间隔 ≥60s）。
  - 新增 `ocr_engine/engine/_progress.py`：任务级进度账本 `data/run_progress.json`（原子写；仅本轮自动恢复使用，不提供跨轮“继续未完成”）。
  - `data/blockers.json` 新增 `network_lost`（标题「提示」+ 网络关键词 + 弹窗区域限定，`severity=recover`）；2026-12-09 实机 1920×1080 校准：正文「您已暂离拉贝尔大陆，是否重新连接？」、按钮「取消」「确定」，**只点「确定」重连**；新增 `network_away`（标题漏读）与 `network_busy`（「拉贝尔大陆有些繁忙/请重新登录」变体）兜底。普通「提示」关不掉升级为 `blocker_unclosable`。
  - **实机恢复验证（2026-12-09）**：断线弹窗点击「确定」→ 回到登录页；`_recover_game` 自动跑 `flow_startup` 登录链（登录 → 点击进入游戏 → 签到 → 归位），`_recover_game=True`（84.9s），最终 `stage=in_game`；该路径无需重启游戏客户端。
  - 命中环境弹窗时自动落全量 OCR + 截图（`dump_full_frame`），便于后续校准。
  - social / claim / plant / daily 的任务分支与手账首轮 `claim_scroll` 增加 `checkpoint`；恢复后重跑模块时自动跳过已完成任务（例：社交已采粉则跳过采粉，未完成家族任务照常执行）。
  - `run_daily` 恢复编排：清理环境弹窗 → 运行 `flow_startup` 阶段修复（仅 `need_restart` 时关闭并重启游戏客户端）→ 重跑当前模块；普通业务失败不触发重启；停止优先；同一模块累计 2 次归位/导航失败升级 `environment_stuck`。
  - 只重启游戏客户端，不重启模拟器；不做恢复/未完成 UI。
  - 新增 `tests/test_run_progress.py`、`tests/test_blockers_network.py`、`tests/test_checkpoint_resume.py`、`tests/test_recover.py`；单测 423→458；闸门全绿。
- 好友采粉上限（2026-12-03）：社交任务 ⚙ 新增「采粉上限」（`pollin_max`，文本，**留空=无上限**）。
  按**密友+好友合计成功采粉次数**计，达到上限立即停止采粉（不翻页、不做底行补救），由现有
  `ensure_home` 收尾后交回流程进入下一步；空/非法/0 一律按无上限处理。`set_config` 校验
  「空或正整数」，config schema 升到 v4（旧配置自动补键）；WPF `SetConfigKeys` 同步 40 键。
- 平台硬化 P1–P5（2026-11-23，协作批次 `zcode-20261122-1…5`）：
  - P1 契约快照：`transport/http/contracts.py`（纯 stdlib TypedDict，34 端点 = GET 17 + POST 17）与 `tests/test_api_contract_golden.py`（72 例逐端点字段名集合/类型断言）。
  - P2 日志/SSE 回归：`tests/test_log_service.py` 扩至 26 例（环形缓冲/游标/100MB 封顶/TeeOut 脱敏）；新增 `tests/test_sse_timing.py`（5 例：心跳、增量、缓冲替换不重放）。运行时无改动。
  - P3 HTTP 输入边界：POST 显式非 JSON `Content-Type` → 415，非空畸形 JSON → 400（空 body 仍按 `{}`）；判定顺序 Host 403 → Origin 403 → 405 → 415 → 413 → 路由。`tests/test_http_handler.py` 新增 11 例，新增 `tests/test_config_write_concurrency.py`（4 例并发原子写）。
  - P4 隐私脱敏：`diagnostics/redact.py` 覆盖 JSON/单引号 dict 密钥键、`Authorization: Bearer`、非纯数字账号尾号、普通盘符与 repr 双反斜杠路径、敏感键整键掩码；`tests/test_redact_privacy.py` 21 例。
- 启动模块新增 `launch_app` 首步（2026-11-22）：按 `app_package` / `app_activity` 用 MaaFw `post_start_app` 或 adb `monkey`/`am start` 直接打开小花仙，不依赖 OCR 点图标；包名为空保持旧行为（需手动开游戏），已在前台不重复启动。MuMu 首页即可启动后接管，后续更新/登录/切号/签到不变。
  - 配置：启动模块 ⚙ 新增「应用包名」「启动 Activity（可选）」；CLI 支持 `--app-package` / `--app-activity` 覆盖。
- WPF 新增一级页面「小工具」（2026-11-22）：当前仅「购买种子」工具，UI 从种植模块 ⚙ 迁入；参数运行时选择、不写 config。
  - 2026-12-02：小工具页新增「每周活动」占位卡（下拉框按玩法归类，按钮「开始（暂未开放）」禁用）；不接后端、不改 API 契约。
  - 新增 `POST /api/run_buy_seed`（seed/count/times/mode），复用 `buy_seed` 步骤与 `run_service` 运行互斥/日志；
  - 种植模块仍直接调用 `run_buy_seed`（缺种/auto 自动购买），不受小工具影响；
  - 删除 `flow_plant.json` 的 `plant_buy_seed` 空占位，WPF 种植 ⚙ 不再显示旧开关；旧配置键兼容保留。
- 种植增强（2026-11-20）：
  - 种子数据库 `data/plant_presets.json`（桃花/白·粉·绿，肥力消耗均 2，绿色为稀有）；种子名合法性由该库统一判定，非法名称保存时拒绝并回退。
  - 选种模式：手动输入全称 / 预设选择（花名 → 颜色下拉）；预设与手动均支持稀有种子二次确认。
  - 数量模式：固定 1~360 / auto（按肥力、可种槽位、库存/360 上限计算）；auto 可单独开启自动购买。
  - 缺种购买：按差额去园艺店分批购买（单批≤99），返回后重读库存继续种植。
  - 稀有种子不可购买：强制关闭购买开关并在运行日志头部标注。
  - 种植流程顺序调整为 授粉（占位）→ 收获 → 种植，避免花园满时可收获花朵挡住种植。
  - 配置 `schema_version` 升至 2，旧配置自动补键迁移。
- 收获保护（2026-11-20）：
  - `plant_harvest_allowed` 允许不授粉直接收获的白名单（默认白色桃花/粉色桃花，WPF 种植 ⚙「收获保护」勾选）。
  - 收获判定改为：`可授粉(y)>0` 时读取待授粉列表，仅当全部属于允许集合才收花；任一种不允许（或列表不可读）即跳过；稀有种子强制保护、不可勾选。
  - 配置 `schema_version` 升至 3，旧配置自动补键迁移。
- 种植/UI 测试增强（2026-11-21）：
  - 种子数据库新增「白色铃兰」（非稀有，单颗肥力 2）；只加数据，引擎/UI 自动读取，需重启后端使种子库缓存刷新。
  - WPF「收获保护」明细移入二级窗口（面板只显示摘要与入口），花色文字统一主题前景色，修复深色背景下黑字不可读。
  - WPF 浅色主题：设置页「界面主题」切换（深色/浅色），立即生效并保存到本机偏好 `%LOCALAPPDATA%\FAA\ui_prefs.json`，不影响已冻结的 WebUI；同时补齐 ToolTip/Expander/日志行悬停等原生控件主题样式。
- 运行前统一确认（2026-11-20）：新增 `POST /api/preflight`，后端汇总本次开启/关闭的功能与风险项，WPF「开始一轮」在单个弹窗展示；取不到时降级为普通继续确认。
- `if_config` 组合条件（2026-11-21）：支持 `keys` 列表 + `any`/`all`，用于“任一子功能开启才执行”的门控；旧 `key` 写法不变。
- WPF 种植设置面板（2026-11-20）：设置从「设置页」移回种植模块 ⚙，分组为 选种 / 数量与购买 / 收获保护；设置页仅保留「稀有种子二次确认」开关。WebUI 已冻结，后续仅更新原生 UI。
- 便携发行包：PyInstaller one-folder 后端（`tools/faa_webui.spec`）+ WPF 自包含外壳，`tools/build_release.ps1` 产出 `FAA-<版本>-win-x64.zip` 与 SHA256。
- WPF 宿主支持打包后端：路径解析新增 `FAA_BACKEND_EXE` 与便携包布局 `backend/faa_webui.exe`（源码模式不变）。
- CI/Release 工作流：`.github/workflows/ci.yml`（Python 闸门 + WPF 单测）、`release.yml`（便携包构建，tag 时发 Release）。
- `requirements-build.txt`（构建期依赖，PyInstaller）。
- flow 结构校验（`check_project`）：必填字段、模块引用、`region_rel` 形状、关键字列表、`fallback_rel` 与数值字段。
- 配置版本化：`schema_version` + 旧配置自动迁移（只补键/升版本，保留用户值与未知键）。
- 阻断层注册表 `data/blockers.json`（等级提升/领取成功/资源更新/通用提示），接入 `close_dialog` 与 `ensure_home`，新增弹窗只加数据。
- `verify_action`：点后五分类（failed/empty/blocker/changed/no_change）；`click_text` 步骤可用 `"verify": true` 启用。
- 离线回放基座 `tools/replay.py` + `tools/replay/cases/*.json`（真机帧不入库，缺帧默认跳过）。
- 环境自检 `--check-env`（资源/配置/写入/ADB/端口/OCR，逐项 OK/WARN/FAIL + 修复建议），WPF「环境检查」按钮 + 首启失败自动诊断。
- 脱敏诊断包 `--export-diag`（manifest/env/脱敏配置/日志尾部/流程清单，不含截图），WPF「导出诊断包」按钮。
- 文档：`docs/SUPPORTED_ENV.md`、`docs/ERRORS.md`、`CONTRIBUTING.md`、README 快速开始/FAQ/故障排查、Issue/PR 模板。

### Security

- HTTP 访问日志落盘前统一脱敏（2026-11-23 P4）：`persist_http` 修复请求行查询串中的密钥/本机路径原样写入 `data/webui_http_log.txt`；同时 `/api/screen`、`/api/tplt_*` 等 500 异常文案与诊断包 `flows` 字符串统一过 `redact_text`。
- 本地 HTTP 服务 POST 增加 Origin 白名单：仅允许无 Origin（原生客户端）或 `http://127.0.0.1/localhost/[::1]`，其他来源 403。
- 日志与诊断统一脱敏：账号尾号、`C:\Users\<name>`、ADB/模拟器安装路径、密钥键值在写入日志前与导出诊断包时替换。
- 新增 `SECURITY.md` 与 `.github/dependabot.yml`（pip / nuget / actions 每周依赖更新）。

### Fixed

- 停止与采粉上限保存修复（2026-12-08）：
  - **模块化停止（NEW-01）**：新增 `ocr_engine/engine/_stop.py`，统一提供 `stop_point` / `@stop_guarded` /
    `stop_aware_iter` / `stop_sleep`。所有动作/观测原语（`click_abs`、`click_rel`、`swipe_rel`、`back`、
    `click_text`、`click_template`、`locate`、`find_text`、`ocr_blocks`、`judge_scene`）统一挂
    `@stop_guarded`，流程 `sleep` 步骤改为 0.2s 分片可中断；停止请求置位后下一次原语调用即抛
    `StopRequested`（BaseException，穿透 `except Exception`），不再依赖各业务模块逐处特化判断。
    新增 `tests/test_stop_modular.py`（10 例）。
  - **采粉上限保存（NEW-02）**：WebUI ⚙ 设置保存由单一 `change` 改为 `change + blur` 统一提交，
    `pollin_max` 额外增加 600ms `input` 防抖，面板被状态轮询重绘也不会丢输入；同值事件不重复 POST。
    `POST /api/set_config` 对 `pollin_max` 单独落 `[config] 采粉上限=N/无上限` 运行日志行。
    `tests/test_config_write_concurrency.py` 新增 HTTP 保存落盘/清空/非法值回归用例。
  - 实测（临时后端 + 浏览器）：社交 ⚙ 输入 7 后无需失焦即保存，日志出现 `[config] 采粉上限=7`，
    `data/config.json` 落盘为 `"7"`；测试后已还原为空。
  - 单测 412→423；闸门全绿。
- 全项目静态审查修复（2026-12-07，review 20261207-221732）：
  - 高：发行包 `faa_webui.spec` 补 `data/ui_texts.json`（W4-001）；账号尾号在日志/失败详情/诊断包统一 `***`（W5-001）。
  - 中：`finish_action=close_client` 改读 `app_package`（W1-001）；运行中 `/api/connect` 返回 409 + 引擎 connect 串行化（W2-003）；`fail_archives` 保留最近 10 份（W2-002）；HTTP health/origin 测试统一 tempdir 隔离（W4-003）；补 H.NotifyIcon.Wpf 许可登记与 MIT 文本（W4-002）。
  - 低：顶层非对象 JSON → 400（W2-001）；删除被忽略的灰钮字段并修正注释（W3-001）；`api_contract_selftest` startup 补 app_package/app_activity 键序（W4-005）；README/WPF 数字与 RELEASE_SCAN data 清单、步骤类型注释同步（W6-001/W6-002/W6-004）。
  - 测试 402→412（+10）；闸门 19/19 JSON、480 步/51 种、语法 140/140。
- CI 修复（2026-12-07）：`data/ui_texts.json` 被 `.gitignore` 的 `data/*` 排除、未入仓；本地有文件所以测试全绿，CI 干净检出后别名表为空，gate 报 `data/ui_texts.json 不存在`，单测 `7 failures + 1 error`（`_Fake` 缺 `_frame_sig` 是别名 MISS 后的连带路径）。已加入白名单 `!data/ui_texts.json` 并入仓；测试桩补 `_frame_sig=None`。
- 12-04 运行日志修复（2026-12-04）：
  - **「菜单」字形漂移**：家园顶栏「菜单」在低分帧被 OCR 读成「莱单」(坐标不变 69,59)，导致 `花灵派对`/`闪耀变身` nav 链第一步 MISS、claim 与 idle 各报 2 项软失败。nav 链与 `fairyland` 入口候选统一为 `["菜单","莱单"]`，`scenes.json` 家园界面判据同步加入「莱单」。
  - **花仙乐园入口首帧漏读**：点开菜单后 1.5s 时菜单仍在弹出动画，首帧只读到图鉴/精灵伙伴/玩法、漏掉首排「花仙乐园」，单次 `click_text` 直接判失败。改为先判菜单是否已开（避免重复点菜单收起），再对「花仙乐园」轮询 5s（精识）后点击；菜单弹出等待 1.5s→2.0s。
  - 实机验证：`领取奖励` 模块整轮通过（花灵派对第 2 轮经「莱单」命中进入；花仙乐园 5/5 任务完成、关闭回园=True，无 `[失败]`）；新增 `tests/test_fairyland_entry.py`（5 例）；Python 单测 377→382。
- 12-03 运行日志修复（2026-12-03）：
  - **种植回读肥力误判**：新增聚焦区 `PLANT_FERT_REGION=[0.52,0.10,0.72,0.17]`，肥力 `a/b` 优先读该区（读不到再回退状态栏宽区）。实机宽区把「当前为晴天9℃-12℃（肥力值：118/118）」合并成长行并丢前导 1 → 读成 `18/118`，导致 60 株白色桃花已种下却报「阶段2失败」；聚焦区在同轮截图上稳定读出 `118/118`（种植前 `238/238` 同法验证）。
  - **采粉例行负判定降噪**：`no_pollen_popup` 的「确定」探测传 `log_miss=False`。12-02 日志中该例行检查产生 22 次 `OCR未命中 ['确定']`，占异常行约 1/4；判定语义不变。
  - **奖励弹窗标题优先**：页脚「点击任意处关闭」位于半透明弹窗底部，会与背景世界聊天行重叠成合并块（`世界甜栗：点击任意处关闭`），命中位置/分数随聊天内容漂移。`plant._close_reward_popup` 改为「恭喜获得」→「确定」→「点击任意处关闭」并 `confirm=True` 点后复检；`ui_ops.close_reward_popup` 增加标题前置归一化（含「恭喜获得」时强制排首位），未来调用方写反也不会回归。引擎 `reward_dialog` 与 fairyland/buy_seed 原本已是标题优先，未改。
  - 新增 `tests/test_plant_fert_region.py`、`tests/test_pollin_popup_noise.py`，扩展 `tests/test_ui_ops.py`、`tests/test_plant_reward_region.py`；Python 单测 360→366。
- 模块补齐与架构调整（2026-12-02）：
  - **启动模块阶段分流**：新增 `if_stage` / `restart_app` 原语；按 `in_game / signin / update / enter_game / login / need_restart` 六阶段走对应分支。已在游戏内直接 `ensure_home`（视为已签到，不重跑登录与签到）；更新页/登录页不再空等 30s；前台不是小花仙（或界面认不出）时关掉重开再走登录链。目标包名取 `app_package`，为空时回退 `com.taomee.hua`。
  - **挂机模块第一部分**：`flow_idle.json` 从空流程改为「判断是否需挂机 + 估算还需挂多久」。新增 `party_remain`：逐档判状态（黄钮「领取」=已解锁未领取 / 粉色对勾=已领取 / 灰钮=未解锁），已解锁档数=黄钮+已领取 → 按最高档阈值（1/5/15/30/60/90）倒推已在线分钟 → 剩余 = 90 − 已在线。需挂机则停在花灵派对界面（面板保持打开），已满则先关子面板+主面板再 `ensure_home`；子面板已开着时首步守卫跳过 `navigate`。面板未就绪/截图失败保守按 90 分钟处理，满档时二次复核。
  - **灰色领取按钮判断**：新增 `if_enabled`（按钮左右侧条带 HSV 饱和度中位 ≥60 判可点，实机黄钮 S≈120）；花灵派对「领取」整段（点击 + 奖励弹窗检查）包进 `if_enabled`，灰钮时不再空点、也不再登记 required 失败。
  - **派对时长礼包子面板关闭**：`data/close_buttons.json` 新增 `anchor_color` 条目（锚点「1分钟在线礼包」+ 右上角粉色✕，area_min=150），修复 `ensure_home` 认不出该面板导致归位放弃；`flow_idle` 已满分支补 `close_dialog + party_close.png` 关闭链。
  - **收获爱心地**：确认弹窗日志补允许集合证据；爱心地块与普通花在授粉面板无差异，不做单独识别（维持既有判定顺序）。
  - 新增 `tests/test_startup_stage.py`、`tests/test_idle_party.py`、`tests/test_claim_gray.py`、`tests/test_plant_harvest_heart.py`；Python 单测 325→350。
- 日志驱动稳定性修复（2026-12-02，基于 11-29 / 12-01 运行日志）：
  - 好友花园事件变体（无「菜单/一键种植」，以「一键施肥」为锚点）纳入「家园界面」场景，修复特殊花园误判 MISS 导致的漏采与 15s 超时。
  - 好友家园图标连续点击被吞时，重扫当前页绿花标记并按最新坐标兜底重试一次（11-29 两个槽位因此失败）。
  - 收获奖励弹窗改用宽搜索区 `REWARD_REGION_WIDE`，覆盖标题 y≈0.239 与页脚 y≈0.94，消除 2 次 OCR MISS 与 2 张故障存证；失败提示仍用原窄区。
  - 「快捷操作」菜单首次点击等待 5s→8s，减少输入队列延迟导致的空等。
  - `leave_garden` 画面变化但仍在花园时继续退出尝试，3 次仍失败直接交 `ensure_home`，不再固定等满 10s。
  - 新增 `tests/test_pollin_collect_retry.py`、`tests/test_plant_reward_region.py`，扩展 `tests/test_pollin_ensure_home.py`；Python 单测 315→325。
- 连接状态实时化与超时恢复（2026-11-29）：
  - 顶栏徽章改为纯信息展示（在线文案「服务在线 (…)」），点击跳转「设置 → 连接」；恢复动作不再依赖用户猜入口。
  - 设置页连接卡片拆为「服务状态 / 设备状态 / 连接操作」：状态圆点+文案随轮询/SSE 实时刷新；「服务状态」新增「重试」入口（立即 status + health 复核，区分“状态接口超时但服务在跑”与“服务不可达”）。
  - `/api/status` 失败时不再保留过期「已连接」；SSE status 事件收到即回绿并清失败计数，修复“数据在更新但徽章仍显示超时”。
  - 连接按钮按状态显示「连接设备 / 连接中… / 重新连接」：连接中防连点，流程运行中禁止重连，已连接时重连需二次确认。
  - `POST /api/connect` 使用独立 60s 超时（后端 MAA 连接+首帧+adb 直读可能 >10s）；无 HTTP 响应时用 `/api/status` 复核 3 次（2s 间隔），避免误报“连接失败”。
  - 主页/调试页连接按钮统一收敛到 `MainViewModel.ConnectDeviceAsync`，文案与可用性由同一状态机驱动。
- 修复小工具/单流程运行时 `/api/status.current_module` 为空导致 WPF 顶栏显示「运行中: 未知」（2026-11-22）：`run_service` 记录当前运行名，状态接口在 `engine.current_module` 为空时以其兜底；结束后随 `running=false` 清空。

- 静态审查修复（2026-11-20，30 项 findings）：
  - 日志 SSE 游标统一按全局序号计算，缓冲满 2 万分片后不再每 0.8s 重放全量（W5-001）。
  - 诊断包 `env.json` 全字段脱敏并替换程序根目录；`[config]` 日志不再写账号尾号明文（W5-003）。
  - 配置写盘加锁 + 临时文件 `os.replace` 原子替换，并发 `set_config` 不丢键/不读半写（W5-002）。
  - `wait_text` 透传 `region_rel`；`if_text` 透传 `exact`；条件步骤 `scene` 仅命中后登记；`run_flow` 统一走 `run_steps`；`if_greater` 的 `min_score` 生效（W1-003/004/005/006/007）。
  - 守望兔子开放日修正为周五~周日 `[4,5,6]`（W3-001）。
  - 后台运行连接失败时不再空跑：只连接一次，`connect()` 返回 False 直接取消本轮（W2-001）。
  - 花仙乐园各领取函数返回 bool 并在主入口汇总；关闭兜底改用注册表角区条目（0.85 + 粉色一致性）（W1-002/W3-002）。
  - 采粉翻页失败清理「跳转页签」模态框；买种回好友家园改为轮询等待；`claim_scroll` 默认排除「已领取」并在达上限时登记软失败（W2-002/W3-004/W1-001/W1-008）。
  - HTTP 增加 1MB body 上限、非回环 Host 拒绝、`/api/log?after=abc` 返回 400；bool 配置键仅接受 JSON 布尔值；`_config_echo` 缺键按 schema 默认值（W2-003/004/005）。
  - WPF 全选/清空/反选 CanExecute 修正为空闲可用；切换花名后自动选中首色立即保存，界面与实际预设一致（W4-001/004）。
  - 发行包补带 `licenses/`；测试日志与配置写入临时目录；诊断目录纳入语法闸；`api_contract_selftest` 同步 28 端点/种植面板/新契约（W4-002/003/005/006）。
  - 种植阶段0 增加“任一子功能开启”门控：三个子功能全关时整段跳过，不再产生无关归位失败（W3-003）。
  - 失败清单上限与日志缓冲同步为 20000；运行日志/HTTP 日志各加 100MB 单会话写盘保护（到上限停止追加并提示，不删除已有内容）；清日志时同步清空失败清单（W5-004）。
  - 实机 2026-11-21：花园已满（可种槽位=0）、肥力不足或种子库存为 0 且未开购买时，种植跳过并保持模块 ok，不再记为「阶段1/2失败」。
- 种植/收获精细 OCR（2026-11-21 实机）：
  - 待授粉卡片：粗 OCR 定位「选择花粉颜色」→ 按行与 x 间距切分横排卡片 → 每卡 3x 精识；
  - 名称只做确定性归一化 + 种子库精确匹配，**禁止模糊匹配**；未登记/无法识别的卡片标记 unknown 并阻断收花；
  - 一键收花后处理「是否同时收获爱心地的花朵？」确认框，点精确「收取」（排除「不收取」）；
  - 种子网格名称/角标、状态栏、数量窗口精识；数量窗口 0/0 按跳过处理；
  - 实机帧验证：`粉色桃花 + 紫色康乃馨` 两卡正确分离，粉色命中、紫色触发保护；无未知卡时粉色按当前设置直接收花。
- CI 编码修复（2026-11-21）：非中文 Windows locale（cp1252）下测试打印中文抛 `UnicodeEncodeError`；`tests/__init__.py` 统一把测试进程 stdout/stderr 改为 UTF-8（errors=replace）。
- 收花精细 OCR 误判修复（2026-11-21 实机）：待授粉卡片上方的纯数字数量块（如「60」）不再被当成未知花种；只有含中文且精确匹配失败的卡片才阻断收花。实机 `粉色桃花 + 白色桃花 + 数量60` 现在正确得到 `unknown=False`。
- 场景修正（2026-11-21 用户澄清）：**国家花园=户外场景，不是自己/好友家园**；`家园界面` 增加 `absent 国家花园`，新增独立「国家花园」场景。social 收尾不再因“国家花园不是自己家园”软失败；自己家园精确确认暂不实现（TODO）。
- 服务不可达防误报（2026-11-21）：WPF 状态轮询连续失败时追加 `/api/health` 复核；health 正常显示「状态接口超时, 服务仍在运行」，不再把短暂状态超时误报成服务不可达。
- `claim_scroll` 提前收敛（2026-11-21）：连续两轮无新领取且任务描述集合不变即判到底，避免领取成功后继续空滚到 max_rounds。
- 社交 OCR 低风险复用（2026-11-21）：`open_friend_list` 复用同帧 `in_garden` 结果，减少重复场景判断；好友采粉分页深度缓存仍记待办。
- 修复「等级提升 / 点击任意处关闭」全屏弹窗导致 claim/daily 卡死：标题优先关闭，`close_dialog` / `ensure_home` 增加覆盖层兜底。
- 修复「花灵派对」今日参与时长为 0 时仍逐次点「领取」并登记软失败：显式读到 0 时跳过领取循环（2026-11-20 实机）。
- 修复服务不可达时「重启后端」按钮被禁用：托管服务断线时保持可用，重启执行期间防连点。
- 修复冻结包经管道输出时中文乱码：非 tty 的 stdout/stderr 统一 UTF-8。

### Changed

- 依赖约束（2026-12-07）：`maafw` 由 `>=1.4.0` 收紧为 `>=5.12.3,<6`，阻止 CI/新环境漂到 6.x；
  本地开发保持 5.12.3，5.16.1 待 P0/P1 基线通过后单独升级。`THIRD_PARTY_NOTICES.md` 同步版本范围。
- 更多活动第二入口（2026-12-06）：花仙乐园/花灵派对/闪耀变身支持右上「更多活动」→ 缤纷乐园入口
  （卡片插图才是热区，标题栏不响应；花灵派对需左滑一屏）。菜单入口保持优先，更多活动作为兜底；
  `click_text` 新增可选 `offset_rel` 比例偏移（默认不启用，现有行为不变）。单测 394→402；
  实机三条 more 路径与菜单优先回归均通过（2026-12-06 19:34）。
- 控制台实时日志（2026-12-06）：`main.py` 启动时把 stdout/stderr 设为行缓冲（与 `python -u` 等效）。
  此前输出经管道/`Tee-Object` 时按块缓冲，长流程（如花仙乐园补购 3 次种子）数分钟不刷新，
  2026-12-05 因此把正常慢速推进误判为“卡住”；不改任何识别/点击行为。新增
  `tests/test_fairyland_bean.py` 钉住仙豆任务完成态（3/3 无按钮跳过 / 有按钮只领一次）。
- 入口多路径 paths（2026-12-05 P2）：花灵派对/闪耀变身的 `entries.json` 增加 `menu`/`home` 两条路径
  （逐条搬运原 `nav` 分支，不新增路径）；`run_navigate` 支持 `when` 过滤、路径内重试、marked 命中后的
  `verify_text` 到达校验（花灵派对复用「时长礼包/每日任务」左导航带判据，OR/5s）。无 `paths` 的
  家族活动保持原行为。单测 387→392；实机验证待模拟器空闲。
- 公共文案别名表（2026-12-05）：新增 `data/ui_texts.json`，把散落在 entries/scenes/fairyland/plant/flow
  里的同义文案收敛为 5 组（菜单、一键收花、获取骰子、光偶像、参与派对时长）。引擎 `find_text` 与场景
  `_kw_hits` 按“精确等于任一别名 -> 整组候选”展开，未注册文案原样保留；不做模糊匹配。`check_project`
  新增别名表结构/source/唯一性检查，并禁止 flows 重复写「莱单」。`确定/确认` 故意不入表（调用点已显式
  并列，全局展开会增加误命中风险）。单测 382→387。
- 撤销「国家花园」独立场景（2026-11-22 用户澄清）：国家花园只是普通户外界面，不需要单独判断；删除场景条目与「家园界面」的 `absent 国家花园` 条件。归位改由 `ensure_home` 的底栏「家园」按钮通用兜底。
- 发行版 UI 策略：WPF 主推；WebUI 备用/调试；pywebview 壳移出发行依赖（`requirements-dev.txt`）。
- 首次运行自动从 `config.example.json` 生成 `data/config.json`。

### Docs

- PC 微端 / 网页端适配预研结论（2026-12-07）：**暂不开发**。技术预案、审阅修正与最终报告归档于
  `experiments/pc_client/`；主体继续 MuMu + ADB，无运行代码改动。重启条件见
  `experiments/pc_client/FINAL_REPORT.md` §6。
- `docs/API_CONTRACT.md`（2026-11-23 P5）：补充 contracts.py 机器可读镜像说明、§1 请求边界（400/415/413 与判定顺序）、§5 SSE 心跳/游标时序、§11 契约测试与端点覆盖矩阵。
- 新增 `docs/RELEASE_PLAN_1.0.md`：1.0 发布准备最终方案（23 项、阶段、门槛）。
- 新增 `THIRD_PARTY_NOTICES.md` / `ASSETS.md` / `docs/RELEASE_SCAN.md`；README 补充素材与许可说明。
