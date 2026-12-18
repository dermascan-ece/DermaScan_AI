@echo off
setlocal
set "taskScript=%~dp0scripts\setup.ps1"
if exist "%~dp0code\scripts\setup.ps1" set "taskScript=%~dp0code\scripts\setup.ps1"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%taskScript%" %*
set "taskExit=%ERRORLEVEL%"
if not "%taskExit%"=="0" if not defined DERMASCAN_NONINTERACTIVE pause
exit /b %taskExit%
