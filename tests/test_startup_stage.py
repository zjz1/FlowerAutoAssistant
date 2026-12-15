# -*- coding: utf-8 -*-
"""启动阶段分流 if_stage / restart_app（2026-12-02）。

锁住三件事：
  1. 阶段判定优先级（signin/update/enter_game/login 文本优先，其次 in_game 场景，最后 need_restart）；
  2. in_game 分支只做 ensure_home，不重启、不登录；
  3. need_restart 分支才会 restart_app（先停后拉）。
"""
from __future__ import annotations

import unittest
from unittest import mock

from ocr_engine import OCREngine
from tests.fake_engine import block


class _StageFake(OCREngine):
    def __init__(self, texts, scenes=None, fg="com.taomee.hua"):
        self.screen_w, self.screen_h = 1280, 720
        self._texts = texts
        self._scenes = scenes or {}
        self._fg = fg
        self.config = {}
        self.restarts = []

    def screenshot(self):
        return object()

    def _ocr_frame(self, img, need_split=False):
        return [block(t) for t in self._texts], []

    def judge_scene(self, name, img=None, quiet=False):
        return bool(self._scenes.get(name))

    def _current_package(self):
        return self._fg

    def stop_app(self, package=""):
        self.restarts.append(("stop", package))
        return True

    def launch_app(self, package, activity="", timeout=20.0):
        self.restarts.append(("launch", package))
        return True


class DetectStageTests(unittest.TestCase):
    def _stage(self, **kw):
        return _StageFake(**kw).detect_startup_stage()[0]

    def test_signin_first(self):
        self.assertEqual(self._stage(texts=["点击签到"]), "signin")

    def test_update(self):
        self.assertEqual(self._stage(texts=["开始更新资源..(3/57)"]), "update")

    def test_enter_game(self):
        self.assertEqual(self._stage(texts=["点击进入游戏"]), "enter_game")

    def test_login_with_mask(self):
        self.assertEqual(self._stage(texts=["abc****de", "登录"]), "login")

    def test_in_game_home(self):
        self.assertEqual(self._stage(texts=["菜单"], scenes={"家园界面": True}), "in_game")

    def test_in_game_outdoor(self):
        self.assertEqual(self._stage(texts=["社交"], scenes={"户外主界面": True}), "in_game")

    def test_need_restart_when_other_app_in_front(self):
        self.assertEqual(
            self._stage(texts=["桌面"], fg="com.android.launcher"), "need_restart")

    def test_need_restart_when_front_is_game_but_unknown(self):
        self.assertEqual(self._stage(texts=["加载中"]), "need_restart")


class RestartAppTests(unittest.TestCase):
    @mock.patch("ocr_engine.engine._device.time.sleep", return_value=None)
    def test_restart_stops_then_launches(self, _sleep):
        eng = _StageFake(texts=["桌面"], fg="com.android.launcher")
        self.assertTrue(eng.restart_app())
        self.assertEqual([k for k, _ in eng.restarts], ["stop", "launch"])

    def test_target_package_falls_back_to_default(self):
        eng = _StageFake(texts=["桌面"])
        self.assertEqual(eng.target_package(), "com.taomee.hua")

    def test_target_package_prefers_config(self):
        eng = _StageFake(texts=["桌面"])
        eng.config["app_package"] = "com.example.game"
        self.assertEqual(eng.target_package(), "com.example.game")


class FinishActionTests(unittest.TestCase):
    """W1-001: close_client 必须读 schema 里的 app_package，而不是不存在的 target_package。"""

    def _eng(self, cfg):
        eng = _StageFake(texts=[])
        eng.config = cfg
        eng.adb_path = "adb"
        eng.address = "127.0.0.1:16384"
        eng._ctrl = None
        return eng

    @mock.patch("subprocess.run")
    def test_close_client_uses_app_package(self, run):
        run.return_value = mock.Mock(returncode=0, stderr=b"")
        self._eng({"app_package": "com.example.game"})._finish_action("close_client")
        cmd = run.call_args[0][0]
        self.assertEqual(cmd[-3:], ["am", "force-stop", "com.example.game"])

    @mock.patch("subprocess.run")
    def test_close_client_without_app_package_skips(self, run):
        self._eng({})._finish_action("close_client")
        run.assert_not_called()


class StartupFlowShapeTests(unittest.TestCase):
    def test_flow_has_stage_gates_and_no_launch_app(self):
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_startup.json"
        flow = json.loads(p.read_text(encoding="utf-8"))
        text = json.dumps(flow, ensure_ascii=False)
        self.assertIn('"if_stage"', text)
        self.assertIn('"restart_app"', text)
        self.assertNotIn('"launch_app"', text)
        # in_game 分支必须只有 ensure_home
        in_game = flow["steps"][2]["then"]
        self.assertEqual([s.get("type") for s in in_game], ["ensure_home"])

    def test_login_chain_waits_for_login_page(self):
        """2026-12-02 实机: 重启后游戏仍在加载页, 切号前必须等登录页出现。"""
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_startup.json"
        flow = json.loads(p.read_text(encoding="utf-8"))

        def walk(seq):
            for s in seq:
                if isinstance(s, dict):
                    yield s
                    for k in ("then", "else"):
                        if isinstance(s.get(k), list):
                            yield from walk(s[k])

        waits = [s for s in walk(flow["steps"])
                 if s.get("type") == "wait_text" and "登录" in (s.get("text") or [])]
        self.assertTrue(waits, "登录链缺少等待登录页的 wait_text")
        self.assertGreaterEqual(int(waits[0].get("timeout", 0)), 20)

    def test_login_wait_keywords_include_login_variants(self):
        """2026-12-15 F1: 登录链 wait_text 词表必须含 登录/登录其他账号。

        依据: detect_startup_stage(_device.py)判 login 的证据=整块等值「登录」/「登录其他账号」
        或含 ****; 12-14 日志登录页只有这两个词, 原词表导致 30 次探测全 MISS 白等 30s。
        """
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "flows" / "flow_startup.json"
        flow = json.loads(p.read_text(encoding="utf-8"))

        def walk(seq):
            for s in seq:
                if isinstance(s, dict):
                    yield s
                    for k in ("then", "else"):
                        if isinstance(s.get(k), list):
                            yield from walk(s[k])

        waits = [s for s in walk(flow["steps"])
                 if s.get("type") == "wait_text" and s.get("exact") is True]
        self.assertTrue(waits, "未找到登录链的 exact wait_text")
        texts = waits[0].get("text") or []
        self.assertIn("登录", texts)
        self.assertIn("登录其他账号", texts)


if __name__ == "__main__":
    unittest.main()
