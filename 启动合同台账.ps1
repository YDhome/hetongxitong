# 合同台账本地启动脚本（便携 Python 3.12，单端口 8000）
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$py   = Join-Path $root '.build\py312\python.exe'
$backend = Join-Path $root 'repo\backend'
$frontend = Join-Path $root 'repo\frontend\dist'

$env:PYTHONPATH = $backend
$env:CONTRACT_LEDGER_FRONTEND_DIR = $frontend
$env:CONTRACT_LEDGER_DATA_DIR = Join-Path $root 'repo\db'

Set-Location $backend
Write-Host '正在启动合同台账后端（http://localhost:8000）...' -ForegroundColor Green
& $py -m uvicorn main:app --host 0.0.0.0 --port 8000
