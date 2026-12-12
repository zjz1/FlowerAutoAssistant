# -*- coding: utf-8 -*-
"""任务级检查点/续跑顺序离线回归（2026-12-08）。

覆盖：
  - if_config 任务完成/失败标记；
  - 已 done 的任务在重跑时整段跳过；
  - 配置关闭不标 done（用户中途打开后仍应执行）；
  - claim_scroll 单步骤检查点。
"""
from __future__ import annotations

import unittest

from ocr_engine._failures import report_failure
from ocr_engine.engine._progress import RunProgress
from ocr_engine.engine._steps import _StepHandlersMixin


class _CheckpointHarness(_StepHandlersMixin):
    def __init__(self, enabled=True, fail=False, claim_fail=False):
        self._progress = RunProgress(persist=False)
        self._progress.begin("test")
        self._module = "test"
        self.enabled = enabled
        self.fail = fail
        self.claim_fail = claim_fail
        self.step_calls = 0
        self.claim_calls = 0
        self._rr_hit = False

    def eval_config(self, step):
        return self.enabled

    def run_steps(self, steps, indent=1):
        self.step_calls += 1
        if self.fail:
            report_failure("test", "branch failed")

    def _claim_scroll(self, step):
        self.claim_calls += 1
        if self.claim_fail:
            report_failure("test", "claim scroll failed")


class CheckpointTests(unittest.TestCase):
    def _if_cfg(self, ck="social.water"):
        return {"type": "if_config", "key": "enable_water", "checkpoint": ck,
                "then": [{"_note": "task body"}]}

    def test_done_task_marks_and_skips_on_rerun(self):
        eng = _CheckpointHarness()
        eng._step_if_config(self._if_cfg(), None, "", 1)
        self.assertEqual(eng.step_calls, 1)
        self.assertTrue(eng._progress.task_done("social.water"))

        # 重跑（模拟恢复后重跑模块）：整段跳过，不重复执行
        eng._step_if_config(self._if_cfg(), None, "", 1)
        self.assertEqual(eng.step_calls, 1)

    def test_failed_task_is_retried(self):
        eng = _CheckpointHarness(fail=True)
        eng._step_if_config(self._if_cfg(), None, "", 1)
        self.assertFalse(eng._progress.task_done("social.water"))
        self.assertEqual(eng.step_calls, 1)
        # 模拟问题已消失后重跑：应再次执行并标记完成
        eng.fail = False
        eng._step_if_config(self._if_cfg(), None, "", 1)
        self.assertEqual(eng.step_calls, 2)
        self.assertTrue(eng._progress.task_done("social.water"))

    def test_config_disabled_is_not_marked_done(self):
        eng = _CheckpointHarness(enabled=False)
        eng._step_if_config(self._if_cfg(), None, "", 1)
        self.assertEqual(eng.step_calls, 0)
        self.assertFalse(eng._progress.task_done("social.water"))
        # 用户中途打开配置后应能执行
        eng.enabled = True
        eng._step_if_config(self._if_cfg(), None, "", 1)
        self.assertEqual(eng.step_calls, 1)
        self.assertTrue(eng._progress.task_done("social.water"))

    def test_empty_branch_marked_done_when_enabled(self):
        eng = _CheckpointHarness()
        step = {"type": "if_config", "key": "enable_pollinate",
                "checkpoint": "plant.pollinate", "then": []}
        eng._step_if_config(step, None, "", 1)
        self.assertTrue(eng._progress.task_done("plant.pollinate"))

    def test_claim_scroll_checkpoint_done_and_skip(self):
        eng = _CheckpointHarness()
        step = {"type": "claim_scroll", "checkpoint": "daily.scroll"}
        eng._step_claim_scroll(step, None, "", 1)
        self.assertEqual(eng.claim_calls, 1)
        self.assertTrue(eng._progress.task_done("daily.scroll"))
        eng._step_claim_scroll(step, None, "", 1)
        self.assertEqual(eng.claim_calls, 1)

    def test_claim_scroll_failure_not_done(self):
        eng = _CheckpointHarness(claim_fail=True)
        step = {"type": "claim_scroll", "checkpoint": "daily.scroll"}
        eng._step_claim_scroll(step, None, "", 1)
        self.assertFalse(eng._progress.task_done("daily.scroll"))
        eng.claim_fail = False
        eng._step_claim_scroll(step, None, "", 1)
        self.assertTrue(eng._progress.task_done("daily.scroll"))


if __name__ == "__main__":
    unittest.main()
