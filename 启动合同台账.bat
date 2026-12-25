@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHONPATH=%~dp0repo\backend"
set "CONTRACT_LEDGER_DATA_DIR=%~dp0repo\db"

rem 前端构建产物；不存在时页面会 404，请先在 repo\frontend 执行 npm install 与 npm run build
if exist "%~dp0repo\frontend\dist\index.html" (
  set "CONTRACT_LEDGER_FRONTEND_DIR=%~dp0repo\frontend\dist"
) else (
  echo [提示] 未找到 repo\frontend\dist，请先在 repo\frontend 执行 npm install 和 npm run build
)

rem 优先使用自带的便携运行时，没有则用系统 Python
set "PYEXE=%~dp0.build\py312\python.exe"
if not exist "%PYEXE%" set "PYEXE=python"

cd /d "%~dp0repo\backend"
echo 正在启动合同台账：http://localhost:8000
start "" "http://localhost:8000"
"%PYEXE%" -m uvicorn main:app --host 0.0.0.0 --port 8000
pause
