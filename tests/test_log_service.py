# -*- coding: utf-8 -*-
"""日志服务基线：增量游标、SSE 原子增量、缓冲重置。

P2 扩展（日志切片与 SSE 语义硬化批次）：
- 游标边界：0 / 末尾 / 越界 / 负数 / 清空后（服务层 + /api/log 路由层）；
- 相邻两次拉取无重复无丢失（切片拼接 == 写入序列）；
- 环形缓冲丢头部后从现存最早续读（get_since / read_increment 双路径）；
- 多订阅者并发读（各自游标、互不干扰、无重复无丢失）；
- 慢消费者不阻塞写入（写入在消费者停摆/慢轮询时照常完成）；
- 断线重连：after 从上次 next 续读；SSE 新连接游标 0 回放会话缓冲；
- 100MB 落盘上限路径（注入小阈值）：停盘不删已写、内存/下载/SSE 继续、
  提示一次、reset_history 解除保护。
路由层用临时 ThreadingHTTPServer（127.0.0.1:0，系统分配端口，绝不绑定生产 8765）；
/api/log_clear 会连带 _fail_cache_clean("all")，failcache 目录一并重定向到临时目录。
"""
from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from app import failcache_service, log_service
from transport.http.handler import Handler

# 回环请求绕过系统代理（与 tests/test_api_contract_golden.py 同口径）
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def bounded_wait(predicate, timeout_s: float = 5.0, interval: float = 0.01) -> bool:
    """小步轮询等待条件成立（确定性纪律：不裸 sleep 等状态）。"""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


class LogServiceTests(unittest.TestCase):
    def setUp(self):
        # 隔离: 不碰真实 data/webui_runtime_log.txt
        self._td = tempfile.TemporaryDirectory()
        self._old = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        log_service.reset_history()

    def tearDown(self):
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old
        self._td.cleanup()

    def test_append_and_get_since(self):
        log_service.append("甲")
        log_service.append("乙")
        nxt, lines = log_service.get_since(0)
        self.assertEqual(nxt, 2)
        self.assertEqual(lines, ["甲", "乙"])
        nxt2, lines2 = log_service.get_since(1)
        self.assertEqual(nxt2, 2)
        self.assertEqual(lines2, ["乙"])

    def test_read_increment(self):
        log_service.append("甲")
        nxt, lines, last = log_service.read_increment("", 0)
        self.assertEqual((nxt, lines, last), (1, ["甲"], "甲"))
        log_service.append("乙")
        nxt2, lines2, last2 = log_service.read_increment(last, nxt)
        self.assertEqual((nxt2, lines2, last2), (2, ["乙"], "乙"))

    def test_read_increment_resets_on_replaced_buffer(self):
        log_service.append("甲")
        log_service.read_increment("", 0)
        log_service.reset_history()
        log_service.append("新")
        nxt, lines, last = log_service.read_increment("旧末片", 1)
        self.assertEqual((nxt, lines, last), (1, ["新"], "新"))

    def test_read_increment_uses_global_cursor_after_overflow(self):
        """W5-001: LOG_BASE>0 后游标是全局序号，不能拿 len(LOGS) 比较。"""
        old_max = log_service.LOG_MAX_LINES
        log_service.LOG_MAX_LINES = 3
        try:
            for s in ("a", "b", "c", "d", "e"):
                log_service.append(s)
            nxt, lines, last = log_service.read_increment("", 0)
            self.assertEqual((nxt, lines, last), (5, ["c", "d", "e"], "e"))
            # 已消费到末尾: 不得重放全量
            self.assertEqual(log_service.read_increment(last, nxt), (5, [], "e"))
        finally:
            log_service.LOG_MAX_LINES = old_max

    def test_runtime_log_stops_at_size_cap(self):
        """W5-004: 单会话日志到 100MB 上限后停止写盘, 不删除已有内容。"""
        old_cap = log_service.LOG_FILE_MAX_BYTES
        log_service.LOG_FILE_MAX_BYTES = 10
        try:
            log_service.append("12345678")
            log_service.append("abcdef")   # 8+6 > 10, 应停止
            self.assertEqual(log_service.LOG_FILE.read_text(encoding="utf-8"), "12345678")
            self.assertTrue(log_service._persist_capped)
        finally:
            log_service.LOG_FILE_MAX_BYTES = old_cap

    def test_http_log_stops_at_size_cap(self):
        old_cap = log_service.HTTP_LOG_MAX_BYTES
        log_service.HTTP_LOG_MAX_BYTES = 5
        try:
            log_service.persist_http("1234")
            log_service.persist_http("5678")
            self.assertEqual(log_service.HTTP_LOG_FILE.read_text(encoding="utf-8"), "1234")
            self.assertTrue(log_service._http_log_capped)
        finally:
            log_service.HTTP_LOG_MAX_BYTES = old_cap

    def test_failure_buffer_syncs_with_log_buffer(self):
        from core.limits import SESSION_BUFFER_MAX
        from ocr_engine import _failures
        self.assertEqual(log_service.LOG_MAX_LINES, SESSION_BUFFER_MAX)
        self.assertEqual(_failures._FAILURES.maxlen, SESSION_BUFFER_MAX)


