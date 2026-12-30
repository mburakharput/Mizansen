"""Private, archive-scoped face references and resumable CPU matching."""
import hashlib
import io
import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

from .paths import BASE, RESOURCE_DIR
DB=BASE/'face_profiles.db'
MODELS=RESOURCE_DIR/'models'/'faces'
ROLES={'self':'Kendim', 'spouse':'Eşim', 'mother':'Anne', 'father':'Baba', 'child':'Çocuk', 'sibling':'Kardeş', 'relative':'Akraba', 'family':'Ailem', 'friends':'Arkadaşlar'}
VERSION='sface-v1'
_lock=threading.RLock()
_model=None

@contextmanager
def database():
    db=sqlite3.connect(DB,timeout=30)
    db.row_factory=sqlite3.Row
    try:
        db.execute('CREATE TABLE IF NOT EXISTS samples(archive TEXT,person TEXT,role TEXT,hash TEXT,vector TEXT,PRIMARY KEY(archive,hash))')
        db.execute('CREATE TABLE IF NOT EXISTS faces(key TEXT PRIMARY KEY,data TEXT)')
        with db: yield db
    finally: db.close()

def profiles(archive):
    if not DB.exists(): return []
    with database() as db:
        return [dict(r) for r in db.execute('SELECT * FROM samples WHERE archive=?',(str(archive),))]

def forget(archive,person):
    with database() as db:
        db.execute('DELETE FROM samples WHERE archive=? AND person=?',(str(archive),person))
    # Withdraw previous automatic suggestions immediately; manual choices survive.
    from . import content_engine as engine
    for item in engine.all_items(archive):
        if item['state']=='active' and not item['reviewed'] and item['model'].startswith('sface|'):
            item.update(label='review',labels=['review'],confidence=0,reason='Kişi kayıtları değişti; yüzleri yeniden eşleştirin.')
            engine.save_item(item)


def rename_person(archive, old_person, new_name):
    """Rename one private face profile, never changing its group or photos.

    This is an explicit user action. Existing manually approved labels survive.
    """
    if archive is None:
        raise ValueError('Tek bir arşiv seçin.')
    if not isinstance(old_person,str) or not old_person:
        raise ValueError('Kişi kaydı seçin.')
    if not isinstance(new_name,str):
        raise ValueError('Geçerli bir isim girin.')
    name=new_name.strip()
    if not name or len(name)>60 or any(ord(ch)<32 for ch in name) or ':' in name:
        raise ValueError('İsim 1-60 karakter olmalı ve kontrol karakteri içeremez.')
    if not DB.exists():
        raise ValueError('Kişi kaydı bulunamadı.')
    with database() as db:
        existing=db.execute('SELECT person,role FROM samples WHERE archive=?',(str(archive),)).fetchall()
        matching=[row for row in existing if row['person']==old_person]
        if not matching:
            raise ValueError('Bu arşivde kişi kaydı bulunamadı.')
        roles={row['role'] for row in matching}
        if len(roles)!=1 or next(iter(roles)) not in ('family','friends'):
            raise ValueError('Yalnızca aile veya arkadaş kişi isimleri değiştirilebilir.')
        role=next(iter(roles))
        new_person=role+':'+name
        if any(row['person'].casefold()==new_person.casefold() and row['person']!=old_person
               for row in existing):
            raise ValueError('Bu isimde bir kişi zaten kayıtlı.')
        if new_person==old_person:
            return 0
        result=db.execute('UPDATE samples SET person=? WHERE archive=? AND person=?',
                          (new_person,str(archive),old_person))
        changed=result.rowcount
    # Revoke only unreviewed automatic face decisions after changing references.
    from . import content_engine as engine
    for item in engine.all_items(archive):
        if (item.get('state')=='active' and not item.get('reviewed')
                and str(item.get('model') or '').startswith('sface|')):
            updated=dict(item)
            updated.update(label='review',labels=['review'],confidence=0,
                           reason='Kişi kaydı değişti; yüzleri yeniden eşleştirin.')
            engine.save_item(updated)
    return changed


