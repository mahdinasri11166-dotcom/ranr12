param([string]$PythonExe = "python")
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
$s = "scripts\download_argos_packages.py"
if (Test-Path $s) { & $PythonExe $s } else { Write-Host "no argos script" }
Write-Host "OK argos step"
