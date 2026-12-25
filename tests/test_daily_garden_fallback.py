# -*- coding: utf-8 -*-
"""D22(2026-12-25 用户裁定): daily 归位兜底回归 + 编排层 daily 豁免。

覆盖:
  1) `ensure_garden_fallback`: 在花园即成功(自己/好友同等) / 关闭候选后进花园 /
     无候选连续 2 次如实放弃且**零点击**(不盲点、不做导航) / 轮数用尽如实 False;
  2) `_step_ensure_home`: `mode=garden_fallback` 走兜底回归, 失败**不** report_failure、
     **不** guard_recover_blockers、**不** _note_env_failure; 默认模式行为不变;
  3) `_upgrade_home_recovery`: daily 不升级环境恢复, 其它模块照旧;
  4) `flow_daily_task.json`: 全部 ensure_home 步骤带 `mode=garden_fallback`。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest import mock

from pollin import navigation as nav
from ocr_engine.engine._steps import _StepHandlersMixin
from ocr_engine.engine._orchestrate import _OrchestrateMixin

ROOT = Path(__file__).resolve().parents[1]


class _StubEngine:
    """最小引擎桩: 只实现 ensure_garden_fallback 走到的公有口。"""

    def __init__(self, garden_seq, anchor=False, tpl_hit=None):
        self._garden_seq = list(garden_seq)   # 每轮 in_garden(家园界面) 的判定结果
        self._anchor = anchor
        self._tpl_hit = tpl_hit
        self.clicks = []
        self.scenes = []
        self.dialog_calls = []

    def screenshot(self):
        return object()

    def judge_scene(self, name, img=None, quiet=False):
        if name == "家园界面":
            return self._garden_seq.pop(0) if self._garden_seq else False
        return False

    def close_dialog(self, only_types=None):
        self.dialog_calls.append(only_types)
        return self._anchor

    def locate_template(self, tpl, img=None, threshold=0.8, region_rel=None, **kw):
        if self._tpl_hit and tpl == self._tpl_hit:
            class _P:
                x, y = 100, 50
            return _P()
        return None

    def click_abs(self, x, y):
        self.clicks.append((x, y))

    def set_scene(self, name):
        self.scenes.append(name)


class GardenFallbackTests(unittest.TestCase):
    def setUp(self):
        self._patches = [
            mock.patch.object(nav, "stop_requested", return_value=False),
            mock.patch.object(nav, "click_top_right_close", return_value=False),
            mock.patch.object(nav, "save_escape_evidence", lambda eng, tag: None),
        ]
        for p in self._patches:
            p.start()
            self.addCleanup(p.stop)

    def test_in_garden_immediate_ok(self):
        eng = _StubEngine([True])
        with mock.patch.object(nav, "wait_screen_change", return_value=True):
            self.assertTrue(nav.ensure_garden_fallback(eng))
        self.assertEqual(eng.clicks, [], "已在花园时必须零点击")
        self.assertEqual(eng.scenes, ["家园主界面"])

    def test_anchor_close_then_garden(self):
        eng = _StubEngine([False, True], anchor=True)
        with mock.patch.object(nav, "wait_screen_change", return_value=True):
            self.assertTrue(nav.ensure_garden_fallback(eng))
        self.assertEqual(eng.dialog_calls, [["anchor_color"]], "只走锚点档(须读到面板标题)")

    def test_no_candidate_gives_up_without_click(self):
        eng = _StubEngine([False, False, False, False])
        with mock.patch.object(nav, "wait_screen_change", return_value=False):
            self.assertFalse(nav.ensure_garden_fallback(eng, rounds=4))
        self.assertEqual(eng.clicks, [], "无可用关闭候选时不得盲点 / 不得做导航")
        self.assertEqual(eng.scenes, [])

    def test_rounds_exhausted_returns_false(self):
        eng = _StubEngine([False] * 5, anchor=True)
        with mock.patch.object(nav, "wait_screen_change", return_value=True):
            self.assertFalse(nav.ensure_garden_fallback(eng, rounds=2))
        self.assertEqual(eng.scenes, [], "未进入花园不得 set_scene 假装成功")


class _StepStub(_StepHandlersMixin):
    def __init__(self):
        self._module = "daily"
        self.env_calls = []

    def guard_recover_blockers(self, what):
        self.env_calls.append("guard:" + str(what))

    def _note_env_failure(self, what):
        self.env_calls.append(str(what))


class StepModeTests(unittest.TestCase):
    def test_garden_fallback_mode_no_failure_report(self):
        eng = _StepStub()
        with mock.patch("pollin.ensure_garden_fallback", return_value=False) as fb, \
                mock.patch("ocr_engine.engine._steps.report_failure") as rf:
            eng._step_ensure_home({"type": "ensure_home", "mode": "garden_fallback",
                                   "delay": 0}, [], "", "")
        self.assertTrue(fb.called)
        rf.assert_not_called()
        self.assertEqual(eng.env_calls, [], "兜底回归失败不得升级恢复 / 不得记失败")

    def test_default_mode_unchanged(self):
        eng = _StepStub()
        with mock.patch("pollin.ensure_home", return_value=False), \
                mock.patch("ocr_engine.engine._steps.report_failure") as rf:
            eng._step_ensure_home({"type": "ensure_home", "delay": 0}, [], "", "")
        rf.assert_called_once()
        self.assertEqual(eng.env_calls, ["guard:ensure_home", "ensure_home"])


class _OrchStub(_OrchestrateMixin):
    def __init__(self, failed=True):
        self._home_recover_failed = failed
        self._last_recover_reason = None


class OrchestrateDailyTests(unittest.TestCase):
    def test_daily_not_upgraded(self):
        eng = _OrchStub(True)
        self.assertEqual(eng._upgrade_home_recovery("daily", "ok"), "ok")
        self.assertIsNone(eng._last_recover_reason)

    def test_other_module_still_upgraded(self):
        eng = _OrchStub(True)
        self.assertEqual(eng._upgrade_home_recovery("claim", "ok"), "recover")
        self.assertIsNotNone(eng._last_recover_reason)


class FlowModeTests(unittest.TestCase):
    def test_all_daily_ensure_home_have_mode(self):
        data = json.loads((ROOT / "flows" / "flow_daily_task.json").read_text(encoding="utf-8"))
        found = []

        def walk(node):
            if isinstance(node, dict):
                if node.get("type") == "ensure_home":
                    found.append(node.get("mode"))
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        walk(data)
        self.assertTrue(found, "daily 流程应含 ensure_home 步骤")
        self.assertEqual(set(found), {"garden_fallback"})


if __name__ == "__main__":
    unittest.main()
