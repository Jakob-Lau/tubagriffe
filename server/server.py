"""Webserver, Notenerkennung und Stücke-Ablage für „Tubagriffe üben“ (Pillow und pypdfium2, sonst nur Python-Standardbibliothek; homr läuft als eigenes Programm)."""
import json, os, re, shutil, subprocess, sys, threading, uuid
from urllib.parse import unquote
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA = Path(os.environ.get("TUBA_DATA", "data")).resolve() / "stuecke"
PORT = int(os.environ.get("TUBA_PORT", "8093"))
HOST = os.environ.get("TUBA_HOST", "127.0.0.1")
HOMR = os.environ.get("TUBA_HOMR", "homr")
WEB = Path(os.environ.get("TUBA_WEB") or Path(__file__).resolve().parent.parent / "web")
MAX = 40 * 1024 * 1024
one_at_a_time = threading.Lock()
save_lock = threading.Lock()


def takte_from_xml(xml, page=0):
    """MusicXML -> Takte mit Noten; markiert Takte, deren Länge nicht zur Taktart passt."""
    root = ET.fromstring(xml, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    part = root.find("part")
    div, full, row, out = 1, None, 0, []
    for m in part.findall("measure") if part is not None else []:
        pr = m.find("print")
        if pr is not None and pr.get("new-system") == "yes" and out:
            row += 1
        if m.findtext("attributes/divisions"):
            div = int(m.findtext("attributes/divisions"))
        try:
            full = 4 * int(m.findtext("attributes/time/beats")) / int(m.findtext("attributes/time/beat-type"))
        except (TypeError, ValueError, ZeroDivisionError):
            pass  # keine oder unlesbare Taktangabe: die bisherige gilt weiter
        notes, total, count, voice = [], 0.0, 0, None
        for n in m.findall("note"):
            if n.find("chord") is not None or n.find("grace") is not None:
                continue
            voice = voice or n.findtext("voice")
            if n.findtext("voice") != voice:
                continue
            total += float(n.findtext("duration") or 0) / div
            count += 1
            p = n.find("pitch")
            if p is None:
                continue
            e = dict(s=p.findtext("step"), a=int(float(p.findtext("alter") or 0)), o=int(p.findtext("octave")))
            if any(t.get("type") == "stop" for t in n.findall("tie")):
                e["t"] = 1
            for c in n:
                hit = c.tag is ET.Comment and re.search(r"imgpos: (-?\d+), (-?\d+)", c.text or "")
                if hit:
                    e["x"], e["y"] = int(hit[1]), int(hit[2])
            notes.append(e)
        t = dict(p=page, r=row, n=notes)
        if full and total != full and (out or total > full):
            t["f"] = 1
            # homr liest das Zeichen „Takt wiederholen“ als einzelnen, zu langen Wert
            if count == 1 and total > full and out:
                t["n"] = [{k: v for k, v in e.items() if k not in "xyt"} for e in out[-1]["n"]]
        out.append(t)
    return out


def read(d):
    with save_lock:  # Windows ersetzt keine Datei, die gerade gelesen wird
        return json.loads((d / "stueck.json").read_text(encoding="utf-8"))


def write(d, info):
    with save_lock:
        tmp = d / "stueck.tmp"
        tmp.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        tmp.replace(d / "stueck.json")


def pages(d, src):
    import pypdfium2
    from PIL import Image, ImageOps
    imgs = []
    if src.read_bytes()[:5] == b"%PDF-":
        for page in pypdfium2.PdfDocument(str(src)):
            w, h = page.get_size()
            imgs.append(page.render(scale=2000 / max(w, h)).to_pil())
    else:
        im = ImageOps.exif_transpose(Image.open(src))
        im.thumbnail((2400, 2400))
        imgs.append(im)
    for i, im in enumerate(imgs):
        im.convert("RGB").save(d / f"{i}.jpg", quality=90)
    return len(imgs)


def work(d, info):
    try:
        src = d / "original"
        takte = []
        if src.read_bytes()[:200].lstrip(b"\xef\xbb\xbf \r\n").startswith(b"<"):
            takte, info["seiten"] = takte_from_xml(src.read_bytes()), 0
        else:
            with one_at_a_time:
                n = pages(d, src)
                for i in range(n):
                    info["status"] = f"Seite {i + 1} von {n} wird gelesen"
                    write(d, info)
                    r = subprocess.run([HOMR, "--no-title", f"{i}.jpg"], cwd=d, capture_output=True, text=True, timeout=1800)
                    xml = d / f"{i}.musicxml"
                    if xml.exists():
                        takte += takte_from_xml(xml.read_bytes(), i)
                    else:
                        print(r.stderr[-3000:], file=sys.stderr, flush=True)
                info["seiten"] = n
        if not any(t["n"] for t in takte):
            raise ValueError("keine Noten gefunden")
        info.update(takte=takte, status="fertig")
    except Exception as e:  # der Fehler steht im Protokoll und beim Stück
        print("Fehler:", repr(e), file=sys.stderr, flush=True)
        info["status"] = "fehler"
    write(d, info)


class H(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if 0 < n <= MAX else None

    def piece(self, rest=""):
        m = re.fullmatch(r"/api/stuecke/([0-9a-f]{32})" + rest, self.path)
        return (DATA / m[1], m) if m and (DATA / m[1] / "stueck.json").exists() else (None, None)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self.reply(200, (WEB / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/apple-touch-icon.png":
            return self.reply(200, (WEB / "apple-touch-icon.png").read_bytes(), "image/png")
        if self.path == "/api/stuecke":
            out = []
            for f in sorted(DATA.glob("*/stueck.json"), key=lambda f: f.stat().st_mtime, reverse=True):
                i = read(f.parent)
                out.append({k: i.get(k) for k in ("id", "titel", "status")})
            return self.reply(200, out)
        d, m = self.piece(r"/(\d+)\.jpg")
        if d and (d / f"{m[2]}.jpg").exists():
            return self.reply(200, (d / f"{m[2]}.jpg").read_bytes(), "image/jpeg")
        d, _ = self.piece()
        if d:
            return self.reply(200, read(d))
        self.reply(404, {})

    def do_POST(self):
        if self.path != "/api/stuecke":
            return self.reply(404, {})
        b = self.body()
        if not b:
            return self.reply(413, {})
        i = uuid.uuid4().hex
        d = DATA / i
        d.mkdir(parents=True)
        (d / "original").write_bytes(b)
        info = dict(id=i, titel=unquote(self.headers.get("X-Titel") or "Ohne Titel")[:120], status="wartet")
        write(d, info)
        threading.Thread(target=work, args=(d, info), daemon=True).start()
        self.reply(200, {"id": i})

    def do_PUT(self):
        d, _ = self.piece()
        b = self.body()
        if not d or not b:
            return self.reply(404, {})
        try:
            new = json.loads(b)
            info = read(d)
            assert info["status"] == "fertig" and isinstance(new["takte"], list)
            info.update(takte=new["takte"], tief=bool(new.get("tief")))
        except (ValueError, KeyError, TypeError, AssertionError):
            return self.reply(400, {})
        write(d, info)
        self.reply(200, {})

    def do_DELETE(self):
        d, _ = self.piece()
        if not d:
            return self.reply(404, {})
        shutil.rmtree(d)
        self.reply(200, {})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    for f in DATA.glob("*/stueck.json"):  # nach einem Neustart unterbrochene Erkennung wiederholen
        i = read(f.parent)
        if i["status"] not in ("fertig", "fehler"):
            threading.Thread(target=work, args=(f.parent, i), daemon=True).start()
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
