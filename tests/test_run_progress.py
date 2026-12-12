# -*- coding: utf-8 -*-
"""运行进度账本（任务级检查点）离线回归（2026-12-08）。

口径：只服务同一轮 run_daily 内的自动恢复/续跑，不提供跨轮“继续未完成”；
新一轮 begin() 覆盖旧账本；手动停止 finish("stopped") 后下次仍从零开始。
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ocr_engine.engine._progress import RunProgress


class RunProgressTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.path = Path(self._td.name) / "run_progress.json"

    def _load(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def test_begin_mark_done_and_atomic_file(self):
        p = RunProgress(path=self.path)
        p.begin("每日挂机编排")
        self.assertTrue(self.path.exists())
        self.assertFalse(p.task_done("social.pollin"))

        p.mark_task("social.pollin", "done")
        self.assertTrue(p.task_done("social.pollin"))
        on_disk = self._load()
        self.assertEqual(on_disk["plan"], "每日挂机编排")
        self.assertEqual(on_disk["status"], "running")
        self.assertEqual(
            on_disk["modules"]["social"]["tasks"]["social.pollin"]["status"], "done")
        self.assertFalse(self.path.with_name(self.path.name + ".tmp").exists())

    def test_failed_task_and_summary(self):
        p = RunProgress(path=self.path)
        p.begin("t")
        p.mark_task("social.pollin", "done")
        p.mark_task("social.water", "failed", "network_lost")
        self.assertFalse(p.task_done("social.water"))
        summary = p.summary()
        self.assertEqual(summary["done"], 1)
        self.assertEqual(summary["failed"], ["social.water"])
        self.assertEqual(summary["pending"], [])

        p.mark_module("social", "ok")
        self.assertEqual(self._load()["modules"]["social"]["status"], "partial")

    def test_module_done_when_all_tasks_done(self):
        p = RunProgress(path=self.path)
        p.begin("t")
        p.mark_task("claim.online", "done")
        p.mark_task("claim.party", "done")
        p.mark_module("claim", "fail")   # 任务全部完成时模块应为 done，而非 fail
        self.assertEqual(self._load()["modules"]["claim"]["status"], "done")

    def test_begin_resets_previous_ledger(self):
        p = RunProgress(path=self.path)
        p.begin("old")
        p.mark_task("social.pollin", "done")
        first_run = self._load()["run_id"]
        p.begin("new")
        self.assertFalse(p.task_done("social.pollin"))
        data = self._load()
        self.assertEqual(data["plan"], "new")
        self.assertEqual(data["modules"], {})
        self.assertNotEqual(data["run_id"], first_run) or self.assertTrue(data["run_id"])

    def test_finish_status(self):
        p = RunProgress(path=self.path)
        p.begin("t")
        p.finish("stopped")
        data = self._load()
        self.assertEqual(data["status"], "stopped")
        self.assertIn("finished_at", data)

    def test_non_persist_mode_writes_nothing(self):
        p = RunProgress(path=self.path, persist=False)
        p.begin("t")
        p.mark_task("daily.like", "done")
        self.assertFalse(self.path.exists())
        self.assertTrue(p.task_done("daily.like"))


if __name__ == "__main__":
    unittest.main()
