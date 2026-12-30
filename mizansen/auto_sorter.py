"""Fast drop-and-sort engine for Mizansen (Place/Time and People modes) with undo journal."""
import json
import os
import shutil
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path

from .dosya_adi_tarih import find_filename_date
from .location import extract_exif_metadata, resolve_place, safe_folder_name
from .month_folders import MONTHS
from .paths import BASE
from .scanner import PHOTO_EXT, VIDEO_EXT

ALL_EXT = PHOTO_EXT | VIDEO_EXT
JOURNAL_DIR = BASE / 'Raporlar' / 'HizliTasnif'
UNKNOWN_PERSON = 'Diğer Kişiler'
NO_DATE = 'Tarihi Belirsiz'


def collect_media_paths(inputs):
    """Expand dropped files and folders recursively into unique media file paths."""
    seen = set()
    files = []
    for raw in inputs:
        p = Path(raw)
        if not p.exists() or p.is_symlink():
            continue
        if p.is_file():
            if p.suffix.lower() in ALL_EXT:
                key = str(p.resolve()).casefold()
                if key not in seen:
                    seen.add(key)
                    files.append(p)
        elif p.is_dir():
            for root, dirs, names in os.walk(p, topdown=True, followlinks=False):
                dirs[:] = [
                    d for d in dirs
                    if d != '.zamora_cop_kutusu' and not (Path(root) / d).is_symlink()
                ]
                for name in names:
                    cand = Path(root) / name
                    if cand.suffix.lower() not in ALL_EXT or cand.is_symlink():
                        continue
                    key = str(cand.resolve()).casefold()
                    if key not in seen:
                        seen.add(key)
                        files.append(cand)
    return sorted(files, key=lambda x: str(x).casefold())


def choose_best_date(path, exif_date=None):
    """Fast pragmatic date picker: EXIF -> filename -> file mtime."""
    if exif_date is not None and 1900 <= exif_date.year <= datetime.now().year + 1:
        return exif_date, 'EXIF'
    guessed, _ = find_filename_date(path.name)
    if guessed is not None and 1900 <= guessed.year <= datetime.now().year + 1:
        return guessed, 'Dosya adı'
    try:
        dt = datetime.fromtimestamp(path.stat().st_mtime)
        if 1900 <= dt.year <= datetime.now().year + 1:
            return dt, 'Dosya tarihi'
    except (OSError, ValueError, OverflowError):
        pass
    return None, 'Bilinmiyor'


def _person_label_from_id(person_id):
    if not person_id:
        return UNKNOWN_PERSON
    text = str(person_id)
    if text == 'self':
        return 'Kendim'
    if text == 'spouse':
        return 'Eşim'
    if ':' in text:
        return safe_folder_name(text.split(':', 1)[1], UNKNOWN_PERSON)
    return safe_folder_name(text, UNKNOWN_PERSON)


def _load_face_matcher(archive_id=None):
    """Return a callable(path) -> person_label if face profiles & model are available."""
    try:
        from . import faces
        if not faces.DB.exists():
            return None
        with faces.database() as db:
            rows = (
                db.execute('SELECT person, vector FROM samples WHERE archive=?', (str(archive_id),)).fetchall()
                if archive_id is not None
                else db.execute('SELECT person, vector FROM samples').fetchall()
            )
        if not rows:
            return None
        if not (faces.MODELS / 'face_detection_yunet_2023mar.onnx').is_file():
            return None
        if not (faces.MODELS / 'face_recognition_sface_2021dec.onnx').is_file():
            return None
        import numpy as np
        refs = [(r['person'], np.asarray(json.loads(r['vector']), dtype=np.float32)) for r in rows]
        model = faces.FaceModel()

        def match(path):
            if Path(path).suffix.lower() not in PHOTO_EXT:
                return UNKNOWN_PERSON
            try:
                detected = model.extract(path)
                if not detected:
                    return UNKNOWN_PERSON
                best_person = None
                best_score = 0.363  # SFace standard cosine threshold
                for entry in detected:
                    vec = np.asarray(entry['vector'], dtype=np.float32)
                    norm_v = np.linalg.norm(vec)
                    if not norm_v:
                        continue
                    for person_id, ref in refs:
                        norm_r = np.linalg.norm(ref)
                        if not norm_r:
                            continue
                        score = float(np.dot(vec, ref) / (norm_v * norm_r))
                        if score > best_score:
                            best_score = score
                            best_person = person_id
                return _person_label_from_id(best_person) if best_person else UNKNOWN_PERSON
            except Exception:
                return UNKNOWN_PERSON

        return match
    except Exception:
        return None


def _unique_target(target, reserved):
    candidate = target
    key = str(candidate).casefold()
    if not candidate.exists() and key not in reserved:
        reserved.add(key)
        return candidate
    stem = target.stem
    suffix = target.suffix
    idx = 1
    while True:
        cand = target.with_name(f'{stem}__{idx}{suffix}')
        ckey = str(cand).casefold()
        if not cand.exists() and ckey not in reserved:
            reserved.add(ckey)
            return cand
        idx += 1


