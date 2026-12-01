"""Thai OCR kit - local web app. Runs only on this computer (127.0.0.1); nothing is sent anywhere.

Start with "Start OCR.bat". The page opens in the default browser.
"""
from __future__ import annotations

import json
import mimetypes
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
WEB_DIR = APP_DIR / "web"
ROOT = APP_DIR.parent
TEMPLATE_DIR = ROOT / "templates"
UPLOAD_DIR = Path(tempfile.gettempdir()) / "ThaiOCR_uploads"
APP_ID = "thai-ocr-kit"
PORTS = range(8765, 8785)


class State:
    def __init__(self):
        self.job = None
        self.readers: dict[tuple, object] = {}
        self.reader_lock = threading.Lock()      # one OCR at a time for the single-file page
        self.loader_lock = threading.Lock()      # page rendering stays responsive during slow handwriting reads
        self.loader = None
        self.allowed: set[str] = set()       # files the page may ask us to render
        self.scan: dict | None = None
        self.server: ThreadingHTTPServer | None = None
        self.port = 0

    def reader(self, photo: bool, model: str = "print"):
        """Reader for the single-file page and area tests. The handwriting model runs in llama-server."""
        import engine
        model = "hand" if model == "hand" else "print"
        url = ""
        if model == "hand":
            import typhoon
            import jobs
            plan = jobs.model_plan("hand")
            url = typhoon.SERVER.ensure(plan["threads"], plan["slots"])
        key = (photo, model, url)
        if key not in self.readers:
            self.readers[key] = engine.Reader(photo=photo, threads=2, model=model, hand_url=url)
        return self.readers[key]

    def load(self, path: str, page: int):
        import engine
        with self.loader_lock:
            if self.loader is None:
                self.loader = engine.PageLoader()
            return self.loader.load(Path(path), page)


S = State()


