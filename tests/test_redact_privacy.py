# -*- coding: utf-8 -*-
"""P4 隐私脱敏回归（全部合成 fixture，无真实路径/账号/Key）。

任务卡 P4：确保日志、诊断包、错误信息不泄露本机路径、账号、Key。
覆盖:
  - redact_text 形态矩阵：Windows 绝对路径（E:\\Fake\\path 形态）/ 用户名目录 /
    账号掩码（含非纯数字形态）/ JSON 引号键（双引号 JSON + 单引号 dict repr）/
    Authorization: Bearer / 既有 key=value、token: 引号值 / ADB 路径（回归保护）;
  - redact_config 敏感键（target_tail + 密钥形键名）;
  - 日志导出路径（append → snapshot，与 /api/log_download 同源）;
  - persist_http 访问日志（修复前绕过 redact_text —— 先失败测试再最小修复）;
  - 诊断包 manifest / flows/summary.json error / 日志尾 / config.json;
  - HTTP 500 错误响应 str(e) 路径脱敏（base.py 兜底 + template 标注落盘）。
"""
from __future__ import annotations

import http.client
import json
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from diagnostics import bundle
from diagnostics.redact import redact_config, redact_text
from app import log_service
from transport.http.handler import Handler

# 全部为合成样本：假盘符/假用户名/假密钥，与真实环境无关
FAKE_SECRET = "sk-live-abc123"
FAKE_PATH = r"E:\Fake\path"
FAKE_USER = r"C:\Users\fakeuser"
FAKE_ACCOUNT = "abc****de"


class RedactSyntheticFixtureTests(unittest.TestCase):
    """redact_text / redact_config 的合成敏感形态矩阵。"""

    def test_windows_abs_path_backslash(self):
        out = redact_text(r"模板在 E:\Fake\path\sub 下")
        self.assertNotIn(r"E:\Fake\path", out)
        self.assertIn("<PATH>", out)
        self.assertEqual(redact_text(FAKE_PATH), "<PATH>")

    def test_windows_abs_path_forwardslash(self):
        out = redact_text("模板在 E:/Fake/path/sub 下")
        self.assertNotIn("E:/Fake/path", out)
        self.assertEqual(redact_text("E:/Fake/path/sub"), "<PATH>")

    def test_users_dir_backslash_and_fwd(self):
        out = redact_text(r"日志 C:\Users\fakeuser\FAA\data\log.txt")
        self.assertNotIn("fakeuser", out)
        self.assertIn(r"%USERPROFILE%\FAA\data\log.txt", out)
        out2 = redact_text("日志 C:/Users/fakeuser/FAA/data/log.txt")
        self.assertNotIn("fakeuser", out2)
        self.assertIn("%USERPROFILE%/FAA/data/log.txt", out2)

    def test_account_mask_digits_regression(self):
        self.assertEqual(redact_text("账号 123****45"), "账号 ***")

    def test_account_mask_non_digit_forms(self):
        """账号掩码含非纯数字形态（schema target_tail meta 即 abc****de 形态）。"""
        self.assertEqual(redact_text("账号 abc****de"), "账号 ***")
        self.assertEqual(redact_text("账号 ab12****9z"), "账号 ***")

    def test_account_tail_forms(self):
        """W5-001: 纯数字尾号在日志/失败详情里也必须掩码。"""
        for s in ("tail=61", "尾部=61", "账号尾61", "tail: 61"):
            out = redact_text(s)
            self.assertNotIn("61", out)
            self.assertIn("***", out)

    def test_json_double_quoted_key(self):
        """任务书注明修复前未脱敏：{"api_key": "..."}。"""
        out = redact_text('{"api_key": "sk-live-abc123", "name": "x"}')
        self.assertEqual(out, '{"api_key": "***", "name": "x"}')
        self.assertEqual(redact_text('{"password": "p@ss w0rd!"}'), '{"password": "***"}')
        # 无空格 JSON 同样命中（输出统一为 ": " 形态）
        self.assertEqual(redact_text('{"token":"tok-1"}'), '{"token": "***"}')
        self.assertEqual(redact_text('{"authorization": "Bearer abc"}'),
                         '{"authorization": "***"}')

    def test_json_single_quoted_dict_repr(self):
        """Python dict repr（print(dict)）形态：{'api_key': '...'}。"""
        self.assertEqual(redact_text("{'api_key': 'sk-live-abc123'}"),
                         "{'api_key': '***'}")
        self.assertEqual(redact_text("{'token': 't 1', 'n': 'x'}"),
                         "{'token': '***', 'n': 'x'}")

    def test_authorization_bearer(self):
        """任务书注明修复前未脱敏：Authorization: Bearer ...。"""
        out = redact_text("Authorization: Bearer sk-abc123XYZ")
        self.assertNotIn("sk-abc123XYZ", out)
        self.assertNotIn("Bearer", out)
        self.assertIn("Authorization", out)
        self.assertIn("***", out)
        self.assertEqual(out, "Authorization=***")

    def test_existing_kv_forms_regression(self):
        """既有形态回归保护（防修复时丢能力）：key=value / token: / 引号值。"""
        self.assertEqual(redact_text("api_key=abc123"), "api_key=***")
        self.assertEqual(redact_text("token: abc123"), "token=***")
        self.assertEqual(redact_text("password=xyz"), "password=***")
        self.assertEqual(redact_text("passwd: xyz"), "passwd=***")
        self.assertEqual(redact_text("secret=zzz"), "secret=***")
        # 引号值（修复前 [^\s,\"']+ 吃不到引号，原样泄露 → 现纳入）
        self.assertEqual(redact_text('api_key: "abc123"'), "api_key=***")
        self.assertEqual(redact_text("token='t-1'"), "token=***")
        # 普通 JSON 串值不受影响
        self.assertEqual(redact_text('{"name": "x"}'), '{"name": "x"}')

    def test_adb_path_regression(self):
        adb = r"D:\Program Files\Netease\MuMu\nx_main\adb.exe"
        out = redact_text("adb " + adb, adb_path=adb)
        self.assertNotIn("Netease", out)
        self.assertIn("<ADB_PATH>", out)

    def test_config_sensitive_keys(self):
        """配置敏感键：schema 无独立敏感键清单，按 redact 同族键名掩码导出值。"""
        cfg = {"api_key": "sk-live-abc123", "token": "t-xyz", "password": "p@ss",
               "authorization": "Bearer abc", "target_tail": "61",
               "note": r"C:\Users\fakeuser\FAA", "ocr_threads": 2,
               "_comment": "x"}
        out = redact_config(cfg)
        for k in ("api_key", "token", "password", "authorization", "target_tail"):
            self.assertEqual(out[k], "***", k)
        self.assertNotIn("fakeuser", out["note"])
        self.assertEqual(out["ocr_threads"], 2)
        self.assertNotIn("_comment", out)
        # 普通键不误伤
        self.assertEqual(redact_config({"plant_flower_type": "白色桃花"})["plant_flower_type"],
                         "白色桃花")
        # 复合前缀键不属于本清单（现状：不过度匹配）
        self.assertEqual(redact_config({"my_api_key": "v"})["my_api_key"], "v")


