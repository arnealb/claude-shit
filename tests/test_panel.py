"""End-to-end tests: a real server on a free port with a temporary state, driven by the CLI.

    python3 -m unittest discover tests
"""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class PanelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        port = free_port()
        cls.url = f"http://127.0.0.1:{port}"
        env = {**os.environ, "PANEL_PORT": str(port), "PANEL_STATE": str(Path(cls.tmp.name) / "state.json")}
        cls.server = subprocess.Popen([sys.executable, str(ROOT / "server.py")], env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                urllib.request.urlopen(cls.url + "/api/state", timeout=1)
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        cls.server.wait()
        cls.tmp.cleanup()

    def panel(self, *args, stdin=None, repo="testrepo"):
        return subprocess.run([sys.executable, str(ROOT / "panel"), *args, "--repo", repo],
                              input=stdin, capture_output=True, text=True,
                              env={**os.environ, "PANEL_URL": self.url}, cwd=self.tmp.name)

    def last_post(self, tid, col):
        state = json.loads(urllib.request.urlopen(self.url + "/api/state").read())
        return state["tickets"][f"testrepo/{tid}"]["cols"][col][-1]

    def test_valid_post_is_stored(self):
        r = self.panel("post", "plan", "01", "--state", "you", "--by", "impl",
                       stdin="Plan klaar; wacht op je ja.\n- Verwacht: 2 bestanden, 10 min\n```cmd\nls\n```\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        post = self.last_post("01", "plan")
        self.assertEqual(post["text"], "Plan klaar; wacht op je ja.")
        self.assertEqual(post["bullets"], ["Verwacht: 2 bestanden, 10 min"])
        self.assertEqual(post["copy"], [{"label": "cmd", "text": "ls"}])
        self.assertNotIn("signal", post)

    def test_all_violations_are_reported_at_once(self):
        raw = "K" * 112 + "\n" + "".join(f"- bullet {i}\n" for i in range(6)) + "- " + "b" * 131 + "\nlosse zin\n```open\nx\n"
        r = self.panel("post", "plan", "02", "--state", "you", stdin=raw)
        self.assertEqual(r.returncode, 1)
        err = r.stderr
        self.assertIn("post geweigerd (2 fouten)", err)
        self.assertIn("regel 9: geen kopregel", err)
        self.assertIn("blok 'open': niet afgesloten", err)

    def test_too_long_lines_are_stored_with_a_warning(self):
        raw = "K" * 108 + "\n- Gedaan: " + "b" * 95 + "\n"
        r = self.panel("post", "impl", "02", "--state", "you", stdin=raw)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("kopregel: 108 tekens, 8 te veel", r.stderr)
        self.assertIn("bullet 1: 103 tekens, 3 te veel", r.stderr)
        self.assertEqual(self.last_post("02", "impl")["text"], "K" * 108)
        self.assertNotIn("_warnings", self.last_post("02", "impl"))

    def test_form_rules_warn_but_store_the_post(self):
        raw = "Review klaar.\n" + "".join(f"- Vraag {i}: x?\n" for i in range(1, 8))
        r = self.panel("post", "review", "03", "--state", "you", "--signal", "warn", stdin=raw)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("bullets: 7, 2 te veel", r.stderr)
        self.assertIn("signal warn zonder 'Afwijking:'", r.stderr)
        self.assertEqual(len(self.last_post("03", "review")["bullets"]), 7)

        r = self.panel("post", "impl", "03", "--state", "you", "--signal", "block",
                       stdin="Build klaar, maar te groot.\n- Afwijking: 167 vragen i.p.v. 31\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.last_post("03", "impl")["signal"], "block")

    def test_explicit_ok_signal_is_stored_and_shown(self):
        r = self.panel("post", "review", "04", "--state", "done", "--signal", "ok", "-m", "Review klaar.")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.last_post("04", "review")["signal"], "ok")
        self.assertIn("✅ Review klaar.", self.panel("show", "04").stdout)

    def unread(self, tid, to):
        q = f"/api/messages?repo=testrepo&id={tid}&to={to}&unread=1"
        return json.loads(urllib.request.urlopen(self.url + q).read())["messages"]

    def send_as_arne(self, tid, to, text, token):
        req = urllib.request.Request(f"{self.url}/api/tickets/testrepo/{tid}/send", method="POST",
                                     data=json.dumps({"to": to, "by": "arne", "text": text, "token": token}).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            return urllib.request.urlopen(req).status
        except urllib.error.HTTPError as e:
            return e.code

    def test_send_then_inbox_shows_and_marks_read(self):
        r = self.panel("send", "10", "--to", "impl", "--by", "orch", stdin="Bouw ticket 10 volgens het plan.\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.unread("10", "impl")), 1)
        r = self.panel("inbox", "10", "--to", "impl")
        self.assertIn("van orch", r.stdout)
        self.assertIn("Bouw ticket 10 volgens het plan.", r.stdout)
        self.assertEqual(self.unread("10", "impl"), [])
        self.assertIn("geen ongelezen", self.panel("inbox", "10", "--to", "impl").stdout)

    def test_orchestrator_alias(self):
        self.panel("send", "11", "--to", "orchestrator", "--by", "impl", "-m", "Plan staat in de plan-kolom.")
        self.assertEqual(len(self.unread("11", "orch")), 1)

    def test_wait_returns_0_on_message_and_2_on_timeout(self):
        r = self.panel("wait", "12", "--to", "review", "--timeout", "1s")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.panel("send", "12", "--to", "review", "--by", "orch", "-m", "Start de review.")
        r = self.panel("wait", "12", "--to", "review", "--timeout", "5s")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("panel inbox --to review", r.stdout)

    def test_wait_by_feature(self):
        self.panel("ticket", "13", "--feature", "feat/x", "--title", "t")
        self.panel("send", "13", "--to", "orch", "--by", "impl", "-m", "Build klaar.")
        r = self.panel("wait", "--feature", "feat/x", "--to", "orch", "--timeout", "5s")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.panel("wait", "--feature", "feat/y", "--to", "orch", "--timeout", "1s")
        self.assertEqual(r.returncode, 2)

    def test_wait_returns_1_when_server_is_gone(self):
        r = subprocess.run([sys.executable, str(ROOT / "panel"), "wait", "14", "--to", "impl", "--repo", "testrepo"],
                           capture_output=True, text=True, cwd=self.tmp.name,
                           env={**os.environ, "PANEL_URL": f"http://127.0.0.1:{free_port()}", "PANEL_WAIT_GRACE": "0"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("niet bereikbaar", r.stderr)

    def test_only_the_panel_page_can_send_as_arne(self):
        r = self.panel("send", "15", "--to", "impl", "--by", "arne", "-m", "ja")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--by arne kan niet", r.stderr)
        self.assertEqual(self.send_as_arne("15", "impl", "ja", "fout-token"), 400)

        page = urllib.request.urlopen(self.url + "/").read().decode()
        token = re.search(r'const TOKEN = "([^"]+)"', page).group(1)
        self.assertEqual(self.send_as_arne("15", "impl", "1 ja, 2 nee", token), 200)
        self.assertEqual(self.unread("15", "impl")[0]["by"], "arne")

    def state(self):
        return json.loads(urllib.request.urlopen(self.url + "/api/state").read())

    def test_steps_are_set_and_the_arrow_moves(self):
        r = self.panel("steps", "s1", "--set", "set bouwen · gratis", "proefrun · jouw ja", "afronden")
        self.assertEqual(r.returncode, 0, r.stderr)
        t = self.state()["tickets"]["testrepo/s1"]
        self.assertEqual((t["steps"][1], t["step"]), ("proefrun · jouw ja", 1))
        self.panel("steps", "s1", "--now", "2")
        self.assertEqual(self.state()["tickets"]["testrepo/s1"]["step"], 2)
        self.panel("steps", "s1", "--now", "klaar")
        self.assertEqual(self.state()["tickets"]["testrepo/s1"]["step"], 4)
        r = self.panel("steps", "s1", "--now", "9")
        self.assertEqual(r.returncode, 1)
        self.assertIn("kies 1 tot 3", r.stderr)

    def test_for_arne_orders_by_urgency(self):
        def post(tid, col, state, text, signal=None):
            args = ["post", col, tid, "--state", state, "--by", "impl"] + (["--signal", signal] if signal else [])
            r = self.panel(*args, stdin=text, repo="arne")
            self.assertEqual(r.returncode, 0, r.stderr)

        self.panel("feature", "feat/a", "--goal", "Weigervragen voor de bot", repo="arne")
        for tid in "abcdefgh":
            self.panel("ticket", tid, "--feature", "feat/a", "--summary", f"- ticket {tid} doet iets", repo="arne")
        self.panel("ticket", "e", "--after", "d", repo="arne")
        post("a", "plan", "you", "Plan klaar; 1 vraag.\n- Vraag 1: x? → voorstel: ja\n")
        post("b", "review", "you", "Tests rood.\n- Afwijking: 4 tests rood\n", "block")
        post("c", "impl", "you", "Groter dan gepland.\n- Afwijking: 167 i.p.v. 31\n", "warn")
        post("d", "plan", "you", "Plan klaar; wacht op je ja.\n")
        post("f", "plan", "done", "Plan klaar.\n- Verwacht: 1 bestand, 0,01 min\n")
        post("f", "impl", "busy", "Bouwt.\n")
        post("g", "commit", "you", "Klaar om te committen.\n", "ok")
        post("h", "impl", "busy", "Bouwt.\n")
        time.sleep(1.3)

        items = [i for i in json.loads(urllib.request.urlopen(self.url + "/api/arne").read())["items"] if i["repo"] == "arne"]
        self.assertEqual([i["id"] for i in items], ["b", "c", "d", "a", "f"])
        self.assertEqual(items[2]["blocks"], ["e"])
        self.assertEqual(items[0]["goal"], "Weigervragen voor de bot")
        self.assertIn("silent_since", items[4])

        out = self.panel("inbox", "--for", "arne", repo="arne").stdout
        self.assertLess(out.index("arne/b"), out.index("arne/c"))
        self.assertIn("houdt e tegen", out)
        self.assertIn("stil sinds", out)

        self.panel("ping", "f", repo="arne")
        items = json.loads(urllib.request.urlopen(self.url + "/api/arne").read())["items"]
        self.assertNotIn("f", [i["id"] for i in items if i["repo"] == "arne"])


if __name__ == "__main__":
    unittest.main()
