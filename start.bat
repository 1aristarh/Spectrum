@echo off
title Spectrum - public demo (close this window to switch it off)
cd /d "%~dp0"
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5000 -State Listen -ErrorAction SilentlyContinue) { exit 1 }"
if errorlevel 1 (
  echo Spectrum is already running on this PC ^(port 5000 is busy^).
  echo Use the address you already have, or stop that server first.
  pause
  exit /b 1
)
echo Starting Spectrum and the ngrok tunnel. Address: https://dandy-buckwheat-dab.ngrok-free.dev
".venv\Scripts\python.exe" -u -m flask --app spectrum share --ngrok --hours 24 --open
pause