class RuntimeLogRedactionTests(unittest.TestCase):
    """日志导出路径：append 脱敏后进内存缓冲与落盘（/api/log 与
    /api/log_download 都从同一缓冲读取，导出即继承）。"""

    def test_append_redacts_new_forms_in_memory_and_file(self):
        with tempfile.TemporaryDirectory() as d:
            old = log_service.LOG_FILE
            log_service.LOG_FILE = Path(d) / "runtime.txt"
            try:
                log_service.append('{"api_key": "sk-live-abc123"} 模板 E:\\Fake\\path '
                                   "账号 abc****de\n")
                text = "".join(log_service.snapshot())
                file_text = log_service.LOG_FILE.read_text(encoding="utf-8")
            finally:
                log_service.LOG_FILE = old
        for secret in ("sk-live-abc123", r"E:\Fake\path", "abc****de"):
            self.assertNotIn(secret, text, secret)
            self.assertNotIn(secret, file_text, secret)
        self.assertIn('{"api_key": "***"}', text)
        self.assertIn("<PATH>", text)
        self.assertIn("***", text)


class PersistHttpRedactionTests(unittest.TestCase):
    """HTTP 访问日志落盘（base.py log_message → persist_http）不得绕过 redact_text。"""

    def test_persist_http_redacts_sensitive_line(self):
        with tempfile.TemporaryDirectory() as d:
            old = log_service.HTTP_LOG_FILE
            log_service.HTTP_LOG_FILE = Path(d) / "http.txt"
            try:
                log_service.persist_http(
                    '127.0.0.1 - - [22/Nov/2026] "GET /api/status?api_key=abc123 '
                    'HTTP/1.1" 200 -\n')
                text = log_service.HTTP_LOG_FILE.read_text(encoding="utf-8")
            finally:
                log_service.HTTP_LOG_FILE = old
        self.assertNotIn("abc123", text)
        self.assertIn("api_key=***", text)

    def test_persist_http_plain_line_intact(self):
        with tempfile.TemporaryDirectory() as d:
            old = log_service.HTTP_LOG_FILE
            log_service.HTTP_LOG_FILE = Path(d) / "http.txt"
            try:
                line = '127.0.0.1 - - [22/Nov/2026] "GET /api/health HTTP/1.1" 200 -\n'
                log_service.persist_http(line)
                text = log_service.HTTP_LOG_FILE.read_text(encoding="utf-8")
            finally:
                log_service.HTTP_LOG_FILE = old
        self.assertEqual(text, line)


