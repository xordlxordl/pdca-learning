"""Offline top-1 retrieval fixture. Never read or write user profiles."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Expected key, query words, competitor key, note text, optional check on each.
CASES = [
    ("build", "build", "z-cache", "clear build cache", None, None),
    ("lint", "lint", "warnings", "lint warnings", None, None),
    ("archive", "archive", "zip", "archive format", None, "pass"),
    ("bundle", "bundle", "assets", "bundle assets", None, None),
    ("fast-path", "import", "slow-path", "import modules", "pass", None),
    ("cache", "timeout", "retry", "timeout policy", "pass", None),
    ("path", "한글", "shell", "한글 폴더", "pass", None),
    ("new", "compiler", "old", "compiler flag", "pass", "fail"),
    ("unit", "unit tests", "integration", "tests only", None, "pass"),
    ("encoding", "encoding", "broken", "encoding mismatch", None, "fail"),
]


def evaluate(source):
    hits = 0
    with tempfile.TemporaryDirectory() as tmp:
        helper = shutil.copyfile(source, Path(tmp) / "learn.py")
        for i, (expected, query, rival, text, status, other) in enumerate(CASES):
            project = Path(tmp) / str(i)
            project.mkdir()

            def invoke(command, *args):
                return subprocess.check_output(
                    [sys.executable, "-I", "-B", "-S", "-X", "utf8", helper,
                     command, "--project", project, *args], encoding="utf-8")

            for key, note, result in [(expected, query, status), (rival, text, other)]:
                invoke("put", "lessons", key, note, "fixture")
                if result:
                    invoke("check", key, result, "fixture")
            first = invoke("find", *query.split()).split()
            hits += len(first) > 1 and first[1] == expected
    return hits


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--helper", type=Path, default=Path(__file__).with_name("learn.py"))
    parser.add_argument("--minimum", type=int, default=0)
    args = parser.parse_args()
    hits = evaluate(args.helper)
    line = f"Retrieval fixture v1: {hits}/{len(CASES)} top-1 hits. Synthetic cases only."
    print(line)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            print(line, file=out)
    if hits < args.minimum:
        sys.exit("Retrieval regression")
