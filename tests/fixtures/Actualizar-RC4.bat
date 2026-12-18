@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "Probar.bat" goto location
if not exist "scripts\Start-Local.cmd" goto location
echo Deten el simulador y las pasarelas antes de continuar.
choice /c SN /m "Actualizar RC3 a RC4"
if errorlevel 2 goto stop
if not errorlevel 1 goto stop
set "prefix=respaldo-RC4-%RANDOM%-%RANDOM%"
set "backup=%prefix%"
set /a serial=0 >nul
:unique
if not exist "%backup%" goto available
set /a serial+=1 >nul
set "backup=%prefix%-%serial%"
goto unique
:available
call :verify "parche-RC4\Admin.tsx" 7612c9bac1b2deac5a6b9e8845570c8408e8ecb92d91c4c1820ee47c4d4a4deb
if errorlevel 1 goto invalid
call :verify "frontend\src\Admin.tsx" 0625f6fec38433eae2ff5f324634fe2f6768bb9ff144416756e0b7ec0f08d700
if not errorlevel 1 goto ok0
call :verify "frontend\src\Admin.tsx" 681dfccb585222300fabd1e73915b461abfc7c17e2cc695fa39da31e0e5ecb44
if not errorlevel 1 goto ok0
call :verify "frontend\src\Admin.tsx" 7612c9bac1b2deac5a6b9e8845570c8408e8ecb92d91c4c1820ee47c4d4a4deb
if not errorlevel 1 goto ok0
call :verify "frontend\src\Admin.tsx" cf3feeaffa4430101c605678b7b661425d11485035d1afa857f536d5e17d4e69
if not errorlevel 1 goto ok0
goto invalid
:ok0
call :verify "parche-RC4\vite.student.config.mjs" 0dc6268fb8ef709f34b953104f96544fbf5ceea3d7e5c542193c6f98a76f8c3c
if errorlevel 1 goto invalid
call :verify "frontend\vite.student.config.mjs" 0dc6268fb8ef709f34b953104f96544fbf5ceea3d7e5c542193c6f98a76f8c3c
if not errorlevel 1 goto ok1
call :verify "frontend\vite.student.config.mjs" 3b378fb4707e7a07a25fb11c85537d7694195455b47c429bcc088c70635ed24c
if not errorlevel 1 goto ok1
call :verify "frontend\vite.student.config.mjs" 8b4f67cddd2435fd56331758ebb5c8d437b297d84203a17abdd68a5ef2abf9e9
if not errorlevel 1 goto ok1
call :verify "frontend\vite.student.config.mjs" bc63dc38678b8b184879834d8828752a08c30237c19c1bec84b5dee487928fed
if not errorlevel 1 goto ok1
goto invalid
:ok1
call :verify "parche-RC4\red.html" e308c31763775352dd018e515ba35786a9e899345fa8da3a9221e9802520c937
if errorlevel 1 goto invalid
if not exist "frontend\public\red.html" goto ok2
call :verify "frontend\public\red.html" d02568ba7154e25eab7f2417521d50acf59a27f4406ecb27f2e4c07e5bfd1041
if not errorlevel 1 goto ok2
call :verify "frontend\public\red.html" e308c31763775352dd018e515ba35786a9e899345fa8da3a9221e9802520c937
if not errorlevel 1 goto ok2
goto invalid
:ok2
call :verify "parche-RC4\Red-y-acceso.bat" c28fd7db1e5813ea3f7b86c46047bbd62b345f7cc0d98807696ecb2066051730
if errorlevel 1 goto invalid
if not exist "Red-y-acceso.bat" goto ok3
call :verify "Red-y-acceso.bat" c28fd7db1e5813ea3f7b86c46047bbd62b345f7cc0d98807696ecb2066051730
if not errorlevel 1 goto ok3
goto invalid
:ok3
call :verify "parche-RC4\dominio.py" ada5bb351284565d36e1116c44c2cb4069fb6f9cc2f69930957832742bb38cd4
if errorlevel 1 goto invalid
if not exist "dominio\dominio.py" goto ok4
call :verify "dominio\dominio.py" 0d5d22ca737ac916c85eec9ff140e69f12e272a0767c84f43d600915dee9519c
if not errorlevel 1 goto ok4
call :verify "dominio\dominio.py" ada5bb351284565d36e1116c44c2cb4069fb6f9cc2f69930957832742bb38cd4
if not errorlevel 1 goto ok4
goto invalid
:ok4
call :verify "parche-RC4\comprobar.py" 3dee7622eeaa547dca2f94fc095f72cec9bca13b295f157fdb69ebc312a29690
if errorlevel 1 goto invalid
if not exist "dominio\comprobar.py" goto ok5
call :verify "dominio\comprobar.py" 3dee7622eeaa547dca2f94fc095f72cec9bca13b295f157fdb69ebc312a29690
if not errorlevel 1 goto ok5
call :verify "dominio\comprobar.py" b0f27bce5497d63520560a68218c02506c7d2c5c9adf34515d0eb7c98c447d66
if not errorlevel 1 goto ok5
goto invalid
:ok5
call :verify "parche-RC4\red.py" 932393ad122084571a37b74b14937ca1e7c37467c784d9cd9e6acab77529bbe5
if errorlevel 1 goto invalid
if not exist "dominio\red.py" goto ok6
call :verify "dominio\red.py" 932393ad122084571a37b74b14937ca1e7c37467c784d9cd9e6acab77529bbe5
if not errorlevel 1 goto ok6
call :verify "dominio\red.py" 981f7bb451cbcc9a9d22ebf3cad25d0196efc3a033374008a15efec3e4b7dfc0
if not errorlevel 1 goto ok6
goto invalid
:ok6
call :verify "parche-RC4\RED.md" 31af773ecc105d17c2a1672644d878bffde2b887bdef9fa69fe0179902b2c30f
if errorlevel 1 goto invalid
if not exist "dominio\RED.md" goto ok7
call :verify "dominio\RED.md" 31af773ecc105d17c2a1672644d878bffde2b887bdef9fa69fe0179902b2c30f
if not errorlevel 1 goto ok7
call :verify "dominio\RED.md" f6b59c2673d2122ee5ff3d200044375bd9f53005f5625b69c5ee041c6212040d
if not errorlevel 1 goto ok7
goto invalid
:ok7
mkdir "%backup%" || goto failed
if not exist "frontend\src\Admin.tsx" goto absent0
copy /b "frontend\src\Admin.tsx" "%backup%\Admin.tsx" >nul || goto failed
fc.exe /b "frontend\src\Admin.tsx" "%backup%\Admin.tsx" >nul || goto failed
:absent0
if not exist "frontend\vite.student.config.mjs" goto absent1
copy /b "frontend\vite.student.config.mjs" "%backup%\vite.student.config.mjs" >nul || goto failed
fc.exe /b "frontend\vite.student.config.mjs" "%backup%\vite.student.config.mjs" >nul || goto failed
:absent1
if not exist "frontend\public\red.html" goto absent2
copy /b "frontend\public\red.html" "%backup%\red.html" >nul || goto failed
fc.exe /b "frontend\public\red.html" "%backup%\red.html" >nul || goto failed
:absent2
if not exist "Red-y-acceso.bat" goto absent3
copy /b "Red-y-acceso.bat" "%backup%\Red-y-acceso.bat" >nul || goto failed
fc.exe /b "Red-y-acceso.bat" "%backup%\Red-y-acceso.bat" >nul || goto failed
:absent3
if not exist "dominio\dominio.py" goto absent4
copy /b "dominio\dominio.py" "%backup%\dominio.py" >nul || goto failed
fc.exe /b "dominio\dominio.py" "%backup%\dominio.py" >nul || goto failed
:absent4
if not exist "dominio\comprobar.py" goto absent5
copy /b "dominio\comprobar.py" "%backup%\comprobar.py" >nul || goto failed
fc.exe /b "dominio\comprobar.py" "%backup%\comprobar.py" >nul || goto failed
:absent5
if not exist "dominio\red.py" goto absent6
copy /b "dominio\red.py" "%backup%\red.py" >nul || goto failed
fc.exe /b "dominio\red.py" "%backup%\red.py" >nul || goto failed
:absent6
if not exist "dominio\RED.md" goto absent7
copy /b "dominio\RED.md" "%backup%\RED.md" >nul || goto failed
fc.exe /b "dominio\RED.md" "%backup%\RED.md" >nul || goto failed
:absent7
if not exist "dominio" mkdir "dominio"
if not exist "frontend\public" mkdir "frontend\public"
copy /b /y "parche-RC4\Admin.tsx" "frontend\src\Admin.tsx" >nul || goto restore
fc.exe /b "parche-RC4\Admin.tsx" "frontend\src\Admin.tsx" >nul || goto restore
copy /b /y "parche-RC4\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul || goto restore
fc.exe /b "parche-RC4\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul || goto restore
copy /b /y "parche-RC4\red.html" "frontend\public\red.html" >nul || goto restore
fc.exe /b "parche-RC4\red.html" "frontend\public\red.html" >nul || goto restore
copy /b /y "parche-RC4\Red-y-acceso.bat" "Red-y-acceso.bat" >nul || goto restore
fc.exe /b "parche-RC4\Red-y-acceso.bat" "Red-y-acceso.bat" >nul || goto restore
copy /b /y "parche-RC4\dominio.py" "dominio\dominio.py" >nul || goto restore
fc.exe /b "parche-RC4\dominio.py" "dominio\dominio.py" >nul || goto restore
copy /b /y "parche-RC4\comprobar.py" "dominio\comprobar.py" >nul || goto restore
fc.exe /b "parche-RC4\comprobar.py" "dominio\comprobar.py" >nul || goto restore
copy /b /y "parche-RC4\red.py" "dominio\red.py" >nul || goto restore
fc.exe /b "parche-RC4\red.py" "dominio\red.py" >nul || goto restore
copy /b /y "parche-RC4\RED.md" "dominio\RED.md" >nul || goto restore
fc.exe /b "parche-RC4\RED.md" "dominio\RED.md" >nul || goto restore
echo Actualizacion completada. Respaldo en %backup%
echo Abre de nuevo el mismo lanzador que antes. Usa Ctrl+F5 en el navegador.
popd
pause
exit /b 0
:verify
certutil.exe -hashfile "%~1" SHA256 | findstr.exe /I /X /C:"%~2" >nul
exit /b %errorlevel%
:location
echo Extrae todo el ZIP junto a Probar.bat.
goto stop
:invalid
echo El parche esta incompleto o los archivos no coinciden. Sin cambios.
goto stop
:restore
echo Fallo de escritura. Se intenta recuperar la copia.
if not exist "%backup%\Admin.tsx" goto missing0
copy /b /y "%backup%\Admin.tsx" "frontend\src\Admin.tsx" >nul || echo Revisa la copia de frontend\src\Admin.tsx
goto next0
:missing0
if not exist "frontend\src\Admin.tsx" goto next0
fc.exe /b "parche-RC4\Admin.tsx" "frontend\src\Admin.tsx" >nul && del /q "frontend\src\Admin.tsx"
if exist "frontend\src\Admin.tsx" echo Revisa frontend\src\Admin.tsx
:next0
if not exist "%backup%\vite.student.config.mjs" goto missing1
copy /b /y "%backup%\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul || echo Revisa la copia de frontend\vite.student.config.mjs
goto next1
:missing1
if not exist "frontend\vite.student.config.mjs" goto next1
fc.exe /b "parche-RC4\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul && del /q "frontend\vite.student.config.mjs"
if exist "frontend\vite.student.config.mjs" echo Revisa frontend\vite.student.config.mjs
:next1
if not exist "%backup%\red.html" goto missing2
copy /b /y "%backup%\red.html" "frontend\public\red.html" >nul || echo Revisa la copia de frontend\public\red.html
goto next2
:missing2
if not exist "frontend\public\red.html" goto next2
fc.exe /b "parche-RC4\red.html" "frontend\public\red.html" >nul && del /q "frontend\public\red.html"
if exist "frontend\public\red.html" echo Revisa frontend\public\red.html
:next2
if not exist "%backup%\Red-y-acceso.bat" goto missing3
copy /b /y "%backup%\Red-y-acceso.bat" "Red-y-acceso.bat" >nul || echo Revisa la copia de Red-y-acceso.bat
goto next3
:missing3
if not exist "Red-y-acceso.bat" goto next3
fc.exe /b "parche-RC4\Red-y-acceso.bat" "Red-y-acceso.bat" >nul && del /q "Red-y-acceso.bat"
if exist "Red-y-acceso.bat" echo Revisa Red-y-acceso.bat
:next3
if not exist "%backup%\dominio.py" goto missing4
copy /b /y "%backup%\dominio.py" "dominio\dominio.py" >nul || echo Revisa la copia de dominio\dominio.py
goto next4
:missing4
if not exist "dominio\dominio.py" goto next4
fc.exe /b "parche-RC4\dominio.py" "dominio\dominio.py" >nul && del /q "dominio\dominio.py"
if exist "dominio\dominio.py" echo Revisa dominio\dominio.py
:next4
if not exist "%backup%\comprobar.py" goto missing5
copy /b /y "%backup%\comprobar.py" "dominio\comprobar.py" >nul || echo Revisa la copia de dominio\comprobar.py
goto next5
:missing5
if not exist "dominio\comprobar.py" goto next5
fc.exe /b "parche-RC4\comprobar.py" "dominio\comprobar.py" >nul && del /q "dominio\comprobar.py"
if exist "dominio\comprobar.py" echo Revisa dominio\comprobar.py
:next5
if not exist "%backup%\red.py" goto missing6
copy /b /y "%backup%\red.py" "dominio\red.py" >nul || echo Revisa la copia de dominio\red.py
goto next6
:missing6
if not exist "dominio\red.py" goto next6
fc.exe /b "parche-RC4\red.py" "dominio\red.py" >nul && del /q "dominio\red.py"
if exist "dominio\red.py" echo Revisa dominio\red.py
:next6
if not exist "%backup%\RED.md" goto missing7
copy /b /y "%backup%\RED.md" "dominio\RED.md" >nul || echo Revisa la copia de dominio\RED.md
goto next7
:missing7
if not exist "dominio\RED.md" goto next7
fc.exe /b "parche-RC4\RED.md" "dominio\RED.md" >nul && del /q "dominio\RED.md"
if exist "dominio\RED.md" echo Revisa dominio\RED.md
:next7
:failed
echo Actualizacion incompleta. Revisa los archivos y el respaldo %backup%.
:stop
popd
pause
exit /b 1
