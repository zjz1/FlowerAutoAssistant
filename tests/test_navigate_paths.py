# -*- coding: utf-8 -*-
"""navigate paths + 到达校验（2026-12-05 P2）。

只迁移已有分支（菜单/家园两条），新增 verify_text 复用 flow_claim/flow_idle
的「时长礼包/每日任务」载入守卫。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest import mock

from ocr_engine import OCREngine
from ocr_engine._geometry import Point

ENTRY_PARTY = {
    "scene": "花灵派对界面",
    "mark_text": ["花灵派对"],
    "verify_text": ["时长礼包", "每日任务"],
    "verify_region_rel": [0.0, 0.36, 0.16, 0.6],
    "paths": [
        {"id": "menu", "when": ["菜单"],
         "steps": [{"type": "click_text", "text": ["菜单"]}]},
        {"id": "home", "when": ["家园"],
         "steps": [{"type": "click_text", "text": ["家园"]}]},
    ],
    "nav": [{"type": "sleep", "seconds": 0.01}],
}


class _NavFake(OCREngine):
    screen_w, screen_h = 1280, 720

    def __init__(self, entry, present=(), hit_plan=(), verify_plan=()):
        self._navigation = {"targets": {"T": entry}}
        self._rr_hit = False
        self._scene = None
        self._module = "test_navigate_paths"
        self.present = set(present)
        self.hit_plan = list(hit_plan)
        self.verify_plan = list(verify_plan)
        self._current_verify = None
        self.steps_calls = []
        self.closed = 0

    def locate(self, kws, **kw):
        kws = [kws] if isinstance(kws, str) else list(kws)
        if kw.get("region_rel") is not None:          # 到达校验
            if self._current_verify is None:          # 一次校验只取一个结果(轮询期间保持)
                self._current_verify = self.verify_plan.pop(0) if self.verify_plan else True
            return Point(68, 306, 1280, 720) if self._current_verify else None
        return Point(100, 100, 1280, 720) if any(k in self.present for k in kws) else None

    def run_steps(self, steps, indent=1):
        self.steps_calls.append(list(steps))
        self._current_verify = None                   # 新路径 = 新一次校验
        self._rr_hit = bool(self.hit_plan.pop(0)) if self.hit_plan else False

    def close_dialog(self, **kw):
        self.closed += 1


class PathSelectionTests(unittest.TestCase):
    def _run(self, eng, rounds=1):
        with mock.patch("ocr_engine.engine._flowexec.time.sleep", return_value=None):
            return eng.run_navigate({"target": "T", "max_rounds": rounds})

    def test_when_skips_unavailable_path(self):
        eng = _NavFake(ENTRY_PARTY, present=["家园"], hit_plan=[False, True])
        self.assertTrue(self._run(eng))
        self.assertEqual(len(eng.steps_calls), 2)      # 顶层探测 + home 路径
        self.assertEqual(eng.steps_calls[1][0]["text"], ["家园"])
        self.assertEqual(eng.closed, 0)

    def test_verify_fail_tries_next_path(self):
        eng = _NavFake(ENTRY_PARTY, present=["菜单", "家园"],
                       hit_plan=[False, True, True], verify_plan=[False, True])
        self.assertTrue(self._run(eng))
        self.assertEqual(len(eng.steps_calls), 3)      # 顶层 + menu + home
        self.assertEqual(eng.steps_calls[1][0]["text"], ["菜单"])
        self.assertEqual(eng.steps_calls[2][0]["text"], ["家园"])

    def test_all_paths_fail_closes_and_gives_up(self):
        eng = _NavFake(ENTRY_PARTY, present=[], hit_plan=[False])
        self.assertFalse(self._run(eng))
        self.assertEqual(eng.closed, 1)

    def test_legacy_target_without_paths_uses_do_plus_nav(self):
        legacy = {"mark_text": ["X"], "nav": [{"type": "sleep", "seconds": 0.01}]}
        eng = _NavFake(legacy, hit_plan=[True])
        self.assertTrue(self._run(eng))
        self.assertEqual(len(eng.steps_calls), 1)
        self.assertEqual(eng.steps_calls[0][0]["type"], "if_text")
        self.assertEqual(eng.steps_calls[0][-1]["type"], "sleep")


class EntriesSchemaTests(unittest.TestCase):
    @staticmethod
    def _walk(steps):
        for s in steps:
            if not isinstance(s, dict):
                continue
            yield s
            for k in ("then", "else", "do"):
                if isinstance(s.get(k), list):
                    yield from EntriesSchemaTests._walk(s[k])

    def test_party_and_shine_paths(self):
        p = Path(__file__).resolve().parents[1] / "flows" / "common" / "entries.json"
        data = json.loads(p.read_text(encoding="utf-8"))["targets"]
        for name in ("花灵派对", "闪耀变身"):
            paths = data[name]["paths"]
            self.assertEqual([x["id"] for x in paths], ["menu", "home", "more"])
            self.assertEqual(paths[0]["when"], ["菜单"])
            self.assertEqual(paths[1]["when"], ["家园"])
            more = paths[2]
            self.assertEqual(more["when"], ["更多活动", "缤纷乐园"])
            nodes = list(self._walk(more["steps"]))
            clicks = [s for s in nodes if s.get("type") == "click_text"
                      and s.get("mark") and s.get("text") == [name]]
            self.assertTrue(clicks)                       # 目标卡片必须带 mark
            self.assertTrue(all(s.get("offset_rel") == [0.0, 0.25] for s in clicks))
            slides = [s for s in nodes if s.get("type") == "slide"]
            self.assertEqual(len(slides), 1)
            # 花灵派对在第二屏(左滑过去), 闪耀变身在第一屏(找不到时右滑回来)
            self.assertEqual(slides[0]["start_rel"],
                             [0.82, 0.50] if name == "花灵派对" else [0.18, 0.50])
        self.assertEqual(data["花灵派对"]["verify_text"], ["时长礼包", "每日任务"])
        self.assertEqual(data["花灵派对"]["verify_region_rel"], [0.0, 0.36, 0.16, 0.6])
        self.assertNotIn("verify_text", data["闪耀变身"])
        self.assertNotIn("paths", data["家族活动"])   # 未迁移目标保持原 nav


if __name__ == "__main__":
    unittest.main()
