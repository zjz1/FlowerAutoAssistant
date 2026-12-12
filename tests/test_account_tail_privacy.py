# -*- coding: utf-8 -*-
"""W5-001: 账号尾号不得出现在日志/失败详情。"""
from __future__ import annotations

import contextlib
import io
import unittest

from ocr_engine import OCREngine
from ocr_engine._exceptions import FlowFailed


class _TailFake(OCREngine):
    def __init__(self):
        self.config = {}
        self.screen_w, self.screen_h = 1280, 720
        self._guard_hit = None

    def click_account_tail(self, tail, **kwargs):
        return False


class AccountTailPrivacyTests(unittest.TestCase):
    def test_abort_message_and_stdout_mask_tail(self):
        fake = _TailFake()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            with self.assertRaises(FlowFailed) as cm:
                fake._step_click_account_tail(
                    {"tail": "61", "abort_on_fail": True}, [], "", 0)
        self.assertNotIn("61", buf.getvalue())
        self.assertNotIn("61", str(cm.exception))
        self.assertIn("***", buf.getvalue())
        self.assertIn("***", str(cm.exception))