class _ServerFixture(unittest.TestCase):
    """临时 server（127.0.0.1:0 系统分配端口）+ 落盘重定向，范式同
    test_http_handler.HttpP3BoundaryTests（不写真实 data/ 文件）。"""

    @staticmethod
    def _unescape_repr(text: str) -> str:
        """str(OSError) 内嵌 repr(filename)：路径以双反斜杠形态出现，
        断言前先归一化，避免「转义形态漏网」的假阴性。"""
        return text.replace("\\\\", "\\")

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
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self._old_log = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        self.addCleanup(self._restore_log)
        log_service.reset_history()
        self.addCleanup(log_service.reset_history)

    def _restore_log(self):
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old_log


class HttpAccessLogRedactionTests(_ServerFixture):
    """HTTP 层证明：访问行里的查询串密钥必须被脱敏后落盘。"""

    def test_access_log_query_secret_redacted(self):
        # /api/health 只读且不建引擎；路径不以 /api/log 开头 → log_message 落访问日志
        with urllib.request.urlopen(self.base + "/api/health?api_key=abc123&token=abc123",
                                    timeout=5) as resp:
            self.assertEqual(resp.status, 200)
        text = log_service.HTTP_LOG_FILE.read_text(encoding="utf-8")
        self.assertNotIn("abc123", text)
        self.assertIn("api_key=***", text)
        # 查询串链式取值（裸值类吃到 & 为止）：token 一起被首个 api_key 掩没 —— 保守更严
        self.assertNotIn("token=abc123", text)
        self.assertIn("GET /api/health?", text)


class HttpErrorRedactionTests(_ServerFixture):
    """错误响应脱敏：兜底 500（base.py）与标注落盘 500（template.py）不得带机器路径。"""

    def test_get_500_error_path_redacted(self):
        """兜底 500：单反斜杠合成消息 + 真实 OSError 的 repr 双反斜杠消息都不得带路径。"""
        msgs = [OSError("[Errno 2] No such file or directory: "
                        r"'E:\Fake\secret\flows\x.json'"),
                OSError("[Errno 2] No such file or directory: "
                        r"'E:\\Fake\\secret\\flows\\x.json'")]
        with mock.patch("transport.http.router.load_flows", side_effect=msgs):
            bodies = []
            for _ in msgs:
                try:
                    urllib.request.urlopen(self.base + "/api/flows", timeout=5)
                    bodies.append({})
                except urllib.error.HTTPError as e:
                    self.assertEqual(e.code, 500)
                    bodies.append(json.loads(e.read().decode("utf-8")))
        for body in bodies:
            self.assertIn("error", body)
            self.assertNotIn(r"E:\Fake\secret",
                             self._unescape_repr(body["error"]))
            self.assertIn("[Errno 2]", body["error"])   # 排障信息保留，只去路径

    def test_post_500_error_path_redacted(self):
        with mock.patch("transport.http.router._set_mode",
                        side_effect=RuntimeError(r"boom at E:\Fake\secret\conf.json")):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            try:
                conn.request("POST", "/api/set_mode", body=b'{"mode": "use"}',
                             headers={"Content-Type": "application/json"})
                resp = conn.getresponse()
                self.assertEqual(resp.status, 500)
                body = json.loads(resp.read().decode("utf-8"))
            finally:
                conn.close()
        self.assertNotIn(r"E:\Fake\secret", body["error"])
        self.assertIn("boom at", body["error"])

    def test_template_submit_500_error_path_redacted(self):
        """标注落盘失败（本地确定性触发：目标路径本身是已存在目录，
        open('a') 必抛 PermissionError 且消息内嵌 repr(绝对路径)）。"""
        import transport.http.template as template_mod
        blocker = Path(self._td.name) / "annot_block_dir"
        blocker.mkdir()
        with mock.patch.object(template_mod, "_ANNOT_FILE", blocker):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            try:
                body_obj = {"w": 100, "h": 100, "rects": [], "points": [],
                            "strokes": [], "contours": [], "annotations": []}
                conn.request("POST", "/api/tplt_submit",
                             body=json.dumps(body_obj).encode("utf-8"),
                             headers={"Content-Type": "application/json"})
                resp = conn.getresponse()
                self.assertEqual(resp.status, 500)
                body = json.loads(resp.read().decode("utf-8"))
            finally:
                conn.close()
        self.assertIn("记录标注失败", body["error"])
        # 用户目录段（含本机用户名）被替换；路径尾段保留属 redact 既有口径
        self.assertNotIn(str(blocker), self._unescape_repr(body["error"]))
        self.assertNotIn("\\Users\\", self._unescape_repr(body["error"]))
        self.assertIn("%USERPROFILE%", body["error"])


