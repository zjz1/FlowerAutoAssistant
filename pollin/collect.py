# -*- coding: utf-8 -*-
"""pollin 单个好友采集：进好友花园 -> 快捷操作 -> 一键采粉 -> 收菜单/关弹窗。

Stage 5（2026-11-17）自单文件 pollin.py 拆出，函数体与注释原样保留。
依赖方向：navigation + popups + primitives → 本模块；runner 依赖本模块。
"""
from __future__ import annotations

import os
import time

from core.ports import EnginePort
from ocr_engine import stop_requested

from .constants import (BASE, HOUSE_DX_REL, HOUSE_DY_REL, MERGE_Y_REL,
                        QUICK_ACTION_REGION)
from .list_panel import scan_marks
from .navigation import ensure_home, in_garden, in_list, wait_enter_garden
from .popups import (dismiss_no_pollen_popup, dismiss_reward_popup,
                     escape_overlay, no_pollen_popup)
from .primitives import click_btn_fine, frame_diff, has, wait_stable, wait_until


def close_quick_action_menu(eng: EnginePort, img=None) -> bool:
    """收起「快捷操作」菜单。返回 True=点击后确认已收起。

    2026-11-18: 旧实现误用 BOTTOM_BAR_REGION(社交区 x0.28~0.55)定位「快捷操作」
    (实测 x≈0.69) -> 区域外, 永不命中(日志自带「区域外含同字块」警告)。
    改用专用带 QUICK_ACTION_REGION + exact: 区域完整覆盖按钮文本, 右侧合并块
    「快捷操作种植箱」由 exact 拒绝。未命中/点击后仍在屏均如实打印并返回 False,
    交后续奖励弹窗与「社交」点击兜底; 不重试点击(防把刚关上的菜单又点开)。
    """
    img = img if img is not None else eng.screenshot()
    if not has(eng, "采粉", img=img):
        return False
    pt = eng.locate(["快捷操作"], img=img, exact=True,
                    region_rel=QUICK_ACTION_REGION, min_score=0.5)
    if pt is None:
        print(f"    [采集] 收「快捷操作」菜单未命中(区域 {QUICK_ACTION_REGION}), "
              "交后续弹窗/社交点击兜底")
        return False
    print(f"    [采集] 收「快捷操作」菜单 ({pt.x},{pt.y})")
    eng.click_abs(pt.x, pt.y)
    time.sleep(1.5)
    if has(eng, "采粉", img=eng.screenshot()):
        print("    [采集] 「快捷操作」菜单点击后仍在屏(可能被吞), "
              "交后续弹窗/社交点击兜底")
        return False
    return True


def _no_pollen_after_timeout(eng: EnginePort, img) -> bool:
    """5s 无显著帧差后的复核：弹窗在屏 -> 关掉并按 empty 处理(返回 True)。

    2026-11-18 实机：`点采粉后画面变化` 5s 超时，但下一步 open_friend_list 立即
    发现「没有花粉」提示框 —— 小/半透明弹窗的帧差可能低于 0.02，或弹窗晚于窗口
    出现。这里在判 fail 前补一次弹窗复核，避免把 empty 误记为 fail；不改变点击/
    等待逻辑，查不到弹窗仍按 fail 处理。
    """
    if not no_pollen_popup(eng, img):
        return False
    print("    [采集] 5s 无显著帧差, 但「没有花粉」提示框在屏 -> 按 empty 处理")
    dismiss_no_pollen_popup(eng, img)
    return True


