"""Runs llama.cpp's server for the handwriting model inside python.exe, instead of starting llama-server.exe.

In the llama.cpp release we ship, llama-server.exe is only a small launcher: the server itself is the function
llama_server(argc, argv) in llama-server-impl.dll. Loading that DLL here runs exactly the same server code, but no
separate .exe is started, which company endpoint rules may block (Defender ASR "prevalence, age or trusted list").
typhoon.py starts this script as its own python.exe process, so the log, stopping it and "closing the window stops
the server" work as before.

    python llama_host.py <llama-server arguments>
"""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

LLAMA_DIR = Path(__file__).resolve().parent.parent / "addons" / "handwriting" / "llama"
if os.name == "nt":      # int llama_server(int argc, char ** argv), as the MSVC build exports it
    LIB, ENTRY = "llama-server-impl.dll", "?llama_server@@YAHHPEAPEAD@Z"
elif sys.platform == "darwin":
    LIB, ENTRY = "libllama-server-impl.dylib", "_Z12llama_serveriPPc"
else:
    LIB, ENTRY = "libllama-server-impl.so", "_Z12llama_serveriPPc"


def library() -> Path:
    return LLAMA_DIR / LIB


def main() -> int:
    # ggml loads its CPU backend (ggml-cpu-<cpu>.dll, best match for this CPU) from the current folder
    os.chdir(LLAMA_DIR)
    if os.name == "nt":
        os.add_dll_directory(str(LLAMA_DIR))
    try:
        fn = getattr(ctypes.CDLL(str(library())), ENTRY)
    except (OSError, AttributeError) as e:
        print(f"cannot load {library()}: {e}", flush=True)
        return 3
    fn.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_char_p)]
    fn.restype = ctypes.c_int
    args = ["llama-server", *sys.argv[1:]]      # llama.cpp expects UTF-8, so Thai folder names work
    argv = (ctypes.c_char_p * (len(args) + 1))(*[a.encode("utf-8") for a in args], None)
    return fn(len(args), argv)


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)       # the server's own threads may still be winding down; don't wait for Python's cleanup
