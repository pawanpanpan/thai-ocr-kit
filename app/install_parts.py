"""Assemble Thai OCR from the email parts (ThaiOCR-<version>-partNN.zip).

Part 1 holds Python and this script. The person saves every part attachment into one folder (Downloads is fine),
extracts part 1 and double-clicks "Install.bat". This finds the other parts, extracts them into this ThaiOCR
folder, rejoins files that were cut in pieces to fit the email limit, checks them, and starts the program.
Only the Python standard library is used: nothing else is installed yet when this runs.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # ...\ThaiOCR
MANIFEST = ROOT / "parts_manifest.json"
MARKER = ROOT / ".installed"            # written only after every part was extracted and checked


def say(th: str, en: str = ""):
    print("  " + th)
    if en:
        print("  " + en)


def pause_exit(code: int):
    print()
    try:
        input("  กด Enter เพื่อปิด / Press Enter to close ")
    except EOFError:
        pass
    sys.exit(code)


def search_dirs() -> list[Path]:
    home = Path(os.path.expanduser("~"))
    dirs = [ROOT.parent.parent, ROOT.parent, ROOT, home / "Downloads", home / "Desktop", home / "Documents",
            home / "OneDrive" / "Desktop", home / "OneDrive" / "Documents"]
    out, seen = [], set()
    for d in dirs:
        try:
            r = d.resolve()
        except Exception:
            continue
        if r.is_dir() and r not in seen:
            seen.add(r)
            out.append(r)
    return out


def find_parts(m: dict, kind: str = "") -> dict[int, Path]:
    """kind "" = core parts, "handwriting-" = optional handwriting parts. Matches 'name (1).zip' copies too."""
    pat = re.compile(rf"^ThaiOCR-{re.escape(m['version'])}-{kind}part(\d+)(?: \(\d+\))?\.zip$", re.IGNORECASE)
    found: dict[int, Path] = {}
    for d in search_dirs():
        for f in d.iterdir():
            mm = pat.match(f.name)
            if mm and f.is_file():
                n = int(mm.group(1))
                if n not in found and zipfile.is_zipfile(f):
                    found[n] = f
    return found


def lp(p) -> str:
    """Windows long-path form, so files deeper than 260 characters (long user/OneDrive paths) still work."""
    s = os.path.abspath(str(p))
    if os.name == "nt" and not s.startswith(LONG):
        s = LONG + "UNC\\" + s[2:] if s.startswith("\\\\") else LONG + s
    return s


LONG = "\\\\?\\"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(lp(p), "rb") as fh:
        for chunk in iter(lambda: fh.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("=" * 70)
    say("Thai OCR - ติดตั้งจากไฟล์แนบอีเมล", "Thai OCR - install from the email parts")
    print("=" * 70)
    if not MANIFEST.exists():
        say("ไม่พบไฟล์ parts_manifest.json — กรุณาแตกไฟล์ part01 ใหม่อีกครั้ง",
            "parts_manifest.json is missing — extract part01 again")
        pause_exit(1)
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if MARKER.exists():
        say("ติดตั้งเรียบร้อยแล้ว กำลังเปิดโปรแกรม...", "Already installed, starting the program...")
        start()
        return
    total = m["parts"]
    found = find_parts(m)
    missing = [n for n in range(2, total + 1) if n not in found]
    print()
    say(f"พบ {total - 1 - len(missing)} จาก {total - 1} ส่วน (part02–part{total:02d})",
        f"Found {total - 1 - len(missing)} of {total - 1} parts (part02–part{total:02d})")
    if missing:
        names = ", ".join(f"ThaiOCR-{m['version']}-part{n:02d}.zip" for n in missing)
        print()
        say("ยังขาดไฟล์: " + names, "Missing: " + names)
        say("บันทึกไฟล์แนบทุกไฟล์ไว้ในโฟลเดอร์เดียวกับ part01 (เช่น Downloads) แล้วดับเบิลคลิก Install.bat อีกครั้ง",
            "Save every attachment in the same folder as part01 (e.g. Downloads), then double-click Install.bat again.")
        pause_exit(2)

    # optional handwriting parts: all or nothing
    groups = {"core"}
    hand_total = m.get("hand_parts", 0)
    hand = find_parts(m, "handwriting-") if hand_total else {}
    to_extract = [(f"part{n:02d}", found[n]) for n in range(2, total + 1)]
    if hand_total and len(hand) == hand_total:
        groups.add("handwriting")
        to_extract += [(f"handwriting-part{n:02d}", hand[n]) for n in sorted(hand)]
        say(f"พบไฟล์เสริมโมเดลลายมือครบ {hand_total} ไฟล์ จะติดตั้งด้วย",
            f"Found all {hand_total} handwriting add-on part(s): installing them too")
    elif hand:
        miss = [f"handwriting-part{n:02d}" for n in range(1, hand_total + 1) if n not in hand]
        say("ไฟล์เสริมโมเดลลายมือไม่ครบ (" + ", ".join(miss) + ") — ข้ามไปก่อน ติดตั้งส่วนหลักต่อ",
            "Handwriting add-on incomplete (" + ", ".join(miss) + ") — skipping it, installing the rest")

    # extract every part into this ThaiOCR folder (the zips hold paths under ThaiOCR/)
    for label, p in to_extract:
        say(f"กำลังแตกไฟล์ / Extracting {label} ...")
        with zipfile.ZipFile(p) as z:
            for info in z.infolist():
                name = info.filename.replace("\\", "/")
                if not name.startswith("ThaiOCR/") or ".." in name.split("/"):
                    continue
                dest = ROOT / name[len("ThaiOCR/"):]
                if info.is_dir():
                    os.makedirs(lp(dest), exist_ok=True)
                    continue
                os.makedirs(lp(dest.parent), exist_ok=True)
                with z.open(info) as src, open(lp(dest), "wb") as out:
                    while True:
                        b = src.read(1 << 20)
                        if not b:
                            break
                        out.write(b)

    # rejoin files that were cut to fit the email size limit, and check them
    for f in m["split"]:
        if f.get("group", "core") not in groups:
            continue
        target = ROOT / f["path"]
        chunks = [ROOT / f"{f['path']}.chunk{i:02d}" for i in range(1, f["chunks"] + 1)]
        if not all(os.path.exists(lp(c)) for c in chunks):
            if os.path.exists(lp(target)) and sha256(target) == f["sha256"]:
                continue
            say(f"ไฟล์ไม่ครบ: {f['path']} — แตกไฟล์ทุกส่วนใหม่อีกครั้ง", f"Incomplete file: {f['path']}")
            pause_exit(3)
        with open(lp(target), "wb") as out:
            for c in chunks:
                with open(lp(c), "rb") as fh:
                    out.write(fh.read())
        if sha256(target) != f["sha256"]:
            os.remove(lp(target))
            say(f"ไฟล์เสีย: {f['path']} — ไฟล์แนบอาจเสียระหว่างส่ง ขอไฟล์ส่วนนั้นใหม่",
                f"Damaged file: {f['path']} — an attachment may be corrupted, ask for it again")
            pause_exit(4)
        for c in chunks:
            os.remove(lp(c))
    for rel, digest in m.get("check", {}).items():
        if rel.startswith("addons/") and "handwriting" not in groups:
            continue
        p = ROOT / rel
        if not os.path.exists(lp(p)) or sha256(p) != digest:
            say(f"ไฟล์ไม่ถูกต้อง: {rel}", f"Wrong or missing file: {rel}")
            pause_exit(5)

    MARKER.write_text(m["version"], encoding="utf-8")
    print()
    say("✓ ติดตั้งเสร็จแล้ว! ครั้งต่อไปให้เปิดโปรแกรมด้วย 'Start OCR.bat' ในโฟลเดอร์นี้",
        "✓ Installed! Next time, open the program with 'Start OCR.bat' in this folder:")
    say(str(ROOT))
    say("(ลบไฟล์ part ที่ดาวน์โหลดมาได้แล้ว / you can delete the downloaded part files now)")
    print()
    start()


def start():
    bat = ROOT / "Start OCR.bat"
    try:
        os.startfile(str(ROOT))                 # show where the program now lives
    except Exception:
        pass
    subprocess.Popen(["cmd", "/c", "start", "", str(bat)], cwd=str(ROOT))


if __name__ == "__main__":
    main()
