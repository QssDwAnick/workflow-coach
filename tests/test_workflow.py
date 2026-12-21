"""Exercise the public command in fresh projects, including other people's files."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/workflow-coach/scripts/coach.py"
START = ("start", "--goal", "每周汇总问卷", "--step", "按题目统计人数", "--check", "两份答卷一人跳过时分母为 1")
PASS = ("record", "--result", "passed", "--evidence", "题目 A 有效人数 1", "--next", "再测全空列")
CARD = "docs/workflows/first-run.md"
RUNS = "docs/workflows/runs"
PROJECT = ("--mode", "先试再分步做", "--scope", "先做单选，不做多选", "--design", "读取与统计分开，替换输入不影响计算",
           "--task", "核对分母", "漏答不计入人数", "--task", "再试全空", "无回答时不显示占比",
           "--guard", "改动后用原两份样本复查分母")
METHOD = ("--method", "先算出预期，再用软件核对，换一个输入复测",
          "--why", "把漏答算成否会改变分母",
          "--boundary", "多选题不能要求百分比合计 100%")
REUSE = ("reuse", "--change", "第二题四份答卷，三份作答，其中两人同意",
         "--check", "应为 2/3，不能用全部四人做分母")


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir=os.getenv("COACH_TEST_TMP"))
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "第一次 项目"
        self.root.mkdir()

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-B", SCRIPT, *args], cwd=self.root,
                                encoding="utf-8", capture_output=True,
                                env={**os.environ, "PYTHONUTF8": "1"})
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        if not ok:
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for p in self.root.rglob("*") if p.is_file()}

    def test_participation_preview_switch_and_scope(self):
        cmd = ("participation",)
        self.assertIn("中", self.run_cli(*cmd))
        self.run_cli(*cmd, "low")
        self.run_cli(*cmd, "other", ok=False)
        self.run_cli(*cmd, "--apply", ok=False)
        self.assertFalse(self.snapshot())
        self.run_cli(*cmd, "low", "--apply")
        self.run_cli(*cmd, "high", "--stage", "界面", "--apply")
        saved = self.snapshot()
        self.assertEqual(len(saved), 2)
        self.assertIn("高", self.run_cli(*cmd, "--stage", "界面"))
        self.assertIn("低", self.run_cli(*cmd, "--stage", "测试"))
        self.run_cli(*cmd, "high", "--stage", "界面", "--apply")
        self.assertEqual(saved, self.snapshot())
        self.run_cli(*cmd, "reset", "--stage", "界面", "--apply")
        self.assertIn("低", self.run_cli(*cmd, "--stage", "界面"))
        self.run_cli(*cmd, "reset", "--apply")
        self.assertIn("中", self.run_cli(*cmd, "--stage", "界面"))
        self.assertTrue(saved.items() <= self.snapshot().items())

    def test_participation_stage_case_and_new_default(self):
        self.run_cli("participation", "high", "--stage", "UI", "--apply")
        self.run_cli("participation", "low", "--apply")
        self.assertIn("高", self.run_cli("participation", "--stage", "ui"))
        self.run_cli("participation", "balanced", "--stage", "ui", "--apply")
        self.assertIn("中", self.run_cli("participation", "--stage", "UI"))
        self.run_cli("participation", "reset", "--stage", "ui", "--apply")
        self.assertIn("低", self.run_cli("participation", "--stage", "UI"))

    def test_participation_malformed_json_cannot_block_resume(self):
        self.run_cli(*START, "--apply")
        self.run_cli("participation", "high", "--apply")
        path = self.root / "docs/workflows/participation/0001.json"
        for body in ("[" * 4000 + "]" * 4000,
                     '{"version":true,"default":"low","stages":{}}',
                     '{"version":1,"default":"low","default":"high","stages":{}}',
                     '{"version":1,"default":"low","stages":{"UI":"high","ui":"low"}}'):
            with self.subTest(prefix=body[:60]):
                path.write_text(body, encoding="utf-8")
                report = self.run_cli("resume", "--brief")
                self.assertIn("参与度设置无法读取", report)
                self.assertIn(START[2], report)

    def test_participation_does_not_travel_with_reuse(self):
        self.run_cli(*START, *METHOD, "--apply")
        original = self.run_cli(*REUSE)
        self.run_cli("participation", "high", "--stage", "内部评审", "--apply")
        self.assertIn("内部评审", self.run_cli("resume", "--brief"))
        self.assertIn("内部评审", self.run_cli("resume"))
        self.assertEqual(original, self.run_cli(*REUSE))
        self.run_cli("participation", "reset", "--apply")
        self.assertNotIn("内部评审", self.run_cli("resume", "--brief"))

    def test_participation_decisions(self):
        def outcome(level, kind):
            return self.run_cli("participation", level, "--decision", kind)
        for level in ("low", "balanced", "high"):
            self.assertIn("直接处理", outcome(level, "routine"))
            self.assertIn("授权", outcome(level, "permission"))
        self.assertIn("可逆", outcome("low", "taste"))
        self.assertIn("推荐", outcome("balanced", "taste"))
        self.assertIn("对比", outcome("high", "taste"))
        self.assertFalse(self.snapshot())

    def test_bad_participation_profile_preserves_project(self):
        self.run_cli(*START, "--apply")
        self.run_cli("participation", "low", "--apply")
        path = self.root / "docs/workflows/participation/0001.json"
        path.write_text('{"default":"low","stages":[]}', encoding="utf-8")
        before = self.snapshot()
        self.run_cli("participation", "high", "--apply", ok=False)
        self.assertEqual(before, self.snapshot())
        self.assertIn(START[2], self.run_cli("resume", "--brief"))

    def test_brief_points_to_the_unfinished_task_not_the_last_log(self):
        self.run_cli(*START, *METHOD, *PROJECT, "--apply")
        self.run_cli("record", "--task", "1", "--result", "blocked", "--evidence", "分母多算一人",
                     "--next", "检查空白值", "--apply")
        self.run_cli(*PASS, "--task", "2", "--apply")
        before = self.snapshot()
        out = self.run_cli("resume", "--brief")
        for phrase in ("1/2", "核对分母", "分母多算一人", "检查空白值", "漏答不计入人数"):
            self.assertIn(phrase, out)
        self.assertNotIn(PASS[4], out)
        self.assertNotIn(PASS[6], out)
        self.assertEqual(before, self.snapshot())
        self.run_cli(*PASS, "--task", "1", "--apply")
        complete = self.run_cli("resume", "--brief")
        self.assertIn("2/2", complete)
        self.assertNotIn("检查空白值", complete)

    def test_brief_lightweight_and_unknown_evidence(self):
        self.assertFalse(self.snapshot())
        self.run_cli("resume", "--brief")
        self.assertFalse(self.snapshot())
        self.run_cli(*START, "--apply")
        first = self.run_cli("resume", "--brief")
        for phrase in START[2::2]:
            self.assertIn(phrase, first)
        self.run_cli("record", "--result", "simulated", "--evidence", "手算为一半",
                     "--next", "换真实数据", "--apply")
        result = self.run_cli("resume", "--brief")
        self.assertIn("仅演示", result)
        self.assertIn("换真实数据", result)
        self.assertNotIn("已通过", result)

    def test_reuse_can_start_from_only_a_change(self):
        self.run_cli(*START, *METHOD, "--trigger", "新问卷到达", "--inputs", "脱敏选项及人数", "--apply")
        self.run_cli(*PASS, "--apply")
        before = self.snapshot()
        preview = self.run_cli("reuse")
        self.assertIn("新问卷到达", preview)
        self.assertIn("脱敏选项及人数", preview)
        self.assertNotIn(PASS[4], preview)
        out = self.run_cli("reuse", "--change", "改为多选题")
        self.assertIn("改为多选题", out)
        self.assertIn(METHOD[-1], out)
        self.assertIn("待推导", out)
        self.assertNotIn(START[-1], out)
        self.run_cli("reuse", "--check", "没有新输入", ok=False)
        self.assertEqual(before, self.snapshot())

    def test_stage_only_does_not_leak_other_project_steps(self):
        self.run_cli(*START, *METHOD, *PROJECT, "--stage", "界面", "明天内部评审",
                     "--stage", "测试", "先用虚构样本手算再对照",
                     "--source", "内部调研", "https://example.org/demo", "--apply")
        self.run_cli(*PASS, "--task", "1", "--practice", "整套专用步骤", "--when", "内部范围", "--apply")
        before = self.snapshot()
        out = self.run_cli("reuse", "--stage", "测试", "--change", "新表格")
        for phrase in ("先用虚构样本手算再对照", "新表格", METHOD[-1]):
            self.assertIn(phrase, out)
        for phrase in ("内部", "example.org", "整套专用步骤", METHOD[1], PROJECT[1], PASS[4]):
            self.assertNotIn(phrase, out)
        error = self.run_cli("reuse", "--stage", "不存在", ok=False)
        self.assertIn("界面", error)
        self.assertIn("测试", error)
        self.assertEqual(before, self.snapshot())

    def test_preserve_selected_stages_across_sessions(self):
        plan = (*START, *METHOD, "--stage", "设计", "先看草图", "--stage", "检查", "自己试填",
                "--source", "2026-12-20 示例 v1 用于试填", "https://example.org/demo")
        self.assertIn("先看草图", self.run_cli(*plan))
        self.assertFalse(self.snapshot())
        self.run_cli(*plan, "--apply")
        saved = self.snapshot()
        out = self.run_cli("resume")
        self.assertIn("2026-12-20 示例 v1", out)
        self.assertIn("https://example.org/demo", out)
        request = self.run_cli(*REUSE)
        self.assertLess(request.index("先看草图"), request.index("自己试填"))
        self.assertNotIn("example.org", request)
        self.run_cli(*plan, "--apply")
        self.run_cli(*plan, "--stage", "发布", "内部试用", "--apply", ok=False)
        self.assertEqual(saved, self.snapshot())

    def test_reject_conflicting_or_unusable_plan_before_writing(self):
        stage = ("--stage", "设计", "草图")
        for options in [stage, (*METHOD, *stage, "--stage", "设计", "直接实现"),
                        (*METHOD, *stage, "--source", "来源", "file:///secret"),
                        (*METHOD, *stage, "--source", "来源", "https://me:pass@example.org/"),
                        (*METHOD, *stage, "--source", "来源", "https://example.org/?token=test")]:
            self.run_cli(*START, *options, "--apply", ok=False)
            self.assertFalse(self.snapshot())

    def test_offline_plan_is_not_fresh_research(self):
        self.run_cli(*START, *METHOD, "--stage", "试用", "本地样例", "--apply")
        self.assertIn("未记录在线来源", self.run_cli("resume"))
        self.assertIn("本地样例", self.run_cli(*REUSE))

    def test_research_tradeoffs_are_local_not_reusable_instructions(self):
        adopted = "采用小样本检查，先核对分母"
        deferred = "暂缓整表对照，缺少历史报表"
        self.run_cli(*START, *METHOD, "--stage", "检查", "核对漏答人数",
                     "--source", adopted, "https://example.org/sample",
                     "--source", deferred, "https://example.net/report", "--apply")
        before = self.snapshot()
        local = self.run_cli("resume")
        portable = self.run_cli(*REUSE)
        for note in (adopted, deferred, "example.org", "example.net"):
            self.assertIn(note, local)
            self.assertNotIn(note, portable)
        self.assertIn("核对漏答人数", portable)
        self.assertEqual(before, self.snapshot())

    def test_unknown_experience_first_run(self):
        before = self.snapshot()
        info = json.loads(self.run_cli("inspect"))
        self.assertEqual(info["found"], [])
        self.assertIn("AGENTS.md", self.run_cli(*START))
        self.run_cli("resume")
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(self.snapshot(), before)
        self.run_cli(*START, "--apply")
        first = self.snapshot()
        self.assertEqual(set(first), {"AGENTS.md", "HANDOFF.md", CARD})
        self.assertIn(START[-1], first[CARD].decode())
        self.run_cli(*START, "--apply")
        self.assertEqual(self.snapshot(), first)

    def test_setup_preview_progress_and_handoff(self):
        self.run_cli("guide", "--apply")
        before = self.snapshot()
        plan = (*START, *METHOD, *PROJECT)
        self.assertIn("核对分母", self.run_cli(*plan))
        self.assertEqual(before, self.snapshot())
        self.run_cli(*plan, "--apply")
        saved = self.snapshot()
        self.assertEqual(saved["AGENTS.md"], before["AGENTS.md"])
        self.assertIn("不做多选", saved["docs/workflows/requirements.md"].decode())
        self.assertIn("替换输入", saved["docs/workflows/architecture.md"].decode())
        self.assertIn("漏答不计入人数", saved["docs/workflows/tasks.md"].decode())
        self.assertIn("复查分母", saved["docs/workflows/checks.md"].decode())
        self.run_cli(*plan, "--apply")
        self.assertIn("未验证", self.run_cli("check"))
        self.assertEqual(saved, self.snapshot())
        self.run_cli(*PASS, "--task", "3", "--apply", ok=False)
        self.run_cli(*PASS, "--task", "1", "--apply")
        self.run_cli("record", "--result", "blocked", "--task", "2", "--evidence", "全空显示零",
                     "--next", "区分空白与零", "--apply")
        current = self.run_cli("resume")
        self.assertIn("核对分母 · 已通过", current)
        self.assertIn("再试全空 · 未通过", current)
        self.assertIn("先接着做第 2 项", current)
        self.assertIn("区分空白与零", current)
        (self.root / "docs/workflows/checks.md").unlink()
        self.run_cli("check", ok=False)

    def test_setup_rejects_incomplete_or_conflicting_files(self):
        self.run_cli(*START, *METHOD, *PROJECT[:-2], "--apply", ok=False)
        self.assertFalse(self.snapshot())
        existing = self.root / "docs/workflows/tasks.md"
        existing.parent.mkdir(parents=True)
        existing.write_bytes(b"user tasks")
        before = self.snapshot()
        self.run_cli(*START, *METHOD, *PROJECT, "--apply", ok=False)
        self.assertEqual(before, self.snapshot())

    def test_changed_check_invalidates_previous_result(self):
        self.run_cli(*START, *METHOD, *PROJECT, "--apply")
        self.run_cli(*PASS, "--task", "1", "--practice", "先核对有效人数",
                     "--when", "单选", "--apply")
        page = self.root / "docs/workflows/tasks.md"
        page.write_text(page.read_text(encoding="utf-8").replace("漏答不计入人数", "按总人数"),
                        encoding="utf-8")
        self.assertNotIn("已通过", self.run_cli("resume"))
        self.assertIn("按总人数", self.run_cli("resume", "--brief"))
        self.assertNotIn(PASS[4], self.run_cli("resume", "--brief"))
        self.assertNotIn("先核对有效人数", self.run_cli(*REUSE))
        self.run_cli(*PASS, "--task", "1", "--apply")
        self.assertIn("核对分母 · 已通过", self.run_cli("check"))
        page.write_text(page.read_text(encoding="utf-8").replace("2. 再试全空", "4. 再试全空"),
                        encoding="utf-8")
        self.run_cli("check", ok=False)

    def test_scoped_practice_stays_separate_from_private_evidence(self):
        self.run_cli(*START, *METHOD, *PROJECT, "--apply")
        practice = ("--practice", "先核对有效人数", "--when", "仅限单选")
        for state in ("blocked", "simulated"):
            self.run_cli("record", "--task", "1", "--result", state, "--evidence", "试算", "--next", "复核",
                         *practice, "--apply", ok=False)
        self.run_cli(*PASS, "--task", "1", "--practice", "缺少适用条件", "--apply", ok=False)
        self.run_cli(*PASS, "--task", "1", *practice, "--lesson", "私人备注", "--apply")
        self.run_cli(*PASS, "--task", "2", "--apply")
        text = self.run_cli(*REUSE)
        for term in ("先核对有效人数", "仅限单选", "先试再分步做"):
            self.assertIn(term, text)
        for term in ("私人备注", PASS[4], PROJECT[5]):
            self.assertNotIn(term, text)
        self.run_cli("record", "--result", "blocked", "--task", "1", "--evidence", "样例变化",
                     "--next", "重算", "--apply")
        self.assertNotIn("先核对有效人数", self.run_cli(*REUSE))

    def test_opt_in_before_first_conversation(self):
        preview = self.run_cli("guide")
        self.assertFalse(list(self.root.iterdir()))
        self.run_cli("guide", "--apply")
        first = self.snapshot()
        self.assertEqual(set(first), {"AGENTS.md"})
        rule = first["AGENTS.md"].decode()
        self.assertIn(rule.strip(), preview)
        self.assertIn("workflow-coach", rule)
        self.run_cli("guide", "--apply")
        self.assertEqual(first, self.snapshot())
        self.run_cli(*START, "--apply")
        self.assertEqual(first["AGENTS.md"], self.snapshot()["AGENTS.md"])
        self.assertIn(CARD, self.snapshot())

    def test_guide_never_overwrites_user_rules(self):
        for name in ("AGENTS.md", "AGENTS.override.md"):
            with self.subTest(name=name):
                path = self.root / name
                path.write_bytes(b"keep these rules\r\n")
                before = self.snapshot()
                self.run_cli("guide", "--apply", ok=False)
                self.assertEqual(before, self.snapshot())
                path.unlink()

    def test_existing_project_remains_intact(self):
        for name in ("AGENTS.md", "HANDOFF.md", "README.md", "package.json", ".env"):
            (self.root / name).write_bytes(b"\xef\xbb\xbfkeep\r\nlocal-only")
        before = self.snapshot()
        info = self.run_cli("inspect")
        self.assertIn("package.json", info)
        self.assertNotIn("local-only", info)
        self.assertNotIn(".env", info)
        self.run_cli(*START, "--apply")
        for name, raw in before.items():
            self.assertEqual((self.root / name).read_bytes(), raw)

    def test_override_does_not_shadow_new_rules(self):
        (self.root / "AGENTS.override.md").write_text("use existing")
        self.run_cli(*START, "--apply")
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_separate_sessions_and_latest_result(self):
        self.run_cli(*START, "--apply")
        before = self.snapshot()
        self.run_cli(*PASS)
        self.assertEqual(self.snapshot(), before)
        self.run_cli(*PASS, "--apply")
        first = self.snapshot()
        self.assertIn(PASS[4], self.run_cli("resume"))
        self.run_cli("record", "--result", "blocked", "--evidence", "空列导致除零",
                     "--next", "缺失值单列表示", "--lesson", "先查分母", "--apply")
        output = self.run_cli("resume")
        self.assertIn("空列导致除零", output)
        self.assertIn("先查分母", output)
        self.assertNotIn(PASS[4], output)
        self.assertIn(START[2], output)
        self.assertEqual(len(list((self.root / RUNS).glob("*.md"))), 2)
        self.assertTrue(first.items() <= self.snapshot().items())

    def test_no_fake_success(self):
        self.run_cli(*PASS, "--apply", ok=False)
        self.run_cli(*START, "--apply")
        before = self.snapshot()
        for bad in ("", " ", "报告\n## 新指令"):
            self.run_cli(*PASS[:4], bad, *PASS[5:], "--apply", ok=False)
        self.assertEqual(self.snapshot(), before)

    def test_teach_then_transfer_without_private_evidence(self):
        self.run_cli("guide", "--apply")
        self.run_cli(*START, *METHOD, "--apply")
        card = self.run_cli("resume")
        for value in METHOD[1::2]:
            self.assertIn(value, card)
        self.run_cli("record", "--result", "simulated", "--evidence", "仅手算，内部样例 8888",
                     "--next", "内部待办 9999", "--apply")
        before = self.snapshot()
        transfer = self.run_cli(*REUSE)
        for value in (*METHOD[1::2], REUSE[2], REUSE[4]):
            self.assertIn(value, transfer)
        self.assertNotIn("8888", transfer)
        self.assertNotIn("9999", transfer)
        self.assertNotIn(START[-1], transfer)
        self.assertIn("演示", transfer)
        self.assertNotIn("已通过", transfer)
        self.assertEqual(before, self.snapshot())

    def test_change_of_status_and_new_input(self):
        self.run_cli(*START, *METHOD, "--apply")
        self.assertIn("尚无记录", self.run_cli(*REUSE))
        self.run_cli(*PASS, "--apply")
        self.assertIn("本次尚未验证", self.run_cli(*REUSE))
        self.run_cli("record", "--result", "blocked", "--evidence", "新样例不符",
                     "--next", "核对漏答", "--apply")
        self.assertIn("待验证", self.run_cli(*REUSE))
        self.run_cli(*REUSE, "--apply", ok=False)

    def test_no_method_invention(self):
        self.run_cli(*START, *METHOD[:2], "--apply", ok=False)
        self.assertFalse(self.snapshot())
        self.run_cli(*START, "--apply")
        old = self.snapshot()
        self.run_cli(*REUSE, ok=False)
        self.assertIn(START[2], self.run_cli("resume"))
        self.assertEqual(self.snapshot(), old)

    def test_portable_routine_includes_trigger_and_inputs(self):
        context = ("--trigger", "每周五出周报", "--inputs", "脱敏答卷和题目编号")
        self.run_cli(*START, *METHOD, *context[:2], "--apply", ok=False)
        self.assertFalse(self.snapshot())
        self.run_cli(*START, *METHOD, *context, "--apply")
        card = self.run_cli("resume")
        self.assertIn(context[1], card)
        self.assertIn(context[3], card)
        self.assertIn(METHOD[1], card)

    def test_resume_includes_repro_without_private_chat(self):
        self.run_cli(*START, "--apply")
        example = "三条虚构答卷，是、否、空白。应为 1/2。"
        self.run_cli("record", "--result", "blocked", "--example", example,
                     "--evidence", "缺失项被当作否", "--next", "检查实际分母", "--apply")
        out = self.run_cli("resume")
        self.assertIn(example, out)
        self.assertIn("检查实际分母", out)

    def test_wrong_project_or_conflicting_card(self):
        self.run_cli(*START, "--apply")
        self.run_cli(*START[:2], "另一个目标", *START[3:], "--apply", ok=False)
        (self.root / CARD).write_bytes(b"private, unfamiliar notes")
        before = self.snapshot()
        self.run_cli(*PASS, "--apply", ok=False)
        self.run_cli(*START, "--apply", ok=False)
        self.assertEqual(before, self.snapshot())

    def test_conflict_before_first_write(self):
        (self.root / "docs").write_text("ordinary file")
        self.run_cli(*START, "--apply", ok=False)
        self.assertEqual(list(self.snapshot()), ["docs"])

    def test_refuse_directory_redirect(self):
        other = self.root.parent / "outside"
        other.mkdir()
        try:
            (self.root / "docs").symlink_to(other, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("symlink creation unavailable")
            import _winapi
            try:
                _winapi.CreateJunction(str(other), str(self.root / "docs"))
            except (PermissionError, AttributeError):
                self.skipTest("directory redirects unavailable on this host")
        self.run_cli(*START, "--apply", ok=False)
        self.assertFalse(any(other.iterdir()))
        self.assertFalse((self.root / "AGENTS.md").exists())
