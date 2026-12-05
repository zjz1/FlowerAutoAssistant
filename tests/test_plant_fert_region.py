# -*- coding: utf-8 -*-
"""种植面板回读：肥力聚焦区优先（2026-12-02 实机 118 被整行 OCR 读成 18）。"""
from __future__ import annotations

import unittest
from unittest import mock

import plant
from tests.fake_engine import block


class _Eng:
    screen_w, screen_h = 1280, 720

    def screenshot(self):
        return object()


class FertReadTests(unittest.TestCase):
    def _run(self, region_map):
        def fake_fine(eng, region_rel, scale=2, img=None):
            return region_map.get(tuple(region_rel), [])

        with mock.patch.object(plant, "_fine_blocks", side_effect=fake_fine):
            return plant.read_panel_info(_Eng())

    def test_focused_region_preferred_over_merged_status(self):
        # 宽状态区把整行读成 "…肥力值：18/118…"（实机误读）; 聚焦区能正确读 118/118
        info = self._run({
            tuple(plant.PLANT_STATUS_REGION): [
                block("当前为晴天9℃-12℃（肥力值：18/118）（", 704, 90)],
            tuple(plant.PLANT_FERT_REGION): [
                block("肥力值", 760, 100), block("118/118", 822, 102)],
            tuple(plant.PLANT_SELECTED_REGION): [
                block("当前已选：0/0", 313, 645)],
        })
        self.assertEqual((info["fertility_remaining"], info["fertility_total"]), (118, 118))
        self.assertEqual((info["selected_count"], info["plantable_total"]), (0, 0))
        self.assertEqual(info["weather"], "晴天")

    def test_fallback_to_status_when_focused_missing(self):
        # 聚焦区没读到（界面变体/裁片失败）时回退宽区, 保持旧行为
        info = self._run({
            tuple(plant.PLANT_STATUS_REGION): [block("肥力值：18/118", 800, 100)],
            tuple(plant.PLANT_FERT_REGION): [],
            tuple(plant.PLANT_SELECTED_REGION): [block("当前已选：0/0", 313, 645)],
        })
        self.assertEqual((info["fertility_remaining"], info["fertility_total"]), (18, 118))


if __name__ == "__main__":
    unittest.main()
