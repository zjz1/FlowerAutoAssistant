# -*- coding: utf-8 -*-
"""FAA HTTP/SSE 契约 golden 测试（P1 · 契约盘点与 golden tests）。

依据 _platform_dev/endpoint_matrix.md（34 端点 = handler 直调 30 / 临时 server 3 /
子进程 1）与 transport/http/contracts.py（TypedDict 契约）**只锁现状**：
固定字段名集合与字段类型、各端点自身能力内的错误码与 {"error": ...} 信封；
不固定时间、路径、计数等动态值；不改任何业务逻辑。

三类测试方式（与矩阵口径一致）:
- handler 直调/临时 server（``ThreadingHTTPServer(("127.0.0.1", 0), Handler)`` +
  urllib —— 矩阵明示 handler 类「现状即如此」）：除 GET /、/tpltool、/api/stream
  外的 31 个端点，含各端点错误码（400/404/405/409/413/500/502/503 按实际能力；
  415 现状任何端点都不产生 —— 见 REPORT，不硬造）;
- 临时 server 专项：页面 GET /、/tpltool（原始字节流 + 缺失 500）、GET /api/stream
  （SSE 连接建立 → 首帧 status/log → 客户端断开的最小用例；深度时序留给 P2）、
  横切行为（403 Host/Origin、404 双形、405、413、500 兜底、JSON 信封头）;
- 子进程：POST /api/shutdown —— ``shutdown_server()`` 用 0.3s Timer 停掉**本进程**
  的 server（进程级副作用），**绝不在测试进程内调用**：起 ``webui.py --port <临时端口>``
  子进程，POST shutdown 断言响应体、进程退出码 0 与端口释放。

离线与确定性纪律: fake engine（tests/fake_engine.FakeEngine 扩展桩，不改共享桩文件）
/ 临时目录 / 系统分配临时端口（绝不绑定生产默认 8765）；不连设备/模拟器/账号；
等待一律「小步轮询 + 次数上限」（无裸 sleep 竞态）；日志/截图缓存/标注文件/页面根/
config 落盘全部重定向到临时目录并在 tearDown 精确复位全局态；文件读写显式 utf-8。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

import plant
import webui
from app import (engine_service, failcache_service, lifecycle_service,
                 log_service, run_service)
from ocr_engine import (clear_failures, clear_stop, get_failures, load_flows,
                        report_failure, stop_requested)
from tests.fake_engine import FakeEngine
from transport.http import contracts
from transport.http.handler import Handler

ROOT = Path(__file__).resolve().parents[1]

# 回环请求一律绕过系统代理（与 app/lifecycle_service 同口径，防 HTTP_PROXY 劫持 127.0.0.1）
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def keys_of(td) -> set:
    """TypedDict 键面（含继承键）→ golden 断言的「固定字段名集合」。"""
    return set(td.__annotations__)


def free_port() -> int:
    """向系统借一个临时端口（绑定后立即释放，供子进程使用）。"""
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def bounded_wait(predicate, timeout_s: float = 5.0, interval: float = 0.01) -> bool:
    """小步轮询等待条件成立（确定性纪律：不裸 sleep 等状态）。"""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


class GoldenFakeEngine(FakeEngine):
    """在共享桩 tests/fake_engine.FakeEngine 上补 HTTP 契约面需要的引擎能力。

    不改共享桩文件（避免影响既有测试）。未连接形态 = 不设 ``_ctrl``
    （与 app/engine_service.is_connected 的判据一致）。
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ctrl = None
        self.connect_ok = True
        self.frame = None

    def as_connected(self) -> "GoldenFakeEngine":
        self._ctrl = SimpleNamespace(connected=True)
        return self

    def connect(self) -> bool:
        if self.connect_ok:
            self.as_connected()
        return self.connect_ok

    def screenshot(self):
        return self.frame

    def click_rel(self, rx, ry):
        self.calls.append(("click_rel", float(rx), float(ry)))

    def update_config(self, **kwargs) -> None:
        """fake 落盘：只更新内存 config，绝不写 data/config.json。"""
        self.config.update(kwargs)


