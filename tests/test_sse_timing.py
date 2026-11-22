# -*- coding: utf-8 -*-
"""SSE /api/stream 事件时序契约测试（P2 · 日志/SSE 游标与时序）。

时序链条（任务卡）：连接 → 首帧 status/log → log 增量 → 客户端断开 →
服务端清理 → 重连；心跳注释行 ``: ping`` 按契约间隔。

关键事实（读源码确认，2026-11-23）：
- 心跳/轮询间隔全部是 transport/http/log.py ``_stream`` 里的**硬编码字面量**
  （log 0.8s / status 1.5s / 心跳 15.0s / 主循环 sleep 0.2s），**没有**可注入的
  间隔参数；任务卡明文「禁止为测试改运行时行为」→ 心跳用例接受**一次真实等待
  ~15s**（本文件仅 test_heartbeat_ping_at_contract_interval 一处）。
- 断开检测机理（P1 移交实测）：服务端无变化不写；客户端断开后**第一次写仍可能
  成功**（RST 往返未及返回），第二次写才失败 → 线程经 ``_sse_send`` 返回 False
  干净退出（base.py:34-47）。故断开用例用「两条间隔 >0.8s 轮询周期的 kick 日志」
  令 handler 线程确定性退出（与 tests/test_api_contract_golden.py 同法）。
- 契约**没有 end 事件**（contracts.SSE_EVENTS = log/status/failures/frame）：
  所有用例断言未见契约外事件名；“结束”只指连接关闭或写失败返回。

离线与确定性纪律：临时 ThreadingHTTPServer(127.0.0.1:0)；fake 引擎防真建引擎；
日志/HTTP 访问日志/failcache 目录重定向临时目录（/api/log_clear 连带清理截图缓存，
绝不允许碰真实 data/）；等待一律「小步轮询 + 次数上限」；文件读写显式 utf-8。
"""
from __future__ import annotations

import json
import socket
import tempfile
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from app import engine_service, failcache_service, log_service, run_service
from ocr_engine import clear_failures
from transport.http import contracts
from transport.http.handler import Handler

_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def bounded_wait(predicate, timeout_s: float = 5.0, interval: float = 0.01) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


class _StreamStubEngine:
    """/api/status 聚合所需的最小引擎桩（绝不真建引擎；未连接形态）。"""

    def __init__(self):
        self.config = {}
        self.screen_w = 0
        self.screen_h = 0
        self.display_w = 0