def _retry_with_fresh_mark(eng: EnginePort, x, y) -> bool:
    """三次同坐标点击被吞后的兜底: 重扫当前好友列表, 用最近的绿花标记重算家园图标再点一次。

    2026-12-02: 11-29 日志 L655-677 / L964-986 两个槽位连续 3 次点击均停在好友列表,
    原实现只用最初扫描坐标 (x,y) 重试; 列表刷新/输入队列延迟后坐标可能已偏移。
    这里只做**一次**重扫兜底: 找不到邻近标记或仍失败即返回 False, 交外层记 fail,
    不无限重试(防假标记重试风暴)。
    """
    img = eng.screenshot()
    if not in_list(eng, img):
        return False
    try:
        fresh = scan_marks(eng, img)
    except Exception as e:  # noqa: BLE001
        print(f"    [采集] 重扫可采粉标记失败(不影响本轮): {e}")
        return False
    if not fresh:
        return False
    y_thr = MERGE_Y_REL * (eng.screen_h or 1)
    x_thr = 0.05 * (eng.screen_w or 1)
    near = [(mx, my) for mx, my in fresh
            if abs(my - y) <= y_thr and abs(mx - x) <= x_thr]
    if not near:
        return False
    nx, ny = min(near, key=lambda p: abs(p[1] - y))
    hx = nx + int(HOUSE_DX_REL * eng.screen_w)
    hy = ny + int(HOUSE_DY_REL * eng.screen_h)
    print(f"    [采集] 三次点击被吞, 重扫标记后兜底重试 ({hx},{hy}) "
          f"(绿花角标 {nx},{ny})")
    wait_stable(eng, 1.5)
    eng.click_abs(hx, hy)
    return wait_enter_garden(eng, 15, desc="进入好友花园(重扫坐标兜底)")