class LogCursorBoundaryTests(unittest.TestCase):
    """P2: after 游标边界（服务层）：0 / 末尾 / 越界 / 负数 / 清空后。
    路由层等价用例见 LogRouteCursorTests。"""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self._old = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        log_service.reset_history()

    def tearDown(self):
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old
        self._td.cleanup()

    def test_get_since_at_end_returns_empty(self):
        log_service.append("甲")
        log_service.append("乙")
        self.assertEqual(log_service.get_since(2), (2, []))     # after == next(末尾)

    def test_get_since_beyond_next_returns_empty_no_rewind(self):
        log_service.append("甲")
        log_service.append("乙")
        self.assertEqual(log_service.get_since(99), (2, []))    # 越界(大于 next) → 空

    def test_get_since_negative_after_clamps_to_zero(self):
        log_service.append("甲")
        self.assertEqual(log_service.get_since(-7), (1, ["甲"]))  # 负数按 0（契约）

    def test_get_since_after_reset_history(self):
        """log_clear/启动清空后：缓冲空、游标归 0，旧游标查询只回空不再给旧行。"""
        log_service.append("旧")
        log_service.reset_history()
        self.assertEqual(log_service.get_since(0), (0, []))
        self.assertEqual(log_service.get_since(5), (0, []))

    def test_adjacent_pulls_no_duplicate_no_loss(self):
        """相邻两次拉取拼接 == 写入序列：无重复无丢失（切片语义）。"""
        written: list[str] = []
        received: list[str] = []
        cursor = 0
        for batch in (3, 4, 2):
            for _ in range(batch):
                s = f"p{len(written):02d}"
                log_service.append(s)
                written.append(s)
            nxt, lines = log_service.get_since(cursor)
            received.extend(lines)
            cursor = nxt
        self.assertEqual(received, written)
        self.assertEqual(log_service.get_since(cursor), (len(written), []))  # 末尾

    def test_get_since_continues_from_earliest_after_head_drop(self):
        """环形缓冲丢头部：after=0 与 after=已丢弃区间都从现存最早续读。"""
        with mock.patch.object(log_service, "LOG_MAX_LINES", 4):
            for i in range(6):
                log_service.append(f"r{i}")          # base=2, LOGS=[r2..r5]
            self.assertEqual(log_service.get_since(0),
                             (6, ["r2", "r3", "r4", "r5"]))
            self.assertEqual(log_service.get_since(1),   # 落在已丢弃区间 → 钳到 base
                             (6, ["r2", "r3", "r4", "r5"]))
            log_service.append("r6")
            self.assertEqual(log_service.get_since(6), (7, ["r6"]))  # 上次 next 续读
            self.assertEqual(log_service.get_since(7), (7, []))

    def test_read_increment_midstream_continuation_across_overflow(self):
        """SSE 游标消费到中途发生环形溢出：指纹命中 → 继续增量，无重复无丢失。"""
        with mock.patch.object(log_service, "LOG_MAX_LINES", 4):
            for i in range(3):
                log_service.append(f"m{i}")
            nxt, lines, last = log_service.read_increment("", 0)
            self.assertEqual((nxt, lines, last), (3, ["m0", "m1", "m2"], "m2"))
            for i in range(3, 6):
                log_service.append(f"m{i}")          # 溢出: base=2, LOGS=[m2..m5]
            nxt2, lines2, last2 = log_service.read_increment(last, nxt)
            self.assertEqual((nxt2, lines2, last2), (6, ["m3", "m4", "m5"], "m5"))
            self.assertEqual(log_service.read_increment(last2, nxt2), (6, [], "m5"))

    def test_reconnect_from_last_next_without_dup_or_loss(self):
        """断线重连：after=上次 next 恰好只拿增量；SSE 新连接游标 0 起步回放
        会话缓冲（transport/http/log.py _stream 契约注释）。"""
        for i in range(4):
            log_service.append(f"pre{i}")
        nxt, _ = log_service.get_since(0)
        self.assertEqual(nxt, 4)
        for i in range(3):                            # “断线”期间服务端继续写
            log_service.append(f"post{i}")
        self.assertEqual(log_service.get_since(nxt),
                         (7, ["post0", "post1", "post2"]))
        self.assertEqual(log_service.get_since(7), (7, []))
        # SSE 重连形态：游标 0 → 回放会话全部现存分片
        nxt3, lines3, last3 = log_service.read_increment("", 0)
        self.assertEqual(nxt3, 7)
        self.assertEqual(lines3,
                         ["pre0", "pre1", "pre2", "pre3",
                          "post0", "post1", "post2"])
        self.assertEqual(last3, "post2")


