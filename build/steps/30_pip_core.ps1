param([string]$PythonExe = "python")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot | Split-Path -Parent)
& $PythonExe -m pip install --upgrade pip
if (Test-Path "requirements-core.txt") {
  & $PythonExe -m pip install -r requirements-core.txt --no-warn-script-location
} else {
  & $PythonExe -m pip install customtkinter requests psutil Pillow numpy pypdf --no-warn-script-location
}
& $PythonExe -c "import customtkinter,tkinter; print('ctk', customtkinter.__version__)"
Write-Host "OK pip core"