class GoldenServerBase(unittest.TestCase):
    """临时 server（127.0.0.1:0）+ 统一注入/复位基类。

    setUp 把日志/HTTP 访问日志/截图缓存/归档目录重定向到本用例的临时目录、
    注入 fake 引擎（防止 get_engine() 在测试进程真建引擎），tearDown 精确复位。
    """

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.srv_thread = threading.Thread(target=cls.srv.serve_forever, daemon=True,
                                          name="golden-http-server")
        cls.srv_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.srv_thread.join(timeout=3)

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self._saved = {
            "engine": engine_service.ENGINE,
            "log": (log_service.LOG_FILE, log_service.HTTP_LOG_FILE),
            "cache": (failcache_service.FAIL_CACHE_DIR, failcache_service.FAIL_ARCHIVE_DIR),
            "archive": failcache_service.LAST_ARCHIVE,
            "prompt_pending": failcache_service._CACHE_PROMPT_PENDING,
            "running": run_service.running(),
        }
        log_service.LOG_FILE = self.tmp / "runtime.txt"
        log_service.HTTP_LOG_FILE = self.tmp / "http.txt"
        failcache_service.FAIL_CACHE_DIR = self.tmp / "fail_cache"
        failcache_service.FAIL_ARCHIVE_DIR = self.tmp / "fail_archives"
        failcache_service.LAST_ARCHIVE = None
        failcache_service._CACHE_PROMPT_PENDING = True
        log_service.reset_history()
        failcache_service.invalidate_stat()
        clear_failures()
        clear_stop()
        run_service.set_running(False)
        self.engine = GoldenFakeEngine()
        engine_service.ENGINE = self.engine

    def tearDown(self):
        engine_service.ENGINE = self._saved["engine"]
        run_service.set_running(self._saved["running"])
        failcache_service.LAST_ARCHIVE = self._saved["archive"]
        failcache_service._CACHE_PROMPT_PENDING = self._saved["prompt_pending"]
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._saved["log"]
        (failcache_service.FAIL_CACHE_DIR,
         failcache_service.FAIL_ARCHIVE_DIR) = self._saved["cache"]
        failcache_service.invalidate_stat()
        clear_failures()
        clear_stop()
        self._td.cleanup()

    # ---- HTTP helpers ----
    def _open(self, req: urllib.request.Request, timeout: float = 5.0):
        return _OPENER.open(req, timeout=timeout)

    def get_json(self, path: str, headers: dict | None = None):
        req = urllib.request.Request(self.base_url + path, headers=headers or {})
        try:
            resp = self._open(req)
        except urllib.error.HTTPError as e:
            try:
                raw, hdrs, code = e.read(), e.headers, e.code
            finally:
                e.close()
            return code, json.loads(raw.decode("utf-8")), hdrs
        with resp:
            raw, hdrs, code = resp.read(), resp.headers, resp.status
        return code, json.loads(raw.decode("utf-8")), hdrs

    def get_raw(self, path: str, headers: dict | None = None):
        req = urllib.request.Request(self.base_url + path, headers=headers or {})
        try:
            resp = self._open(req)
        except urllib.error.HTTPError as e:
            try:
                raw, hdrs, code = e.read(), e.headers, e.code
            finally:
                e.close()
            return code, hdrs, raw
        with resp:
            raw, hdrs, code = resp.read(), resp.headers, resp.status
        return code, hdrs, raw

    def post_json(self, path: str, obj: dict | None = None, headers: dict | None = None):
        data = json.dumps(obj if obj is not None else {}, ensure_ascii=False).encode("utf-8")
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        req = urllib.request.Request(self.base_url + path, data=data, headers=h,
                                     method="POST")
        try:
            resp = self._open(req)
        except urllib.error.HTTPError as e:
            try:
                raw, hdrs, code = e.read(), e.headers, e.code
            finally:
                e.close()
            return code, json.loads(raw.decode("utf-8")), hdrs
        with resp:
            raw, hdrs, code = resp.read(), resp.headers, resp.status
        return code, json.loads(raw.decode("utf-8")), hdrs

    def assert_error(self, body: dict, fragment: str | None = None):
        """统一错误信封 {"error": ...}（可选断言文案片段）。"""
        self.assertEqual(set(body), {"error"}, body)
        if fragment is not None:
            self.assertIn(fragment, body["error"])


class ContractInventoryTests(unittest.TestCase):
    """契约清单钉子：34 端点对账 + contracts.py 纪律（纯 stdlib、不参与运行时）。"""

    def test_post_inventory_matches_live_routes(self):
        self.assertEqual(set(webui._POST_ROUTES),
                         {f"/api/{a}" for a in contracts.POST_APIS})
        self.assertEqual(len(webui._POST_ROUTES), 17)

    def test_endpoint_inventory_totals_34(self):
        self.assertEqual(len(contracts.PAGE_ROUTES), 2)
        self.assertEqual(len(contracts.GET_APIS), 15)
        self.assertEqual(len(contracts.POST_APIS), 17)
        self.assertEqual(contracts.TOTAL_ENDPOINTS, 34)

    def test_contracts_module_is_stdlib_only(self):
        """契约文件不得导入运行时模块（engine/app/三方库），只作测试契约。"""
        source = (ROOT / "transport" / "http" / "contracts.py").read_text(encoding="utf-8")
        for forbidden in ("import app", "from app", "import ocr_engine",
                          "from ocr_engine", "import ocr_ui", "import cv2"):
            self.assertNotIn(forbidden, source)


class GoldenPageTests(GoldenServerBase):
    """GET / 与 /tpltool（临时 server 类：原始字节流 + 页面缺失 500）。"""

    def test_index_page_envelope(self):
        status, headers, raw = self.get_raw("/")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Type"), contracts.HTML_CONTENT_TYPE)
        self.assertEqual(headers.get("Cache-Control"), contracts.CACHE_CONTROL)
        html = raw.decode("utf-8")
        self.assertIn("EventSource", html)        # 页面是 /api/stream 的 SSE 消费方
        self.assertNotIn("__UI_BUILD__", html)    # 版本戳已被 ui_build() 注入替换

    def test_tpltool_page_envelope(self):
        status, headers, raw = self.get_raw("/tpltool")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Type"), contracts.HTML_CONTENT_TYPE)
        self.assertTrue(raw)

    def test_missing_pages_500(self):
        with mock.patch("transport.http.pages.BASE", self.tmp):
            status, body, _ = self.get_json("/")
            self.assertEqual(status, 500)
            self.assertEqual(body, {"error": "webui.html missing"})
            status, body, _ = self.get_json("/tpltool")
            self.assertEqual(status, 500)
            self.assertEqual(body, {"error": "tpltool.html missing"})


class GoldenHealthReadyPresetTests(GoldenServerBase):
    """GET /api/health、/api/ready（探针绝不创建引擎）与 /api/plant_presets。"""

    def test_health_golden_without_engine(self):
        engine_service.ENGINE = None
        before = engine_service.peek_engine()
        status, body, headers = self.get_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.HealthResponse))
        self.assertEqual(body["service"], "faa")
        self.assertIs(body["ok"], True)
        self.assertEqual(body["pid"], os.getpid())
        self.assertEqual(body["port"], self.port)
        self.assertIsInstance(body["uptime_s"], float)
        self.assertIs(body["running"], False)
        self.assertIs(body["engine_loaded"], False)
        self.assertIs(engine_service.peek_engine(), before)   # 探针绝不创建引擎

    def test_ready_golden_offline_and_connected(self):
        engine_service.ENGINE = None
        status, body, _ = self.get_json("/api/ready")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.ReadyResponse))
        self.assertEqual(body, {"ready": True, "connected": False,
                                "engine_loaded": False, "running": False})
        self.engine.as_connected()
        engine_service.ENGINE = self.engine
        status, body, _ = self.get_json("/api/ready")
        self.assertEqual(status, 200)
        self.assertEqual((body["ready"], body["connected"], body["engine_loaded"]),
                         (True, True, True))

    def test_plant_presets_golden(self):
        status, body, headers = self.get_json("/api/plant_presets")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Type"), contracts.JSON_CONTENT_TYPE)
        flowers = body["flowers"]
        self.assertTrue(flowers)
        for fl in flowers:
            self.assertIn("name", fl)
            self.assertTrue(fl["colors"])
            for color in fl["colors"]:
                self.assertIn("seed", color)
                self.assertIsInstance(color["rare"], bool)

    def test_plant_presets_500_on_library_error(self):
        with mock.patch.object(plant, "load_presets",
                               side_effect=ValueError("golden-种子库不可用")):
            status, body, _ = self.get_json("/api/plant_presets")
        self.assertEqual(status, 500)
        self.assert_error(body, "golden-种子库不可用")


