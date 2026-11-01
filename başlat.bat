@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
  py -3 main.py
) else (
  where python >nul 2>&1
  if %errorlevel% neq 0 (
    echo Python bulunamadi. Python 3 yukleyin.
    pause
    exit /b 1
  )
  python main.py
)
if %errorlevel% neq 0 (
  echo.
  echo Mizansen baslatilamadi. Yukaridaki hata mesajini paylasin.
  pause
)
endlocal
