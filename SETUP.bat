@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Elf Ranr - Setup
echo === Elf Ranr Setup / Repair (mandatory) ===
echo.

if exist "scripts\install_detect_windows.bat" call "scripts\install_detect_windows.bat"
if exist "scripts\detect_windows.bat" call "scripts\detect_windows.bat"

set "PY="
if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
if not defined PY if exist "%~dp0python38\python.exe" set "PY=%~dp0python38\python.exe"
if not defined PY where python >nul 2>&1 && set "PY=python"
if not defined PY (
  echo [ERROR] python not found
  pause
  exit /b 1
)

echo Python: %PY%
echo Installing required packages and tools...
"%PY%" -m pip install --upgrade pip 2>nul
"%PY%" "%~dp0scripts\python\mandatory_setup.py"
set "ERR=%ERRORLEVEL%"

if exist "scripts\post_install_bootstrap.bat" call "scripts\post_install_bootstrap.bat"
if exist "scripts\fix_llama_win7.bat" (
  findstr /I /C:"legacy" "profiles\os_class.txt" >nul 2>&1
  if not errorlevel 1 (
    if not exist "profiles\use_server.flag" type nul > "profiles\use_server.flag"
    call "scripts\fix_llama_win7.bat"
  )
)

echo.
if "%ERR%"=="0" (echo [OK] Setup complete. Start CHAT.bat) else (echo [WARN] See logs\mandatory_setup.log)
pause
exit /b %ERR%
