"""Thai OCR kit - document loading and the OCR worker.

Everything that touches files or the model lives here, so the web app, the
drag-and-drop batch script and the worker processes all behave the same.
"""
from __future__ import annotations

import os
import re
import sys
from collections import OrderedDict
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
MODEL_DIR = ROOT / "model"
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

VERSION = "1.3.1"
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".jfif"}
PDF_EXT = {".pdf"}
SUPPORTED = IMAGE_EXT | PDF_EXT
RENDER_DPI = 300          # PDF pages are rendered at this resolution
MAX_SIDE = 6000           # cap for huge pages (A0 drawings, giant scans)
REVIEW_BELOW = 0.85       # pages under this confidence are flagged "please check"
OUTPUT_SUFFIX = "_OCR"    # output folders end with this; never scanned as input


# --------------------------------------------------------------------------- files
def list_documents(folder: str | os.PathLike, subfolders: bool = True) -> list[Path]:
    """Supported files under folder, sorted naturally, skipping our own output folders and temp files."""
    folder = Path(folder)
    found: list[Path] = []
    if subfolders:
        for dirpath, dirnames, filenames in os.walk(folder):
            dirnames[:] = sorted(d for d in dirnames
                                 if not d.startswith(".") and not d.endswith(OUTPUT_SUFFIX) and d != "_progress")
            for f in filenames:
                p = Path(dirpath) / f
                if _wanted(p):
                    found.append(p)
    else:
        found = [p for p in folder.iterdir() if p.is_file() and _wanted(p)]
    return sorted(found, key=lambda p: natural_key(str(p.relative_to(folder))))


def _wanted(p: Path) -> bool:
    n = p.name
    return p.suffix.lower() in SUPPORTED and not n.startswith("~$") and not n.startswith(".")


def natural_key(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def count_pages(path: Path) -> int:
    ext = path.suffix.lower()
    if ext in PDF_EXT:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(str(path))
        try:
            return len(pdf)
        finally:
            pdf.close()
    if ext in (".tif", ".tiff"):
        from PIL import Image
        with Image.open(path) as im:
            return getattr(im, "n_frames", 1)
    return 1


def parse_pages(spec: str, n: int) -> list[int]:
    """'all' | 'first' | 'last' | '1-3, 5, 8-' (1-based, for each file) -> sorted 0-based indices that exist.
    '1 - 10', '1–10' (en dash), '1 ถึง 10' and '10-1' all mean pages 1 to 10."""
    spec = (spec or "all").strip().lower()
    if n <= 0:
        return []
    if spec in ("all", ""):
        return list(range(n))
    if spec == "first":
        return [0]
    if spec == "last":
        return [n - 1]
    out: set[int] = set()
    # join the dash to its numbers first: split at spaces, "1 - 10" became "1", "-", "10" and "-" meant every page
    spec = re.sub(r"\s*(?:-|–|—|ถึง|to)\s*", "-", spec)
    for part in re.split(r"[,\s]+", spec):
        if not part:
            continue
        m = re.fullmatch(r"(\d*)-(\d*)", part)
        if m and (m.group(1) or m.group(2)):
            a = int(m.group(1)) if m.group(1) else 1
            b = int(m.group(2)) if m.group(2) else n
            a, b = min(a, b), max(a, b)
            out.update(range(max(1, a), min(n, b) + 1))
        elif part.isdigit():
            if 1 <= int(part) <= n:
                out.add(int(part))
        else:
            raise ValueError(f"cannot understand page list: {spec!r}")
    return sorted(i - 1 for i in out)


def valid_page_spec(spec: str) -> bool:
    try:
        parse_pages(spec, 10_000)
        return True
    except ValueError:
        return False


class PageLoader:
    """Loads one page of a PDF / TIFF / image as a BGR array; keeps a few PDFs open."""

    def __init__(self, keep: int = 4):
        self.keep = keep
        self.pdfs: OrderedDict[str, object] = OrderedDict()

    def _pdf(self, path: Path):
        import pypdfium2 as pdfium
        key = str(path)
        if key in self.pdfs:
            self.pdfs.move_to_end(key)
            return self.pdfs[key]
        doc = pdfium.PdfDocument(key)
        self.pdfs[key] = doc
        while len(self.pdfs) > self.keep:
            _, old = self.pdfs.popitem(last=False)
            try:
                old.close()
            except Exception:
                pass
        return doc

    def load(self, path: Path, index: int = 0) -> np.ndarray:
        path = Path(path)
        ext = path.suffix.lower()
        if ext in PDF_EXT:
            page = self._pdf(path)[index]
            w, h = page.get_size()
            scale = min(RENDER_DPI / 72.0, MAX_SIDE / max(w, h, 1))
            pil = page.render(scale=scale).to_pil().convert("RGB")
            page.close()
            return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)
        if ext in (".tif", ".tiff"):
            from PIL import Image, ImageOps
            with Image.open(path) as im:
                im.seek(index)
                frame = ImageOps.exif_transpose(im.convert("RGB")) if index == 0 else im.convert("RGB")
                img = cv2.cvtColor(np.asarray(frame), cv2.COLOR_RGB2BGR)
        else:
            # np.fromfile + imdecode: cv2.imread cannot open Thai / non-ASCII paths on Windows.
            img = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is None:
                from PIL import Image, ImageOps
                with Image.open(path) as im:
                    img = cv2.cvtColor(np.asarray(ImageOps.exif_transpose(im).convert("RGB")), cv2.COLOR_RGB2BGR)
        h, w = img.shape[:2]
        if max(h, w) > MAX_SIDE:
            s = MAX_SIDE / max(h, w)
            img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        return img

    def close(self):
        for d in self.pdfs.values():
            try:
                d.close()
            except Exception:
                pass
        self.pdfs.clear()


