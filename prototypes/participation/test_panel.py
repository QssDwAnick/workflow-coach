"""Run separately. Tests exercise the loopback server and fresh reader processes."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import uuid

import panel


class TestPanel(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=os.getenv("COACH_TEST_TMP"))
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.chat = str(uuid.uuid4())
        self.state = panel.Channel(self.directory, self.chat)
        self.httpd = panel.make_server(self.state)
        t = threading.Thread(target=self.httpd.serve_forever, args=(0.05,), daemon=True)
        t.start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def call(self, action=None, endpoint="/level", **extra):
        c = http.client.HTTPConnection(*self.httpd.server_address, timeout=3)
        try:
            headers = {"Origin": self.httpd.origin, "Content-Type": "application/json",
                       "X-Panel": self.httpd.token, **extra}
            if action is None:
                c.request("GET", "/state", headers=headers)
            else:
                c.request("POST", endpoint, json.dumps(action), headers)
            resp = c.getresponse()
            return resp.status, resp.read()
        finally:
            c.close()

    def read(self, *args, chat=None):
        code = "import panel,sys;panel.main(sys.argv[2:], root=panel.Path(sys.argv[1]))"
        return subprocess.run([sys.executable, "-B", "-c", code,
                               str(self.directory), "read", *args], cwd=Path(__file__).parent,
                              capture_output=True, encoding="utf-8", timeout=6,
                              env={**os.environ, "CODEX_THREAD_ID": chat or self.chat})

    def test_roundtrip(self):
        self.assertEqual(json.loads(self.call()[1])["level"], "balanced")
        for level, match in [("high", "助手带路"), ("low", "按你说的做"), ("balanced", "一起商量")]:
            code, data = self.call({"level": level})
            self.assertEqual(code, 200)
            self.assertFalse(json.loads(data)["seen"])
            result = self.read("--decision", "taste")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(match, result.stdout)
            self.assertTrue(json.loads(self.call()[1])["seen"])

    def test_who_drives_the_workflow(self):
        for level, policy in [("low", "不主动加步骤"), ("balanced", "建议一个下一步"),
                              ("high", "复用已有工作流")]:
            self.call({"level": level})
            for stage in ("direction", "taste", "verify"):
                with self.subTest(level=level, stage=stage):
                    result = self.read("--decision", stage)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("助手参与度", result.stdout)
                    self.assertIn(policy, result.stdout)
                    self.assertIn("不改变授权", result.stdout)
                    self.assertIn("必要验证", result.stdout)
                    if level == "high":
                        self.assertIn("搭建", result.stdout)
                        self.assertIn("第一步", result.stdout)

    def test_no_mixed_threads_or_stale_ack(self):
        self.call({"level": "high"})
        self.assertNotEqual(self.read(chat=str(uuid.uuid4())).returncode, 0)
        self.assertFalse(json.loads(self.call()[1])["seen"])
        self.read()
        self.call({"level": "low"})
        self.call({"level": "high"})
        self.assertFalse(json.loads(self.call()[1])["seen"])
        self.state.close()
        self.assertNotEqual(self.read().returncode, 0)

    def test_guidance_focuses_on_workflow(self):
        for scene in panel.SCENES:
            for decision in panel.STAGES:
                with self.subTest(scene=scene, decision=decision):
                    text = panel.guidance("high", decision, scene=scene)
                    for required in ("当前一步", "下一步", "不出题", "只在用户追问", "明确委托"):
                        self.assertIn(required, text)
                    for obsolete in ("判断占几个", "哪两次算同一笔", "试算", "侧栏有一张", "教用户描述接口"):
                        self.assertNotIn(obsolete, text)

    def test_panel_has_one_short_description_and_no_lesson(self):
        for mode in panel.LEVELS.values():
            self.assertEqual(mode["meaning"].count("。"), 1)
            self.assertLessEqual(len(mode["meaning"]), 28)
        html = self.httpd.html.decode()
        for item in panel.SCENES.values():
            self.assertNotIn(json.dumps(item["request"]), html)
        for removed in ('id="scene"', 'id="steps"', 'id="demo"', 'id="flow"', 'id="receipt"', '<template'):
            self.assertNotIn(removed, html)

    def test_no_cross_site_changes(self):
        for hdr in ({"X-Panel": ""}, {"Origin": "https://example.com"},
                    {"Host": "example.com"}, {"Content-Type": "text/plain"}):
            self.assertEqual(self.call({"level": "high"}, **hdr)[0], 403)
        for data in ({"level":"evil"}, {"level":[]}, {"level":"low", "apply":True}):
            self.assertEqual(self.call(data)[0], 400)
        self.assertEqual(json.loads(self.call()[1])["level"], "balanced")

    def test_demo_comes_from_message_only(self):
        self.call({"level":"high"})
        for scene, hint in [("backend", "报名"), ("modeling", "保温杯"), ("frontend", "播放器")]:
            reply = self.read("--demo", scene)
            self.assertEqual(reply.returncode, 0, reply.stderr)
            self.assertIn(hint, reply.stdout)
            self.assertNotIn(hint, self.read().stdout)
            self.assertEqual(json.loads(self.call()[1]), {"level":"high", "seen":True})
        self.assertEqual(self.call({"level":"high", "scene":"backend"})[0], 400)

    def test_real_task_is_not_a_demo_and_no_web_claim(self):
        self.call({"level":"high"})
        text = self.read().stdout
        self.assertNotIn("报名", text)
        for term in ("实际联网", "原文", "适用条件", "只借", "禁网", "不出题"):
            self.assertIn(term, text)
        self.assertNotIn("实际联网", self.read("--continue-task").stdout)
        self.call({"level":"low"})
        self.assertNotIn("实际联网", self.read().stdout)

    def test_borrow_one_check_in_target_context(self):
        self.call({"level":"high"})
        example = str(panel.REPO / "examples" / "kickoff")
        result = self.read("--demo", "backend", "--reuse-from", example, "--stage", "检查")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("只借用「检查」", result.stdout)
        self.assertIn("报名", result.stdout)
        self.assertNotIn("先用虚构文件", result.stdout)
        self.assertNotIn("DESIGN.md", result.stdout)
        self.assertNotIn(example, result.stdout)
        bad = self.read("--reuse-from", example, "--stage", "未知步骤")
        self.assertIn("无法借用", bad.stdout)
        self.assertNotIn("只借用「检查」", bad.stdout)

    def test_never_mix_source_with_changed_or_closed_panel(self):
        args = SimpleNamespace(reuse_from="example", stage="检查", wait=0)
        def switch(source, stage):
            self.state.publish("high")
            return "不得用于新场景"
        with patch.object(panel, "borrow", side_effect=switch), patch("builtins.print") as output:
            with self.assertRaises(SystemExit):
                panel.read(self.state, args)
            self.assertNotIn("不得用于新场景", str(output.call_args_list))
            self.assertFalse(self.state.snapshot()["seen"])
        self.state.close()
        with patch.object(panel, "borrow") as borrow:
            with self.assertRaises(FileNotFoundError):
                panel.read(self.state, args)
            borrow.assert_not_called()

    def test_expired_and_bad_records_do_not_override(self):
        self.state.path.write_text('{"level":"high","stamp":"x"}', encoding="utf-8")
        self.assertNotEqual(self.read().returncode, 0)
        self.state.publish("low")
        os.utime(self.state.path, (time.time()-600,)*2)
        self.assertNotEqual(self.read().returncode, 0)

    def test_live_switch(self):
        timer = threading.Timer(0.45, lambda: self.call({"level": "high"}))
        timer.start()
        try:
            self.assertIn("助手带路", self.read("--wait", "2", "--decision", "taste").stdout)
        finally:
            timer.join()

    def test_stop_revokes_state_before_returning(self):
        self.read()
        self.assertEqual(self.call({}, endpoint="/stop")[0], 200)
        self.assertNotEqual(self.read().returncode, 0)
        self.assertFalse(self.state.ack.exists())
        self.assertEqual(self.call({"level": "low"})[0], 410)

    def test_sleep_does_not_prevent_clean_shutdown(self):
        os.utime(self.state.path, (time.time()-600,)*2)
        self.state.close()
        self.assertFalse(self.state.path.exists())


if __name__ == "__main__":
    unittest.main()
