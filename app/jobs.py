"""Batch jobs: scan a folder, OCR every page on all CPU cores, write results, resume after interruptions."""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import multiprocessing as mp
import os
import threading
import time
import traceback
from pathlib import Path

import engine
import flags

PROGRESS_DIR = "_progress"


def keep_awake(on: bool) -> None:
    """Stop Windows from sleeping while a job runs (the screen may still turn off)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if on else 0))
    except Exception:
        pass


def default_outdir(settings: dict) -> str:
    if settings.get("folder"):
        f = Path(settings["folder"])
        return str(f.parent / (f.name + engine.OUTPUT_SUFFIX))
    first = Path(settings["files"][0])
    return str(first.parent / ("OCR_results" + engine.OUTPUT_SUFFIX))


def scan(settings: dict, progress=None) -> dict:
    """Find documents and count pages. Returns {root, docs:[{path, rel, pages, size, mtime}], bad:[...]}."""
    if settings.get("folder"):
        root = Path(settings["folder"])
        if not root.is_dir():
            raise FileNotFoundError(str(root))
        paths = engine.list_documents(root, settings.get("subfolders", True))
    else:
        paths = [Path(p) for p in settings["files"] if Path(p).suffix.lower() in engine.SUPPORTED]
        root = Path(os.path.commonpath([str(p.parent) for p in paths])) if paths else Path.cwd()
    docs, bad = [], []
    for i, p in enumerate(paths):
        if progress and i % 25 == 0:
            progress(i, len(paths))
        rel = str(p.relative_to(root)) if p.is_relative_to(root) else p.name
        try:
            st = p.stat()
            n = engine.count_pages(p)
            docs.append({"path": str(p), "rel": rel, "pages": n, "size": st.st_size, "mtime": int(st.st_mtime)})
        except Exception as e:
            bad.append({"rel": rel, "error": _friendly(e)})
    return {"root": str(root), "docs": docs, "bad": bad}


def _friendly(e: Exception) -> str:
    s = f"{type(e).__name__}: {e}"
    if "password" in s.lower() or "PdfiumError" in s:
        return "Cannot open (password-protected or damaged PDF) | เปิดไม่ได้ (มีรหัสผ่านหรือไฟล์เสีย)"
    return s[:300]


def settings_key(s: dict) -> str:
    """Results are only reused when the settings that change them are the same."""
    model = s.get("model", "print")
    keep = {"v": 2, "mode": s.get("mode"), "pages": s.get("pages"), "photo": bool(s.get("photo")),
            "areas": s.get("areas") if s.get("mode") == "areas" else None,
            "json": bool(s.get("outputs", {}).get("json"))}
    if model != "print":                 # older progress (printed model) keeps its key
        keep["model"] = model
        if model == "auto":              # which pages get the second reading depends on the threshold
            keep["auto_below"] = flags.settings(s)["threshold"]
    return hashlib.sha1(json.dumps(keep, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


# Handwriting model, measured on an i7-12700 (12 cores) with 2 pages in parallel: 14-17 s per page.
# Pages run 2 at a time because 4 at once was slower (31 s/page: they fight over the image-reading step).
HAND_SECONDS_12 = 15.0
AUTO_SHARE = 0.15       # share of pages the automatic mode is expected to send to the handwriting model


def hand_seconds(threads: int) -> float:
    return HAND_SECONDS_12 * max(1.0, 12 / max(1, threads))


def model_plan(model: str, speed: str = "fast", photo: bool = False) -> dict:
    """Worker processes, llama-server threads and parallel slots for a model choice."""
    phys = engine.physical_cores()
    if model == "hand":
        return {"workers": 2, "threads": phys if speed == "fast" else max(1, phys // 2), "slots": 2}
    if model == "auto":
        half = max(1, phys // 2)
        return {"workers": half if speed == "fast" else max(1, half // 2), "threads": max(1, half), "slots": 2}
    return {"workers": engine.worker_count(speed, photo), "threads": 0, "slots": 0}


def estimate_seconds(pages: int, workers: int, photo: bool = False, model: str = "print", threads: int = 0) -> float:
    """Rough time for a job. Workers share memory bandwidth and turbo headroom, so speed grows slower than
    the worker count (measured on an i7-12700: 1 worker 58, 4 -> 142, 8 -> 164, 12-13 -> 170-256 pages/min)."""
    per_page = 1.1 * (2.2 if photo else 1.0)
    fast = pages * per_page / max(1, workers) ** 0.6
    hs = hand_seconds(threads or engine.physical_cores())
    if model == "hand":
        return pages * hs + 30
    if model == "auto":
        return fast + pages * AUTO_SHARE * hs + 30
    return fast + 10


class Job:
    """One batch run. Thread-safe status via .status(); control via pause()/resume()/stop()."""

    def __init__(self, settings: dict):
        self.s = settings
        self.s.setdefault("mode", "full")
        self.s.setdefault("pages", "all")
        self.s.setdefault("outputs", {"xlsx": True, "txt": True, "csv": False, "json": False})
        self.s.setdefault("speed", "fast")
        self.outdir = Path(self.s.get("outdir") or default_outdir(self.s))
        self.lock = threading.Lock()
        self._pause = threading.Event()
        self._stop = threading.Event()
        self.st = {"state": "starting", "message": "", "outdir": str(self.outdir), "docs_total": 0,
                   "docs_done": 0, "pages_total": 0, "pages_done": 0, "pages_skipped": 0, "errors": [],
                   "review": 0, "current": "", "rate": 0.0, "eta": None, "started": time.time(),
                   "elapsed": 0.0, "workers": 0, "resumed_docs": 0, "excel": None, "bad_files": [],
                   "review_docs": 0, "threshold": flags.settings(self.s)["threshold"], "check_dir": None}
        self.thread = threading.Thread(target=self._run, daemon=True)

    # ---------------------------------------------------------------- control
    def start(self):
        self.thread.start()
        return self

    def pause(self):
        self._pause.set()
        self._set(state="pausing")

    def resume(self):
        self._pause.clear()
        self._set(state="running")

    def stop(self):
        self._stop.set()
        self._pause.clear()
        self._set(state="stopping")

    def status(self) -> dict:
        with self.lock:
            d = dict(self.st)
            d["errors"] = list(self.st["errors"][-50:])
            d["error_count"] = len(self.st["errors"])
            d["elapsed"] = (time.time() - d["started"]) if d["state"] not in ("done", "stopped", "failed") else d["elapsed"]
            return d

    def _set(self, **kw):
        with self.lock:
            self.st.update(kw)

    # ---------------------------------------------------------------- run
    def _run(self):
        keep_awake(True)
        try:
            self._run_inner()
        except Exception as e:
            traceback.print_exc()
            self._set(state="failed", message=f"{type(e).__name__}: {e}")
        finally:
            keep_awake(False)

    def _run_inner(self):
        s = self.s
        self._set(state="scanning", message="")
        sc = scan(s, progress=lambda i, n: self._set(message=f"{i}/{n}"))
        root = Path(sc["root"])
        docs = sc["docs"]
        for d in docs:
            d["sel"] = engine.parse_pages(s["pages"], d["pages"])
        docs = [d for d in docs if d["sel"]]
        self._set(bad_files=sc["bad"], docs_total=len(docs), pages_total=sum(len(d["sel"]) for d in docs))

        self.outdir.mkdir(parents=True, exist_ok=True)
        prog = self.outdir / PROGRESS_DIR / settings_key(s)
        prog.mkdir(parents=True, exist_ok=True)
        (self.outdir / PROGRESS_DIR / "README.txt").write_text(
            "Progress files so an interrupted job can continue. Safe to delete when the job is finished.\n"
            "ไฟล์บันทึกความคืบหน้า ใช้สำหรับทำงานต่อเมื่อถูกขัดจังหวะ ลบได้เมื่องานเสร็จแล้ว\n", encoding="utf-8")
        (prog / "settings.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
        done_file = prog / "pages.jsonl"
        done = self._load_done(done_file)            # doc key -> {page index: result}

        txt_names = self._text_names(docs)
        for i, d in enumerate(docs):
            d["_txt"] = txt_names[i]
            d["_key"] = self._doc_key(d)
        todo: list[tuple[int, int]] = []
        resumed_docs, skipped = 0, 0
        for i, d in enumerate(docs):
            have = done.get(d["_key"], {})
            left = [p for p in d["sel"] if p not in have]
            skipped += len(d["sel"]) - len(left)
            if not left:
                resumed_docs += 1
            todo.extend((i, p) for p in left)
        self._set(resumed_docs=resumed_docs, pages_skipped=skipped, pages_done=skipped, docs_done=resumed_docs)
        outs = s["outputs"]
        areas = s.get("areas") if s["mode"] == "areas" else None
        want_lines = bool(outs.get("json")) and not areas

        if todo:
            model = s.get("model", "print")
            plan = model_plan(model, s.get("speed", "fast"), bool(s.get("photo")))
            workers = min(plan["workers"], len(todo))
            hand_url = ""
            if model != "print":
                import typhoon
                self._set(state="loading", message="")
                hand_url = typhoon.SERVER.ensure(plan["threads"], plan["slots"])
            self._set(state="running", workers=workers, message="")
            self._process(docs, todo, workers, areas, want_lines, done_file, done, model, hand_url)

        stopped = self._stop.is_set()
        self._set(state="writing", message="", current="")
        # Rewrite every finished document's files with the current flag settings (cheap: no OCR involved),
        # so a new threshold or suffix applies to the whole job, including pages read in earlier runs.
        f, names = flags.settings(s), self._field_names()
        review = review_docs = 0
        flagged_docs = []
        for d in docs:
            have = done.get(d["_key"], {})
            if all(p in have for p in d["sel"]):
                self._write_doc_files(d, [have[p] for p in d["sel"]], final=True)
                n = sum(1 for p in d["sel"] if flags.page_reason(have[p], f, names))
                review += n
                if n:
                    review_docs += 1
                    flagged_docs.append(d)
        check_dir = self._copy_flagged(flagged_docs, root) if f["copy"] else None
        excel = self._write_tables(docs, done, sc["bad"]) if (outs.get("xlsx") or outs.get("csv")) else None
        self._set(state="stopped" if stopped else "done", excel=excel, review=review, review_docs=review_docs,
                  threshold=f["threshold"], check_dir=check_dir, elapsed=time.time() - self.st["started"], current="")

    def _process(self, docs, todo, workers, areas, want_lines, done_file, done, model="print", hand_url=""):
        # One thread per worker process: the job already uses every core through processes, and
        # math libraries that each start a thread per core would fight over the CPU.
        for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            os.environ[var] = "1"
        ctx = mp.get_context("spawn")
        pool = cf.ProcessPoolExecutor(workers, mp_context=ctx, initializer=engine.worker_init,
                                      initargs=(bool(self.s.get("photo")), model, hand_url,
                                                flags.settings(self.s)["threshold"]))
        tasks = iter([(i, docs[i]["path"], p, areas, want_lines) for i, p in todo])
        pending: dict = {}
        window = workers * 2
        t_first = None
        done_this_run = 0
        exhausted = False
        try:
            with open(done_file, "a", encoding="utf-8") as df:
                while True:
                    if self._stop.is_set():
                        break
                    if not self._pause.is_set():
                        while not exhausted and len(pending) < window:
                            t = next(tasks, None)
                            if t is None:
                                exhausted = True
                                break
                            pending[pool.submit(engine.worker_task, t)] = t
                    elif not pending:
                        self._set(state="paused")
                        time.sleep(0.3)
                        continue
                    if not pending:
                        if exhausted:
                            break
                        continue
                    finished, _ = cf.wait(list(pending), timeout=0.5, return_when=cf.FIRST_COMPLETED)
                    for f in finished:
                        t = pending.pop(f)
                        try:
                            r = f.result()
                        except Exception as e:  # a worker crashed (out of memory etc.)
                            r = {"doc": t[0], "page": t[2], "error": f"{type(e).__name__}: {e}"[:300]}
                        if t_first is None:
                            t_first = time.time()
                        done_this_run += 1
                        d = docs[r.pop("doc")]
                        have = done.setdefault(d["_key"], {})
                        have[r["page"]] = r
                        # Save every page at once, so a crash or power cut loses at most the pages in flight.
                        df.write(json.dumps({"key": d["_key"], **{k: v for k, v in r.items() if k != "size"}},
                                            ensure_ascii=False) + "\n")
                        df.flush()
                        if "error" in r:
                            with self.lock:
                                self.st["errors"].append({"file": d["rel"], "page": r["page"] + 1, "error": r["error"]})
                        if all(p in have for p in d["sel"]):
                            self._write_doc_files(d, [have[p] for p in d["sel"]])
                            for p in have.values():
                                p.pop("lines", None)          # keep memory flat on 10,000-page jobs
                            with self.lock:
                                self.st["docs_done"] += 1
                        with self.lock:
                            self.st["pages_done"] += 1
                            self.st["current"] = d["rel"]
                            if self._pause.is_set() and self.st["state"] == "running":
                                self.st["state"] = "pausing"
                            el = time.time() - t_first
                            if done_this_run >= workers and el > 0:
                                self.st["rate"] = done_this_run / el * 60
                                left = self.st["pages_total"] - self.st["pages_done"]
                                self.st["eta"] = left / (done_this_run / el)
        finally:
            for f in pending:
                f.cancel()
            pool.shutdown(wait=True, cancel_futures=True)

    # ---------------------------------------------------------------- results
    @staticmethod
    def _doc_key(d: dict) -> str:
        return f'{d["rel"]}|{d["size"]}|{d["mtime"]}'

    @staticmethod
    def _load_done(path: Path) -> dict:
        done: dict[str, dict[int, dict]] = {}
        if path.exists():
            with open(path, encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                    except Exception:
                        continue   # a half-written last line after a power cut
                    key = rec.pop("key")
                    rec.pop("lines", None)
                    done.setdefault(key, {})[rec["page"]] = rec
        return done

    @staticmethod
    def _text_names(docs) -> dict[int, str]:
        """Relative .txt path per document: 'sub/report.txt', or 'sub/report.pdf.txt' if two files share a name."""
        stems: dict[str, int] = {}
        for d in docs:
            k = str(Path(d["rel"]).with_suffix("")).lower()
            stems[k] = stems.get(k, 0) + 1
        out = {}
        for i, d in enumerate(docs):
            k = str(Path(d["rel"]).with_suffix("")).lower()
            out[i] = str(Path(d["rel"]).with_suffix(".txt")) if stems[k] == 1 else d["rel"] + ".txt"
        return out

    def _field_names(self):
        return [a["name"] for a in self.s.get("areas") or []] if self.s["mode"] == "areas" else None

    def _write_doc_files(self, d, pages, final: bool = False):
        """Per-document .txt (+ .json). Documents with a flagged page get the suffix in their name."""
        outs, f = self.s["outputs"], flags.settings(self.s)
        reasons = [flags.page_reason(p, f, self._field_names()) for p in pages]
        flagged = any(reasons)
        plain = Path(d["_txt"])
        marked = plain.with_name(plain.stem + f["suffix"] + plain.suffix) if f["rename"] else plain
        name = marked if flagged else plain
        d["_txt_final"], d["_flagged"] = str(name), flagged
        if self.s["mode"] == "full" and outs.get("txt"):
            out = self.outdir / "text" / name
            out.parent.mkdir(parents=True, exist_ok=True)
            multi = len(pages) > 1
            parts = []
            for p, why in zip(pages, reasons):
                body = p.get("text", "") if "error" not in p else f"[ERROR อ่านหน้านี้ไม่ได้: {p['error']}]"
                if multi:
                    flag = f"  ⚠ ควรตรวจ / CHECK: {why}" if (why and f["mark"]) else ""
                    parts.append(f"──────── หน้า {p['page'] + 1} / Page {p['page'] + 1}{flag} ────────\n{body}")
                else:
                    parts.append(body)
            out.write_text("\n\n".join(parts) + "\n", encoding="utf-8-sig")
            other = self.outdir / "text" / (plain if flagged else marked)
            if other != out and other.exists():
                other.unlink()            # an older run named it the other way
        if outs.get("json"):
            out = self.outdir / "json" / (str(plain.with_suffix("")) + ".json")
            if not (final and out.exists()):   # written once with line boxes while the job runs
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps({"file": d["rel"], "pages": [{**p, "page": p["page"] + 1} for p in pages]},
                                          ensure_ascii=False, indent=1), encoding="utf-8")

    def _copy_flagged(self, docs, root: Path) -> str:
        """Copies of the original files that need checking, so a reviewer can open them next to the results."""
        import shutil
        dest = self.outdir / flags.CHECK_DIR
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)   # our own folder: rebuilt for the current threshold
        dest.mkdir(parents=True, exist_ok=True)
        for d in docs:
            target = dest / d["rel"]
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(d["path"], target)
            except Exception as e:
                with self.lock:
                    self.st["errors"].append({"file": d["rel"], "page": 0, "error": f"copy failed: {e}"})
        return str(dest)

    def _write_tables(self, docs, done, bad) -> str | None:
        import tables
        try:
            return tables.write(self, docs, done, bad)
        except PermissionError:
            alt = tables.write(self, docs, done, bad, suffix=dt.datetime.now().strftime("_%H%M%S"))
            self._set(message="results.xlsx was open in Excel, saved a new copy | ไฟล์ Excel เดิมเปิดอยู่ จึงบันทึกเป็นไฟล์ใหม่")
            return alt
