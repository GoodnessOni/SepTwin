@echo off
rem SepTwin demo with additions. Examples:
rem   addons\windows\run-additions.bat --opcua
rem   addons\windows\run-additions.bat --opcua --grafana
rem The plain demo is unchanged: .venv\Scripts\python -m uvicorn septwin.demo.app:app --port 8000
cd /d "%~dp0\..\.."
set OMP_NUM_THREADS=1
.venv\Scripts\python.exe -m septwin.addons.run %*