class GoldenStatusTests(GoldenServerBase):
    """GET /api/status、/api/flows、/api/kb、/api/daily 的字段集合。"""

    def test_status_golden_offline(self):
        status, body, _ = self.get_json("/api/status")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.StatusResponse))
        self.assertIs(body["connected"], False)
        self.assertIs(body["running"], False)
        self.assertIsNone(body["current_module"])
        self.assertIsInstance(body["flow_dir"], str)
        self.assertTrue(body["flow_dir"].endswith("flows"))
        self.assertIsInstance(body["ui_build"], str)
        self.assertTrue(body["ui_build"])          # webui.html 在仓 → mtime_ns 非空
        self.assertIn("minimize_to_tray", body)    # 偏差 D3：文档样例缺此键，代码现状
        self.assertEqual(set(body["fail_cache"]), keys_of(contracts.FailCacheSummary))
        self.assertIsNone(body["fail_cache"]["archived"])

    def test_flows_golden(self):
        status, body, _ = self.get_json("/api/flows")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), {"flows"})
        flows = body["flows"]
        self.assertGreaterEqual(len(flows), 7)     # 与 tools/api_contract_selftest.py 口径一致
        for f in flows:
            self.assertEqual(set(f), keys_of(contracts.FlowSummary))
            self.assertTrue(f["file"].endswith(".json"))

    def test_kb_golden(self):
        status, body, _ = self.get_json("/api/kb")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.KbResponse))
        self.assertIsInstance(body["click_log"], dict)
        self.assertIsInstance(body["close_buttons"], list)

    def test_daily_golden(self):
        status, body, _ = self.get_json("/api/daily")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.DailyResponse))
        self.assertTrue(body["modules"])
        for m in body["modules"]:
            self.assertEqual(set(m), {"id", "flow", "name", "required", "settings"})
            for s in m["settings"]:
                self.assertEqual(set(s) - {"options", "min", "max"},
                                 keys_of(contracts.DailySetting))
                self.assertIn(s["type"], ("switch", "text", "enum", "int"))
        plant_module = next(m for m in body["modules"] if m["id"] == "plant")
        by_key = {s["key"]: s for s in plant_module["settings"]}
        self.assertEqual(by_key["plant_seed_mode"]["type"], "enum")   # 偏差 D2：enum 已存在
        self.assertIn("options", by_key["plant_seed_mode"])
        self.assertNotIn("min", by_key["plant_seed_mode"])
        self.assertEqual(by_key["plant_count"]["type"], "int")
        self.assertEqual(by_key["plant_count"]["min"], 1)
        self.assertEqual(by_key["plant_count"]["max"], 360)
        self.assertNotIn("options", by_key["plant_count"])


