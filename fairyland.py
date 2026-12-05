# -*- coding: utf-8 -*-
"""花仙乐园领取（领取奖励模块）：在线骰子 + 每日任务。

流程（2026-11-17 用户定稿）：
  家园(自己/好友均可) -> 菜单 -> 花仙乐园 -> 在线领取一键领取 -> 关奖励弹窗
  -> 每日任务 -> 白色雪绒花/蓝色月季花兑换(各关奖励弹窗)
  -> 给他人浇水5次(5/5才领) -> 园艺店仙豆兑换花种3次(3/3才领, 未完成走购买占位)
  -> 关闭花仙乐园回家园。

按钮置灰判据（用户确认）：按钮底色变灰。实机采样 2026-11-17：
  置灰「领取」HSV S≈7~11；已领/不可领「一键领取」S≈37；可点「兑换/一键领取」S≈47~48
  -> 阈值 S>=40 判可点（37 的模糊态按不可领处理，避免空点）。
"""
from __future__ import annotations
from core.ports import EnginePort

import re
import time

from navigation import ensure_any_garden
from ocr_engine import stop_requested
from ui_ops import (REWARD_REGION_WIDE, close_reward_popup,
                    save_shot as _save_shot, texts as _texts)
from buy_seed import buy_seed_in_shop

# ---- 区域（相对坐标，实机标定 2026-11-17） ----
MENU_REGION = [0.0, 0.0, 0.25, 0.16]            # 左上角「菜单」
FAIRYLAND_ENTRY_REGION = [0.0, 0.0, 0.35, 0.70]  # 菜单内「花仙乐园」
# 2026-12-04 实机: 「菜单」在低分帧会被 OCR 读成「莱单」(字形漂移, 坐标不变);
# 列入同一按钮的候选文案, 避免 nav 链第一步直接 MISS。
MENU_TEXTS = ["菜单", "莱单"]
FAIRYLAND_TEXTS = ["花仙乐园"]
TAB_REGION = [0.10, 0.04, 0.45, 0.18]           # 在线领取/每日任务 标签
REWARD_REGION = REWARD_REGION_WIDE               # 奖励弹窗（通用大区域）
SAT_TH = 40                                      # 按钮底色饱和度阈值: >=40 可点, <40 置灰/不可领

NUM_PAIR_RE = re.compile(r"(\d+)\s*/\s*(\d+)")


# ---------------- 基础 ----------------

def _button_enabled(eng: EnginePort, block, img=None) -> bool:
    """按钮底色饱和度判据（用户确认置灰=底色变灰）。"""
    try:
        import cv2
        img = img if img is not None else eng.screenshot()
        if img is None:
            return False
        w, h = eng.screen_w or 1, eng.screen_h or 1
        cx, cy = block["center"]
        x1 = max(0, int(cx - 0.02 * w))
        x2 = min(w, int(cx + 0.02 * w))
        y1 = max(0, int(cy - 0.011 * h))
        y2 = min(h, int(cy + 0.011 * h))
        patch = img[y1:y2, x1:x2]
        if patch.size == 0:
            return False
        hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
        s = float(hsv[:, :, 1].mean())
        txt = str(block.get("text", "")).strip()
        print(f"    [乐园] 按钮「{txt}」底色 S={s:.1f} -> {'可点' if s >= SAT_TH else '置灰'}")
        return s >= SAT_TH
    except Exception as e:
        print(f"    [乐园] 按钮底色判据失败(按置灰处理): {e}")
        return False


def _ensure_garden(eng: EnginePort) -> bool:
    """自己/好友家园均可：统一走 navigation.ensure_any_garden。"""
    ok = ensure_any_garden(eng)
    if not ok:
        print("    [乐园] 未能进入家园场景")
    return ok


