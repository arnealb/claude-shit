"""End-to-end tests: a real server on a free port with a temporary state, driven by the CLI.

    python3 -m unittest discover tests
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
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

    def panel(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(ROOT / "panel"), *args, "--repo", "testrepo"],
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
        self.assertIn("post geweigerd (5 fouten)", err)
        self.assertIn("kopregel: 112 tekens, 12 te veel", err)
        self.assertIn("bullet 7: 131 tekens, 31 te veel", err)
        self.assertIn("bullets: 7, 2 te veel", err)
        self.assertIn("regel 9: geen kopregel", err)
        self.assertIn("blok 'open': niet afgesloten", err)

    def test_warn_and_block_need_an_afwijking(self):
        r = self.panel("post", "impl", "03", "--state", "you", "--signal", "warn", stdin="Build klaar.\n- Gedaan: x\n")
        self.assertEqual(r.returncode, 1)
        self.assertIn("vraagt een bullet 'Afwijking: …'", r.stderr)

        r = self.panel("post", "impl", "03", "--state", "you", "--signal", "block",
                       stdin="Build klaar, maar te groot.\n- Afwijking: 167 vragen i.p.v. 31\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.last_post("03", "impl")["signal"], "block")

    def test_explicit_ok_signal_is_stored_and_shown(self):
        r = self.panel("post", "review", "04", "--state", "done", "--signal", "ok", "-m", "Review klaar.")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.last_post("04", "review")["signal"], "ok")
        self.assertIn("✅ Review klaar.", self.panel("show", "04").stdout)


if __name__ == "__main__":
    unittest.main()
