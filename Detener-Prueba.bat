@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
call scripts\Start-Local.cmd -Action StopPreview
set "RESULT=%ERRORLEVEL%"
popd
pause
exit /b %RESULT%
