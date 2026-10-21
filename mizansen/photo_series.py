"""Reviewable single-person suggestions from nearby, independently matched frames."""
import hashlib
import json
import re
from bisect import bisect_left,bisect_right
from datetime import datetime,timedelta
from pathlib import Path
import numpy as np

MAX_SECONDS=120
MIN_SIMILARITY=.90
BURST_SECONDS=30
BURST_SIMILARITY=.88

def capture_time(row):
    """Require an actual clock time; never use file modification/import times."""
    name=re.search(r'(?<!\d)(20\d{6})[_-](\d{6})(?!\d)',row.get('name',''))
    filename=None
    if name:
        try: filename=datetime.strptime(''.join(name.groups()),'%Y%m%d%H%M%S')
        except ValueError: pass
    raw=row.get('metadata') or ''
    metadata=None
    if re.match(r'^\d{4}[-:]\d{2}[-:]\d{2}[ T]\d{2}:\d{2}:\d{2}',raw):
        try: metadata=datetime.fromisoformat(raw.replace('Z','+00:00'))
        except ValueError:
            try: metadata=datetime.strptime(raw[:19],'%Y:%m:%d %H:%M:%S')
            except ValueError: pass
    if metadata and filename:
        if metadata.date()!=filename.date(): return None
        if metadata.tzinfo is None and abs((metadata-filename).total_seconds())>300: return None
    return metadata or filename

def bucket(row,when):
    folder=row.get('parent') if row['kind']=='google_drive' else row.get('folder','').replace('\\','/').casefold()
    return row['archive_id'],row['kind'],folder,when.date(),str(when.tzinfo)

def compatible(target_faces,anchor_faces):
    if len(target_faces)>1: return False
    if target_faces and anchor_faces:
        # A visible incompatible face must not inherit the neighbour's identity.
        return float(np.dot(target_faces[0]['vector'],anchor_faces[0]['vector']))>=.35
    return True

def scene(item):
    from . import faces
    from .fast_vision import get_classifier
    path=Path(item.get('thumbnail') or '')
    if not path.is_file(): return None
    data=path.read_bytes()
    key=hashlib.sha256(b'clip-scene-v1'+data).hexdigest()
    with faces.database() as db:
        db.execute('CREATE TABLE IF NOT EXISTS scenes(key TEXT PRIMARY KEY,vector TEXT)')
        row=db.execute('SELECT vector FROM scenes WHERE key=?',(key,)).fetchone()
    if row: return np.asarray(json.loads(row['vector']),dtype=np.float32)
    vector=get_classifier().embed(data)
    with faces.database() as db: db.execute('INSERT OR REPLACE INTO scenes VALUES(?,?)',(key,json.dumps(vector.tolist())))
    return vector

