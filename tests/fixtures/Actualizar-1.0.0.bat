@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "Probar.bat" goto location
if not exist "scripts\Start-Local.cmd" goto location
echo Deten el simulador y las pasarelas antes de continuar.
choice /c SN /m "Actualizar RC3 o RC4 a 1.0.0"
if errorlevel 2 goto stop
if not errorlevel 1 goto stop
set "prefix=respaldo-1.0.0-%RANDOM%-%RANDOM%"
set "backup=%prefix%"
set /a serial=0 >nul
:unique
if not exist "%backup%" goto available
set /a serial+=1 >nul
set "backup=%prefix%-%serial%"
goto unique
:available
call :verify "parche-1.0.0\Admin.tsx" 7612c9bac1b2deac5a6b9e8845570c8408e8ecb92d91c4c1820ee47c4d4a4deb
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
call :verify "parche-1.0.0\vite.student.config.mjs" 0dc6268fb8ef709f34b953104f96544fbf5ceea3d7e5c542193c6f98a76f8c3c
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
call :verify "parche-1.0.0\red.html" e308c31763775352dd018e515ba35786a9e899345fa8da3a9221e9802520c937
if errorlevel 1 goto invalid
if not exist "frontend\public\red.html" goto ok2
call :verify "frontend\public\red.html" d02568ba7154e25eab7f2417521d50acf59a27f4406ecb27f2e4c07e5bfd1041
if not errorlevel 1 goto ok2
call :verify "frontend\public\red.html" e308c31763775352dd018e515ba35786a9e899345fa8da3a9221e9802520c937
if not errorlevel 1 goto ok2
goto invalid
:ok2
call :verify "parche-1.0.0\Red-y-acceso.bat" c28fd7db1e5813ea3f7b86c46047bbd62b345f7cc0d98807696ecb2066051730
if errorlevel 1 goto invalid
if not exist "Red-y-acceso.bat" goto ok3
call :verify "Red-y-acceso.bat" c28fd7db1e5813ea3f7b86c46047bbd62b345f7cc0d98807696ecb2066051730
if not errorlevel 1 goto ok3
goto invalid
:ok3
call :verify "parche-1.0.0\dominio.py" ada5bb351284565d36e1116c44c2cb4069fb6f9cc2f69930957832742bb38cd4
if errorlevel 1 goto invalid
if not exist "dominio\dominio.py" goto ok4
call :verify "dominio\dominio.py" 0d5d22ca737ac916c85eec9ff140e69f12e272a0767c84f43d600915dee9519c
if not errorlevel 1 goto ok4
call :verify "dominio\dominio.py" ada5bb351284565d36e1116c44c2cb4069fb6f9cc2f69930957832742bb38cd4
if not errorlevel 1 goto ok4
goto invalid
:ok4
call :verify "parche-1.0.0\comprobar.py" 3dee7622eeaa547dca2f94fc095f72cec9bca13b295f157fdb69ebc312a29690
if errorlevel 1 goto invalid
if not exist "dominio\comprobar.py" goto ok5
call :verify "dominio\comprobar.py" 3dee7622eeaa547dca2f94fc095f72cec9bca13b295f157fdb69ebc312a29690
if not errorlevel 1 goto ok5
call :verify "dominio\comprobar.py" b0f27bce5497d63520560a68218c02506c7d2c5c9adf34515d0eb7c98c447d66
if not errorlevel 1 goto ok5
goto invalid
:ok5
call :verify "parche-1.0.0\red.py" 932393ad122084571a37b74b14937ca1e7c37467c784d9cd9e6acab77529bbe5
if errorlevel 1 goto invalid
if not exist "dominio\red.py" goto ok6
call :verify "dominio\red.py" 932393ad122084571a37b74b14937ca1e7c37467c784d9cd9e6acab77529bbe5
if not errorlevel 1 goto ok6
call :verify "dominio\red.py" 981f7bb451cbcc9a9d22ebf3cad25d0196efc3a033374008a15efec3e4b7dfc0
if not errorlevel 1 goto ok6
goto invalid
:ok6
call :verify "parche-1.0.0\RED.md" 4bd0c84799b14107368f03eb4c7d151994752c595083def5e45883330be09542
if errorlevel 1 goto invalid
if not exist "dominio\RED.md" goto ok7
call :verify "dominio\RED.md" 31af773ecc105d17c2a1672644d878bffde2b887bdef9fa69fe0179902b2c30f
if not errorlevel 1 goto ok7
call :verify "dominio\RED.md" 6cebb205b1a885ab96082f3b9efa4c226480ce748c65265f715914c96069ed2c
if not errorlevel 1 goto ok7
call :verify "dominio\RED.md" 4bd0c84799b14107368f03eb4c7d151994752c595083def5e45883330be09542
if not errorlevel 1 goto ok7
call :verify "dominio\RED.md" 8900de0baec22bdf1398850891e59d1bdfb7e82b958464893998a53e5bc2af4f
if not errorlevel 1 goto ok7
call :verify "dominio\RED.md" d7d5a7e98bdd6b1e31c13013c75dad3e445773be2915bd38523ffb0450bdcbb7
if not errorlevel 1 goto ok7
call :verify "dominio\RED.md" f6b59c2673d2122ee5ff3d200044375bd9f53005f5625b69c5ee041c6212040d
if not errorlevel 1 goto ok7
goto invalid
:ok7
call :verify "parche-1.0.0\Campaigns.tsx" d698921df38047ea1f17c34b03f6db4cee57d90dda3a8cfc7340fcd5f2678069
if errorlevel 1 goto invalid
call :verify "frontend\src\Campaigns.tsx" 44111dc5411016ee87747b7fd4806aedb54fdc4f2cc8cbc0f24f7632f77e7fa1
if not errorlevel 1 goto ok8
call :verify "frontend\src\Campaigns.tsx" 54f40f550c7a0436900dfb06ab64b467c225adf50ce5f26183f3f4e49a745594
if not errorlevel 1 goto ok8
call :verify "frontend\src\Campaigns.tsx" 653fef5362861f05e2d92f19951f2788dd4ed87d43683e243f69aa8ac3b1e57e
if not errorlevel 1 goto ok8
call :verify "frontend\src\Campaigns.tsx" d698921df38047ea1f17c34b03f6db4cee57d90dda3a8cfc7340fcd5f2678069
if not errorlevel 1 goto ok8
goto invalid
:ok8
call :verify "parche-1.0.0\Teacher.tsx" f723c243b6f158b439bbdda48efb096249ee9f0c704866e372b20a255a147c7b
if errorlevel 1 goto invalid
call :verify "frontend\src\Teacher.tsx" 5388083cf8a910f5d38b60079522ae12463231074d6d9abd5954fb468b89d9f7
if not errorlevel 1 goto ok9
call :verify "frontend\src\Teacher.tsx" 6bbfc670c484424ddb32477b2abca71c4a754657d7262c7c568e47908c5ede31
if not errorlevel 1 goto ok9
call :verify "frontend\src\Teacher.tsx" 9a01de162eef56a67183f1089dcce3f93e46a1d48e79e36c7bb56e306ef21f0a
if not errorlevel 1 goto ok9
call :verify "frontend\src\Teacher.tsx" f723c243b6f158b439bbdda48efb096249ee9f0c704866e372b20a255a147c7b
if not errorlevel 1 goto ok9
goto invalid
:ok9
call :verify "parche-1.0.0\TaskBar.tsx" 78421adff6f09af1863723726ed85142bf6bbc597b09a49fbe52567a8b842a84
if errorlevel 1 goto invalid
call :verify "frontend\src\TaskBar.tsx" 066f07dff6cee17e6ed96a68417d1c63dd923f782f358362693e51e1b3a1037b
if not errorlevel 1 goto ok10
call :verify "frontend\src\TaskBar.tsx" 6e91f1ae82650ac4a65046639e587b493ce17733246e01d6aa7f4dc0f194ed6b
if not errorlevel 1 goto ok10
call :verify "frontend\src\TaskBar.tsx" 78421adff6f09af1863723726ed85142bf6bbc597b09a49fbe52567a8b842a84
if not errorlevel 1 goto ok10
call :verify "frontend\src\TaskBar.tsx" 7ddeaf1aca40e8edcfca4e6082a6e6293b3a8acf8d534d757bc8ef8468d9c7e8
if not errorlevel 1 goto ok10
goto invalid
:ok10
call :verify "parche-1.0.0\QuestionBank.tsx" 0ec5008ba92df968492b2be5a5c57dcb78a622b7ac784317c90053c8843132c7
if errorlevel 1 goto invalid
call :verify "frontend\src\QuestionBank.tsx" 0ec5008ba92df968492b2be5a5c57dcb78a622b7ac784317c90053c8843132c7
if not errorlevel 1 goto ok11
call :verify "frontend\src\QuestionBank.tsx" 8f1995e5faf7aac9d0d4494cf0ca1630bd6483d4dcfa96e718dcb67a0be6f196
if not errorlevel 1 goto ok11
call :verify "frontend\src\QuestionBank.tsx" a601db497c467e6e3f830ba9b1208105254a8f1471b6c4aab75c799f846eb440
if not errorlevel 1 goto ok11
call :verify "frontend\src\QuestionBank.tsx" ff4f85a85c4b1fa00cbe0d178d98c0b4727c7dfc72168025a6da95366df27dd6
if not errorlevel 1 goto ok11
goto invalid
:ok11
call :verify "parche-1.0.0\Supervision.tsx" 39ff38aad0c8ac520fc9ca33453f4e154cdd1f222cac2d4391f23e8282f1d253
if errorlevel 1 goto invalid
call :verify "frontend\src\Supervision.tsx" 171986dd5256569c060c79e5a56934a0d53f3b17139b5fe40978385ff15efb11
if not errorlevel 1 goto ok12
call :verify "frontend\src\Supervision.tsx" 39ff38aad0c8ac520fc9ca33453f4e154cdd1f222cac2d4391f23e8282f1d253
if not errorlevel 1 goto ok12
call :verify "frontend\src\Supervision.tsx" 4a9f4e6cc43278bd50098d6da5f7e1e9f3586b200a614e48b68bf3dfacf8ffe0
if not errorlevel 1 goto ok12
call :verify "frontend\src\Supervision.tsx" f680bd0fb9bc324778731ae31641614f0d315a37f3a469640bf8e74edef5d489
if not errorlevel 1 goto ok12
goto invalid
:ok12
call :verify "parche-1.0.0\TeachingHelp.tsx" 97adf36c0222847ad1974320666013c92002c734a40d9c7ed9531d344fe81133
if errorlevel 1 goto invalid
if not exist "frontend\src\TeachingHelp.tsx" goto ok13
call :verify "frontend\src\TeachingHelp.tsx" 4ca2eca2bd07b07bf3989b150b9dbdca9194dda6fb5d7cc9bd30cba922f1f1d4
if not errorlevel 1 goto ok13
call :verify "frontend\src\TeachingHelp.tsx" 97adf36c0222847ad1974320666013c92002c734a40d9c7ed9531d344fe81133
if not errorlevel 1 goto ok13
goto invalid
:ok13
call :verify "parche-1.0.0\teaching.css" 2835e1559166c37168e4691fb9e65360ca464a87eca3eceb28bab9014c4b78da
if errorlevel 1 goto invalid
if not exist "frontend\src\teaching.css" goto ok14
call :verify "frontend\src\teaching.css" 2835e1559166c37168e4691fb9e65360ca464a87eca3eceb28bab9014c4b78da
if not errorlevel 1 goto ok14
call :verify "frontend\src\teaching.css" a2565cd1a6c796ea658893b824259500bb12067ecb5faaac33def1effdafacd8
if not errorlevel 1 goto ok14
goto invalid
:ok14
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
if not exist "frontend\src\Campaigns.tsx" goto absent8
copy /b "frontend\src\Campaigns.tsx" "%backup%\Campaigns.tsx" >nul || goto failed
fc.exe /b "frontend\src\Campaigns.tsx" "%backup%\Campaigns.tsx" >nul || goto failed
:absent8
if not exist "frontend\src\Teacher.tsx" goto absent9
copy /b "frontend\src\Teacher.tsx" "%backup%\Teacher.tsx" >nul || goto failed
fc.exe /b "frontend\src\Teacher.tsx" "%backup%\Teacher.tsx" >nul || goto failed
:absent9
if not exist "frontend\src\TaskBar.tsx" goto absent10
copy /b "frontend\src\TaskBar.tsx" "%backup%\TaskBar.tsx" >nul || goto failed
fc.exe /b "frontend\src\TaskBar.tsx" "%backup%\TaskBar.tsx" >nul || goto failed
:absent10
if not exist "frontend\src\QuestionBank.tsx" goto absent11
copy /b "frontend\src\QuestionBank.tsx" "%backup%\QuestionBank.tsx" >nul || goto failed
fc.exe /b "frontend\src\QuestionBank.tsx" "%backup%\QuestionBank.tsx" >nul || goto failed
:absent11
if not exist "frontend\src\Supervision.tsx" goto absent12
copy /b "frontend\src\Supervision.tsx" "%backup%\Supervision.tsx" >nul || goto failed
fc.exe /b "frontend\src\Supervision.tsx" "%backup%\Supervision.tsx" >nul || goto failed
:absent12
if not exist "frontend\src\TeachingHelp.tsx" goto absent13
copy /b "frontend\src\TeachingHelp.tsx" "%backup%\TeachingHelp.tsx" >nul || goto failed
fc.exe /b "frontend\src\TeachingHelp.tsx" "%backup%\TeachingHelp.tsx" >nul || goto failed
:absent13
if not exist "frontend\src\teaching.css" goto absent14
copy /b "frontend\src\teaching.css" "%backup%\teaching.css" >nul || goto failed
fc.exe /b "frontend\src\teaching.css" "%backup%\teaching.css" >nul || goto failed
:absent14
if not exist "dominio" mkdir "dominio"
if not exist "frontend\public" mkdir "frontend\public"
copy /b /y "parche-1.0.0\Admin.tsx" "frontend\src\Admin.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\Admin.tsx" "frontend\src\Admin.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul || goto restore
fc.exe /b "parche-1.0.0\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul || goto restore
copy /b /y "parche-1.0.0\red.html" "frontend\public\red.html" >nul || goto restore
fc.exe /b "parche-1.0.0\red.html" "frontend\public\red.html" >nul || goto restore
copy /b /y "parche-1.0.0\Red-y-acceso.bat" "Red-y-acceso.bat" >nul || goto restore
fc.exe /b "parche-1.0.0\Red-y-acceso.bat" "Red-y-acceso.bat" >nul || goto restore
copy /b /y "parche-1.0.0\dominio.py" "dominio\dominio.py" >nul || goto restore
fc.exe /b "parche-1.0.0\dominio.py" "dominio\dominio.py" >nul || goto restore
copy /b /y "parche-1.0.0\comprobar.py" "dominio\comprobar.py" >nul || goto restore
fc.exe /b "parche-1.0.0\comprobar.py" "dominio\comprobar.py" >nul || goto restore
copy /b /y "parche-1.0.0\red.py" "dominio\red.py" >nul || goto restore
fc.exe /b "parche-1.0.0\red.py" "dominio\red.py" >nul || goto restore
copy /b /y "parche-1.0.0\RED.md" "dominio\RED.md" >nul || goto restore
fc.exe /b "parche-1.0.0\RED.md" "dominio\RED.md" >nul || goto restore
copy /b /y "parche-1.0.0\Campaigns.tsx" "frontend\src\Campaigns.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\Campaigns.tsx" "frontend\src\Campaigns.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\Teacher.tsx" "frontend\src\Teacher.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\Teacher.tsx" "frontend\src\Teacher.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\TaskBar.tsx" "frontend\src\TaskBar.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\TaskBar.tsx" "frontend\src\TaskBar.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\QuestionBank.tsx" "frontend\src\QuestionBank.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\QuestionBank.tsx" "frontend\src\QuestionBank.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\Supervision.tsx" "frontend\src\Supervision.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\Supervision.tsx" "frontend\src\Supervision.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\TeachingHelp.tsx" "frontend\src\TeachingHelp.tsx" >nul || goto restore
fc.exe /b "parche-1.0.0\TeachingHelp.tsx" "frontend\src\TeachingHelp.tsx" >nul || goto restore
copy /b /y "parche-1.0.0\teaching.css" "frontend\src\teaching.css" >nul || goto restore
fc.exe /b "parche-1.0.0\teaching.css" "frontend\src\teaching.css" >nul || goto restore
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
fc.exe /b "parche-1.0.0\Admin.tsx" "frontend\src\Admin.tsx" >nul && del /q "frontend\src\Admin.tsx"
if exist "frontend\src\Admin.tsx" echo Revisa frontend\src\Admin.tsx
:next0
if not exist "%backup%\vite.student.config.mjs" goto missing1
copy /b /y "%backup%\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul || echo Revisa la copia de frontend\vite.student.config.mjs
goto next1
:missing1
if not exist "frontend\vite.student.config.mjs" goto next1
fc.exe /b "parche-1.0.0\vite.student.config.mjs" "frontend\vite.student.config.mjs" >nul && del /q "frontend\vite.student.config.mjs"
if exist "frontend\vite.student.config.mjs" echo Revisa frontend\vite.student.config.mjs
:next1
if not exist "%backup%\red.html" goto missing2
copy /b /y "%backup%\red.html" "frontend\public\red.html" >nul || echo Revisa la copia de frontend\public\red.html
goto next2
:missing2
if not exist "frontend\public\red.html" goto next2
fc.exe /b "parche-1.0.0\red.html" "frontend\public\red.html" >nul && del /q "frontend\public\red.html"
if exist "frontend\public\red.html" echo Revisa frontend\public\red.html
:next2
if not exist "%backup%\Red-y-acceso.bat" goto missing3
copy /b /y "%backup%\Red-y-acceso.bat" "Red-y-acceso.bat" >nul || echo Revisa la copia de Red-y-acceso.bat
goto next3
:missing3
if not exist "Red-y-acceso.bat" goto next3
fc.exe /b "parche-1.0.0\Red-y-acceso.bat" "Red-y-acceso.bat" >nul && del /q "Red-y-acceso.bat"
if exist "Red-y-acceso.bat" echo Revisa Red-y-acceso.bat
:next3
if not exist "%backup%\dominio.py" goto missing4
copy /b /y "%backup%\dominio.py" "dominio\dominio.py" >nul || echo Revisa la copia de dominio\dominio.py
goto next4
:missing4
if not exist "dominio\dominio.py" goto next4
fc.exe /b "parche-1.0.0\dominio.py" "dominio\dominio.py" >nul && del /q "dominio\dominio.py"
if exist "dominio\dominio.py" echo Revisa dominio\dominio.py
:next4
if not exist "%backup%\comprobar.py" goto missing5
copy /b /y "%backup%\comprobar.py" "dominio\comprobar.py" >nul || echo Revisa la copia de dominio\comprobar.py
goto next5
:missing5
if not exist "dominio\comprobar.py" goto next5
fc.exe /b "parche-1.0.0\comprobar.py" "dominio\comprobar.py" >nul && del /q "dominio\comprobar.py"
if exist "dominio\comprobar.py" echo Revisa dominio\comprobar.py
:next5
if not exist "%backup%\red.py" goto missing6
copy /b /y "%backup%\red.py" "dominio\red.py" >nul || echo Revisa la copia de dominio\red.py
goto next6
:missing6
if not exist "dominio\red.py" goto next6
fc.exe /b "parche-1.0.0\red.py" "dominio\red.py" >nul && del /q "dominio\red.py"
if exist "dominio\red.py" echo Revisa dominio\red.py
:next6
if not exist "%backup%\RED.md" goto missing7
copy /b /y "%backup%\RED.md" "dominio\RED.md" >nul || echo Revisa la copia de dominio\RED.md
goto next7
:missing7
if not exist "dominio\RED.md" goto next7
fc.exe /b "parche-1.0.0\RED.md" "dominio\RED.md" >nul && del /q "dominio\RED.md"
if exist "dominio\RED.md" echo Revisa dominio\RED.md
:next7
if not exist "%backup%\Campaigns.tsx" goto missing8
copy /b /y "%backup%\Campaigns.tsx" "frontend\src\Campaigns.tsx" >nul || echo Revisa la copia de frontend\src\Campaigns.tsx
goto next8
:missing8
if not exist "frontend\src\Campaigns.tsx" goto next8
fc.exe /b "parche-1.0.0\Campaigns.tsx" "frontend\src\Campaigns.tsx" >nul && del /q "frontend\src\Campaigns.tsx"
if exist "frontend\src\Campaigns.tsx" echo Revisa frontend\src\Campaigns.tsx
:next8
if not exist "%backup%\Teacher.tsx" goto missing9
copy /b /y "%backup%\Teacher.tsx" "frontend\src\Teacher.tsx" >nul || echo Revisa la copia de frontend\src\Teacher.tsx
goto next9
:missing9
if not exist "frontend\src\Teacher.tsx" goto next9
fc.exe /b "parche-1.0.0\Teacher.tsx" "frontend\src\Teacher.tsx" >nul && del /q "frontend\src\Teacher.tsx"
if exist "frontend\src\Teacher.tsx" echo Revisa frontend\src\Teacher.tsx
:next9
if not exist "%backup%\TaskBar.tsx" goto missing10
copy /b /y "%backup%\TaskBar.tsx" "frontend\src\TaskBar.tsx" >nul || echo Revisa la copia de frontend\src\TaskBar.tsx
goto next10
:missing10
if not exist "frontend\src\TaskBar.tsx" goto next10
fc.exe /b "parche-1.0.0\TaskBar.tsx" "frontend\src\TaskBar.tsx" >nul && del /q "frontend\src\TaskBar.tsx"
if exist "frontend\src\TaskBar.tsx" echo Revisa frontend\src\TaskBar.tsx
:next10
if not exist "%backup%\QuestionBank.tsx" goto missing11
copy /b /y "%backup%\QuestionBank.tsx" "frontend\src\QuestionBank.tsx" >nul || echo Revisa la copia de frontend\src\QuestionBank.tsx
goto next11
:missing11
if not exist "frontend\src\QuestionBank.tsx" goto next11
fc.exe /b "parche-1.0.0\QuestionBank.tsx" "frontend\src\QuestionBank.tsx" >nul && del /q "frontend\src\QuestionBank.tsx"
if exist "frontend\src\QuestionBank.tsx" echo Revisa frontend\src\QuestionBank.tsx
:next11
if not exist "%backup%\Supervision.tsx" goto missing12
copy /b /y "%backup%\Supervision.tsx" "frontend\src\Supervision.tsx" >nul || echo Revisa la copia de frontend\src\Supervision.tsx
goto next12
:missing12
if not exist "frontend\src\Supervision.tsx" goto next12
fc.exe /b "parche-1.0.0\Supervision.tsx" "frontend\src\Supervision.tsx" >nul && del /q "frontend\src\Supervision.tsx"
if exist "frontend\src\Supervision.tsx" echo Revisa frontend\src\Supervision.tsx
:next12
if not exist "%backup%\TeachingHelp.tsx" goto missing13
copy /b /y "%backup%\TeachingHelp.tsx" "frontend\src\TeachingHelp.tsx" >nul || echo Revisa la copia de frontend\src\TeachingHelp.tsx
goto next13
:missing13
if not exist "frontend\src\TeachingHelp.tsx" goto next13
fc.exe /b "parche-1.0.0\TeachingHelp.tsx" "frontend\src\TeachingHelp.tsx" >nul && del /q "frontend\src\TeachingHelp.tsx"
if exist "frontend\src\TeachingHelp.tsx" echo Revisa frontend\src\TeachingHelp.tsx
:next13
if not exist "%backup%\teaching.css" goto missing14
copy /b /y "%backup%\teaching.css" "frontend\src\teaching.css" >nul || echo Revisa la copia de frontend\src\teaching.css
goto next14
:missing14
if not exist "frontend\src\teaching.css" goto next14
fc.exe /b "parche-1.0.0\teaching.css" "frontend\src\teaching.css" >nul && del /q "frontend\src\teaching.css"
if exist "frontend\src\teaching.css" echo Revisa frontend\src\teaching.css
:next14
:failed
echo Actualizacion incompleta. Revisa los archivos y el respaldo %backup%.
:stop
popd
pause
exit /b 1
