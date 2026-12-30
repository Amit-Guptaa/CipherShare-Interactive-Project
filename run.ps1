$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Virtual environment missing. Run: py -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt'
}
$keyPath = Join-Path $projectRoot '.secrets\master-key.hex'
if (-not (Test-Path -LiteralPath $keyPath)) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $keyPath) | Out-Null
    $key = (& $python -c 'import secrets; print(secrets.token_hex(32))').Trim()
    [System.IO.File]::WriteAllText($keyPath, $key)
}
$env:CIPHERSHARE_MASTER_KEY = (Get-Content -Raw -LiteralPath $keyPath).Trim()
& $python -m streamlit run app.py
