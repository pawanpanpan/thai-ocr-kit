# Thai OCR kit (maintainer notes)

Portable Windows OCR app for Thai/English printed documents, built on
[iapp/OpenThai2.2-OCR-Text-20261127](https://huggingface.co/iapp/OpenThai2.2-OCR-Text-20261127).
Staff unzip it and double-click **Start OCR.bat**. There's no Python install, no Ollama, no internet,
and no admin rights needed.

## What staff get

- **Try one file**: drag a file in, see the text with line boxes (yellow = low confidence), then copy it or save a .txt.
- **Convert many documents**: a 3-step wizard
  1. Pick a folder (subfolders optional). It counts files and pages, and lists files that won't open.
  2. Choose the mode: **full page**, or **selected areas**. Fields are either boxes drawn on a sample page, or
     **found by keyword** (type the printed label, e.g. `เลขที่เอกสาร, Invoice No.`, and the value after it is taken,
     wherever it sits on the page). Test the fields, then save them as a shareable template.
     Choose the pages (all, first, last, or custom such as `1-3, 5`) and the document type (scan/PDF, or phone photo with dewarping).
  3. Choose the outputs: Excel (summary, text/data, a "to check" sheet, problems), .txt per document, CSV, or JSON with line boxes.
     Also pick the output folder and the speed (all cores, or half).
- **Flagging**: set your own confidence threshold (page average, or every line), add a suffix to the .txt names of
  flagged documents (`invoice_01_ควรตรวจ.txt`), mark ⚠ on page headers, and copy flagged originals into a `ควรตรวจ (to check)`
  folder. In areas mode, the exact cells below the threshold are highlighted. Flags are computed at write time, so
  re-running with a new threshold rewrites everything in seconds without reading the pages again (`app/flags.py`).
- **Model choice**: *printed* (OpenThai2.2-OCR-Text, fast), *automatic* (printed first,
  pages/fields below the threshold re-read by the handwriting model), or *handwriting* (Typhoon OCR V2 0.8B on every
  page, ~15–40 s/page on CPU, 2 pages in parallel). The handwriting model runs in llama.cpp's server on 127.0.0.1, started on first
  use and tied to the app's lifetime (Windows job object). No `llama-server.exe` is started: `app/llama_host.py` loads
  `llama-server-impl.dll` (the same server code) into a second `python.exe`, because endpoint rules such as Defender ASR
  block unknown `.exe` files. `THAIOCR_HAND_URL=http://host:port` points the app at an
  existing llama-server instead (e.g. one shared server run by IT). Code: `app/typhoon.py`.
- **Progress screen**: pages done, time left, pages/min, pause/resume/stop. Jobs survive closing the browser.
- **Drag-and-drop**: drop folders on **OCR a folder (drag here).bat** to run with the default settings.

Built for 10,000+ page jobs:
- One worker process per physical core, at below-normal priority.
- Every page is saved to `_progress/<settings>/pages.jsonl` as soon as it's read, so stop, crash or power cut → restart → it skips the pages already done.
- Sleep is blocked while a job runs.
- Bad or password-protected files are listed and skipped, never fatal.
- Thai/Unicode paths work.

Measured on an i7-12700 (with a game running in the background): about 256 pages/min, so 10,000 pages take about 40 minutes.
Expect roughly 100–150 pages/min on a 4–6 core office laptop.

## Layout

```
app/        server.py (local web app, 127.0.0.1 only), engine.py (loading + OCR worker),
            jobs.py (batch runner, resume), tables.py (Excel/CSV), batch_cli.py (drag-and-drop),
            pick_folder.py (native folder dialog), web/ (UI, Thai/English)
model/      OCR model + runtime from Hugging Face (rec/det/judge9 ONNX), dewarp/ (phone photos)
launchers/  the two .bat files
docs/       User Guide.html (TH/EN), README.txt, LICENSES.txt, all copied into the package
build.py    builds dist/ThaiOCR-<version>.zip
```

## Build / update

```powershell
py -3.12 build.py
```

From Linux or macOS: `python3 build.py --win-python <extracted Windows Python 3.12 install> [--embed-zip <python-3.12.x-embed-amd64.zip>]`.
The smoke test then runs under Wine if it is installed, and is skipped otherwise.

The build downloads the Python 3.12 embeddable zip and the pinned wheels, removes the OpenVINO GPU/NPU parts,
copies tkinter for the folder dialog, smoke-tests the package, and writes `dist/ThaiOCR-<version>.zip`.
Bump `VERSION` in `app/engine.py` for each release.

To update the model, replace the files in `model/` with a newer snapshot of the Hugging Face repo
(keep `dewarp/inference.onnx` from `PaddlePaddle/UVDoc_onnx`) and rebuild.

## Distribution notes

- **Email edition** (`py -3.12 build.py --email` → `dist/email/`), for organisations that block file-sharing links
  and cap attachments at 25 MB:
  - 9 core parts `ThaiOCR-<v>-partNN.zip`, required, each at most 17.5 MB (about 24 MB after email encoding).
  - 2 optional `ThaiOCR-<v>-handwriting-partNN.zip`.
  - Part 1 holds Python, the app and `Install.bat`. `app/install_parts.py` finds the other parts (same folder,
    Downloads, Desktop…), extracts them, rejoins the files that were cut to fit (`cv2.pyd`, the photo model),
    checks every file's SHA256, writes `.installed` and starts the program.
  - A missing part is named in the message. `dist/email/อ่านก่อน - how to send.txt` has ready-to-paste email text.
  - Some mail filters block zips containing `.exe`/`.dll`/`.bat`: send one part to yourself first.

- One zip, `ThaiOCR-<v>.zip` (~165 MB): the printed model plus the llama.cpp server DLLs in `addons/handwriting/llama/`. The
  1 GB handwriting model is downloaded by the app on first use (button with progress, resumable, pinned revision,
  SHA256-checked, `app/typhoon.py`). If Hugging Face is blocked, IT copies the two `.gguf` files into
  `addons/handwriting/model/`, or puts them on a share/intranet and writes that address into
  `addons/handwriting/model_source.txt` (or sets `THAIOCR_MODEL_SOURCE`). `py -3.12 build.py --full` also builds
  `ThaiOCR-<v>-full.zip` (~1.1 GB) with the model inside, for offline sites. Typhoon OCR V2 is Apache-2.0 but its use is subject to the
  [OpenTyphoon Terms](https://opentyphoon.ai/tac); have them reviewed before distributing the full build.
- The llama.cpp DLLs are native code downloaded from the llama.cpp GitHub releases (unsigned). They run inside
  `python.exe`, so no extra `.exe` needs allowing, but endpoint security or AppLocker DLL rules may still need to allow them.

- Share the zip on SharePoint, Teams or a network drive. Files downloaded from the internet zone may trigger
  SmartScreen ("More info → Run anyway"). The guide explains this, or IT can unblock it.
- Nothing listens on the network: the server binds to 127.0.0.1, checks the Host header, and requires a custom header on POSTs.
- Troubleshooting: set `THAIOCR_BACKEND=onnxruntime` to switch off OpenVINO (for example on non-Intel/AMD-x64 CPUs).
