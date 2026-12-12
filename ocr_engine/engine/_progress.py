# -*- coding: utf-8 -*-
"""运行进度账本（任务级检查点，2026-12-08）。

只服务同一次 run_daily 内的自动恢复/续跑，**不提供跨轮「继续未完成」入口**：
  - 每次 run_daily 入口 begin() 覆盖旧账本；
  - 手动停止 finish("stopped")，下次开始仍是全新一轮；
  - 文件仅作恢复依据与诊断留痕，WebUI/WPF 不读取。

线程模型：仅编排线程写；内部加锁，原子替换（tmp + os.replace），失败只打印不阻断运行。
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from .._constants import CONFIG_PATH

SCHEMA_VERSION = 1
_RUN_SEQ = 0


def _new_run_id(now: float) -> str:
    """秒级时间戳 + 进程内自增序号：同一秒内重复 begin 也不会重号。"""
    global _RUN_SEQ
    _RUN_SEQ += 1
    return (time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
            + f"-{_RUN_SEQ:03d}")


class RunProgress:
    """任务级进度账本。

    结构：
      {"schema_version", "run_id", "date", "plan", "status",
       "modules": {"social": {"status": "partial",
                              "tasks": {"social.pollin": {"status": "done", "ts": "..."}}}}}
    """

    def __init__(self, path: Path | None = None, persist: bool = True):
        self.path = Path(path) if path is not None else CONFIG_PATH.parent / "run_progress.json"
        self.persist = bool(persist)
        self._lock = threading.Lock()
        self.data: dict = self._empty("")

    @staticmethod
    def _empty(plan_name: str) -> dict:
        now = time.time()
        return {
            "schema_version": SCHEMA_VERSION,
            "run_id": _new_run_id(now),
            "date": time.strftime("%Y%m%d", time.localtime(now)),
            "plan": plan_name,
            "status": "running",
            "started_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
            "modules": {},
        }

    # ---- 生命周期 ----
    def begin(self, plan_name: str) -> None:
        """新一轮开始：覆盖旧账本（不做跨轮续跑）。"""
        with self._lock:
            self.data = self._empty(plan_name)
            self._save_locked()

    def finish(self, status: str) -> None:
        with self._lock:
            self.data["status"] = str(status)
            self.data["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            self._save_locked()

    # ---- 任务检查点 ----
    def task_done(self, checkpoint: str) -> bool:
        mid = str(checkpoint).split(".", 1)[0]
        with self._lock:
            task = (self.data.get("modules", {}).get(mid, {}).get("tasks", {})
                    .get(str(checkpoint)) or {})
            return task.get("status") == "done"

    def mark_task(self, checkpoint: str, status: str, reason: str = "") -> None:
        ck = str(checkpoint)
        mid = ck.split(".", 1)[0]
        with self._lock:
            mod = self._module_locked(mid)
            item = {"status": str(status), "ts": time.strftime("%H:%M:%S")}
            if reason:
                item["reason"] = str(reason)
            mod["tasks"][ck] = item
            self._save_locked()

    # ---- 模块状态 ----
    def mark_module(self, mid: str, res: str) -> None:
        with self._lock:
            mod = self._module_locked(str(mid))
            tasks = mod.get("tasks") or {}
            if tasks and all(t.get("status") in ("done", "skipped") for t in tasks.values()):
                mod["status"] = "done"
            elif any(t.get("status") == "failed" for t in tasks.values()):
                mod["status"] = "partial"
            else:
                mod["status"] = {"ok": "done", "skip": "skipped",
                                 "fail": "failed"}.get(str(res), str(res))
            self._save_locked()

    def summary(self) -> dict:
        """汇总：done=已完成/跳过任务数；failed/pending 为任务 ID 列表。"""
        with self._lock:
            done, failed, pending = 0, [], []
            for _mid, mod in (self.data.get("modules") or {}).items():
                for ck, task in (mod.get("tasks") or {}).items():
                    st = task.get("status")
                    if st in ("done", "skipped"):
                        done += 1
                    elif st == "failed":
                        failed.append(ck)
                    else:
                        pending.append(ck)
            return {"run_id": self.data.get("run_id"),
                    "status": self.data.get("status"),
                    "done": done, "failed": failed, "pending": pending}

    # ---- 内部 ----
    def _module_locked(self, mid: str) -> dict:
        return self.data.setdefault("modules", {}).setdefault(
            str(mid), {"status": "running", "tasks": {}})

    def _save_locked(self) -> None:
        if not self.persist:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            os.replace(tmp, self.path)
        except Exception as e:  # noqa: BLE001 —— 账本失败不阻断运行
            print(f"[进度] 账本写入失败(不影响运行): {e}")
