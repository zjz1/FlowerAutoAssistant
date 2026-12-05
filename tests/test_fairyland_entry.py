# -*- coding: utf-8 -*-
"""花仙乐园入口回归（2026-12-04）。

实机证据：12-04 日志 claim 段点开「菜单」后 1.5s 首帧只读到图鉴/精灵伙伴/玩法,
漏掉首排「花仙乐园」→ 单次 click_text 直接判失败；另「菜单」在低分帧被读成「莱单」。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest import mock

import fairyland
from ocr_engine.ui_texts import expand_texts
from tests.fake_engine import point


class _EntryFake:
    screen_w, screen_h = 1280, 720
    config: dict = {}

    def __init__(self, fairyland_hits, menu_open=False):
        self._hits = list(fairyland_hits)
        self._menu_open = menu_open
        self.calls = []
        self._ocr_calls = 0

    def ocr_blocks(self, img=None):
        # 第一次=入口探测(未打开); 之后=奖励面板就绪
        self._ocr_calls += 1
        if self._ocr_calls == 1:
            return []
        return [{"text": "累计在线时间"}, {"text": "每日任务"}]

    def locate(self, kws, **kw):
        kws = [kws] if isinstance(kws, str) else list(kws)
        if "花仙乐园" in kws:
            return point(134, 335) if (self._hits.pop(0) if self._hits else False) else None
        if any(k in kws for k in ("图鉴", "精灵伙伴", "玩法")):
            return point(105, 199) if self._menu_open else None
        return None

    def click_text(self, kws, **kw):
        self.calls.append(("click_text", tuple(kws)))
        return True

    def click_abs(self, x, y):
        self.calls.append(("click_abs", x, y))


class FairylandEntryTests(unittest.TestCase):
    def _run(self, eng):
        with mock.patch.object(fairyland, "_ensure_garden", return_value=True), \
                mock.patch.object(fairyland.time, "sleep", return_value=None):
            return fairyland._open_fairyland(eng)

    def test_menu_alias_and_retry_after_animation(self):
        eng = _EntryFake(fairyland_hits=[False, False, True], menu_open=False)
        self.assertTrue(self._run(eng))
        menu_clicks = [c for c in eng.calls if c[0] == "click_text" and "菜单" in c[1]]
        self.assertEqual(len(menu_clicks), 1)
        self.assertEqual(menu_clicks[0][1], ("菜单",))     # 规范文案，别名由公共表展开
        self.assertIn("莱单", expand_texts(["菜单"]))
        fairy_clicks = [c for c in eng.calls if c[0] == "click_text" and "花仙乐园" in c[1]]
        self.assertEqual(len(fairy_clicks), 1)

    def test_menu_already_open_skips_menu_click(self):
        eng = _EntryFake(fairyland_hits=[False, True], menu_open=True)
        self.assertTrue(self._run(eng))
        self.assertFalse(any(c[0] == "click_text" and "菜单" in c[1] for c in eng.calls))
        self.assertTrue(any(c[0] == "click_text" and "花仙乐园" in c[1] for c in eng.calls))

    def test_entry_missing_after_polls_fails(self):
        eng = _EntryFake(fairyland_hits=[False] * 6, menu_open=True)
        self.assertFalse(self._run(eng))
        self.assertFalse(any(c[0] == "click_text" and "花仙乐园" in c[1] for c in eng.calls))


class MenuAliasFlowTests(unittest.TestCase):
    def test_entries_menu_click_includes_alias(self):
        p = Path(__file__).resolve().parents[1] / "flows" / "common" / "entries.json"
        data = json.loads(p.read_text(encoding="utf-8"))

        def walk(seq):
            for s in seq:
                if not isinstance(s, dict):
                    continue
                yield s
                for k in ("then", "else", "nav"):
                    if isinstance(s.get(k), list):
                        yield from walk(s[k])

        hits = []
        for entry in data["targets"].values():
            hits.extend(s for s in walk(entry.get("nav", []))
                        if "菜单" in (s.get("text") or []))
        self.assertTrue(hits)
        for s in hits:
            self.assertEqual(s["text"], ["菜单"])          # JSON 只写规范文案
        self.assertIn("莱单", expand_texts(["菜单"]))       # 别名由公共表统一展开

    def test_scene_home_rule_has_no_duplicate_alias(self):
        p = Path(__file__).resolve().parents[1] / "flows" / "common" / "scenes.json"
        text = p.read_text(encoding="utf-8")
        self.assertNotIn('"莱单"', text)                    # 场景规则不再重复写别名
        self.assertIn("莱单", expand_texts(["菜单"]))


if __name__ == "__main__":
    unittest.main()
