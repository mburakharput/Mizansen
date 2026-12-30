@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo Mizansen - gercek CLIP ONNX modeli dogrulama
echo Gercek fotograflar, arsivler ve veritabani islenmez.
echo.
py -3 scripts\verify_clip_model.py
if errorlevel 1 (
  echo.
  echo MODEL DOGRULAMASI BASARISIZ. Yukaridaki aciklamayi kontrol edin.
) else (
  echo.
  echo MODEL DOGRULAMASI BASARILI.
)
echo.
pause
