@echo off
setlocal EnableExtensions
cd /d "%~dp0.."
set "QT_QPA_PLATFORM=offscreen"
set "PYTHONUTF8=1"
set "LOG=mizansen-test-sonuc.txt"
echo ===========================================
echo  MIZANSEN - TAM TEST KONTROLU
echo ===========================================
echo Calisma klasoru: %CD%
echo Sonuc dosyasi: %LOG%
echo.
where py >nul 2>&1
if not errorlevel 1 (
    set "RUNNER=py -3"
) else (
    where python >nul 2>&1
    if errorlevel 1 (
        echo HATA: Python 3 bulunamadi.
        goto :failed
    )
    set "RUNNER=python"
)
echo Python kontrol ediliyor...
%RUNNER% --version
if errorlevel 1 goto :failed
echo.
echo Testler basliyor. Testler bitene kadar bu pencere acik kalacak.
echo Bu islem genellikle birkac saniyeden daha uzun surer.
echo.
echo [Test baslangici: %DATE% %TIME%] > "%LOG%"
%RUNNER% -m unittest discover -s tests -v >> "%LOG%" 2>&1
set "RESULT=%ERRORLEVEL%"
echo.
echo =============== SONUC ================
findstr /C:"Ran " /C:"FAILED " /C:"OK" "%LOG%"
if errorlevel 1 echo Test ozeti bulunamadi. Tam hata kaydi: %LOG%
echo.
if not "%RESULT%"=="0" (
    echo TESTLER BASARISIZ. Ayrintilar %LOG% icinde.
    echo Hata basliklari:
    findstr /B /C:"FAIL:" /C:"ERROR:" "%LOG%"
) else (
    echo TUM TESTLER BASARILI.
)
echo.
echo Raporu Not Defteri ile acmak icin bir tusa basin.
pause >nul
notepad "%LOG%"
exit /b %RESULT%
:failed
echo Test baslatilamadi. Python kurulumunu kontrol edin.
pause
exit /b 1
