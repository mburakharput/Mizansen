# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parent
block_cipher = None

datas = [
    (str(ROOT / 'mizansen/assets'), 'mizansen/assets'),
    (str(ROOT / 'models'), 'models'),
]
if (ROOT / 'tools').is_dir():
    datas.append((str(ROOT / 'tools'), 'tools'))

try:
    import PySide6
    _tr_dir = Path(PySide6.__file__).resolve().parent / 'translations'
    for _qm in ('qtbase_tr.qm', 'qt_tr.qm'):
        if (_tr_dir / _qm).is_file():
            datas.append((str(_tr_dir / _qm), 'translations'))
except Exception:
    pass

hiddenimports = [
    'PySide6.QtMultimedia',
    'PySide6.QtMultimediaWidgets',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'onnxruntime',
    'tokenizers',
    'cv2',
    'PIL',
    'PIL.Image',
    'PIL.ImageOps',
    'sqlite3',
    'send2trash',
    'googleapiclient',
    'google.auth',
    'google_auth_oauthlib',
    'google_auth_httplib2',
]
hiddenimports += collect_submodules('mizansen')

a = Analysis(
    [str(ROOT / 'main.py')],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'scipy', 'IPython'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
# Resolve Windows ICU against the operating system. PATH may contain Poppler's
# incompatible ICU, which the dependency scanner otherwise collects for Qt.
import os
from pathlib import Path
from PyInstaller.config import CONF
a.binaries = [entry for entry in a.binaries
              if Path(entry[0]).name.lower() not in {'icuuc.dll', 'icuin.dll'}]
# Compile our own modules from their current sources, bypassing stale analysis
# bytecode from a previous source snapshot.
cache = dict(CONF['code_cache'].get(id(a.pure), {}))
for module, source, kind in a.pure:
    if module == 'mizansen' or module.startswith('mizansen.'):
        cache[module] = compile(Path(source).read_text(encoding='utf-8'), str(source), 'exec')
CONF['code_cache'][id(a.pure)] = cache
pyz = PYZ(a.pure, name=str(Path(CONF['workpath']) / 'Mizansen-current.pyz'))

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Mizansen',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / 'mizansen/assets/mizansen.ico'),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Mizansen',
)
