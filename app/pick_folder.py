"""Show a native "choose folder" dialog and print the chosen path (empty if cancelled)."""
import subprocess
import sys

title = sys.argv[1] if len(sys.argv) > 1 else "Select folder"
path = ""
try:
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    root.update()
    path = filedialog.askdirectory(parent=root, title=title, mustexist=True) or ""
    root.destroy()
except Exception:
    # Fallback: the Windows Forms dialog through PowerShell.
    ps = ("Add-Type -AssemblyName System.Windows.Forms;"
          "$f=New-Object System.Windows.Forms.FolderBrowserDialog;"
          f"$f.Description='{title}';$f.ShowNewFolderButton=$true;"
          "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
          "if($f.ShowDialog($o) -eq 'OK'){[Console]::OutputEncoding=[Text.Encoding]::UTF8;$f.SelectedPath}")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps], capture_output=True, timeout=600)
        path = r.stdout.decode("utf-8", "replace").strip()
    except Exception:
        path = ""
sys.stdout.buffer.write(path.replace("/", "\\").encode("utf-8"))