# ------------------------------------------------------------------------- helpers
def pick_folder(title: str) -> str:
    """Native Windows folder dialog in a helper process (works even when the browser has focus)."""
    try:
        r = subprocess.run([sys.executable, str(APP_DIR / "pick_folder.py"), title], capture_output=True,
                           timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        return ""


def safe_name(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", name).strip(" .")[:80] or "template"


def doc_summary(scan: dict) -> dict:
    import engine
    docs = scan["docs"]
    types: dict[str, int] = {}
    for d in docs:
        ext = Path(d["rel"]).suffix.lower().lstrip(".")
        types[ext] = types.get(ext, 0) + 1
    return {"root": scan["root"], "n_docs": len(docs), "n_pages": sum(d["pages"] for d in docs),
            "types": types, "bad": scan["bad"][:200], "n_bad": len(scan["bad"]),
            "docs": [{"rel": d["rel"], "path": d["path"], "pages": d["pages"]} for d in docs[:500]],
            "workers": engine.worker_count("fast")}


def hand_available() -> bool:
    try:
        import typhoon
        return typhoon.available()
    except Exception:
        return False


def hand_downloadable() -> bool:
    try:
        import typhoon
        return typhoon.binaries_present()
    except Exception:
        return False


def stop_helpers():
    try:
        import typhoon
        typhoon.SERVER.stop()
    except Exception:
        pass


def clean_areas(raw, keep_names: bool = False) -> list[dict]:
    """Box fields {name, x, y, w, h} and keyword fields {name, type: 'label', keys, first}; names made unique."""
    out, seen = [], set()
    for i, a in enumerate(raw or []):
        name = str(a.get("name") or "").strip() or f"ช่อง {i + 1}"
        if not keep_names:
            while name in seen:
                name += "_"
        seen.add(name)
        if a.get("type") == "label":
            out.append({"name": name, "type": "label", "keys": str(a.get("keys") or "").strip()[:300],
                        "first": bool(a.get("first"))})
        else:
            out.append({"name": name, **{k: max(0.0, min(1.0, float(a.get(k, 0)))) for k in ("x", "y", "w", "h")}})
    return out


def selected_pages(spec: str) -> int:
    import engine
    if not S.scan:
        return 0
    return sum(len(engine.parse_pages(spec, d["pages"])) for d in S.scan["docs"])


# ------------------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "ThaiOCR"

    def log_message(self, *a):   # keep the console clean for the people using it
        pass

    # -- plumbing
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _err(self, msg: str, code: int = 400):
        self._json({"error": msg}, code)

    def _body(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    # -- GET
    def do_GET(self):
        if not self._host_ok():
            return self._err("forbidden", 403)
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if u.path in ("/", "/index.html"):
                return self._static("index.html")
            if u.path.startswith("/static/"):
                return self._static(u.path[len("/static/"):])
            if u.path == "/api/ping":
                return self._json({"app": APP_ID})
            if u.path == "/api/info":
                import engine
                total, avail = engine.ram_gb()
                return self._json({"version": engine.VERSION, "cores": os.cpu_count(), "ram": round(total, 1),
                                   "workers": engine.worker_count("fast"), "job": bool(S.job and S.job.thread.is_alive()),
                                   "has_job": S.job is not None, "hand": hand_available(),
                                   "hand_download": hand_downloadable()})
            if u.path == "/api/hand/status":
                import typhoon
                return self._json({**typhoon.DOWNLOADER.status(), "page": typhoon.PAGE_URL,
                                   "folder": str(typhoon.ADDON / "model"), "files": [f["name"] for f in typhoon.FILES]})
            if u.path == "/api/job/status":
                return self._json(S.job.status() if S.job else {"state": "none"})
            if u.path == "/api/page-image":
                return self._page_image(q)
            if u.path == "/api/templates":
                TEMPLATE_DIR.mkdir(exist_ok=True)
                out = []
                for f in sorted(TEMPLATE_DIR.glob("*.json")):
                    try:
                        t = json.loads(f.read_text(encoding="utf-8"))
                        out.append({"name": t["name"], "areas": t["areas"]})
                    except Exception:
                        continue
                return self._json(out)
            return self._err("not found", 404)
        except Exception as e:
            traceback.print_exc()
            return self._err(f"{type(e).__name__}: {e}", 500)

    def _static(self, name: str):
        p = (WEB_DIR / name).resolve()
        if not p.is_file() or WEB_DIR.resolve() not in p.parents:
            return self._err("not found", 404)
        ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript",):
            ctype += "; charset=utf-8"
        self._send(200, p.read_bytes(), ctype)

    def _page_image(self, q: dict):
        import cv2
        path = q.get("path", "")
        if path not in S.allowed:
            return self._err("not allowed", 403)
        page = int(q.get("page", 0))
        w = max(200, min(2000, int(q.get("w", 1100))))
        img = S.load(path, page)
        h0, w0 = img.shape[:2]
        if w0 > w:
            img = cv2.resize(img, (w, int(h0 * w / w0)), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        self._send(200, buf.tobytes(), "image/jpeg", {"X-Page-Size": f"{w0}x{h0}"})

    # -- POST
    def do_POST(self):
        if not self._host_ok() or self.headers.get("X-ThaiOCR") != "1":
            return self._err("forbidden", 403)
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path == "/api/upload":
                return self._upload()
            data = json.loads(self._body() or b"{}")
            fn = ROUTES.get(u.path)
            if not fn:
                return self._err("not found", 404)
            return fn(self, data)
        except Exception as e:
            traceback.print_exc()
            return self._err(f"{type(e).__name__}: {e}", 500)

    def _upload(self):
        import engine
        name = urllib.parse.unquote(self.headers.get("X-Filename") or "file")
        name = safe_name(Path(name).name)
        if Path(name).suffix.lower() not in engine.SUPPORTED:
            return self._err("unsupported")
        d = UPLOAD_DIR / uuid.uuid4().hex[:12]
        d.mkdir(parents=True, exist_ok=True)
        p = d / name
        n = int(self.headers.get("Content-Length") or 0)
        with open(p, "wb") as f:
            while n > 0:
                chunk = self.rfile.read(min(n, 1 << 20))
                if not chunk:
                    break
                f.write(chunk)
                n -= len(chunk)
        try:
            pages = engine.count_pages(p)
        except Exception:
            return self._err("cannot_open")
        S.allowed.add(str(p))
        return self._json({"path": str(p), "name": name, "pages": pages})

    # -- API actions
    def api_pick_folder(self, data):
        return self._json({"path": pick_folder(data.get("title") or "Select folder")})

    def api_scan(self, data):
        import jobs
        folder = (data.get("folder") or "").strip().strip('"')
        if not folder or not Path(folder).is_dir():
            return self._err("folder_not_found")
        settings = {"folder": folder, "subfolders": bool(data.get("subfolders", True))}
        sc = jobs.scan(settings)
        S.scan = sc
        S.allowed.update(d["path"] for d in sc["docs"])
        out = doc_summary(sc)
        out["outdir"] = jobs.default_outdir(settings)
        out["previous"] = (Path(out["outdir"]) / jobs.PROGRESS_DIR).is_dir()
        return self._json(out)

    def api_estimate(self, data):
        import engine
        import jobs
        spec = data.get("pages") or "all"
        if not engine.valid_page_spec(spec):
            return self._err("bad_pages")
        n = selected_pages(spec)
        photo = bool(data.get("photo"))
        model = data.get("model") if data.get("model") in ("print", "hand", "auto") else "print"
        plan = jobs.model_plan(model, data.get("speed") or "fast", photo)
        cores = plan["threads"] if model == "hand" else plan["workers"]
        return self._json({"pages": n, "workers": cores, "model": model,
                           "seconds": jobs.estimate_seconds(n, plan["workers"], photo, model, plan["threads"])})

    def api_ocr_page(self, data):
        path = data.get("path", "")
        if path not in S.allowed:
            return self._err("not allowed", 403)
        photo = bool(data.get("photo"))
        model = "hand" if data.get("model") == "hand" else "print"
        if model == "hand" and not hand_available():
            return self._err("handwriting_missing")
        img = S.load(path, int(data.get("page", 0)))
        with S.reader_lock:
            r = S.reader(photo, model)
            t = time.time()
            res = r.read_full(img, want_lines=True)
            if photo and r.dewarper is not None:
                res["size"] = [int(img.shape[1]), int(img.shape[0])]
        res["seconds"] = round(time.time() - t, 2)
        return self._json(res)

    def api_test_areas(self, data):
        path = data.get("path", "")
        if path not in S.allowed:
            return self._err("not allowed", 403)
        model = "hand" if data.get("model") == "hand" else "print"     # 'auto' tests like printed
        if model == "hand" and not hand_available():
            return self._err("handwriting_missing")
        img = S.load(path, int(data.get("page", 0)))
        with S.reader_lock:
            r = S.reader(bool(data.get("photo")), model)
            res = r.read_areas(img, clean_areas(data.get("areas"), keep_names=True))
        return self._json(res)

    def api_job_start(self, data):
        import engine
        import jobs
        if S.job and S.job.thread.is_alive():
            return self._err("job_running")
        folder = (data.get("folder") or "").strip().strip('"')
        if not folder or not Path(folder).is_dir():
            return self._err("folder_not_found")
        if not engine.valid_page_spec(data.get("pages") or "all"):
            return self._err("bad_pages")
        mode = "areas" if data.get("mode") == "areas" else "full"
        areas = []
        if mode == "areas":
            areas = clean_areas(data.get("areas"))
            if not areas:
                return self._err("no_areas")
            if any(a.get("type") == "label" and not a["keys"] for a in areas):
                return self._err("no_keys")
        model = data.get("model") if data.get("model") in ("print", "hand", "auto") else "print"
        if model != "print" and not hand_available():
            return self._err("handwriting_missing")
        import flags
        fl = data.get("flag") or {}
        flag = {"threshold": float(fl.get("threshold", 0.85)), "basis": "line" if fl.get("basis") == "line" else "page",
                "empty": bool(fl.get("empty", True)), "rename": bool(fl.get("rename", True)),
                "suffix": flags.clean_suffix(str(fl.get("suffix", flags.DEFAULT["suffix"]))),
                "mark": bool(fl.get("mark", True)), "copy": bool(fl.get("copy", False))}
        outs = data.get("outputs") or {}
        outputs = {k: bool(outs.get(k)) for k in ("xlsx", "txt", "csv", "json")}
        if not any(outputs.values()):
            outputs["xlsx"] = True
        settings = {"folder": folder, "subfolders": bool(data.get("subfolders", True)), "mode": mode,
                    "areas": areas, "pages": data.get("pages") or "all", "photo": bool(data.get("photo")),
                    "outputs": outputs, "speed": "half" if data.get("speed") == "half" else "fast", "flag": flag,
                    "model": model,
                    "outdir": (data.get("outdir") or "").strip().strip('"') or None}
        try:
            od = Path(settings["outdir"] or jobs.default_outdir(settings))
            od.mkdir(parents=True, exist_ok=True)
            probe = od / ".write_test"
            probe.write_text("ok")
            probe.unlink()
        except Exception:
            return self._err("outdir_not_writable")
        S.job = jobs.Job(settings).start()
        return self._json(S.job.status())

    def api_job_control(self, data):
        if not S.job:
            return self._err("no_job")
        act = data.get("action")
        {"pause": S.job.pause, "resume": S.job.resume, "stop": S.job.stop}.get(act, lambda: None)()
        return self._json(S.job.status())

    def api_open(self, data):
        p = Path(data.get("path") or "")
        ok = S.job and p.exists() and (str(p).startswith(str(S.job.outdir)) or p == S.job.outdir)
        if not ok:
            return self._err("not allowed", 403)
        os.startfile(str(p)) if os.name == "nt" else subprocess.Popen(["xdg-open", str(p)])
        return self._json({"ok": True})

    def api_template_save(self, data):
        name = (data.get("name") or "").strip()
        areas = clean_areas(data.get("areas"), keep_names=True)
        if not name or not areas:
            return self._err("bad_template")
        TEMPLATE_DIR.mkdir(exist_ok=True)
        (TEMPLATE_DIR / (safe_name(name) + ".json")).write_text(
            json.dumps({"name": name, "areas": areas}, ensure_ascii=False, indent=1), encoding="utf-8")
        return self._json({"ok": True})

    def api_template_delete(self, data):
        f = TEMPLATE_DIR / (safe_name(data.get("name") or "") + ".json")
        if f.exists():
            f.unlink()
        return self._json({"ok": True})

    def api_hand_download(self, data):
        import typhoon
        if not typhoon.binaries_present():
            return self._err("handwriting_missing")
        act = data.get("action")
        if act == "start":
            return self._json(typhoon.DOWNLOADER.start())
        if act == "cancel":
            typhoon.DOWNLOADER.cancel()
        elif act == "open_folder":
            (typhoon.ADDON / "model").mkdir(parents=True, exist_ok=True)
            os.startfile(str(typhoon.ADDON / "model")) if os.name == "nt" else None
        return self._json(typhoon.DOWNLOADER.status())

    def api_quit(self, data):
        if S.job and S.job.thread.is_alive() and not data.get("force"):
            return self._err("job_running")
        if S.job and S.job.thread.is_alive():
            S.job.stop()
            S.job.thread.join(timeout=60)
        self._json({"ok": True})
        threading.Thread(target=lambda: (time.sleep(0.5), stop_helpers(), os._exit(0)), daemon=True).start()


ROUTES = {
    "/api/pick-folder": Handler.api_pick_folder,
    "/api/scan": Handler.api_scan,
    "/api/estimate": Handler.api_estimate,
    "/api/ocr-page": Handler.api_ocr_page,
    "/api/test-areas": Handler.api_test_areas,
    "/api/job/start": Handler.api_job_start,
    "/api/job/control": Handler.api_job_control,
    "/api/open": Handler.api_open,
    "/api/templates/save": Handler.api_template_save,
    "/api/templates/delete": Handler.api_template_delete,
    "/api/quit": Handler.api_quit,
    "/api/hand/download": Handler.api_hand_download,
}


# ------------------------------------------------------------------------- main
def running_instance() -> int | None:
    for port in PORTS:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=0.4) as r:
                if json.loads(r.read()).get("app") == APP_ID:
                    return port
        except Exception:
            continue
    return None


def free_port() -> int:
    for port in PORTS:
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("no free port")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        pass
    port = running_instance()
    if port:
        print("โปรแกรมเปิดอยู่แล้ว กำลังเปิดหน้าเว็บ... / Already running, opening the page...")
        webbrowser.open(f"http://127.0.0.1:{port}/")
        time.sleep(2)
        return
    sys.path.insert(0, str(APP_DIR))
    port = free_port()
    S.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    S.server.daemon_threads = True
    url = f"http://127.0.0.1:{port}/"
    print("=" * 64)
    print("  Thai OCR พร้อมใช้งาน / ready")
    print(f"  {url}")
    print()
    print("  อย่าปิดหน้าต่างสีดำนี้ระหว่างใช้งาน (ปิดหน้าต่างนี้ = ปิดโปรแกรม)")
    print("  Keep this window open while you work. Closing it quits the program.")
    print("=" * 64)
    if not os.environ.get("THAIOCR_NO_BROWSER"):
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    import atexit
    atexit.register(stop_helpers)
    try:
        S.server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_helpers()


if __name__ == "__main__":
    main()
