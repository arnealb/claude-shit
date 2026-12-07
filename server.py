#!/usr/bin/env python3
"""Local control panel for Claude sessions — a notice board, nothing more.

Sessions post free text per ticket and column through the `panel` CLI. The server
stores the posts and the page shows them; neither generates anything or steers a
session. A ticket is unique per repo: it is stored under "<repo>/<id>".

Sessions can also send each other messages per ticket (`panel send`, `panel inbox`,
`panel wait`). Only a message from Arne counts as his decision, and the server accepts
one only with the token it puts in the page it serves, so the CLI cannot fake one.

    python3 server.py            # http://127.0.0.1:7777
"""
import json
import os
import re
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
STATE_FILE = Path(os.environ.get("PANEL_STATE", ROOT / "state.json"))
PORT = int(os.environ.get("PANEL_PORT", "7777"))

COLUMNS = ("plan", "impl", "impl-ok", "review", "review-ok", "commit")
STATES = ("busy", "you", "done")
SIGNALS = ("ok", "warn", "block")
TICKET_FIELDS = ("title", "feature", "ticket_file", "summary")
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
ROLES = ("impl", "review", "orch", "planner")
MAX_MESSAGE = 8000
# Generated per start and served only inside the page: proof that a message comes from Arne's UI.
TOKEN = secrets.token_urlsafe(24)
MAX_LINE, MAX_BULLETS, MAX_COPY, MAX_LABEL = 100, 5, 6, 40

lock = threading.Lock()


def load():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return {"tickets": {}}


def save(state):
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    tmp.replace(STATE_FILE)


def check_line(value, what, errors):
    """One line of at most MAX_LINE characters; problems are appended to `errors`."""
    value = str(value or "").strip()
    if "\n" in value:
        errors.append(f"{what}: moet één regel zijn")
    elif len(value) > MAX_LINE:
        errors.append(f"{what}: {len(value)} tekens, {len(value) - MAX_LINE} te veel (max {MAX_LINE})")
    return value


def make_post(body, now):
    """A post is an update: one headline, at most five short bullets, optional blocks to copy.

    Every rule is checked and all violations are reported together, so a session can fix
    its post in one go.
    """
    errors = []
    st = body.get("state")
    if st not in STATES:
        errors.append(f"state: moet een van {list(STATES)} zijn")
    signal = body.get("signal")
    if signal is not None and signal not in SIGNALS:
        errors.append(f"signal: moet een van {list(SIGNALS)} zijn")
    text = check_line(body.get("text"), "kopregel", errors)
    if not text:
        errors.append("kopregel: ontbreekt")
    bullets = [check_line(b, f"bullet {i}", errors) for i, b in enumerate(body.get("bullets") or [], 1)]
    if len(bullets) > MAX_BULLETS:
        errors.append(f"bullets: {len(bullets)}, {len(bullets) - MAX_BULLETS} te veel (max {MAX_BULLETS})")
    if signal in ("warn", "block") and not any(b.startswith("Afwijking:") for b in bullets):
        errors.append(f"signal {signal}: vraagt een bullet 'Afwijking: …' (wat anders is dan verwacht)")
    for loose in body.get("loose") or []:
        errors.append(f"regel {loose.get('nr')}: geen kopregel, '- '-bullet of ```-blok: {str(loose.get('text'))[:50]!r}")
    if body.get("unclosed"):
        errors.append(f"blok '{body['unclosed']}': niet afgesloten met ```")
    copy = []
    for c in body.get("copy") or []:
        label = check_line(c.get("label") or "kopieer", "blok-label", errors)[:MAX_LABEL]
        block = str(c.get("text") or "").strip("\n")
        if not block.strip():
            errors.append(f"blok '{label}': leeg")
        copy.append({"label": label, "text": block})
    if len(copy) > MAX_COPY:
        errors.append(f"blokken: {len(copy)}, {len(copy) - MAX_COPY} te veel (max {MAX_COPY})")
    if errors:
        raise ValueError(f"post geweigerd ({len(errors)} fout{'en' if len(errors) > 1 else ''})\n"
                         + "\n".join(f"- {e}" for e in errors))

    post = {"ts": now, "state": st, "text": text}
    if signal:
        post["signal"] = signal
    if bullets:
        post["bullets"] = [b for b in bullets if b]
    if copy:
        post["copy"] = copy
    if body.get("by"):
        post["by"] = str(body["by"])
    return post