class GoldenRunTests(GoldenServerBase):
    """运行控制与编排：/api/run、/api/run_daily、/api/run_buy_seed、/api/preflight、
    /api/stop —— 副作用端点用 fake run_service._spawn / fake engine。"""

    def _flow_name(self, suffix: str) -> str:
        for f in load_flows():
            if str(f.get("_file", "")).endswith(suffix):
                return f["name"]
        self.fail(f"fixture 缺失: {suffix}")

    # ---- /api/run ----
    def test_run_400_unknown_flow(self):
        status, body, _ = self.post_json("/api/run", {"flow": "绝对不存在的流程xyz"})
        self.assertEqual(status, 400)
        self.assert_error(body, "未找到流程")

    def test_run_200_with_fake_spawn(self):
        name = self._flow_name("flow_buy_seed.json")
        with mock.patch.object(run_service, "_spawn") as spawn:
            status, body, _ = self.post_json("/api/run", {"flow": name, "mode": "use"})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.RunResponse))
        self.assertIs(body["ok"], True)
        self.assertEqual(body["started"], name)
        self.assertEqual(spawn.call_count, 1)

    def test_run_409_conflict(self):
        run_service.set_running(True)
        status, body, _ = self.post_json("/api/run",
                                         {"flow": self._flow_name("flow_buy_seed.json")})
        self.assertEqual(status, 409)
        self.assert_error(body, "已有流程在运行")

    # ---- /api/run_daily ----
    def test_run_daily_400_finish_action(self):
        status, body, _ = self.post_json(
            "/api/run_daily", {"selected": ["startup"], "finish_action": "bogus"})
        self.assertEqual(status, 400)
        self.assert_error(body, "finish_action")

    def test_run_daily_400_empty_selection(self):
        status, body, _ = self.post_json("/api/run_daily", {"selected": []})
        self.assertEqual(status, 400)
        self.assert_error(body, "未勾选任何任务")

    def test_run_daily_500_missing_plan(self):
        with mock.patch("transport.http.run.BASE", self.tmp):
            status, body, _ = self.post_json("/api/run_daily", {"selected": ["startup"]})
        self.assertEqual(status, 500)
        self.assert_error(body, "daily.json 缺失")

    def test_run_daily_200_with_fake_spawn(self):
        plan = json.loads((ROOT / "flows" / "daily.json").read_text(encoding="utf-8"))
        with mock.patch.object(run_service, "_spawn"):
            status, body, _ = self.post_json(
                "/api/run_daily", {"selected": ["startup"], "mode": "use"})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.RunDailyResponse))
        self.assertIs(body["ok"], True)
        self.assertEqual(body["count"], 1)
        self.assertEqual(body["started"], plan["name"])

    def test_run_daily_409_conflict(self):
        run_service.set_running(True)
        status, body, _ = self.post_json("/api/run_daily", {"selected": ["startup"]})
        self.assertEqual(status, 409)
        self.assert_error(body, "已有流程在运行")

    # ---- /api/preflight ----
    def test_preflight_golden(self):
        status, body, _ = self.post_json("/api/preflight", {"modules": ["startup"]})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.PreflightResponse))
        self.assertTrue(any("开始启动" in x for x in body["enabled"]))
        self.assertTrue(body["disabled"])
        self.assertIn("提示", body["text"])

    def test_preflight_400_not_string_array(self):
        status, body, _ = self.post_json("/api/preflight", {"modules": "startup"})
        self.assertEqual(status, 400)
        self.assert_error(body, "modules 须为字符串数组")

    def test_preflight_400_unknown_module(self):
        status, body, _ = self.post_json("/api/preflight", {"modules": ["nope"]})
        self.assertEqual(status, 400)
        self.assert_error(body, "未知模块")

    # ---- /api/run_buy_seed ----
    def test_run_buy_seed_200_with_fake_spawn(self):
        with mock.patch.object(run_service, "_spawn"):
            status, body, _ = self.post_json(
                "/api/run_buy_seed",
                {"seed": "白色桃花", "count": 2, "times": 1, "mode": "use"})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.RunResponse))
        self.assertIs(body["ok"], True)
        self.assertEqual(body["started"], "购买种子工具")

    def test_run_buy_seed_409_conflict(self):
        run_service.set_running(True)
        status, body, _ = self.post_json("/api/run_buy_seed", {"seed": "白色桃花"})
        self.assertEqual(status, 409)
        self.assert_error(body, "已有流程在运行")

    def test_run_buy_seed_400_invalid_mode(self):
        status, body, _ = self.post_json("/api/run_buy_seed",
                                         {"seed": "白色桃花", "mode": "bad"})
        self.assertEqual(status, 400)
        self.assert_error(body, "mode")

    def test_run_buy_seed_500_library_error(self):
        with mock.patch.object(plant, "load_presets",
                               side_effect=ValueError("golden-库炸了")):
            status, body, _ = self.post_json("/api/run_buy_seed", {"seed": "白色桃花"})
        self.assertEqual(status, 500)
        self.assert_error(body, "种子库不可用")

    # ---- /api/stop ----
    def test_stop_golden_and_side_effect(self):
        status, body, _ = self.post_json("/api/stop")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.StopResponse))
        self.assertIs(body["ok"], True)
        self.assertEqual(body["message"], "已请求停止当前流程")
        self.assertTrue(stop_requested())    # 副作用：停止位已置（tearDown 复位）


class GoldenConfigTests(GoldenServerBase):
    """POST /api/set_config（fake engine.update_config，绝不写 data/config.json）
    与 POST /api/set_mode。"""

    def test_set_config_echo_keys_exact(self):
        status, body, _ = self.post_json("/api/set_config", {"claim_online": False})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.ConfigEchoResponse))
        self.assertIs(body["ok"], True)
        self.assertIs(body["changed"], False)
        self.assertIs(body["claim_online"], False)

    def test_set_config_400_enum_outside_whitelist(self):
        status, body, _ = self.post_json("/api/set_config", {"finish_action": "bogus"})
        self.assertEqual(status, 400)
        self.assert_error(body, "finish_action 仅接受 none/close_client")

    def test_set_config_400_bool_rejects_string(self):
        status, body, _ = self.post_json("/api/set_config", {"claim_online": "false"})
        self.assertEqual(status, 400)
        self.assert_error(body, "布尔")

    def test_set_config_unknown_key_ignored(self):
        """白名单外键忽略不 400（现状锁定）。"""
        status, body, _ = self.post_json("/api/set_config", {"not_a_config_key_zzz": 1})
        self.assertEqual(status, 200)
        self.assertIs(body["ok"], True)

    def test_set_mode_golden_and_silent_invalid(self):
        status, body, _ = self.post_json("/api/set_mode", {"mode": "use"})
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True})
        # 偏差 D11：非法 mode 无 400，非 "test" 一律按 use 静默处理（现状锁定）
        status, body, _ = self.post_json("/api/set_mode", {"mode": "bogus"})
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True})
        self.assertIs(self.engine.debug_click, False)


