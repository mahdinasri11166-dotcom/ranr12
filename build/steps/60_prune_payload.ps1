$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
foreach ($d in @("workspace\search_cache","_llama_win7_src","scripts\python\__pycache__")) {
  if (Test-Path $d) { Remove-Item -Recurse -Force $d -EA SilentlyContinue; Write-Host "pruned $d" }
}
Get-ChildItem -Recurse -Directory -Filter "__pycache__" -EA SilentlyContinue | Remove-Item -Recurse -Force -EA SilentlyContinue
Write-Host "OK prune"
