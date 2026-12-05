# -*- coding: utf-8 -*-
"""挂机模块 party_remain（2026-12-02 实机修正版）。

逐档判状态: 黄钮「领取」=已解锁未领取 / 粉色对勾=已领取 / 灰钮=未解锁。
已解锁档数 = 黄钮 + 已领取 → 已在线 = 最高档阈值 → 剩余 = 90 − 阈值（宁多勿欠）。
另锁：面板未就绪/截图失败时保守按需挂机 90 分钟；满档时二次复核。
"""
from __future__ import annotations

import unittest

from ocr_engine import OCREngine

TIERS = [1, 5, 15, 30, 60, 90]


class _PartyFake(OCREngine):
    """只覆盖截图/OCR 定位，不连 ADB。"""

    def __init__(self, states=None, second_states=None):
        self.screen_w, self.screen_h = 1280, 720
        self._states = states
        self._second = second_states
        self._calls = 0
        self.config = {}

    def screenshot(self):
        return object()

    def _party_slot_states(self, img, tiers):
        self._calls += 1
        return self._states if self._calls == 1 else self._second


class PartyRemainTests(unittest.TestCase):
    def _run(self, **kw):
        step = {"type": "party_remain", "tiers": TIERS, "target_minutes": 90}
        return _PartyFake(**kw).eval_party_remain(step)

    def test_mapping_table(self):
        # 状态序列(与 tiers 对齐), 期望(未解锁档数, 已在线, 剩余)
        cases = [
            (["gray"] * 6, (6, 0, 90)),
            (["yellow"] + ["gray"] * 5, (5, 1, 89)),
            (["yellow", "yellow"] + ["gray"] * 4, (4, 5, 85)),
            (["claimed", "yellow"] + ["gray"] * 4, (4, 5, 85)),
            (["yellow"] * 3 + ["gray"] * 3, (3, 15, 75)),
            (["yellow"] * 4 + ["gray"] * 2, (2, 30, 60)),
            (["yellow"] * 5 + ["gray"], (1, 60, 30)),
            (["yellow"] * 6, (0, 90, 0)),
        ]
        for states, want in cases:
            with self.subTest(states=states):
                self.assertEqual(self._run(states=states), want)

    def test_all_claimed_means_done(self):
        # claim 模块先跑完的常见终态: 六档全是对勾
        self.assertEqual(self._run(states=["claimed"] * 6), (0, 90, 0))

    def test_partial_claimed_counts_unlocked(self):
        # 1 已领取 + 1 黄钮 + 4 灰 = 已解锁 2 档(5 分钟) -> 还差 85
        states = ["claimed", "yellow"] + ["gray"] * 4
        self.assertEqual(self._run(states=states), (4, 5, 85))

    def test_panel_not_ready_is_conservative(self):
        self.assertEqual(self._run(states=None), (-1, 0, 90))

    def test_unknown_state_treated_as_locked(self):
        states = ["unknown", "yellow"] + ["gray"] * 4
        self.assertEqual(self._run(states=states), (5, 1, 89))

    def test_full_double_checked(self):
        # 首次判满、二次复核发现只解锁 3 档 -> 以二次为准(防单帧误判已满)
        self.assertEqual(
            self._run(states=["yellow"] * 6, second_states=["yellow"] * 3 + ["gray"] * 3),
            (3, 15, 75))


class PartySlotStateTests(unittest.TestCase):
    """用合成色块锁定 _party_slot_state 的黄/粉/灰判据（实机校准值）。"""

    def _img_with(self, hsv_center):
        import cv2
        import numpy as np
        img = np.zeros((720, 1280, 3), dtype=np.uint8)
        img[:] = (60, 20, 40)  # 深色背景, 不含黄/粉
        patch = np.zeros((44, 110, 3), dtype=np.uint8)
        patch[:] = hsv_center
        img[335 - 22:335 + 22, 352 - 55:352 + 55] = cv2.cvtColor(
            patch, cv2.COLOR_HSV2BGR)
        return img

    def test_yellow_button(self):
        eng = _PartyFake()
        self.assertEqual(eng._party_slot_state(self._img_with((20, 118, 246)), 352, 335),
                         "yellow")

    def test_claimed_checkmark(self):
        eng = _PartyFake()
        self.assertEqual(eng._party_slot_state(self._img_with((162, 103, 224)), 352, 335),
                         "claimed")

    def test_gray_button(self):
        eng = _PartyFake()
        self.assertEqual(eng._party_slot_state(self._img_with((0, 10, 150)), 352, 335),
                         "gray")


class PartyFlowShapeTests(unittest.TestCase):
    def test_idle_flow_uses_party_remain(self):
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_idle.json"
        flow = json.loads(p.read_text(encoding="utf-8"))

        def walk(steps):
            for s in steps:
                if not isinstance(s, dict):
                    continue
                yield s
                for k in ("then", "else"):
                    if isinstance(s.get(k), list):
                        yield from walk(s[k])

        types = [s.get("type") for s in walk(flow["steps"])]
        self.assertIn("party_remain", types)
        self.assertIn("navigate", types)
        self.assertEqual(flow.get("status"), "active")

    def test_idle_flow_drops_old_gray_params(self):
        # 旧口径(s_gray_max/area_min/area_max 数奶白块)已被实机证伪, 不得回流
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_idle.json"
        text = p.read_text(encoding="utf-8")
        for k in ("s_gray_max", "area_min", "area_max"):
            self.assertNotIn(k, text)

    def test_idle_flow_skips_enter_when_panel_open(self):
        # 2026-12-02 实机: 子面板开着时左侧导航被盖, navigate 必 MISS -> 先判「1分钟在线礼包」
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_idle.json"
        flow = json.loads(p.read_text(encoding="utf-8"))
        first = flow["steps"][0]
        self.assertEqual(first.get("type"), "if_text")
        self.assertIn("1分钟在线礼包", first.get("text"))
        self.assertIn("navigate", [s.get("type") for s in first["else"]])

    def test_idle_exit_closes_panels_before_home(self):
        # 已满 90 分钟: 必须先关子面板+主面板, 再 ensure_home(实机 ensure_home 关不掉该面板)
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_idle.json"
        flow = json.loads(p.read_text(encoding="utf-8"))
        pr = next(s for s in flow["steps"] if s.get("type") == "party_remain")
        types = [s.get("type") for s in pr["else"] if isinstance(s, dict)]
        self.assertEqual(types[-1], "ensure_home")
        self.assertIn("close_dialog", types)
        self.assertIn("click_template", types)
        self.assertLess(types.index("close_dialog"), types.index("click_template"))
        self.assertLess(types.index("click_template"), types.index("ensure_home"))

    def test_close_registry_has_party_subpanel_anchor(self):
        # 子面板关闭依赖关闭注册表数据项(锚点「1分钟在线礼包」+ 粉色✕)
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "data" / "close_buttons.json"
        entries = json.loads(p.read_text(encoding="utf-8"))
        hit = next((e for e in entries if e.get("anchor") == "1分钟在线礼包"), None)
        self.assertIsNotNone(hit, "close_buttons.json 缺少派对时长礼包子面板关闭项")
        self.assertEqual(hit.get("type"), "anchor_color")
        self.assertLessEqual(hit["color"]["area_min"], 300)


if __name__ == "__main__":
    unittest.main()