# --------------------------------------------------------------------------- OCR
def crop_area(img: np.ndarray, area: dict, pad: float = 0.004) -> np.ndarray:
    """area = {x, y, w, h} as fractions (0-1) of the page; a little padding so edge letters survive."""
    H, W = img.shape[:2]
    x0 = max(0, int((area["x"] - pad) * W))
    y0 = max(0, int((area["y"] - pad) * H))
    x1 = min(W, int((area["x"] + area["w"] + pad) * W))
    y1 = min(H, int((area["y"] + area["h"] + pad) * H))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return np.full((32, 64, 3), 255, np.uint8)
    return np.ascontiguousarray(img[y0:y1, x0:x1])


def weighted_conf(lines: list[dict]) -> float | None:
    chars = sum(len(l["text"]) for l in lines)
    if not chars:
        return None
    return round(sum(l["confidence"] * len(l["text"]) for l in lines) / chars, 4)


MODELS = ("print", "hand", "auto")   # printed-text model / handwriting model / printed first, handwriting if unsure


class Reader:
    """OCR in this process. model: 'print' = OpenThai (fast, printed text), 'hand' = Typhoon OCR V2 through the
    local llama-server (slow, handwriting/photos), 'auto' = OpenThai first and Typhoon only for pages or fields
    that OpenThai reads below `auto_below` confidence (or not at all)."""

    def __init__(self, photo: bool = False, threads: int = 1, model: str = "print", hand_url: str = "",
                 auto_below: float = REVIEW_BELOW):
        self.model = model if model in MODELS else "print"
        self.hand_url, self.auto_below, self.threads = hand_url, auto_below, threads
        self._ocr = None
        self.dewarper = None
        if photo:
            from runtime.dewarp import Dewarper
            self.dewarper = Dewarper(MODEL_DIR / "dewarp", backend="uvdoc", threads=threads,
                                     providers=["CPUExecutionProvider"])
        if self.model != "hand":
            _ = self.ocr

    @property
    def ocr(self):
        if self._ocr is None:
            from runtime.line_engine import LineOCR
            backend = os.environ.get("THAIOCR_BACKEND")          # "onnxruntime" or "openvino" (troubleshooting)
            over = {"runtime": {"backend": backend}} if backend else {}
            self._ocr = LineOCR(str(MODEL_DIR), threads=self.threads, **over)
        return self._ocr

    def flatten(self, img: np.ndarray) -> np.ndarray:
        if self.dewarper is None:
            return img
        out, _ = self.dewarper(img)
        return out

    def _read(self, img: np.ndarray) -> dict:
        """{text, conf, lines, model, conf_print?} with the chosen model; lines carry text/confidence/box/row."""
        if self.model == "hand":
            return self._hand(img)
        r = self.ocr.read(img)
        out = {"text": r["text"], "conf": weighted_conf(r["lines"]), "lines": r["lines"], "model": "print"}
        if self.model == "auto" and self.hand_url and (out["conf"] is None or out["conf"] < self.auto_below):
            try:
                h = self._hand(img)
                if h["text"].strip():
                    h["conf_print"] = out["conf"]
                    return h
            except Exception:
                pass          # keep the printed-text result if the handwriting model fails
        return out

    def _hand(self, img: np.ndarray) -> dict:
        import typhoon
        if not self.hand_url:
            raise RuntimeError("handwriting_missing")
        r = typhoon.read(img, self.hand_url)
        return {"text": r["text"], "conf": r["conf"], "lines": r["lines"], "model": "hand",
                "truncated": r.get("truncated", False)}

    def read_full(self, img: np.ndarray, want_lines: bool = False) -> dict:
        r = self._read(self.flatten(img))
        res = {"text": r["text"], "conf": r["conf"], "n_lines": len(r["lines"]), "model": r["model"],
               "lc": [round(l["confidence"], 3) for l in r["lines"]] if r["model"] == "print" else []}
        if "conf_print" in r:
            res["conf_print"] = r["conf_print"]
        if r.get("truncated"):
            res["truncated"] = True
        if want_lines:
            res["lines"] = [{"text": l["text"], "confidence": l["confidence"], "box": l["box"]} for l in r["lines"]]
            res["size"] = [int(img.shape[1]), int(img.shape[0])]
        return res

    def read_areas(self, img: np.ndarray, areas: list[dict]) -> dict:
        """Box fields read the drawn rectangle; keyword fields search the whole page for their label."""
        img = self.flatten(img)
        H, W = img.shape[:2]
        fields, fconf, where, used = {}, {}, {}, set()
        labels = [a for a in areas if a.get("type") == "label"]
        page = self._read(img) if labels else None
        if page:
            used.add(page["model"])
        page_lines = page["lines"] if page else []
        all_keys = [k for a in labels for k in split_keys(a.get("keys", ""))]
        for a in areas:
            name = a["name"]
            if a.get("type") == "label":
                keys = split_keys(a.get("keys", ""))
                hit = find_label(page_lines, keys, [k for k in all_keys if k not in keys], bool(a.get("first")))
                if hit:
                    fields[name], fconf[name], box = hit
                    xs, ys = [p[0] for p in box], [p[1] for p in box]
                    where[name] = [min(xs) / W, min(ys) / H, (max(xs) - min(xs)) / W, (max(ys) - min(ys)) / H]
                else:
                    fields[name], fconf[name] = "", None
                continue
            r = self._read(crop_area(img, a))
            used.add(r["model"])
            fields[name] = r["text"].replace("\n\n", "\n").lstrip(":：;- \n")   # drop a label's colon caught in the box
            fconf[name] = r["conf"]
        confs = [c for c in fconf.values() if c is not None]
        return {"fields": fields, "fconf": fconf, "where": where, "conf": min(confs) if confs else None,
                "n_lines": sum(1 for v in fields.values() if v),
                "model": "hand" if used == {"hand"} else ("mixed" if "hand" in used else "print")}


