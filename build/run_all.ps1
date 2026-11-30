$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
if (-not $Root) { $Root = (Get-Location).Path }
Set-Location $Root
Write-Host "=== Elf Ranr modular build ===" -ForegroundColor Cyan
Get-ChildItem (Join-Path $PSScriptRoot "steps\*.ps1") | Sort-Object Name | ForEach-Object {
  Write-Host "---- $($_.Name) ----" -ForegroundColor Yellow
  try { & $_.FullName } catch { Write-Host "WARN $($_.Name): $_" -ForegroundColor Red }
}
Write-Host "=== done ===" -ForegroundColor Cyan