def _open_fairyland(eng: EnginePort) -> bool:
    """已打开则复用；否则 家园 -> 菜单 -> 花仙乐园。"""
    blocks = eng.ocr_blocks(None)
    joined = " ".join(str(b.get("text", "")) for b in blocks)
    if "累计在线时间" in joined and "每日任务" in joined:
        print("    [乐园] 花仙乐园已打开")
        return True

    if not _ensure_garden(eng):
        return False
    # 菜单已展开时「花仙乐园」可见, 不再点菜单(再点会收起)。
    # 2026-12-04 实机: 点开菜单后 1.5s 首帧偶发只读到「图鉴/精灵伙伴/玩法」而漏掉首排
    # 「花仙乐园」(菜单弹出动画中) -> 单次 click_text 直接判失败。现改为:
    # ① 菜单已开(图鉴/精灵伙伴/玩法在屏)则不再点菜单; ② 入口最多轮询 5s(精识)再点。
    if not eng.locate(FAIRYLAND_TEXTS, region_rel=FAIRYLAND_ENTRY_REGION,
                      need_refine=False, log_miss=False):
        menu_open = eng.locate(["图鉴", "精灵伙伴", "玩法"],
                               region_rel=FAIRYLAND_ENTRY_REGION,
                               need_refine=False, log_miss=False) is not None
        if not menu_open:
            if not eng.click_text(MENU_TEXTS, region_rel=MENU_REGION,
                                  min_score=0.3, no_fallback=True):
                print("    [乐园] 未找到「菜单」")
                return False
            time.sleep(2.0)                   # 菜单弹出动画
    pt = None
    for _ in range(5):
        pt = eng.locate(FAIRYLAND_TEXTS, region_rel=FAIRYLAND_ENTRY_REGION,
                        min_score=0.3, need_refine=True, log_miss=False)
        if pt is not None:
            break
        time.sleep(1.0)
    if pt is None:
        print("    [乐园] 未找到「花仙乐园」")
        return False
    if not eng.click_text(FAIRYLAND_TEXTS, region_rel=FAIRYLAND_ENTRY_REGION,
                          min_score=0.3, no_fallback=True):
        print("    [乐园] 未找到「花仙乐园」")
        return False
    time.sleep(1.5)

    # 菜单入口可能直接开奖励面板, 也可能先到花仙乐园主界面(掷骰子棋盘)
    joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
    if "累计在线时间" not in joined and "每日任务" not in joined:
        if "GO" in joined or "宝藏扭蛋" in joined or "花仙乐园" in joined:
            # 主界面左侧「获取骰子」按钮(OCR 可能分两行: 获取 / 骰子)
            if not eng.click_text(["获取骰子", "获取"], region_rel=[0.0, 0.10, 0.18, 0.26],
                                  min_score=0.3, no_fallback=True):
                print("    [乐园] 主界面未找到「获取骰子」")
                return False
            time.sleep(1.5)

    t0 = time.time()
    while time.time() - t0 < 8:
        joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
        if "累计在线时间" in joined or "每日任务" in joined:
            print(f"    [乐园] 奖励面板就绪({time.time() - t0:.1f}s)")
            return True
        time.sleep(1.0)
    print("    [乐园] 奖励面板就绪超时")
    return False


def _click_tab(eng: EnginePort, name: str) -> bool:
    if not eng.click_text([name], region_rel=TAB_REGION,
                          min_score=0.3, no_fallback=True):
        print(f"    [乐园] 未找到标签「{name}」")
        return False
    time.sleep(1.2)
    return True


