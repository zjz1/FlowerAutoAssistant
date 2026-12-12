# -*- coding: utf-8 -*-
"""网络断线阻断层（network_lost）离线回归（2026-12-08）。

覆盖：
  - match.all（标题「提示」+ 网络关键词）与 region_rel 区域限定；
  - severity=recover 的识别；
  - guard_recover_blockers 在 run_daily 模式下升级 RecoverRequired。
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from ocr_engine.engine._blockers import _BlockersMixin
from ocr_engine.engine._recover import RecoverRequired

BASE = Path(__file__).resolve().parents[1]


def _real_entries() -> list[dict]:
    data = json.loads((BASE / "data" / "blockers.json").read_text(encoding="utf-8"))
    return data["blockers"]


def _blk(text: str, x: int, y: int) -> dict:
    return {"text": text, "score": 0.9, "center": (x, y)}


NETWORK_ENTRY = {
    "id": "network_lost",
    "name": "网络断开提示",
    "severity": "recover",
    "match": {
        "all": ["提示"],
        "any": ["网络连接", "网络断开", "断开", "重新登录"],
        "region_rel": [0.15, 0.08, 0.85, 0.95],
    },
    "dismiss": {"strategy": "click_text", "text": ["确定"], "tries": 1},
}

INFO_ENTRY = {
    "id": "notice_prompt",
    "name": "通用提示",
    "match": {"any": ["提示"], "exact": True},
    "dismiss": {"strategy": "click_text", "text": ["确定"], "tries": 1},
}


class _FakeBlockers(_BlockersMixin):
    def __init__(self, blocks, dismiss_ok=False, recovery_enabled=True, entries=None):
        self._blocks = list(blocks)
        self._dismiss_ok = bool(dismiss_ok)
        self.screen_w = 1280
        self.screen_h = 720
        self._recovery_enabled = recovery_enabled
        self._blockers_cache = list(entries) if entries is not None else [NETWORK_ENTRY]
        self.dismiss_calls = 0

    # 阻断层依赖面
    def _load_blockers(self):
        return self._blockers_cache

    def _ocr_candidates(self, img, region, need_refine=False):
        return list(self._blocks), [], False

    def screenshot(self):
        return object()

    def click_text(self, *args, **kwargs):
        return self._dismiss_ok

    def close_dialog(self, *args, **kwargs):
        return self._dismiss_ok

    def reward_dialog(self, step):
        return self._dismiss_ok

    # 便于断言：记录关闭调用
    def dismiss_blocker(self, info):
        self.dismiss_calls += 1
        return self._dismiss_ok


class NetworkBlockerTests(unittest.TestCase):
    def test_detect_title_plus_network_keyword(self):
        eng = _FakeBlockers([_blk("提示", 640, 225), _blk("网络连接已断开", 640, 300)])
        info = eng.detect_blocker()
        self.assertIsNotNone(info)
        self.assertEqual(info["id"], "network_lost")
        self.assertEqual(info["severity"], "recover")

    def test_missing_title_is_not_detected(self):
        eng = _FakeBlockers([_blk("网络连接已断开", 640, 300)])
        self.assertIsNone(eng.detect_blocker())

    def test_keyword_outside_region_is_ignored(self):
        # 标题在弹窗区域，网络关键词在区域外（如世界聊天）→ all 条件不满足
        eng = _FakeBlockers([_blk("提示", 640, 225), _blk("网络连接已断开", 100, 680)])
        self.assertIsNone(eng.detect_blocker())

    def test_guard_raises_recover_required(self):
        eng = _FakeBlockers([_blk("提示", 640, 225), _blk("重新登录", 640, 300)],
                            dismiss_ok=False)
        with self.assertRaises(RecoverRequired) as ctx:
            eng.guard_recover_blockers("好友列表翻页")
        self.assertEqual(ctx.exception.reason, "network_lost")
        self.assertEqual(eng.dismiss_calls, 1)

    def test_guard_also_raises_after_successful_dismiss(self):
        # 当前步骤已因弹窗失败，即使弹窗关掉也重跑模块（恢复阶梯会先复核场景）
        eng = _FakeBlockers([_blk("提示", 640, 225), _blk("网络断开", 640, 300)],
                            dismiss_ok=True)
        with self.assertRaises(RecoverRequired):
            eng.guard_recover_blockers("navigate:家族活动")

    def test_guard_disabled_outside_daily(self):
        eng = _FakeBlockers([_blk("提示", 640, 225), _blk("网络断开", 640, 300)],
                            recovery_enabled=False)
        self.assertFalse(eng.guard_recover_blockers("单流程"))
        self.assertEqual(eng.dismiss_calls, 0)

    def test_unclosable_info_blocker_escalates(self):
        # 正文没读到网络关键词时，通用「提示」关不掉同样按“无法继续”升级
        eng = _FakeBlockers([_blk("提示", 640, 225)], dismiss_ok=False)
        eng._blockers_cache = [INFO_ENTRY]
        with self.assertRaises(RecoverRequired) as ctx:
            eng.guard_recover_blockers("好友列表翻页")
        self.assertEqual(ctx.exception.reason, "blocker_unclosable")

    def test_closable_info_blocker_does_not_escalate(self):
        eng = _FakeBlockers([_blk("提示", 640, 225)], dismiss_ok=True)
        eng._blockers_cache = [INFO_ENTRY]
        self.assertFalse(eng.guard_recover_blockers("好友列表翻页"))
        self.assertEqual(eng.dismiss_calls, 1)

    # ---- 2026-12-09 实机断线弹窗校准 ----
    def test_real_registry_detects_captured_dialog(self):
        # 1920×1080 实机帧 → 引擎工作区 1280×720 的等比坐标
        blocks = [_blk("提示", 639, 225),
                  _blk("您已暂离拉贝尔大陆，是否重新连接？", 637, 337),
                  _blk("取消", 503, 471), _blk("确定", 776, 470)]
        eng = _FakeBlockers(blocks, dismiss_ok=True, entries=_real_entries())
        info = eng.detect_blocker()
        self.assertIsNotNone(info)
        self.assertEqual(info["id"], "network_lost")
        self.assertEqual(info["severity"], "recover")

    def test_real_registry_detects_body_when_title_missing(self):
        # 标题『提示』低分漏读时，正文强特征仍能命中 network_away
        eng = _FakeBlockers([_blk("您已暂离拉贝尔大陆，是否重新连接？", 637, 337)],
                            entries=_real_entries())
        info = eng.detect_blocker()
        self.assertIsNotNone(info)
        self.assertEqual(info["id"], "network_away")
        self.assertEqual(info["severity"], "recover")

    def test_real_registry_detects_busy_variant(self):
        # 第二变体：服务器繁忙/请重新登录（OCR 实测“有些繁悦”也要能命中）
        blocks = [_blk("提示", 639, 226), _blk("拉贝尔大陆有些繁悦", 639, 289),
                  _blk("反复登录不上请联系", 640, 353), _blk("确定", 636, 464)]
        eng = _FakeBlockers(blocks, entries=_real_entries())
        info = eng.detect_blocker()
        self.assertIsNotNone(info)
        self.assertEqual(info["id"], "network_busy")
        self.assertEqual(info["severity"], "recover")

    def test_real_registry_dismiss_targets_confirm_not_cancel(self):
        lost = next(x for x in _real_entries() if x["id"] == "network_lost")
        self.assertEqual(lost["dismiss"]["text"][0], "确定")
        self.assertNotIn("取消", lost["dismiss"]["text"])
        self.assertEqual(lost["dismiss"]["region_rel"], [0.2, 0.55, 0.8, 0.75])


if __name__ == "__main__":
    unittest.main()
