from .month_folders import MONTHS, relocated
"""Reviewable in-place photo filing with a durable journal and guarded undo."""
import hashlib
import json
import os
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager, closing
from collections import Counter
from datetime import datetime, date
from pathlib import Path, PurePosixPath
from . import database
from .dosya_adi_tarih import capture_day, find_filename_date

from .paths import BASE
REPORTS = BASE / 'Raporlar' / 'Tasnif'
DRIVE_SCOPE = 'https://www.googleapis.com/auth/drive'


@contextmanager
def catalog():
    db=database.connect()
    try:
        with db:
            yield db
    finally:
        db.close()


def safe_name(value):
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(value)).strip(' .')
    if not value:
        return 'Genel'
    if value.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}:
        value = '_' + value
    return value[:100].rstrip(' .')


def valid_date(value):
    day = capture_day(value)
    return day if day and 1900 <= day.year <= date.today().year else None


def folder_event(folder, root):
    leaf = str(folder).replace('\\','/').rstrip('/').split('/')[-1]
    root_leaf = str(root).replace('\\','/').rstrip('/').split('/')[-1]
    if leaf == root_leaf or re.fullmatch(r'[\d\s_.-]+',leaf or ''):
        return 'Genel'
    return safe_name(leaf)


def table_exists(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone() is not None


def load_photos(archive_id=None):
    """Use archive identity and configured Drive root; never mix imported cloud rows into local files."""
    result=[]
    with catalog() as db:
        archives=db.execute('SELECT id,name,kind,location FROM archives ORDER BY id').fetchall()
        date_rows=db.execute('SELECT archive_id,drive_id,approved_date,reviewed_at FROM date_reviews').fetchall() if table_exists(db,'date_reviews') else []
        dates={(r[0],r[1]):r[2] for r in date_rows}
        review_times={(r[0],r[1]):r[3] for r in date_rows}
        years=dict(((r[0],r[1]),r[2]) for r in db.execute('SELECT archive_id,drive_id,approved_year FROM year_reviews')) if table_exists(db,'year_reviews') else {}
        for aid,name,kind,root in archives:
            if archive_id is not None and aid != archive_id:
                continue
            if kind=='local':
                rows=db.execute("SELECT id,filename,path,capture_date,date_source,size FROM media WHERE archive_id=? AND media_type='Fotoğraf'",(aid,)).fetchall()
                for mid,filename,path,raw,origin,size in rows:
                    result.append(dict(uid=f'local:{aid}:{mid}',archive_id=aid,archive_name=name,kind='local',root=root,id=mid,name=filename,source=path,folder=str(Path(path).parent),metadata=raw if origin in ('EXIF','Manuel tasnif onayı') else '',date_origin=origin or '',original_capture=raw,approved='',approved_year=None,size=size))
            elif kind=='google_drive':
                setting=db.execute('SELECT root_folder_id FROM archive_settings WHERE archive_id=?',(aid,)).fetchone()
                if not setting:
                    continue
                root_id=setting[0]
                info=db.execute('SELECT full_path FROM drive_folders WHERE archive_id=? AND drive_id=?',(aid,root_id)).fetchone()
                root_path=info[0] if info and info[0] else name
                rows=db.execute('''WITH RECURSIVE subtree(id) AS (
                    SELECT ? UNION SELECT f.drive_id FROM drive_folders f JOIN subtree s ON f.parent_id=s.id WHERE f.archive_id=?)
                    SELECT drive_id,name,parent_id,folder_path,capture_time,size,modified_time FROM drive_media
                    WHERE archive_id=? AND mime_type LIKE 'image/%' AND parent_id IN (SELECT id FROM subtree)''',(root_id,aid,aid)).fetchall()
                for fid,filename,parent,folder,raw,size,modified in rows:
                    result.append(dict(uid=f'drive:{aid}:{fid}',archive_id=aid,archive_name=name,kind='google_drive',root=root_path,root_id=root_id,id=fid,name=filename,source='gdrive://'+fid,parent=parent,folder=folder or root_path,metadata=raw or '',date_origin='Drive çekim bilgisi',approved=dates.get((aid,fid),''),approved_reviewed_at=review_times.get((aid,fid),''),approved_year=years.get((aid,fid)),size=size or 0,modified=modified or ''))
    from .content_engine import filter_hidden
    return filter_hidden(result)


def decide_date(row):
    approved=valid_date(row.get('approved'))
    if approved:
        return approved.isoformat(),'Onaylı tarih','Hazır'
    known=valid_date(row.get('metadata'))
    filename,confidence=find_filename_date(row['name'])
    proposed=filename.date() if filename else None
    ay=row.get('approved_year')
    if ay is not None:
        try:
            year=int(ay)
        except (ValueError,TypeError):
            year=0
        if 1900 <= year <= date.today().year:
            if known and known.year==year and (not proposed or proposed==known):
                return known.isoformat(),'Onaylı yıl + çekim bilgisi','Hazır'
            return str(year),'Yıl onaylı; ay bilinmiyor','İncele'
    if known and proposed and known!=proposed:
        return known.isoformat(),f'Çekim bilgisi {known}; dosya adı {proposed}','Çelişkili'
    date_folder=row['folder']
    # Only selected archive folders provide date evidence; enclosing backup or
    # installation directories can contain unrelated years.
    if row.get('kind')=='local' and row.get('root'):
        try: date_folder=str(Path(date_folder).relative_to(Path(row['root']).parent))
        except ValueError: date_folder=''
    folder_years={int(y) for y in re.findall(r'(?<!\d)((?:19|20)\d{2})(?!\d)', date_folder) if 1900<=int(y)<=date.today().year}
    candidate=known or proposed
    if candidate and folder_years and candidate.year not in folder_years:
        return candidate.isoformat(),'Klasör yılıyla çelişiyor','Çelişkili'
    if known:
        return known.isoformat(),row.get('date_origin') or 'Çekim bilgisi','Hazır'
    if proposed:
        return proposed.isoformat(),'Dosya adından öneri','Öneri'
    if len(folder_years)==1:
        return str(next(iter(folder_years))),'Klasörden yıl önerisi; ay bilinmiyor','İncele'
    return '', 'Güvenilir çekim tarihi bulunamadı','Belirsiz'


def set_target(row):
    value=row.get('chosen_date','')
    day=valid_date(value)
    year=value if re.fullmatch(r'(19|20)\d{2}',value or '') else None
    parts=[str(day.year) if day else year or 'Tarihi Belirsiz', MONTHS[day.month-1] if day else 'Ayı Belirsiz',row['event']]
    if row.get('content_group'):
        parts.insert(0,safe_name(row['content_group']))
    row['relative']='/'.join(parts+[row['target_name']])
    row['target']=str(Path(row['root']).joinpath(*parts,row['target_name'])) if row['kind']=='local' else row['root'].rstrip('/')+'/'+row['relative']
    current=str(row['source'] if row['kind']=='local' else row['folder'].rstrip('/')+'/'+row['name']).replace('\\','/').casefold()
    row['already']=current==row['target'].replace('\\','/').casefold()
    if row['already']:
        row['status']='Zaten düzenli'
        row['selected']=False


def build_plan(archive_id=None,archive_ids=None):
    rows=load_photos(archive_id)
    if archive_ids is not None: rows=[row for row in rows if row["archive_id"] in archive_ids]
    from .content_engine import classification_map, GROUPS
    content=classification_map()
    for row in rows:
        chosen,reason,status=decide_date(row)
        row.update(chosen_date=chosen,reason=reason,status=status,selected=status=='Hazır',event=folder_event(row['folder'],row['root']),target_name=safe_name(row['name']))
        if row['kind']=='local':
            try:
                p=Path(row['source'])
                if p.is_symlink() or not p.resolve().is_relative_to(Path(row['root']).resolve()):
                    raise ValueError('Kaynak arşiv kökü dışında veya bağlantı')
                stat=p.stat()
                row['fingerprint']=[stat.st_size,stat.st_mtime_ns]
                if row['size'] and stat.st_size!=row['size']:
                    row.update(status='Kaynak değişmiş',selected=False,reason='Dosya boyutu katalogla farklı; yeniden tarayın')
            except (OSError,ValueError):
                row.update(status='Erişilemiyor',selected=False,reason='Dosya/disk erişilemiyor veya arşiv dışında')
        category=content.get(row['uid'])
        if category and (row['kind']!='local' or row.get('fingerprint')==[category['stamp'].get('size'),category['stamp'].get('mtime_ns')]):
            row['content_group']=GROUPS[category['label']]
            if not category['reviewed'] and row['status']=='Hazır':
                row.update(status='Öneri',selected=False,reason=row['reason']+' · İçerik grubu model önerisi')
        set_target(row)
    # Reserve names case-insensitively across the whole plan and current catalog.
    occupied={(r['archive_id'],str(r['source'] if r['kind']=='local' else r['folder'].rstrip('/')+'/'+r['name']).replace('\\','/').casefold()):r['uid'] for r in rows}
    for row in rows:
        key=(row['archive_id'],row['target'].replace('\\','/').casefold())
        if key in occupied and occupied[key]!=row['uid']:
            name=Path(row['target_name'])
            row['target_name']=safe_name(name.stem[:65]+'__'+hashlib.sha256(row['uid'].encode()).hexdigest()[:10]+name.suffix)
            set_target(row)
            key=(row['archive_id'],row['target'].replace('\\','/').casefold())
        occupied[key]=row['uid']
    return {'version':1,'id':uuid.uuid4().hex,'created':datetime.now().isoformat(timespec='seconds'),'rows':rows}


def approve_date(row, value):
    day=valid_date(value)
    if not day or str(value)!=day.isoformat():
        raise ValueError('Tarihi YYYY-AA-GG biçiminde girin (örnek: 2024-06-15).')
    row.update(chosen_date=day.isoformat(),reason='Bu planda kullanıcı tarafından onaylandı',status='Hazır',selected=True)
    set_target(row)


def save_plan(plan, directory=None):
    directory=Path(directory or REPORTS)
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/('plan_'+plan['id']+'.json')
    with path.open('x',encoding='utf-8') as f:
        json.dump(plan,f,ensure_ascii=False,indent=2)
    return path


def hash_file(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as f:
        while chunk:=f.read(1024*1024):
            digest.update(chunk)
    return digest.hexdigest()


class Journal:
    def __init__(self,path):
        self.path=Path(path)
        if self.path.exists():
            data=self.path.read_bytes()
            if data and not data.endswith(b'\n'):
                start=data.rfind(b'\n')+1
                try:
                    json.loads(data[start:].decode('utf-8'))
                except (ValueError,UnicodeError):
                    fragment=self.path.with_name(self.path.name+'.partial_'+uuid.uuid4().hex)
                    fragment.write_bytes(data[start:])
                    with self.path.open('r+b') as f:
                        f.truncate(start)
                        f.flush()
                        os.fsync(f.fileno())
                else:
                    with self.path.open('ab') as f:
                        f.write(b'\n')
                        f.flush()
                        os.fsync(f.fileno())
    def append(self,event):
        with self.path.open('a',encoding='utf-8') as f:
            f.write(json.dumps(event,ensure_ascii=False)+'\n')
            f.flush()
            os.fsync(f.fileno())


def read_journal(path):
    text=Path(path).read_text(encoding='utf-8',errors='replace')
    lines=text.splitlines()
    events=[]
    for index,line in enumerate(lines):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            if index==len(lines)-1 and not text.endswith('\n'):
                break  # A crash may leave the final line incomplete; prior fsynced intents remain usable.
            raise
    return events


def connect_write():
    # Preview credentials remain separate and read-only.
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    token=BASE/'token_tasnif.json'
    creds=Credentials.from_authorized_user_file(str(token),[DRIVE_SCOPE]) if token.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid or not creds.has_scopes([DRIVE_SCOPE]):
        creds=InstalledAppFlow.from_client_secrets_file(str(BASE/'credentials.json'),[DRIVE_SCOPE]).run_local_server(port=0,timeout_seconds=180)
    token.write_text(creds.to_json(),encoding='utf-8')
    import httplib2
    import google_auth_httplib2
    http=google_auth_httplib2.AuthorizedHttp(creds,http=httplib2.Http(timeout=30))
    return build('drive','v3',http=http,cache_discovery=False)


def drive_children(service,parent,name):
    escaped=name.replace('\\','\\\\').replace("'","\\'")
    token=None
    found=[]
    while True:
        response=service.files().list(q=f"'{parent}' in parents and name = '{escaped}' and trashed = false",fields='nextPageToken,files(id,name,mimeType)',pageToken=token,pageSize=1000,supportsAllDrives=True,includeItemsFromAllDrives=True).execute()
        found.extend(response.get('files',[]))
        token=response.get('nextPageToken')
        if not token:
            return found


def drive_folder(service,row,parts,cache,journal):
    parent=row['root_id']
    path=row['root'].rstrip('/')
    for part in parts:
        key=(parent,part)
        path+='/'+part
        if key in cache:
            parent=cache[key]
            continue
        found=drive_children(service,parent,part)
        if len(found)>1 or (found and found[0]['mimeType']!='application/vnd.google-apps.folder'):
            raise ValueError('Hedef klasör adı çakışıyor: '+path)
        if found:
            fid=found[0]['id']
        else:
            fid=service.files().create(body={'name':part,'mimeType':'application/vnd.google-apps.folder','parents':[parent]},fields='id',supportsAllDrives=True).execute()['id']
            journal.append({'type':'folder_created','id':fid,'path':path})
        with catalog() as db:
            db.execute('INSERT INTO drive_folders(archive_id,drive_id,name,parent_id,full_path) VALUES(?,?,?,?,?) ON CONFLICT(archive_id,drive_id) DO UPDATE SET full_path=excluded.full_path,parent_id=excluded.parent_id',(row['archive_id'],fid,part,parent,path))
        cache[key]=fid
        parent=fid
    return parent


def local_paths(row):
    root=Path(row['root']).resolve()
    source=Path(row['source'])
    relative=PurePosixPath(row['relative'])
    if relative.is_absolute() or any(p in ('..','.') for p in relative.parts):
        raise ValueError('Geçersiz hedef yolu')
    target=root.joinpath(*relative.parts)
    source=relocated(source)
    target=relocated(target)
    row['source']=str(source)
    row['target']=str(target)
    row['relative']=target.relative_to(root).as_posix()
    if not source.resolve().is_relative_to(root) or not target.resolve().is_relative_to(root):
        raise ValueError('İşlem arşiv kökü dışına çıkıyor')
    if source.is_symlink() or any(p.is_symlink() for p in target.parents if p!=root.parent):
        raise ValueError('Bağlantı/junction yolu işlenmedi')
    if os.name=='nt' and (source.is_junction() or any(p.is_junction() for p in target.parents if p.exists())):
        raise ValueError('Junction yolu işlenmedi')
    return source,target


def update_catalog(row,undo=False):
    with catalog() as db:
        if row['kind']=='local':
            db.execute('UPDATE media SET path=?,filename=? WHERE archive_id=? AND id=?',
                       (row['source'] if undo else row['target'], row['name'] if undo else row['target_name'],row['archive_id'],row['id']))
            if row['reason']=='Bu planda kullanıcı tarafından onaylandı':
                db.execute('UPDATE media SET capture_date=?,date_source=? WHERE archive_id=? AND id=?',
                           (row.get('original_capture') if undo else row['chosen_date'],row.get('date_origin','') if undo else 'Manuel tasnif onayı',row['archive_id'],row['id']))
        else:
            db.execute('UPDATE drive_media SET parent_id=?,folder_path=?,name=? WHERE archive_id=? AND drive_id=?',
                       (row['parent'] if undo else row['new_parent'],row['folder'] if undo else row['target'].rsplit('/',1)[0],row['name'] if undo else row['target_name'],row['archive_id'],row['id']))
            if row['reason']=='Bu planda kullanıcı tarafından onaylandı':
                db.execute('CREATE TABLE IF NOT EXISTS date_reviews (archive_id INTEGER NOT NULL,drive_id TEXT NOT NULL,approved_date TEXT NOT NULL,reviewed_at TEXT NOT NULL,PRIMARY KEY(archive_id,drive_id))')
                if undo and not row.get('approved'):
                    db.execute('DELETE FROM date_reviews WHERE archive_id=? AND drive_id=?',(row['archive_id'],row['id']))
                else:
                    db.execute('INSERT INTO date_reviews VALUES(?,?,?,?) ON CONFLICT(archive_id,drive_id) DO UPDATE SET approved_date=excluded.approved_date,reviewed_at=excluded.reviewed_at',
                               (row['archive_id'],row['id'],row['approved'] if undo else row['chosen_date'],row.get('approved_reviewed_at','') if undo else datetime.now().isoformat(timespec='seconds')))

    from .content_engine import relocate_item
    relocate_item(row,undo)


def execute_plan(plan,cancel=None,progress=None,service=None,report_dir=None):
    cancel=cancel or threading.Event()
    selected=[r for r in plan['rows'] if r.get('selected') and not r.get('already')]
    if any(r['status'] not in ('Hazır','Öneri') or not valid_date(r['chosen_date']) for r in selected):
        raise ValueError('Belirsiz veya çelişkili tarihler önce onaylanmalı.')
    if not selected:
        raise ValueError('İşlenecek fotoğraf seçilmedi.')
    targets=[(r['archive_id'],r['target'].replace('\\','/').casefold()) for r in selected]
    if len(set(targets))!=len(targets):
        raise ValueError('Planda aynı hedefe giden dosyalar var. Etkinlik klasörünü değiştirin veya çakışanları seçimden çıkarın.')
    directory=Path(report_dir or REPORTS)
    directory.mkdir(parents=True,exist_ok=True)
    path=save_plan(plan,directory)
    log=Journal(path.with_suffix('.jsonl'))
    # Consistent database backup before any real move.
    with closing(sqlite3.connect(database.DB_PATH)) as src, closing(sqlite3.connect(path.with_suffix('.db'))) as dst:
        src.backup(dst)
    log.append({'type':'start','plan':path.name,'count':len(selected)})
    if not cancel.is_set() and any(r['kind']=='google_drive' for r in selected) and service is None:
        service=connect_write()
    cache={}
    result={'moved':0,'failed':0,'cancelled':False,'journal':str(log.path),'errors':[]}
    for index,original in enumerate(selected):
        if cancel.is_set():
            result['cancelled']=True
            break
        row=dict(original)
        moved=False
        intent=False
        try:
            if row['kind']=='local':
                source,target=local_paths(row)
                row['target']=str(target)
                stat=source.stat()
                if [stat.st_size,stat.st_mtime_ns]!=row.get('fingerprint'):
                    raise ValueError('Kaynak plan oluşturulduktan sonra değişti')
                if target.exists():
                    raise FileExistsError('Hedefte dosya var; üzerine yazılmadı')
                row['sha256']=hash_file(source)
                target.parent.mkdir(parents=True,exist_ok=True)
                # Check resolved containment again after directory creation.
                local_paths(row)
                log.append({'type':'intent','row':row})
                intent=True
                if os.name=='nt':
                    os.rename(source,target)  # Windows rename refuses an existing destination.
                else:
                    os.link(source,target)
                    source.unlink()
                moved=True
            else:
                live=service.files().get(fileId=row['id'],fields='id,name,parents,size,modifiedTime,trashed,md5Checksum',supportsAllDrives=True).execute()
                if live.get('trashed') or live.get('parents')!=[row['parent']] or live['name']!=row['name']:
                    raise ValueError('Drive kaydı plan sonrası taşınmış/değişmiş')
                if row.get('modified') and live.get('modifiedTime')!=row['modified']:
                    raise ValueError('Drive dosyası plan sonrası değişmiş')
                if int(live.get('size',0))!=row['size']:
                    raise ValueError('Drive dosya boyutu değişmiş')
                row['checksum']=live.get('md5Checksum')
                row['new_parent']=drive_folder(service,row,PurePosixPath(row['relative']).parts[:-1],cache,log)
                if drive_children(service,row['new_parent'],row['target_name']):
                    raise FileExistsError('Drive hedefinde aynı ad var; dosya taşınmadı')
                log.append({'type':'intent','row':row})
                intent=True
                moved_info=service.files().update(fileId=row['id'],body={'name':row['target_name']},addParents=row['new_parent'],removeParents=row['parent'],fields='id,parents,name,modifiedTime',supportsAllDrives=True).execute()
                row['new_modified']=moved_info.get('modifiedTime',row.get('modified',''))
                moved=True
            log.append({'type':'moved','row':row})
            update_catalog(row)
            log.append({'type':'done','uid':row['uid']})
            result['moved']+=1
        except Exception as exc:
            message=f"{row['name']}: {exc}"
            result['failed']+=1
            result['errors'].append(message)
            log.append({'type':'error','uid':row['uid'],'message':str(exc),'moved':moved})
            if intent:
                # Stop on a journal/catalog error; recovery uses the intent/moved record.
                result['cancelled']=True
                break
        if progress:
            progress(f"{index+1}/{len(selected)} · {row['name']}")
    log.append({'type':'finish',**result})
    return result


def undo_run(journal_path,cancel=None,progress=None,service=None):
    """Restore only files from this run, never overwrite a file at its old location."""
    cancel=cancel or threading.Event()
    path=Path(journal_path)
    events=read_journal(path)
    # Include intents to recover a crash between the remote/filesystem move and logging.
    rows={e['row']['uid']:e['row'] for e in events if e['type'] in ('intent','moved')}
    undone={e['uid'] for e in events if e['type']=='undone'}
    log=Journal(path)
    result={'restored':0,'failed':0,'cancelled':False,'journal':str(path),'errors':[]}
    for uid,row in reversed(list(rows.items())):
        if uid in undone:
            continue
        if cancel.is_set():
            result['cancelled']=True
            break
        try:
            if row['kind']=='local':
                source,target=local_paths(row)
                if source.exists() and not target.exists():
                    if hash_file(source)!=row['sha256']:
                        raise ValueError('Eski konumdaki dosya değişmiş')
                else:
                    if source.exists():
                        raise FileExistsError('Eski konumda dosya var; üzerine yazılmadı')
                    if hash_file(target)!=row['sha256']:
                        raise ValueError('Tasnif edilen dosya değişmiş; geri alınmadı')
                    source.parent.mkdir(parents=True,exist_ok=True)
                    if os.name=='nt':
                        os.rename(target,source)
                    else:
                        os.link(target,source)
                        target.unlink()
            else:
                if service is None:
                    service=connect_write()
                live=service.files().get(fileId=row['id'],fields='parents,name,md5Checksum,trashed',supportsAllDrives=True).execute()
                if live.get('trashed') or (row.get('checksum') and live.get('md5Checksum')!=row['checksum']):
                    raise ValueError('Drive dosyası değişmiş; geri alınmadı')
                if live.get('parents')==[row['parent']] and live['name']==row['name']:
                    pass
                else:
                    if live.get('parents')!=[row['new_parent']] or live['name']!=row['target_name']:
                        raise ValueError('Drive dosyasının konumu değişmiş; geri alınmadı')
                    collisions=drive_children(service,row['parent'],row['name'])
                    if any(f['id']!=row['id'] for f in collisions):
                        raise FileExistsError('Eski Drive konumunda aynı ad var')
                    service.files().update(fileId=row['id'],body={'name':row['name']},addParents=row['parent'],removeParents=row['new_parent'],fields='id',supportsAllDrives=True).execute()
            update_catalog(row,undo=True)
            log.append({'type':'undone','uid':uid})
            result['restored']+=1
        except Exception as exc:
            result['failed']+=1
            result['errors'].append(f"{row['name']}: {exc}")
            log.append({'type':'undo_error','uid':uid,'message':str(exc)})
        if progress:
            progress(f"Geri alınan: {result['restored']} · {row['name']}")
    log.append({'type':'undo_finish',**result})
    return result
