"""End-to-end tests with disposable config directories only."""
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent


class Installation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "test's 한글"
        self.codex = self.root / "codex"
        self.claude = self.root / "claude"
        self.env = dict(os.environ, CODEX_HOME=str(self.codex), CLAUDE_CONFIG_DIR=str(self.claude))
        self.agent = self.codex / "AGENTS.md"
        self.other = self.claude / "CLAUDE.md"
        self.helper = self.codex / "learning" / "learn.py"

    def call(self, *args, script=SOURCE / "install.py", ok=True):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-X", "utf8", script, *args],
            env=self.env, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)
        return result.stdout

    def note(self, *args, **kwargs):
        return self.call(*args, script=self.helper, **kwargs)

    def test_install_update_and_uninstall(self):
        self.call("install", "both", "--dry-run")
        self.assertFalse(self.root.exists())
        self.call("status", "both", ok=False)
        self.codex.mkdir(parents=True)
        original = b"\xef\xbb\xbf# User\r\nExisting text"
        self.agent.write_bytes(original)
        self.call("install", "both")
        self.call("status", "both")
        self.assertEqual(next(self.codex.glob("*.bak")).read_bytes(), original)
        self.assertIn("PDCA", self.other.read_text(encoding="utf-8"))
        text = self.agent.read_text(encoding="utf-8")
        cmd = text.split("```\n")[1].strip()
        if os.name == "nt":
            self.assertIn("test''s", cmd)
            self.assertTrue(cmd.startswith("& '"))
        else:
            self.assertEqual(shlex.split(cmd)[-1], str(self.helper.resolve()))
        self.note("put", "--global", "preferences", "format", "간결하게", "sample")
        self.call("install", "both")
        self.assertEqual(len(list(self.codex.glob("*.bak"))), 1)
        self.assertEqual(self.agent.read_bytes().count(b"<!-- pdca-learning:v1 "), 1)
        self.helper.unlink()
        self.call("status", "codex", ok=False)
        self.call("install", "codex")
        self.assertIn("간결하게", self.note("find"))
        self.assertEqual(self.call("find", script=self.claude / "learning" / "learn.py"), "")
        with self.agent.open("ab") as f:
            f.write(b"\r\nNew text")
        self.call("uninstall", "codex")
        self.assertEqual(self.agent.read_bytes(), original + b"\r\nNew text")
        self.assertFalse(self.helper.exists())
        self.call("status", "claude")
        self.call("uninstall", "both")
        self.call("uninstall", "both")
        self.call("install", "codex")
        self.assertIn("간결하게", self.note("find"))

    def test_conflicts_and_override(self):
        self.codex.mkdir(parents=True)
        self.claude.mkdir()
        override = self.codex / "AGENTS.override.md"
        override.write_bytes(b"Prefer override")
        self.other.write_bytes(b"<!-- pdca-learning:v1 broken")
        self.call("install", "both", ok=False)
        self.assertFalse(self.helper.exists())
        self.call("install", "codex")
        self.assertFalse(self.agent.exists())
        self.assertIn(b"PDCA", override.read_bytes())
        self.helper.write_bytes(b"local edit")
        self.call("install", "codex", ok=False)
        self.call("uninstall", "codex", ok=False)
        self.assertEqual(self.helper.read_bytes(), b"local edit")

    def test_legacy_and_user_edits(self):
        self.codex.mkdir(parents=True)
        legacy = b"<!-- PDCA_LEARNING_START -->"
        self.agent.write_bytes(legacy)
        self.call("install", "both")
        self.assertEqual(self.agent.read_bytes(), legacy)
        self.assertFalse(self.helper.exists())
        edited = self.other.read_bytes().replace(b"Plan", b"Modified")
        self.other.write_bytes(edited)
        self.call("install", "claude", ok=False)
        self.assertEqual(self.other.read_bytes(), edited)

    def test_editor_newlines_and_trimmed_edges(self):
        self.codex.mkdir(parents=True)
        self.agent.write_bytes(b"Personal notes\r\n")
        self.call("install", "both")
        # One editor switches CRLF to LF. Another strips file-edge blank lines.
        codex = self.agent.read_bytes().replace(b"\r\n", b"\n")
        claude = self.other.read_bytes().strip().replace(b"\n", b"\r\n")
        self.agent.write_bytes(codex)
        self.other.write_bytes(claude)
        self.call("status", "both")
        self.call("install", "both")
        self.assertEqual(self.agent.read_bytes(), codex)
        self.assertEqual(self.other.read_bytes(), claude)
        self.other.write_bytes(claude.replace(b"Plan", b"Edit"))
        self.call("uninstall", "both", ok=False)
        self.assertEqual(self.agent.read_bytes(), codex)
        self.other.write_bytes(claude)
        self.call("uninstall", "both")
        self.assertEqual(self.agent.read_bytes(), b"Personal notes\n")
        self.assertEqual(self.other.read_bytes(), b"")

    def test_uninstall_after_override_added(self):
        self.codex.mkdir(parents=True)
        self.agent.write_bytes(b"User text")
        self.call("install", "codex")
        override = self.codex / "AGENTS.override.md"
        override.write_bytes(b"Temporary instructions")
        self.call("install", "codex", ok=False)
        self.call("status", "codex", ok=False)
        self.call("uninstall", "codex")
        self.assertEqual(self.agent.read_bytes(), b"User text")
        self.assertEqual(override.read_bytes(), b"Temporary instructions")
        self.assertFalse(self.helper.exists())

    def test_scoped_learning(self):
        self.call("install", "codex")
        a = ["--project", self.root]
        b = ["--project", self.codex]
        for _ in range(2):
            self.note("put", *a, "errors", "build", "빌드 수정", "sample")
        self.assertEqual(self.note("find", "빌드", *a).count("빌드"), 1)
        self.assertEqual(self.note("find", "빌드", *b), "")
        self.note("put", *a, "patterns", "other", "빌드  수정", "sample", ok=False)
        self.note("check", *a, "build", "pass", "two tests")
        self.assertIn("pass", self.note("find", *a))
        self.note("check", *a, "build", "fail", "regression")
        self.assertEqual(self.note("find", *a), "")
        self.assertIn("regression", self.note("find", "--review", *a))
        self.note("put", *a, "errors", "build", "corrected", "retest")
        self.assertIn("corrected", self.note("find", *a))
        for bad in ("password=sample", "a\nb", "one|two"):
            self.note("put", "--global", "lessons", "bad", bad, "sample", ok=False)
        self.note("put", "lessons", "no-scope", "note", "test", ok=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
