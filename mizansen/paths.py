"""Bundled resources and persistent user data have separate roots."""
import os
import sys
from pathlib import Path

RESOURCE_DIR = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent)).resolve()

def get_base_dir():
    override = os.environ.get('MIZANSEN_DATA_DIR') or os.environ.get('ZAMORA_DATA_DIR')
    if override:
        return Path(override).expanduser().resolve()
    if not getattr(sys, 'frozen', False):
        return Path(__file__).resolve().parent.parent
    exe_dir = Path(sys.executable).resolve().parent
    if (exe_dir / 'portable.flag').is_file():
        return exe_dir / 'data'
    if (exe_dir / 'fotoarsiv.db').is_file():
        return exe_dir
    for candidate in (exe_dir, exe_dir.parent, exe_dir.parent.parent):
        if (candidate / 'main.py').is_file() and (candidate / 'mizansen' / 'app.py').is_file():
            return candidate
    if (exe_dir.parent / 'fotoarsiv.db').is_file():
        raise RuntimeError('Eski dist veritabanı bulundu. Mizansen.bat ile açın veya '
                           'ZAMORA_DATA_DIR ile kullanılacak veri klasörünü belirtin.')
    local = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData' / 'Local')))
    legacy = local / 'Zamora'
    return legacy if (legacy / 'fotoarsiv.db').is_file() else local / 'Mizansen'

BASE = get_base_dir()
BASE.mkdir(parents=True, exist_ok=True)
