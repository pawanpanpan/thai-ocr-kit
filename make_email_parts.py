"""Split the built package into email-sized zip parts (each a normal zip of at most CAP bytes).

Core parts:        ThaiOCR-<v>-partNN.zip              (required; part 1 = Python + app + Install.bat + manifest)
Handwriting parts: ThaiOCR-<v>-handwriting-partNN.zip  (optional: llama.cpp server DLLs for the handwriting model)
Files that compress to more than a part (OpenCV's cv2.pyd, the phone-photo model) are cut into byte chunks that
the installer rejoins and checks (SHA256). Called by `build.py --email`; can also run on its own:
    py -3.12 make_email_parts.py <package folder> [<addon folder>] <out folder> <version>
"""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import sys
import tempfile
import zlib
import zipfile
from pathlib import Path

# 25 MB email limits count the attachment after base64 encoding: +33 %, plus ~2.6 % for line breaks, plus headers.
# 17.5 million bytes arrive as about 24 MB, a safe margin under 25 MB however the limit is counted.
CAP = 17_500_000

INSTALL_BAT = (
    "@echo off\r\nchcp 65001 >nul\r\ntitle Thai OCR - Install\r\ncd /d \"%~dp0\"\r\n"
    "set PYTHONIOENCODING=utf-8\r\nset PYTHONUTF8=1\r\n"
    "\"%~dp0python\\python.exe\" \"%~dp0app\\install_parts.py\"\r\n"
)


def _in_part1(rel: str) -> bool:
    if rel.startswith("python/"):
        return not rel.startswith(("python/Lib/site-packages/", "python/Lib/tkinter/", "python/tcl/"))
    # app code, guide, readme; the Start launchers come in a later part so nobody starts it before installing
    return rel.startswith("app/") or ("/" not in rel and not rel.lower().endswith(".bat"))


