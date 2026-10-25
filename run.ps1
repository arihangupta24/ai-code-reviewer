param([ValidateSet('backend', 'frontend', 'test')][string]$Target = 'backend')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($Target -eq 'frontend') {
    Set-Location -LiteralPath (Join-Path $PSScriptRoot 'frontend')
    npm.cmd run dev
} else {
    $pythonPath = Join-Path $PSScriptRoot 'backend/.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Install dependencies first; see README.md, Quick start.' }
    if ($Target -eq 'test') {
        & $pythonPath -m pytest
    } else {
        & $pythonPath -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --http h11 --loop asyncio
    }
}
exit $LASTEXITCODE
