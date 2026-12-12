# -*- coding: utf-8 -*-
"""W4-002: WPF 托盘依赖的许可登记。"""
from __future__ import annotations

import unittest
from pathlib import Path


class ReleaseComplianceTests(unittest.TestCase):
    def test_h_notifyicon_notice_and_license_text(self):
        root = Path(__file__).resolve().parents[1]
        notices = (root / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        self.assertIn("H.NotifyIcon.Wpf", notices)
        self.assertTrue((root / "licenses" / "MIT-H.NotifyIcon.Wpf.txt").is_file())
