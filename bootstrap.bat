@echo off
cd /d "%~dp0"
if exist "scripts\install_detect_windows.bat" call "scripts\install_detect_windows.bat"
if exist "scripts\python\mandatory_setup.py" (
  set "PY="
  if exist "python\python.exe" set "PY=python\python.exe"
  if not defined PY if exist "python38\python.exe" set "PY=python38\python.exe"
  if defined PY "%PY%" "scripts\python\mandatory_setup.py"
)
exit /b 0
