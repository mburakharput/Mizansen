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