# --------------------------------------------------------------------------- keyword fields
_SEP = " :：.-=|"


def split_keys(s: str) -> list[str]:
    """'เลขที่เอกสาร, No.' -> ['เลขที่เอกสาร', 'No.']  (comma, / or new line separate alternatives)."""
    return [k.strip() for k in re.split(r"[,/\n]", s or "") if k.strip()]


def _find(text: str, key: str, fuzzy: bool = True) -> tuple[int, int] | None:
    """(start, end) of key in text, ignoring spaces and case; allows small OCR slips in longer labels."""
    idx = [i for i, ch in enumerate(text) if not ch.isspace()]
    comp = "".join(text[i] for i in idx).lower()
    k = re.sub(r"\s+", "", key).lower()
    if not k or not comp:
        return None
    p = comp.find(k)
    if p < 0 and fuzzy and len(k) >= 4 and len(comp) >= len(k) - 1:
        import difflib
        best, bp, bl = 0.0, -1, len(k)
        for L in (len(k) - 1, len(k), len(k) + 1):
            for s in range(0, max(1, len(comp) - L + 1)):
                r = difflib.SequenceMatcher(None, comp[s:s + L], k).ratio()
                if r > best:
                    best, bp, bl = r, s, L
        if best >= 0.84:
            p, k = bp, comp[bp:bp + bl]
    if p < 0:
        return None
    return idx[p], idx[p + len(k) - 1] + 1


