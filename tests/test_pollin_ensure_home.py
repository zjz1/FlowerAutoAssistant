# -*- coding: utf-8 -*-
"""ensure_home 通用户外兜底（2026-11-22）：底栏「家园」按钮优先于未识别场景关闭。"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from pollin import navigation as nav
from ocr_engine import OCREngine
from tests.fake_engine import block, point


class _OutdoorHomeFake:
    """模拟普通户外界面：三种场景均 MISS，仅右下角「家园」可点。"""

    def __init__(self):
        self.calls = []
        self.clicked = False

    def screenshot(self):
        return object()

    def locate(self, texts, **kwargs):
        self.calls.append(("locate", tuple(texts), kwargs.get("region_rel")))
        if tuple(texts) == ("家园",):
            return point(1200, 700)
        return None

    def locate_template(self, *args, **kwargs):
        return None

    def click_abs(self, x, y):
        self.calls.append(("click_abs", x, y))
        self.clicked = True

    def set_scene(self, scene):
        self.calls.append(("set_scene", scene))


class EnsureHomeOutdoorFallbackTests(unittest.TestCase):
    def _run(self, eng):
        with patch.object(nav, "at_home_main", side_effect=lambda e, img=None: e.clicked), \
             patch.object(nav, "in_list", return_value=False), \
             patch.object(nav, "in_garden", return_value=False), \
             patch.object(nav, "no_pollen_popup", return_value=False), \
             patch.object(nav, "in_delegate_subpage", return_value=False), \
             patch.object(nav, "in_family_panel", return_value=False), \
             patch.object(nav, "wait_screen_change", return_value=True), \
             patch.object(nav, "stop_requested", return_value=False), \
             patch.object(nav, "save_escape_evidence") as evidence:
            ok = nav.ensure_home(eng)
        return ok, evidence

    def test_clicks_home_button_on_outdoor_variant(self):
        eng = _OutdoorHomeFake()
        ok, evidence = self._run(eng)
        self.assertTrue(ok)
        self.assertIn(("click_abs", 1200, 700), eng.calls)
        self.assertIn(("set_scene", "家园主界面"), eng.calls)
        evidence.assert_not_called()


class SceneRegistryNationalGardenRemovalTests(unittest.TestCase):
    def test_national_garden_scene_and_absent_removed(self):
        path = Path(__file__).resolve().parents[1] / "flows" / "common" / "scenes.json"
        scenes = json.loads(path.read_text(encoding="utf-8"))["scenes"]
        self.assertNotIn("国家花园", scenes)
        home_conds = scenes["家园界面"]["rule"]["conds"]
        self.assertFalse(any(
            c.get("op") == "absent" and "国家花园" in c.get("kws", [])
            for c in home_conds
        ))


class HomeSceneEventGardenTests(unittest.TestCase):
    """2026-12-02: 好友花园事件变体(无菜单/一键种植, 以「一键施肥」为锚点)不再漏判。"""

    def _rule(self):
        path = Path(__file__).resolve().parents[1] / "flows" / "common" / "scenes.json"
        return json.loads(path.read_text(encoding="utf-8"))["scenes"]["家园界面"]["rule"]

    def _hit(self, texts):
        eng = object.__new__(OCREngine)
        eng.screen_w, eng.screen_h = 1280, 720
        blocks = [block(t, 640, 360) for t in texts]
        return eng._eval_rule(self._rule(), blocks)

    def test_normal_home_still_hits(self):
        self.assertTrue(self._hit(["菜单", "快捷操作", "种植箱", "离开"]))

    def test_event_garden_with_fertilize_anchor_hits(self):
        # 11-29 L857 实读: 爱心国花园 / 一键施肥 + 家园 5 钮(无菜单/一键种植)
        self.assertTrue(self._hit(
            ["一键施肥", "园艺店", "地图", "快捷操作", "离开", "种植箱"]))

    def test_fertilize_without_enough_buttons_misses(self):
        self.assertFalse(self._hit(["一键施肥", "园艺店", "地图"]))


class _GardenFake:
    def __init__(self):
        self.screen_w = 1280
        self.screen_h = 720
        self.clicks = []
        self.scenes = []

    def screenshot(self):
        return object()

    def locate(self, texts, **kwargs):
        if tuple(texts) == ("离开",):
            return point(1115, 685)
        return None

    def click_abs(self, x, y):
        self.clicks.append((int(x), int(y)))

    def click_text(self, texts):
        return False

    def set_scene(self, name):
        self.scenes.append(name)


class LeaveGardenRetryTests(unittest.TestCase):
    """2026-12-02: 画面变化但仍在花园时继续重试, 不再固定等满 10s。"""

    def test_still_in_garden_after_change_retries(self):
        eng = _GardenFake()
        with patch.object(nav, "stop_requested", return_value=False), \
             patch.object(nav, "in_garden", side_effect=[True, True, True, False, False]), \
             patch.object(nav, "wait_screen_change", return_value=True), \
             patch.object(nav, "wait_until", return_value=True) as wait:
            self.assertTrue(nav.leave_garden(eng))
        self.assertEqual(len(eng.clicks), 2)
        wait.assert_called_once()

    def test_still_in_garden_after_three_attempts_returns_without_10s_wait(self):
        eng = _GardenFake()
        with patch.object(nav, "stop_requested", return_value=False), \
             patch.object(nav, "in_garden", return_value=True), \
             patch.object(nav, "wait_screen_change", return_value=True), \
             patch.object(nav, "wait_until") as wait:
            self.assertFalse(nav.leave_garden(eng))
        self.assertEqual(len(eng.clicks), 3)
        wait.assert_not_called()


if __name__ == "__main__":
    unittest.main()