class FaceModel:
    def __init__(self):
        import cv2
        self.cv=cv2
        cv2.setNumThreads(4)
        self.detector=cv2.FaceDetectorYN.create(str(MODELS/'face_detection_yunet_2023mar.onnx'),'',(320,320),0.9,0.3,5000)
        self.recognizer=cv2.FaceRecognizerSF.create(str(MODELS/'face_recognition_sface_2021dec.onnx'),'')

    def extract(self,source):
        if isinstance(source,bytes): source=io.BytesIO(source)
        with Image.open(source) as image:
            if image.width*image.height>50_000_000:
                raise ValueError('Görsel boyutu yüz analizi sınırını aşıyor.')
            image=ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((1280,1280),Image.Resampling.LANCZOS)
            frame=np.ascontiguousarray(np.asarray(image)[:,:,::-1])
        self.detector.setInputSize((frame.shape[1],frame.shape[0]))
        _,detected=self.detector.detect(frame)
        result=[]
        for face in ([] if detected is None else detected):
            small=min(face[2],face[3])<40
            vector=self.recognizer.feature(self.recognizer.alignCrop(frame,face)).reshape(-1)
            vector=vector/max(float(np.linalg.norm(vector)),1e-8)
            result.append({'vector':vector.tolist(),'small':bool(small)})
        return result

def extract(source):
    global _model
    with _lock:
        if _model is None: _model=FaceModel()
        return _model.extract(source)

def enroll(archive,person,role,paths,cancel=None,progress=None):
    if role not in ROLES or not str(person).strip(): raise ValueError('Kişi ve grubu seçilmelidir.')
    if role in ('self','spouse','mother','father','child','sibling','relative'): person=role
    result={'added':0,'errors':[]}
    for path in paths:
        if cancel and cancel.is_set(): break
        try:
            if progress: progress('Örnek yüz inceleniyor: '+Path(path).name)
            data=Path(path).read_bytes()
            faces=extract(data)
            if len(faces)!=1 or faces[0]['small']:
                raise ValueError('Tam olarak bir kişinin yüzünün net göründüğü fotoğraf seçin.')
            vector=faces[0]['vector']
            previous=profiles(archive)
            same=[r for r in previous if r['person']==person]
            if same and max(np.dot(vector,json.loads(r['vector'])) for r in same)<.45:
                raise ValueError('Örnek mevcut kişiyle yeterince eşleşmedi; daha net bir fotoğraf seçin.')
            if any(r['person']!=person and np.dot(vector,json.loads(r['vector']))>=.5 for r in previous):
                raise ValueError('Bu yüz başka bir kişiye kayıtlı; önce kişi kaydını kontrol edin.')
            digest=hashlib.sha256(data).hexdigest()
            with database() as db:
                cursor=db.execute('INSERT OR IGNORE INTO samples VALUES(?,?,?,?,?)',(str(archive),person,role,digest,json.dumps(vector)))
                result['added']+=cursor.rowcount
        except Exception as exc: result['errors'].append(Path(path).name+': '+str(exc))
    return result

def match(faces,samples):
    """Never infer an identity from gender, clothes, or a relationship label."""
    if not faces: return None
    roles=[]
    for face in faces:
        if face['small']: return ('review',0,'Yüz çok küçük; kişi incelemesi gerekiyor.')
        scores={}
        for row in samples:
            score=float(np.dot(face['vector'],json.loads(row['vector'])))
            person=row['person']
            if person not in scores or score>scores[person][0]: scores[person]=(score,row['role'])
        ranked=sorted(scores.values(),reverse=True)
        if not ranked or ranked[0][0]<.35:
            roles.append('unknown'); continue
        if ranked[0][0]<.5 or (len(ranked)>1 and ranked[0][0]-ranked[1][0]<.08):
            return ('review',0,'Kişi eşleşmesi belirsiz; inceleyin.')
        roles.append(ranked[0][1])
    if 'unknown' in roles: label='other_people'
    elif len(roles)==1 and roles[0] in ('self','spouse','mother','father','child','sibling','relative'): label=roles[0]
    elif len(roles)==2 and set(roles)=={'self','spouse'}: label='couple'
    elif any(r in ('mother','father','child','sibling','relative','family') for r in roles) and 'friends' in roles: label='mixed'
    elif any(r in ('mother','father','child','sibling','relative','family') for r in roles): label='family'
    elif 'friends' in roles: label='friends'
    else: label='review'
    return (label,0,'Tanıtılan yüz örnekleriyle yerel eşleştirme; onayınızı bekliyor.')

