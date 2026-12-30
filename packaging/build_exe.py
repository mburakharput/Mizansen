"""Build executable package for Mizansen using PyInstaller."""
import os
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

def build():
    print("=" * 60)
    print("  Mizansen Windows Executable Derleme Başlatılıyor...")
    print("=" * 60)

    # Sanal ortam python ve pyinstaller tespiti
    venv_pyinstaller = BASE_DIR / '.venv' / 'Scripts' / 'pyinstaller.exe'
    pyinstaller_cmd = str(venv_pyinstaller) if venv_pyinstaller.exists() else 'pyinstaller'

    spec_file = BASE_DIR / 'packaging' / 'Mizansen.spec'
    if not spec_file.exists():
        print(f"HATA: {spec_file} bulunamadı!")
        sys.exit(1)

    cmd = [pyinstaller_cmd, '--noconfirm', '--clean', str(spec_file)]
    print(f"Çalıştırılan komut: {' '.join(cmd)}\n")

    try:
        result = subprocess.run(cmd, cwd=str(BASE_DIR))
        if result.returncode == 0:
            exe_path = BASE_DIR / 'dist' / 'Mizansen' / 'Mizansen.exe'
            print("\n" + "=" * 60)
            print("  TEBRİKLER! Derleme başarıyla tamamlandı.")
            print(f"  EXE Konumu: {exe_path}")
            print("=" * 60)
        else:
            print(f"\nDerleme hata kodu ile sonlandı: {result.returncode}")
            sys.exit(result.returncode)
    except Exception as exc:
        print(f"Beklenmeyen hata: {exc}")
        sys.exit(1)

if __name__ == '__main__':
    build()
