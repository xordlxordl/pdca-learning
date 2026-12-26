"""Remote installer. Run from the published tag or inspect before use."""
import hashlib
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

VERSION = "v1.0.0"
BASE = f"https://raw.githubusercontent.com/xordlxordl/pdca-learning/{VERSION}/"
SHA256 = {
    "install.py": "69abe0b0a8354f1b12dac4e55f6ab346eae92aad7bbab281137d9fb5ca190481",
    "learn.py": "6992fcd384b6a913c6d065bdc21560519b13229a0c8afa71c82222dca7aa69e7",
    "instructions.md": "22c681711e714e678afbd9431853bf4ff13bd67498f534d8fe62bfebb20d794c",
}


def fetch(name):
    with urllib.request.urlopen(BASE + name, timeout=30) as response:
        return response.read(1024 * 1024)


def run(args, download=fetch):
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10+ required")
    with tempfile.TemporaryDirectory(prefix="pdca-") as tmp:
        for name, expected in SHA256.items():
            data = download(name)
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit(f"Integrity check failed for {name}. No changes made.")
            (Path(tmp) / name).write_bytes(data)
        command = [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(Path(tmp) / "install.py")]
        return subprocess.call(command + (args or ["install", "both"]))


if __name__ == "__main__":
    try:
        sys.exit(run(sys.argv[1:]))
    except OSError as exc:
        raise SystemExit(f"Install failed: {exc}")