def image_bytes(row,stamp,service,cancel):
    from . import content_engine as engine
    if row['kind']=='local':
        if engine.local_stamp(row)!=stamp: raise ValueError('Dosya değişti; içerik analizini güncelleyin.')
        data=Path(row['source']).read_bytes()
        if engine.local_stamp(row)!=stamp: raise ValueError('Dosya okuma sırasında değişti.')
        return data
    from googleapiclient.http import MediaIoBaseDownload
    if stamp['size']>25*1024*1024: raise ValueError('Drive görseli 25 MB sınırını aşıyor.')
    if engine.drive_stamp(service,row)!=stamp: raise ValueError('Drive dosyası değişti; içerik analizini güncelleyin.')
    stream=io.BytesIO()
    download=MediaIoBaseDownload(stream,service.files().get_media(fileId=row['id']),chunksize=256*1024)
    done=False
    while not done:
        if cancel.is_set(): return None
        _,done=download.next_chunk()
        if stream.tell()>25*1024*1024: raise ValueError('İndirme sınırı aşıldı.')
    if engine.drive_stamp(service,row)!=stamp: raise ValueError('Drive dosyası okuma sırasında değişti.')
    return stream.getvalue()

def identify(archive=None,cancel=None,progress=None,service=None,archive_ids=None):
    from . import content_engine as engine
    cancel=cancel or threading.Event()
    result={'matched':0,'skipped':0,'errors':[],'cancelled':False,'series':0}
    profile_cache={}
    checked=[]
    candidates=[r for r in engine.all_items(archive) if r['state']=='active' and (not r['reviewed'] or r['label'] in ('people','self','spouse')) and r['label'] in ('people','review','other_people','self','spouse','couple','family','friends','mixed')]
    if archive_ids is not None: candidates=[item for item in candidates if item["payload"]["archive_id"] in archive_ids]
    for index,item in enumerate(candidates):
        if cancel.is_set(): result['cancelled']=True; break
        row=item['payload']
        if row['archive_id'] not in profile_cache:
            profile_cache[row['archive_id']]=profiles(row['archive_id'])
        samples=profile_cache[row['archive_id']]
        if not samples or not item['stamp']:
            if not samples and not item['reviewed'] and item['model'].startswith('sface|'):
                item.update(label='review',labels=['review'],confidence=0,reason='Kişi kayıtları silindi; yeniden inceleyin.')
                engine.save_item(item)
            result['skipped']+=1; continue
        if progress: progress(f"{index+1}/{len(candidates)} · Yüz eşleştiriliyor: {row['name']}")
        try:
            key=hashlib.sha256((VERSION+item['uid']+json.dumps(item['stamp'],sort_keys=True)).encode()).hexdigest()
            with database() as db: cached=db.execute('SELECT data FROM faces WHERE key=?',(key,)).fetchone()
            if cached:
                if row['kind']=='local':
                    if engine.local_stamp(row)!=item['stamp']: raise ValueError('Dosya değişti; içerik analizini güncelleyin.')
                else:
                    if service is None:
                        from .drive_auth import connect
                        service,_=connect()
                    if engine.drive_stamp(service,row)!=item['stamp']: raise ValueError('Drive dosyası değişti; içerik analizini güncelleyin.')
                faces=json.loads(cached['data'])
            else:
                if row['kind']=='google_drive' and service is None:
                    from .drive_auth import connect
                    service,_=connect()
                data=image_bytes(row,item['stamp'],service,cancel)
                if data is None: result['cancelled']=True; break
                faces=extract(data)
                with database() as db: db.execute('INSERT OR REPLACE INTO faces VALUES(?,?)',(key,json.dumps(faces)))
            decision=match(faces,samples)
            if item['reviewed'] and item['label'] in ('self','spouse'):
                # An explicit solo-person assignment is also independent evidence.
                # Never use a multi-face frame to infer a solo neighbour.
                if len(faces)<=1: checked.append((item,faces))
                result['skipped']+=1
                continue
            if not decision:
                decision=('review',0,'Yüz bulunamadı; kişi grubunu belirlemek için inceleyin.')
            label,confidence,reason=decision
            item.update(label=label,labels=['people',label] if label in engine.PERSON_GROUPS else [label],confidence=confidence,reason=reason,model='sface|'+VERSION,reviewed=False)
            engine.save_item(item)
            checked.append((item,faces))
            result['matched']+=1
        except Exception as exc: result['errors'].append(row['name']+': '+str(exc))
    if not cancel.is_set():
        from .photo_series import suggest
        result['series']=suggest(checked,cancel,progress)
    if cancel.is_set(): result['cancelled']=True
    return result
