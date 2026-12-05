# -*- coding: utf-8 -*-
"""收获奖励弹窗区域回归（2026-12-02）。

实机证据：12-01 日志 L118-190 标题 y≈0.239、页脚 y≈0.94，旧窄区 [0.25,0.25,0.80,0.78]
两者都盖不到，导致两次 OCR MISS + 2 张故障存证；修复后应使用 REWARD_REGION_WIDE。
"""
from __future__ import annotations

import unittest
from unittest import mock

import plant
import ui_ops


class PlantRewardRegionTests(unittest.TestCase):
    def test_reward_popup_uses_wide_region(self):
        with mock.patch.object(plant, "close_reward_popup", return_value=True) as close:
            self.assertTrue(plant._close_reward_popup(object()))
        args = close.call_args.args
        self.assertEqual(args[2], ui_ops.REWARD_REGION_WIDE)
        self.assertEqual(args[2], [0.20, 0.10, 0.85, 0.98])

    def test_reward_popup_title_first_and_confirm(self):
        # 2026-12-03: 页脚与聊天重叠不稳定 -> 标题「恭喜获得」必须排第一, 点后复检
        with mock.patch.object(plant, "close_reward_popup", return_value=True) as close:
            plant._close_reward_popup(object())
        self.assertEqual(close.call_args.args[1],
                         ("恭喜获得", "确定", "点击任意处关闭"))
        self.assertTrue(close.call_args.kwargs.get("confirm"))

    def test_fail_prompt_region_stays_narrow(self):
        # 失败提示("确定/确认")仍用窄区, 避免把世界聊天里的「确定」当按钮
        self.assertEqual(plant.REWARD_REGION, [0.25, 0.25, 0.80, 0.78])
        self.assertNotEqual(plant.REWARD_POPUP_REGION, plant.REWARD_REGION)


if __name__ == "__main__":
    unittest.main()
