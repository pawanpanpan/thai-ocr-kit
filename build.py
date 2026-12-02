"""Build the portable Thai OCR package for Windows (no install needed on the users' PCs).

Run on a Windows PC with internet and Python 3.12 installed:
    py -3.12 build.py
Produces dist/ThaiOCR-<version>.zip (~170 MB): the printed-text model, plus the llama.cpp server DLLs for the
handwriting model, which the app downloads (~1 GB) the first time someone chooses it. `--full` also builds
ThaiOCR-<version>-full.zip with the model inside, for PCs that cannot download it.
Unzip anywhere and double-click "Start OCR.bat".
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY_VERSION = "3.12.10"   # must match the local Python's minor version (tkinter is copied from it)
PY_URL = f"https://www.python.org/ftp/python/{PY_VERSION}/python-{PY_VERSION}-embed-amd64.zip"
PACKAGES = [  # tested together on 2026-12-01
    "openvino==2026.4.0", "onnxruntime==1.32.0", "opencv-python-headless==5.1.0.95", "numpy==2.5.5",
    "pyclipper==1.4.0", "pillow==13.0.0", "pypdfium2==5.15.2", "openpyxl==3.1.5",
]
# OpenVINO ships GPU/NPU plugins and readers for other model formats; we only need CPU + ONNX.
OV_DROP = ["intel_gpu", "intel_npu", "tensorflow", "paddle", "pytorch", "jax", "gguf", "cache.json"]


def log(*a):
    print("[build]", *a, flush=True)


def fetch(url: str, dest: Path):
    if dest.exists():
        return
    log("download", url)
    urllib.request.urlretrieve(url, dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=str(Path(tempfile.gettempdir()) / "ThaiOCR_build"),
                    help="scratch folder (keep it outside OneDrive: thousands of small files)")
    ap.add_argument("--no-zip", action="store_true")
    ap.add_argument("--email", action="store_true", help="also split the package into <=18 MB parts in dist/email")
    ap.add_argument("--full", action="store_true", help="also build ThaiOCR-<v>-full.zip with the 1 GB model inside")
    # Cross-building from Linux/macOS: the wheels are fetched for win_amd64 anyway; only tkinter and the
    # smoke test need Windows. Point --win-python at an extracted Windows Python 3.12 install (it needs DLLs/,
    # Lib/tkinter and tcl/); the smoke test then runs under Wine if it is installed, and is skipped otherwise.
    ap.add_argument("--win-python", help="Windows Python 3.12 install to copy tkinter from (default: this Python)")
    ap.add_argument("--embed-zip", help="local python-<v>-embed-amd64.zip, instead of downloading it")
    a = ap.parse_args()
    if os.name == "nt" and not a.win_python and sys.version_info[:2] != (3, 12):
        sys.exit("Run this with Windows Python 3.12 (py -3.12 build.py)")
    if os.name != "nt" and not a.win_python:
        sys.exit("Not on Windows: pass --win-python <extracted Windows Python 3.12 folder> (see --help)")

    version = _read_version()
    work = Path(a.work)
    stage = work / "ThaiOCR"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True)
    work.mkdir(exist_ok=True)

    # 1. embeddable Python
    pyzip = Path(a.embed_zip) if a.embed_zip else work / Path(PY_URL).name
    fetch(PY_URL, pyzip)
    py = stage / "python"
    with zipfile.ZipFile(pyzip) as z:
        z.extractall(py)
    pth = next(py.glob("python3*._pth"))
    pth.write_text(f"{pth.stem}.zip\n.\nLib\nLib\\site-packages\n..\\app\nimport site\n", encoding="ascii")

    # 2. packages (binary wheels for Windows / Python 3.12, installed straight into the package)
    site = py / "Lib" / "site-packages"
    log("pip install", " ".join(PACKAGES))
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--no-warn-script-location",
                    "--target", str(site), "--platform", "win_amd64", "--python-version", "3.12",
                    "--implementation", "cp", "--only-binary=:all:", *PACKAGES], check=True)

    # 3. trim what we never load
    ovlibs = site / "openvino" / "libs"
    for f in ovlibs.iterdir():
        if f.suffix == ".lib" or any(k in f.name for k in OV_DROP):
            f.unlink()
    for d in ("include", "tools"):
        shutil.rmtree(site / "openvino" / d, ignore_errors=True)
    for f in (site / "cv2").glob("opencv_videoio_ffmpeg*.dll"):
        f.unlink()
    for f in (site / "PIL").glob("_avif*"):      # AVIF images are not a supported input; saves 4 MB zipped
        f.unlink()
    for d in list(site.rglob("__pycache__")) + list(site.rglob("tests")):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(site / "bin", ignore_errors=True)
    for d in site.glob("pypdfium2_cli"):
        shutil.rmtree(d, ignore_errors=True)

    # 4. tkinter (for the "choose folder" dialog) from this Python install
    base = Path(a.win_python) if a.win_python else Path(sys.base_prefix)
    for f in ("_tkinter.pyd", "tcl86t.dll", "tk86t.dll", "zlib1.dll"):
        if (base / "DLLs" / f).exists():
            shutil.copy2(base / "DLLs" / f, py / f)
    shutil.copytree(base / "Lib" / "tkinter", py / "Lib" / "tkinter",
                    ignore=shutil.ignore_patterns("__pycache__", "test*"))
    (py / "tcl").mkdir()
    for d in ("tcl8.6", "tk8.6", "tcl8"):
        if (base / "tcl" / d).exists():
            shutil.copytree(base / "tcl" / d, py / "tcl" / d, ignore=shutil.ignore_patterns("demos", "images"))

    # 5. app, model, templates, launchers, guide
    shutil.copytree(HERE / "app", stage / "app", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copytree(HERE / "model", stage / "model", ignore=shutil.ignore_patterns("__pycache__", "pytorch"))
    (stage / "templates").mkdir()
    for f in (HERE / "templates").glob("*.json") if (HERE / "templates").exists() else []:
        if f.name.startswith("ตัวอย่าง") or f.name.startswith("example"):
            shutil.copy2(f, stage / "templates" / f.name)
    (stage / "templates" / "README.txt").write_text(
        "Saved area templates (.json). Copy them to share a layout with colleagues.\r\n"
        "แม่แบบตำแหน่งช่องที่บันทึกไว้ (.json) คัดลอกไฟล์ไปให้เพื่อนร่วมงานใช้ได้\r\n", encoding="utf-8-sig")
    for f in (HERE / "launchers").glob("*.bat"):
        text = f.read_text(encoding="ascii").replace("\r\n", "\n").replace("\n", "\r\n")
        (stage / f.name).write_bytes(text.encode("ascii"))
    for f in ("User Guide.html", "README.txt", "LICENSES.txt"):
        if (HERE / "docs" / f).exists():
            shutil.copy2(HERE / "docs" / f, stage / f)

    # 6. smoke test inside the package
    runner = [] if os.name == "nt" else [w for w in (shutil.which("wine64") or shutil.which("wine"),) if w]
    if os.name != "nt" and not runner:
        log("WARNING: smoke test skipped (not on Windows and Wine is not installed); test the package on a Windows PC")
    else:
        log("smoke test" + (" (under Wine)" if runner else ""))
        r = subprocess.run(runner + [str(py / "python.exe"), "-c",
                            "import engine, jobs, tables, server, typhoon, flags, llama_host, cv2, openvino, onnxruntime, pypdfium2, openpyxl, tkinter;"
                            "r = engine.Reader(); import numpy as np;"
                            "print('ok', r.ocr.backend, engine.worker_count(), 'hand:', typhoon.binaries_present())"],
                           capture_output=True, text=True, cwd=str(stage))
        print(r.stdout, r.stderr[-3000:] if runner else r.stderr)
        if r.returncode or "ok" not in r.stdout:
            sys.exit("smoke test failed")

    size = sum(f.stat().st_size for f in stage.rglob("*") if f.is_file()) / 2**20
    log(f"package folder: {stage} ({size:.0f} MB)")
    addon = build_handwriting_addon(work, with_model=False)
    if a.no_zip:
        return
    dist = HERE / "dist"
    dist.mkdir(exist_ok=True)
    write_zip(stage, dist / f"ThaiOCR-{version}.zip", extra=addon)
    if a.email:  # parts of at most 18 MB, for mail systems with a 25 MB limit and no file-sharing links
        sys.path.insert(0, str(HERE))
        import make_email_parts
        make_email_parts.make(stage, addon, dist / "email", version)
    if a.full:   # offline sites: same package with the 1 GB model already inside
        write_zip(stage, dist / f"ThaiOCR-{version}-full.zip", extra=build_handwriting_addon(work, with_model=True))


# Handwriting add-on: llama.cpp's server as DLLs (CPU build; app/llama_host.py runs it inside python.exe) + Typhoon OCR V2 0.8B GGUF (Q8_0, as the model card advises)
LLAMA_BUILD = "b12887"
LLAMA_URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA_BUILD}/llama-{LLAMA_BUILD}-bin-win-cpu-x64.zip"
# No llama-server.exe: llama_host.py loads llama-server-impl.dll (endpoint rules may block unknown .exe files).
# Left out too: the other tools' DLLs and ggml-rpc.dll (network backend), which the server never needs.
LLAMA_KEEP = {"llama-server-impl.dll", "llama-common.dll", "llama.dll", "mtmd.dll", "ggml.dll", "ggml-base.dll",
              "libomp.dll"}
TYPHOON_REPO = "typhoon-ai/typhoon-ocr2-0.8b-GGUF"
TYPHOON_FILES = ["typhoon-ocr2-0.8b-Q8_0.gguf", "mmproj-typhoon-ocr2-0.8b-f16.gguf"]


def build_handwriting_addon(work: Path, with_model: bool) -> Path:
    """addons/handwriting/{llama/<llama.cpp server DLLs>, model/, README.txt, model_source.txt}. Without the model,
    the app downloads it (pinned revision, SHA256-checked) the first time someone picks the handwriting model."""
    root = work / ("addon_full" if with_model else "addon")
    dest = root / "addons" / "handwriting"
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "llama").mkdir(parents=True)
    (dest / "model").mkdir()
    lz = work / Path(LLAMA_URL).name
    fetch(LLAMA_URL, lz)
    with zipfile.ZipFile(lz) as z:
        for n in z.namelist():
            base = Path(n).name
            if base in LLAMA_KEEP or base.startswith(("ggml-cpu-", "LICENSE")):
                (dest / "llama" / base).write_bytes(z.read(n))
    if with_model:
        sys.path.insert(0, str(HERE / "app"))
        import typhoon     # the same pinned revision and checksums the app uses
        cache = work / "typhoon"
        cache.mkdir(exist_ok=True)
        for f in typhoon.FILES:
            fetch(typhoon.DEFAULT_SOURCE + f["name"], cache / f["name"])
            if typhoon._sha256(cache / f["name"]) != f["sha256"]:
                sys.exit(f"checksum mismatch: {f['name']}")
            shutil.copy2(cache / f["name"], dest / "model" / f["name"])
    (dest / "model" / "README.txt").write_text(
        "The handwriting model files go here (downloaded by the program, or copied by IT):\r\n"
        + "".join(f"  {n}\r\n" for n in TYPHOON_FILES)
        + "ไฟล์โมเดลลายมืออยู่ในโฟลเดอร์นี้ (โปรแกรมดาวน์โหลดให้เอง หรือ IT คัดลอกมาวาง)\r\n", encoding="utf-8-sig")
    (dest / "model_source.txt").write_text(
        "# Where the program downloads the handwriting model from, if Hugging Face is blocked.\r\n"
        "# Put ONE line below without '#': an internal web address or a shared folder that holds the 2 files, e.g.\r\n"
        "#   \\\\fileserver\\software\\ThaiOCR\\typhoon\r\n"
        "#   https://intranet.example/thaiocr/typhoon/\r\n"
        "# ถ้าบริษัทบล็อก Hugging Face ให้ IT ใส่ที่อยู่โฟลเดอร์กลาง หรือเว็บภายใน ที่มีไฟล์โมเดล 2 ไฟล์ ไว้บรรทัดล่างนี้ (ไม่ต้องมี #)\r\n",
        encoding="utf-8-sig")
    (dest / "README.txt").write_text(
        "Handwriting model add-on / ส่วนเสริมโมเดลลายมือ\r\n\r\n"
        f"Typhoon OCR V2 0.8B ({TYPHOON_REPO}, Q8_0) - Apache-2.0; use is subject to the OpenTyphoon Terms and\r\n"
        "Conditions https://opentyphoon.ai/tac and Privacy Notice https://opentyphoon.ai/privacy\r\n"
        f"llama.cpp {LLAMA_BUILD} (server DLLs, CPU build; run inside python.exe, no .exe) - MIT License, https://github.com/ggml-org/llama.cpp\r\n\r\n"
        "The server runs only on this computer (127.0.0.1), inside the program's python.exe, while the handwriting model is in use.\r\n"
        "เซิร์ฟเวอร์ทำงานในเครื่องนี้เท่านั้น (127.0.0.1) และเปิดเฉพาะตอนใช้โมเดลลายมือ\r\n", encoding="utf-8-sig")
    size = sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()) / 2**20
    log(f"handwriting add-on: {dest} ({size:.0f} MB)")
    return root


def write_zip(stage: Path, out: Path, extra: Path | None = None):
    log("zip ->", out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for src in [stage] + ([extra] if extra else []):
            for f in sorted(src.rglob("*")):
                if f.is_file():
                    # GGUF weights barely compress; storing them saves minutes of build time
                    mode = zipfile.ZIP_STORED if f.suffix == ".gguf" else zipfile.ZIP_DEFLATED
                    z.write(f, Path("ThaiOCR") / f.relative_to(src), compress_type=mode)
    log(f"done: {out} ({out.stat().st_size / 2**20:.0f} MB)")


def _read_version() -> str:
    for line in (HERE / "app" / "engine.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("VERSION"):
            return line.split("=")[1].strip().strip('"')
    return "dev"


if __name__ == "__main__":
    main()
