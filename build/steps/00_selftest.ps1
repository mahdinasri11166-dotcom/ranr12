$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
if (-not (Test-Path "scripts\python\selftest.py")) { throw "selftest.py missing" }
python -m pip install -q customtkinter requests psutil Pillow numpy 2>$null
$env:PYTHONPATH = (Resolve-Path "scripts\python").Path
python scripts\python\selftest.py
if ($LASTEXITCODE -ne 0) { throw "selftest failed: $LASTEXITCODE" }
Write-Host "OK selftest"