def suggest(checked,cancel,progress=None,embed=None):
    """Input images have already passed source-stamp validation in faces.identify.

    Freeze direct anchors before suggesting: derived frames can never propagate.
    No couple/family inference from surroundings or an extra unidentified face.
    """
    from . import content_engine as engine
    embed=embed or scene
    anchors={}
    targets=[]
    for item,detected in checked:
        when=capture_time(item['payload'])
        if when is None: continue
        independent=item['reviewed'] or not item.get('model','').startswith('sface|series')
        usable_face=(len(detected)==1 and not detected[0]['small']) or (item['reviewed'] and len(detected)<=1)
        if item['label'] in ('self','spouse') and independent and usable_face:
            anchors.setdefault(bucket(item['payload'],when),[]).append((when,item,detected))
        elif item['label']=='review' and not item['reviewed'] and len(detected)<=1:
            targets.append((when,item,detected))
    for rows in anchors.values(): rows.sort(key=lambda entry:entry[0])
    vectors={}
    def vector(item):
        if item['uid'] not in vectors: vectors[item['uid']]=embed(item)
        return vectors[item['uid']]
    count=0
    for when,item,detected in targets:
        if cancel.is_set(): break
        rows=anchors.get(bucket(item['payload'],when),[])
        if not rows: continue
        clocks=[r[0] for r in rows]
        nearby=rows[bisect_left(clocks,when-timedelta(seconds=MAX_SECONDS)):bisect_right(clocks,when+timedelta(seconds=MAX_SECONDS))]
        if not nearby: continue
        if progress: progress('Çekim serisi karşılaştırılıyor: '+item['payload']['name'])
        try:
            target_vector=vector(item)
            if target_vector is None: continue
            eligible=[]
            for anchor_time,anchor,anchor_faces in nearby:
                if cancel.is_set(): break
                anchor_vector=vector(anchor)
                if anchor_vector is None: continue
                similarity=float(np.dot(target_vector,anchor_vector))
                seconds=abs((when-anchor_time).total_seconds())
                threshold=BURST_SIMILARITY if seconds<=BURST_SECONDS else MIN_SIMILARITY
                if similarity>=threshold:
                    eligible.append((similarity,anchor,anchor_faces,anchor_time))
            # Even an incompatible face is a conflicting scene anchor: do not
            # filter it out and accidentally choose a different person's label.
            if not eligible or len({a[1]['label'] for a in eligible})!=1: continue
            best=max(eligible,key=lambda a:a[0])
            similarity,anchor,anchor_faces,anchor_time=best
            if not compatible(detected,anchor_faces): continue
            if cancel.is_set(): break
            label=anchor['label']
            seconds=int(abs((when-anchor_time).total_seconds()))
            item.update(label=label,labels=['people',label],reviewed=False,confidence=0,
                model='sface|series-v1',reason=f"Çekim serisi önerisi; yüz kimliği doğrulanmadı. Dayanak: {anchor['payload']['name']} · {seconds} sn yakınlık · görsel benzerlik {similarity:.2f}. Onayınızı bekliyor.")
            engine.save_item(item)
            count+=1
        except (OSError,ValueError,RuntimeError):
            # Context is optional. A missing thumbnail/model never loses the
            # successful face results or guesses a person's identity.
            continue
    return count


def calculate_sharpness(source):
    """Calculate image sharpness score using OpenCV Laplacian variance.
    Higher values indicate sharper/clearer images; low values indicate blur."""
    import cv2
    from PIL import Image, ImageOps
    import io
    try:
        if isinstance(source, (str, Path)):
            path = Path(source)
            if not path.is_file():
                return 0.0
            data = path.read_bytes()
        else:
            data = source
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img).convert('L')
            img.thumbnail((640, 640))
            arr = np.asarray(img)
        variance = cv2.Laplacian(arr, cv2.CV_64F).var()
        return float(variance)
    except Exception:
        return 0.0


def pick_best_shot(items):
    """Evaluate sharpness across a list of similar shots to suggest the best frame."""
    scored = []
    for item in items:
        thumb = item.get('thumbnail') or (item.get('payload', {}) if isinstance(item.get('payload'), dict) else {}).get('source')
        score = calculate_sharpness(thumb) if thumb else 0.0
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1] if scored else None


def best_comparable_shot(items,cancel):
    """Only compare one nearby scene; never suggest deleting a different photo."""
    times=[capture_time(item['payload']) for item in items]
    if any(t is None for t in times):
        raise ValueError('Çekim saati belirsiz; aynı seriden saat bilgisi olan kareler seçin.')
    keys={bucket(item['payload'],when) for item,when in zip(items,times)}
    if len(keys)!=1 or (max(times)-min(times)).total_seconds()>MAX_SECONDS:
        raise ValueError('Seçilenler aynı klasörde ve iki dakika içindeki bir çekim serisinde olmalı.')
    vectors=[]
    for item in items:
        if cancel.is_set(): return None
        vector=scene(item)
        if vector is None: raise ValueError('Karşılaştırma için fotoğraf önizlemesi eksik.')
        vectors.append(vector)
    if any(float(np.dot(a,b))<MIN_SIMILARITY for i,a in enumerate(vectors) for b in vectors[i+1:]):
        raise ValueError('Seçilen kareler farklı sahneler içeriyor; daha benzer kareler seçin.')
    if cancel.is_set(): return None
    best=pick_best_shot(items)
    return best['uid'] if best else None
