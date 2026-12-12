# -*- coding: utf-8 -*-
"""环境级恢复原语：RecoverRequired + 恢复预算（2026-12-08）。

设计约定：
  - 业务/步骤只在「无法继续」时抛 RecoverRequired（网络断线、归位放弃、导航耗尽）；
  - 由 run_daily 统一执行恢复阶梯：
      清理环境弹窗 -> 启动链修复（need_restart 时关游戏重启客户端）-> 重跑当前模块；
  - 预算：默认单轮最多 2 次、单模块最多 1 次、两次恢复间隔 >= 60s；
  - 手动停止优先：任何恢复动作前先检查 stop_requested()；
  - 只重启游戏客户端，不重启模拟器。
"""
from __future__ import annotations

import time


class RecoverRequired(Exception):
    """环境级故障：需要恢复后继续（不是普通业务失败，不记作任务失败）。"""

    def __init__(self, reason: str, detail: str = ""):
        self.reason = str(reason or "unknown")
        self.detail = str(detail or "")
        super().__init__(f"{self.reason}: {self.detail}" if self.detail else self.reason)


class RecoveryBudget:
    """恢复预算：防止断线/坏画面导致无限重启。"""

    def __init__(self, max_per_round: int = 2, max_per_module: int = 1,
                 min_interval_s: float = 60.0):
        self.max_per_round = max(0, int(max_per_round))
        self.max_per_module = max(0, int(max_per_module))
        self.min_interval_s = max(0.0, float(min_interval_s))
        self.round_count = 0
        self.module_counts: dict[str, int] = {}
        self.last_ts = 0.0

    def allow(self, module: str) -> tuple[bool, str]:
        """是否允许本次恢复；返回 (是否允许, 拒绝原因)。"""
        if self.round_count >= self.max_per_round:
            return False, f"本轮恢复次数已达上限 {self.max_per_round}"
        used = self.module_counts.get(str(module), 0)
        if used >= self.max_per_module:
            return False, f"模块 {module} 恢复次数已达上限 {self.max_per_module}"
        now = time.monotonic()
        if self.last_ts and now - self.last_ts < self.min_interval_s:
            return False, f"距上次恢复不足 {self.min_interval_s:.0f}s"
        return True, ""

    def consume(self, module: str) -> None:
        """记录一次已执行的恢复（调用方应先 allow）。"""
        self.round_count += 1
        key = str(module)
        self.module_counts[key] = self.module_counts.get(key, 0) + 1
        self.last_ts = time.monotonic()
