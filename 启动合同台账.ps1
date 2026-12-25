# 合同台账本地启动脚本
# 优先使用自带的便携 Python 运行时；从仓库克隆后没有 .build 目录时自动回退到系统 Python
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

$py = Join-Path $root '.build\py312\python.exe'
if (-not (Test-Path -LiteralPath $py)) { $py = 'python' }

$backend = Join-Path $root 'repo\backend'
$dist = Join-Path $root 'repo\frontend\dist'

$env:PYTHONPATH = $backend
$env:CONTRACT_LEDGER_DATA_DIR = Join-Path $root 'repo\db'

if (Test-Path -LiteralPath (Join-Path $dist 'index.html')) {
    $env:CONTRACT_LEDGER_FRONTEND_DIR = $dist
} else {
    Write-Host '[提示] 未找到 repo\frontend\dist，请先在 repo\frontend 执行 npm install 和 npm run build' -ForegroundColor Yellow
}

Set-Location $backend
Write-Host '正在启动合同台账后端：http://localhost:8000' -ForegroundColor Green
& $py -m uvicorn main:app --host 0.0.0.0 --port 8000