def _group(rel: str) -> str:
    return "handwriting" if rel.startswith("addons/") else "core"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(4 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _csize(p: Path) -> int:
    return len(zlib.compress(p.read_bytes(), 9)) + 120 + 2 * len(p.name)


def make(stage: Path, extra: Path | None, out_dir: Path, version: str, cap: int = CAP) -> list[Path]:
    files: dict[str, Path] = {}
    for root in [stage] + ([extra] if extra else []):
        for f in sorted(root.rglob("*")):
            if f.is_file():
                files[f.relative_to(root).as_posix()] = f
    check = {rel: _sha(p) for rel, p in files.items()}
    sizes = {rel: _csize(p) for rel, p in files.items()}
    tmp = Path(tempfile.mkdtemp(prefix="thaiocr_parts_"))
    try:
        for attempt in range(8):
            budget = cap * (0.985 - 0.03 * attempt)
            plan = _pack(files, sizes, tmp, budget)
            written = _write(plan, check, out_dir, version)
            if all(p.stat().st_size <= cap for p in written):
                return written
            print(f"[email] a part came out over {cap / 2**20:.0f} MB, packing tighter")
        raise SystemExit("could not fit the parts under the size limit")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _pack(files: dict[str, Path], sizes: dict[str, int], tmp: Path, budget: float) -> dict:
    part1 = [(rel, p) for rel, p in files.items() if _in_part1(rel)]
    pools: dict[str, list] = {"core": [], "handwriting": []}
    split = []
    for rel, p in files.items():
        if _in_part1(rel):
            continue
        g, c = _group(rel), sizes[rel]
        if c <= budget * 0.97:
            pools[g].append((c, rel, p))
            continue
        k = math.ceil(c / (budget * 0.9))
        raw = p.read_bytes()
        step = math.ceil(len(raw) / k)
        for i in range(k):
            chunk = tmp / f"{rel.replace('/', '__')}.chunk{i + 1:02d}"
            chunk.write_bytes(raw[i * step:(i + 1) * step])
            pools[g].append((_csize(chunk), f"{rel}.chunk{i + 1:02d}", chunk))
        split.append({"path": rel, "chunks": k, "sha256": hashlib.sha256(raw).hexdigest(), "group": g})
    first_load = sum(sizes[rel] for rel, _ in part1)
    bins = {"core": [part1], "handwriting": []}
    loads = {"core": [first_load], "handwriting": []}
    for g in ("core", "handwriting"):
        for c, rel, p in sorted(pools[g], key=lambda t: -t[0]):          # first-fit decreasing
            for i, load in enumerate(loads[g]):
                if load + c <= budget:
                    bins[g][i].append((rel, p))
                    loads[g][i] += c
                    break
            else:
                bins[g].append([(rel, p)])
                loads[g].append(c)
    return {"bins": bins, "split": split}


def _write(plan: dict, check: dict, out_dir: Path, version: str) -> list[Path]:
    bins, split = plan["bins"], plan["split"]
    n_core, n_hand = len(bins["core"]), len(bins["handwriting"])
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    manifest = {"version": version, "parts": n_core, "hand_parts": n_hand, "split": split,
                "check": {rel: d for rel, d in check.items() if not _in_part1(rel)}}
    written = []
    jobs = [(f"ThaiOCR-{version}-part{i:02d}.zip", e) for i, e in enumerate(bins["core"], 1)]
    jobs += [(f"ThaiOCR-{version}-handwriting-part{i:02d}.zip", e) for i, e in enumerate(bins["handwriting"], 1)]
    for k, (name, entries) in enumerate(jobs):
        out = out_dir / name
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for rel, src in entries:
                z.write(src, f"ThaiOCR/{rel}")
            if k == 0:
                z.writestr("ThaiOCR/Install.bat", INSTALL_BAT)
                z.writestr("ThaiOCR/parts_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        written.append(out)
    (out_dir / "อ่านก่อน - how to send.txt").write_text(_instructions(version, n_core, n_hand), encoding="utf-8-sig")
    for p in written:
        print(f"[email] {p.name}  {p.stat().st_size / 2**20:.1f} MB")
    return written


def _instructions(version: str, n: int, h: int) -> str:
    hand = (f"ThaiOCR-{version}-handwriting-part01..{h:02d}.zip" if h else "")
    return f"""ส่ง Thai OCR ทางอีเมล / Sending Thai OCR by email
=====================================================

ไฟล์หลัก {n} ไฟล์ (ThaiOCR-{version}-part01 ถึง part{n:02d}) — จำเป็น แต่ละไฟล์ไม่เกิน 17.5 MB
ไฟล์เสริมโมเดลลายมือ {h} ไฟล์ ({hand}) — ส่งเฉพาะคนที่ต้องอ่านลายมือ
แนบได้อีเมลละ 1 ไฟล์ (บางระบบรับได้มากกว่า ลองส่งหาตัวเองก่อน)

{n} core files (part01 to part{n:02d}) are required, each at most 17.5 MB.
{h} handwriting add-on file(s) are optional: send them only to people who need handwriting.
Attach one per email (some mail systems accept more; send a test to yourself first).

ข้อความอีเมลที่แนะนำ (คัดลอกได้เลย) / Suggested email text:
-----------------------------------------------------------
เรื่อง: Thai OCR {version} (ส่วนที่ X จาก {n})

โปรแกรมอ่านข้อความจากเอกสารภาษาไทย ส่งมาทั้งหมด {n} อีเมล
1. บันทึกไฟล์แนบจากทุกอีเมล ไว้ในโฟลเดอร์เดียวกัน เช่น Downloads
2. คลิกขวาที่ ThaiOCR-{version}-part01.zip → Extract All
3. เปิดโฟลเดอร์ ThaiOCR ที่ได้ แล้วดับเบิลคลิก Install.bat
   โปรแกรมจะรวมไฟล์ทุกส่วน ตรวจความถูกต้อง แล้วเปิดโปรแกรมให้เอง
4. ครั้งต่อไปให้เปิดด้วย Start OCR.bat ในโฟลเดอร์ ThaiOCR
โปรแกรมทำงานในเครื่องเท่านั้น ไม่ส่งเอกสารออกไปไหน
-----------------------------------------------------------

โมเดลลายมือ (ไม่บังคับ): นอกจากไฟล์ handwriting-part ยังต้องมีไฟล์โมเดลประมาณ 1 GB ซึ่งโปรแกรมดาวน์โหลดเอง
ถ้าบริษัทบล็อกการดาวน์โหลด ให้ IT วางไฟล์โมเดลไว้ในโฟลเดอร์กลาง แล้วใส่ที่อยู่ใน addons\\handwriting\\model_source.txt
Handwriting (optional): besides the handwriting parts, the ~1 GB model is downloaded by the program; if downloads
are blocked, IT puts the model files on a shared folder and writes its address in addons\\handwriting\\model_source.txt.

หมายเหตุ / Note: ระบบความปลอดภัยอีเมลบางแห่งบล็อกไฟล์ zip ที่มีโปรแกรม (.exe/.dll/.bat) อยู่ข้างใน
ถ้าส่งไม่ผ่าน ให้ใช้ Teams (ส่งไฟล์ในแชท), แฟลชไดรฟ์ หรือโฟลเดอร์กลางของบริษัทแทน
Some mail filters block zips that contain programs (.exe/.dll/.bat). If the parts are blocked, use a Teams chat,
a USB drive or a company shared folder instead.
"""


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 3:
        make(Path(a[0]), None, Path(a[1]), a[2])
    else:
        make(Path(a[0]), Path(a[1]), Path(a[2]), a[3])
