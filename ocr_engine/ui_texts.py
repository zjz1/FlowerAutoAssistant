# -*- coding: utf-8 -*-
"""公共文案别名表（2026-12-05）。

设计边界：
  - 只做“精确等于组内某个别名 -> 整组候选”的展开，不做模糊/字形相似匹配；
  - 未注册的文案原样返回；
  - 数据源唯一：data/ui_texts.json（每条必须有 source）。
行为等价：组内容全部来自既有代码候选或实机日志，不新增未验证文案。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "data" / "ui_texts.json"


@lru_cache(maxsize=1)
def _reverse() -> dict:
    """别名 -> 整组 tuple（组内任一别名都能展开到全组）。"""
    try:
        data = json.loads(_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        # 打包漏文件/文件损坏时不能静默：发行包会丢失全部别名，必须留下线索。
        print(f"[别名表] WARN: 读取失败 {_PATH}: {e}")
        return {}
    rev: dict[str, tuple] = {}
    for g in data.get("groups", []):
        aliases = tuple(str(a) for a in g.get("aliases", []) if str(a))
        if not aliases:
            continue
        for a in aliases:
            rev[a] = aliases
    return rev


def alias_variants(text) -> tuple:
    """返回该文案的整组候选；未注册则返回 (text,)。"""
    s = str(text)
    return _reverse().get(s, (s,))


def expand_texts(texts) -> list:
    """把关键字列表展开为去重后的候选列表（保持首次出现顺序）。"""
    if not isinstance(texts, (list, tuple)):
        texts = [texts]
    out: list = []
    for t in texts:
        for v in alias_variants(t):
            if v not in out:
                out.append(v)
    return out


def groups() -> list:
    """原始分组列表（供闸门/测试校验 source 与别名唯一性）。"""
    try:
        data = json.loads(_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return list(data.get("groups", []))
