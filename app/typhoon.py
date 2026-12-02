"""Handwriting model: Typhoon OCR V2 0.8B (typhoon-ai/typhoon-ocr2-0.8b-GGUF) on llama.cpp's llama-server.

The add-on lives in addons/handwriting/ (llama.cpp DLLs, and the two GGUF files). The server runs inside a second
python.exe (llama_host.py loads llama-server-impl.dll; no llama-server.exe is started), on 127.0.0.1 only, is started when the handwriting model is first needed and stopped with the program.
The model is a vision-language model: much better on handwriting, receipts and photos, much slower on a CPU.
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "addons" / "handwriting"
HOST = Path(__file__).resolve().with_name("llama_host.py")   # runs the llama.cpp server inside python.exe
MODEL = ADDON / "model" / "typhoon-ocr2-0.8b-Q8_0.gguf"
MMPROJ = ADDON / "model" / "mmproj-typhoon-ocr2-0.8b-f16.gguf"
LOG = Path(tempfile.gettempdir()) / "ThaiOCR_handwriting_server.log"

# The card: long side >= 1600 px, small Thai text reads poorly below that. On a CPU, reading the image (prefill)
# is most of the time (i7-12700: ~150 image tokens/s vs ~40 text tokens/s), so pages are capped at 1800 px:
# 1600 and 2000 px gave the same text on our test pages, 1800 keeps a margin for small print.
MIN_LONG, MAX_LONG = 1600, 1800
IMAGE_TOKENS = 4096                 # 32x32 px per token: covers an 1800 px page with room to spare
MAX_NEW_TOKENS = 4096
CTX_PER_SLOT = IMAGE_TOKENS + MAX_NEW_TOKENS + 1024

# The model was trained on fixed prompts; this one must be used exactly as written (model card).
PROMPT = """- Extract layout information from the provided PDF image.
- For each layout element, output its bbox, category, and the text content within the bbox.
- Bbox format: [x1, y1, x2, y2].
- Allowed layout categories: ['header', 'title', 'text', 'figure', 'table', 'formula', 'figure_caption', 'table_caption', 'formula_caption', 'figure_footnote', 'table_footnote', 'page_footnote', 'footer'].
- Text extraction and formatting:
  1) For 'figure', the text field must be an empty string.
  2) For 'formula', format text as LaTeX.
  3) For 'table', format text as HTML.
  4) For all other categories (e.g., text, title), format text as Markdown.
