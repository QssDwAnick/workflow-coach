"""Black-box installer tests. All user and Codex paths are disposable."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=os.getenv("COACH_TEST_TMP"))
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.home = self.parent / "模拟 用户"
        self.home.mkdir()
        self.profile = self.home / "配置"
        self.target = self.home / ".agents/skills/workflow-coach"
        self.rules = self.profile / "AGENTS.md"
        self.legacy = self.profile / "skills/workflow-coach"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CODEX_HOME=str(self.profile), PYTHONUTF8="1")
        archive = self.parent / "coach.zip"
        subprocess.run([sys.executable, "-I", "-B", ROOT / "tools/package.py", "--out", archive],
                       check=True, env=self.env, stdout=subprocess.PIPE)
        with zipfile.ZipFile(archive) as f:
            f.extractall(self.parent)
        self.source = self.parent / "workflow-coach"

    def invoke(self, *args, answer="", ok=True, src=None):
        proc = subprocess.run([sys.executable, "-I", "-B", (src or self.source) / "scripts/manage.py",
                               *args], cwd=self.parent, env=self.env, input=answer, timeout=20,
                              capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode == 0, ok, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout + proc.stderr

    def files(self):
        return {p.relative_to(self.home): p.read_bytes() for p in self.home.rglob("*") if p.is_file()}

    def test_chat_is_explicit_and_does_not_write_global_instructions(self):
        self.invoke(answer="2\n")
        self.assertFalse(self.profile.exists())
        self.assertIn("allow_implicit_invocation: false", (self.target / "agents/openai.yaml").read_text("utf8"))
        self.assertIn("$workflow-coach", self.invoke("status"))
        self.assertTrue((self.target / "uninstall.cmd").is_file())
        installed = self.files()
        self.invoke("chat")
        self.assertEqual(installed, self.files())
        self.invoke("uninstall", src=self.target)
        self.assertFalse(self.target.exists())
        self.invoke("uninstall")
        self.assertFalse(self.files())

    def test_global_switch_and_uninstall_preserve_edits(self):
        self.profile.mkdir()
        original = b"\xef\xbb\xbf# User rules\r\nno final newline"
        self.rules.write_bytes(original)
        other = self.home / "project/AGENTS.md"
        other.parent.mkdir()
        other.write_bytes(b"project data")
        self.invoke(answer="1\n")
        self.assertIn("allow_implicit_invocation: true", (self.target / "agents/openai.yaml").read_text("utf8"))
        self.assertIn(b"workflow-coach", self.rules.read_bytes())
        installed = self.files()
        self.invoke("global")
        self.assertEqual(installed, self.files())
        self.rules.write_bytes(self.rules.read_bytes() + b"\r\nnew text")
        self.invoke("chat", src=self.target)
        self.assertEqual(self.rules.read_bytes(), original + b"\r\nnew text")
        self.invoke("global")
        self.invoke("uninstall")
        self.assertEqual(self.rules.read_bytes(), original + b"\r\nnew text")
        self.assertEqual(other.read_bytes(), b"project data")
        self.assertFalse(self.target.exists())

    def test_fresh_global_and_override(self):
        self.invoke("global")
        self.assertTrue(self.rules.exists())
        self.invoke("uninstall")
        self.assertFalse(self.rules.exists())
        override = self.profile / "AGENTS.override.md"
        override.write_bytes(b"active")
        self.rules.write_bytes(b"default")
        self.invoke("global")
        self.assertEqual(self.rules.read_bytes(), b"default")
        self.assertIn(b"workflow-coach", override.read_bytes())
        self.invoke("uninstall")
        self.assertEqual(override.read_bytes(), b"active")

    def test_cancel_status_and_unknown_owner(self):
        self.invoke(answer="0\n")
        self.invoke("status")
        self.assertFalse(self.files())
        self.legacy.mkdir(parents=True)
        (self.legacy / "SKILL.md").write_bytes(b"private")
        old = self.files()
        for option in ("chat", "global", "uninstall"):
            self.invoke(option, ok=False)
            self.assertEqual(old, self.files())

    def test_conflict_protection(self):
        self.invoke("global")
        self.rules.write_bytes(self.rules.read_bytes().replace(b"workflow-coach", b"edited", 1))
        before = self.files()
        self.invoke("uninstall", ok=False)
        self.assertEqual(before, self.files())

    def test_changed_skill_is_not_deleted(self):
        self.invoke("chat")
        (self.target / "personal.txt").write_bytes(b"my document")
        before = self.files()
        self.invoke("uninstall", ok=False)
        self.assertEqual(before, self.files())

    @unittest.skipUnless(os.name == "nt", "Windows double-click launchers")
    def test_cmd_install_and_self_uninstall(self):
        def launch(path, answer):
            proc = subprocess.run(["cmd.exe", "/d", "/c", path.name], cwd=path.parent,
                                  env=self.env, input=answer, timeout=20, capture_output=True)
            self.assertEqual(proc.returncode, 0, (proc.stdout, proc.stderr))
            self.assertFalse(proc.stderr, proc.stderr)
        launch(self.source / "install.cmd", b"1\r\n\r\n")
        self.assertTrue(self.rules.exists())
        self.assertTrue(self.target.exists())
        launch(self.target / "install.cmd", b"2\r\n\r\n")
        self.assertFalse(self.rules.exists())
        self.assertIn("allow_implicit_invocation: false", (self.target / "agents/openai.yaml").read_text("utf8"))
        launch(self.target / "uninstall.cmd", b"\r\n")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.rules.exists())

    def test_changed_profile_does_not_break_original(self):
        self.invoke("global")
        before = self.files()
        self.env["CODEX_HOME"] = str(self.home / "different profile")
        self.invoke("chat", ok=False)
        self.invoke("uninstall", ok=False)
        self.assertEqual(before, self.files())

    def test_modified_package_and_duplicate_copies_are_protected(self):
        self.invoke("global")
        entry = self.target / "SKILL.md"
        data = entry.read_bytes()
        entry.write_bytes(data + b"personal note")
        before = self.files()
        self.invoke("chat", ok=False)
        self.invoke("uninstall", ok=False)
        self.assertEqual(before, self.files())
        entry.write_bytes(data)
        self.legacy.mkdir(parents=True)
        before = self.files()
        self.invoke("uninstall", ok=False)
        self.assertEqual(before, self.files())

    def test_fresh_global_preserves_later_user_text(self):
        self.invoke("global")
        self.rules.write_bytes(b"my own instructions" + self.rules.read_bytes())
        self.invoke("uninstall")
        self.assertEqual(self.rules.read_bytes(), b"my own instructions")

    def test_windows_editor_line_endings_preserved(self):
        self.profile.mkdir()
        self.rules.write_bytes(b"one\ntwo\n")
        self.invoke("global")
        edited = self.rules.read_bytes().replace(b"\n", b"\r\n")
        self.rules.write_bytes(edited)
        self.invoke("uninstall")
        self.assertEqual(self.rules.read_bytes(), b"one\r\ntwo\r\n")

    def test_install_from_manually_unpacked_archive(self):
        import shutil
        shutil.copytree(self.source, self.target)
        self.invoke("chat", src=self.target)
        self.assertIn("$workflow-coach", self.invoke("status"))
        self.invoke("uninstall")
        self.assertFalse(self.target.exists())

    def test_redirect_refused(self):
        self.target.parent.mkdir(parents=True)
        elsewhere = self.home / "important"
        elsewhere.mkdir()
        try:
            self.target.symlink_to(elsewhere, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("symlink unavailable")
            import _winapi
            try:
                _winapi.CreateJunction(str(elsewhere), str(self.target))
            except (PermissionError, AttributeError):
                self.skipTest("junction unavailable")
        self.invoke("global", ok=False)
        self.assertFalse(any(elsewhere.iterdir()))
        self.assertFalse(self.rules.exists())