class GoldenDeviceTests(GoldenServerBase):
    """POST /api/connect、/api/click 与 GET /api/screen、/api/ocr。"""

    def test_connect_502_offline(self):
        self.engine.connect_ok = False
        status, body, _ = self.post_json("/api/connect", {})
        self.assertEqual(status, 502)
        self.assertEqual(body, {"ok": False})    # 失败不带 status

    def test_connect_200_with_fake(self):
        status, body, _ = self.post_json("/api/connect", {})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.ConnectOkResponse))
        self.assertIs(body["ok"], True)
        self.assertIs(body["connected"], True)

    def test_click_400_missing_params(self):
        self.engine.as_connected()        # /api/click 先查连接，未连接 503 优先于 400
        status, body, _ = self.post_json("/api/click", {"foo": 1})
        self.assertEqual(status, 400)
        self.assert_error(body, "需要 {rel:[rx,ry]} 或 {x,y}")

    def test_click_503_not_connected(self):
        status, body, _ = self.post_json("/api/click", {"x": 1, "y": 2})
        self.assertEqual(status, 503)
        self.assertEqual(body, {"error": "未连接"})

    def test_click_200_rel_and_abs(self):
        self.engine.as_connected()
        status, body, _ = self.post_json("/api/click", {"rel": [0.5, 0.5]})
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True})
        status, body, _ = self.post_json("/api/click", {"x": 960, "y": 540})
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True})
        self.assertIn(("click_rel", 0.5, 0.5), self.engine.calls)
        self.assertIn(("click_abs", 960, 540), self.engine.calls)

    def test_screen_503_not_connected(self):
        status, body, _ = self.get_json("/api/screen")
        self.assertEqual(status, 503)
        self.assertEqual(set(body), {"error", "status"})
        self.assertEqual(body["error"], "未连接")
        self.assertEqual(set(body["status"]), keys_of(contracts.StatusResponse))

    def test_screen_200_fake_frame(self):
        self.engine.as_connected()
        self.engine.frame = np.zeros((4, 4, 3), dtype=np.uint8)
        status, body, _ = self.get_json("/api/screen")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.FrameResponse))
        self.assertIsInstance(body["jpeg"], str)
        self.assertTrue(body["jpeg"])
        self.assertEqual((body["w"], body["h"]), (1920, 1080))

    def test_ocr_503_not_connected(self):
        status, body, _ = self.get_json("/api/ocr")
        self.assertEqual(status, 503)
        self.assertEqual(set(body), {"error", "status"})
        self.assertEqual(body["error"], "未连接")

    def test_ocr_200_with_stub_ocr(self):
        self.engine.as_connected()
        self.engine.frame = np.zeros((16, 16, 3), dtype=np.uint8)
        blocks = [{"text": "golden", "score": 0.99, "box": [10.0, 10.0, 110.0, 60.0]}]
        with mock.patch("ocr_ui.ocr_image", return_value=blocks):
            status, body, _ = self.get_json("/api/ocr")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), {"boxes"})
        box = body["boxes"][0]
        self.assertEqual(set(box), keys_of(contracts.OcrBox))
        self.assertEqual(box["text"], "golden")
        self.assertEqual(len(box["rel"]), 2)
        self.assertEqual(len(box["box"]), 4)


class GoldenLogTests(GoldenServerBase):
    """GET /api/log、/api/log_download、/api/failures 与 POST /api/log_clear、
    /api/failures_clear（日志/缓存目录已重定向到临时目录）。"""

    def test_log_golden_cursor_and_400(self):
        log_service.append("golden甲")
        log_service.append("golden乙")
        status, body, _ = self.get_json("/api/log?after=0")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.LogResponse))
        self.assertEqual(body["next"], 2)
        self.assertEqual(body["lines"], ["golden甲", "golden乙"])
        status, body, _ = self.get_json("/api/log?after=1")
        self.assertEqual(body["lines"], ["golden乙"])
        status, body, _ = self.get_json("/api/log?after=99")      # 越界 → 空
        self.assertEqual(status, 200)
        self.assertEqual(body["lines"], [])
        status, body, _ = self.get_json("/api/log?after=abc")     # 非整数 → 400
        self.assertEqual(status, 400)
        self.assert_error(body, "after")

    def test_log_download_golden(self):
        log_service.append("golden下载标记")
        status, headers, raw = self.get_raw("/api/log_download")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Type"), contracts.LOG_DOWNLOAD_CONTENT_TYPE)
        self.assertTrue(headers.get("Content-Disposition", "")
                        .startswith('attachment; filename="faa_log_'))
        text = raw.decode("utf-8")
        self.assertTrue(text.startswith("\ufeff"))               # BOM 头
        self.assertTrue(text.startswith("\ufeff# FlowerAutoAssistant 运行日志"))
        self.assertIn("golden下载标记", text)
        self.assertIn("# 总行数", text)
        self.assertIn("# 归档目录: data/fail_archives/", text)

    def test_log_clear_golden(self):
        log_service.append("将被清除")
        report_failure("golden", "清除前")
        status, body, _ = self.post_json("/api/log_clear")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True, "next": 0})
        self.assertEqual(get_failures(0)[0], [])                 # 失败清单连带清空
        lines = log_service.snapshot()
        self.assertTrue(lines)
        self.assertIn("运行日志已被手动清除", lines[0])

    def test_failures_golden_and_clear(self):
        report_failure("golden模块", "细节甲")
        status, body, _ = self.get_json("/api/failures?after=0")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.FailuresResponse))
        self.assertEqual(len(body["items"]), 1)
        self.assertEqual(set(body["items"][0]), keys_of(contracts.FailureItem))
        nxt = body["next"]
        self.assertIsInstance(nxt, int)
        status, body, _ = self.get_json(f"/api/failures?after={nxt}")
        self.assertEqual(body["items"], [])
        status, body, _ = self.get_json("/api/failures?after=abc")  # 宽容回 0（偏差 D5）
        self.assertEqual(status, 200)
        self.assertEqual(len(body["items"]), 1)
        status, body, _ = self.post_json("/api/failures_clear")
        self.assertEqual(status, 200)
        self.assertEqual(body, {"ok": True})
        self.assertEqual(get_failures(0)[0], [])