def _reward_wait(eng: EnginePort, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if stop_requested():
            return None
        blocks = eng.ocr_blocks(None)
        joined = " ".join(str(b.get("text", "")) for b in blocks)
        if "恭喜获得" in joined or "点击任意处关闭" in joined:
            print(f"    [乐园] 奖励弹窗出现({time.time() - t0:.1f}s)")
            return blocks
        time.sleep(0.8)
    print("    [乐园] 奖励弹窗未出现")
    return None


def _close_reward(eng: EnginePort) -> bool:
    # 点标题区, 避免点页脚穿透底层(项目既有约定)
    return close_reward_popup(eng, ("恭喜获得", "点击任意处关闭"),
                              REWARD_REGION, tag="乐园", confirm=True)


def _claim_online(eng: EnginePort) -> bool:
    """在线领取。返回 False=确认失败（页签不可达/点击后无奖励弹窗）；无可领=True。"""
    print("\n[乐园] --- 在线领取 ---")
    if not _click_tab(eng, "在线领取"):
        return False
    blocks = [b for b in eng.ocr_blocks(None)
              if "一键领取" in str(b.get("text", ""))]
    if not blocks:
        print("    [乐园] 无「一键领取」按钮 = 已领完/无奖励, 跳过")
        return True
    btn = blocks[0]
    if not _button_enabled(eng, btn):
        print("    [乐园] 一键领取置灰, 跳过")
        return True
    eng.click_abs(int(btn["center"][0]), int(btn["center"][1]))
    time.sleep(1.5)
    if _reward_wait(eng, 8.0) is not None:
        _close_reward(eng)
        return True
    print("    [乐园] 一键领取后未见奖励弹窗(登记失败)")
    return False


# ---------------- 每日任务 ----------------

def _read_task_row(eng: EnginePort, name: str):
    """任务名行锚定: 返回 (name_block, progress(n,total), button_block) 或 None。"""
    blocks = eng.ocr_blocks(None)
    h = eng.screen_h or 1
    name_b = next((b for b in blocks if name in str(b.get("text", ""))), None)
    if name_b is None:
        return None
    ny = name_b["center"][1]
    row = [b for b in blocks if abs(b["center"][1] - ny) <= 0.075 * h]
    prog = None
    for b in row:
        m = NUM_PAIR_RE.search(str(b.get("text", "")))
        if m and b["center"][0] < 0.70 * (eng.screen_w or 1):
            prog = (int(m.group(1)), int(m.group(2)))
            break
    btn = None
    for b in row:
        t = str(b.get("text", ""))
        if ("领取" in t or "兑换" in t) and b["center"][0] > 0.72 * (eng.screen_w or 1):
            if btn is None or abs(b["center"][1] - ny) < abs(btn["center"][1] - ny):
                btn = b
    return name_b, prog, btn


def _handle_exchange(eng: EnginePort, name: str) -> bool:
    """兑换任务。返回 False=点击后无奖励弹窗；任务行缺失/置灰/按钮缺失按跳过处理。"""
    print(f"\n[乐园] --- 兑换: {name} ---")
    row = _read_task_row(eng, name)
    if row is None:
        print(f"    [乐园] 未找到任务行「{name}」, 跳过")
        return True
    _, progress, btn = row
    print(f"    [乐园] 进度={progress} 按钮={btn.get('text') if btn else None}")
    if btn is None:
        print("    [乐园] 未找到「兑换」按钮, 跳过")
        return True
    if not _button_enabled(eng, btn):
        print("    [乐园] 兑换置灰(花朵不足), 跳过")
        return True
    eng.click_abs(int(btn["center"][0]), int(btn["center"][1]))
    time.sleep(1.5)
    if _reward_wait(eng, 8.0) is not None:
        _close_reward(eng)
        return True
    print(f"    [乐园] 兑换「{name}」后未见奖励弹窗(登记失败)")
    return False


def _handle_water(eng: EnginePort) -> bool:
    """浇水任务。返回 False=点击后无奖励弹窗；未达 5/5/按钮缺失/置灰按跳过处理。"""
    print("\n[乐园] --- 给他人浇水5次 ---")
    row = _read_task_row(eng, "给他人浇水5次")
    if row is None:
        print("    [乐园] 未找到浇水任务行, 跳过")
        return True
    _, progress, btn = row
    print(f"    [乐园] 进度={progress}")
    if progress != (5, 5):
        print("    [乐园] 未达 5/5, 不领取")
        return True
    if btn is None:
        print("    [乐园] 未找到「领取」按钮, 跳过")
        return True
    if not _button_enabled(eng, btn):
        print("    [乐园] 领取置灰, 跳过")
        return True
    eng.click_abs(int(btn["center"][0]), int(btn["center"][1]))
    time.sleep(1.5)
    if _reward_wait(eng, 8.0) is not None:
        _close_reward(eng)
        return True
    print("    [乐园] 浇水任务领取后未见奖励弹窗(登记失败)")
    return False


def _return_to_daily(eng: EnginePort) -> bool:
    """购买种子界面关闭后回到花仙乐园每日任务页。"""
    joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
    if "累计在线时间" in joined or "每日任务" in joined:
        return _click_tab(eng, "每日任务")
    if "GO" in joined or "宝藏扭蛋" in joined or "获取" in joined:
        if eng.click_text(["获取骰子", "获取"], region_rel=[0.0, 0.10, 0.18, 0.26],
                          min_score=0.3, no_fallback=True):
            time.sleep(1.5)
            return _click_tab(eng, "每日任务")
    # 兜底: 重新走家园->菜单->花仙乐园
    return _open_fairyland(eng) and _click_tab(eng, "每日任务")


def _handle_bean(eng: EnginePort) -> bool:
    """仙豆兑换花种任务。返回 False=任务进行中确认失败；行缺失/不可读按跳过处理。"""
    print("\n[乐园] --- 园艺店仙豆兑换花种3次 ---")
    row = _read_task_row(eng, "园艺店仙豆兑换花种3次")
    if row is None:
        print("    [乐园] 未找到仙豆任务行, 跳过")
        return True
    _, progress, btn = row
    print(f"    [乐园] 进度={progress}")
    if progress is None:
        print("    [乐园] 进度未读到, 不领取")
        return True
    n, total = progress
    if n < total:
        need = total - n
        print(f"    [乐园] 未完成 {n}/{total}: 跳购买种子补 {need} 次白色铃兰种子")
        # 任务行内「兑换花种」快捷按钮（x 约 0.573, y 与任务名同排）
        if not eng.click_text(["兑换花种"], region_rel=[0.50, 0.38, 0.65, 0.49],
                              min_score=0.3, no_fallback=True):
            print("    [乐园] 未找到「兑换花种」(登记失败)")
            return False
        time.sleep(2.0)
        # 等购买种子界面
        t0 = time.time()
        while time.time() - t0 < 8:
            joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
            if "购买种子" in joined or "白色铃兰种子" in joined:
                break
            time.sleep(1.0)
        for i in range(need):
            print(f"    [乐园] 购买白色铃兰种子 第 {i + 1}/{need} 次")
            if not buy_seed_in_shop(eng, "白色铃兰种子", 1):
                print("    [乐园] 购买种子失败, 关闭购买界面")
                eng.close_dialog()
                return False
        # 关闭购买种子界面 -> 花仙乐园
        eng.close_dialog()
        time.sleep(1.5)
        if not _return_to_daily(eng):
            print("    [乐园] 关闭购买界面后未能回到每日任务(登记失败)")
            return False
        # 重新读任务; 3/3 才领取
        t0 = time.time()
        while time.time() - t0 < 6:
            row = _read_task_row(eng, "园艺店仙豆兑换花种3次")
            if row is not None and row[1] == (total, total):
                break
            time.sleep(1.0)
        if row is None or row[1] != (total, total):
            print(f"    [乐园] 购买后进度未到 {total}/{total}: "
                  f"{row[1] if row else None}, 登记失败")
            return False
        _, progress, btn = row
        print(f"    [乐园] 购买后进度={progress}")
    if btn is None:
        print("    [乐园] 未找到「领取」按钮, 跳过")
        return True
    if not _button_enabled(eng, btn):
        print("    [乐园] 领取置灰, 跳过")
        return True
    eng.click_abs(int(btn["center"][0]), int(btn["center"][1]))
    time.sleep(1.5)
    if _reward_wait(eng, 8.0) is not None:
        _close_reward(eng)
        return True
    print("    [乐园] 仙豆任务领取后未见奖励弹窗(登记失败)")
    return False


def _close_fairyland(eng: EnginePort) -> bool:
    """关闭花仙乐园: 先关奖励面板(在线领取/每日任务), 再关花仙乐园主界面, 复核回家园。

    实机 2026-11-17: close_dialog 两次可分别关掉奖励面板与主界面棋盘;
    模板 close_corner_pink.png 在个别态只有 0.792, 故以 close_dialog 为主、模板为兜底。
    """
    for i in range(2):
        joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
        if "累计在线时间" in joined or "每日任务" in joined:
            print("    [乐园] 关闭奖励面板")
            eng.close_dialog()
            time.sleep(1.5)
            continue
        if "花仙乐园" in joined and ("GO" in joined or "宝藏扭蛋" in joined):
            print("    [乐园] 关闭花仙乐园主界面")
            eng.close_dialog()
            time.sleep(1.5)
            continue
        break
    joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
    if "累计在线时间" in joined or "每日任务" in joined or "花仙乐园" in joined:
        print("    [乐园] 面板关闭未确认, 尝试注册表角区关闭(粉色一致性校验)")
        # 复用 close_buttons.json 的 corner 条目(0.85 + verify_pink), 不再用裸模板 0.75:
        # 纯白「收起菜单」箭头实测 0.865 会骗过 0.75/0.85, 只有粉色否决能拦住。
        eng.close_dialog(only_types=["corner"])
        time.sleep(1.2)
    return _ensure_garden(eng)


# ---------------- 主入口 ----------------

def run_fairyland_claim(eng: EnginePort) -> bool:
    print("\n[乐园] ===== 花仙乐园领取 =====")
    if stop_requested():
        return False
    if not _open_fairyland(eng):
        _save_shot(eng, "fairyland_open_failed")
        return False

    results = [_claim_online(eng)]
    _save_shot(eng, "fairyland_online")

    if not _click_tab(eng, "每日任务"):
        results.append(False)
        ok = _close_fairyland(eng) and all(results)
        _save_shot(eng, "fairyland_end")
        print(f"[乐园] ===== 完成: 任务={results} 关闭回园={ok} =====")
        return ok
    # 等待任务列表
    t0 = time.time()
    while time.time() - t0 < 8:
        joined = " ".join(str(b.get("text", "")) for b in eng.ocr_blocks(None))
        if all(n in joined for n in ("白色雪绒花", "蓝色月季花")):
            break
        time.sleep(1.0)
    _save_shot(eng, "fairyland_daily")

    for name in ("白色雪绒花", "蓝色月季花"):
        results.append(_handle_exchange(eng, name))
    results.append(_handle_water(eng))
    results.append(_handle_bean(eng))

    close_ok = _close_fairyland(eng)
    _save_shot(eng, "fairyland_end")
    ok = close_ok and all(results)
    print(f"[乐园] ===== 完成: 任务={results} 关闭回园={close_ok} =====")
    return ok
