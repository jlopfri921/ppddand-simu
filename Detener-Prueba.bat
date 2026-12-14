@echo off
setlocal
powershell.exe -NoLogo -NoProfile -File "%~dp0scripts\Start-Local.ps1" -Action StopPreview
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo Error: revise Docker Desktop y la guia de instalacion.
pause
exit /b %RESULT%
