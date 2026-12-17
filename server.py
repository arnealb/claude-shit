#!/usr/bin/env python3
"""Local control panel for Claude sessions — a notice board, nothing more.

Sessions post free text per ticket and column through the `panel` CLI. The server
stores the posts and the page shows them; neither generates anything or steers a
session. A ticket is unique per repo: it is stored under "<repo>/<id>".

Sessions can also send each other messages per ticket (`panel send`, `panel inbox`,
`panel wait`). Only a message from Arne counts as his decision, and the server accepts
one only with the token it puts in the page it serves, so the CLI cannot fake one.

`/api/arne` is the list "Voor Arne": only what needs him, most urgent first, the same
for the page and for `panel inbox --for arne`.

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
TICKET_FIELDS = ("title", "feature", "ticket_file", "summary")  # plus "after": ids this ticket waits for
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
ROLES = ("impl", "review", "orch", "planner")
DEFAULT_EXPECTED_MIN = 30  # a busy post is "stil" after 2x the expected duration
OLD_AFTER = 7 * 86400  # items without a new post for this long sink to "Oud"
# Ranks in "Voor Arne", most urgent first.
RANK_BLOCK, RANK_WARN, RANK_UNBLOCKS, RANK_YOU, RANK_SILENT = range(5)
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


def check_line(value, what, errors, warnings):
    """One line; more than MAX_LINE characters is a warning, not a refusal, so a session
    does not spend a turn re-posting over a few characters."""
    value = str(value or "").strip()
    if "\n" in value:
        errors.append(f"{what}: moet één regel zijn")
    elif len(value) > MAX_LINE:
        warnings.append(f"{what}: {len(value)} tekens, {len(value) - MAX_LINE} te veel (max {MAX_LINE})")
    return value


def make_post(body, now):
    """A post is an update: one headline, at most five short bullets, optional blocks to copy.

    Every rule is checked and all violations are reported together, so a session can fix
    its post in one go. Lines that are too long are stored anyway; they come back as
    warnings in `post["_warnings"]`, which the caller pops before storing.
    """
    errors, warnings = [], []
    st = body.get("state")
    if st not in STATES:
        errors.append(f"state: moet een van {list(STATES)} zijn")
    signal = body.get("signal")
    if signal is not None and signal not in SIGNALS:
        errors.append(f"signal: moet een van {list(SIGNALS)} zijn")
    text = check_line(body.get("text"), "kopregel", errors, warnings)
    if not text:
        errors.append("kopregel: ontbreekt")
    bullets = [check_line(b, f"bullet {i}", errors, warnings) for i, b in enumerate(body.get("bullets") or [], 1)]
    # Form rules only warn: a refused post costs the session a turn and makes it drop
    # content (a question) to fit. Refused is only what cannot be stored as a post.
    if len(bullets) > MAX_BULLETS:
        warnings.append(f"bullets: {len(bullets)}, {len(bullets) - MAX_BULLETS} te veel (max {MAX_BULLETS})")
    if signal in ("warn", "block") and not any(b.startswith("Afwijking:") for b in bullets):
        warnings.append(f"signal {signal} zonder 'Afwijking:'-bullet; alleen nodig bij een echte afwijking")
    for loose in body.get("loose") or []:
        errors.append(f"regel {loose.get('nr')}: geen kopregel, '- '-bullet of ```-blok: {str(loose.get('text'))[:50]!r}")
    if body.get("unclosed"):
        errors.append(f"blok '{body['unclosed']}': niet afgesloten met ```")
    copy = []
    for c in body.get("copy") or []:
        label = check_line(c.get("label") or "kopieer", "blok-label", errors, [])[:MAX_LABEL]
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
    if warnings:
        post["_warnings"] = warnings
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


def last_post(t):
    """(column, post) of the newest post of a ticket, or (None, None)."""
    best = (None, None)
    for col, posts in t["cols"].items():
        if posts and (best[1] is None or posts[-1]["ts"] > best[1]["ts"]):
            best = (col, posts[-1])
    return best


def expected_minutes(t):
    """Duration from the newest `Verwacht:` bullet in the plan column, else the default."""
    for post in reversed(t["cols"].get("plan", [])):
        for b in post.get("bullets", []):
            if b.startswith("Verwacht:"):
                m = re.search(r"(\d+(?:[.,]\d+)?)\s*(min|minuten|m\b|u\b|uur|h\b)", b)
                if m:
                    n = float(m.group(1).replace(",", "."))
                    return n * 60 if m.group(2) in ("u", "uur", "h") else n
    return DEFAULT_EXPECTED_MIN


def for_arne(state, now):
    """What needs Arne, over all repos: ❌ > ⚠️ > decisions that unblock other tickets >
    other decisions > busy posts that went silent. ✅ posts stay out. Items without a new
    post for a week go to the bottom, marked `old`."""
    tickets, features = state["tickets"], state.get("features", {})
    open_ = [t for t in tickets.values() if not t.get("merged")]
    waiting_on = {}
    for t in open_:
        for dep in t.get("after", []):
            waiting_on.setdefault(f"{t['repo']}/{dep}", []).append(t["id"])
    items = []
    for t in open_:
        col, post = last_post(t)
        if not post or post.get("signal") == "ok":
            continue
        key = f"{t['repo']}/{t['id']}"
        item = {"repo": t["repo"], "id": t["id"], "title": t.get("title", ""), "feature": t.get("feature", ""),
                "goal": features.get(f"{t['repo']}/{t.get('feature', '')}", {}).get("goal", ""),
                "summary": t.get("summary", ""), "col": col, "post": post,
                "blocks": sorted(waiting_on.get(key, []))}
        signal, state_ = post.get("signal"), post["state"]
        if signal == "block":
            item["rank"] = RANK_BLOCK
        elif signal == "warn":
            item["rank"] = RANK_WARN
        elif state_ == "you":
            item["rank"] = RANK_UNBLOCKS if item["blocks"] else RANK_YOU
        elif state_ == "busy":
            since = max(post["ts"], t.get("pinged", 0))
            limit = 2 * expected_minutes(t) * 60
            if now - since < limit:
                continue
            item["rank"], item["silent_since"] = RANK_SILENT, since
        else:
            continue
        item["old"] = now - post["ts"] > OLD_AFTER
        items.append(item)
    items.sort(key=lambda i: (i["old"], i["rank"], i["post"]["ts"]))
    return items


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


def set_steps(t, body):
    """The steps of a ticket and where it is: `step` is 1-based, len+1 means all done."""
    if body.get("steps") is not None:
        steps = [str(s).strip() for s in body["steps"] if str(s).strip()]
        if not steps or len(steps) > 20 or any(len(s) > 100 for s in steps):
            raise ValueError("steps: 1 tot 20 stappen, elk max 100 tekens")
        t["steps"], t["step"] = steps, 1
    now = body.get("now")
    if now is not None:
        steps = t.get("steps") or []
        if not steps:
            raise ValueError("now: dit ticket heeft nog geen stappen; zet ze eerst met --set")
        n = len(steps) + 1 if now == "klaar" else int(now)
        if not 1 <= n <= len(steps) + 1:
            raise ValueError(f"now: kies 1 tot {len(steps)}, of 'klaar'")
        t["step"] = n


def apply(state, repo, tid, action, body):
    """Change the state; returns warnings for the caller (only posts have them)."""
    tickets, key = state["tickets"], f"{repo}/{tid}"
    if action == "remove":
        if tickets.pop(key, None) is None:
            raise KeyError(key)
        return
    if action == "unpost":
        unpost(tickets, key, body)
        return
    if action == "ping":
        if key not in tickets:
            raise KeyError(key)
        tickets[key]["pinged"] = time.time()
        return

    now = time.time()
    t = tickets.setdefault(key, {"repo": repo, "id": tid, "cols": {}, "merged": False, "created": now})
    if action == "ticket":
        for key in TICKET_FIELDS:
            if body.get(key):
                t[key] = str(body[key])
        if body.get("after") is not None:
            after = [a.strip() for a in str(body["after"]).split(",") if a.strip()]
            bad = [a for a in after if not ID_RE.match(a)]
            if bad:
                raise ValueError(f"after: geen geldig ticket-id: {bad}")
            t["after"] = after
    elif action == "post":
        col = body.get("col")
        if col not in COLUMNS:
            raise ValueError(f"kolom moet een van {list(COLUMNS)} zijn")
        post = make_post(body, now)
        warnings = post.pop("_warnings", [])
        t["cols"].setdefault(col, []).append(post)
        t["merged"] = False
        t["updated"] = now
        return warnings
    elif action == "steps":
        set_steps(t, body)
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
        elif url.path == "/api/arne":
            with lock:
                self.send(200, {"items": for_arne(load(), time.time())})
        elif url.path == "/api/messages":
            query = {k: v[0] for k, v in parse_qs(url.query).items()}
            with lock:
                self.send(200, {"messages": find_messages(load(), query)})
        else:
            self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.path == "/api/messages/read":
            return self.mark_read()
        if self.path == "/api/features":
            return self.set_feature()
        parts = self.path.strip("/").split("/")
        if len(parts) != 5 or parts[:2] != ["api", "tickets"] or not all(map(ID_RE.match, parts[2:4])):
            return self.send(404, {"error": "verwacht POST /api/tickets/<repo>/<id>/<actie>"})
        repo, tid, action = parts[2:]
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            warnings = []
            with lock:
                state = load()
                if action == "send":
                    send(state, repo, tid, body, time.time())
                else:
                    warnings = apply(state, repo, tid, action, body) or []
                save(state)
        except KeyError:
            return self.send(404, {"error": f"ticket {repo}/{tid} bestaat niet"})
        except (ValueError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})
        self.send(200, {"ok": True, "warnings": warnings})

    def set_feature(self):
        """The goal of a feature branch ("reeks"), shown with every item of that branch."""
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            repo, feature, goal = body.get("repo"), str(body.get("feature") or "").strip(), str(body.get("goal") or "").strip()
            if not repo or not ID_RE.match(repo) or not feature or not goal:
                raise ValueError("verwacht repo, feature en goal")
            if len(goal) > 200:
                raise ValueError(f"goal: {len(goal)} tekens, max 200")
        except (ValueError, json.JSONDecodeError) as e:
            return self.send(400, {"error": str(e)})
        with lock:
            state = load()
            state.setdefault("features", {})[f"{repo}/{feature}"] = {"goal": goal, "updated": time.time()}
            save(state)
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
