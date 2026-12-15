# -*- coding: utf-8 -*-
"""F2(2026-12-15): click_row_button 的 start_direction 参数与 baobao 链方向断言。

依据 12-14 日志：daily.baobao 链在重开手账后执行，手账位于列表上段；原实现固定
`direction = -1`（先向上翻），撞边后只剩 2 轮向下，`max_rounds=8` 未到目标行即
`required` 抛 BranchAborted 判模块软失败。新增 `start_direction` 允许流程声明
「先向下翻」，缺省仍为 -1（原行为不变）。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from ocr_engine.engine._collect import _CollectMixin


class _Stub(_CollectMixin):
    """最小桩：记录滑动方向，不连 ADB/OCR。"""

    def __init__(self):
        self.screen_w = 1280
        self.screen_h = 720
        self.swipes = []
        self._module = "test"

    def _check_stop(self):
        return None

    def screenshot(self):
        return object()   # 非 None 即可

    def _ocr_frame(self, img, need_split=False):
        return [], []

    def _group_task_rows(self, blocks):
        return []   # 永远找不到行，观察翻页方向

    def swipe_rel(self, sx1, sy1, sx2, sy2, duration_ms=700):
        self.swipes.append((sx1, sy1, sx2, sy2))

    def dump_full_frame(self, tag, img=None):
        return None


class StartDirectionTests(unittest.TestCase):
    def test_default_direction_is_up(self):
        """缺省 start_direction → 首轮为向上翻（sy2 > sy1：从下往上滑，把内容向上推）。"""
        stub = _Stub()
        step = {"type": "click_row_button", "keywords": ["照顾小花宝"],
                "text": ["前往"], "max_rounds": 2, "settle": 0.01}
        stub.click_row_button(step, indent=0)
        self.assertTrue(stub.swipes, "未发生滑动")
        sx1, sy1, sx2, sy2 = stub.swipes[0]
        self.assertGreater(sy2, sy1, "缺省应先向上翻（sy2 > sy1：手指从下往上滑）")

    def test_start_direction_1_flips_down(self):
        """start_direction=1 → 首轮为向下翻（sy2 < sy1：从上往下滑，把内容向下拉）。"""
        stub = _Stub()
        step = {"type": "click_row_button", "keywords": ["照顾小花宝"],
                "text": ["前往"], "start_direction": 1,
                "max_rounds": 2, "settle": 0.01}
        stub.click_row_button(step, indent=0)
        self.assertTrue(stub.swipes, "未发生滑动")
        sx1, sy1, sx2, sy2 = stub.swipes[0]
        self.assertLess(sy2, sy1, "start_direction=1 应先向下翻（sy2 < sy1：手指从上往下滑）")

    def test_baobao_chain_declares_start_direction(self):
        """flows/flow_daily_task.json 的 baobao 链 click_row_button 必须 start_direction=1 且 max_rounds>=10。"""
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_daily_task.json"
        flow = json.loads(p.read_text(encoding="utf-8"))

        def walk(seq):
            for s in seq:
                if isinstance(s, dict):
                    yield s
                    for k in ("then", "else"):
                        if isinstance(s.get(k), list):
                            yield from walk(s[k])

        found = [s for s in walk(flow["steps"])
                 if s.get("type") == "click_row_button"
                 and "照顾小花宝" in (s.get("keywords") or [])]
        self.assertTrue(found, "未找到 baobao 链的 click_row_button")
        s = found[0]
        self.assertEqual(s.get("start_direction"), 1)
        self.assertGreaterEqual(int(s.get("max_rounds", 0)), 10)
        self.assertTrue(s.get("required"))


if __name__ == "__main__":
    unittest.main()