- The output text must be exactly the original text from the image, with no translation or rewriting.
- Sort all layout elements in human reading order.
- Final output must be a single JSON object."""


# --------------------------------------------------------------------------- downloading the model
# The zip ships the llama.cpp server DLLs; the 1 GB model is downloaded on first use. Pinned to one revision and checked
# against its SHA256, so every PC runs exactly the same model.
REPO = "typhoon-ai/typhoon-ocr2-0.8b-GGUF"
REVISION = "14d8f9906dec869f21ad3f6a0a31f2a0d8c33566"
DEFAULT_SOURCE = f"https://huggingface.co/{REPO}/resolve/{REVISION}/"
PAGE_URL = f"https://huggingface.co/{REPO}/tree/{REVISION}"
FILES = [
    {"name": "typhoon-ocr2-0.8b-Q8_0.gguf", "size": 811842464,
     "sha256": "10d111b1558a0d51aaa7350e0dc65d66fe28ae27e9a03ddc9215ecb9baed3a84"},
    {"name": "mmproj-typhoon-ocr2-0.8b-f16.gguf", "size": 204986688,
     "sha256": "23edf37c46101bb3931662c03d6375206b11a2b6a3dc0d61390ac9f020cd87a5"},
]
SOURCE_FILE = ADDON / "model_source.txt"


def binaries_present() -> bool:
    import llama_host
    return llama_host.library().exists()


def sources() -> list[str]:
    """Where to get the model, in order: THAIOCR_MODEL_SOURCE, the first line of model_source.txt (an internal web
    address or a shared folder such as \\\\server\\share\\typhoon set by IT), then Hugging Face."""
    out = []
    env = os.environ.get("THAIOCR_MODEL_SOURCE", "").strip()
    if env:
        out.append(env)
    if SOURCE_FILE.exists():
        for line in SOURCE_FILE.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                out.append(line)
                break
    out.append(DEFAULT_SOURCE)
    return out


class Downloader:
    """(The failure code is called "fail", not "error": the page treats any reply with "error" as a failed request.)
    Downloads (or copies from a shared folder) the model files with resume, progress and SHA256 checks."""

    def __init__(self):
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None
        self._cancel = threading.Event()
        self.st = {"state": "idle", "done": 0, "total": sum(f["size"] for f in FILES), "file": "", "source": "",
                   "speed": 0.0, "fail": "", "detail": ""}

    def status(self) -> dict:
        with self.lock:
            d = dict(self.st)
        if d["state"] in ("idle", "error", "cancelled") and available():
            d["state"] = "done"
        if d["state"] in ("idle", "error", "cancelled"):     # count what is already on disk
            d["done"] = sum(_have_bytes(f) for f in FILES)
        return d

    def _set(self, **kw):
        with self.lock:
            self.st.update(kw)

    def start(self) -> dict:
        if self.thread and self.thread.is_alive():
            return self.status()
        self._cancel.clear()
        self._set(state="downloading", fail="", detail="", speed=0.0)
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self.status()

    def cancel(self):
        self._cancel.set()

    def _run(self):
        try:
            (ADDON / "model").mkdir(parents=True, exist_ok=True)
            need = sum(f["size"] - _have_bytes(f) for f in FILES if not _final(f).exists())
            free = shutil_disk_free(ADDON / "model")
            if free is not None and free < need + 200 * 2**20:
                raise DownloadError("disk_full", f"{need / 2**30:.1f} GB needed, {free / 2**30:.1f} GB free")
            errors = []
            for f in FILES:
                if _final(f).exists() and _final(f).stat().st_size == f["size"]:
                    continue
                for src in sources():
                    try:
                        self._fetch(f, src)
                        break
                    except DownloadError as e:
                        if e.code in ("cancelled", "disk_full", "bad_hash"):
                            raise
                        errors.append(e)
                else:
                    e = errors[-1] if errors else DownloadError("network", "")
                    raise e
            self._set(state="done", done=self.st["total"], file="", speed=0.0)
        except DownloadError as e:
            self._set(state="cancelled" if e.code == "cancelled" else "error", fail=e.code, detail=e.detail[:300])
        except Exception as e:  # unexpected: show it rather than hang
            self._set(state="error", fail="unknown", detail=f"{type(e).__name__}: {e}"[:300])

    def _fetch(self, f: dict, src: str):
        part = _final(f).with_suffix(".part")
        base_done = sum(_have_bytes(g) for g in FILES if g is not f)
        self._set(file=f["name"], source=src)
        is_url = src.lower().startswith(("http://", "https://"))
        have = part.stat().st_size if part.exists() else 0
        if have > f["size"]:
            part.unlink()
            have = 0
        t0, last = time.time(), have
        try:
            if is_url:
                req = urllib.request.Request(src.rstrip("/") + "/" + f["name"],
                                             headers={"User-Agent": "ThaiOCR-kit", **({"Range": f"bytes={have}-"} if have else {})})
                resp = urllib.request.urlopen(req, timeout=30)
                if have and resp.status != 206:     # server ignored the range: start again
                    have = 0
                stream = resp
            else:
                stream = open(Path(src) / f["name"], "rb")
                stream.seek(have)
            with stream, open(part, "ab" if have else "wb") as out:
                while True:
                    if self._cancel.is_set():
                        raise DownloadError("cancelled", "")
                    chunk = stream.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    have += len(chunk)
                    el = time.time() - t0
                    self._set(done=base_done + have, speed=(have - last) / el if el > 0.5 else 0.0)
        except DownloadError:
            raise
        except urllib.error.HTTPError as e:
            raise DownloadError("http", f"{e.code} {e.reason} ({src})")
        except (urllib.error.URLError, socket.timeout, ConnectionError, TimeoutError) as e:
            raise DownloadError("network", f"{getattr(e, 'reason', e)} ({src})")
        except FileNotFoundError as e:
            raise DownloadError("not_found", str(e))
        except OSError as e:
            if getattr(e, "errno", None) == 28:
                raise DownloadError("disk_full", str(e))
            raise DownloadError("network", f"{e} ({src})")
        if have < f["size"]:
            raise DownloadError("network", f"incomplete: {have}/{f['size']} bytes ({src})")
        self._set(state="verifying")
        if _sha256(part) != f["sha256"]:
            part.unlink()
            raise DownloadError("bad_hash", f["name"])
        os.replace(part, _final(f))
        self._set(state="downloading")


class DownloadError(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(code)
        self.code, self.detail = code, detail


def _final(f: dict) -> Path:
    return ADDON / "model" / f["name"]


def _have_bytes(f: dict) -> int:
    p = _final(f)
    if p.exists():
        return p.stat().st_size
    part = p.with_suffix(".part")
    return part.stat().st_size if part.exists() else 0


def _sha256(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def shutil_disk_free(p: Path) -> int | None:
    try:
        import shutil
        return shutil.disk_usage(p).free
    except Exception:
        return None


DOWNLOADER = Downloader()


def external_url() -> str:
    """THAIOCR_HAND_URL=http://host:port uses an already running llama-server with this model (for example one
    shared server set up by IT) instead of starting the bundled one."""
    return os.environ.get("THAIOCR_HAND_URL", "").rstrip("/")


def available() -> bool:
    return bool(external_url()) or (binaries_present() and MODEL.exists() and MMPROJ.exists())


# --------------------------------------------------------------------------- server process
class Server:
    """One llama-server for the whole program, shared by the single-file page and batch jobs."""

    def __init__(self):
        self.proc: subprocess.Popen | None = None
        self.url = ""
        self.slots = 0
        self.lock = threading.Lock()

    def ensure(self, threads: int, slots: int = 2, timeout: float = 180) -> str:
        """Start (or reuse) the server; returns its base URL. Restarts if more parallel slots are needed."""
        if external_url():
            return external_url()
        with self.lock:
            if self.proc and self.proc.poll() is None and self.slots >= slots:
                return self.url
            self._stop()
            if not available():
                raise RuntimeError("handwriting_missing")
            port = _free_port()
            cmd = [sys.executable, str(HOST), "-m", str(MODEL), "--mmproj", str(MMPROJ), "--jinja", "--reasoning", "off",
                   "-c", str(CTX_PER_SLOT * slots), "-np", str(slots), "--image-max-tokens", str(IMAGE_TOKENS),
                   "--host", "127.0.0.1", "--port", str(port), "-t", str(max(1, threads)), "--no-webui"]
            log = open(LOG, "w", encoding="utf-8", errors="replace")
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
            self.proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, cwd=str(HOST.parent),
                                         creationflags=flags)
            _kill_with_us(self.proc)
            self.url, self.slots = f"http://127.0.0.1:{port}", slots
            t0 = time.time()
            while time.time() - t0 < timeout:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"handwriting_failed: server exited, see {LOG}")
                try:
                    with urllib.request.urlopen(self.url + "/health", timeout=2) as r:
                        if json.loads(r.read()).get("status") == "ok":
                            return self.url
                except Exception:
                    pass
                time.sleep(0.5)
            self._stop()
            raise RuntimeError(f"handwriting_failed: server did not start, see {LOG}")

    def _stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except Exception:
                self.proc.kill()
        self.proc = None

    def stop(self):
        with self.lock:
            self._stop()


SERVER = Server()


_JOB = None


def _kill_with_us(proc: subprocess.Popen) -> None:
    """Put the server in a Windows job object that ends it when this program ends, even if the person just
    closes the black window (otherwise llama-server would keep running in the background)."""
    global _JOB
    if os.name != "nt":
        return
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.windll.kernel32
        k.CreateJobObjectW.restype = wintypes.HANDLE
        if _JOB is None:
            _JOB = k.CreateJobObjectW(None, None)

            class BASIC(ctypes.Structure):
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                            ("SchedulingClass", wintypes.DWORD)]

            class IO(ctypes.Structure):
                _fields_ = [(n, ctypes.c_uint64) for n in ("r", "w", "o", "rb", "wb", "ob")]

            class EXT(ctypes.Structure):
                _fields_ = [("Basic", BASIC), ("Io", IO), ("ProcessMemoryLimit", ctypes.c_size_t),
                            ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                            ("PeakJobMemoryUsed", ctypes.c_size_t)]
            info = EXT()
            info.Basic.LimitFlags = 0x2000   # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            k.SetInformationJobObject(wintypes.HANDLE(_JOB), 9, ctypes.byref(info), ctypes.sizeof(info))
        k.AssignProcessToJobObject(wintypes.HANDLE(_JOB), wintypes.HANDLE(int(proc._handle)))
    except Exception:
        pass


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# --------------------------------------------------------------------------- reading a page
def _prepare(img: np.ndarray) -> tuple[str, float]:
    """BGR page -> PNG data URL with the long side between MIN_LONG and MAX_LONG."""
    h, w = img.shape[:2]
    s = 1.0
    if max(h, w) < MIN_LONG:
        s = MIN_LONG / max(h, w)
    elif max(h, w) > MAX_LONG:
        s = MAX_LONG / max(h, w)
    if s != 1.0:
        img = cv2.resize(img, (round(w * s), round(h * s)),
                         interpolation=cv2.INTER_LANCZOS4 if s > 1 else cv2.INTER_AREA)
    ok, buf = cv2.imencode(".png", img)
    return "data:image/png;base64," + base64.b64encode(buf.tobytes()).decode(), s


def parse_elements(raw: str) -> list[dict]:
    """The model's JSON list of elements (inside a ```json fence); keeps the complete ones if output was cut."""
    m = re.search(r"```json\s*\n(.*?)(?:\n```|$)", raw, re.DOTALL)
    text = (m.group(1) if m else raw).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        cut = text.rfind('{"bbox"')
        try:
            data = json.loads(text[:cut].rstrip().rstrip(",") + "]") if cut > 0 else []
        except json.JSONDecodeError:
            data = []
    if isinstance(data, dict):   # some outputs wrap the list
        data = next((v for v in data.values() if isinstance(v, list)), [])
    return [e for e in data if isinstance(e, dict)]


