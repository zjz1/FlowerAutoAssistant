# -*- coding: utf-8 -*-
"""P3 配置写入并发/原子性回归（禁改 ocr_engine/engine/_config.py，只经公共入口测）。

任务卡 P3：并发 set_config 不丢键（threading 并发提交不同键，断言全部生效）、
失败不写半文件（注入写失败断言配置完好/保持上次成功值）。

现状核对（本批只读实读）：
- ocr_engine/engine/_config.py:17-25  _CONFIG_LOCK 互斥 + _atomic_write_config
  （临时文件 + os.replace 同目录原子替换）；
- :76-93  _save_config 锁内「读盘合并 → 原子替换」、update_config 公共入口
  「先更新内存再落盘」。

手法与 tests/test_config_first_run.py 相同：mock.patch.object 把
ocr_engine.engine._config.CONFIG_PATH 重定向到临时目录，经公共入口驱动真实
加锁/原子写路径；绝不写真实 data/config.json。

确定性纪律：线程 Barrier 同时起步、join(timeout) 收口、无 sleep 等状态；
写盘失败用「仅对 config.json 目标注入 os.replace 失败」模拟（非目标路径透传
真实现，不破坏其它盘上操作）；不造「并发读 config.json」用例 —— 生产读路径只有
启动加载与锁内 _save_config，且 Windows 上 os.replace 与普通读句柄存在共享冲突，
并发读会引入任务卡禁止的不确定性。HTTP 并发 set_config 用例见本文件
SetConfigHttpConcurrencyTests（FileBackedFakeEngine = FakeEngine 引擎面 +
_ConfigMixin 真实配置入口；FakeEngine 无 update_config，MRO 落到 mixin）。
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from ocr_engine.engine import _config as engine_config
from ocr_engine.engine._config import _ConfigMixin

from app import engine_service, log_service
from tests.fake_engine import FakeEngine
from transport.http.handler import Handler
from http.server import ThreadingHTTPServer


class _FakeConfig(_ConfigMixin):
    """只挂 _ConfigMixin 的最小宿主（test_config_first_run.py 同款）。

    _ConfigMixin 无 __init__；真实宿主 OCREngine 在自身 __init__ 里
    self.config = self._load_config()。这里从空 dict 起步（不触发生成/迁移写盘，
    保证用例只测 update_config 的并发/原子路径）。"""

    def __init__(self) -> None:
        self.config: dict = {}


class FileBackedFakeEngine(FakeEngine, _ConfigMixin):
    """FakeEngine 的引擎面 + 真实 _ConfigMixin 的配置公共入口。

    FakeEngine 未定义 update_config（tests/fake_engine.py:8-40），MRO 落到
    _ConfigMixin.update_config（:90-93）→ 内存 + CONFIG_PATH 双写（加锁原子替换）。
    """


def _fail_config_replace(target: str):
    """构造只对 target 注入失败的 os.replace 替身（其余路径透传真实现）。"""
    real_replace = os.replace

    def _replace(src, dst, *args, **kwargs):
        if str(dst) == target:
            raise OSError("P3 注入: 配置替换失败")
        return real_replace(src, dst, *args, **kwargs)

    return _replace


class ConfigAtomicWriteTests(unittest.TestCase):
    """_ConfigMixin 公共入口的并发不丢键 / 失败不写半文件（CONFIG_PATH → 临时目录）。"""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        patcher = mock.patch.object(engine_config, "CONFIG_PATH",
                                    Path(self._td.name) / "config.json")
        patcher.start()
        self.addCleanup(patcher.stop)

    def _read_cfg(self) -> dict:
        return json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))

    def test_concurrent_update_config_no_lost_keys(self):
        """12 线程 Barrier 同步各写 1 个不同键 × 3 轮 → 盘上键一个不少、值正确。"""
        cfg = _FakeConfig()
        n = 12
        rounds = 3
        barrier = threading.Barrier(n)
        errors: list[str] = []

        def _worker(i: int) -> None:
            key = f"p3_conc_key_{i:02d}"
            try:
                barrier.wait(timeout=10)
                for r in range(rounds):
                    cfg.update_config(**{key: [i, r]})   # list: JSON 往返形态不变
            except Exception as e:  # noqa: BLE001 —— 汇总回主线程断言
                errors.append(f"{key}: {e!r}")

        threads = [threading.Thread(target=_worker, args=(i,), name=f"cfg-w{i}")
                   for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertFalse(any(t.is_alive() for t in threads), "写入线程 30s 未收口")
        self.assertEqual(errors, [])

        on_disk = self._read_cfg()
        for i in range(n):
            key = f"p3_conc_key_{i:02d}"
            self.assertEqual(on_disk.get(key), [i, rounds - 1], key)   # 盘上不丢键
            self.assertEqual(cfg.config.get(key), [i, rounds - 1], key)  # 内存同步
        # 成功写盘后不留临时半文件（os.replace 完成即清掉 tmp）
        self.assertFalse(
            engine_config.CONFIG_PATH.with_name(engine_config.CONFIG_PATH.name + ".tmp").exists(),
            "原子替换后残留 .tmp 半文件")

    def test_write_failure_keeps_last_successful_config(self):
        """注入 os.replace 失败 → update_config 抛 OSError，盘上保持上次成功值（无半文件）。"""
        cfg = _FakeConfig()
        cfg.update_config(p3_stable="v1")
        self.assertEqual(self._read_cfg(), {"p3_stable": "v1"})

        target = str(engine_config.CONFIG_PATH)
        with mock.patch("os.replace", side_effect=_fail_config_replace(target)):
            with self.assertRaises(OSError):
                cfg.update_config(p3_broken="x")
        # 失败后盘上完好：仍是上次成功值（json 完整可解析、无截断）
        self.assertEqual(self._read_cfg(), {"p3_stable": "v1"})

        # 解除注入后恢复写盘。update_config 先更新内存再落盘（_config.py:90-93），
        # 失败那次键仍在内存 → 随下次成功写一并落盘（现状语义，如实钉住）。
        cfg.update_config(p3_recovered="v2")
        self.assertEqual(self._read_cfg(),
                         {"p3_stable": "v1", "p3_broken": "x", "p3_recovered": "v2"})
        self.assertFalse(
            engine_config.CONFIG_PATH.with_name(engine_config.CONFIG_PATH.name + ".tmp").exists())


class _ConfigHttpServer(ThreadingHTTPServer):
    """并发 POST 需要大于默认 5 的监听队列（防同时建连被拒的不确定性）。"""
    request_queue_size = 32
    daemon_threads = True


class SetConfigHttpConcurrencyTests(unittest.TestCase):
    """HTTP 层并发 set_config：8 线程并发提交不同键 → 全部生效（内存 + 盘）。"""

    KEYS = ("claim_fairyland", "enable_like", "enable_baobao", "plant_rare_confirm",
            "use_angle_cls", "enable_water", "confirm_page_close", "minimize_to_tray")

    @classmethod
    def setUpClass(cls):
        cls._td = tempfile.TemporaryDirectory()
        tmp = Path(cls._td.name)
        cls._cfg_patcher = mock.patch.object(engine_config, "CONFIG_PATH",
                                             tmp / "config.json")
        cls._cfg_patcher.start()
        cls._saved_log = (log_service.LOG_FILE, log_service.HTTP_LOG_FILE)
        log_service.LOG_FILE = tmp / "runtime.txt"
        log_service.HTTP_LOG_FILE = tmp / "http.txt"
        log_service.reset_history()
        cls._saved_engine = engine_service.ENGINE
        cls.engine = FileBackedFakeEngine()
        engine_service.ENGINE = cls.engine
        cls.srv = _ConfigHttpServer(("127.0.0.1", 0), Handler)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True,
                                      name="p3-config-http-server")
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.thread.join(timeout=3)
        engine_service.ENGINE = cls._saved_engine
        log_service.LOG_FILE, log_service.HTTP_LOG_FILE = cls._saved_log
        log_service.reset_history()
        cls._cfg_patcher.stop()
        cls._td.cleanup()

    def _post(self, body: dict) -> tuple[int, dict]:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/set_config",
                                     data=data,
                                     headers={"Content-Type": "application/json"},
                                     method="POST")
        try:
            resp = urllib.request.urlopen(req, timeout=10)
            with resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read().decode("utf-8"))

    def test_concurrent_set_config_distinct_keys_all_applied(self):
        """8 线程并发 POST /api/set_config 各写 1 个不同 bool 键 → 全部 200 且内存/盘全生效。"""
        n = len(self.KEYS)
        barrier = threading.Barrier(n)
        errors: list[str] = []

        def _worker(i: int) -> None:
            key = self.KEYS[i]
            expected = (i % 2 == 0)
            try:
                barrier.wait(timeout=10)
                status, body = self._post({key: expected})
                if status != 200 or not body.get("ok"):
                    errors.append(f"{key}: status={status} body={body}")
            except Exception as e:  # noqa: BLE001 —— 汇总回主线程断言
                errors.append(f"{key}: {e!r}")

        threads = [threading.Thread(target=_worker, args=(i,), name=f"http-cfg-w{i}")
                   for i in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertFalse(any(t.is_alive() for t in threads), "请求线程 30s 未收口")
        self.assertEqual(errors, [])

        for i, key in enumerate(self.KEYS):
            expected = (i % 2 == 0)
            self.assertEqual(self.engine.config.get(key), expected, key)   # 内存全生效
        on_disk = json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))
        for i, key in enumerate(self.KEYS):
            self.assertEqual(on_disk.get(key), i % 2 == 0, key)            # 盘上不丢键

    def test_set_config_pollin_max_persists_to_disk(self):
        """采粉上限经 HTTP 保存后必须落盘(2026-12-08 UI 输入后重启丢失的回归)。

        模拟 WebUI ⚙ 面板提交 {"pollin_max": "N"}: 内存 + data/config.json 双写;
        清空=无上限同样落盘; 非法值 400 且不覆盖已保存值。
        """
        status, body = self._post({"pollin_max": "12"})
        self.assertEqual(status, 200)
        self.assertTrue(body.get("ok"))
        self.assertEqual(self.engine.config.get("pollin_max"), "12")
        on_disk = json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(on_disk.get("pollin_max"), "12")

        status, body = self._post({"pollin_max": ""})
        self.assertEqual(status, 200)
        on_disk = json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(on_disk.get("pollin_max"), "")

        status, body = self._post({"pollin_max": "abc"})
        self.assertEqual(status, 400)
        self.assertEqual(body.get("error"), "采粉上限须为空或正整数")
        on_disk = json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(on_disk.get("pollin_max"), "")

    def test_set_config_write_failure_surfaces_500_and_file_intact(self):
        """HTTP 层注入落盘失败：500 兜底 + 盘上保持上次成功值，恢复后可继续写。"""
        self.assertEqual(self._post({"plant_rare_confirm": True})[0], 200)
        before = json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))

        target = str(engine_config.CONFIG_PATH)
        with mock.patch("os.replace", side_effect=_fail_config_replace(target)):
            status, body = self._post({"use_angle_cls": True})
        self.assertEqual(status, 500)
        self.assertIn("error", body)
        self.assertIn("P3 注入", body["error"])
        self.assertEqual(
            json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8")), before)

        # 解除注入后继续写不粘连（原子替换链路完好）
        status, body = self._post({"claim_fairyland": False})
        self.assertEqual(status, 200)
        self.assertTrue(body.get("ok"))
        on_disk = json.loads(engine_config.CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(on_disk.get("claim_fairyland"), False)


if __name__ == "__main__":
    unittest.main()
