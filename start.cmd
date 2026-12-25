@echo off
rem Starts the Undoc page on this computer and opens it in the browser. Close this window to stop it.
title Undoc
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Installing what the page needs. This happens only once.
  python -m venv .venv && .venv\Scripts\python -m pip install -q -r requirements.txt
)
.venv\Scripts\python app.py --open
pause
