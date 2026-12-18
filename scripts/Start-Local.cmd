@echo off
setlocal EnableExtensions DisableDelayedExpansion
if /I not "%~1"=="-Action" exit /b 2
set "MODE=%~2"
set "ENVFILE=.env"
if "%MODE%"=="Preview" set "ENVFILE=.env.preview"
if "%MODE%"=="StopPreview" set "ENVFILE=.env.preview"
set "BASE=python:3.12-alpine@sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7"
call docker info >nul 2>&1
if errorlevel 1 goto engine
call docker compose version
if errorlevel 1 goto engine
if exist "%ENVFILE%" goto config
if "%MODE%"=="Start" goto create
if "%MODE%"=="Preview" goto create
echo No existe %ENVFILE%. Primero inicia la instalacion correspondiente.
exit /b 1

:create
echo Preparando configuracion local. La primera descarga puede tardar.
set "STAGE=%ENVFILE%.tmp-%RANDOM%-%RANDOM%"
if exist "%STAGE%" exit /b 1
call docker run --rm --network none -i %BASE% python -c "import sys,secrets; t=sys.stdin.read(); k='replace-with-long-random-secret'; assert t.count(k)==1; print(t.replace(k,secrets.token_hex(32)),end='')" <.env.example >"%STAGE%"
if errorlevel 1 goto failedconfig
for %%F in ("%STAGE%") do if %%~zF LSS 85 goto failedconfig
ren "%STAGE%" "%ENVFILE%"
if errorlevel 1 goto failedconfig
echo Configuracion creada. Conserva %ENVFILE% en privado.

:config
set "DC=compose --env-file %ENVFILE% -f compose.yml -f compose.https.yml -f compose.student.yml"
if "%ENVFILE%"==".env" goto check
set "FINGERPRINT="
for /f "delims=" %%H in ('certutil.exe -hashfile .env.preview SHA256 ^| findstr.exe /R /I "^[0-9a-f][0-9a-f]*$"') do set "FINGERPRINT=%%H"
if "%FINGERPRINT:~63,1%"=="" goto hasherror
if not "%FINGERPRINT:~64,1%"=="" goto hasherror
set "DC=%DC% --project-name ppdd-prueba-%FINGERPRINT:~0,12%"

:check
if "%MODE%"=="Stop" goto stop
if "%MODE%"=="StopPreview" goto stop
if "%MODE%"=="Status" goto status
if not "%MODE%"=="Start" if not "%MODE%"=="Preview" exit /b 2
echo Comprobando los puertos de acceso local...
call docker %DC% config --format json | call docker run --rm --network none -i %BASE% python -c "import json,sys; s=json.load(sys.stdin)['services']; p=s['db']['environment']['POSTGRES_PASSWORD']; ok=len(p)>=32 and p!='replace-with-long-random-secret' and not any(s[k].get('ports') for k in ('db','backend','frontend','student_frontend')) and all(len(s[k]['ports'])==1 and s[k]['environment'][v]=='localhost' and all(a.get('host_ip')=='127.0.0.1' and int(a['published'])==port and int(a['target'])==443 for a in s[k]['ports']) for k,v,port in [('gateway','PPDD_SITE',8443),('student_gateway','PPDD_STUDENT_SITE',8444)]); sys.exit(0 if ok else 1)"
if errorlevel 1 goto unsafe
call docker %DC% up --build -d
if errorlevel 1 goto startup
if "%MODE%"=="Start" goto links
echo Esperando a que arranque el servidor...
set /a WAITCOUNT=0 >nul
:wait
call docker %DC% exec -T backend python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=3)" >nul 2>&1
if not errorlevel 1 goto ready
set /a WAITCOUNT+=1 >nul
if %WAITCOUNT% GEQ 60 goto startup
timeout.exe /t 2 /nobreak >nul
goto wait

:ready
call docker %DC% cp scripts/preview.py backend:/tmp/preview.py
if errorlevel 1 goto startup
call docker %DC% exec -e PPDD_SAMPLE_MODE=isolated-local-preview backend python -c "exec(open('/tmp/preview.py').read())"
if errorlevel 1 goto sampleerror
for %%G in (gateway student_gateway) do (
    call docker %DC% cp %%G:/data/caddy/pki/authorities/local/root.crt prueba-%%G.crt
    if errorlevel 1 goto certerror
    certutil.exe -hashfile prueba-%%G.crt SHA256
    if errorlevel 1 goto certerror
)
echo Solo datos ficticios. Verifica los certificados segun LEEME-PRUEBA.md.
echo Acceso docente: usuario docente y la clave que has elegido.
:links
echo Gestion: https://localhost:8443
echo Alumnado: https://localhost:8444
if "%MODE%"=="Start" echo Consulta docs/INSTALLATION.md para configurar los certificados y el administrador.
goto status
:stop
call docker %DC% stop
if errorlevel 1 exit /b 1
:status
call docker %DC% ps
exit /b %errorlevel%
:failedconfig
if exist "%STAGE%" del /q "%STAGE%"
echo No se pudo crear %ENVFILE%. Comprueba la conexion y los permisos de la carpeta.
exit /b 1
:engine
echo Abre Docker Desktop con contenedores Linux y espera a que el motor este listo.
exit /b 1
:hasherror
echo No se pudo identificar la prueba. Conserva el archivo .env.preview.
exit /b 1
:unsafe
echo No se pudo verificar la configuracion local. No se ha iniciado ningun servicio.
exit /b 1
:startup
echo No se pudo iniciar el entorno. Revisa el mensaje anterior y los puertos 8443 y 8444.
exit /b 1
:sampleerror
echo No se pudo completar la muestra. Comprueba el mensaje anterior y vuelve a abrir Probar.bat.
exit /b 1
:certerror
echo No se pudo copiar o verificar el certificado local. Vuelve a abrir Probar.bat.
exit /b 1
