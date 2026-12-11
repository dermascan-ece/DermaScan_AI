@echo off
setlocal
set "P2_SCRIPT=%~dp0code\scripts\research.ps1"
if not exist "%P2_SCRIPT%" set "P2_SCRIPT=%~dp0..\..\scripts\research.ps1"
powershell.exe -NoProfile -File "%P2_SCRIPT%" -Action Benchmark %*
exit /b %errorlevel%