def build_auto_plan(
    inputs,
    dest_root,
    mode='place_time',
    online_location=True,
    archive_id=None,
    place_cache_db=None,
    place_fetcher=None,
    face_matcher=None,
    progress=None,
    cancel_event=None,
):
    """Build a fast sorting plan for dropped files/folders.

    mode: 'place_time' -> <dest>/<Yıl>/<Ay>/<Yer>/<dosya>
          'people'     -> <dest>/<Kişi>/<Yıl>/<Ay>/<dosya>
    """
    dest = Path(dest_root)
    files = collect_media_paths(inputs)
    if mode == 'people' and face_matcher is None:
        face_matcher = _load_face_matcher(archive_id=archive_id)

    items = []
    reserved = set()
    place_memo = {}
    years = Counter()
    places = Counter()
    people = Counter()
    skipped_same = 0
    total = len(files)

    for idx, src in enumerate(files, 1):
        if cancel_event and cancel_event.is_set():
            break
        exif = extract_exif_metadata(src)
        dt, date_src = choose_best_date(src, exif['capture_date'])
        year_folder = str(dt.year) if dt else NO_DATE
        month_folder = MONTHS[dt.month - 1] if dt else 'Ayı Belirsiz'
        years[year_folder] += 1

        if mode == 'people':
            person = face_matcher(src) if face_matcher else UNKNOWN_PERSON
            people[person] += 1
            parts = [safe_folder_name(person, UNKNOWN_PERSON), year_folder, month_folder]
            place = ''
        else:
            gps = exif['gps']
            memo_key = f'{gps[0]:.2f},{gps[1]:.2f}' if gps else None
            if memo_key and memo_key in place_memo:
                place = place_memo[memo_key]
            else:
                place = resolve_place(
                    gps,
                    online=online_location,
                    db_path=place_cache_db,
                    fetcher=place_fetcher,
                )
                if memo_key:
                    place_memo[memo_key] = place
            places[place] += 1
            parts = [year_folder, month_folder, safe_folder_name(place, 'Konumsuz')]
            person = ''

        desired = dest.joinpath(*parts, safe_folder_name(src.name))
        already = False
        try:
            already = src.resolve() == desired.resolve()
        except OSError:
            already = str(src).casefold() == str(desired).casefold()

        if already:
            target = desired
            skipped_same += 1
        else:
            target = _unique_target(desired, reserved)

        items.append({
            'source': str(src),
            'target': str(target),
            'relative': '/'.join(parts + [target.name]),
            'year': year_folder,
            'month': month_folder,
            'place': place,
            'person': person,
            'date_source': date_src,
            'already': already,
        })
        if progress and (idx == 1 or idx == total or idx % 10 == 0):
            progress(idx, total, src.name)

    return {
        'id': uuid.uuid4().hex,
        'mode': mode,
        'dest_root': str(dest),
        'created': datetime.now().isoformat(timespec='seconds'),
        'items': items,
        'summary': {
            'total': len(items),
            'to_move': sum(1 for x in items if not x['already']),
            'already': skipped_same,
            'years': dict(years),
            'places': dict(places),
            'people': dict(people),
            'has_face_matcher': bool(face_matcher) if mode == 'people' else None,
        },
    }


def apply_auto_plan(plan, journal_dir=None, progress=None, cancel_event=None):
    """Move planned files into target folders with an fsynced undo journal."""
    jdir = Path(journal_dir or JOURNAL_DIR)
    jdir.mkdir(parents=True, exist_ok=True)
    jpath = jdir / f"journal_{plan['id']}.jsonl"
    moves = [item for item in plan['items'] if not item['already']]
    moved = 0
    errors = []
    total = len(moves)

    with jpath.open('a', encoding='utf-8') as jf:
        for idx, item in enumerate(moves, 1):
            if cancel_event and cancel_event.is_set():
                break
            src = Path(item['source'])
            dst = Path(item['target'])
            try:
                if not src.exists():
                    errors.append((str(src), 'Kaynak dosya bulunamadı'))
                    continue
                if dst.exists():
                    errors.append((str(src), 'Hedef zaten mevcut'))
                    continue
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
                jf.write(json.dumps({
                    'source': str(src),
                    'target': str(dst),
                    'moved_at': datetime.now().isoformat(timespec='seconds'),
                }, ensure_ascii=False) + '\n')
                jf.flush()
                os.fsync(jf.fileno())
                moved += 1
            except OSError as exc:
                errors.append((str(src), str(exc)))
            if progress and (idx == 1 or idx == total or idx % 10 == 0):
                progress(idx, total, src.name)

    return {
        'journal_path': str(jpath),
        'moved': moved,
        'errors': errors,
    }


def latest_journal(journal_dir=None):
    jdir = Path(journal_dir or JOURNAL_DIR)
    if not jdir.exists():
        return None
    journals = sorted(jdir.glob('journal_*.jsonl'), key=lambda p: p.stat().st_mtime, reverse=True)
    return journals[0] if journals else None


def undo_journal(journal_path):
    """Reverse all moves recorded in a quick-sort journal safely."""
    jpath = Path(journal_path)
    if not jpath.is_file():
        return {'restored': 0, 'errors': [('journal', 'Günlük dosyası bulunamadı')]}
    events = []
    for line in jpath.read_text(encoding='utf-8', errors='replace').splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    restored = 0
    errors = []
    for event in reversed(events):
        src = Path(event['source'])
        dst = Path(event['target'])
        try:
            if not dst.exists():
                errors.append((str(dst), 'Taşınmış dosya bulunamadı'))
                continue
            if src.exists():
                errors.append((str(src), 'Orijinal konumda zaten dosya var'))
                continue
            src.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(src))
            restored += 1
            # Clean up now-empty directories created during sort
            parent = dst.parent
            while parent != parent.parent:
                try:
                    parent.rmdir()
                    parent = parent.parent
                except OSError:
                    break
        except OSError as exc:
            errors.append((str(dst), str(exc)))
    return {'restored': restored, 'errors': errors}
