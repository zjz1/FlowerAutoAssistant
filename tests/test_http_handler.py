# -*- coding: utf-8 -*-
"""HTTP Handler 拆分基线：路由 mixin 组装、兼容入口、health/ready 契约。"""
from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import webui
from app import engine_service, failcache_service, log_service, run_service
from ocr_engine.engine import _config as engine_config
from transport.http.base import HandlerBase
from transport.http.device import DeviceRoutes
from transport.http.handler import Handler
from transport.http.log import LogRoutes
from transport.http.meta import MetaRoutes
from transport.http.pages import PageRoutes
from transport.http.router import RouterMixin
from transport.http.run import RunRoutes
from transport.http.status import StatusRoutes
from transport.http.template import TemplateRoutes


class HttpHandlerTests(unittest.TestCase):
    def test_handler_is_composed_of_route_mixins(self):
        for cls in (HandlerBase, RouterMixin, PageRoutes, TemplateRoutes,
                    DeviceRoutes, StatusRoutes, MetaRoutes, RunRoutes, LogRoutes):
            self.assertTrue(issubclass(Handler, cls), cls.__name__)

    def test_compat_entry_exports(self):
        self.assertIs(webui.Handler, Handler)
        self.assertEqual(len(webui._POST_ROUTES), 17)
        self.assertTrue(callable(webui.set_server))
        self.assertTrue(callable(webui.main))

    def test_route_methods_are_split(self):
        for name in ("_serve_page", "_tplt_init", "_screen", "_daily",
                     "_health", "_ready", "_run", "_log", "_shutdown"):
            self.assertTrue(hasattr(Handler, name), name)


class _HttpTempDirIsolation:
    """W4-003: HTTP 测试统一把 config/日志重定向到临时目录，不污染真实 data/。"""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self._config_patcher = mock.patch.object(
            engine_config, "CONFIG_PATH", Path(self._td.name) / "config.json")
        self._config_patcher.start()
        self.addCleanup(self._config_patcher.stop)
        self._old_log = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        self.addCleanup(self._restore_log)
        log_service.reset_history()
        self.addCleanup(log_service.reset_history)

    def _restore_log(self):
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old_log


