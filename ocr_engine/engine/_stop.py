# -*- coding: utf-8 -*-
"""模块化停止点（2026-12-08）。

设计目标：
  - **高优先级**：停止请求一旦置位，下一次动作/循环立即抛 `StopRequested`；
  - **非特化**：所有动作原语统一用 `@stop_guarded`，所有长循环统一用 `stop_point()` /
    `stop_aware_iter()`，不在各业务模块重复写“如果 stop 就 return”的分支；
  - **可穿透**：`StopRequested` 继承 `BaseException`，不会被 `except Exception` 吞掉，
    由 `run_flow` / `run_daily` 统一收口。

用法：
  - 动作方法：`@stop_guarded`（自动检查函数名，抛出带位置的停止异常）；
  - 长循环：`for x in stop_aware_iter(items, "好友采粉页"): ...`；
  - 单点：`stop_point("关闭奖励弹窗")`。
"""
from __future__ import annotations

import time
from functools import wraps

from .._exceptions import StopRequested, stop_requested


def stop_point(where: str = "") -> None:
    """停止检查点：已请求停止则抛出 StopRequested。"""
    if stop_requested():
        raise StopRequested(f"收到停止请求{(' @ ' + where) if where else ''}")


def stop_guarded(fn):
    """给动作原语加统一停止检查；函数执行前检查一次。"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        stop_point(fn.__name__)
        return fn(*args, **kwargs)
    return wrapper


def stop_aware_iter(iterable, where: str = ""):
    """长循环迭代器：每次取元素前检查停止。"""
    for item in iterable:
        stop_point(where)
        yield item


def stop_sleep(seconds: float, slice_s: float = 0.2, where: str = "sleep") -> None:
    """可中断 sleep：分片等待, 停止请求置位后最迟 slice_s 秒内抛出 StopRequested。"""
    deadline = time.monotonic() + max(0.0, float(seconds))
    while True:
        stop_point(where)
        remain = deadline - time.monotonic()
        if remain <= 0:
            return
        time.sleep(min(slice_s, remain))
