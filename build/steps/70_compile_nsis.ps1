$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
$nsi = "installer\GGUF-Runner.nsi"
if (-not (Test-Path $nsi)) { throw "NSI missing" }
$makensis = Get-Command makensis -EA SilentlyContinue
if (-not $makensis) { Write-Host "makensis not installed — skip"; exit 0 }
New-Item -ItemType Directory -Force -Path "installer\Output" | Out-Null
& makensis $nsi
if ($LASTEXITCODE -ne 0) { throw "makensis failed" }
Get-ChildItem "installer\Output\Elf-Ranr-Setup-*.exe" | ForEach-Object { Write-Host "EXE $($_.FullName) size=$($_.Length)" }
Write-Host "OK nsis"
