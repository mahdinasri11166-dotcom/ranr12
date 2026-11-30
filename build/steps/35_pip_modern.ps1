param([string]$PythonExe = "python")
$ErrorActionPreference = "Continue"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
if (Test-Path "requirements-modern.txt") {
  & $PythonExe -m pip install -r requirements-modern.txt --no-warn-script-location
  & $PythonExe -c "import llama_cpp; print('llama_cpp OK')" 2>$null
  if ($LASTEXITCODE -ne 0) { Write-Host "WARN llama_cpp not installed" }
} else {
  Write-Host "skip modern reqs"
}
Write-Host "OK modern step"