class LogSubscriberConcurrencyTests(unittest.TestCase):
    """P2: 多订阅者并发读 / 慢消费者不阻塞写入。"""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self._old = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        log_service.reset_history()

    def tearDown(self):
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old
        self._td.cleanup()

    def test_multi_subscribers_concurrent_no_dup_no_loss(self):
        """4 个订阅者各自游标并发消费，同时有写入推进：
        每个订阅者最终拿到的序列 == 写入序列（无重复无丢失）。"""
        total = 100
        sentinel = "seg-done"
        expected = [f"seg{i:03d}" for i in range(total)] + [sentinel]
        results: dict[int, list[str]] = {}
        started = threading.Event()

        def subscriber(idx: int) -> None:
            cursor, last_chunk, got = 0, "", []
            started.wait(2.0)
            deadline = time.monotonic() + 10.0
            while True:
                if time.monotonic() > deadline:
                    return                       # 让主线程用 is_alive 断言失败
                nxt, lines, last_chunk = log_service.read_increment(last_chunk, cursor)
                cursor = nxt
                got.extend(lines)
                if got and got[-1] == sentinel:
                    results[idx] = got
                    return
                time.sleep(0.005)

        threads = [threading.Thread(target=subscriber, args=(i,), daemon=True,
                                    name=f"log-subscriber-{i}")
                   for i in range(4)]
        for t in threads:
            t.start()
        started.set()
        for i in range(total):                   # 写入与订阅者并发推进
            log_service.append(f"seg{i:03d}")
        log_service.append(sentinel)
        deadline = time.monotonic() + 10.0
        for t in threads:
            t.join(timeout=max(0.1, deadline - time.monotonic()))
        for t in threads:
            self.assertFalse(t.is_alive(), f"{t.name} 10s 内未消费到哨兵分片")
        self.assertEqual(len(results), 4)
        for idx, got in results.items():
            self.assertEqual(got, expected, f"订阅者 {idx} 的流与写入序列不一致")

    def test_slow_consumer_does_not_block_writes(self):
        """慢消费者（轮询间隔大 + 每次全量重读）不停摆写入：
        写入线程在有慢读者并发的情况下照常完成，且流无重复无丢失。"""
        total = 200
        done = threading.Event()
        stop_reader = threading.Event()

        def slow_reader() -> None:
            while not stop_reader.is_set():
                log_service.get_since(0)         # 慢客户端形态：反复全量读
                time.sleep(0.02)

        def writer() -> None:
            for i in range(total):
                log_service.append(f"slow{i:03d}")
            done.set()

        reader = threading.Thread(target=slow_reader, daemon=True, name="slow-reader")
        reader.start()
        try:
            w = threading.Thread(target=writer, daemon=True, name="slow-writer")
            w.start()
            self.assertTrue(done.wait(5.0), "存在慢读者时写入线程未在 5s 内完成")
            w.join(timeout=1.0)
        finally:
            stop_reader.set()
            reader.join(timeout=2.0)
        nxt, lines, _ = log_service.read_increment("", 0)
        self.assertEqual((nxt, lines),
                         (total, [f"slow{i:03d}" for i in range(total)]))

    def test_no_consumer_read_does_not_block_writes(self):
        """最慢消费者（长期不读）完全不影响写入吞吐；事后一次性追平。"""
        total = 150
        done = threading.Event()

        def writer() -> None:
            for i in range(total):
                log_service.append(f"idle{i:03d}")
            done.set()

        w = threading.Thread(target=writer, daemon=True, name="idle-writer")
        w.start()
        self.assertTrue(done.wait(5.0), "无消费者读取时写入被阻塞")
        w.join(timeout=1.0)
        self.assertEqual(log_service.get_since(0),
                         (total, [f"idle{i:03d}" for i in range(total)]))