_TAG = re.compile(r"<[^>]+>")


def element_lines(e: dict) -> list[str]:
    """Plain-text lines of one element: tables become 'cell | cell' rows, Markdown marks are dropped."""
    t = str(e.get("text") or "")
    if e.get("category") == "table" or "<tr" in t.lower():
        rows = []
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.DOTALL | re.IGNORECASE):
            cells = [_TAG.sub("", c).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.DOTALL | re.IGNORECASE)]
            if any(cells):
                rows.append(" | ".join(cells))
        return rows or [_TAG.sub(" ", t).strip()]
    t = re.sub(r"^\s{0,3}#{1,6}\s*", "", t, flags=re.MULTILINE)      # headings
    t = re.sub(r"(\*\*|__)(.*?)\1", r"\2", t)                        # bold
    return [ln.strip() for ln in t.split("\n") if ln.strip()]


def read(img: np.ndarray, url: str, timeout: float = 900) -> dict:
    """Returns {text, conf, lines:[{text, confidence, box, row}], seconds, tokens}. Boxes are in img pixels."""
    H, W = img.shape[:2]
    data_url, _ = _prepare(img)
    body = {"model": "typhoon-ocr2", "temperature": 0.0, "max_tokens": MAX_NEW_TOKENS,
            "logprobs": True, "top_logprobs": 1,     # llama-server returns nothing with top_logprobs 0
            "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": data_url}},
                                                      {"type": "text", "text": PROMPT}]}]}
    req = urllib.request.Request(url + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        resp = json.loads(r.read())
    choice = resp["choices"][0]
    raw = choice["message"].get("content") or ""
    conf = _confidence(choice)
    lines, texts = [], []
    for i, e in enumerate(parse_elements(raw)):
        if e.get("category") in ("figure",):
            continue
        b = e.get("bbox") or [0, 0, 1000, 1000]
        try:
            x1, y1, x2, y2 = [float(v) for v in b[:4]]
        except Exception:
            x1, y1, x2, y2 = 0, 0, 1000, 1000
        box = [[x1 * W / 1000, y1 * H / 1000], [x2 * W / 1000, y1 * H / 1000],
               [x2 * W / 1000, y2 * H / 1000], [x1 * W / 1000, y2 * H / 1000]]
        el = element_lines(e)
        n = max(1, len(el))
        for j, ln in enumerate(el):   # split the element's box evenly between its lines (good enough for search)
            yy1, yy2 = box[0][1] + (box[2][1] - box[0][1]) * j / n, box[0][1] + (box[2][1] - box[0][1]) * (j + 1) / n
            lines.append({"text": ln, "confidence": conf if conf is not None else 0.0, "row": len(lines),
                          "box": [[box[0][0], yy1], [box[1][0], yy1], [box[2][0], yy2], [box[3][0], yy2]]})
        if el:
            texts.append("\n".join(el))
    if not lines and raw.strip() and not raw.lstrip().startswith(("```", "[", "{")):
        lines = [{"text": raw.strip(), "confidence": conf or 0.0, "row": 0, "box": [[0, 0], [W, 0], [W, H], [0, H]]}]
        texts = [raw.strip()]
    finish = choice.get("finish_reason")
    return {"text": "\n\n".join(texts), "conf": conf if lines else None, "lines": lines,
            "seconds": round(time.time() - t0, 2), "truncated": finish == "length",
            "tokens": (resp.get("usage") or {}).get("completion_tokens")}


def _confidence(choice: dict) -> float | None:
    """Mean probability of the tokens that carry text (JSON keys, boxes and punctuation are skipped).
    A vision-language model's token probability is not the same scale as the printed-text model's confidence:
    it is usually high, and a wrong but fluent reading can still score well."""
    lp = ((choice.get("logprobs") or {}).get("content")) or []
    if not lp:
        return None
    probs = []
    in_text = False
    for t in lp:
        tok = t.get("token", "")
        if '"text"' in tok or tok.strip() == "text":
            in_text = True
            continue
        if in_text and ('"bbox"' in tok or '"category"' in tok or tok.strip() in ("bbox", "category")):
            in_text = False
        if in_text and any(ch.isalnum() for ch in tok):
            probs.append(math.exp(max(-50.0, float(t.get("logprob", 0.0)))))
    if not probs:
        probs = [math.exp(max(-50.0, float(t.get("logprob", 0.0)))) for t in lp]
    return round(sum(probs) / len(probs), 4) if probs else None
