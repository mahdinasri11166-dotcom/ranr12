@echo off
REM Elf Ranr GUI launcher — Win7 safe: never block on llama-cpp install
setlocal EnableExtensions EnableDelayedExpansion
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set "PYTHONPATH=%~dp0scripts\python;%PYTHONPATH%"
if not exist "%~dp0logs" mkdir "%~dp0logs" 2>nul
if not exist "%~dp0models" mkdir "%~dp0models" 2>nul
cd /d "%~dp0"
title Elf Ranr
set "GGUF_ROOT=%~dp0"
if "%GGUF_ROOT:~-1%"=="\" set "GGUF_ROOT=%GGUF_ROOT:~0,-1%"

if not exist "%~dp0logs" mkdir "%~dp0logs" 2>nul
set "LOG=%~dp0logs\launch.log"
echo ===== %DATE% %TIME% =====> "%LOG%"
echo ROOT=%GGUF_ROOT%>> "%LOG%"

call "%~dp0scripts\detect_windows.bat" 2>nul
if exist "%~dp0profiles\os_class.txt" (
  for /f "tokens=1,2 delims==" %%A in ('findstr /B /I "GGUF_OS_CLASS=" "%~dp0profiles\os_class.txt" 2^>nul') do set "GGUF_OS_CLASS=%%B"
)
echo OS_CLASS=%GGUF_OS_CLASS%>> "%LOG%"
REM Fallback detect Win7 if os_class empty
if not defined GGUF_OS_CLASS (
  ver | find "6.1" >nul 2>&1 && set "GGUF_OS_CLASS=legacy"
  ver | find "Version 6.1" >nul 2>&1 && set "GGUF_OS_CLASS=legacy"
)
echo OS_CLASS_FINAL=%GGUF_OS_CLASS%>> "%LOG%"

REM --- pick python ---
set "PY="
if /I "%GGUF_OS_CLASS%"=="legacy" (
  if exist "%~dp0python38\python.exe" set "PY=%~dp0python38\python.exe"
)
if not defined PY if exist "%~dp0python\python.exe" set "PY=%~dp0python\python.exe"
if not defined PY if exist "%~dp0python38\python.exe" set "PY=%~dp0python38\python.exe"
if not defined PY (
  echo [ERROR] python.exe not found in python\ or python38\
  echo [ERROR] python missing>> "%LOG%"
  pause
  exit /b 1
)
echo Using: %PY%
echo Using: %PY%>> "%LOG%"

REM Tcl/Tk for embedded Python
for %%I in ("%PY%") do set "PYHOME=%%~dpI"
set "PATH=%PYHOME%;%PYHOME%DLLs;%PYHOME%Scripts;%~dp0tools;%~dp0tools\nmap;%~dp0bin;%PATH%"
if exist "%PYHOME%tcl\tcl8.6" set "TCL_LIBRARY=%PYHOME%tcl\tcl8.6"
if exist "%PYHOME%tcl\tk8.6" set "TK_LIBRARY=%PYHOME%tcl\tk8.6"

"%PY%" -c "import sys; print(sys.version)" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [ERROR] Python failed. See logs\launch.log
  type "%LOG%"
  pause
  exit /b 1
)

REM Win7: force server mode flag, NEVER pip install llama-cpp on launch
if /I "%GGUF_OS_CLASS%"=="legacy" (
  if not exist "%~dp0profiles" mkdir "%~dp0profiles" 2>nul
  if not exist "%~dp0profiles\use_server.flag" type nul > "%~dp0profiles\use_server.flag"
  echo [INFO] Win7: use_server.flag set — skip llama-cpp bootstrap>> "%LOG%"
  echo [INFO] Win7 mode: llama-server only ^(no pip llama-cpp^)
)

REM customtkinter required for GUI
"%PY%" -c "import customtkinter" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [WARN] customtkinter missing — quick pip only ^(not full bootstrap^)
  "%PY%" -m pip install --disable-pip-version-check customtkinter >> "%LOG%" 2>&1
  "%PY%" -c "import customtkinter" >> "%LOG%" 2>&1
  if errorlevel 1 (
    echo [ERROR] customtkinter still missing. Run SETUP.bat once with internet.
    type "%LOG%"
    pause
    exit /b 1
  )
)

"%PY%" -c "import tkinter; print('tkinter OK')" >> "%LOG%" 2>&1
if errorlevel 1 (
  echo [ERROR] tkinter missing — reinstall Setup with Tcl/Tk.
  type "%LOG%"
  pause
  exit /b 1
)

REM Do NOT call post_install_bootstrap here — it can hang 30+ min on Win7 pip builds
REM Do NOT try multiple llama-cpp versions on every launch

if not exist "%~dp0scripts\python\app_hub.py" (
  echo [ERROR] scripts\python\app_hub.py missing
  pause
  exit /b 1
)

REM Modern Windows: soft llama_cpp check (no multi-version pip loop)
if /I not "%GGUF_OS_CLASS%"=="legacy" (
  "%PY%" -c "import llama_cpp" >> "%LOG%" 2>&1
  if errorlevel 1 (
    echo [INFO] llama_cpp not installed — model load needs: SETUP.bat or pip install -r requirements-modern.txt
    echo [INFO] llama_cpp missing — run SETUP once >> "%LOG%"
  ) else (
    echo [INFO] llama_cpp available >> "%LOG%"
  )
)

echo Starting Elf Ranr UI...
echo Starting UI... >> "%LOG%"
"%PY%" -u "%~dp0scripts\python\app_hub.py" >> "%LOG%" 2>&1
set ERR=!ERRORLEVEL!
echo Exit code !ERR! >> "%LOG%"
if not "!ERR!"=="0" (
  echo.
  echo [ERROR] UI exited with code !ERR!
  echo ----------------------------------------
  type "%LOG%"
  echo ----------------------------------------
  echo Log: %LOG%
  pause
  exit /b !ERR!
)
exit /b 0