class HttpHealthContractTests(_HttpTempDirIsolation, unittest.TestCase):
    """Stage 4：/api/health、/api/ready 的字段与“不创建引擎”约束。"""

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join(timeout=3)

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(self.base + path, timeout=3) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _post_status(self, path: str, obj: dict):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def _post(self, path: str, obj: dict) -> dict:
        status, body = self._post_status(path, obj)
        self.assertEqual(status, 200, body)
        return body

    def test_plant_presets_endpoint(self):
        data = self._get("/api/plant_presets")
        flowers = data.get("flowers")
        self.assertTrue(flowers)
        seeds = {c["seed"] for f in flowers for c in f["colors"]}
        self.assertEqual(seeds, {"白色桃花", "粉色桃花", "绿色桃花", "白色铃兰"})
        rare = {c["seed"] for f in flowers for c in f["colors"] if c.get("rare")}
        self.assertEqual(rare, {"绿色桃花"})

    def test_run_buy_seed_validation(self):
        """小工具购买种子：参数校验先于运行，非法请求不启动流程。"""
        cases = [
            {"seed": "蓝色桃花", "count": 1, "times": 1},       # 不在种子库
            {"seed": "绿色桃花", "count": 1, "times": 1},       # 稀有不可购买
            {"seed": "白色桃花", "count": 0, "times": 1},       # 数量越界
            {"seed": "白色桃花", "count": 1, "times": 100},     # 次数越界
            {"seed": "白色桃花", "count": "1", "times": 1},     # 字符串拒绝
            {"seed": "白色桃花", "count": 1, "times": 1, "mode": "bad"},  # mode 非法
        ]
        for body in cases:
            status, data = self._post_status("/api/run_buy_seed", body)
            self.assertEqual(status, 400, (body, data))
            self.assertIn("error", data)

    def test_daily_exposes_plant_control_types(self):
        data = self._get("/api/daily")
        plant = next(m for m in data["modules"] if m["id"] == "plant")
        by_key = {s["key"]: s for s in plant["settings"]}
        self.assertEqual(by_key["plant_seed_mode"]["type"], "enum")
        self.assertEqual(by_key["plant_count_mode"]["type"], "enum")
        self.assertEqual(by_key["plant_count"]["type"], "int")
        self.assertEqual(by_key["plant_count"]["min"], 1)
        self.assertEqual(by_key["plant_count"]["max"], 360)
        self.assertIn("plant_rare_confirm", data)
        self.assertIn("plant_seed_rare", data)

    def test_preflight_contract(self):
        data = self._post("/api/preflight", {"modules": ["startup", "plant"]})
        self.assertTrue(data["enabled"])
        self.assertTrue(data["disabled"])
        text = data["text"]
        self.assertIn("本次运行时开启了以下功能：", text)
        self.assertIn("本次运行时关闭了以下功能：", text)
        self.assertIn("种植任务", text)
        self.assertNotIn("--", text)

    def test_preflight_rejects_unknown_module(self):
        status, body = self._post_status("/api/preflight", {"modules": ["nope"]})
        self.assertEqual(status, 400)
        self.assertIn("未知模块", body.get("error", ""))

    def test_harvest_allowed_config_validation(self):
        # W4-003: 不写入真实 data/config.json / 真实运行日志 —— 引擎先按真实配置装载,
        # 然后把落盘路径临时重定向到 tempdir。
        import ocr_engine.engine._config as engine_config
        from app import log_service
        engine_service.get_engine()
        old_cfg = engine_config.CONFIG_PATH
        old_log = log_service.LOG_FILE
        with tempfile.TemporaryDirectory() as td:
            engine_config.CONFIG_PATH = Path(td) / "config.json"
            log_service.LOG_FILE = Path(td) / "runtime.txt"
            try:
                status, body = self._post_status("/api/set_config",
                                                 {"plant_harvest_allowed": ["绿色桃花"]})
                self.assertEqual(status, 400)
                self.assertIn("稀有种子", body.get("error", ""))
                status, body = self._post_status("/api/set_config",
                                                 {"plant_harvest_allowed": ["蓝色桃花"]})
                self.assertEqual(status, 400)
                status, body = self._post_status("/api/set_config",
                                                 {"plant_harvest_allowed": ["白色桃花"]})
                self.assertEqual(status, 200)
                self.assertTrue(body.get("ok"))
                # 恢复默认，避免影响同进程其它用例
                self._post("/api/set_config",
                           {"plant_harvest_allowed": ["白色桃花", "粉色桃花"]})
            finally:
                engine_config.CONFIG_PATH = old_cfg
                log_service.LOG_FILE = old_log

    def test_bool_config_rejects_string(self):
        status, body = self._post_status("/api/set_config", {"claim_online": "false"})
        self.assertEqual(status, 400)
        self.assertIn("布尔", body.get("error", ""))

    def test_invalid_log_cursor_returns_400(self):
        req = urllib.request.Request(self.base + "/api/log?after=abc")
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                status, body = resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            status, body = e.code, json.loads(e.read().decode("utf-8"))
        self.assertEqual(status, 400)
        self.assertIn("after", body.get("error", ""))

    def test_non_loopback_host_rejected(self):
        req = urllib.request.Request(self.base + "/api/health", headers={"Host": "evil.example"})
        try:
            with urllib.request.urlopen(req, timeout=3) as resp:
                status = resp.status
        except urllib.error.HTTPError as e:
            status = e.code
        self.assertEqual(status, 403)

    def test_log_clear_also_clears_failures(self):
        """W5-004: 失败清单属于日志/可观测性的一部分，清日志时一并清空。"""
        from app import log_service
        from ocr_engine._failures import get_failures, report_failure
        old_log = log_service.LOG_FILE
        old_http = log_service.HTTP_LOG_FILE
        old_cache = failcache_service.FAIL_CACHE_DIR
        old_arch = failcache_service.FAIL_ARCHIVE_DIR
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            log_service.LOG_FILE = root / "runtime.txt"
            log_service.HTTP_LOG_FILE = root / "http.txt"
            failcache_service.FAIL_CACHE_DIR = root / "fail_cache"
            failcache_service.FAIL_ARCHIVE_DIR = root / "fail_archives"
            try:
                report_failure("review_test", "x")
                self._post("/api/log_clear", {})
                items, _ = get_failures(0)
                self.assertEqual(items, [])
            finally:
                log_service.LOG_FILE = old_log
                log_service.HTTP_LOG_FILE = old_http
                failcache_service.FAIL_CACHE_DIR = old_cache
                failcache_service.FAIL_ARCHIVE_DIR = old_arch
                failcache_service.invalidate_stat()

    def test_health_contract_without_creating_engine(self):
        before = engine_service.peek_engine()
        data = self._get("/api/health")
        self.assertEqual(data["service"], "faa")
        self.assertTrue(data["ok"])
        self.assertEqual(data["port"], self.srv.server_address[1])
        self.assertIn("running", data)
        self.assertIn("uptime_s", data)
        self.assertIs(engine_service.peek_engine(), before)   # 探针绝不创建引擎

    def test_ready_contract(self):
        data = self._get("/api/ready")
        self.assertTrue(data["ready"])
        self.assertIn("connected", data)
        self.assertIn("engine_loaded", data)

    def test_fail_cache_info_does_not_mutate_stat_cache(self):
        """2026-11-18 WPF API 自测暴露: router 原地排序 files 把 stat 缓存变成 list,
        紧随的 /api/status 子集比对 set<=set 抛 TypeError -> /api/tplt_init 500。"""
        old_dir = failcache_service.FAIL_CACHE_DIR
        try:
            with tempfile.TemporaryDirectory() as td:
                failcache_service.FAIL_CACHE_DIR = Path(td)
                sess = failcache_service.FAIL_CACHE_DIR / "s1"
                sess.mkdir()
                (sess / "fail_20261118_001_x.jpg").write_bytes(b"x")
                failcache_service.invalidate_stat()
                failcache_service.stat(force=True)

                data = self._get("/api/fail_cache_info")
                self.assertIsInstance(data["files"], list)
                self.assertIsInstance(failcache_service.stat()["files"], set)
        finally:
            failcache_service.FAIL_CACHE_DIR = old_dir
            failcache_service.invalidate_stat()


