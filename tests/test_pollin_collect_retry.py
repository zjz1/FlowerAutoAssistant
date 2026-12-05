# -*- coding: utf-8 -*-
"""采粉点击被吞后的重扫兜底（2026-12-02）。

实机证据：11-29 日志 L655-677 / L964-986 两个槽位连续 3 次同坐标点击仍停在好友列表；
本用例校验兜底会用重扫到的最近标记重新计算家园图标坐标，且只点一次。
"""
from __future__ import annotations

import unittest
from unittest import mock

from pollin import collect as collect_mod


class _FakeEng:
    screen_w = 1280
    screen_h = 720

    def __init__(self):
        self.clicks = []

    def screenshot(self):
        return object()

    def click_abs(self, x, y):
        self.clicks.append((int(x), int(y)))


class RetryWithFreshMarkTests(unittest.TestCase):
    def test_uses_nearest_fresh_mark_and_clicks_once(self):
        eng = _FakeEng()
        with mock.patch.object(collect_mod, "in_list", return_value=True), \
             mock.patch.object(collect_mod, "scan_marks", return_value=[(987, 196)]), \
             mock.patch.object(collect_mod, "wait_stable"), \
             mock.patch.object(collect_mod, "wait_enter_garden", return_value=True):
            ok = collect_mod._retry_with_fresh_mark(eng, 987, 196)
        self.assertTrue(ok)
        # HOUSE_DX_REL=-0.0172*1280=-22, HOUSE_DY_REL=0.0417*720=30
        self.assertEqual(eng.clicks, [(965, 226)])

    def test_no_near_mark_does_not_click(self):
        eng = _FakeEng()
        with mock.patch.object(collect_mod, "in_list", return_value=True), \
             mock.patch.object(collect_mod, "scan_marks", return_value=[(200, 500)]), \
             mock.patch.object(collect_mod, "wait_stable"), \
             mock.patch.object(collect_mod, "wait_enter_garden", return_value=True):
            self.assertFalse(collect_mod._retry_with_fresh_mark(eng, 987, 196))
        self.assertEqual(eng.clicks, [])

    def test_not_in_list_skips_rescan(self):
        eng = _FakeEng()
        with mock.patch.object(collect_mod, "in_list", return_value=False), \
             mock.patch.object(collect_mod, "scan_marks") as scan:
            self.assertFalse(collect_mod._retry_with_fresh_mark(eng, 987, 196))
        scan.assert_not_called()
        self.assertEqual(eng.clicks, [])


if __name__ == "__main__":
    unittest.main()
