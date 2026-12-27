"""Install PDCA Learning through the assistants' own plugin managers."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def commands(tool, source):
    if tool == "claude":
        return [["claude", "plugin", "install", "pdca-learning", "--marketplace", source]]
    return [["codex", "plugin", "marketplace", "add", source],
            ["codex", "plugin", "add", "pdca-learning@pdca-local"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=("codex", "claude", "both"), nargs="?", default="both")
    parser.add_argument("--local", action="store_true", help="Install from this checkout")
    opts = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Python 3.10+ required")
    source = "xordlxordl/pdca-learning"
    if opts.local:
        root = Path(__file__).resolve().parent
        if not (root / "plugins/pdca-learning/pdca.py").is_file():
            parser.error("Run --local from the checked-out script")
        source = str(root)
    tools = ["claude", "codex"] if opts.tool == "both" else [opts.tool]
    failed = []
    for tool in tools:
        if not shutil.which(tool):
            print(f"{tool}: CLI missing from PATH", file=sys.stderr)
            failed.append(tool)
            continue
        for cmd in commands(tool, source):
            if subprocess.call(cmd):
                failed.append(tool)
                break
        else:
            print(f"{tool}: plugin installed. Review /hooks and start a new session.")
    if failed:
        raise SystemExit("Not installed: " + ", ".join(failed))
    print("Ask the assistant to open the PDCA Learning dashboard.")


if __name__ == "__main__":
    main()
