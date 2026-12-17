@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
where py.exe >nul 2>nul
if errorlevel 1 (set "PY=python") else (set "PY=py -3")
%PY% -c "import sys; sys.exit(sys.version_info < (3,9))" >nul 2>nul
if errorlevel 1 (
  echo Instala Python 3.9 o posterior. Consulta la guia.
  goto end
)
echo PPDDAND-SIMU - Acceso por dominio
echo 1. Configurar los dos subdominios
echo 2. Iniciar el acceso HTTPS
echo 3. Ver los nombres configurados
echo 4. Extraer la autoridad publica para TLS interno
echo 5. Salir
choice /c 12345 /n /m "Opcion: "
if errorlevel 5 goto exit
if errorlevel 4 goto ca
if errorlevel 3 goto status
if errorlevel 2 goto start
if errorlevel 1 goto setup
goto exit
:setup
%PY% dominio.py configurar
goto end
:start
where caddy.exe >nul 2>nul
if errorlevel 1 (
  echo Instala Caddy 2.11.4 o posterior y comprueba que caddy.exe esta en PATH.
  goto end
)
echo Deja esta ventana abierta. Para detener el dominio pulsa Ctrl+C.
%PY% dominio.py iniciar
goto end
:status
%PY% dominio.py estado
goto end
:ca
%PY% dominio.py certificado
:end
pause
:exit
popd
endlocal
