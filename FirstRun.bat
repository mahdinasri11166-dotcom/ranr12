@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Elf Ranr First Run
echo First run: detect + mandatory setup + GUI...
if exist "scripts\install_detect_windows.bat" call "scripts\install_detect_windows.bat"
if exist "SETUP.bat" call "SETUP.bat"
call "CHAT.bat"