class LogSizeCapBehaviorTests(unittest.TestCase):
    """P2: 100MB 落盘上限路径（注入小阈值；现网无 15s/100MB 可注入参数，
    阈值为模块级 LOG_FILE_MAX_BYTES，可注入 —— 与既有 W5-004 用例同法）。"""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self._old = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        log_service.reset_history()

    def tearDown(self):
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = self._old
        self._td.cleanup()

    def test_cap_stops_disk_but_memory_snapshot_and_cursor_continue(self):
        """到上限：停盘不删已写；内存缓冲/SSE 游标/下载(snapshot) 全部继续可用。"""
        old_cap = log_service.LOG_FILE_MAX_BYTES
        log_service.LOG_FILE_MAX_BYTES = 10
        try:
            log_service.append("12345678")
            log_service.append("abcdef")             # 8+6 > 10 → 触发上限
            self.assertEqual(log_service.LOG_FILE.read_text(encoding="utf-8"),
                             "12345678")             # 已写内容不删
            self.assertTrue(log_service._persist_capped)
            self.assertEqual(log_service.snapshot(), ["12345678", "abcdef"])
            self.assertEqual(log_service.get_since(0),
                             (2, ["12345678", "abcdef"]))
            log_service.append("继续3")              # 上限后仍写入内存（SSE 可推）
            self.assertIn("继续3", log_service.snapshot())
            self.assertEqual(log_service.LOG_FILE.read_text(encoding="utf-8"),
                             "12345678")             # 磁盘不再增长
        finally:
            log_service.LOG_FILE_MAX_BYTES = old_cap

    def test_cap_warning_printed_exactly_once(self):
        old_cap = log_service.LOG_FILE_MAX_BYTES
        log_service.LOG_FILE_MAX_BYTES = 10
        try:
            with mock.patch("builtins.print") as fake_print:
                log_service.append("12345678")
                log_service.append("abcdef")
                log_service.append("ghijkl")         # 已 capped → 静默
            messages = [str(c.args[0]) for c in fake_print.call_args_list if c.args]
            capped = [w for w in messages if "停止写入磁盘" in w]
            self.assertEqual(len(capped), 1,
                             f"上限提示应恰好打印一次, 实得 {messages!r}")
            self.assertIn("内存日志与下载功能仍可用", capped[0])
        finally:
            log_service.LOG_FILE_MAX_BYTES = old_cap

    def test_reset_history_unlocks_disk_write_after_cap(self):
        """启动/「清空日志」解除 100MB 写盘保护（契约注释 log_service.py:25-27）。"""
        old_cap = log_service.LOG_FILE_MAX_BYTES
        log_service.LOG_FILE_MAX_BYTES = 10
        try:
            log_service.append("12345678")
            log_service.append("abcdef")
            self.assertTrue(log_service._persist_capped)
            log_service.reset_history()
            self.assertFalse(log_service._persist_capped)
            log_service.append("新会话")
            self.assertEqual(log_service.LOG_FILE.read_text(encoding="utf-8"), "新会话")
        finally:
            log_service.LOG_FILE_MAX_BYTES = old_cap