def find_label(lines: list[dict], keys: list[str], other_keys: list[str], first_word: bool):
    """Value next to a label: rest of the same line, else the next item on the same row, else the line below.
    Returns (value, confidence, box) or None."""
    for exact in (True, False):
        for i, l in enumerate(lines):
            for key in keys:
                pos = _find(l["text"], key, fuzzy=not exact)
                if not pos:
                    continue
                value, src = l["text"][pos[1]:].lstrip(_SEP), l
                if not value.strip():
                    same_row = [m for m in lines[i + 1:] if m.get("row") == l.get("row")]
                    below = [m for m in lines[i + 1:] if m.get("row", 0) > l.get("row", 0)]
                    nxt = (same_row or below or [None])[0]
                    if nxt is None:
                        continue
                    value, src = nxt["text"].lstrip(_SEP), nxt
                for ok in other_keys:            # stop where the next label on the line begins
                    q = _find(value, ok, fuzzy=False)
                    if q and q[0] > 0:
                        value = value[:q[0]]
                value = value.strip().rstrip(_SEP).strip()
                if first_word:
                    value = value.split()[0] if value.split() else ""
                if value:
                    return value, src["confidence"], src["box"]
    return None


# --------------------------------------------------------------------------- worker processes
_READER: Reader | None = None
_LOADER: PageLoader | None = None


def _below_normal_priority() -> None:
    """Workers yield to whatever the person is doing, so the PC stays usable during big jobs."""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
        else:
            os.nice(5)
    except Exception:
        pass


def worker_init(photo: bool, model: str = "print", hand_url: str = "", auto_below: float = REVIEW_BELOW) -> None:
    global _READER, _LOADER
    import signal
    signal.signal(signal.SIGINT, signal.SIG_IGN)   # Ctrl+C is handled by the main process, which stops cleanly
    _below_normal_priority()
    _READER = Reader(photo=photo, threads=1, model=model, hand_url=hand_url, auto_below=auto_below)
    _LOADER = PageLoader()


def worker_task(task: tuple) -> dict:
    """task = (doc_index, path, page_index, areas or None, want_lines)."""
    doc_i, path, page_i, areas, want_lines = task
    try:
        img = _LOADER.load(Path(path), page_i)
        res = _READER.read_areas(img, areas) if areas else _READER.read_full(img, want_lines)
    except Exception as e:  # one bad page never stops the job
        res = {"error": f"{type(e).__name__}: {e}"[:500]}
    res["doc"], res["page"] = doc_i, page_i
    return res


def ram_gb() -> tuple[float, float]:
    """(total, available) RAM in GB; (8, 4) if unknown."""
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 2**30, m.ullAvailPhys / 2**30
    except Exception:
        pass
    return 8.0, 4.0


def physical_cores() -> int:
    """Real cores (hyper-threads add almost nothing for OCR; measured on an i7-12700: 8 and 13 workers tie)."""
    logical = os.cpu_count() or 2
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            k = ctypes.windll.kernel32
            n = wintypes.DWORD(0)
            k.GetLogicalProcessorInformationEx(0, None, ctypes.byref(n))   # 0 = RelationProcessorCore
            buf = (ctypes.c_byte * n.value)()
            if k.GetLogicalProcessorInformationEx(0, buf, ctypes.byref(n)):
                raw, count, off = bytes(buf), 0, 0
                while off < n.value:
                    size = int.from_bytes(raw[off + 4:off + 8], "little")
                    if size <= 0:
                        break
                    count += 1
                    off += size
                if 0 < count <= logical:
                    return count
        except Exception:
            pass
    return max(1, logical // 2) if logical >= 4 else logical


def worker_count(speed: str = "fast", photo: bool = False) -> int:
    logical = os.cpu_count() or 2
    phys = physical_cores()
    want = max(1, min(logical - 1, phys)) if speed == "fast" else max(1, phys // 2)
    per_worker = 0.9 if photo else 0.55   # GB, with headroom over the model's ~450 MB
    _, avail = ram_gb()
    by_ram = max(1, int((avail - 1.0) / per_worker))
    return max(1, min(want, by_ram, 16))
