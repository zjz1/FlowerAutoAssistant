# -*- coding: utf-8 -*-
"""按钮底色判据 if_enabled（2026-12-02）。

灰底(低饱和) = 不可领/未达时长；亮底(高饱和) = 可点。
锁：可点时进 then；灰底/定位失败时不执行 then（防空点与 required 误报）。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np

from ocr_engine import OCREngine
from tests.fake_engine import point


class _ColorFake(OCREngine):
    def __init__(self, sat):
        self.screen_w, self.screen_h = 1280, 720
        self.config = {}
        # 造一张纯色图: S=sat
        hsv = np.zeros((720, 1280, 3), dtype=np.uint8)
        hsv[:, :, 0] = 30
        hsv[:, :, 1] = sat
        hsv[:, :, 2] = 200
        import cv2
        self._img = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

    def screenshot(self):
        return self._img

    def locate(self, texts, **kwargs):
        return point(640, 600)


class IfEnabledTests(unittest.TestCase):
    def test_bright_button_enabled(self):
        self.assertTrue(_ColorFake(sat=120).button_enabled(["领取"]))

    def test_gray_button_disabled(self):
        self.assertFalse(_ColorFake(sat=5).button_enabled(["领取"]))

    def test_locate_fail_is_disabled(self):
        eng = _ColorFake(sat=120)
        eng.locate = lambda *a, **k: None
        self.assertFalse(eng.button_enabled(["领取"]))


class ClaimFlowGrayGuardTests(unittest.TestCase):
    def test_party_claim_wrapped_by_if_enabled(self):
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_claim.json"
        d = json.loads(p.read_text(encoding="utf-8"))

        def walk(steps):
            for s in steps:
                if not isinstance(s, dict):
                    continue
                yield s
                for k in ("then", "else", "do", "fail_do"):
                    if isinstance(s.get(k), list):
                        yield from walk(s[k])

        target = next(s for s in walk(d["steps"])
                      if s.get("type") == "loop_text" and s.get("text") == ["领取"])
        do = target["do"]
        self.assertEqual([x.get("type") for x in do], ["if_enabled"])
        inner = [x.get("type") for x in do[0]["then"]]
        self.assertEqual(inner, ["click_text", "sleep", "reward_dialog"])


if __name__ == "__main__":
    unittest.main()
