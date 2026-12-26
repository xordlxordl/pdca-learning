"""Local PDCA notes. Use -h or <action> -h for syntax."""
import argparse
import hashlib
import json
import os
import re
import tempfile
import unicodedata
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
TOPICS = ("lessons", "errors", "patterns", "preferences")
HEADERS = dict.fromkeys(TOPICS, "Key | Updated | Guidance | Evidence")
HEADERS["metrics"] = "Key | Checked | Outcome | Evidence"


def directory(project):
    if not project:
        return BASE
    path = Path(project).resolve(strict=True)
    if not path.is_dir():
        raise ValueError("Expected a project directory")
    slug = hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()[:24]
    return BASE / "projects" / slug


def file_for(folder, topic):
    path = folder / (topic.upper() + ".md")
    if path.resolve() != path or path.is_symlink():
        raise ValueError("Refusing redirected storage")
    return path


def header(topic):
    return f"# {topic.title()}\n\n{HEADERS[topic]}\n\n"


def read(folder, topic):
    path = file_for(folder, topic)
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if not text.startswith(header(topic)):
        raise ValueError(f"Unexpected header in {topic}")
    rows = []
    for line in text[len(header(topic)):].splitlines():
        fields = line[2:].split(" | ")
        if not line.startswith("- ") or len(fields) != 4:
            raise ValueError(f"Unexpected row in {topic}")
        rows.append(fields)
    return rows


def write(folder, topic, rows):
    path = file_for(folder, topic)
    text = header(topic) + "".join("- " + " | ".join(row) + "\n" for row in rows)
    replace_text(path, text)


def replace_text(path, text):
    folder = path.parent
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as tmp:
        tmp.write(text)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def normalized(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().split())


def validate(s):
    if not s.strip() or len(s) > 320 or "|" in s or len(s.splitlines()) != 1 or not s.isprintable():
        raise ValueError("Use plain single-line text up to 320 characters, without pipes")
    if re.search(r"(?i)(?:https?://|[\w.+-]+@[\w.-]+\.|[A-Z]:[\\/]|-----BEGIN |sk-[\w-]{12,}|bearer\s+\S+|(?:password|token|api[_-]?key|secret)\s*[:=])", s):
        raise ValueError("Remove potentially sensitive content")


def lookup(args):
    words = {normalized(w) for w in args.words if w.strip()}
    hits = []
    for folder in dict.fromkeys([BASE, directory(args.project)]):
        scope = "global" if folder == BASE else "project"
        metrics = {row[0]: row for row in read(folder, "metrics")}
        for topic in TOPICS:
            for key, updated, note, evidence in read(folder, topic):
                metric = metrics.get(key)
                outcome = metric[2] if metric else "new"
                if outcome == "fail" and not args.review:
                    continue
                score = sum(w in normalized(f"{key} {note}") for w in words)
                if words and not score and topic != "preferences":
                    continue
                checked = metric[1] if metric else updated
                info = f"{scope}/{topic} {key} [{checked} {outcome}] {note} ({evidence})"
                if metric:
                    info += f" / {metric[3]}"
                exact = normalized(key) in words
                hits.append((score, exact, folder != BASE, outcome == "pass", checked, info))
    for *_, info in sorted(hits, reverse=True)[:8]:
        print(info)


def update(args):
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", args.key):
        raise ValueError("Use a stable lowercase slug")
    validate(args.evidence)
    folder = directory(args.project)
    file_for(folder, "metrics")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = folder / ".write.lock"
    with lock.open("x"):
        pass
    try:
        notes = {topic: read(folder, topic) for topic in TOPICS}
        metrics = read(folder, "metrics")
        existing = [(topic, row) for topic, rows in notes.items() for row in rows if row[0] == args.key]
        today = date.today().isoformat()
        if args.action == "check":
            if len(existing) != 1:
                raise ValueError("Expected one existing key in this scope")
            rows = [r for r in metrics if r[0] != args.key]
            write(folder, "metrics", rows + [[args.key, today, args.outcome, args.evidence]])
            return
        validate(args.note)
        if existing and (len(existing) != 1 or existing[0][0] != args.topic):
            raise ValueError("Key already used in another topic")
        for rows in notes.values():
            for key, _, note, _ in rows:
                if key != args.key and normalized(note) == normalized(args.note):
                    raise ValueError(f"Duplicate guidance, reuse {key}")
        if existing and existing[0][1][2:] == [args.note, args.evidence]:
            return
        rows = [r for r in notes[args.topic] if r[0] != args.key]
        prior = [r for r in metrics if r[0] == args.key]
        if prior and prior[-1][2] == "pass":
            raise ValueError("Mark superseded guidance fail with evidence before changing it")
        write(folder, args.topic, rows + [[args.key, today, args.note, args.evidence]])
        if prior:
            write(folder, "metrics", [r for r in metrics if r[0] != args.key])
    finally:
        lock.unlink()


FAMILIES = ("build", "test", "fix", "feature", "docs", "analysis", "other")


def history(folder):
    path = folder / "OUTCOMES.jsonl"
    if path.is_symlink() or path.resolve() != path:
        raise ValueError("Refusing redirected history")
    events = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if (not isinstance(event, list) or len(event) != 5
                    or not all(isinstance(s, str) for s in event)):
                raise ValueError("Invalid outcome row")
            task, day, family, group, result = event
            if (not re.fullmatch("[0-9a-f]{64}", task) or task in events
                    or family not in FAMILIES or group not in ("baseline", "reuse")
                    or result not in ("pass", "fail") or date.fromisoformat(day) > date.today()):
                raise ValueError("Invalid or duplicate outcome")
            events[task] = event
    return path, events


