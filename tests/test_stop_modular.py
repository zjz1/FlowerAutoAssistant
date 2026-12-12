# -*- coding: utf-8 -*-
"""模块化停止机制回归：停止点/装饰器/可中断 sleep/动作原语覆盖。

设计口径(2026-12-08 用户要求):
  - 停止不能靠各业务模块特化分支, 必须由统一原语承载;
  - 停止请求置位后, 下一次动作/观测/长循环立即中断(高优先级);
  - StopRequested 继承 BaseException, 不被 `except Exception` 吞掉。
"""
from __future__ import annotations

import time
import unittest

from ocr_engine import StopRequested, clear_stop, request_stop, stop_requested
from ocr_engine.engine._stop import (stop_aware_iter, stop_guarded, stop_point,
                                     stop_sleep)
from ocr_engine.engine._steps import _StepHandlersMixin


class _SleepHandler(_StepHandlersMixin):
    """仅借用 _step_sleep, 不构造完整引擎。"""


class StopModularTests(unittest.TestCase):
    def tearDown(self):
        clear_stop()   # 全局停止位, 必须复位, 避免污染后续用例

    def test_stop_point_raises(self):
        request_stop()
        with self.assertRaises(StopRequested):
            stop_point("单元测试")

    def test_stop_point_silent_when_not_requested(self):
        clear_stop()
        stop_point("单元测试")   # 不应抛出

    def test_stop_guarded_blocks_call(self):
        called = []

        @stop_guarded
        def action():
            called.append(1)

        request_stop()
        with self.assertRaises(StopRequested):
            action()
        self.assertEqual(called, [])

    def test_stop_aware_iter_raises_midway(self):
        seen = []

        def gen():
            for i in range(100):
                if i == 3:
                    request_stop()
                yield i

        with self.assertRaises(StopRequested):
            for item in stop_aware_iter(gen(), "循环"):
                seen.append(item)
        # 第 4 次取元素后停止位已置: stop_point 在 yield 前命中, 3 不再下发
        self.assertEqual(seen, [0, 1, 2])

    def test_stop_sleep_interrupts_quickly(self):
        request_stop()
        t0 = time.monotonic()
        with self.assertRaises(StopRequested):
            stop_sleep(5.0)
        self.assertLess(time.monotonic() - t0, 1.0)

    def test_sleep_step_is_interruptible(self):
        request_stop()
        t0 = time.monotonic()
        with self.assertRaises(StopRequested):
            _SleepHandler()._step_sleep({"seconds": 10}, None, "", 1)
        self.assertLess(time.monotonic() - t0, 1.0)

    def test_stop_exception_penetrates_except_exception(self):
        request_stop()
        try:
            try:
                stop_point("穿透")
            except Exception:   # noqa: BLE001 —— 模拟业务模块的容错壳
                self.fail("StopRequested 不应被 except Exception 捕获")
        except StopRequested:
            pass

    def test_action_and_observation_primitives_guarded(self):
        from ocr_engine.engine._device import _DeviceMixin
        from ocr_engine.engine._findtext import _FindTextMixin
        from ocr_engine.engine._ocr import _OcrMixin
        from ocr_engine.engine._guard import _GuardMixin
        from ocr_engine.engine._template import _TemplateMixin

        for fn in (_DeviceMixin.click_abs, _DeviceMixin.click_rel,
                   _DeviceMixin.swipe_rel, _DeviceMixin.back,
                   _FindTextMixin.locate, _FindTextMixin.find_text,
                   _OcrMixin.ocr_blocks, _GuardMixin.click_text,
                   _TemplateMixin.click_template):
            self.assertTrue(hasattr(fn, "__wrapped__"), f"{fn.__qualname__} 缺少 @stop_guarded")

    def test_observation_primitives_stop_before_touching_device(self):
        """真实 mixin 实例: 停止请求已置位时, 观测原语在触达截图/OCR 前就中断。"""
        from ocr_engine.engine._findtext import _FindTextMixin
        from ocr_engine.engine._ocr import _OcrMixin

        class _BareOcr(_OcrMixin):
            pass

        class _BareFind(_FindTextMixin):
            pass

        request_stop()
        with self.assertRaises(StopRequested):
            _BareOcr().ocr_blocks(None)     # 无 _ctrl/截图依赖, 装饰器先行拦截
        with self.assertRaises(StopRequested):
            _BareFind().locate(["菜单"])

    def test_stop_state_roundtrip(self):
        clear_stop()
        self.assertFalse(stop_requested())
        request_stop()
        self.assertTrue(stop_requested())
        clear_stop()
        self.assertFalse(stop_requested())


if __name__ == "__main__":
    unittest.main()
