param([string]$PythonExe = "python")
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
$env:PYTHONPATH = (Resolve-Path "scripts\python").Path
& $PythonExe -c "from tools_bootstrap import tools_auto_install; print(tools_auto_install(confirm=True))"
Write-Host "OK tools bootstrap"
