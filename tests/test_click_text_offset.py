# -*- coding: utf-8 -*-
"""click_text offset_rel（2026-12-06 更多活动卡片）。

实机：更多活动页卡片标题在卡片顶部，标题栏不是热区，需点标题下方约 0.25 屏高的插图。
本测试钉住 offset_rel 的比例换算与默认零行为变化。
"""
from __future__ import annotations

import unittest

from ocr_engine import OCREngine
from ocr_engine._geometry import Point


class _ClickFake(OCREngine):
    screen_w, screen_h = 1280, 720

    def __init__(self, x=100, y=100):
        self.config = {}
        self._pt = Point(x, y, 1280, 720)
        self.clicks = []
        self._last_locate_source = "none"
        self._step_category = None

    def _take_guard_point(self, *a, **kw):
        return None

    def locate(self, kws, **kw):
        return self._pt

    def click_abs(self, x, y):
        self.clicks.append((int(x), int(y)))

    def _log_click(self, *a, **kw):
        pass

    def _finish_click(self, *a, **kw):
        return True

    def dump_full_frame(self, *a, **kw):
        pass


class ClickTextOffsetTests(unittest.TestCase):
    def test_offset_applied_after_ocr_hit(self):
        eng = _ClickFake()
        self.assertTrue(eng.click_text(["花仙乐园"], min_score=0.3, no_fallback=True,
                                       offset_rel=[0.0, 0.25]))
        self.assertEqual(eng.clicks, [(100, 280)])      # +0.25*720 = +180

    def test_zero_offset_keeps_ocr_point(self):
        eng = _ClickFake()
        self.assertTrue(eng.click_text(["花仙乐园"], min_score=0.3, no_fallback=True,
                                       offset_rel=[0.0, 0.0]))
        self.assertEqual(eng.clicks, [(100, 100)])

    def test_no_offset_keeps_original_behavior(self):
        eng = _ClickFake()
        self.assertTrue(eng.click_text(["花仙乐园"], min_score=0.3, no_fallback=True))
        self.assertEqual(eng.clicks, [(100, 100)])

    def test_step_wires_offset_rel(self):
        eng = _ClickFake()
        eng._step_click_text({"type": "click_text", "text": ["花仙乐园"],
                              "min_score": 0.3, "no_fallback": True,
                              "offset_rel": [0.0, 0.25], "delay": 0},
                             ["花仙乐园"], "", 0)
        self.assertEqual(eng.clicks, [(100, 280)])


if __name__ == "__main__":
    unittest.main()
