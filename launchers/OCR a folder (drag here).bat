@echo off
chcp 65001 >nul
title Thai OCR - batch
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
"%~dp0python\python.exe" "%~dp0app\batch_cli.py" %*