class SseConn:
    """原始 socket SSE 读取器：逐行解析 event/data/注释帧。

    - 注释行（``: ping ...``）记入 comments 并保留接收时刻（心跳间隔断言用）；
    - event 名记入 event_names（“契约无 end 事件”断言用）；
    - EOF/读超时返回 None，由调用方按 deadline 兜底轮询。
    """

    def __init__(self, port: int):
        self.t_connect = time.monotonic()
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        self.sock.sendall((f"GET /api/stream HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                           "Accept: text/event-stream\r\n\r\n").encode("ascii"))
        self.buf = b""
        self.comments: list[tuple[float, str]] = []
        self.event_names: list[str] = []
        self.status_line = ""
        self.headers: dict[str, str] = {}
        self._read_headers()

    def _read_headers(self) -> None:
        deadline = time.monotonic() + 5.0
        while b"\r\n\r\n" not in self.buf:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AssertionError("SSE 响应头 5s 未到齐")
            self.sock.settimeout(min(remaining, 0.5))
            try:
                chunk = self.sock.recv(4096)
            except (TimeoutError, socket.timeout):
                continue
            if not chunk:
                raise AssertionError("SSE 连接在响应头阶段被关闭")
            self.buf += chunk
        head, _, self.buf = self.buf.partition(b"\r\n\r\n")
        lines = head.decode("iso-8859-1").split("\r\n")
        self.status_line = lines[0]
        for ln in lines[1:]:
            k, _, v = ln.partition(":")
            if k.strip():
                self.headers[k.strip().lower()] = v.strip()

    def _readline(self, deadline: float) -> str | None:
        while b"\n" not in self.buf:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            self.sock.settimeout(min(remaining, 0.5))
            try:
                chunk = self.sock.recv(4096)
            except (TimeoutError, socket.timeout):
                continue
            except OSError:
                return None                     # 连接已死（含 RST）
            if not chunk:
                return None                     # EOF（HTTP/1.0 关闭）
            self.buf += chunk
        line, _, self.buf = self.buf.partition(b"\n")
        return line.rstrip(b"\r").decode("utf-8", "replace")

    def next_frame(self, timeout_s: float) -> dict | None:
        """读一条完整 SSE 帧（event/data/注释任一非空 + 空行结尾）。"""
        deadline = time.monotonic() + timeout_s
        event = data = comment = None
        while True:
            line = self._readline(deadline)
            if line is None:
                return None
            if line == "":
                if event is not None or data is not None or comment is not None:
                    return {"event": event, "data": data, "comment": comment}
                continue
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data = line[5:].strip()
            elif line.startswith(":"):
                comment = line
                self.comments.append((time.monotonic(), line))

    def next_event_frame(self, name: str, timeout_s: float) -> dict | None:
        """跳过其它帧，等指定 event 名的下一帧（deadline 兜底）。"""
        deadline = time.monotonic() + timeout_s
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None
            fr = self.next_frame(remaining)
            if fr is None:
                return None
            if fr["event"] == name:
                self.event_names.append(name)
                return fr

    def drain_first_frames(self, timeout_s: float = 8.0) -> tuple[dict, dict]:
        """等首个 status 帧与首个 log 帧（连接建立后立即首推，同一轮询迭代发出）。"""
        deadline = time.monotonic() + timeout_s
        status = log_ev = None
        while time.monotonic() < deadline and (status is None or log_ev is None):
            fr = self.next_frame(max(0.05, deadline - time.monotonic()))
            if fr is None:
                continue
            if fr["event"] == "status" and status is None:
                self.event_names.append("status")
                status = json.loads(fr["data"])
            elif fr["event"] == "log" and log_ev is None:
                self.event_names.append("log")
                log_ev = json.loads(fr["data"])
        if status is None or log_ev is None:
            raise AssertionError(f"SSE 首帧不全: status={status is not None}, "
                                 f"log={log_ev is not None}")
        return status, log_ev

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


class SseTimingTests(unittest.TestCase):
    """GET /api/stream 时序契约（类级临时 server；每用例自管连接与线程回收）。"""

    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        tmp = Path(cls._td.name)
        cls._saved = {
            "engine": engine_service.ENGINE,
            "log": (log_service.LOG_FILE, log_service.HTTP_LOG_FILE),
            "cache": (failcache_service.FAIL_CACHE_DIR, failcache_service.FAIL_ARCHIVE_DIR),
            "archive": failcache_service.LAST_ARCHIVE,
            "prompt_pending": failcache_service._CACHE_PROMPT_PENDING,
            "running": run_service.running(),
        }
        log_service.LOG_FILE = tmp / "runtime.txt"
        log_service.HTTP_LOG_FILE = tmp / "http.txt"
        failcache_service.FAIL_CACHE_DIR = tmp / "fail_cache"
        failcache_service.FAIL_ARCHIVE_DIR = tmp / "fail_archives"
        failcache_service.LAST_ARCHIVE = None
        failcache_service._CACHE_PROMPT_PENDING = True
        log_service.reset_history()
        failcache_service.invalidate_stat()
        clear_failures()
        run_service.set_running(False)
        engine_service.ENGINE = _StreamStubEngine()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.srv_thread = threading.Thread(target=cls.srv.serve_forever, daemon=True,
                                          name="sse-timing-server")
        cls.srv_thread.start()
        log_service.append("sse-marker-0")       # 会话基线分片（首帧回放断言用）
        # 基准含 server 线程自身：全部 SSE handler 线程退出后回落到该值
        cls._baseline_threads = threading.active_count()

    @classmethod
    def tearDownClass(cls):
        # 客户端已断开 → 各 handler 下一次写失败即退线程；等干净退出再复位全局态
        exited = bounded_wait(
            lambda: threading.active_count() <= cls._baseline_threads, timeout_s=6.0)
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.srv_thread.join(timeout=3)
        engine_service.ENGINE = cls._saved["engine"]
        run_service.set_running(cls._saved["running"])
        failcache_service.LAST_ARCHIVE = cls._saved["archive"]
        failcache_service._CACHE_PROMPT_PENDING = cls._saved["prompt_pending"]
        log_service.reset_history()
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = cls._saved["log"]
        (failcache_service.FAIL_CACHE_DIR,
         failcache_service.FAIL_ARCHIVE_DIR) = cls._saved["cache"]
        failcache_service.invalidate_stat()
        clear_failures()
        cls._td.cleanup()
        if not exited:
            raise AssertionError("SSE handler 线程未在 tearDownClass 前 6s 内退出")

    # ---- 用例间共享的小工具 ----
    def _connect(self) -> SseConn:
        return SseConn(self.port)

    def _assert_stream_envelope(self, conn: SseConn) -> None:
        self.assertIn(" 200 ", conn.status_line)
        self.assertEqual(conn.headers.get("content-type"), contracts.SSE_CONTENT_TYPE)
        self.assertEqual(conn.headers.get("cache-control"), contracts.CACHE_CONTROL)
        self.assertEqual(conn.headers.get("connection"), "close")   # log.py:81

    def _assert_no_out_of_contract_events(self, *conns: SseConn) -> None:
        """契约无 end 事件：整条连接只见 SSE_EVENTS 内的事件名。"""
        for conn in conns:
            self.assertEqual(set(conn.event_names) - set(contracts.SSE_EVENTS),
                             set(), f"出现契约外事件: {conn.event_names}")

    def _reap(self, *conns: SseConn) -> None:
        """断开给定连接并等 handler 线程经「真实写失败」退出（服务端清理）。
        两条间隔 >0.8s 轮询周期的 kick 日志令第一次写成功、第二次写失败。"""
        for c in conns:
            c.close()
        log_service.append("sse-kick-1")
        gap = time.monotonic() + 1.5
        while time.monotonic() < gap:
            time.sleep(0.05)
        log_service.append("sse-kick-2")
        self.assertTrue(
            bounded_wait(lambda: threading.active_count() <= self._baseline_threads,
                         timeout_s=6.0),
            "SSE handler 线程未在断开后退出（服务端清理回归）")

    # ---- 时序用例 ----
    def test_connect_first_frames_then_log_increment(self):
        """连接 → 首帧 status/log → log 增量无重复无丢失 → 静默期不再推。"""
        conn = self._connect()
        try:
            self._assert_stream_envelope(conn)
            status, log_ev = conn.drain_first_frames()
            # 首帧契约：status 与 GET /api/status 同形；log 游标 0 起步回放会话
            self.assertEqual(set(status), set(contracts.StatusResponse.__annotations__))
            self.assertIs(status["connected"], False)
            self.assertIs(status["running"], False)
            self.assertEqual(set(log_ev), set(contracts.LogResponse.__annotations__))
            self.assertIn("sse-marker-0", log_ev["lines"])
            base_next = log_ev["next"]
            self.assertGreaterEqual(base_next, 1)

            # —— 相邻两次增量拉取无重复无丢失（容忍 0.8s 轮询把分片并帧）——
            expected: list[str] = []
            received: list[str] = []
            for burst in (("增量甲", "增量乙", "增量丙"), ("增量丁", "增量戊")):
                for s in burst:
                    log_service.append(s)
                    expected.append(s)
                deadline = time.monotonic() + 5.0
                while len(received) < len(expected):
                    fr = conn.next_event_frame("log", max(0.05, deadline - time.monotonic()))
                    if fr is None:
                        break
                    received.extend(json.loads(fr["data"])["lines"])
                self.assertEqual(received, expected)     # 无重复无丢失
            # 静默期（>1 个 0.8s 轮询周期）不再推 log（无变化不写）
            quiet_end = time.monotonic() + 2.0
            while time.monotonic() < quiet_end:
                fr = conn.next_frame(max(0.05, quiet_end - time.monotonic()))
                if fr is None:
                    continue
                self.assertNotEqual(fr["event"], "log", f"静默期出现重复推送: {fr}")
            # SSE 游标与 /api/log 全局序号一致: after=末尾 → 空且 next==缓冲末端
            tail = base_next + len(expected)
            _, body = self._get_log(f"/api/log?after={tail}")
            self.assertEqual(body, {"next": tail, "lines": []})
        finally:
            self._reap(conn)
        self._assert_no_out_of_contract_events(conn)

    def test_heartbeat_ping_at_contract_interval(self):
        """心跳 ``: ping`` 按契约间隔（15s）到达，且之前无任何注释行。

        ⚠ 本用例包含一次**真实等待 ~15s**：间隔 15.0s 是 transport/http/log.py:131
        的硬编码字面量，无注入参数；任务卡明令禁止为测试改运行时行为，并明确
        「若只能真实等待 15s，接受一次真实等待并在测试注释说明」。
        下界 14.0s：服务端计时为 monotonic（t_beat 于连接处理时置位），首条 ping
        不可能早于连接后 15s，留 1s 测量余量；上界 21s 为读循环兜底 deadline。
        """
        t0 = time.monotonic()
        conn = self._connect()
        try:
            self._assert_stream_envelope(conn)
            conn.drain_first_frames()
            # 等第一条注释行（心跳）；期间允许 status 等契约内事件帧穿插。
            # 注释行的接收时刻由 SseConn 在解析时记账（conn.comments）
            deadline = t0 + 21.0
            ping_at = None
            while time.monotonic() < deadline:
                if conn.comments:
                    ping_at = conn.comments[0][0]
                    break
                conn.next_frame(max(0.05, deadline - time.monotonic()))
            self.assertIsNotNone(ping_at, "21s 内未收到心跳注释行")
            elapsed = ping_at - t0
            self.assertGreaterEqual(elapsed, 14.0,
                                    f"心跳早于契约间隔到达: {elapsed:.2f}s")
            self.assertLessEqual(elapsed, 21.0, f"心跳过晚到达: {elapsed:.2f}s")
            self.assertEqual(len(conn.comments), 1, "首条心跳前不应有其它注释行")
            self.assertTrue(conn.comments[0][1].startswith(contracts.SSE_HEARTBEAT_PREFIX),
                            conn.comments[0][1])
        finally:
            self._reap(conn)
        self._assert_no_out_of_contract_events(conn)

    def test_disconnect_cleanup_and_reconnect(self):
        """客户端断开 → 服务端清理（线程写失败退出）→ 重连：
        - /api/log?after=上次next 续读（无重复无丢失）；
        - SSE 新连接游标 0 起步回放会话缓冲（log.py _stream 契约注释）。"""
        conn = self._connect()
        try:
            _, log_ev = conn.drain_first_frames()
            cursor = log_ev["next"]
            # —— 路由层断线重连: after=上次 next 续读 ——
            code, body = self._get_log(f"/api/log?after={cursor}")
            self.assertEqual(body["lines"], [])                 # 末尾: 无增量
            log_service.append("重连前甲")
            log_service.append("重连前乙")
            code, body = self._get_log(f"/api/log?after={cursor}")
            self.assertEqual((code, body),
                             (200, {"next": cursor + 2, "lines": ["重连前甲", "重连前乙"]}))
            code, body = self._get_log(f"/api/log?after={cursor + 2}")
            self.assertEqual(body["lines"], [])
            # —— SSE 断开 → 服务端清理 ——
        finally:
            self._reap(conn)                                    # 断开 + kick 双写退出
        # —— 重连: SSE 游标 0 回放（含断开期间写入的分片）——
        conn2 = self._connect()
        try:
            self._assert_stream_envelope(conn2)
            _, log_ev2 = conn2.drain_first_frames()
            self.assertIn("重连前甲", log_ev2["lines"])
            self.assertIn("sse-kick-2", log_ev2["lines"])
            self.assertEqual(log_ev2["next"], cursor + 4)       # marker0+重连甲乙+kick1+kick2
        finally:
            self._reap(conn2)
        self._assert_no_out_of_contract_events(conn, conn2)

    def test_log_clear_sse_replay_and_no_end_event(self):
        """log_clear 清空后：SSE 以「已消费末分片指纹」检测缓冲被整体替换 →
        游标归零重放标记行（log.py:62-63 契约）；全程无 end 事件。"""
        conn = self._connect()
        try:
            conn.drain_first_frames()
            code, body = self._post_log_clear()
            self.assertEqual((code, body), (200, {"ok": True, "next": 0}))
            deadline = time.monotonic() + 5.0
            replay = None
            while time.monotonic() < deadline:
                fr = conn.next_event_frame("log", max(0.05, deadline - time.monotonic()))
                if fr is None:
                    continue
                lines = json.loads(fr["data"])["lines"]
                if any("运行日志已被手动清除" in s for s in lines):
                    replay = json.loads(fr["data"])
                    break
            self.assertIsNotNone(replay, "log_clear 后 SSE 未重放标记行")
            self.assertEqual(replay["next"], 1)
            self.assertEqual(len(replay["lines"]), 1)
        finally:
            self._reap(conn)
        self._assert_no_out_of_contract_events(conn)

    def test_two_subscribers_concurrent(self):
        """多订阅者并发：两条 SSE 连接同时在线，同一条增量都可达。"""
        conn_a = self._connect()
        conn_b = self._connect()
        try:
            self._assert_stream_envelope(conn_a)
            self._assert_stream_envelope(conn_b)
            conn_a.drain_first_frames()
            conn_b.drain_first_frames()
            log_service.append("双订并发标记")
            for conn in (conn_a, conn_b):
                deadline = time.monotonic() + 5.0
                got = False
                while time.monotonic() < deadline:
                    fr = conn.next_event_frame("log", max(0.05, deadline - time.monotonic()))
                    if fr is None:
                        continue
                    if any("双订并发标记" in s for s in json.loads(fr["data"])["lines"]):
                        got = True
                        break
                self.assertTrue(got, "订阅者未在 5s 内收到增量")
        finally:
            self._reap(conn_a, conn_b)          # 两条线程都经写失败退出
        self._assert_no_out_of_contract_events(conn_a, conn_b)

    # ---- HTTP helpers（走同一临时 server）----
    def _get_log(self, path: str) -> tuple[int, dict]:
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}")
        with _OPENER.open(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def _post_log_clear(self) -> tuple[int, dict]:
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/log_clear",
                                     data=b"{}",
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        with _OPENER.open(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
