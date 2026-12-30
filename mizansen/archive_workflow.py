"""Completed folders are hidden, not deleted. Originals always stay at source."""
import hashlib
import json
import os
from pathlib import Path
from . import sorting_engine as engine
from .scanner import PHOTO_EXT

from .paths import BASE
STATE=BASE/'archive_workflow.json'

def saved():
    if not STATE.exists(): return {}
    return json.loads(STATE.read_text(encoding='utf-8'))

def inventory(archive,rows,cancel):
    aid,name,kind,location=archive
    details=[]
    if kind=='local':
        root=Path(location)
        if not root.is_dir(): raise OSError('Kaynak klasöre erişilemiyor')
        def fail(error): raise error
        for folder,dirs,files in os.walk(root,followlinks=False,onerror=fail):
            if cancel.is_set(): raise InterruptedError('İptal edildi')
            dirs[:]=[d for d in dirs if d not in ('.mizansen_cop_kutusu', '.zamora_cop_kutusu')]
            retained=[]
            for directory in dirs:
                child=Path(folder)/directory
                if child.is_symlink() or (os.name=='nt' and child.is_junction()):
                    raise OSError('Bağlantı klasörleri tamamlandı sayılmadı')
                retained.append(directory)
            dirs[:]=retained
            for filename in files:
                path=Path(folder)/filename
                if path.suffix.lower() not in PHOTO_EXT: continue
                if path.is_symlink(): raise OSError('Bağlantı dosyası tamamlandı sayılmadı')
                stat=path.stat()
                details.append((str(path.resolve()).casefold(),stat.st_size,stat.st_mtime_ns))
    else:
        details=[(r['source'],r['folder'],r.get('size'),r.get('modified')) for r in rows]
    value=json.dumps([location,sorted(details),sorted((r['uid'],r['source'],r.get('modified',''),r.get('size')) for r in rows)],ensure_ascii=False)
    return hashlib.sha256(value.encode()).hexdigest(),{r[0] for r in details}

def inspect(archives,cancel):
    plan=engine.build_plan()
    manual=saved()
    result={}
    for archive in archives:
        if cancel.is_set(): break
        aid,name,kind,location=archive
        rows=[r for r in plan['rows'] if r['archive_id']==aid]
        try:
            signature,actual=inventory(archive,rows,cancel)
            known={str(Path(r['source']).resolve()).casefold() for r in rows} if kind=='local' else actual
            extra=bool(actual-known)
            complete=bool(rows) and all(r.get('already') for r in rows) and not extra
            if kind=='local':
                complete=complete and known.issubset(actual) and all(not r.get('size') or r.get('fingerprint',[None])[0]==r['size'] for r in rows)
            explicit=manual.get(str(aid))==signature
            result[aid]={'done':complete or explicit,'signature':signature,'unscanned':extra,'count':len(rows)}
        except InterruptedError: break
        except (OSError,ValueError): result[aid]={'done':False,'unavailable':True}
    return result

def mark_finished(archive,cancel):
    rows=engine.load_photos(archive[0])
    signature,_=inventory(archive,rows,cancel)
    if cancel.is_set(): return
    data=saved();data[str(archive[0])]=signature
    temporary=STATE.with_suffix('.tmp')
    with temporary.open('w',encoding='utf-8') as handle:
        json.dump(data,handle);handle.flush();os.fsync(handle.fileno())
    os.replace(temporary,STATE)

def visible(archives,status,show_completed=False):
    return [a for a in archives if show_completed or not status.get(a[0],{}).get('done',False)]
