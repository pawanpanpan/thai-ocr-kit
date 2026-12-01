"""Which pages need a person to check them, given the person's own threshold.

Flags are worked out when results are written, never stored with the OCR results, so changing the
threshold and starting the same job again rewrites every result in seconds without reading pages again.
"""
from __future__ import annotations

import re

DEFAULT = {
    "threshold": 0.85,      # pages/fields under this confidence are flagged
    "basis": "page",        # "page" = page average; "line" = any single line under the threshold (stricter)
    "empty": True,          # flag pages / fields where no text was found
    "rename": True,         # add the suffix to the .txt name of documents with a flagged page
    "suffix": "_ควรตรวจ",
    "mark": True,           # put ⚠ on flagged pages inside the .txt
    "copy": False,          # copy the original files of flagged documents to a "to check" folder
}
CHECK_DIR = "ควรตรวจ (to check)"


def settings(s: dict) -> dict:
    f = {**DEFAULT, **(s.get("flag") or {})}
    f["threshold"] = min(0.99, max(0.30, float(f["threshold"])))
    f["suffix"] = clean_suffix(f.get("suffix") or "")
    if not f["suffix"]:
        f["rename"] = False
    return f


def clean_suffix(s: str) -> str:
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", s).rstrip(" .")[:30]


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def page_reason(p: dict, f: dict, field_names: list[str] | None = None) -> str | None:
    """None if the page is fine, else a short bilingual reason."""
    th = f["threshold"]
    if "error" in p:
        return "อ่านไม่ได้ / Could not read: " + p["error"]
    if field_names is not None:
        bad = low_fields(p, f, field_names)
        if not bad:
            return None
        parts = []
        for n in field_names:
            if n in bad:
                c = (p.get("fconf") or {}).get(n)
                v = (p.get("fields") or {}).get(n, "")
                parts.append(f"{n}: " + ("ไม่พบ / not found" if not v else pct(c) if c is not None else "?"))
        return f"ต่ำกว่าเกณฑ์ {pct(th)} / below threshold — " + "; ".join(parts)
    if p.get("conf") is None:
        return "ไม่พบข้อความ (หน้าว่าง ลายมือ หรือรูปภาพ) / No text found" if f["empty"] else None
    if f["basis"] == "line" and p.get("lc"):
        low = [c for c in p["lc"] if c < th]
        if low:
            return f"{len(low)} บรรทัดต่ำกว่าเกณฑ์ {pct(th)} (ต่ำสุด {pct(min(low))}) / {len(low)} lines below threshold"
        return None
    if p["conf"] < th:
        return f"ความมั่นใจ {pct(p['conf'])} ต่ำกว่าเกณฑ์ {pct(th)} / confidence below threshold"
    return None


def low_fields(p: dict, f: dict, field_names: list[str]) -> set[str]:
    """Fields of an areas-mode page that are empty or under the threshold."""
    th, out = f["threshold"], set()
    fields, fconf = p.get("fields") or {}, p.get("fconf")
    for n in field_names:
        v = fields.get(n, "")
        c = fconf.get(n) if fconf is not None else p.get("conf")
        if not v:
            if f["empty"]:
                out.add(n)
        elif c is not None and c < th:
            out.add(n)
    return out
