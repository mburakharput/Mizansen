"""Turkish month names and compatibility with renamed legacy folders."""
import json
from pathlib import Path

MONTHS=('Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık')
from .paths import BASE
MANIFEST=BASE/'Raporlar'/'ay_klasorleri.json'

def relocated(value):
    path=Path(value)
    if not MANIFEST.exists(): return path
    data=json.loads(MANIFEST.read_text(encoding='utf-8'))
    for move in data['moves']:
        old,new=Path(move['old']),Path(move['new'])
        if new.is_dir() and not old.exists() and path.is_relative_to(old):
            return new/path.relative_to(old)
    return path