class DiagBundlePrivacyTests(unittest.TestCase):
    """诊断包：manifest / flows error / 日志尾 / config.json 的脱敏边界。"""

    def _export(self, root: Path, out: Path) -> zipfile.ZipFile:
        with mock.patch.object(bundle, "ROOT", root):
            path = bundle.export_bundle(out)
        return zipfile.ZipFile(path)

    def _make_root(self, td: str) -> Path:
        root = Path(td) / "prog"
        (root / "flows").mkdir(parents=True)
        (root / "data").mkdir()
        (root / "flows" / "flow_a.json").write_text("{}", encoding="utf-8")
        # 无 daily.json → flows/summary.json 带 error 字段（真实缺口现场）
        return root

    def test_manifest_no_machine_traces(self):
        """manifest 为固定字段，回归钉住：不含盘符路径/用户名目录/账号掩码/密钥词。"""
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            with self._export(root, Path(td) / "diag") as z:
                manifest = z.read("manifest.json").decode("utf-8")
        self.assertIsNone(re.search(r"[A-Za-z]:[\\/]", manifest), manifest)
        self.assertNotIn("Users\\", manifest)
        self.assertIsNone(re.search(r"\d{2,4}\*{3,5}\d{1,3}", manifest), manifest)
        for word in ("api_key", "Bearer", "password"):
            self.assertNotIn(word, manifest)

    def test_flows_error_no_absolute_path(self):
        """flows/summary.json 的 error 字段不得携带绝对路径。
        FileNotFoundError 的消息内嵌 repr(绝对路径)（双反斜杠形态），
        断言先归一化再比对 —— 修复前整条带用户目录泄露。"""
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            with self._export(root, Path(td) / "diag") as z:
                flows = json.loads(z.read("flows/summary.json").decode("utf-8"))
        self.assertIn("error", flows)
        normalized = flows["error"].replace("\\\\", "\\")
        self.assertNotIn(str(root), normalized)
        self.assertNotIn("\\Users\\", normalized)
        self.assertIn("daily.json", normalized)   # 排障信息保留
        self.assertEqual(flows["files"], ["flow_a.json"])

    def test_log_tails_and_config_redacted(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._make_root(td)
            (root / "data" / "webui_runtime_log.txt").write_text(
                '{"api_key": "sk-live-abc123"} 模板 E:\\Fake\\path\n'
                "账号 abc****de 日志 C:\\Users\\fakeuser\\FAA\\log.txt\n",
                encoding="utf-8")
            (root / "data" / "webui_http_log.txt").write_text(
                '127.0.0.1 - - [x] "GET /api/status?api_key=abc123 HTTP/1.1" 200 -\n',
                encoding="utf-8")
            (root / "data" / "config.json").write_text(
                json.dumps({"api_key": "sk-live-abc123", "target_tail": "61",
                            "note": r"C:\Users\fakeuser\FAA"}, ensure_ascii=False),
                encoding="utf-8")
            with self._export(root, Path(td) / "diag") as z:
                runtime = z.read("logs/runtime_tail.txt").decode("utf-8")
                http_tail = z.read("logs/http_tail.txt").decode("utf-8")
                cfg = json.loads(z.read("config.json").decode("utf-8"))
        for secret in ("sk-live-abc123", r"E:\Fake\path", "abc****de", "fakeuser",
                       "abc123"):
            self.assertNotIn(secret, runtime, secret)
            self.assertNotIn(secret, http_tail, secret)
        self.assertIn('{"api_key": "***"}', runtime)
        self.assertIn("<PATH>", runtime)
        self.assertEqual(cfg["api_key"], "***")
        self.assertEqual(cfg["target_tail"], "***")


if __name__ == "__main__":
    unittest.main()
