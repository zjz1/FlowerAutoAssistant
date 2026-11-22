# -*- coding: utf-8 -*-
"""运行控制服务：运行状态机、互斥门、后台线程、日志换轨。

从 webui.py 迁出（Stage 1）。Handler 只负责参数校验与响应序列化。
"""
from __future__ import annotations

import sys
import threading

from app.engine_service import get_engine, is_connected
from app.log_service import LOGS, TeeOut, append as log_append

_LOCK = threading.Lock()
_RUNNING = False
_CURRENT_NAME: str | None = None


class RunConflict(Exception):
    """已有流程在运行。"""


def set_running(value: bool) -> None:
    global _RUNNING, _CURRENT_NAME
    with _LOCK:
        _RUNNING = value
        if not value:
            _CURRENT_NAME = None


def running() -> bool:
    with _LOCK:
        return _RUNNING


def current_name() -> str | None:
    """当前运行名(单流程/工具直接运行时的显示名; 每日编排期间以 engine.current_module 为准)。

    2026-11-22: 小工具/单流程不是 run_module, engine.current_module 为空, 旧版
    /api/status 会返回 null → WPF 顶栏显示「运行中: 未知」。用本字段兜底。
    """
    with _LOCK:
        return _CURRENT_NAME


def _set_current(name: str) -> None:
    global _CURRENT_NAME
    with _LOCK:
        _CURRENT_NAME = name


def try_claim() -> bool:
    """原子 check-and-set：空闲则置 running=True 并返回 True。"""
    global _RUNNING
    with _LOCK:
        if _RUNNING:
            return False
        _RUNNING = True
        return True


def _spawn(name: str, runner, start_line: str, thread_name: str = "faa-run") -> None:
    """后台线程：连接 → stdout/stderr 换轨 → runner(eng) → 恢复 → running=False。"""
    def job():
        eng = get_engine()
        try:
            if not is_connected(eng) and not eng.connect():
                log_append("[run] 连接失败: 未连上模拟器, 取消本次运行")
                set_running(False)
                return
        except Exception as e:
            log_append(f"[run] 连接失败: {e}")
            set_running(False)
            return

        with _LOCK:
            real_out, real_err = sys.stdout, sys.stderr
            sys.stdout = TeeOut(real_out, LOGS)
            sys.stderr = TeeOut(real_err, LOGS)
        try:
            log_append(start_line)
            runner(eng)
            log_append(f"[run] ==== {name} 完成 ====")
        except Exception as e:
            log_append(f"[run] 流程异常: {e}")
        finally:
            with _LOCK:
                sys.stdout, sys.stderr = real_out, real_err
            set_running(False)

    try:
        threading.Thread(target=job, daemon=True, name=thread_name).start()
    except Exception:
        set_running(False)
        raise


def start_flow(target: dict, name: str) -> None:
    """运行单流程（target 含 modules 时走 run_daily）。"""
    if not try_claim():
        raise RunConflict
    _set_current(name)
    def runner(eng):
        if "modules" in target:
            eng.run_daily(target)
        else:
            eng.run_flow(target)
    _spawn(name, runner, f"[run] ==== {name} 开始 ====")


def start_daily(plan: dict, name: str, count: int) -> None:
    """运行每日编排。"""
    if not try_claim():
        raise RunConflict
    _set_current(name)
    _spawn(name, lambda eng: eng.run_daily(plan),
           f"[run] ==== {name} (勾选 {count} 模块) 开始 ====", thread_name="faa-daily")


# 兼容旧名
_running = running
_set_running = set_running
_try_claim_running = try_claim