def collect_one(eng: EnginePort, x, y):
    """进好友家园 -> 快捷操作 -> 采粉。返回 ok / empty / fail。

    ⚠ 绿花是浮在家园图标**右上**的气泡角标(纯图形, 模板命中其中心), 本身不可点;
    真正可点的是它左下的「家园」图标, 故按固定相对偏移换算后再点。
    ⚠ **采完不离场**: 直接从好友花园开好友列表去下一个目标,
    只有整个类别收敛(无可采粉)时才由外层回自己家园。这样也避开了「离开→等回主界面」
    这条超时高发路径(实测 14 次采集里 12 次卡在这里)。
    """
    if not eng.screen_w or not eng.screen_h:      # 屏幕尺寸未知时偏移会算成 0
        eng.screenshot()
    hx = x + int(HOUSE_DX_REL * eng.screen_w)
    hy = y + int(HOUSE_DY_REL * eng.screen_h)
    print(f"  [采集] 点家园图标 ({hx},{hy}) (绿花角标 {x},{y})")

    # ⚠ 模拟器输入延迟/积压可达数十秒, 单次点击常被吞(实测真实流程多次 75s 超时,
    #   而 probe 脚本同判据 +19s 即成功) -> 进园判定改「点-等-重试」而非一次定生死。
    entered = False
    for i in range(1, 4):
        if stop_requested():
            return "fail"
        if in_garden(eng):                 # 上一轮点击可能此刻才落地
            entered = True
            break
        print(f"  [采集] 第{i}次点击家园图标")
        wait_stable(eng, 1.5)              # C3: 画面未稳定时点击易被系统丢弃
        eng.click_abs(hx, hy)
        # C1b: 点击被吞时(仍在好友列表)提前失败, 不再干等满 15s
        if wait_enter_garden(eng, 15, desc=f"进入好友花园(第{i}次)"):
            entered = True
            break
        time.sleep(2)                      # 输入队列延迟宽限: 点击可能刚落地
        if in_garden(eng):
            entered = True
            break
        img = eng.screenshot()
        if in_list(eng, img):
            print(f"    [采集] 第{i}次点击后仍在好友列表(点击被吞/未落地), 重试")
            continue
        # 未进园也未在列表 -> 点偏或误触: 存诊断画面并退出, 由外层重开列表
        import cv2
        diag = os.path.join(str(BASE / "debug"), "_enter_garden_fail.png")
        cv2.imwrite(diag, img)
        texts = [b["text"] for b in sorted(eng.ocr_direct(img, src="diag"),
                                           key=lambda b: b["score"], reverse=True)][:12]
        print(f"    [采集] 第{i}次点击后未进园也未在列表(可能点偏), 画面存 {diag}")
        print(f"    [采集] 画面文本: {texts}")
        ensure_home(eng)
        break
    if not entered:
        # 三次同坐标均被吞 -> 重扫当前页标记, 用最新坐标再试一次(2026-12-02)
        if not _retry_with_fresh_mark(eng, x, y):
            return "fail"
        entered = True
    # 已站到好友花园: 声明场景 —— 这里与「自己家园主界面」的「快捷操作/社交/离开」同名同位置,
    # 不区分场景的话均值复核会拿主界面的历史坐标来比, 无法发现点偏。
    eng.set_scene("好友花园")

    # 模拟器输入延迟/积压可达数十秒, 单次点击常被吞, 故「点-等-重试」而非一次定生死
    opened = False
    for i in range(1, 4):
        click_btn_fine(eng, ["快捷操作"])
        # 5s→8s(2026-12-02): 11-29 L444 / 12-01 L484,L716 首点后 5s 未读到「采粉」,
        # 二次点击 2s 即中; 给输入队列/菜单动画多 3s 宽限, 减少一次多余点击。
        if wait_until(eng, lambda: has(eng, "采粉"), 8, desc=f"快捷操作菜单(第{i}次)"):
            opened = True
            break
    if not opened:
        return "fail"

    click_btn_fine(eng, ["采粉"])
    # 有粉: 静默成功(菜单收起); 无粉: 弹「很抱歉, 这人花园里没有花粉可以采哦」+确定。
    # ⚠ 不能用裸「花粉」判定 —— 世界频道聊天常含「花粉」会误判,
    #   故要求「抱歉」与「确定」同时出现才算无花粉弹窗。
    # ⚠ 性能(2026-10-02): 原固定轮询等 45s; 改为「首帧比对、变化即返回」+ 上限 20s ——
    #   菜单收起/弹窗弹出都会让画面显著变化, 变化后只做一次确认 OCR 即可判定。
    base = eng.screenshot()
    changed = wait_until(eng, lambda: frame_diff(base, eng.screenshot()) >= 0.02, 5,
                         desc="点采粉后画面变化", interval=0.5)
    img = eng.screenshot()
    if not changed:
        if not _no_pollen_after_timeout(eng, img):
            print("    [采集] 点采粉后 5s 画面无变化(点击可能被吞/被气泡遮挡), 本槽位跳过")
            return "fail"
        empty = True
    else:
        empty = no_pollen_popup(eng, img)
        if empty:
            dismiss_no_pollen_popup(eng, img)
        elif has(eng, "采粉", img=img):
            # 画面已变化但「一键采粉」菜单仍在(2026-10-04, 协作区 zcode-20261004):
            # 旧判据把它当"未确认失败"→ 当晚 7 槽位全 fail、采粉 0 收获。实机观察:
            # 「一键采粉」点击后菜单**不会自动关闭**, 菜单残留属正常态; 点采粉后画面已变化
            # 即采集生效(花粉动画/数值变化)。菜单残留≠失败 —— 判定放宽为成功,
            # 下方统一收菜单。(是否真采到以游戏内花粉数为准, 待实机确认)
            print("    [采集] 采集生效(画面已变化; 快捷菜单未自动关闭属正常), 继续收菜单")
        else:
            print("    [采集] 静默成功(有花粉)")

    # 收「快捷操作」菜单(否则挡住底栏「社交」): 专用区域 + exact ——
    # 旧 click_text(["快捷操作"]) 会命中 OCR 合并块(如「快捷操作种植箱」)并取其中心, 该点可能
    # **越出屏幕**(2026-10-14 日志实测 (883,773), 屏高仅 720) -> 菜单没真正收起。
    close_quick_action_menu(eng)
    # 2026-10-14 修复: 采粉后会弹「点击任意处关闭」型半透明奖励弹窗, 必须在此关掉 ——
    # 该弹层半透明, 底层按钮仍可见 -> in_garden() 仍 HIT; 随后开列表走花园分支时
    # 「社交」被弹层遮挡, OCR 整词 MISS -> 归类中止(本轮日志: 采 1 次即中止)。
    dismiss_reward_popup(eng)
    if not has(eng, "社交", img=eng.screenshot(), min_score=0.5):
        escape_overlay(eng)
    return "empty" if empty else "ok"
