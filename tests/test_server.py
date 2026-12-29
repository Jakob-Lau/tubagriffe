import json, os, sys, tempfile, threading, time, unittest, urllib.request
from pathlib import Path

os.environ["TUBA_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).parent.parent / "server"))
import server

NOTE = "<note><pitch><step>{}</step><alter>{}</alter><octave>{}</octave></pitch><duration>{}</duration><voice>1</voice><!-- imgpos: 10, 20 --></note>"
XML = (
    '<score-partwise><part id="P1"><measure number="1"><attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes>'
    + NOTE.format("A", -1, 2, 2) + NOTE.format("E", -1, 3, 2)
    + '</measure><measure number="2">' + NOTE.format("D", 0, 3, 6)
    + "</measure></part></score-partwise>"
).encode()


class Test(unittest.TestCase):
    def test_takte(self):
        a, b = server.takte_from_xml(XML)
        self.assertEqual([(n["s"], n["a"], n["o"], n["x"]) for n in a["n"]], [("A", -1, 2, 10), ("E", -1, 3, 10)])
        self.assertNotIn("f", a)
        # ein einzelner zu langer Wert ist ein „Takt wiederholen“: ergänzt und zum Prüfen markiert
        self.assertEqual([n["s"] for n in b["n"]], ["A", "E"])
        self.assertEqual(b["f"], 1)

    def test_http(self):
        server.DATA.mkdir(parents=True, exist_ok=True)
        s = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H)
        threading.Thread(target=s.serve_forever, daemon=True).start()

        def call(path, data=None, method=None, **h):
            r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{path}", data, h, method=method)
            return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r).read()

        self.assertIn(b"<title>Tubagriffe", call("/"))
        self.assertTrue(call("/apple-touch-icon.png").startswith(b"\x89PNG"))
        i = json.loads(call("/api/stuecke", XML, **{"X-Titel": "St%C3%BCck"}))["id"]
        for _ in range(50):
            p = json.loads(call(f"/api/stuecke/{i}"))
            if p["status"] == "fertig":
                break
            time.sleep(0.05)
        self.assertEqual((p["titel"], len(p["takte"])), ("Stück", 2))
        call(f"/api/stuecke/{i}", json.dumps({"takte": p["takte"][:1], "tief": True}).encode(), "PUT")
        p = json.loads(call(f"/api/stuecke/{i}"))
        self.assertEqual((len(p["takte"]), p["tief"]), (1, True))
        call(f"/api/stuecke/{i}", method="DELETE")
        self.assertEqual(json.loads(call("/api/stuecke")), [])


unittest.main()
