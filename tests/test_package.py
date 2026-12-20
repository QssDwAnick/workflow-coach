"""Exercise only the extracted artifact in a new unrelated working directory."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_clean_room_and_resume(self):
        with tempfile.TemporaryDirectory(dir=os.getenv("COACH_TEST_TMP")) as tmp:
            parent = Path(tmp)
            project = parent / "独立 项目"
            project.mkdir()

            def run(*args):
                proc = subprocess.run([sys.executable, "-I", "-B", *args], cwd=project,
                                      capture_output=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout

            archive = parent / "coach.zip"
            run(ROOT / "tools/package.py", "--out", archive)
            with zipfile.ZipFile(archive) as bundle:
                self.assertIsNone(bundle.testzip())
                self.assertTrue(all(name.startswith("workflow-coach/") for name in bundle.namelist()))
                bundle.extractall(parent)
            skill = parent / "workflow-coach"
            for file in ["SKILL.md", "agents/openai.yaml", "references/coaching.md",
                         "references/project.md", "references/kickoff.md", "scripts/coach.py"]:
                self.assertTrue((skill / file).is_file())
            cli = skill / "scripts/coach.py"
            task = ("start", "--goal", "按活动整理照片", "--step", "挑两张副本放进活动目录",
                    "--check", "数量不变，能按活动找到，原件完整")
            run(cli, *task)
            self.assertFalse(list(project.iterdir()))
            run(cli, *task, "--apply")
            for event in ("登山", "生日"):
                (project / event).mkdir()
                (project / event / "示例.txt").write_text(event, encoding="utf-8")
            count = len(list(project.glob("*/示例.txt")))
            self.assertEqual(count, 2)
            run(cli, "record", "--result", "blocked",
                "--evidence", f"仅测了 {count} 个人造目录，真实照片还未试用",
                "--next", "拿两个活动的副本验证检索", "--apply")
            handoff = run(cli, "resume")
            self.assertIn("拿两个活动的副本验证检索", handoff)
            self.assertIn("仅测了 2 个人造目录，真实照片还未试用", handoff)
            self.assertNotIn("已通过", handoff)
