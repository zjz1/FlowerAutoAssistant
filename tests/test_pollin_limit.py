# -*- coding: utf-8 -*-
"""好友采粉上限 pollin_max（2026-12-03）。

口径：密友+好友合计成功次数；空=无上限；达到后停止采粉并回自己家园。
"""
from __future__ import annotations

import unittest
from unittest import mock

import pollin.runner as runner
from app.config_service import _apply_config_key
from config.schema import (CONFIG_KEYS, CONFIG_SCHEMA_VERSION, DEFAULTS,
                           EXAMPLE_ORDER, MODULE_SETTINGS)


class ParseLimitTests(unittest.TestCase):
    def test_empty_is_unlimited(self):
        for raw in ("", "   ", None):
            self.assertIsNone(runner.parse_collect_limit(raw))

    def test_positive_int(self):
        self.assertEqual(runner.parse_collect_limit("5"), 5)
        self.assertEqual(runner.parse_collect_limit(" 5 "), 5)

    def test_invalid_or_zero_is_unlimited(self):
        for raw in ("abc", "0", "-3", "1.5"):
            self.assertIsNone(runner.parse_collect_limit(raw))


class RunFriendPollinBudgetTests(unittest.TestCase):
    def _run(self, cfg, side_effect, **kw):
        eng = type("_Eng", (), {"config": cfg})()
        with mock.patch.object(runner, "run_category", side_effect=side_effect) as rc, \
                mock.patch.object(runner, "ensure_home", return_value=True) as eh:
            summary = runner.run_friend_pollin(eng, **kw)
        return summary, rc, eh

    def test_total_budget_across_categories(self):
        summary, rc, eh = self._run({"pollin_max": "5"}, [3, 2])
        self.assertEqual(summary, {"密友": 3, "好友": 2, "_home_ok": True})
        self.assertEqual([c.kwargs.get("max_collect") for c in rc.call_args_list], [5, 2])
        self.assertEqual(eh.call_count, 2)   # 开头 + 收尾各一次

    def test_limit_hit_in_first_category_skips_second(self):
        summary, rc, _ = self._run({"pollin_max": "5"}, [5])
        self.assertEqual(summary, {"密友": 5, "_home_ok": True})
        self.assertEqual(rc.call_count, 1)

    def test_empty_config_is_unlimited(self):
        summary, rc, _ = self._run({"pollin_max": ""}, [1, 1])
        self.assertEqual(summary, {"密友": 1, "好友": 1, "_home_ok": True})
        self.assertEqual([c.kwargs.get("max_collect") for c in rc.call_args_list],
                         [None, None])

    def test_explicit_param_overrides_config(self):
        _, rc, _ = self._run({"pollin_max": "9"}, [2], max_collect=2)
        self.assertEqual(rc.call_args.kwargs.get("max_collect"), 2)


class RunCategoryLimitTests(unittest.TestCase):
    def test_stops_after_budget_and_skips_remedy(self):
        eng = mock.Mock()
        marks = [(987, 196), (987, 293), (987, 391)]
        with mock.patch.object(runner, "open_friend_list", return_value=True), \
                mock.patch.object(runner, "switch_tab", return_value=True), \
                mock.patch.object(runner, "read_total", return_value=1), \
                mock.patch.object(runner, "in_list", return_value=True), \
                mock.patch.object(runner, "goto_page", return_value=True), \
                mock.patch.object(runner, "scan_marks", return_value=marks), \
                mock.patch.object(runner, "slot_of", side_effect=[1, 2, 3]), \
                mock.patch.object(runner, "collect_one", return_value="ok") as co, \
                mock.patch.object(runner, "_rescan_skip_failed") as rescan:
            n = runner.run_category(eng, "好友", max_collect=2)
        self.assertEqual(n, 2)
        self.assertEqual(co.call_count, 2)
        rescan.assert_not_called()          # 达上限立即返回, 不进底行补救
        eng.swipe_rel.assert_not_called()


class PollinMaxConfigTests(unittest.TestCase):
    def _apply(self, value):
        eng = type("_E", (), {})()
        eng.config = {}

        def _update(**kw):
            eng.config.update(kw)
            return eng.config
        eng.update_config = _update
        return _apply_config_key(eng, "pollin_max", CONFIG_KEYS["pollin_max"], value), eng

    def test_empty_and_positive_accepted(self):
        err, eng = self._apply("")
        self.assertIsNone(err)
        self.assertEqual(eng.config["pollin_max"], "")
        err, eng = self._apply(" 5 ")
        self.assertIsNone(err)
        self.assertEqual(eng.config["pollin_max"], "5")

    def test_invalid_rejected(self):
        for value in ("abc", "0", "-1", "1.5"):
            err, eng = self._apply(value)
            self.assertEqual(err, "采粉上限须为空或正整数")
            self.assertNotIn("pollin_max", eng.config)

    def test_schema_wiring(self):
        self.assertEqual(CONFIG_SCHEMA_VERSION, 4)
        self.assertEqual(DEFAULTS["pollin_max"], "")
        self.assertIn("pollin_max", EXAMPLE_ORDER)
        self.assertIn("pollin_max", MODULE_SETTINGS["social"])
        self.assertTrue(set(CONFIG_KEYS["pollin_max"]) <= {"type", "meta", "meta_default"})


if __name__ == "__main__":
    unittest.main()
