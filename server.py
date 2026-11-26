#!/usr/bin/env python3
"""Local control panel for Claude sessions — a notice board, nothing more.

Sessions post free text per ticket and column through the `panel` CLI. The server
stores the posts and the page shows them; neither generates anything or steers a
session. A ticket is unique per repo: it is stored under "<repo>/<id>".

    python3 server.py            # http://127.0.0.1:7777
"""
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_FILE = Path(os.environ.get("PANEL_STATE", ROOT / "state.json"))
PORT = int(os.environ.get("PANEL_PORT", "7777"))

COLUMNS = ("plan", "impl", "impl-ok", "review", "review-ok", "commit")
STATES = ("busy", "you", "done")
TICKET_FIELDS = ("title", "feature", "ticket_file", "summary")
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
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


def one_line(value, what):
    value = str(value or "").strip()
    if "\n" in value:
        raise ValueError(f"{what} moet één regel zijn")
    if len(value) > MAX_LINE:
        raise ValueError(f"{what} is {len(value)} tekens, max {MAX_LINE}")
    return value


def make_post(body, now):
    """A post is an update: one headline, at most five short bullets, optional blocks to copy."""
    st = body.get("state")
    if st not in STATES:
        raise ValueError(f"state moet een van {list(STATES)} zijn")
    text = one_line(body.get("text"), "de kopregel")
    if not text:
        raise ValueError("lege kopregel")
    bullets = [one_line(b, "een bullet") for b in body.get("bullets") or []]
    if len(bullets) > MAX_BULLETS:
        raise ValueError(f"{len(bullets)} bullets, max {MAX_BULLETS}")
    copy = []
    for c in body.get("copy") or []:
        label = one_line(c.get("label") or "kopieer", "een blok-label")[:MAX_LABEL]
        block = str(c.get("text") or "").strip("\n")
        if not block.strip():
            raise ValueError(f"leeg blok '{label}'")
        copy.append({"label": label, "text": block})
    if len(copy) > MAX_COPY:
        raise ValueError(f"{len(copy)} blokken, max {MAX_COPY}")
    post = {"ts": now, "state": st, "text": text}
    if bullets:
        post["bullets"] = [b for b in bullets if b]
    if copy:
        post["copy"] = copy
    if body.get("by"):
        post["by"] = str(body["by"])
    return post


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
        if self.path in ("/", "/index.html"):
            self.send(200, (ROOT / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            with lock:
                self.send(200, load())
        else:
            self.send(404, {"error": "not found"})

    def do_POST(self):
        parts = self.path.strip("/").split("/")
        if len(parts) != 5 or parts[:2] != ["api", "tickets"] or not all(map(ID_RE.match, parts[2:4])):
            return self.send(404, {"error": "verwacht POST /api/tickets/<repo>/<id>/<actie>"})
        repo, tid, action = parts[2:]
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            with lock:
                state = load()
                apply(state, repo, tid, action, body)
                save(state)
        except KeyError:
            return self.send(404, {"error": f"ticket {repo}/{tid} bestaat niet"})
        except (ValueError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})
        self.send(200, {"ok": True})

    def log_message(self, fmt, *args):
        if self.command == "POST":
            super().log_message(fmt, *args)


if __name__ == "__main__":
    print(f"panel op http://127.0.0.1:{PORT}  (state: {STATE_FILE})")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
