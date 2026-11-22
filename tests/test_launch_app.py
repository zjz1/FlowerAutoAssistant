# -*- coding: utf-8 -*-
"""启动模块自动打开小花仙（2026-11-22）的离线测试。"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from ocr_engine.engine._device import _DeviceMixin
from ocr_engine.engine._steps import _StepHandlersMixin


class _DummyDevice(_DeviceMixin):
    adb_path = "adb"
    address = "127.0.0.1:16384"
    _module = "startup"

    def __init__(self, fg=None):
        self._fg = fg

    def _current_package(self):
        return self._fg


class LaunchAppTests(unittest.TestCase):
    def test_parse_current_focus(self):
        out = ("  mCurrentFocus=Window{2c1 u0 com.example.flower/"
               "com.example.flower.MainActivity}\n  mFocusedApp=null")
        self.assertEqual(_DeviceMixin._parse_foreground_package(out),
                         "com.example.flower")

    def test_parse_resumed_activity(self):
        out = ("  mResumedActivity: ActivityRecord{1a2 u0 com.example.flower/"
               "com.example.flower.MainActivity t12}")
        self.assertEqual(_DeviceMixin._parse_foreground_package(out),
                         "com.example.flower")

    def test_empty_package_skips_without_adb(self):
        self.assertTrue(_DummyDevice(fg=None).launch_app(""))

    def test_foreground_package_skips_launch(self):
        self.assertTrue(_DummyDevice(fg="com.example.flower")
                        .launch_app("com.example.flower"))

    def test_step_reads_config_package_and_activity(self):
        class Fake:
            config = {"app_package": "com.example.flower", "app_activity": ".Main"}
            calls = []

            def launch_app(self, *args):
                self.calls.append(args)

        fake = Fake()
        _StepHandlersMixin._step_launch_app(
            fake, {"timeout": 5}, [], "", 0)
        self.assertEqual(fake.calls,
                         [("com.example.flower", ".Main", 5.0)])

    def test_startup_flow_calls_launch_first(self):
        path = Path(__file__).resolve().parents[1] / "flows" / "flow_startup.json"
        steps = json.loads(path.read_text(encoding="utf-8"))["steps"]
        self.assertEqual(steps[1]["type"], "launch_app")
        self.assertEqual(steps[1]["timeout"], 20)


if __name__ == "__main__":
    unittest.main()
