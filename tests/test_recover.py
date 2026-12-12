# -*- coding: utf-8 -*-
"""环境恢复编排离线回归（2026-12-08）。

覆盖：
  - RecoverRequired 被 run_module 收成 "recover"；
  - 恢复阶梯：stage=in_game 直接重跑；need_restart -> 跑 flow_startup 步骤；
  - 恢复预算：单模块 1 次、单轮 2 次、停止优先。
"""
from __future__ import annotations

import unittest

from ocr_engine import clear_stop, request_stop
from ocr_engine._stat import _new_ocr_stat
from ocr_engine.engine._flowexec import _FlowExecMixin
from ocr_engine.engine._orchestrate import _OrchestrateMixin
from ocr_engine.engine._recover import RecoverRequired, RecoveryBudget


class _RecoveryHarness(_OrchestrateMixin):
    def __init__(self, stages, fails_on_module=None, restart_ok=True):
        self._recovery_enabled = True
        self._recovery_budget = RecoveryBudget(min_interval_s=0.0)
        self._scene = "未分类"
        self._home_recover_failed = True
        self._module = "social"
        self._stages = list(stages)
        self.ran_startup = False
        self.restart_calls = 0
        self.restart_ok = bool(restart_ok)
        self.clear_calls = 0
        self._ocr_stat = _new_ocr_stat()
        self._last_dump = {}
        self._count_probes = {}
        self._buy_count = 0
        self._last_recover_reason = None
        self.config = {}
        self._fails_on_module = fails_on_module

    # 恢复依赖面
    def clear_blockers(self, max_rounds=2):
        self.clear_calls += 1
        return []

    def restart_app(self):
        self.restart_calls += 1
        return self.restart_ok

    def detect_startup_stage(self, img=None):
        if self._stages:
            item = self._stages.pop(0)
            return item if isinstance(item, tuple) else (item, [])
        return "need_restart", ["no-more-stage"]

    def run_steps(self, steps, indent=1):
        if self._fails_on_module:
            raise RecoverRequired("network_lost", "run_steps raises")
        self.ran_startup = True

    def _print_ocr_stat(self, mid):
        pass

    def _check_stop(self):
        pass


class RecoveryBudgetTests(unittest.TestCase):
    def test_module_and_round_limits(self):
        b = RecoveryBudget(max_per_round=2, max_per_module=1, min_interval_s=0)
        self.assertTrue(b.allow("social")[0])
        b.consume("social")
        self.assertFalse(b.allow("social")[0])
        self.assertTrue(b.allow("claim")[0])
        b.consume("claim")
        self.assertFalse(b.allow("daily")[0])   # 单轮上限 2 已到

    def test_interval_blocks_immediate_retry(self):
        b = RecoveryBudget(max_per_round=5, max_per_module=5, min_interval_s=60)
        self.assertTrue(b.allow("social")[0])
        b.consume("social")
        self.assertFalse(b.allow("claim")[0])


class _EnvFailHarness(_FlowExecMixin):
    def __init__(self, enabled):
        self._recovery_enabled = enabled
        self._env_fails = 0


class EnvFailureThresholdTests(unittest.TestCase):
    def test_two_env_failures_raise_in_daily(self):
        eng = _EnvFailHarness(enabled=True)
        eng._note_env_failure("ensure_home")       # 第 1 次只计数
        with self.assertRaises(RecoverRequired) as ctx:
            eng._note_env_failure("navigate:家族活动")   # 第 2 次升级恢复
        self.assertEqual(ctx.exception.reason, "environment_stuck")
    def test_single_failure_does_not_restart(self):
        eng = _EnvFailHarness(enabled=True)
        eng._note_env_failure("ensure_home")
        self.assertEqual(eng._env_fails, 1)

    def test_non_daily_only_counts(self):
        eng = _EnvFailHarness(enabled=False)
        eng._note_env_failure("ensure_home")
        eng._note_env_failure("navigate:家族活动")
        self.assertEqual(eng._env_fails, 2)