class HttpOriginWhitelistTests(_HttpTempDirIsolation, unittest.TestCase):
    """1.0 #19: POST 的 Origin 白名单（本机 UI 正常，外部来源 403）。"""

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join(timeout=3)

    def _post(self, path: str, payload: dict, origin: str | None = None):
        headers = {"Content-Type": "application/json"}
        if origin is not None:
            headers["Origin"] = origin
        req = urllib.request.Request(self.base + path, data=json.dumps(payload).encode("utf-8"),
                                     method="POST", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_no_origin_allowed(self):
        code, _ = self._post("/api/set_config", {})
        self.assertEqual(code, 200)

    def test_local_origins_allowed(self):
        for origin in (f"http://127.0.0.1:{self.port}", f"http://localhost:{self.port}",
                       f"http://[::1]:{self.port}"):
            code, _ = self._post("/api/set_config", {}, origin)
            self.assertEqual(code, 200, origin)

    @mock.patch.object(run_service, "running", return_value=True)
    def test_connect_rejected_while_running(self, _running):
        """W2-003: 运行中重连会覆盖控制器，路由层必须 409。"""
        status, body = self._post("/api/connect", {})
        self.assertEqual(status, 409)
        self.assertIn("运行中", body.get("error", ""))

    def test_external_origins_rejected(self):
        for origin in ("http://evil.example", "https://127.0.0.1:8765",
                       "http://192.168.1.10:8765", "null"):
            code, body = self._post("/api/shutdown", {}, origin)
            self.assertEqual(code, 403, origin)
            self.assertEqual(body.get("error"), "origin not allowed")


class HttpP3BoundaryTests(unittest.TestCase):
    """P3 输入边界：畸形 JSON 400 / 显式错误 Content-Type 415（两个缺口修复）+
    缺省 Content-Type / 空 body 兼容现状 + set_config 校验 400 家族
    （类型 / 未知种子名 / 越界值 / 未知请求键现状）。

    413/403/405/502/503 现状用例已在 P1 落于 tests/test_api_contract_golden.py
    （GoldenCrossCuttingTests:887-951、GoldenDeviceTests:565-639），本类不重复。
    """

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join(timeout=3)

    def setUp(self):
        # 落盘重定向（test_harvest_allowed_config_validation 同手法）：不写真实
        # data/config.json 与 data/webui_*_log.txt
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        patcher = mock.patch.object(engine_config, "CONFIG_PATH",
                                    Path(self._td.name) / "config.json")
        patcher.start()
        self.addCleanup(patcher.stop)
        self._old_log = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        self.addCleanup(self._restore_log)
        log_service.reset_history()
        self.addCleanup(log_service.reset_history)

    def _restore_log(self):
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old_log

    def _raw_post(self, path: str, body: bytes | None = None,
                  content_type: str | None = None) -> tuple[int, dict]:
        """http.client 裸请求：可控 Content-Type（urllib 会在有 data 时自动补
        application/x-www-form-urlencoded，无法表达「缺省 Content-Type」形态）。"""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            headers = {"Content-Type": content_type} if content_type else {}
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:  # noqa: BLE001 —— 非 JSON 响应时保底给出原文
                payload = {"_raw": raw.decode("utf-8", "replace")}
            return resp.status, payload
        finally:
            conn.close()

    # ---- 缺口 1：非空 body 解析失败 → 400（修复前吞成 {} 回 200） ----

    def test_malformed_json_body_returns_400(self):
        status, body = self._raw_post("/api/set_config", b'{"plant_flower": true,,}')
        self.assertEqual(status, 400, body)
        self.assertIn("error", body)
        self.assertIn("JSON", body["error"])
        status, body = self._raw_post("/api/set_mode", b'{"mode": ')
        self.assertEqual(status, 400, body)
        self.assertIn("error", body)

    def test_top_level_non_object_returns_400(self):
        """W2-001: 合法 JSON 但顶层不是对象时，端点不能再 .get 出 500。"""
        for raw in (b"[]", b'"x"', b"123"):
            status, body = self._raw_post("/api/set_config", raw, "application/json")
            self.assertEqual(status, 400, body)
            self.assertIn("JSON 对象", body.get("error", ""))

    def test_non_utf8_body_returns_400(self):
        status, body = self._raw_post("/api/set_config", b"\xff\xfe\x00bad-bytes")
        self.assertEqual(status, 400, body)
        self.assertIn("error", body)

    # ---- 缺口 2：显式错误 Content-Type → 415（修复前无校验回 200） ----

    def test_wrong_content_type_returns_415(self):
        for ct in ("text/plain", "multipart/form-data",
                   "application/x-www-form-urlencoded"):
            status, body = self._raw_post("/api/set_mode", b'{"mode": "use"}', ct)
            self.assertEqual(status, 415, ct)
            self.assertEqual(body, {"error": "unsupported media type"}, ct)

    # ---- 兼容现状：缺省 Content-Type / 空 body / JSON 带参形式不打成 415 ----

    def test_empty_body_without_content_type_still_ok(self):
        status, body = self._raw_post("/api/set_mode")
        self.assertEqual(status, 200, body)
        self.assertTrue(body.get("ok"))

    def test_missing_content_type_still_ok(self):
        """缺省（无 Content-Type 头）保持兼容 —— WPF FaaProxy/curl 等原生客户端形态。"""
        status, body = self._raw_post("/api/set_mode", b'{"mode": "test"}')
        self.assertEqual(status, 200, body)
        self.assertTrue(body.get("ok"))

    def test_json_content_type_with_params_ok(self):
        """application/json 带参（WPF StringContent 实发形态）与大小写变体放行。"""
        for ct in ("application/json", "application/json; charset=utf-8",
                   "APPLICATION/JSON"):
            status, body = self._raw_post("/api/set_mode", b'{"mode": "use"}', ct)
            self.assertEqual(status, 200, (ct, body))
            self.assertTrue(body.get("ok"))

    def test_405_precedes_415(self):
        """路由判定（405）先于载荷类型判定：POST 到 GET-only 端点仍回 405。"""
        status, body = self._raw_post("/api/status", b"{}", "text/plain")
        self.assertEqual(status, 405)
        self.assertEqual(body, {"error": "method not allowed"})

    # ---- set_config 校验 400 家族（现状回归：类型/未知种子名/越界值/未知请求键） ----

    def test_plant_count_out_of_range_400(self):
        for bad in (0, 361, -5, "abc"):
            data = json.dumps({"plant_count": bad}, ensure_ascii=False).encode("utf-8")
            status, body = self._raw_post("/api/set_config", data, "application/json")
            self.assertEqual(status, 400, (bad, body))
            self.assertIn("种植数量", body.get("error", ""), bad)

    def test_plant_harvest_allowed_non_list_400(self):
        status, body = self._raw_post(
            "/api/set_config", '{"plant_harvest_allowed": "白色桃花"}'.encode("utf-8"),
            "application/json")
        self.assertEqual(status, 400, body)
        self.assertIn("字符串数组", body.get("error", ""))

    def test_unknown_seed_name_400(self):
        status, body = self._raw_post(
            "/api/set_config", '{"plant_flower_type": "p3不存在花xyz"}'.encode("utf-8"),
            "application/json")
        self.assertEqual(status, 400, body)
        self.assertIn("不在种子库", body.get("error", ""))

    def test_unknown_request_key_ignored_200(self):
        """现状钉子（偏差登记见 REPORT）：白名单外请求键静默忽略回 200，不落配置 ——
        router.py 只遍历 _CONFIG_KEYS（transport/http/router.py:59-61），
        P1 golden test_set_config_unknown_key_ignored 同口径；任务卡所写
        「未知键 400」与现状不符，本批按「没有的能力不硬造」钉现状不改行为。"""
        status, body = self._raw_post("/api/set_config",
                                      b'{"p3_unknown_key_xyz": 1}', "application/json")
        self.assertEqual(status, 200, body)
        self.assertTrue(body.get("ok"))
        eng = engine_service.get_engine()
        self.assertNotIn("p3_unknown_key_xyz", eng.config)


if __name__ == "__main__":
    unittest.main()
