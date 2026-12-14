# -*- coding: utf-8 -*-
"""SC1(2026-12-14, P1 截图加速) 单测：screencap_accel / mumu_path 的解析与安全边界。

覆盖三条硬约束（P0 探针实测结论，见 _dev/workbench/PROBE_MUMU_SCREENCAP_20261214.md）：
  ① 默认 off 必须返回空 config（原 ADB 方案逐字节等价）；
  ② 绝不把 screencap_methods 设成只含 EmulatorExtras（会产生「连接成功但截图必失败」）；
  ③ 探测不到 MuMu 时必须静默回落（返回空 config），不得抛错。
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ocr_engine.engine._device import _DeviceMixin  # noqa: E402


class _Stub(_DeviceMixin):
    """最小桩：只需要 adb_path / config 两个属性来驱动 _screencap_config。"""

    def __init__(self, adb_path: str, config: dict | None = None):
        self.adb_path = adb_path
        self.config = config or {}


class ScreencapAccelConfigTests(unittest.TestCase):
    def test_default_off_returns_empty_config(self):
        """默认(缺键)= off = 原方案：config 必须为空 dict，连接参数与改动前一致。"""
        s = _Stub(r"D:\Program Files\Netease\MuMu\nx_main\adb.exe")
        self.assertEqual(s._screencap_config(), {})

    def test_explicit_off_returns_empty_config(self):
        s = _Stub(r"D:\Program Files\Netease\MuMu\nx_main\adb.exe",
                  {"screencap_accel": "off", "mumu_path": r"D:\Program Files\Netease\MuMu"})
        self.assertEqual(s._screencap_config(), {})

    def test_unknown_value_falls_back_to_off(self):
        """非法值(理论上被 schema 拦下)按 off 处理，不得误开加速。"""
        s = _Stub("adb", {"screencap_accel": "yes"})
        self.assertEqual(s._screencap_config(), {})

    def test_auto_without_mumu_returns_empty(self):
        """auto 且探测不到 MuMu → 空 config（静默回落，不打印、不抛错）。"""
        s = _Stub("adb", {"screencap_accel": "auto", "mumu_path": r"Z:\no_such_dir"})
        with mock.patch("pathlib.Path.is_file", return_value=False):
            self.assertEqual(s._screencap_config(), {})

    def test_on_without_mumu_returns_empty(self):
        """on 且探测不到 → 仍返回空 config（只多打一行提示，不阻断连接）。"""
        s = _Stub("adb", {"screencap_accel": "on", "mumu_path": r"Z:\no_such_dir"})
        with mock.patch("pathlib.Path.is_file", return_value=False):
            self.assertEqual(s._screencap_config(), {})

    def test_auto_with_mumu_returns_extras_config(self):
        """探测到 MuMu → 返回 extras 配置，且**只含 extras**（不含 screencap_methods）。"""
        s = _Stub(r"D:\Program Files\Netease\MuMu\nx_main\adb.exe",
                  {"screencap_accel": "auto"})
        with mock.patch("pathlib.Path.is_file", return_value=True):
            cfg = s._screencap_config()
        self.assertEqual(set(cfg), {"extras"})
        self.assertTrue(cfg["extras"]["mumu"]["enable"])
        self.assertEqual(cfg["extras"]["mumu"]["index"], 0)
        self.assertTrue(cfg["extras"]["mumu"]["path"])

    def test_mumu_root_derived_from_adb_path(self):
        """adb 位于 <root>/nx_main/ 时，MuMu 根应反推为上一级。"""
        s = _Stub(r"X:\Somewhere\MuMu\nx_main\adb.exe")
        with mock.patch("pathlib.Path.is_file", return_value=True):
            self.assertEqual(s._resolve_mumu_root(), r"X:\Somewhere\MuMu")

    def test_manual_mumu_path_takes_priority(self):
        """配置里手填的 mumu_path 优先于 adb 反推。"""
        s = _Stub(r"X:\Another\MuMu\nx_main\adb.exe",
                  {"mumu_path": r"Y:\Manual\MuMu"})
        with mock.patch("pathlib.Path.is_file", return_value=True):
            self.assertEqual(s._resolve_mumu_root(), r"Y:\Manual\MuMu")

    def test_resolve_returns_empty_when_nothing_found(self):
        s = _Stub("adb", {})
        with mock.patch("pathlib.Path.is_file", return_value=False):
            self.assertEqual(s._resolve_mumu_root(), "")


if __name__ == "__main__":
    unittest.main()
