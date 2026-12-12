# -*- coding: utf-8 -*-
"""公共文案别名表 data/ui_texts.json（2026-12-05）。

原则：只允许“已存在于代码或实机日志”的别名；每条必须有 source。
"""
from __future__ import annotations

import unittest
from collections import defaultdict

from ocr_engine import OCREngine
from ocr_engine.ui_texts import alias_variants, expand_texts, groups
from tests.fake_engine import block


class RegistryTests(unittest.TestCase):
    def test_groups_have_source_and_unique_aliases(self):
        gs = groups()
        self.assertEqual(len(gs), 5)
        seen = {}
        for g in gs:
            self.assertTrue(g.get("source"), f"{g.get('key')} 缺少 source")
            for a in g.get("aliases", []):
                self.assertNotIn(a, seen, f"别名 {a} 同时出现在 {seen.get(a)} 与 {g['key']}")
                seen[a] = g["key"]

    def test_expand_known_and_unknown(self):
        self.assertIn("莱单", expand_texts(["菜单"]))
        self.assertIn("收花", expand_texts(["一键收花"]))
        self.assertIn("获取", expand_texts(["获取骰子"]))
        self.assertIn("像", expand_texts(["光偶像"]))
        self.assertIn("参与派对时长:0", expand_texts(["参与派对时长：0"]))
        self.assertEqual(expand_texts(["不存在"]), ["不存在"])

    def test_alias_variants_reverse(self):
        self.assertEqual(alias_variants("莱单"), ("菜单", "莱单"))
        self.assertEqual(alias_variants("未知"), ("未知",))

    def test_pyinstaller_spec_includes_ui_texts(self):
        """W4-001: 发行包 datas 必须带上别名表，否则打包后 5 组别名静默失效。"""
        from pathlib import Path
        spec = (Path(__file__).resolve().parents[1] / "tools" / "faa_webui.spec")
        self.assertIn('"ui_texts.json"', spec.read_text(encoding="utf-8"))


class EngineHookTests(unittest.TestCase):
    def test_kw_hits_keeps_canonical_key(self):
        blocks = [block("莱单", 69, 59)]
        self.assertEqual(OCREngine._kw_hits(blocks, ["菜单"]), {"菜单"})

    def test_find_text_matches_alias(self):
        class _Fake(OCREngine):
            screen_w, screen_h = 1280, 720

            def __init__(self):
                self._ocr_stat = defaultdict(int)
                self._frame_sig = None
                self._miss_sig = None
                self._miss_count = 0

            def screenshot(self):
                return object()

            def _ocr_candidates(self, img, region_rel=None, need_refine=False):
                return [block("莱单", 69, 59)], [], False

        hits = _Fake().find_text(["菜单"], img=object(), need_refine=False)
        self.assertEqual([b["text"] for b in hits], ["莱单"])


if __name__ == "__main__":
    unittest.main()