class LogRouteCursorTests(unittest.TestCase):
    """P2: GET /api/log 与 POST /api/log_clear 的路由层游标边界。

    临时 ThreadingHTTPServer(127.0.0.1:0)。log_clear 连带 _fail_cache_clean("all")
    —— failcache 两目录必须重定向到临时目录, 绝不允许清理真实 data/fail_cache。
    """

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.srv_thread = threading.Thread(target=cls.srv.serve_forever, daemon=True,
                                          name="log-route-server")
        cls.srv_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.srv_thread.join(timeout=3)

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self._old = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE,
                     failcache_service.FAIL_CACHE_DIR,
                     failcache_service.FAIL_ARCHIVE_DIR)
        log_service.LOG_FILE = Path(self._td.name) / "runtime.txt"
        log_service.HTTP_LOG_FILE = Path(self._td.name) / "http.txt"
        failcache_service.FAIL_CACHE_DIR = Path(self._td.name) / "fail_cache"
        failcache_service.FAIL_ARCHIVE_DIR = Path(self._td.name) / "fail_archives"
        log_service.reset_history()
        failcache_service.invalidate_stat()

    def tearDown(self):
        log_service.reset_history()
        (log_service.LOG_FILE, log_service.HTTP_LOG_FILE,
         failcache_service.FAIL_CACHE_DIR,
         failcache_service.FAIL_ARCHIVE_DIR) = self._old
        failcache_service.invalidate_stat()
        self._td.cleanup()

    def _get(self, path: str) -> tuple[int, dict]:
        req = urllib.request.Request(self.base + path)
        try:
            resp = _OPENER.open(req, timeout=5)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read().decode("utf-8"))
        with resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str) -> tuple[int, dict]:
        req = urllib.request.Request(self.base + path, data=b"{}",
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        try:
            resp = _OPENER.open(req, timeout=5)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read().decode("utf-8"))
        with resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_route_after_zero_mid_end_beyond_negative(self):
        for s in ("甲", "乙", "丙"):
            log_service.append(s)
        code, body = self._get("/api/log?after=0")
        self.assertEqual((code, body), (200, {"next": 3, "lines": ["甲", "乙", "丙"]}))
        _, body = self._get("/api/log?after=1")
        self.assertEqual(body, {"next": 3, "lines": ["乙", "丙"]})
        _, body = self._get("/api/log?after=3")            # 末尾
        self.assertEqual(body, {"next": 3, "lines": []})
        _, body = self._get("/api/log?after=99")           # 越界(大于 next)
        self.assertEqual(body, {"next": 3, "lines": []})
        _, body = self._get("/api/log?after=-7")           # 负数按 0（契约）
        self.assertEqual(body, {"next": 3, "lines": ["甲", "乙", "丙"]})

    def test_route_after_non_integer_400(self):
        log_service.append("甲")
        code, body = self._get("/api/log?after=abc")
        self.assertEqual(code, 400)
        self.assertEqual(body, {"error": "after 须为整数"})

    def test_route_adjacent_pulls_no_dup_no_loss(self):
        written: list[str] = []
        received: list[str] = []
        cursor = 0
        for batch in (2, 3, 1):
            for _ in range(batch):
                s = f"路由分片{len(written):02d}"
                log_service.append(s)
                written.append(s)
            code, body = self._get(f"/api/log?after={cursor}")
            self.assertEqual(code, 200)
            self.assertEqual(set(body), {"next", "lines"})
            received.extend(body["lines"])
            cursor = body["next"]
        self.assertEqual(received, written)                # 无重复无丢失
        _, body = self._get(f"/api/log?after={cursor}")
        self.assertEqual(body, {"next": len(written), "lines": []})

    def test_route_after_log_clear(self):
        """log_clear 清空后：缓冲只剩标记行；旧游标(越界)只回空 + 新 next；
        after=0 从现存最早(标记行)起读。"""
        log_service.append("将被清除甲")
        log_service.append("将被清除乙")
        code, body = self._post("/api/log_clear")
        self.assertEqual(code, 200)
        self.assertEqual(body, {"ok": True, "next": 0})    # 契约: 回 next=0, 前端复位游标
        code, body = self._get("/api/log?after=0")
        self.assertEqual(code, 200)
        self.assertEqual(body["next"], 1)
        self.assertEqual(len(body["lines"]), 1)
        self.assertIn("运行日志已被手动清除", body["lines"][0])
        code, body = self._get("/api/log?after=2")         # 清空前旧游标 → 越界回空
        self.assertEqual(code, 200)
        self.assertEqual(body, {"next": 1, "lines": []})

    def test_route_ring_drop_continues_from_earliest(self):
        """环形缓冲丢弃头部后：after=0 / after=已丢弃区间 都从现存最早续读，
        且后续增量不重复不丢失。"""
        old_max = log_service.LOG_MAX_LINES
        log_service.LOG_MAX_LINES = 5
        try:
            for i in range(8):
                log_service.append(f"环{i}")              # base=3, LOGS=[环3..环7]
            code, body = self._get("/api/log?after=0")
            self.assertEqual(code, 200)
            self.assertEqual((body["next"], body["lines"]),
                             (8, ["环3", "环4", "环5", "环6", "环7"]))
            _, body = self._get("/api/log?after=2")       # 落在已丢弃区间
            self.assertEqual((body["next"], body["lines"]),
                             (8, ["环3", "环4", "环5", "环6", "环7"]))
            log_service.append("环8")
            _, body = self._get("/api/log?after=8")       # 上次 next 续读
            self.assertEqual(body, {"next": 9, "lines": ["环8"]})
        finally:
            log_service.LOG_MAX_LINES = old_max


if __name__ == "__main__":
    unittest.main()
