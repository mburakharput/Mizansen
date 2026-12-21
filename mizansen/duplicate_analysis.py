"""Read-only duplicate preview signals, not proof of identical originals."""
from collections import defaultdict
import hashlib
import io
from PIL import Image, ImageOps

def preview_fingerprint(image_bytes):
    exact=hashlib.sha256(image_bytes).hexdigest()
    with Image.open(io.BytesIO(image_bytes)) as original:
        image=ImageOps.exif_transpose(original).convert('L').resize((9,8),Image.Resampling.LANCZOS)
        pixels=list(image.get_flattened_data() if hasattr(image,'get_flattened_data') else image.getdata())
    visual=0
    for y in range(8):
        for x in range(8):
            visual=(visual<<1)|int(pixels[y*9+x]>pixels[y*9+x+1])
    return exact, visual

def hamming_distance(first,second):
    return (first^second).bit_count()

def _bands(value):
    shift=0
    for band,width in enumerate((13,13,13,13,12)):
        yield band,(value>>shift)&((1<<width)-1)
        shift+=width

def compare_previews(items,read_preview,*,max_distance=4,cancelled=None):
    """Candidate-indexed dHash comparison (<=4), otherwise exhaustive.

    Exact SHA256 comparisons refer to preview bytes, not original image bytes.
    No file writes, deletions or remote calls.
    """
    if not isinstance(max_distance,int) or not 0<=max_distance<=64:
        raise ValueError('Benzerlik eşiği 0-64 arasında olmalı.')
    seen=[]
    exact_index=defaultdict(list)
    bands=defaultdict(list)
    output=[]
    for item in items:
        if cancelled is not None and cancelled.is_set():
            break
        kind=str((item.get('payload') or {}).get('kind') or '').casefold()
        if item.get('state','active')!='active' or not item.get('thumbnail') or kind=='video':
            continue
        data=read_preview(item)
        if not data:
            continue
        digest,visual=preview_fingerprint(data)
        uid=str(item['uid'])
        for idx in exact_index[digest]:
            output.append((seen[idx][0],uid,'exact',0))
        if max_distance<=4:
            candidates=set()
            for band in _bands(visual):
                candidates.update(bands[band])
        else:
            candidates=range(len(seen))
        for idx in sorted(candidates):
            old_uid,old_digest,old_visual=seen[idx]
            if old_digest==digest:
                continue
            distance=hamming_distance(visual,old_visual)
            if distance<=max_distance:
                output.append((old_uid,uid,'visual',distance))
        idx=len(seen)
        seen.append((uid,digest,visual))
        exact_index[digest].append(idx)
        if max_distance<=4:
            for band in _bands(visual):
                bands[band].append(idx)
    return output
