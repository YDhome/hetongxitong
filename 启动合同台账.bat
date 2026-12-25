@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONPATH=%~dp0repo\backend"
set "CONTRACT_LEDGER_FRONTEND_DIR=%~dp0repo\frontend\dist"
set "CONTRACT_LEDGER_DATA_DIR=%~dp0repo\db"
cd /d "%~dp0repo\backend"
start "" "http://localhost:8000"
"%~dp0.build\py312\python.exe" -m uvicorn main:app --host 0.0.0.0 --port 8000
