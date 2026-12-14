# -*- coding: utf-8 -*-
"""FAA HTTP/SSE 端点契约（机器可读 TypedDict 快照 · P1 契约批次）。

用途与边界
----------
本文件是 docs/API_CONTRACT.md（v0 清单）的机器可读镜像：把 34 个端点
（GET 17 = 页面 2 + /api GET 15；POST 17）的请求/响应 JSON 形状固化为
typing.TypedDict，供 tests/test_api_contract_golden.py 逐端点断言
「字段名集合 + 字段类型」。

- **纯 stdlib**：只 import typing，不导入 engine / app / transport 运行时模块；
- **不参与运行时**：transport/http 的路由与 handler 不 import 本文件，
  它只被测试导入，作为 golden 断言的字段集合事实源；
- **只描述现状**：与 docs/API_CONTRACT.md 同为 v0 口径；动态值（时间戳、
  路径、计数、端口、pid、uptime 等）只锁类型不锁取值；
- TypedDict 的键即「该响应固定携带的键面」。total=False 子类表示
  「按类型存在、按值可选」的附加键（如 enum 设置的 options / int 的 min,max）。

变更纪律
--------
任何字段变更（新增/删除/改名/类型变化）必须**先**改 docs/API_CONTRACT.md
与 tests/test_api_contract_golden.py，再改本文件 —— 三处同步，缺一即契约漂移；
错误码语义与 SSE 事件名同样受此约束（见 SSE_EVENTS 与各类 4xx/5xx 信封）。

覆盖矩阵（盘点依据 _platform_dev/endpoint_matrix.md，2026-11-23）：
  handler 直调 30 · 临时 server 3（GET /、GET /tpltool、GET /api/stream）·
  子进程 1（POST /api/shutdown）。端点 → 契约对照表见各节注释。
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, TypedDict

__all__ = [
    # 端点清单与信封常量
    "PAGE_ROUTES", "GET_APIS", "POST_APIS", "TOTAL_ENDPOINTS",
    "JSON_CONTENT_TYPE", "HTML_CONTENT_TYPE", "SSE_CONTENT_TYPE",
    "LOG_DOWNLOAD_CONTENT_TYPE", "CACHE_CONTROL", "MAX_BODY_BYTES",
    "SSE_EVENTS", "SSE_HEARTBEAT_PREFIX",
    # 通用信封
    "ErrorResponse", "OkResponse", "NotConnectedResponse", "ConnectFailResponse",
    "FailCacheOpenFailResponse",
    # GET
    "HealthResponse", "ReadyResponse", "StatusResponse", "FailCacheSummary",
    "FailCacheArchiveInfo", "ConnectOkResponse",
    "FlowSummary", "FlowsResponse", "KbResponse",
    "DailySetting", "DailySettingExtras", "DailyModule", "DailyResponse",
    "PlantPresetsResponse", "PresetFlower", "SeedColor",
    "FrameResponse", "OcrBox", "OcrResponse",
    "FailureItem", "FailuresResponse", "LogResponse", "FailCacheInfoResponse",
    # POST
    "ConnectRequest", "SetModeRequest", "ClickRequest",
    "RunRequest", "RunRequestMode", "RunResponse",
    "RunBuySeedRequest", "RunBuySeedRequestExtras",
    "RunDailyRequest", "RunDailyRequestExtras", "RunDailyResponse",
    "PreflightRequest", "PreflightResponse",
    "StopResponse", "ShutdownResponse",
    "SetConfigRequest", "ConfigEchoResponse",
    "TpltLoadRequest", "TpltLoadResponse",
    "TpltContourRequest", "TpltContourResponse",
    "TpltSubmitRequest", "TpltSubmitResponse",
    "LogClearResponse", "FailCacheCleanRequest", "FailCacheCleanResponse",
    "FailCacheOpenResponse",
    # 非 JSON 响应（页面 / 日志下载 / SSE）
    "PageOkResponse", "LogDownloadResponse", "SseStreamResponse",
    "SseLogEvent", "SseStatusEvent", "SseFailuresEvent", "SseFrameEvent",
]

# =========================================================================
# 端点清单钉子（34 = GET 17 + POST 17；GET 17 = 页面 2 + /api GET 15）。
# POST 集与 transport/http/common.py 的 _POST_ROUTES 逐条对应（17 条）；
# GET 分派散布在 transport/http/router.py 的 if 链与 pages.py，无运行时集合，
# 由 tests/test_api_contract_golden.py 的逐端点用例保证覆盖。
# =========================================================================
PAGE_ROUTES: tuple = ("/", "/tpltool")
GET_APIS: tuple = (
    "status", "health", "ready", "plant_presets", "flows", "kb", "daily",
    "screen", "ocr", "failures", "log", "log_download", "stream",
    "fail_cache_info", "tplt_init",
)
POST_APIS: tuple = (
    "connect", "set_mode", "click", "run", "run_buy_seed", "run_daily",
    "preflight", "stop", "shutdown", "set_config",
    "tplt_load", "tplt_contour", "tplt_submit",
    "failures_clear", "log_clear", "fail_cache_clean", "fail_cache_open",
)
TOTAL_ENDPOINTS = len(PAGE_ROUTES) + len(GET_APIS) + len(POST_APIS)   # 34

# =========================================================================
# 信封常量（现状来源：transport/http/base.py / log.py / pages.py）
# =========================================================================
JSON_CONTENT_TYPE = "application/json; charset=utf-8"
HTML_CONTENT_TYPE = "text/html; charset=utf-8"
SSE_CONTENT_TYPE = "text/event-stream; charset=utf-8"
LOG_DOWNLOAD_CONTENT_TYPE = "text/plain; charset=utf-8"
CACHE_CONTROL = "no-store"
MAX_BODY_BYTES = 1024 * 1024            # base.py: POST body 上限 1MB → 413

# SSE 事件名（现状 transport/http/log.py _stream；契约无 end 事件，不得新增）
SSE_EVENTS: tuple = ("log", "status", "failures", "frame")
SSE_HEARTBEAT_PREFIX = ": ping"         # 每 15s 一条注释行

# =========================================================================
# 通用信封
# =========================================================================
class ErrorResponse(TypedDict):
    """绝大多数 4xx/5xx 的统一错误信封 {"error": "..."}（base.py 兜底/各路由）。"""
    error: str


class OkResponse(TypedDict):
    """简单成功信封 {"ok": true}（set_mode / click / failures_clear 等）。"""
    ok: Literal[True]


class NotConnectedResponse(TypedDict):
    """503 信封（screen/ocr/tplt_init）：error + 未连接时的 status 快照。"""
    error: str
    status: "StatusResponse"


# =========================================================================
# GET /api/health、/api/ready（meta.py；探针绝不创建引擎）
# =========================================================================
class HealthResponse(TypedDict):
    """GET /api/health —— 客户端判定端口归属的唯一握手点（service=="faa"）。"""
    service: Literal["faa"]
    ok: Literal[True]
    pid: int
    port: Optional[int]
    uptime_s: float
    running: bool
    engine_loaded: bool


class ReadyResponse(TypedDict):
    """GET /api/ready —— HTTP 服务已可接收请求；connected/engine_loaded 仅信息性。"""
    ready: Literal[True]
    connected: bool
    engine_loaded: bool
    running: bool


# =========================================================================
# GET /api/status（app/status_service.py）
# =========================================================================
class FailCacheArchiveInfo(TypedDict):
    """最近一次归档摘要（无归档时 fail_cache.archived 为 null）。"""
    ts: str
    count: int
    mb: float
    all: bool


class FailCacheSummary(TypedDict):
    """status.fail_cache 子对象。"""
    mb: float
    count: int
    sessions: int
    oldest: Optional[str]
    threshold_mb: float
    exceed: bool
    prompt: bool
    archived: Optional[FailCacheArchiveInfo]


class StatusResponse(TypedDict):
    """GET /api/status；亦为 SSE status 事件与 connect 成功响应的载荷基座。"""
    connected: bool
    screen: Optional[List[int]]
    work: Optional[List[int]]
    flow_dir: str
    debug_click: bool
    running: bool
    current_module: Optional[str]
    confirm_page_close: bool
    minimize_to_tray: bool          # 偏差 D3：文档 §3 样例漏此键，以代码为准
    ui_build: str
    fail_cache: FailCacheSummary


class ConnectOkResponse(StatusResponse):
    """POST /api/connect 成功 200：{"ok": true, **status 同形}。"""
    ok: Literal[True]


# =========================================================================
# GET /api/flows、/api/kb、/api/daily
# =========================================================================
class FlowSummary(TypedDict):
    name: Optional[str]
    file: Optional[str]
    description: str
    modules: List[Dict[str, Any]]


class FlowsResponse(TypedDict):
    flows: List[FlowSummary]


class KbResponse(TypedDict):
    """GET /api/kb：点击日志与关闭按钮数据文件原样（缺失时回空容器）。"""
    click_log: Dict[str, Any]
    close_buttons: List[Dict[str, Any]]


class DailySetting(TypedDict):
    """⚙ 面板设置项；type ∈ switch|text|enum|int（偏差 D2：文档只写 switch|text）。"""
    key: str
    type: str
    label: str
    desc: str
    value: Any


class DailySettingExtras(DailySetting, total=False):
    options: List[str]   # 仅 type=enum（白名单值序）
    min: int             # 仅 type=int
    max: int             # 仅 type=int


class DailyModule(TypedDict):
    id: str
    flow: Optional[str]
    name: str
    required: bool
    settings: List[DailySettingExtras]


class DailyResponse(TypedDict):
    """GET /api/daily：编排 + 全局识别/种植设置回显。"""
    name: str
    modules: List[DailyModule]
    log_click_pos: bool
    use_cache_pos: bool
    ocr_threads: int
    ocr_execution_provider: str
    use_angle_cls: bool
    screencap_accel: str      # SC1: off/auto/on(默认 off=原 ADB 截图方案)
    mumu_path: str            # SC1: MuMu 安装目录(空=自动探测)
    plant_rare_confirm: bool
    plant_harvest_allowed: List[str]
    plant_seed_name: str
    plant_seed_rare: bool


# =========================================================================
# GET /api/plant_presets（data/plant_presets.json 原样；500=种子库读取失败）
# =========================================================================
class SeedColor(TypedDict, total=False):
    """颜色→种子条目；键面由数据文件决定（现状含 name/seed/rare/cost/cost_source）。"""
    name: str
    seed: str
    rare: bool
    cost: float
    cost_source: str


class PresetFlower(TypedDict):
    name: str
    colors: List[SeedColor]


class PlantPresetsResponse(TypedDict, total=False):
    """load_presets()["raw"] 原样；键面由 data/plant_presets.json 决定。"""
    version: int
    description: str
    _comment: str
    flowers: List[PresetFlower]


# =========================================================================
# 画面 / OCR / 失败清单 / 日志 / 截图缓存信息
# =========================================================================
class FrameResponse(TypedDict):
    """GET /api/screen、GET /api/tplt_init 及 SSE frame 事件的画面载荷。"""
    jpeg: str
    w: int
    h: int


class OcrBox(TypedDict):
    text: str
    score: float
    rel: List[float]      # [cx, cy] 相对坐标 0~1
    box: List[float]      # [x1, y1, x2, y2] 相对坐标 0~1


class OcrResponse(TypedDict):
    boxes: List[OcrBox]


class FailureItem(TypedDict):
    id: int
    ts: str
    module: str
    detail: str


class FailuresResponse(TypedDict):
    """GET /api/failures 与 SSE failures 事件（偏差 D5：after 非法宽容回 0，不 400）。"""
    items: List[FailureItem]
    next: int


class LogResponse(TypedDict):
    """GET /api/log 与 SSE log 事件（偏差 D5：after 非整数 400）。"""
    next: int
    lines: List[str]


class FailCacheInfoResponse(TypedDict):
    """GET /api/fail_cache_info（偏差 D6：文档样例缺 bytes/session/session_files）。"""
    bytes: int
    count: int
    sessions: int
    oldest: Optional[str]
    session: str
    session_files: int
    files: List[str]      # 排序后的列表（set 不可 JSON 序列化 → 副本排序）
    mb: float
    threshold_mb: float
    exceed: bool


# =========================================================================
# POST 请求 / 响应
# =========================================================================
class ConnectRequest(TypedDict):
    """POST /api/connect：空对象（现状不读取任何键）。"""


class ConnectFailResponse(TypedDict):
    """POST /api/connect 失败 502：仅 {"ok": false}（不带 status）。"""
    ok: Literal[False]


class SetModeRequest(TypedDict):
    """POST /api/set_mode（偏差 D11：非 "test" 一律按 use 静默处理，无 400）。"""
    mode: str


class ClickRequest(TypedDict, total=False):
    """POST /api/click：{rel:[rx,ry]} 或 {x,y} 二选一。"""
    rel: List[float]
    x: int
    y: int


class RunRequest(TypedDict):
    flow: str             # 流程名或文件名


class RunRequestMode(RunRequest, total=False):
    mode: str             # use|test；缺省 use


class RunResponse(TypedDict):
    ok: Literal[True]
    started: str          # 命中的流程显示名


class RunBuySeedRequest(TypedDict):
    seed: str             # 种子名或购买名（非稀有种子库项）


class RunBuySeedRequestExtras(RunBuySeedRequest, total=False):
    count: int            # 1~99 整数（bool 拒收）
    times: int            # 1~99 整数（bool 拒收）
    mode: str             # use|test


class RunDailyRequest(TypedDict):
    selected: List[str]   # 模块 id 列表


class RunDailyRequestExtras(RunDailyRequest, total=False):
    mode: str
    finish_action: str    # none|close_client（其余 400）


class RunDailyResponse(TypedDict):
    ok: Literal[True]
    started: str
    count: int


class PreflightRequest(TypedDict):
    modules: List[str]    # 非字符串数组 400（偏差 D8）；未知模块 400


class PreflightResponse(TypedDict):
    enabled: List[str]
    disabled: List[str]
    risks: List[str]
    text: str             # 后端拼好的确认框全文


class StopResponse(TypedDict):
    ok: Literal[True]
    message: str


class ShutdownResponse(TypedDict):
    """POST /api/shutdown：先回响应，随后 0.3s 内停服（测试必须走子进程）。"""
    ok: Literal[True]
    message: str


class SetConfigRequest(TypedDict, total=False):
    """POST /api/set_config：白名单键值对象。

    键集 = config/schema.py 的 CONFIG_KEYS（40 键，唯一事实源）—— 此处刻意
    不逐键复制以免双源漂移；类型/枚举/越界校验规则见 docs/API_CONTRACT.md §3
    与 app/config_service._apply_config_key。白名单外键忽略（不 400）。
    """


class ConfigEchoResponse(TypedDict):
    """set_config 回显信封（键面为逐字节契约，见 tools/api_contract_selftest.py）。"""
    ok: Literal[True]
    changed: bool
    enable_switch: bool
    claim_online: bool
    claim_party: bool
    claim_hb: bool
    enable_shine: bool
    enable_pollin: bool
    enable_like: bool
    log_click_pos: bool
    use_cache_pos: bool
    finish_action: str    # enum_none 回显："none" | "close_client"


class TpltLoadRequest(TypedDict):
    """POST /api/tplt_load：仅允许 debug/ 目录下相对路径
    （偏差 D1：文档 §8 写 {file?} 为旧口径，代码读 path）。"""
    path: str


class TpltLoadResponse(FrameResponse):
    loaded: str           # 载入文件名


class TpltContourRequest(TypedDict):
    """POST /api/tplt_contour：截图内矩形（绝对像素）。
    （偏差 D9：还有缺矩形 400 / 未检出轮廓 404 / 前景占比过小 404。）"""
    x0: int
    y0: int
    x1: int
    y1: int


class TpltContourResponse(TypedDict):
    ok: Literal[True]
    points: List[List[int]]   # 有序闭合点列（绝对像素 [x, y]）
    n: int


class TpltSubmitRequest(TypedDict, total=False):
    """POST /api/tplt_submit：标注记录（后端只记录坐标，不直接存模板）。"""
    w: int
    h: int
    annotation_id: str    # 只保留 [\w-] ≤80
    shot: str             # data:image/...;base64,...
    rects: List[Dict[str, Any]]
    points: List[List[float]]
    strokes: List[Dict[str, Any]]
    contours: List[List[List[float]]]
    annotations: List[Dict[str, Any]]
    coord_note: str
    meta: Dict[str, Any]


class TpltSubmitResponse(TypedDict):
    ok: Literal[True]
    annotation_id: str


class LogClearResponse(TypedDict):
    ok: Literal[True]
    next: Literal[0]      # 清空后游标归零（前端必须复位 logCursor）


class FailCacheCleanRequest(TypedDict, total=False):
    mode: str             # all | days
    days: int             # mode=days 时的天数


class FailCacheCleanResponse(TypedDict):
    ok: Literal[True]
    removed: int
    bytes: int
    sessions: int
    kept: int


class FailCacheOpenResponse(TypedDict):
    ok: Literal[True]
    dir: str


class FailCacheOpenFailResponse(TypedDict):
    """POST /api/fail_cache_open 打开失败 500（唯一带 ok:false + error 的信封）。"""
    ok: Literal[False]
    error: str


# =========================================================================
# 非 JSON 响应（页面 / 日志下载 / SSE）：锁可观测信封，不锁正文
# =========================================================================
class PageOkResponse(TypedDict):
    """GET / 与 /tpltool 成功：HTML 字节流（/ 会注入 __UI_BUILD__ 版本戳）。"""
    status_code: Literal[200]
    content_type: str         # HTML_CONTENT_TYPE
    cache_control: str        # CACHE_CONTROL


class LogDownloadResponse(TypedDict):
    """GET /api/log_download：text/plain 附件 + BOM + `#` 头段 + 全量缓冲。"""
    status_code: Literal[200]
    content_type: str                     # LOG_DOWNLOAD_CONTENT_TYPE
    content_disposition_prefix: str       # 'attachment; filename="faa_log_'
    body_starts_with_bom: Literal[True]   # \\ufeff（Windows 记事本按 UTF-8 打开）
    head_first_line: str                  # "# FlowerAutoAssistant 运行日志"


class SseStreamResponse(TypedDict):
    """GET /api/stream：text/event-stream；事件名契约见 SSE_EVENTS。"""
    status_code: Literal[200]
    content_type: str                 # SSE_CONTENT_TYPE
    first_status_payload: StatusResponse   # 连接建立后立即首推的 status 首帧
    first_log_payload: LogResponse         # 游标 0 起步的会话回放帧


# SSE 各事件 data 载荷（与对应 GET 端点同形；frame 仅 ?frames=1）
SseLogEvent = LogResponse
SseStatusEvent = StatusResponse
SseFailuresEvent = FailuresResponse
SseFrameEvent = FrameResponse
