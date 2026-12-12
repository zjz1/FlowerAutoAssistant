# -*- coding: utf-8 -*-
"""日志/诊断脱敏（1.0 #20）：统一入口，日志导出与诊断包都走这里。

覆盖:
  - 本机绝对路径中的用户名（`C:\\Users\\<name>` → `%USERPROFILE%`，正/反斜杠）；
  - Windows 盘符绝对路径 → `<PATH>`（`E:\\Fake\\path` 与 `E:/Fake/path` 形态；
    P4 补：原先仅覆盖 Users 与 ADB 两种特判）；
  - 异常消息里的 repr 双反斜杠路径形态（`str(OSError)` 内嵌 `repr(filename)`，
    形如 `C:\\Users\\xx`，P4 补：单反斜杠正则吃不到这一形态）；
  - 账号掩码（`123****45` → `***`；P4 补：头尾不限于纯数字，如 `abc****de`）；
  - ADB 路径（按传入真实路径精确替换为 `<ADB_PATH>`，避免暴露安装位置）；
  - 常见密钥键值 → `***`：`api_key=...` / `token: ...`（既有）+ P4 补
    JSON 引号键 `{"api_key": "..."}`、dict repr 单引号键、引号值、
    `Authorization: Bearer ...`。
纯函数、无 IO；不修改源文件，只在导出内容上生效。
"""
from __future__ import annotations

import re

_USER_PATH = re.compile(r"[A-Za-z]:\\Users\\[^\\\s\"'<>|]+", re.IGNORECASE)
_USER_PATH_FWD = re.compile(r"[A-Za-z]:/Users/[^/\s\"'<>|]+", re.IGNORECASE)
# 模拟器/ADB 安装路径：路径里可能含空格（如 "Program Files"），故按「盘符 → 首个 .exe/.dll」
# 整段匹配，再用关键字二次确认，避免误伤项目路径或吞掉后续日志字段。
_EXE_PATH = re.compile(r"[A-Za-z]:\\[^\r\n\"'<>|]*?\.(?:exe|dll)", re.IGNORECASE)
_EMU_HINT = re.compile(r"(?:MuMu|Netease|nx_main|adb\.exe)", re.IGNORECASE)
# P4: 账号掩码头尾不限于纯数字（target_tail meta 即 abc****de 形态）；沿用 \b 防误伤词中。
_ACCOUNT = re.compile(r"\b[A-Za-z0-9]{2,4}\*{3,5}[A-Za-z0-9]{1,3}\b")
# W5-001: 纯数字账号尾号（日志/失败详情里的 tail=61、尾部=61、账号尾61）。
# 只认账号语义键，避免把普通 target=数字 一并吞掉。
_TAIL = re.compile(r"(?i)\b(tail|尾部|账号尾)\s*[=:：]?\s*\d{1,6}")
# P4: 密钥键值 —— 值允许引号包裹与可选 Bearer 前缀（"Authorization: Bearer xx"、
# "token: 'x-1'"、"api_key: \"xx\""）；键族与 _SECRET_KEY 保持同一清单。
_SECRET = re.compile(
    r"(?i)\b(api[_-]?key|token|password|passwd|secret|authorization)\b\s*[:=]\s*"
    r"(?:bearer\s+)?(?:\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|[^\s,\"']+)")
# P4: JSON 引号键（双引号 JSON）与 dict repr（单引号）—— 键与冒号之间的引号会挡住 _SECRET，
# 单独成式；键族与 _SECRET 同一清单。
_SECRET_JSON = re.compile(
    r"(?i)\"(api[_-]?key|token|password|passwd|secret|authorization)\"\s*:\s*"
    r"\"(?:[^\"\\]|\\.)*\"")
_SECRET_JSON_SQ = re.compile(
    r"(?i)'(api[_-]?key|token|password|passwd|secret|authorization)'\s*:\s*"
    r"'(?:[^'\\]|\\.)*'")
# P4: 普通盘符绝对路径 → <PATH>（盘符后要求至少一个非分隔字符，
# 避免把 "http://" 里的 "p:/" 当成盘符路径吃掉）。
_WIN_PATH = re.compile(r"[A-Za-z]:\\(?:[^\\\s\"'<>|]+\\)*[^\\\s\"'<>|]+")
_WIN_PATH_FWD = re.compile(r"[A-Za-z]:/(?:[^/\s\"'<>|]+/)*[^/\s\"'<>|]+")
# P4: str(OSError) 内嵌 repr(filename) 的双反斜杠形态（"C:\\Users\\xx"、"E:\\Fake\\path"）；
# 仅反斜杠分隔符存在该形态（repr 不加倍正斜杠）。同样先用户目录后普通路径。
_USER_PATH_ESC = re.compile(r"[A-Za-z]:\\\\Users\\\\[^\\\s\"'<>|]+", re.IGNORECASE)
_WIN_PATH_ESC = re.compile(r"[A-Za-z]:\\\\(?:[^\\\s\"'<>|]+\\\\)*[^\\\s\"'<>|]+")
# P4: 配置导出里的密钥形键名（config/schema.py 无独立敏感键清单；
# 按 _SECRET 同族键名整键掩码，未知用户键 api_key/token 等不再明文进诊断包）。
_SECRET_KEY = re.compile(r"(?i)^(?:api[_-]?key|token|password|passwd|secret|authorization)$")


def _mask_exe_path(match: "re.Match[str]") -> str:
    return "<ADB_PATH>" if _EMU_HINT.search(match.group(0)) else match.group(0)


def redact_text(text: str, adb_path: str | None = None) -> str:
    """对一段文本做脱敏；None/空串原样返回。"""
    if not text:
        return text or ""
    out = str(text)
    if adb_path:
        out = out.replace(str(adb_path), "<ADB_PATH>")
    out = _USER_PATH.sub("%USERPROFILE%", out)
    out = _USER_PATH_FWD.sub("%USERPROFILE%", out)
    out = _EXE_PATH.sub(_mask_exe_path, out)
    out = _ACCOUNT.sub("***", out)
    out = _TAIL.sub(r"\1=***", out)
    out = _SECRET_JSON.sub(r'"\1": "***"', out)
    out = _SECRET_JSON_SQ.sub(r"'\1': '***'", out)
    out = _SECRET.sub(r"\1=***", out)
    out = _WIN_PATH.sub("<PATH>", out)
    out = _WIN_PATH_FWD.sub("<PATH>", out)
    out = _USER_PATH_ESC.sub("%USERPROFILE%", out)
    out = _WIN_PATH_ESC.sub("<PATH>", out)
    return out


def redact_config(data: dict) -> dict:
    """导出用配置副本：丢弃 `_` 注释键、账号尾号/密钥形键置 `***`、字符串值统一过 redact_text。"""
    out: dict = {}
    for key, value in (data or {}).items():
        if str(key).startswith("_"):
            continue
        if key == "target_tail" or _SECRET_KEY.match(str(key)):
            out[key] = "***" if value not in (None, "") else ""
        elif isinstance(value, str):
            out[key] = redact_text(value)
        else:
            out[key] = value
    return out
