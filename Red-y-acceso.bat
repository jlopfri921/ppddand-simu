@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
echo PPDDAND-SIMU - Red y acceso
echo 1. Abrir el asistente de instalacion
echo 2. Diagnostico de un perfil
echo 3. Aplicar un perfil
echo 4. Reanudar el ultimo perfil
echo 5. Recuperar el perfil anterior
echo 6. Exportar certificado publico interno
echo 7. Emitir o renovar con DNS-01
echo 8. Volver a local
echo 9. Salir
choice /c 123456789 /n /m "Opcion: "
if errorlevel 9 goto end
if errorlevel 8 (set "TASK=local") else if errorlevel 7 (set "TASK=emitir") else if errorlevel 6 (set "TASK=certificado") else if errorlevel 5 (set "TASK=anterior") else if errorlevel 4 (set "TASK=reanudar") else if errorlevel 3 (set "TASK=aplicar") else if errorlevel 2 (set "TASK=diagnostico") else (
  start "" "frontend\public\red.html"
  goto end
)
where py.exe >nul 2>nul
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% -c "import sys; sys.exit(sys.version_info < (3,9))" >nul 2>nul
if errorlevel 1 (
  echo Instala Python 3.9 o posterior con Tkinter. Consulta el manual tecnico.
  goto wait
)
%PY% dominio\red.py %TASK%
:wait
pause
:end
popd
endlocal