class GoldenFailCacheTests(GoldenServerBase):
    """GET /api/fail_cache_info 与 POST /api/fail_cache_clean、/api/fail_cache_open
    （缓存目录重定向 + 合成 fixture；os.startfile 必须打桩）。"""

    def _make_file(self, session: str, name: str, size: int = 8):
        d = failcache_service.FAIL_CACHE_DIR / session
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_bytes(b"x" * size)

    def test_fail_cache_info_golden(self):
        self._make_file("s1", "fail_20261118_001_a.jpg", 10)
        self._make_file("s1", "fail_20261120_002_b.png", 20)
        status, body, _ = self.get_json("/api/fail_cache_info")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.FailCacheInfoResponse))
        self.assertEqual(body["bytes"], 30)
        self.assertEqual(body["count"], 2)
        self.assertEqual(body["sessions"], 1)
        self.assertEqual(body["oldest"], "20261118")
        self.assertEqual(body["files"],
                         ["s1/fail_20261118_001_a.jpg", "s1/fail_20261120_002_b.png"])
        self.assertIsInstance(body["mb"], float)
        self.assertIsInstance(body["threshold_mb"], float)
        self.assertIs(body["exceed"], False)
        # router 排序的是副本：stat() 缓存的 files 必须仍为 set（D7 回归钉）
        self.assertIsInstance(failcache_service.stat()["files"], set)

    def test_fail_cache_clean_all(self):
        self._make_file("s1", "fail_20261118_001_a.jpg", 10)
        self._make_file("s1", "fail_20261120_002_b.png", 20)
        status, body, _ = self.post_json("/api/fail_cache_clean", {"mode": "all"})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.FailCacheCleanResponse))
        self.assertEqual((body["ok"], body["removed"], body["bytes"],
                          body["sessions"], body["kept"]), (True, 2, 30, 1, 0))

    def test_fail_cache_clean_days(self):
        self._make_file("s_old", "fail_20200101_001_x.jpg", 5)
        self._make_file("s_new", "fail_29991231_001_y.jpg", 5)
        status, body, _ = self.post_json("/api/fail_cache_clean",
                                         {"mode": "days", "days": 7})
        self.assertEqual(status, 200)
        self.assertEqual((body["removed"], body["kept"]), (1, 1))

    def test_fail_cache_open_golden_and_500(self):
        target = self.tmp / "fc_open"
        with mock.patch("transport.http.router._FAIL_CACHE_DIR", target), \
                mock.patch("os.startfile", lambda *a, **k: None, create=True):
            status, body, _ = self.post_json("/api/fail_cache_open")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.FailCacheOpenResponse))
        self.assertIs(body["ok"], True)
        self.assertEqual(body["dir"], str(target))
        self.assertTrue(target.exists())          # 目录已先建
        with mock.patch("transport.http.router._FAIL_CACHE_DIR", target), \
                mock.patch("os.startfile", side_effect=OSError("golden-打不开"),
                           create=True):
            status, body, _ = self.post_json("/api/fail_cache_open")
        self.assertEqual(status, 500)
        self.assertEqual(set(body), {"ok", "error"})
        self.assertIs(body["ok"], False)
        self.assertIn("golden-打不开", body["error"])


class GoldenTemplateTests(GoldenServerBase):
    """GET /api/tplt_init 与 POST /api/tplt_load、/api/tplt_contour、/api/tplt_submit
    （模板根/标注文件重定向；画面用合成 ndarray；轮廓走真 cv2，离线可跑）。"""

    def _frame_image(self, size: int = 32, mode: str = "blank"):
        """合成画面: blank=全黑（截图/尺寸用途）; square=白方块（轮廓 200）;
        dot=单像素亮点（前景占比过小 → 404）。"""
        img = np.zeros((size, size, 3), dtype=np.uint8)
        if mode == "square":
            img[size // 4: size // 2, size // 4: size // 2] = 255
        elif mode == "dot":
            img[size // 2, size // 2] = 255
        return img

    def test_tplt_init_503(self):
        status, body, _ = self.get_json("/api/tplt_init")
        self.assertEqual(status, 503)
        self.assertEqual(set(body), {"error", "status"})
        self.assertIn("未连接", body["error"])

    def test_tplt_init_200(self):
        self.engine.as_connected()
        self.engine.frame = self._frame_image(mode="blank")
        status, body, _ = self.get_json("/api/tplt_init")
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.FrameResponse))
        self.assertEqual((body["w"], body["h"]), (32, 32))

    def test_tplt_load_golden_and_400s(self):
        import cv2
        debug = self.tmp / "debug"
        debug.mkdir()
        ok_path = debug / "ok.png"
        self.assertTrue(cv2.imwrite(str(ok_path), self._frame_image(mode="blank")))
        with mock.patch("transport.http.template.BASE", self.tmp):
            status, body, _ = self.post_json("/api/tplt_load", {"path": "debug/ok.png"})
            self.assertEqual(status, 200)
            self.assertEqual(set(body), keys_of(contracts.TpltLoadResponse))
            self.assertEqual(body["loaded"], "ok.png")
            self.assertEqual((body["w"], body["h"]), (32, 32))
            status, body, _ = self.post_json("/api/tplt_load", {"path": "outside.png"})
            self.assertEqual(status, 400)
            self.assert_error(body, "仅允许载入 debug/")
            status, body, _ = self.post_json("/api/tplt_load", {"path": "debug/missing.png"})
            self.assertEqual(status, 400)
            self.assert_error(body, "文件不存在")

    def test_tplt_contour_503(self):
        status, body, _ = self.post_json("/api/tplt_contour",
                                         {"x0": 0, "y0": 0, "x1": 32, "y1": 32})
        self.assertEqual(status, 503)
        self.assertEqual(body, {"error": "未连接: 请先到主界面完成「连接设备」后再使用"})

    def test_tplt_contour_400s(self):
        self.engine.as_connected()
        self.engine.frame = self._frame_image(mode="blank")
        status, body, _ = self.post_json("/api/tplt_contour", {})
        self.assertEqual(status, 400)
        self.assert_error(body, "缺少矩形 x0/y0/x1/y1")
        status, body, _ = self.post_json("/api/tplt_contour",
                                         {"x0": 0, "y0": 0, "x1": 2, "y1": 2})
        self.assertEqual(status, 400)
        self.assert_error(body, "矩形过小")

    def test_tplt_contour_200(self):
        self.engine.as_connected()
        self.engine.frame = self._frame_image(mode="square")
        status, body, _ = self.post_json("/api/tplt_contour",
                                         {"x0": 0, "y0": 0, "x1": 32, "y1": 32})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.TpltContourResponse))
        self.assertIs(body["ok"], True)
        self.assertGreaterEqual(body["n"], 1)
        self.assertEqual(len(body["points"]), body["n"])
        for pt in body["points"]:
            self.assertEqual(len(pt), 2)

    def test_tplt_contour_404_no_foreground(self):
        """空白画面 → 未检出轮廓 / 前景占比过小（两种 404 文案均含「前景」）。"""
        self.engine.as_connected()
        self.engine.frame = self._frame_image(mode="dot")
        status, body, _ = self.post_json("/api/tplt_contour",
                                         {"x0": 0, "y0": 0, "x1": 32, "y1": 32})
        self.assertEqual(status, 404)
        self.assert_error(body, "前景")

    def test_tplt_submit_400_missing_size(self):
        with mock.patch("transport.http.template._ANNOT_FILE", self.tmp / "annot.jsonl"):
            status, body, _ = self.post_json("/api/tplt_submit", {})
        self.assertEqual(status, 400)
        self.assert_error(body, "缺少画面尺寸")

    def test_tplt_submit_200_and_id_sanitized(self):
        annot = self.tmp / "annot.jsonl"
        with mock.patch("transport.http.template._ANNOT_FILE", annot):
            status, body, _ = self.post_json(
                "/api/tplt_submit",
                {"w": 100, "h": 50, "annotation_id": "../x",
                 "rects": [], "points": [[1.0, 2.0]]})
        self.assertEqual(status, 200)
        self.assertEqual(set(body), keys_of(contracts.TpltSubmitResponse))
        self.assertEqual(body["annotation_id"], "x")     # 路径穿越净化（W2-004）
        lines = annot.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        record = json.loads(lines[0])
        self.assertEqual(record["annotation_id"], "x")
        self.assertEqual(record["image_size"], [100, 50])
        self.assertEqual(set(record), {"annotation_id", "ts", "image_size", "shot",
                                       "rects", "points", "strokes", "contours",
                                       "annotations", "coord_note", "meta"})


