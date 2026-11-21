# -*- coding: utf-8 -*-
"""claim_scroll 提前收敛（2026-11-21）：无新领取且任务名不变时不再空滚。"""
from __future__ import annotations

import unittest

from ocr_engine.engine._collect import _CollectMixin


class _FakeClaim(_CollectMixin):
    _module = "test"

    def __init__(self):
        self._last_dump = {}
        self.rounds = 0
        self.swipes = 0

    def _check_stop(self):
        pass

    def screenshot(self):
        return object()

    def _ocr_candidates(self, img, region_rel, need_refine=False):
        return [], None, None

    def click_abs(self, x, y):
        pass

    def reward_dialog(self, step):
        return True

    def _group_task_rows(self, blocks):
        self.rounds += 1
        return [("任务A", "0/1", None)]

    def _merge_rows(self, acc, rows):
        acc.extend(rows)

    def _write_collect(self, *args, **kwargs):
        pass

    def swipe_rel(self, *args, **kwargs):
        self.swipes += 1


class ClaimScrollEarlyStopTests(unittest.TestCase):
    def test_stops_after_two_no_claim_rounds(self):
        eng = _FakeClaim()
        _CollectMixin._claim_scroll(eng, {
            "label": "t",
            "row_pair": True,
            "scroll": {
                "swipe": [0.5, 0.6, 0.5, 0.3],
                "settle": 0,
                "max_rounds": 8,
            },
        })
        self.assertEqual(eng.rounds, 2)
        self.assertEqual(eng.swipes, 1)


if __name__ == "__main__":
    unittest.main()
