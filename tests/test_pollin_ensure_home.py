# -*- coding: utf-8 -*-
"""ensure_home 通用户外兜底（2026-11-22）：底栏「家园」按钮优先于未识别场景关闭。"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from pollin import navigation as nav
from tests.fake_engine import point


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


if __name__ == "__main__":
    unittest.main()