class GoldenCrossCuttingTests(GoldenServerBase):
    """横切行为（矩阵 §2，不计端点数）：403 Host/Origin、404 双形、405、413、
    500 兜底、JSON 信封头。全部为现状锁定。"""

    def test_404_no_such_api(self):
        status, body, _ = self.get_json("/api/definitely_missing")
        self.assertEqual(status, 404)
        self.assertEqual(body, {"error": "no such api"})

    def test_404_notfound_non_api(self):
        status, body, _ = self.get_json("/no/such/page")
        self.assertEqual(status, 404)
        self.assertEqual(body, {"error": "notfound"})

    def test_405_post_to_get_endpoint(self):
        status, body, _ = self.post_json("/api/status", {})
        self.assertEqual(status, 405)
        self.assertEqual(body, {"error": "method not allowed"})

    def test_403_host_not_loopback(self):
        status, body, _ = self.get_json("/api/health", headers={"Host": "evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(body, {"error": "host not allowed"})

    def test_403_origin_not_allowed(self):
        status, body, _ = self.post_json("/api/stop", {},
                                         headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(body, {"error": "origin not allowed"})

    def test_413_body_limit(self):
        """POST body > 1MB → 413。raw socket 只发头等响应（服务端在读完 body 前
        就应答），避免「客户端仍在发体、服务端已关连接」的 RST 竞态。"""
        limit = contracts.MAX_BODY_BYTES
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            head = (f"POST /api/stop HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\n"
                    f"Content-Type: application/json\r\n"
                    f"Content-Length: {limit + 1}\r\n\r\n")
            sock.sendall(head.encode("ascii"))
            buf = b""
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                buf += chunk
                head_part, _, body_part = buf.partition(b"\r\n\r\n")
                if head_part and b"}" in body_part:
                    break
        head_part, _, body_part = buf.partition(b"\r\n\r\n")
        status_line = head_part.split(b"\r\n", 1)[0]
        self.assertIn(b"413", status_line,
                      status_line[:64].decode("ascii", "replace"))   # Handler 为 HTTP/1.0 口径
        self.assertEqual(json.loads(body_part.decode("utf-8")),
                         {"error": "请求体过大(上限 1MB)"})

    def test_500_get_fallback(self):
        with mock.patch("transport.http.router._status",
                        side_effect=RuntimeError("golden-500-get")):
            status, body, _ = self.get_json("/api/status")
        self.assertEqual(status, 500)
        self.assertEqual(body, {"error": "golden-500-get"})

    def test_500_post_fallback(self):
        with mock.patch("transport.http.run.request_stop",
                        side_effect=RuntimeError("golden-500-post")):
            status, body, _ = self.post_json("/api/stop")
        self.assertEqual(status, 500)
        self.assertEqual(body, {"error": "golden-500-post"})

    def test_json_envelope_headers(self):
        status, _, headers = self.get_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Content-Type"), contracts.JSON_CONTENT_TYPE)
        self.assertEqual(headers.get("Cache-Control"), contracts.CACHE_CONTROL)


class GoldenStreamTests(unittest.TestCase):
    """GET /api/stream —— SSE 连接建立 → 首帧 status/log → 客户端断开 → 服务仍健康
    的最小 golden（心跳/帧事件/时序深度用例留给 P2）。此类全局态在 setUp/tearDownClass
    管理：必须等 SSE handler 线程退出后再复位引擎，避免断开竞态下 _status() 真建引擎。"""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        tmp = Path(cls._td.name)
        cls._saved = {
            "engine": engine_service.ENGINE,
            "log": (log_service.LOG_FILE, log_service.HTTP_LOG_FILE),
            "cache": (failcache_service.FAIL_CACHE_DIR, failcache_service.FAIL_ARCHIVE_DIR),
            "running": run_service.running(),
        }
        log_service.LOG_FILE = tmp / "runtime.txt"
        log_service.HTTP_LOG_FILE = tmp / "http.txt"
        failcache_service.FAIL_CACHE_DIR = tmp / "fail_cache"
        failcache_service.FAIL_ARCHIVE_DIR = tmp / "fail_archives"
        log_service.reset_history()
        failcache_service.invalidate_stat()
        clear_failures()
        clear_stop()
        run_service.set_running(False)
        cls.engine = GoldenFakeEngine()
        engine_service.ENGINE = cls.engine
        log_service.append("golden-sse-marker")
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.srv_thread = threading.Thread(target=cls.srv.serve_forever, daemon=True,
                                          name="golden-sse-server")
        cls.srv_thread.start()
        # 基准含 server 线程自身：SSE handler 线程退出后 active_count 应回落到该值
        cls._baseline_threads = threading.active_count()

    @classmethod
    def tearDownClass(cls):
        # 客户端已断开 → SSE handler 下一次写失败即退线程；等它退出再复位全局态
        exited = bounded_wait(
            lambda: threading.active_count() <= cls._baseline_threads, timeout_s=5.0)
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.srv_thread.join(timeout=3)
        engine_service.ENGINE = cls._saved["engine"]
        run_service.set_running(cls._saved["running"])
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = cls._saved["log"]
        (failcache_service.FAIL_CACHE_DIR,
         failcache_service.FAIL_ARCHIVE_DIR) = cls._saved["cache"]
        failcache_service.invalidate_stat()
        clear_failures()
        clear_stop()
        cls._td.cleanup()
        if not exited:
            raise AssertionError("SSE handler 线程未在 5s 内退出（断开检测回归）")

    def test_stream_connect_first_frames_then_disconnect(self):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/stream",
                                     headers={"Accept": "text/event-stream"})
        events: dict = {}
        with _OPENER.open(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.headers.get("Content-Type"), contracts.SSE_CONTENT_TYPE)
            self.assertEqual(resp.headers.get("Cache-Control"), contracts.CACHE_CONTROL)
            cur = ""
            reader = getattr(resp, "fp", resp)
            deadline = time.monotonic() + 8.0
            while time.monotonic() < deadline:
                if "status" in events and "log" in events:
                    break
                try:
                    line = reader.readline()
                except (TimeoutError, OSError):
                    continue
                if not line:
                    break
                text = line.decode("utf-8", "replace").rstrip("\r\n")
                if text.startswith("event:"):
                    cur = text[6:].strip()
                elif text.startswith("data:") and cur:
                    events[cur] = json.loads(text[5:].strip())
                    cur = ""
        # 首帧契约：status 连上立即首推（与 /api/status 同形）；log 游标 0 起步回放会话
        self.assertIn("status", events)
        self.assertEqual(set(events["status"]), keys_of(contracts.SseStatusEvent))
        self.assertIn("log", events)
        self.assertEqual(set(events["log"]), keys_of(contracts.SseLogEvent))
        self.assertIn("golden-sse-marker", events["log"]["lines"])
        self.assertIsInstance(events["log"]["next"], int)
        # 断开检测契约：无变化时循环不写（写失败无从发生）。断开后第一次写仍会
        # 成功（对端 RST 未回到服务端），第二次写才失败 —— 故按 0.8s 轮询周期
        # 追加两条间隔 >0.8s 的日志，令 handler 线程经「真实写失败」干净退出
        #（不留孤儿循环；实测 +4.5s 退出，诊断脚本 2026-11-23）。
        log_service.append("golden-sse-kick-1")
        kick_gap = time.monotonic() + 1.5
        while time.monotonic() < kick_gap:
            time.sleep(0.05)
        log_service.append("golden-sse-kick-2")
        self.assertTrue(
            bounded_wait(lambda: threading.active_count() <= self._baseline_threads,
                         timeout_s=5.0),
            "SSE handler 线程未在断开后退出")
        # 连接建立即断开的最小用例：客户端断开后服务仍健康
        with _OPENER.open(f"http://127.0.0.1:{self.port}/api/health", timeout=5) as resp:
            health = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(health["service"], "faa")


# /api/shutdown 子进程服务桩：真实 webui.main() + 日志文件重定向到临时目录
# （不碰仓库 data/ 下任何文件；不传 --parent-pid，进程随 shutdown 正常退出）。
_SUBPROCESS_LAUNCHER = '''# -*- coding: utf-8 -*-
# golden 子进程服务桩（tests/test_api_contract_golden.py 生成，位于系统临时目录）。
import os
import sys
from pathlib import Path

ROOT = r"__ROOT__"
TMP = r"__TMP__"
PORT = __PORT__

sys.path.insert(0, ROOT)
os.chdir(ROOT)

import app.log_service as _log
_log.LOG_FILE = Path(TMP) / "runtime.txt"
_log.HTTP_LOG_FILE = Path(TMP) / "http.txt"

import webui
sys.argv = ["webui.py", "--port", str(PORT)]
webui.main()
'''


class ShutdownSubprocessGoldenTests(unittest.TestCase):
    """POST /api/shutdown —— 进程级副作用，必须子进程（矩阵硬性要求，
    绝不在本测试进程内调用）。子进程 = 真实 ``webui.py`` 服务：就绪握手
    /api/health → POST /api/shutdown 断言响应体 → 进程退出码 0 → 端口释放。"""

    maxDiff = None

    def test_shutdown_via_subprocess(self):
        port = free_port()
        with tempfile.TemporaryDirectory() as td:
            launcher = Path(td) / "golden_shutdown_server.py"
            launcher.write_text(
                _SUBPROCESS_LAUNCHER
                .replace("__ROOT__", str(ROOT))
                .replace("__TMP__", td)
                .replace("__PORT__", str(port)),
                encoding="utf-8")
            env = dict(os.environ)
            env.update({"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
                        "PYTHONUNBUFFERED": "1"})
            proc = subprocess.Popen([sys.executable, "-B", str(launcher)],
                                    cwd=str(ROOT), env=env,
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE)
            try:
                self.assertTrue(
                    lifecycle_service.wait_ready(port, timeout=40, proc=proc),
                    f"子进程服务 40s 未就绪 (exit={proc.poll()})")
                with _OPENER.open(f"http://127.0.0.1:{port}/api/health",
                                  timeout=5) as resp:
                    health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["service"], "faa")
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/shutdown", data=b"{}",
                    headers={"Content-Type": "application/json"}, method="POST")
                with _OPENER.open(req, timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload, {"ok": True, "message": "服务已关闭"})
                self.assertEqual(proc.wait(timeout=15), 0)          # 进程正常退出
                self.assertTrue(lifecycle_service.wait_stopped(port, timeout=5),
                                "shutdown 后端口未释放")
            finally:
                if proc.poll() is None:
                    proc.kill()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
                if proc.stderr:
                    proc.stderr.close()


if __name__ == "__main__":
    unittest.main()
