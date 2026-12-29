"""Read local aggregates and accept explicit feedback over loopback only."""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


def aggregate(core, profile, days):
    base = core.folder(profile)
    learn = core.module("learn")
    learn.BASE = base
    captured = []
    learn.print = captured.append
    learn.report(SimpleNamespace(project=None, days=days, json=True))
    report = json.loads(captured[0])
    today = date.today()
    series = {(today-timedelta(days=i)).isoformat(): dict(prompts=0, initial=0, live=0,
              repeat=0, stops=0, sessions=0, gained=0, lost=0, up=0, down=0)
              for i in reversed(range(days))}
    first = next(iter(series))
    rows, muted = [], []
    note_status = {}
    projects = base / "projects"
    if projects.is_symlink() or projects.resolve() != projects:
        raise ValueError("Redirected projects")
    for scope in [base, *projects.glob("*")]:
        if not scope.is_dir() or scope.resolve() != scope:
            continue
        for key, note, verified in core.candidates(learn, scope):
            label = "global" if scope == base else scope.name
            note_status[label + "\0" + key + "\0" + note] = verified
    last = None
    if (base / core.DB).exists():
        with closing(core.connect(base, read_only=True)) as db:
            db.execute("BEGIN")
            meta = db.execute("SELECT value FROM meta WHERE key='salt'").fetchone()
            if not meta or not meta[0]:
                raise ValueError("Activity database is missing its index salt")
            salt = meta[0].encode()
            status = {core.hmac.new(salt, k.encode(), core.hashlib.sha256).hexdigest(): v
                      for k, v in note_status.items()}
            muted = [dict(row) for row in db.execute(
                "SELECT id,stamp,lesson FROM activity WHERE vote=-1 ORDER BY id DESC")]
            last = db.execute("SELECT MAX(stamp) FROM activity").fetchone()[0]
            for row in db.execute("""SELECT id,stamp,kind,repeated,initial,live,lesson,vote,version
                                    FROM activity WHERE stamp>=? ORDER BY id DESC""", (first,)):
                point = series.get(row["stamp"][:10])
                if point is None:
                    continue
                if row["kind"] == "UserPromptSubmit":
                    point["prompts"] += 1
                    point["repeat"] += row["repeated"]
                    point["initial"] += row["initial"]
                    point["live"] += row["live"]
                    point["gained"] += row["live"] > row["initial"]
                    point["lost"] += row["live"] < row["initial"]
                    point["up"] += row["vote"] == 1
                    point["down"] += row["vote"] == -1
                    if row["lesson"] and len(rows) < 30:
                        rows.append({k: row[k] for k in ("id", "stamp", "lesson", "vote", "initial", "repeated")})
                        rows[-1]["verified"] = status.get(row["version"])
                elif row["kind"] == "Stop":
                    point["stops"] += 1
                elif row["kind"] == "SessionStart":
                    point["sessions"] += 1
    totals = {k: sum(point[k] for point in series.values()) for k in series[first]}
    return {"report": report, "totals": totals, "series": series, "rows": rows,
            "last": last, "has_notes": bool(note_status), "muted": muted}


def vote(core, obj):
    if not isinstance(obj, dict) or obj.get("profile") not in core.PROFILES:
        raise ValueError
    key, value = obj.get("id"), obj.get("vote")
    if type(key) is not int or not 0 < key < 2**63 or type(value) is not int or value not in (-1, 0, 1):
        raise ValueError
    base = core.folder(obj["profile"])
    if not (base / core.DB).exists():
        raise ValueError
    with closing(core.connect(base)) as db, db:
        updated = db.execute("UPDATE activity SET vote=? WHERE id=? AND live=1", (value or None, key))
        if updated.rowcount != 1:
            raise ValueError


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, value, mime="application/json"):
        data = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        host = "127.0.0.1:" + str(self.server.server_port)
        return (self.headers.get("Host") == host and
                self.headers.get("Origin", "http://" + host) == "http://" + host and
                self.headers.get("Sec-Fetch-Site") in (None, "same-origin", "none"))

    def do_GET(self):
        if not self.allowed():
            return self.respond(403, {})
        url = urlsplit(self.path)
        if url.path in ASSETS:
            name, mime = ASSETS[url.path]
            return self.respond(200, (ROOT / name).read_bytes(), mime)
        if url.path == "/api/health":
            return self.respond(200, {"name": "PDCA Learning", "version": "1.1.0"})
        if url.path != "/api/report":
            return self.respond(404, {})
        day = parse_qs(url.query).get("days", ["28"])[0]
        if day not in ("1", "7", "28", "90"):
            return self.respond(400, {})
        core = self.server.core
        data = {}
        for profile in core.PROFILES:
            try:
                data[profile] = aggregate(core, profile, int(day))
            except (ValueError, sqlite3.Error, OSError, KeyError):
                data[profile] = {"error": True}
        self.respond(200, {"profiles": data, "as_of": datetime.now().isoformat(timespec="seconds")})

    def do_POST(self):
        if (not self.allowed() or not self.headers.get("Origin") or self.path != "/api/vote"
                or self.headers.get_content_type() != "application/json"):
            return self.respond(403, {})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length < 512:
                raise ValueError
            vote(self.server.core, json.loads(self.rfile.read(length)))
        except (ValueError, TypeError, OSError, sqlite3.Error):
            return self.respond(400, {})
        self.respond(200, {"ok": True})


def serve(core, args):
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18765)
    opts = parser.parse_args(args)
    with ThreadingHTTPServer(("127.0.0.1", opts.port), Handler) as server:
        server.core = core
        print(f"PDCA Learning at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
