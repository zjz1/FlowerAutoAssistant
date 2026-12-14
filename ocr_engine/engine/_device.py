"""设备连接/截图/点击/滑动/返回键。

E01(batch-03, 2026-11-14) 自单文件 ocr_engine.py 机械拆包: 本文件各段为原文件对应
行段的**逐行原文**(唯 __file__ 锚点因包层级 +1 机械重锚定, 见 ast_hash_compare.py
allowlist)。行为等价口径: 帧集回归 0 退化 + 闸门全绿 + import 面零改动。
原行段映射: evidence/batch-03/tiles_manifest.json。
"""
from __future__ import annotations

import os
import re
import subprocess
import threading
import time

from pathlib import Path

import numpy as np

from .._failures import report_failure
from ._stop import stop_guarded

# 2026-12-02: 启动阶段默认游戏包名(config.app_package 为空时的兜底)。
DEFAULT_GAME_PACKAGE = "com.taomee.hua"

# W2-003: 连接串行化 —— HTTP 手动连接与后台编排连接可能并发，二者不能同时改写
# _ctrl / screen_w / screen_h。
_CONNECT_LOCK = threading.Lock()

class _DeviceMixin:
    # ---- 设备 ----

    # ---- Q04(batch-05, 2026-11-14): MAA Job 统一下发封装(wait + 成败核验, 纯观测) ----
    def _post(self, ctrl, action: str, *args, desc: str = ""):
        """`ctrl.post_<action>(*args).wait()` + Job 成败核验。返回 job 本身
        (screencap 调用方需再 .get() 取图; 其余调用点忽略返回值, 控制流与旧版一致)。

        原 7 处调用点(post_screencap/post_click/post_swipe/post_touch_down/
        post_touch_move/post_touch_up/post_stop_app)只 .wait() 不查成败 —— maa.job.Job
        既有 succeeded/failed/status 属性(venv maa/job.py:69)而本仓零使用, ADB 断连/
        点击被吞只能靠「画面没变」分钟级间接推断。本封装为**纯观测**(清单铁律):
        失败经 report_failure 打 [失败] 行(落运行日志 + WebUI 弹窗清单), 不重试、
        不改变调用方控制流 —— 判定行为零变化。
        job 无 succeeded 属性(非 MAA Job 的假引擎桩)时按旧语义不登记, 便于 mock。
        """
        job = getattr(ctrl, "post_" + action)(*args)
        job.wait()
        if not getattr(job, "succeeded", True):
            report_failure(self._module,
                           f"MAA 动作 {action} 未成功(job.succeeded=False)"
                           + (f" [{desc}]" if desc else ""))
        return job

    def connect(self) -> bool:
        # W2-003: 串行化；运行中的 HTTP 重连已由路由层 409 拦下，这里是引擎侧兜底。
        with _CONNECT_LOCK:
            return self._connect_locked()

    # SC1(2026-12-14, P1 截图加速): MuMu 专用截图加速通道。
    # 背景: 默认 ADB `screencap -p` 走 base64 管道, P0 实测 P50 538ms; MAA 的 EmulatorExtras
    # (经 MuMu 的 external_renderer_ipc.dll 直接取帧) 实测 P50 18.3ms, 约 30x。
    # 三条硬约束:
    #   ① **绝不改 screencap_methods** —— 默认值 −57(0xC7) 的 bit6 已含 EmulatorExtras(64),
    #      只加 config 即可让 MAA 的 speed_test 自选最快通道; 若只设 64 则 extras 失效时
    #      ctrl.connected=True 但截图抛 RuntimeError(P0 实测, 静默硬失败)。
    #   ② **默认 off** —— 用户 2026-12-14 要求保留原方案作备用、设置里可切换、默认走原方案。
    #   ③ **探测失败必须静默回落** —— 找不到 DLL 就不传 extras 配置, 行为与改动前逐字节一致。
    _MUMU_DLL_REL = "nx_main/sdk/external_renderer_ipc.dll"

    def _resolve_mumu_root(self) -> str:
        """定位 MuMu 安装根(含 nx_main/sdk/external_renderer_ipc.dll 的那一级)。

        顺序: ① config 的 mumu_path(手工指定优先) → ② 从 adb_path 反推(adb 在 <root>/nx_main/ 下)
              → ③ 常见安装位置。全部失败返回 ""(调用方据此不传 extras 配置)。
        只做存在性判断, 不加载 DLL、不读内容 —— 探测本身零副作用。
        """
        cands: list[str] = []
        manual = str(self.config.get("mumu_path") or "").strip()
        if manual:
            cands.append(manual)
        adb_dir = Path(str(self.adb_path)).parent
        if adb_dir.name.lower() == "nx_main":
            cands.append(str(adb_dir.parent))
        cands += [
            r"D:\Program Files\Netease\MuMu",
            r"C:\Program Files\Netease\MuMu",
            r"D:\Netease\MuMu",
        ]
        for c in cands:
            try:
                if (Path(c) / self._MUMU_DLL_REL).is_file():
                    return c
            except OSError:
                continue
        return ""

    def _screencap_config(self) -> dict:
        """按 screencap_accel 生成 AdbController 的 config(不改 screencap_methods)。

        off  -> {} (原方案; 与改动前逐字节等价)
        auto -> 探测到 MuMu 根才返回 extras 配置, 否则 {} (静默回落原通道)
        on   -> 同 auto, 但探测失败会打一行提示(便于排查"为什么没加速")
        """
        mode = str(self.config.get("screencap_accel") or "off").strip().lower()
        if mode not in ("auto", "on"):
            return {}
        root = self._resolve_mumu_root()
        if not root:
            if mode == "on":
                print("[截图加速] screencap_accel=on 但未找到 MuMu "
                      f"(需存在 {self._MUMU_DLL_REL}); 本次走原 ADB 通道")
            return {}
        print(f"[截图加速] 启用 MuMu EmulatorExtras 截图加速 (root={root}); "
              f"若该通道不可用 MAA 会自动回落 ADB")
        return {"extras": {"mumu": {"enable": True, "path": root, "index": 0}}}

    def _connect_locked(self) -> bool:
        from maa.controller import AdbController
        from maa.toolkit import Toolkit

        Toolkit.init_option("./")
        # SC1: config 由 screencap_accel 决定; 默认 off -> {} -> 与原实现完全一致。
        # ⚠ 不传 screencap_methods: 保持默认 −57(0xC7, bit6 已含 EmulatorExtras),
        #   让 MAA speed_test 自选并在 extras 失效时自动回落 ADB。
        ctrl = AdbController(adb_path=self.adb_path, address=self.address,
                             config=self._screencap_config())
        ctrl.post_connection().wait()
        if not ctrl.connected:
            print("[错误] 连接失败")
            return False
        self._ctrl = ctrl
        self.debug_click = bool(os.environ.get("FAA_DEBUG_CLICK", ""))
        self._click_seq = 0
        if self.debug_click:
            self.debug_dir = Path(__file__).resolve().parent.parent.parent / "data" / "click_debug"
            self.debug_dir.mkdir(parents=True, exist_ok=True)
        # 连接即读取画面尺寸(2026-10-06 用户要求, 2026-10-07 细化为两套):
        # ① 工作区(screen_w/h): MAA 首帧, 先清零再探, 重连/换模拟器必拿当前值, 供
        #    全部相对坐标运算使用(与 MAA 点击同空间, 自洽);
        # ② 实机分辨率(display_w/h): adb 原生截图直读(不经 MAA 长边缩放), 供 WebUI
        #    展示与用户多分辨率适配决策; 读取失败时置 0, WebUI 回退显示工作区。
        self.screen_w = 0
        self.screen_h = 0
        accel_mode = str(self.config.get("screencap_accel") or "off").strip().lower()
        _accel_t0 = time.perf_counter()
        if self.screenshot() is not None:
            first_ms = (time.perf_counter() - _accel_t0) * 1000
            print(f"[连接] 引擎工作区: {self.screen_w}x{self.screen_h}")
            # SC1: 截图通道复核 —— P0 实测 extras ≈18ms / ADB ≈540ms, 用首帧耗时判别
            # (MAA 无公开 API 暴露 speed_test 的选中项)。纯观测, 不改任何判定。
            # 只有用户开了加速才输出, 默认 off 时日志零漂移。通道名落 _ocr_stat, 供
            # [OCR统计] 末尾以「· 通道 xxx」追加(见 _ocr.py)。
            if accel_mode in ("auto", "on"):
                self._shot_channel = "extras" if first_ms < 100 else "adb"
                st = getattr(self, "_ocr_stat", None)
                if st is not None:
                    st["shot_channel"] = self._shot_channel
                got = "extras(加速)" if first_ms < 100 else "adb(原通道)"
                print(f"[截图加速] 首帧 {first_ms:.0f}ms -> 实际通道={got}"
                      + ("" if first_ms < 100 else
                         "；extras 未生效, 已自动回落原通道, 功能不受影响"))
        else:
            print("[连接] 警告: 连接后首帧截图失败, 工作区尺寸留待下次截图时读取")
        self.display_w, self.display_h = 0, 0
        try:
            import subprocess
            raw = subprocess.run(
                [self.adb_path, "-s", self.address, "exec-out", "screencap", "-p"],
                capture_output=True, timeout=15).stdout
            import cv2 as _cv2
            dimg = _cv2.imdecode(np.frombuffer(raw, np.uint8), _cv2.IMREAD_COLOR)
            if dimg is not None:
                self.display_h, self.display_w = dimg.shape[:2]
        except Exception as e:
            print(f"[连接] 实机分辨率直读失败(仅影响显示, 不影响运行): {e}")
        if self.display_w:
            tag = " (MAA 长边缩放)" if self.display_w != self.screen_w or self.display_h != self.screen_h else ""
            print(f"[连接] 实机分辨率: {self.display_w}x{self.display_h} / 引擎工作区: {self.screen_w}x{self.screen_h}{tag}")
        else:
            print(f"[连接] 实机分辨率未读到, 显示回退引擎工作区 {self.screen_w}x{self.screen_h}")
        return True

    @staticmethod
    def _parse_foreground_package(out: str) -> str | None:
        """从 dumpsys window/activity 输出解析前台包名(2026-11-22 启动模块)。"""
        for pat in (
            r"mCurrentFocus=.*?\s([\w.]+)/[\w.$]+",
            r"mFocusedApp=.*?\s([\w.]+)/[\w.$]+",
            r"mResumedActivity.*?\s([\w.]+)/[\w.$]+",
        ):
            m = re.search(pat, out or "")
            if m:
                return m.group(1)
        return None

    def _current_package(self) -> str | None:
        """读取当前前台包名; 读不到返回 None(调用方退化为启动后固定等待)。"""
        for args in (["dumpsys", "window"], ["dumpsys", "activity", "activities"]):
            try:
                r = subprocess.run(
                    [self.adb_path, "-s", self.address, "shell", *args],
                    capture_output=True, timeout=10, text=True,
                    encoding="utf-8", errors="replace")
            except Exception:
                continue
            pkg = self._parse_foreground_package(r.stdout or "")
            if pkg:
                return pkg
        return None

    def launch_app(self, package: str, activity: str = "", timeout: float = 20.0) -> bool:
        """启动/切到小花仙(2026-11-22): 优先 MAA post_start_app, 回退 adb monkey/am start。

        不截图、不 OCR、不点击。package 为空 -> 跳过并返回 True(保持旧行为)。
        已在前台 -> 跳过。启动后轮询前台包名; 读不到前台信息时固定等待 2s 后放行。
        """
        package = (package or "").strip()
        activity = (activity or "").strip()
        if not package:
            print("  [启动] 未配置 app_package, 跳过自动启动(需手动先打开游戏)")
            return True
        fg = self._current_package()
        if fg == package:
            print(f"  [启动] 小花仙已在前台, 跳过启动: {package}")
            return True
        can_check = fg is not None
        started = False
        ctrl = getattr(self, "_ctrl", None)
        if ctrl is not None and hasattr(ctrl, "post_start_app"):
            try:
                job = self._post(ctrl, "start_app", package, desc=f"启动 {package}")
                started = bool(getattr(job, "succeeded", True))
                if started:
                    print(f"  [启动] 经 MaaFw post_start_app 启动: {package}")
            except Exception as e:  # noqa: BLE001
                print(f"  [启动] MaaFw post_start_app 失败: {e}; 回退 adb")
        if not started:
            if activity:
                cmd = [self.adb_path, "-s", self.address, "shell",
                       "am", "start", "-n", f"{package}/{activity}"]
            else:
                cmd = [self.adb_path, "-s", self.address, "shell",
                       "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1"]
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=15, text=True,
                                   encoding="utf-8", errors="replace")
                if r.returncode != 0:
                    report_failure(self._module,
                                   f"启动 App 失败: {package} (adb 返回 {r.returncode})")
                    print(f"  [启动] 启动失败: {package} (adb 返回 {r.returncode})")
                    return False
                print(f"  [启动] 已下发启动指令: {package}"
                      + (f" / {activity}" if activity else " (Launcher Intent)"))
            except Exception as e:  # noqa: BLE001
                report_failure(self._module, f"启动 App 异常: {package}: {e}")
                print(f"  [启动] 启动异常: {package}: {e}")
                return False
        if not can_check:
            time.sleep(2)
            print("  [启动] 无法读取前台包名, 按已启动继续(后续更新守卫兜底)")
            return True
        deadline = time.time() + max(1.0, float(timeout))
        while time.time() < deadline:
            if self._current_package() == package:
                print(f"  [启动] 小花仙已在前台: {package}")
                return True
            time.sleep(1)
        report_failure(self._module, f"启动 App 后 {timeout:g}s 未检测到前台: {package}")
        print(f"  [启动] 启动后 {timeout:g}s 未检测到前台: {package} (继续原更新守卫)")
        return False

    def target_package(self) -> str:
        """目标游戏包名: config.app_package 优先, 空则用 DEFAULT_GAME_PACKAGE(2026-12-02)。"""
        return str(self.config.get("app_package", "") or "").strip() or DEFAULT_GAME_PACKAGE

    def stop_app(self, package: str = "") -> bool:
        """关闭游戏客户端: 优先 MaaFw post_stop_app, 降级 adb am force-stop(2026-12-02)。

        与 _finish_action 的停应用口径一致; 失败只如实登记, 不重试不抛出。
        """
        pkg = (package or self.target_package()).strip()
        if not pkg:
            print("  [启动] 未配置包名, 跳过关闭客户端")
            return False
        ctrl = getattr(self, "_ctrl", None)
        if ctrl is not None and hasattr(ctrl, "post_stop_app"):
            try:
                self._post(ctrl, "stop_app", pkg, desc=f"关闭客户端 {pkg}")
                print(f"  [启动] 已关闭客户端(MaaFw): {pkg}")
                return True
            except Exception as e:  # noqa: BLE001
                print(f"  [启动] MaaFw post_stop_app 失败: {e}; 回退 adb")
        try:
            r = subprocess.run(
                [self.adb_path, "-s", self.address, "shell", "am", "force-stop", pkg],
                capture_output=True, timeout=15)
            if r.returncode == 0:
                print(f"  [启动] 已关闭客户端(adb force-stop): {pkg}")
                return True
            print(f"  [启动] adb force-stop 失败: rc={r.returncode}")
        except Exception as e:  # noqa: BLE001
            print(f"  [启动] adb force-stop 异常: {e}")
        return False

    def restart_app(self, package: str = "", activity: str = "", timeout: float = 20.0) -> bool:
        """关游戏 → 等 3s → 重开(2026-12-02): 供启动阶段的 need_restart 使用, 保证链路干净。"""
        pkg = (package or self.target_package()).strip()
        act = (activity or str(self.config.get("app_activity", "") or "")).strip()
        print(f"  [启动] need_restart: 关闭 {pkg} 后重新启动")
        self.stop_app(pkg)
        time.sleep(3.0)
        return self.launch_app(pkg, act, timeout)

    def detect_startup_stage(self, img=None) -> tuple[str, list[str]]:
        """判定当前处于启动链的哪个阶段(2026-12-02)。只读不点击。

        返回 (stage, evidence)。阶段:
          in_game     场景「家园界面」/「户外主界面」 —— 已在游戏内(默认已签到)
          signin      场景「签到中」/ OCR「点击签到」
          update      「有需要更新的内容」/「开始更新资源」/「正在检测资源更新」
          enter_game  「点击进入游戏」/「进入游戏」
          login       「登录」/ 账号掩码 xxx****xx
          need_restart 前台包名 != 目标包名(含包名为空/认不出界面) —— 需关掉重开
        """
        img = img if img is not None else self.screenshot()
        if img is None:
            print("[启动阶段] 截图失败 -> need_restart")
            return "need_restart", ["截图失败"]
        texts = [str(b.get("text", "")) for b in self._ocr_frame(img, need_split=False)[0]]

        def hit(kws):
            return [k for k in kws if any(k in t for t in texts)]

        for stage, kws in (
            ("signin", ["点击签到"]),
            ("update", ["有需要更新的内容", "开始更新资源", "正在检测资源更新"]),
            ("enter_game", ["点击进入游戏", "进入游戏"]),
        ):
            found = hit(kws)
            if found:
                print(f"[启动阶段] stage={stage} 证据={found}")
                return stage, found
        # login 收紧为「整块等于 登录/登录其他账号」或含账号掩码 ****,
        # 避免游戏内其它面板的「登录奖励」类文字误判(2026-12-02)。
        login_ev = [t for t in texts
                    if "****" in t or t.strip() in ("登录", "登录其他账号")]
        if login_ev:
            print(f"[启动阶段] stage=login 证据={login_ev[:2]}")
            return "login", login_ev[:2]
        # 场景判定(家园/户外): 同帧复用, 零额外 OCR
        try:
            if self.judge_scene("家园界面", img=img, quiet=True):
                print("[启动阶段] stage=in_game 证据=['家园界面']")
                return "in_game", ["家园界面"]
            if self.judge_scene("户外主界面", img=img, quiet=True):
                print("[启动阶段] stage=in_game 证据=['户外主界面']")
                return "in_game", ["户外主界面"]
        except Exception:  # noqa: BLE001
            pass
        # 前台包名兜底: 只要不是目标包名, 一律按 need_restart(关掉重开)
        fg = self._current_package()
        tgt = self.target_package()
        if fg != tgt:
            print(f"[启动阶段] stage=need_restart (前台={fg or '未读到'}, 目标={tgt})")
            return "need_restart", [f"foreground={fg or 'unknown'}"]
        print(f"[启动阶段] stage=need_restart (前台=目标包名但界面不可识别)")
        return "need_restart", ["界面不可识别"]

    def screenshot(self) -> np.ndarray | None:
        """截图, 并记录当前屏幕尺寸。返回 BGR ndarray。
        同时记录最近一帧 last_frame/last_frame_ts, 供 WebUI 预览在流程运行期直接复用
        (见 webui._screen) —— 引擎本就连续截图, 预览不再自己截, 消除两者对 ADB 控制器的争抢。

        Q04(batch-05): ①截图耗时并入 [OCR统计] 的 shot_n/shot_t(纯新增键, 既有键不动) ——
        输入管道是主要慢因之一(模拟器输入延迟可达数十秒), 此前 OCR/截图耗时无法分账;
        ②post_screencap 的 Job 成败经 _post 核验, 失败打 [失败] 行 —— 原 img None 时
        静默 return None, 下游只表现为「画面没变」, 分钟级延迟才暴露。判定行为零变化:
        失败时仍返回 None, 下游「画面没变」分支照旧。
        """
        t0 = time.perf_counter()
        img = self._post(self._ctrl, "screencap", desc="截图").get()
        dt = time.perf_counter() - t0
        st = getattr(self, "_ocr_stat", None)
        if st is not None:
            st["shot_n"] = st.get("shot_n", 0) + 1
            st["shot_t"] = st.get("shot_t", 0.0) + dt
        if img is None:
            return None
        # img shape = (H, W, 3)
        self.screen_h, self.screen_w = img.shape[:2]
        self.last_frame = img
        self.last_frame_ts = time.monotonic()
        return img

    @stop_guarded
    def click_abs(self, x: int, y: int) -> None:
        if getattr(self, "debug_click", False):
            self._snapshot_click(int(x), int(y))
        self._post(self._ctrl, "click", int(x), int(y), desc=f"绝对({x},{y})")
        print(f"[点击] 绝对({x},{y})")

    def _snapshot_click(self, x: int, y: int) -> None:
        """调试: 点击前截图, 用红框标注点击点并保存, 便于逐帧核对点击区域。"""
        try:
            img = self.screenshot()
            if img is None:
                return
            import cv2
            img = img.copy()
            cv2.rectangle(img, (x - 25, y - 25), (x + 25, y + 25), (0, 0, 255), 2)
            cv2.circle(img, (x, y), 5, (0, 0, 255), -1)
            self._click_seq += 1
            fp = self.debug_dir / f"click_{self._click_seq:03d}_({x}_{y}).png"
            cv2.imwrite(str(fp), img)
            self._last_snapshot = fp
            print(f"[截图] 点击区域已保存 -> {fp.name}")
        except Exception as e:
            print(f"[截图调试] 失败: {e}")

    @stop_guarded
    def click_rel(self, rx: float, ry: float) -> None:
        """按相对坐标点击 (自适应屏幕尺寸)。
        若屏幕尺寸未知(尚未截图)则先截图获取; 避免相对坐标算成 (0,0)。
        """
        if not self.screen_w or not self.screen_h:
            self.screenshot()
        if not self.screen_w or not self.screen_h:
            print("[点击] 相对坐标失败: 屏幕尺寸未知")
            return
        x = int(rx * self.screen_w)
        y = int(ry * self.screen_h)
        print(f"[点击] 相对({rx:.3f},{ry:.3f}) -> 绝对({x},{y})")
        self.click_abs(x, y)

    @stop_guarded
    def swipe_rel(self, rx1: float, ry1: float, rx2: float, ry2: float,
                  duration_ms: int = 300) -> None:
        """按相对坐标执行滑动手势(滚屏/拖动, 2026-10-06 方案一引入, 供好友列表底行补救等)。
        ⚠ 规则6边界(2026-10-06 用户裁定): 滑动是**手势动作**, 没有「识别目标」可定位 ——
        起终点是手势参数而非点击坐标, 用相对坐标随分辨率自适应, 不属被禁的『直接坐标点击』;
        点击类操作仍必须 OCR/template/场景识别实时定位后才进行。
        屏幕尺寸未知时先截图获取, 避免换算成 (0,0)。
        """
        if not self.screen_w or not self.screen_h:
            self.screenshot()
        if not self.screen_w or not self.screen_h:
            print("[滑动] 失败: 屏幕尺寸未知")
            return
        x1, y1 = int(rx1 * self.screen_w), int(ry1 * self.screen_h)
        x2, y2 = int(rx2 * self.screen_w), int(ry2 * self.screen_h)
        self._post(self._ctrl, "swipe", x1, y1, x2, y2, int(duration_ms),
                   desc=f"({x1},{y1})->({x2},{y2})")
        print(f"[滑动] 相对({rx1:.3f},{ry1:.3f})->({rx2:.3f},{ry2:.3f}) "
              f"绝对({x1},{y1})->({x2},{y2}) {duration_ms}ms")

    @stop_guarded
    def back(self) -> bool:
        """发送 Android 返回键 (adb shell input keyevent 4)。用于关闭弹窗/返回上一级。
        返回 True/False。失败时回退点击屏幕左上角。
        """
        import subprocess
        try:
            # 尝试用 adb 命令行发 keyevent (返回键 code=4)
            subprocess.run(
                [self.adb_path, "-s", self.address, "shell", "input", "keyevent", "4"],
                capture_output=True, timeout=5, check=True,
            )
            print("[back] 已发送返回键 keyevent=4")
            return True
        except Exception as e:
            print(f"[back] adb keyevent 失败({e}), 回退点击左上角")
            self.click_abs(20, 20)
            return False
