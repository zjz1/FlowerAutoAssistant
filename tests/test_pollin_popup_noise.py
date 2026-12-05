# -*- coding: utf-8 -*-
"""采粉「没有花粉」弹窗：例行负判定应静默（2026-12-02 日志 22 次 MISS 刷屏）。"""
from __future__ import annotations

import unittest
from unittest import mock

import pollin.popups as popups


class _Eng:
    def screenshot(self):
        return object()


class NoPollenNoiseTests(unittest.TestCase):
    def test_confirm_probe_passes_log_miss_false(self):
        eng = _Eng()
        with mock.patch.object(popups, "has", return_value=False) as h:
            self.assertFalse(popups.no_pollen_popup(eng))
        self.assertTrue(h.called)
        self.assertIs(h.call_args.kwargs.get("log_miss"), False)


if __name__ == "__main__":
    unittest.main()
