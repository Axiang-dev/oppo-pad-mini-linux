@echo off
rem SPDX-License-Identifier: GPL-2.0-only
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\install-opd2515-interactive.ps1"
set "installer_exit=%ERRORLEVEL%"
pause
exit /b %installer_exit%
