# -*- coding: utf-8 -*-
"""收获-爱心地确认弹窗（2026-12-02）。

爱心地花朵与普通花朵在授粉面板无差异，不做单独识别；本用例只锁住
「点收取」的前置条件与「不盲点」两条既有正确行为。
"""
from __future__ import annotations

import unittest
from unittest import mock

import plant
from tests.fake_engine import block


class _ConfirmFake:
    screen_w = 1280
    screen_h = 720

    def __init__(self, blocks):
        self._blocks = blocks
        self.clicks = []
        self.config = {}

    def screenshot(self):
        return object()

    def ocr_blocks(self, img=None, region_rel=None):
        return list(self._blocks)

    def click_abs(self, x, y):
        self.clicks.append((int(x), int(y)))


class HeartConfirmTests(unittest.TestCase):
    @mock.patch("plant.time.sleep", return_value=None)
    def test_confirm_clicks_shouqu(self, _sleep):
        eng = _ConfirmFake([
            block("是否同时收获爱心地的花朵？", 640, 300),
            block("不收取", 500, 470),
            block("收取", 780, 470),
        ])
        result = plant._wait_harvest_result(eng, timeout=1.0, allow_note="白色桃花")
        # 点完「收取」后弹窗消失、无奖励 → 超时返回 None；关键是没有误点「不收取」
        self.assertIn((780, 470), eng.clicks)
        self.assertNotIn((500, 470), eng.clicks)
        self.assertIsNone(result)

    @mock.patch("plant.time.sleep", return_value=None)
    def test_only_not_shouqu_never_blind_clicks(self, _sleep):
        eng = _ConfirmFake([
            block("是否同时收获爱心地的花朵？", 640, 300),
            block("不收取", 640, 470),
        ])
        self.assertIsNone(plant._wait_harvest_result(eng, timeout=0.6, allow_note="白色桃花"))
        self.assertEqual(eng.clicks, [])   # 只有「不收取」时不得盲点任何位置


class ProtectedPendingTests(unittest.TestCase):
    def test_protected_pending_blocks_harvest(self):
        ok, protected = plant.decide_harvest(
            {"白色桃花", "紫色康乃馨"}, {"白色桃花", "粉色桃花"})
        self.assertFalse(ok)
        self.assertEqual(protected, ["紫色康乃馨"])

    def test_all_allowed_permits_harvest(self):
        ok, protected = plant.decide_harvest({"白色桃花"}, {"白色桃花", "粉色桃花"})
        self.assertTrue(ok)
        self.assertEqual(protected, [])


if __name__ == "__main__":
    unittest.main()
