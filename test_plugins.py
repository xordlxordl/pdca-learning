"""Offline hook, storage, dashboard and plugin checks with disposable profiles."""
import http.client
import json
import os
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
PLUGIN = ROOT / "plugins/pdca-learning"
SCRIPT = PLUGIN / "pdca.py"
core = runpy.run_path(str(SCRIPT))["module"]("pdca")
server = core.module("server")


class PluginTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve()
        patcher = patch.dict(os.environ, CODEX_HOME=str(self.path / "codex"),
                             CLAUDE_CONFIG_DIR=str(self.path / "claude"))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.project = self.path / "한글 표본"
        (self.project / ".git").mkdir(parents=True)
        self.sub = self.project / "src"
        self.sub.mkdir()
        self.host = "codex"

    def invoke(self, *args, data=None):
        return subprocess.check_output([sys.executable, "-I", "-B", "-S", "-X", "utf8", SCRIPT,
                                        self.host, *args], input=data, encoding="utf-8", cwd=self.sub)

    def hook(self, kind, turn, **values):
        return self.invoke("hook", data=json.dumps(dict(hook_event_name=kind, cwd=str(self.sub),
                                                        turn_id=turn, session_id="private-session", **values)))

    def ask(self, turn):
        return self.hook("UserPromptSubmit", turn, prompt="private-question 컴파일 캐시 정리")

    def test_bundle(self):
        for file in (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"):
            manifest = json.loads((ROOT / file).read_bytes())
            self.assertEqual(manifest["name"], "pdca-local")
            self.assertEqual(manifest["plugins"][0]["name"], "pdca-learning")
        self.assertEqual((PLUGIN / "learn.py").read_bytes(), (ROOT / "learn.py").read_bytes())
        for name in ("codex", "claude"):
            info = json.loads((PLUGIN / f".{name}-plugin/plugin.json").read_bytes())
            self.assertEqual(info["name"], "pdca-learning")
            hooks = json.loads((PLUGIN / info.get("hooks", "hooks/hooks.json")).read_bytes())["hooks"]
            for event in ("SessionStart", "UserPromptSubmit", "Stop"):
                cmd = hooks[event][0]["hooks"][0]["command"]
                self.assertIn(name + " hook", cmd)

    def test_activity_needs_no_writer_access(self):
        for self.host in ("codex", "claude"):
            with self.subTest(host=self.host):
                base = core.folder(self.host)
                self.assertEqual(json.loads(self.invoke("activity", "1"))["prompts"], 0)
                self.assertFalse((base / core.DB).exists())
                self.ask("sample")
                # Another process holds the only writer slot. Readers can still run.
                with closing(core.connect(base)) as writer:
                    writer.execute("BEGIN IMMEDIATE")
                    totals = json.loads(self.invoke("activity", "1"))
                    self.assertEqual(totals["prompts"], 1)
                    self.assertEqual(server.aggregate(core, self.host, 28)["totals"], totals)

    def test_activity_reader_cannot_write_or_repair_missing_metadata(self):
        self.ask("sample")
        base = core.folder(self.host)
        with closing(core.connect(base, read_only=True)) as reader:
            with self.assertRaisesRegex(sqlite3.OperationalError, "readonly"):
                reader.execute("DELETE FROM meta")
        with closing(core.connect(base)) as writer, writer:
            writer.execute("DELETE FROM meta WHERE key='salt'")
        with self.assertRaisesRegex(ValueError, "missing its index salt"):
            server.aggregate(core, self.host, 1)

    def test_loop(self):
        for self.host in ("codex", "claude"):
            with self.subTest(host=self.host):
                self.assertIn("SessionStart", self.hook("SessionStart", None))
                self.assertFalse(self.ask("one"))
                self.invoke("put", "--project", self.project, "errors", "cache", "컴파일 캐시 초기화", "verified")
                self.assertIn("cache", self.ask("two"))
                self.assertFalse(self.ask("two"))
                self.hook("Stop", "two", last_assistant_message="private-answer")
                result = server.aggregate(core, self.host, 28)
                self.assertEqual(result["totals"]["prompts"], 2)
                self.assertEqual(result["totals"]["repeat"], 1)
                self.assertEqual(result["totals"]["gained"], 1)
                self.assertEqual(result["totals"]["stops"], 1)
                self.assertEqual(json.loads(self.invoke("activity", "28")), result["totals"])
                self.assertTrue(result["has_notes"])
                self.assertFalse(result["rows"][0]["verified"])
                self.assertEqual(result["report"]["all"]["reuse"]["n"], 0)
                key = result["rows"][0]["id"]
                server.vote(core, {"profile": self.host, "id": key, "vote": -1})
                self.assertFalse(self.ask("three"))
                with core.connect(core.folder(self.host)) as db:
                    db.execute("UPDATE activity SET stamp='2001-01-01' WHERE id=?", (key,))
                db.close()
                self.assertEqual(server.aggregate(core, self.host, 1)["muted"][0]["id"], key)
                server.vote(core, {"profile": self.host, "id": key, "vote": 0})
                self.assertIn("cache", self.ask("four"))
                self.invoke("check", "--project", self.project, "cache", "fail", "obsolete")
                self.assertFalse(self.ask("five"))
                data = (core.folder(self.host) / core.DB).read_bytes()
                for secret in ("private-answer", "private-question", "private-session", str(self.sub)):
                    self.assertNotIn(secret.encode(), data)

    def test_new_matches_count_prompts_not_distinct_lessons(self):
        self.assertFalse(self.ask("before"))
        self.invoke("put", "--project", self.project, "errors", "cache", "컴파일 캐시 초기화", "verified")
        self.ask("after-1")
        self.ask("after-2")
        result = server.aggregate(core, self.host, 28)
        self.assertEqual(result["totals"]["gained"], 2)
        self.assertEqual({row["lesson"] for row in result["rows"]}, {"cache"})
        card = next(line for line in (PLUGIN / "app.js").read_text(encoding="utf-8").splitlines()
                    if "m.gained" in line)
        self.assertIn("질문", card.split("m.gained")[0])
        self.assertIn("prompts", card.split("m.gained")[0].lower())

    def test_korean_particles_and_relevance(self):
        self.invoke("put", "--global", "lessons", "packaging", "패키지를 설치할 때 버전을 확인한다", "sample")
        self.assertFalse(self.hook("UserPromptSubmit", "one", prompt="패키지를 선물 받았어요"))
        self.invoke("put", "--global", "lessons", "unicode", "한글 파일 경로 오류", "sample")
        self.invoke("check", "--global", "unicode", "pass", "verified")
        self.assertIn("unicode", self.hook("UserPromptSubmit", "two", prompt="한국어 경로가 깨져요"))
        self.assertTrue(server.aggregate(core, self.host, 1)["rows"][0]["verified"])

    def test_initial_and_live(self):
        self.invoke("put", "--global", "lessons", "cache", "컴파일 캐시 점검", "sample")
        self.ask("one")
        self.invoke("check", "--global", "cache", "fail", "retest")
        self.ask("two")
        summary = server.aggregate(core, self.host, 7)
        self.assertEqual(summary["totals"]["initial"], 2)
        self.assertEqual(summary["totals"]["lost"], 1)
        self.assertEqual(server.aggregate(core, "claude", 7)["totals"]["prompts"], 0)
        self.assertFalse(self.invoke("hook", data="{"))

    def test_local_api(self):
        self.invoke("put", "--global", "lessons", "cache", "컴파일 캐시 점검", "sample")
        self.ask("one")
        httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        httpd.core = core
        self.addCleanup(httpd.server_close)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.shutdown)
        host = f"127.0.0.1:{httpd.server_port}"

        def request(path, body=None, **headers):
            conn = http.client.HTTPConnection(host, timeout=3)
            try:
                conn.request("POST" if body else "GET", path, body, headers)
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()

        self.assertEqual(request("/api/report", Host="untrusted.invalid")[0], 403)
        self.assertEqual(request("/api/report?days=0")[0], 400)
        self.assertEqual(request("/learn.py")[0], 404)
        for path in server.ASSETS:
            self.assertEqual(request(path)[0], 200)
        body = json.dumps(dict(profile="codex", id=1, vote=1))
        headers = {"Content-Type": "application/json"}
        self.assertEqual(request("/api/vote", body, **headers)[0], 403)
        self.assertEqual(request("/api/vote", body, Origin="http://" + host, **headers)[0], 200)
        data = json.loads(request("/api/report")[1])["profiles"]["codex"]
        self.assertEqual(data["totals"]["up"], 1)
        self.assertNotIn("private-question", str(data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
