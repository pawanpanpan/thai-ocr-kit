"""Drag folders or files onto "OCR a folder (drag here).bat".

Reads every page with the standard settings (full page, all pages, Excel + .txt) and opens the results folder.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def bar(done: int, total: int, width: int = 34) -> str:
    f = int(width * done / total) if total else 0
    return "█" * f + "░" * (width - f)


def dur(sec) -> str:
    if sec is None:
        return "-"
    m = int(sec // 60)
    return f"{m // 60} ชม. {m % 60} นาที" if m >= 60 else (f"{m} นาที" if m else "<1 นาที")


def run(settings: dict) -> None:
    import jobs
    settings.update({"mode": "full", "pages": "all", "photo": False, "speed": "fast",
                     "outputs": {"xlsx": True, "txt": True, "csv": False, "json": False}})
    job = jobs.Job(settings).start()
    print(f"  ผลลัพธ์จะอยู่ที่ / Results go to:\n  {job.outdir}\n")
    try:
        while job.thread.is_alive():
            s = job.status()
            if s["state"] == "scanning":
                line = f"  กำลังสำรวจไฟล์ / Scanning files... {s['message']}"
            elif s["state"] == "writing":
                line = "  กำลังสร้างไฟล์ Excel / Writing Excel..."
            else:
                line = (f"  {bar(s['pages_done'], s['pages_total'])} {s['pages_done']:,}/{s['pages_total']:,} หน้า"
                        f"  เหลือ ~{dur(s['eta'])}  ({s['rate']:.0f} หน้า/นาที)")
            print("\r" + line.ljust(100), end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n  กำลังหยุด... ผลที่อ่านแล้วจะถูกเก็บไว้ / Stopping, results so far are kept...")
        job.stop()
        job.thread.join()
    s = job.status()
    print("\r" + " " * 100)
    if s["state"] == "failed":
        print(f"  เกิดข้อผิดพลาด / Error: {s['message']}")
        return
    print(f"  {'เสร็จแล้ว / Done' if s['state'] == 'done' else 'หยุดแล้ว / Stopped'}:"
          f" {s['pages_done']:,}/{s['pages_total']:,} หน้า ใช้เวลา {dur(s['elapsed'])}")
    if s["review"]:
        print(f"  ⚠ {s['review']:,} หน้าควรตรวจทาน (ดูแผ่นงาน 'ควรตรวจ' ใน Excel) / pages to check")
    if s["bad_files"]:
        print(f"  ⚠ {len(s['bad_files']):,} ไฟล์เปิดไม่ได้ (รายชื่ออยู่ใน Excel) / files could not be opened")
    if s["error_count"]:
        print(f"  ⚠ {s['error_count']:,} หน้ามีปัญหา / pages had errors")
    if not os.environ.get("THAIOCR_NO_OPEN"):
        try:
            os.startfile(str(job.outdir))
        except Exception:
            pass


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = [a.strip().strip('"') for a in sys.argv[1:] if a.strip()]
    print("=" * 70)
    print("  Thai OCR - แปลงทั้งโฟลเดอร์ / Convert a whole folder")
    print("  กด Ctrl+C เพื่อหยุด (ผลที่อ่านแล้วไม่หาย) / Press Ctrl+C to stop (results are kept)")
    print("=" * 70)
    if not args:
        print("\n  วิธีใช้: ลากโฟลเดอร์เอกสารมาวางบนไฟล์ 'OCR a folder (drag here).bat'")
        print("  How to use: drag a folder of documents onto 'OCR a folder (drag here).bat'")
        print("  หรือเปิด 'Start OCR.bat' เพื่อใช้หน้าจอแบบเต็ม / or open 'Start OCR.bat' for all the options\n")
        input("  กด Enter เพื่อปิด / Press Enter to close ")
        return
    folders = [a for a in args if Path(a).is_dir()]
    files = [a for a in args if Path(a).is_file()]
    for f in folders:
        print(f"\n▶ {f}")
        run({"folder": f, "subfolders": True})
    if files:
        print(f"\n▶ {len(files)} ไฟล์ / files")
        run({"files": files})
    print()
    input("  เสร็จแล้ว กด Enter เพื่อปิดหน้าต่างนี้ / Finished, press Enter to close ")


if __name__ == "__main__":
    main()