def send(state, repo, tid, body, now):
    """A message to the session in role `to` of one ticket."""
    to, by, text = body.get("to"), str(body.get("by") or "").strip(), str(body.get("text") or "").strip()
    if to not in ROLES:
        raise ValueError(f"to: moet een van {list(ROLES)} zijn")
    if not by:
        raise ValueError("by: wie stuurt het bericht?")
    if by == "arne" and body.get("token") != TOKEN:
        raise ValueError("by arne: alleen vanuit het panel zelf; een sessie kan niet namens Arne sturen")
    if not text:
        raise ValueError("leeg bericht")
    if len(text) > MAX_MESSAGE:
        raise ValueError(f"bericht: {len(text)} tekens, max {MAX_MESSAGE}")
    messages = state.setdefault("messages", [])
    messages.append({"id": secrets.token_hex(6), "ts": now, "repo": repo, "tid": tid,
                     "to": to, "by": by, "text": text, "read": None})


def find_messages(state, query):
    """Messages for one role, narrowed to a repo, a ticket or a feature branch."""
    tickets = state["tickets"]
    out = []
    for m in state.get("messages", []):
        if query.get("to") and m["to"] != query["to"]:
            continue
        if query.get("repo") and m["repo"] != query["repo"]:
            continue
        if query.get("id") and m["tid"] != query["id"]:
            continue
        if query.get("feature") and tickets.get(f"{m['repo']}/{m['tid']}", {}).get("feature") != query["feature"]:
            continue
        if query.get("unread") and m["read"]:
            continue
        out.append(m)
    return out


def unpost(tickets, key, body):
    """Remove one post (1-based `nr`, default the last) or all posts from a column."""
    if key not in tickets:
        raise KeyError(key)
    col = body.get("col")
    if col not in COLUMNS:
        raise ValueError(f"kolom moet een van {list(COLUMNS)} zijn")
    posts = tickets[key]["cols"].get(col, [])
    if not posts:
        raise ValueError(f"kolom {col} van {key} is al leeg")
    if body.get("all"):
        posts.clear()
    else:
        nr = body.get("nr") or len(posts)
        if not isinstance(nr, int) or not 1 <= nr <= len(posts):
            raise ValueError(f"post {nr} bestaat niet; {col} heeft er {len(posts)}")
        posts.pop(nr - 1)
    if not posts:
        tickets[key]["cols"].pop(col)
    tickets[key]["updated"] = time.time()


def apply(state, repo, tid, action, body):
    tickets, key = state["tickets"], f"{repo}/{tid}"
    if action == "remove":
        if tickets.pop(key, None) is None:
            raise KeyError(key)
        return
    if action == "unpost":
        unpost(tickets, key, body)
        return

    now = time.time()
    t = tickets.setdefault(key, {"repo": repo, "id": tid, "cols": {}, "merged": False, "created": now})
    if action == "ticket":
        for key in TICKET_FIELDS:
            if body.get(key):
                t[key] = str(body[key])
    elif action == "post":
        col = body.get("col")
        if col not in COLUMNS:
            raise ValueError(f"kolom moet een van {list(COLUMNS)} zijn")
        t["cols"].setdefault(col, []).append(make_post(body, now))
        t["merged"] = False
    elif action == "merged":
        t["merged"] = True
    else:
        raise ValueError(f"onbekende actie: {action}")
    t["updated"] = now


class Handler(BaseHTTPRequestHandler):
    def send(self, code, payload, ctype="application/json; charset=utf-8"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            page = (ROOT / "static" / "index.html").read_text().replace("__PANEL_TOKEN__", TOKEN)
            self.send(200, page.encode(), "text/html; charset=utf-8")
        elif url.path == "/api/state":
            with lock:
                self.send(200, load())
        elif url.path == "/api/messages":
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            with lock:
                self.send(200, {"messages": find_messages(load(), query)})
        else:
            self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path == "/api/messages/read":
            return self.mark_read()
        parts = self.path.strip("/").split("/")
        if len(parts) != 5 or parts[:2] != ["api", "tickets"] or not all(map(ID_RE.match, parts[2:4])):
            return self.send(404, {"error": "verwacht POST /api/tickets/<repo>/<id>/<actie>"})
        repo, tid, action = parts[2:]
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            with lock:
                state = load()
                if action == "send":
                    send(state, repo, tid, body, time.time())
                else:
                    apply(state, repo, tid, action, body)
                save(state)
        except KeyError:
            return self.send(404, {"error": f"ticket {repo}/{tid} bestaat niet"})
        except (ValueError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})
        self.send(200, {"ok": True})

    def mark_read(self):
        try:
            ids = set(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}").get("ids") or [])
        except json.JSONDecodeError as e:
            return self.send(400, {"error": str(e)})
        now = time.time()
        with lock:
            state = load()
            for m in state.get("messages", []):
                if m["id"] in ids and not m["read"]:
                    m["read"] = now
            save(state)
        self.send(200, {"ok": True})

    def log_message(self, fmt, *args):
        if self.command == "POST":
            super().log_message(fmt, *args)


if __name__ == "__main__":
    print(f"panel op http://127.0.0.1:{PORT}  (state: {STATE_FILE})")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
