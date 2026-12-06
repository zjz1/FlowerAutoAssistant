# -*- coding: utf-8 -*-
"""仙豆任务完成态回归（2026-12-05 实机取证）。

实机证据（debug/maafw.log, Px40528）：
  17:19:18 点击每日任务第二行「领取」(1031,325) → 17:19:38 点击「恭喜获得」(639,171)，
  说明 3/3 后领取链路正常；12-05 的“卡住”实为 OCR 慢 + 管道日志块缓冲（见 PROGRESS 2026-12-06）。
本测试钉住两条完成态出口，防止再出现“任务 3/3 后仍空转/轮询”。
"""
from __future__ import annotations

import unittest
from unittest import mock

import numpy as np

import fairyland
from tests.fake_engine import block


class _BeanFake:
    screen_w, screen_h = 1280, 720
    config: dict = {}

    def __init__(self, blocks, img=None):
        self.blocks = blocks
        self.img = img
        self.calls = []

    def ocr_blocks(self, img=None, region_rel=None):
        return list(self.blocks)

    def screenshot(self):
        return self.img

    def click_text(self, texts, **kw):
        self.calls.append(("click_text", tuple(texts)))
        return True

    def click_abs(self, x, y):
        self.calls.append(("click_abs", int(x), int(y)))

    def close_dialog(self):
        self.calls.append(("close_dialog",))


def _green_img(w=1280, h=720):
    """纯绿底片：按钮底色判据 HSV S=255 -> 可点。"""
    img = np.zeros((h, w, 3), dtype=np.uint8)
    img[:, :] = (0, 255, 0)
    return img


class BeanTaskTests(unittest.TestCase):
    def _run(self, eng):
        with mock.patch.object(fairyland.time, "sleep", return_value=None):
            return fairyland._handle_bean(eng)

    def test_completed_without_button_skips_immediately(self):
        """3/3 且行内无「领取」(已领/打勾) -> 直接跳过, 不点击、不等待。"""
        eng = _BeanFake([
            block("园艺店仙豆兑换花种3次", 500, 360),
            block("3/3", 300, 368),
        ])
        self.assertTrue(self._run(eng))
        self.assertFalse(any(c[0] == "click_abs" for c in eng.calls))

    def test_completed_with_claim_button_claims_once(self):
        """3/3 且「领取」可点 -> 只点一次领取并关奖励弹窗。"""
        eng = _BeanFake([
            block("园艺店仙豆兑换花种3次", 500, 360),
            block("3/3", 300, 368),
            block("领取", 1031, 325),
            block("恭喜获得", 639, 171),
        ], img=_green_img())
        with mock.patch.object(fairyland, "_reward_wait", return_value=[{"text": "恭喜获得"}]):
            self.assertTrue(self._run(eng))
        clicks = [c for c in eng.calls if c[0] == "click_abs"]
        self.assertEqual(clicks, [("click_abs", 1031, 325)])


if __name__ == "__main__":
    unittest.main()
