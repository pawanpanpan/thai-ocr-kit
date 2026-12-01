"""Excel / CSV results for a batch job (bilingual headers: Thai first, English second)."""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

import flags

MAX_CELL = 32000  # Excel's hard limit is 32,767 characters per cell


def _clean(s):
    if not isinstance(s, str):
        return s
    from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
    s = ILLEGAL_CHARACTERS_RE.sub("", s)
    if len(s) > MAX_CELL:
        s = s[:MAX_CELL] + " …(ข้อความยาวเกิน ดูไฟล์ .txt / too long, see the .txt file)"
    return s


def write(job, docs: list[dict], done: dict, bad: list[dict], suffix: str = "") -> str | None:
    """done = {doc key: {page index: result}}; documents not fully read show as 'not processed yet'."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    s = job.s
    areas = s.get("areas") if s["mode"] == "areas" else None
    field_names = [a["name"] for a in areas] if areas else []
    outs = s["outputs"]
    f = flags.settings(s)
    names = field_names if areas else None
    FLAG = "⚠ ควรตรวจ"
    model = s.get("model", "print")
    MODEL_NAME = {"print": "ตัวพิมพ์ / printed", "hand": "ลายมือ / handwriting", "mixed": "ผสม / mixed"}

    # ---- rows of the main data table
    head = (["ไฟล์ / File", "หน้า / Page"] + (field_names if areas else ["ข้อความ / Text"])
            + ["ความมั่นใจ / Confidence", "ควรตรวจ / Check"] + (["ช่องที่ควรตรวจ / Fields to check"] if areas else [])
            + (["โมเดลที่อ่าน / Model used"] if model != "print" else []))
    rows, review_rows, summary = [], [], []
    low_cells: dict[int, list[int]] = {}      # data row index -> 0-based field positions under the threshold
    for d in docs:
        have = done.get(d["_key"], {})
        if not all(p in have for p in d["sel"]):
            summary.append([d["rel"], len(have), None, None,
                            "ยังไม่ได้ทำ / Not processed yet" if not have else "ทำไปบางส่วน / Partly done", None])
            continue
        pages = [have[p] for p in d["sel"]]
        confs, n_review = [], 0
        for p in pages:
            why = flags.page_reason(p, f, names)
            if why:
                n_review += 1
                review_rows.append([d["rel"], p["page"] + 1, why])
            if p.get("conf") is not None:
                confs.append(p["conf"])
            extra = []
            if areas:
                vals = [(p.get("fields") or {}).get(n, "") for n in field_names]
                low = flags.low_fields(p, f, field_names)
                if low:
                    low_cells[len(rows)] = [i for i, n in enumerate(field_names) if n in low]
                extra = [", ".join(n for n in field_names if n in low)]
            else:
                vals = [p.get("text", "")]
            if model != "print":
                extra = extra + [MODEL_NAME.get(p.get("model", "print"), p.get("model", ""))]
            rows.append([d["rel"], p["page"] + 1] + vals + [p.get("conf"), FLAG if why else ""] + extra)
        avg = round(sum(confs) / len(confs), 4) if confs else None
        status = "เสร็จ / Done" if not n_review else "เสร็จ (มีหน้าควรตรวจ) / Done, some pages to check"
        summary.append([d["rel"], len(pages), avg, n_review, status,
                        d.get("_txt_final", d["_txt"]) if (not areas and outs.get("txt")) else None])

    written = None
    if outs.get("csv"):
        p = job.outdir / f"results{suffix}.csv"
        with open(p, "w", encoding="utf-8-sig", newline="") as fh:   # BOM so Excel shows Thai correctly
            w = csv.writer(fh)
            w.writerow(head)
            w.writerows(rows)
        written = str(p)
    if not outs.get("xlsx"):
        return written

    wb = Workbook()
    hdr_font = Font(bold=True, color="FFFFFF")
    hdr_fill = PatternFill("solid", fgColor="1F5F8B")
    warn_fill = PatternFill("solid", fgColor="FFF2CC")
    cell_fill = PatternFill("solid", fgColor="F8CBAD")    # the exact field that is under the threshold
    wrap = Alignment(wrap_text=True, vertical="top")
    top = Alignment(vertical="top")

    def table(ws, header, data, widths, first_row=1, pct_cols=(), wrap_cols=(), warn_col=None):
        for c, h in enumerate(header, 1):
            cell = ws.cell(first_row, c, h)
            cell.font, cell.fill = hdr_font, hdr_fill
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for r, row in enumerate(data, first_row + 1):
            for c, v in enumerate(row, 1):
                cell = ws.cell(r, c, _clean(v))
                cell.alignment = wrap if c in wrap_cols else top
                if c in pct_cols and v is not None:
                    cell.number_format = "0.0%"
            if warn_col and row[warn_col - 1]:
                for c in range(1, len(header) + 1):
                    ws.cell(r, c).fill = warn_fill
        for c, wdt in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(c)].width = wdt
        ws.freeze_panes = ws.cell(first_row + 1, 3 if len(header) > 3 else 1)
        if data:
            ws.auto_filter.ref = f"A{first_row}:{get_column_letter(len(header))}{first_row + len(data)}"

    # ---- Summary
    ws = wb.active
    ws.title = "สรุป Summary"
    total_pages = sum(len(d["sel"]) for d in docs)
    done_pages = sum(sum(1 for p in d["sel"] if p in done.get(d["_key"], {})) for d in docs)
    info = [
        ("ผลการอ่านเอกสาร (OCR) / OCR results", None),
        ("แหล่งที่มา / Source", s.get("folder") or "; ".join(s.get("files", [])[:5])),
        ("วันที่ / Date", dt.datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("รูปแบบ / Mode", "ทั้งหน้า / Full page" if not areas else
         "เฉพาะช่องที่เลือก / Selected areas: " + ", ".join(field_names)),
        ("หน้าที่อ่าน / Pages", {"all": "ทุกหน้า / All", "first": "หน้าแรก / First", "last": "หน้าสุดท้าย / Last"}
         .get(s["pages"], s["pages"])),
        ("เอกสาร / Documents", f"{len(docs):,}"),
        ("หน้าที่อ่านแล้ว / Pages done", f"{done_pages:,} / {total_pages:,}"),
        ("โมเดล / Model", {"print": "ตัวพิมพ์ (OpenThai2.2-OCR-Text) / printed",
                           "hand": "ลายมือ (Typhoon OCR V2 0.8B) / handwriting",
                           "auto": "อัตโนมัติ: ตัวพิมพ์ก่อน หน้าที่ไม่มั่นใจอ่านซ้ำด้วยโมเดลลายมือ / automatic"}.get(model, model)),
        ("เกณฑ์ความมั่นใจ / Confidence threshold", flags.pct(f["threshold"]) + (
            " · ทุกบรรทัด / every line" if f["basis"] == "line" and not areas else
            " · ทุกช่อง / every field" if areas else " · ค่าเฉลี่ยทั้งหน้า / page average")),
        ("หน้าที่ควรตรวจ / Pages to check", f"{len(review_rows):,}"),
        ("ไฟล์ที่เปิดไม่ได้ / Files that could not be opened", f"{len(bad):,}"),
    ]
    for r, (k, v) in enumerate(info, 1):
        ws.cell(r, 1, k).font = Font(bold=True, size=14 if r == 1 else 11)
        if v is not None:
            ws.cell(r, 2, _clean(v))
    start = len(info) + 2
    table(ws, ["ไฟล์ / File", "จำนวนหน้า / Pages", "ความมั่นใจเฉลี่ย / Avg confidence",
               "หน้าที่ควรตรวจ / Pages to check", "สถานะ / Status", "ไฟล์ข้อความ / Text file"],
          summary, [55, 12, 16, 16, 34, 40], first_row=start, pct_cols=(3,))
    for r, row in enumerate(summary, start + 1):
        if row[5]:
            c = ws.cell(r, 6)
            c.hyperlink = ("text/" + row[5]).replace("\\", "/")
            c.font = Font(color="0563C1", underline="single")
        if row[3]:
            ws.cell(r, 4).fill = warn_fill

    # ---- Data
    ws = wb.create_sheet("ข้อมูล Data" if areas else "ข้อความ Text")
    if areas:
        conf_col = 3 + len(field_names)
        widths = [45, 8] + [max(18, min(45, len(n) * 2)) for n in field_names] + [14, 12, 28, 20]
        table(ws, head, rows, widths, pct_cols=(conf_col,), wrap_cols=tuple(range(3, conf_col)),
              warn_col=conf_col + 1)
        for r, cols in low_cells.items():
            for c in cols:
                ws.cell(r + 2, 3 + c).fill = cell_fill
    else:
        table(ws, head, rows, [45, 8, 100, 14, 12, 20], pct_cols=(4,), wrap_cols=(3,), warn_col=5)

    # ---- To check
    ws = wb.create_sheet("ควรตรวจ To check")
    table(ws, ["ไฟล์ / File", "หน้า / Page", "เหตุผล / Reason"], review_rows, [55, 8, 80])

    # ---- Problems
    probs = [[b["rel"], "", b["error"]] for b in bad]
    if probs:
        ws = wb.create_sheet("เปิดไม่ได้ Problems")
        table(ws, ["ไฟล์ / File", "", "ปัญหา / Problem"], probs, [55, 4, 90])

    p = job.outdir / f"results{suffix}.xlsx"
    wb.save(p)
    return str(p)
