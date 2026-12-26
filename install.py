"""Manage per-user PDCA instructions and a local notes helper."""
import argparse
import hashlib
import os
import re
import runpy
import shlex
import stat
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
TOOLS = {
    "codex": ("CODEX_HOME", ".codex", "AGENTS.md"),
    "claude": ("CLAUDE_CONFIG_DIR", ".claude", "CLAUDE.md"),
}
START = "<!-- pdca-learning:v1 "
END = "<!-- /pdca-learning -->"
HASH = r"[a-f0-9]{64}"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def config(tool):
    env, default, filename = TOOLS[tool]
    home = Path(os.environ.get(env) or Path.home() / default).expanduser()
    if not home.is_absolute():
        raise ValueError(f"Set {env} to an absolute path")
    home = home.resolve()
    if home == SOURCE or SOURCE in home.parents:
        raise ValueError("Keep config and private notes outside the checkout")
    if tool == "codex":
        override = home / "AGENTS.override.md"
        if override.is_file() and override.read_bytes().strip():
            filename = override.name
    return home / filename


def read(path):
    if path.is_symlink() or path.resolve() != path:
        raise ValueError(f"Refusing redirected path {path}")
    return path.read_bytes() if path.exists() else None


def save(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        tmp.write(data)
    try:
        if path.exists():
            name.chmod(stat.S_IMODE(path.stat().st_mode))
        os.replace(name, path)
    finally:
        name.unlink(missing_ok=True)


def command(helper):
    if os.name == "nt":
        def quote(path):
            return "'" + str(path).replace("'", "''") + "'"
        prefix, shell = "& ", "PowerShell"
    else:
        quote = lambda path: shlex.quote(str(path))
        prefix, shell = "", "a POSIX shell"
    cmd = f"{prefix}{quote(sys.executable)} -I -B -S -X utf8 {quote(helper)}"
    if not cmd.isprintable() or "```" in cmd:
        raise ValueError("Unsupported control or fence in path")
    return shell, cmd


def split(text):
    if START not in text and END not in text:
        return text, "", None, None
    pattern = (
        r"(?:\r?\n|\A)" + re.escape(START) + f"({HASH}) ({HASH}) -->"
        + r"(.*?)" + re.escape(END) + r"(?:\r?\n|\Z)"
    )
    match = re.search(pattern, text, re.DOTALL)
    if not match or text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("Malformed or repeated PDCA markers")
    # v1 hashed the original LF or CRLF body. Editors can switch between them.
    body = match[3].replace("\r\n", "\n")
    if match[2] not in (digest(body.encode()), digest(body.replace("\n", "\r\n").encode())):
        raise ValueError("Managed instructions edited. Review changes before updating.")
    return text[:match.start()], text[match.end():], match[1], body


def plan(tool, action):
    path = config(tool)
    home = path.parent
    helper = home / "learning" / "learn.py"
    original = read(path)
    text = (original or b"").decode("utf-8")
    before, after, installed, existing_body = split(text)
    if tool == "codex":
        other = home / ("AGENTS.md" if path.name == "AGENTS.override.md" else "AGENTS.override.md")
        if other.is_file() and START.encode() in other.read_bytes():
            if action != "uninstall" or installed or "<!-- PDCA_LEARNING_START -->" in text:
                raise ValueError(f"Existing installation in inactive {other}. Review the profile or uninstall first.")
            path = other
            original = read(path)
            text = original.decode("utf-8")
            before, after, installed, existing_body = split(text)
    if "<!-- PDCA_LEARNING_START -->" in text or "<!-- PDCA_START -->" in text:
        print(f"{tool}: existing custom PDCA instructions left untouched in {path}")
        return {}, action != "status"
    current = read(helper)
    if installed and current is not None and digest(current) != installed:
        raise ValueError(f"Locally changed helper {helper}. Review it before proceeding.")
    changes = {}
    if action == "uninstall":
        if installed:
            changes[path] = (original, (before + after).encode())
            if current is not None:
                changes[helper] = (current, None)
        print(f"{tool}: {'remove managed files' if changes else 'already absent'} ({path})")
        return changes, True

    if current is not None and not installed:
        raise ValueError(f"Unmanaged helper already exists at {helper}")
    code = (SOURCE / "learn.py").read_bytes()
    shell, cmd = command(helper)
    template = (SOURCE / "instructions.md").read_text(encoding="utf-8")
    body = template.replace("{{SHELL}}", shell).replace("{{HELPER}}", cmd)
    nl = "\r\n" if "\r\n" in text else "\n"
    body = ("\n\n" + body.strip() + "\n\n").replace("\n", nl)
    marker = f"{START}{digest(code)} {digest(body.encode())} -->"
    updated = (before + nl + marker + body + END + nl + after).encode()
    if installed != digest(code) or existing_body != body.replace("\r\n", "\n"):
        changes[path] = (original, updated)
    if current != code:
        changes[helper] = (current, code)
    library = runpy.run_path(str(SOURCE / "learn.py"))
    for topic in library["HEADERS"]:
        note = helper.parent / (topic.upper() + ".md")
        if read(note) is None:
            changes[note] = (None, library["header"](topic).encode())
        else:
            library["read"](helper.parent, topic)
    state = "ready" if not changes else "install or update needed"
    print(f"{tool}: {state} ({path})")
    return changes, not changes


def apply(changes):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    completed = []
    try:
        for path, (old, new) in changes.items():
            if read(path) != old:
                raise ValueError(f"Changed during installation: {path}")
            if old is not None:
                backup = path.with_name(f"{path.name}.{stamp}.bak")
                if read(backup) is not None:
                    raise ValueError(f"Backup conflict: {backup}")
                save(backup, old)
                print(f"Backup: {backup}")
            if new is None:
                path.unlink()
            else:
                save(path, new)
            completed.append((path, old))
    except Exception:
        for path, old in reversed(completed):
            if old is None:
                path.unlink(missing_ok=True)
            else:
                save(path, old)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "status", "uninstall"])
    parser.add_argument("target", choices=[*TOOLS, "both"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    tools = TOOLS if args.target == "both" else [args.target]
    changes = {}
    ready = True
    try:
        if args.target == "both" and config("codex").parent == config("claude").parent:
            raise ValueError("Use separate Codex and Claude Code config directories")
        for tool in tools:
            pending, ok = plan(tool, args.action)
            changes.update(pending)
            ready = ready and ok
        if args.action == "status":
            return 0 if ready else 1
        if args.dry_run:
            for path in changes:
                print(f"Would change {path}")
        elif changes:
            apply(changes)
            print("Done. Start a new session. Existing notes are preserved.")
        return 0
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
