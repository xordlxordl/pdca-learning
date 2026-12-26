"""Tests for the remote entry point and local first-attempt accounting."""
import hashlib
import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parent
BOOT = runpy.run_path(str(SOURCE / "get.py"))


def payload(name):
    return (SOURCE / name).read_bytes().replace(b"\r\n", b"\n")


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, CODEX_HOME=str(self.root / "codex"),
                         CLAUDE_CONFIG_DIR=str(self.root / "claude"))
        env.start()
        self.addCleanup(env.stop)
        self.helper = self.root / "codex" / "learning" / "learn.py"

    def call(self, *args, ok=True):
        result = subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8",
                                 self.helper, *args], capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout

    def test_bootstrap_and_integrity(self):
        with self.assertRaisesRegex(SystemExit, "Integrity check failed"):
            BOOT["run"]([], lambda name: payload(name) + b" " if name == "learn.py" else payload(name))
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(BOOT["run"]([], payload), 0)
        self.assertEqual(BOOT["run"](["status", "both"], payload), 0)
        self.assertTrue(self.helper.is_file())
        self.assertTrue((self.root / "claude" / "learning" / "learn.py").is_file())
        self.assertEqual(BOOT["run"](["uninstall", "both"], payload), 0)
        self.assertFalse(self.helper.exists())

    def test_published_commands(self):
        digest = hashlib.sha256(payload("get.py")).hexdigest()
        url = BOOT["BASE"] + "get.py"
        for file in ("README.md", "README.ko.md"):
            lines = payload(file).decode().splitlines()
            for python in ("python", "python3"):
                commands = [line for line in lines if line.startswith(python + ' -I -c "')]
                self.assertEqual(len(commands), 1)
                cmd = commands[0]
                self.assertIn(url, cmd)
                self.assertIn(digest, cmd)
                self.assertTrue(cmd.endswith('exec(b)"'))
                compile(cmd.split('"')[1], "<one-liner>", "exec")

    def test_task_history_and_matching(self):
        self.assertEqual(BOOT["run"](["install", "codex"], payload), 0)
        summary = lambda: json.loads(self.call("report", "--json"))
        self.assertIsNone(summary()["adjusted_delta_pp"])
        project = ["--project", self.root]
        self.call("put", "--global", "lessons", "lint", "lint early", "fixture")
        event = ["record", *project, "task-001", "fix", "baseline"]
        self.call(*event, "fail")
        self.call(*event, "fail")
        self.call(*event, "pass", ok=False)
        self.call("record", *project, "task-002", "fix", "reuse", "pass", ok=False)
        self.call("record", *project, "task-002", "fix", "reuse", "pass", "--lesson", "absent", ok=False)
        self.call("record", "--global", "task-003", "fix", "reuse", "pass", "--lesson", "lint")
        self.call("record", *project, "task-004", "build", "reuse", "pass", "--lesson", "lint")
        self.assertIsNone(summary()["adjusted_delta_pp"])
        self.call("record", *project, "task-005", "fix", "reuse", "pass", "--lesson", "lint")
        self.call("record", *project, "task-005", "fix", "reuse", "pass", "--lesson", "absent", ok=False)
        self.assertIn("very small", summary()["interpretation"])
        self.call("record", *project, "task-006", "fix", "baseline", "pass")
        self.call("record", *project, "task-007", "build", "baseline", "pass")
        data = summary()
        self.assertEqual(data["all"]["baseline"]["n"], 3)
        self.assertEqual(data["overlap_strata"], 2)
        self.assertEqual(data["adjusted_delta_pp"], 25)
        self.assertEqual(data["comparable"]["reuse"]["n"], 2)
        self.assertEqual(data["all"]["reuse"]["n"], 3)
        path = next(self.helper.parent.glob("projects/*/OUTCOMES.jsonl"))
        text = path.read_text(encoding="utf-8")
        for private in ("task-001", "lint", str(self.root)):
            self.assertNotIn(private, text)
        old = (date.today() - timedelta(days=28)).isoformat()
        path.write_text(text.replace(date.today().isoformat(), old), encoding="utf-8")
        self.assertIsNone(summary()["adjusted_delta_pp"])
        self.call("report", "--days", "0", ok=False)
        path.write_text("broken", encoding="utf-8")
        self.call("report", ok=False)
        self.call(*event, "fail", ok=False)
        self.assertEqual(path.read_text(encoding="utf-8"), "broken")

    def test_query_coverage_beats_single_exact_key(self):
        self.assertEqual(BOOT["run"](["install", "codex"], payload), 0)
        self.call("put", "--global", "lessons", "build", "general", "sample")
        scope = ["--project", self.root]
        self.call("put", *scope, "errors", "retry-cache", "build cache stale", "sample")
        self.call("check", *scope, "retry-cache", "pass", "retest")
        result = self.call("find", "build", "cache", "stale", *scope)
        self.assertTrue(result.startswith("project/errors retry-cache"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