class RecoverFlowTests(unittest.TestCase):
    def tearDown(self):
        clear_stop()

    def test_in_game_skips_restart_and_startup(self):
        eng = _RecoveryHarness(["in_game"])
        exc = RecoverRequired("network_lost", "dialog")
        self.assertTrue(eng._recover_game("social", exc))
        self.assertEqual(eng.clear_calls, 1)
        self.assertFalse(eng.ran_startup)
        self.assertEqual(eng._recovery_budget.round_count, 1)

    def test_need_restart_runs_startup_chain(self):
        eng = _RecoveryHarness(["need_restart", "in_game"])
        self.assertTrue(eng._recover_game("social", RecoverRequired("network_lost")))
        self.assertTrue(eng.ran_startup)
        self.assertFalse(eng._home_recover_failed)
        self.assertIsNone(eng._scene)

    def test_startup_failure_returns_false(self):
        eng = _RecoveryHarness(["need_restart", "login"])
        self.assertFalse(eng._recover_game("social", RecoverRequired("network_lost")))

    def test_stop_prevents_recovery(self):
        eng = _RecoveryHarness(["in_game"])
        request_stop()
        self.assertFalse(eng._recover_game("social", RecoverRequired("network_lost")))
        self.assertEqual(eng.clear_calls, 0)
        self.assertEqual(eng._recovery_budget.round_count, 0)

    def test_second_recovery_for_same_module_blocked(self):
        eng = _RecoveryHarness(["in_game", "in_game"])
        self.assertTrue(eng._recover_game("social", RecoverRequired("network_lost")))
        self.assertFalse(eng._recover_game("social", RecoverRequired("network_lost")))

    def test_run_module_converts_recover_required(self):
        eng = _RecoveryHarness([], fails_on_module=True)
        eng._home_recover_failed = False   # 避免走归位失败短路分支
        module = {"id": "social", "flow": "flow_social.json",
                  "flow_data": {"steps": [{"type": "dummy"}]}, "on_fail": "skip"}
        self.assertEqual(eng.run_module(module, {}), "recover")
        self.assertEqual(eng._last_recover_reason.reason, "network_lost")


class HomeRecoveryUpgradeTests(unittest.TestCase):
    def test_home_flag_upgrades_fail_to_recover(self):
        eng = _RecoveryHarness([])
        eng._home_recover_failed = True
        res = eng._upgrade_home_recovery("social", "fail")
        self.assertEqual(res, "recover")
        self.assertEqual(eng._last_recover_reason.reason, "home_unreachable")

    def test_no_flag_keeps_result(self):
        eng = _RecoveryHarness([])
        eng._home_recover_failed = False
        self.assertEqual(eng._upgrade_home_recovery("social", "fail"), "fail")

    def test_existing_recover_reason_not_overwritten(self):
        eng = _RecoveryHarness([])
        eng._home_recover_failed = True
        eng._last_recover_reason = RecoverRequired("network_lost", "x")
        self.assertEqual(eng._upgrade_home_recovery("social", "recover"), "recover")
        self.assertEqual(eng._last_recover_reason.reason, "network_lost")


class ForcedRestartTests(unittest.TestCase):
    def tearDown(self):
        clear_stop()

    def test_home_unreachable_forces_restart_and_skips_l0(self):
        eng = _RecoveryHarness(["in_game"])
        self.assertTrue(eng._recover_game("social", RecoverRequired("home_unreachable")))
        self.assertEqual(eng.restart_calls, 1)
        self.assertEqual(eng.clear_calls, 0)   # 跳过轻量弹窗检查
        self.assertTrue(eng.ran_startup)       # 重启后仍走启动链

    def test_environment_stuck_forces_restart(self):
        eng = _RecoveryHarness(["in_game"])
        self.assertTrue(eng._recover_game("social", RecoverRequired("environment_stuck")))
        self.assertEqual(eng.restart_calls, 1)

    def test_network_lost_keeps_light_path(self):
        eng = _RecoveryHarness(["in_game"])
        self.assertTrue(eng._recover_game("social", RecoverRequired("network_lost")))
        self.assertEqual(eng.restart_calls, 0)
        self.assertEqual(eng.clear_calls, 1)
        self.assertFalse(eng.ran_startup)

    def test_restart_failure_aborts_recovery(self):
        eng = _RecoveryHarness(["in_game"], restart_ok=False)
        self.assertFalse(eng._recover_game("social", RecoverRequired("home_unreachable")))
        self.assertEqual(eng.restart_calls, 1)
        self.assertFalse(eng.ran_startup)


if __name__ == "__main__":
    unittest.main()