def record(args):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{6,96}", args.task):
        raise ValueError("Use one opaque ID per task, 6-96 letters, digits, - or _")
    if (args.group == "reuse") != bool(args.lesson):
        raise ValueError("Only reuse requires --lesson KEY")
    folder = directory(args.project)
    task = hashlib.sha256(args.task.encode()).hexdigest()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = folder / ".write.lock"
    with lock.open("x"):
        pass
    try:
        path, events = history(folder)
        row = [task, date.today().isoformat(), args.family, args.group, args.result]
        if args.lesson and not any(
            key == args.lesson
            for scope in {folder, BASE} for topic in TOPICS
            for key, *_ in read(scope, topic)
        ):
            raise ValueError("Unknown lesson in this project or global notes")
        if task in events:
            if events[task][2:] != row[2:]:
                raise ValueError("Conflicting outcome for this task")
            print("Already recorded")
            return
        events[task] = row
        data = "".join(json.dumps(item) + "\n" for item in events.values())
        replace_text(path, data)
        print("First attempt recorded")
    finally:
        lock.unlink(missing_ok=True)


def report(args):
    if not 1 <= args.days <= 3650:
        raise ValueError("Choose 1 to 3650 days")
    folders = [directory(args.project)]
    if not args.project:
        projects = BASE / "projects"
        if projects.is_symlink() or projects.resolve() != projects:
            raise ValueError("Refusing redirected projects")
        folders.extend(p for p in projects.glob("*") if re.fullmatch("[0-9a-f]{24}", p.name))
    groups = ("baseline", "reuse")
    totals = {group: [] for group in groups}
    strata = {}
    for folder in folders:
        for _, day, family, group, result in history(folder)[1].values():
            if (date.today() - date.fromisoformat(day)).days >= args.days:
                continue
            pair = strata.setdefault((folder, family), {g: [] for g in groups})
            pair[group].append(result == "pass")
            totals[group].append(result == "pass")

    def summary(values):
        n = len(values)
        return {"n": n, "passed": sum(values),
                "percent": round(100 * sum(values) / n, 2) if n else None}

    # Standardize both groups to the same mix of project and task family.
    weights = 0
    weighted = {group: 0.0 for group in groups}
    overlap = 0
    matched = {group: [] for group in groups}
    for pair in strata.values():
        weight = min(len(values) for values in pair.values())
        if not weight:
            continue
        weights += weight
        overlap += 1
        for group, values in pair.items():
            weighted[group] += weight * sum(values) / len(values)
            matched[group].extend(values)
    delta = (weighted["reuse"] - weighted["baseline"]) * 100 / weights if weights else None
    interpretation = "insufficient comparable data"
    if weights:
        interpretation = "observational only"
        if weights < 10:
            interpretation += " - very small overlap, no reliable conclusion"
    data = {"as_of": date.today().isoformat(), "days": args.days,
            "all": {g: summary(totals[g]) for g in groups},
            "comparable": {g: summary(matched[g]) for g in groups},
            "overlap_strata": overlap, "overlap_weight": weights,
            "adjusted_delta_pp": round(delta, 2) if weights else None,
            "interpretation": interpretation}
    if args.json:
        print(json.dumps(data, sort_keys=True))
        return
    print(f"First-attempt pass rate | {args.days} days through {data['as_of']}")
    for group, values in data["all"].items():
        rate = f"{values['percent']}%" if values["n"] else "n/a"
        print(f"{group}: {values['passed']}/{values['n']} ({rate})")
    change = f"{delta:+.2f} pp" if weights else "n/a"
    print(f"Adjusted reuse - baseline: {change} | {overlap} shared strata | weight {weights}")
    print(data["interpretation"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    find = actions.add_parser("find", help="Search global and optional project records")
    find.add_argument("words", nargs="*")
    find.add_argument("--project", metavar="ROOT")
    find.add_argument("--review", action="store_true", help="Include failed guidance")
    event = actions.add_parser("record", help="Log one verified first attempt per task")
    scope = event.add_mutually_exclusive_group(required=True)
    scope.add_argument("--global", action="store_true")
    scope.add_argument("--project", metavar="ROOT")
    event.add_argument("task", help="Stable opaque task ID")
    event.add_argument("family", choices=FAMILIES)
    event.add_argument("group", choices=("baseline", "reuse"))
    event.add_argument("result", choices=("pass", "fail"))
    event.add_argument("--lesson", help="Key actually applied before the first check")
    stats = actions.add_parser("report", help="Aggregate observed first attempts")
    stats.add_argument("--project", metavar="ROOT", help="Restrict to one project")
    stats.add_argument("--days", type=int, default=28)
    stats.add_argument("--json", action="store_true")
    for name in ("put", "check"):
        action = actions.add_parser(name)
        scope = action.add_mutually_exclusive_group(required=True)
        scope.add_argument("--project", metavar="ROOT")
        scope.add_argument("--global", action="store_true")
        if name == "put":
            action.add_argument("topic", choices=TOPICS)
        action.add_argument("key")
        if name == "put":
            action.add_argument("note")
        else:
            action.add_argument("outcome", choices=("pass", "fail"))
        action.add_argument("evidence")
    args = parser.parse_args()
    if (BASE / "install.py").exists():
        parser.error("Use the installed helper in the assistant's config directory")
    try:
        if args.action == "find":
            lookup(args)
        elif args.action == "record":
            record(args)
        elif args.action == "report":
            report(args)
        else:
            update(args)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
