"""Fast drop-and-sort engine for Mizansen: Place/Time, Trips, People, Clustering, Duplicates & Undo."""
import json
import os
import shutil
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path

from .dosya_adi_tarih import find_filename_date
from .duplicate_cleanup import (
    DUPLICATES_FOLDER,
    REVIEW_BLUR_FOLDER,
    find_exact_duplicates,
    is_blurry,
    safe_delete_duplicate,
)
from .event_clustering import assign_trip_labels
from .face_clustering import cluster_faces, default_face_extractor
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
                    if d not in ('.mizansen_cop_kutusu', '.zamora_cop_kutusu') and not (Path(root) / d).is_symlink()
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
    """Fast pragmatic date picker: EXIF/Video -> filename -> file mtime."""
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
    fixed = {
        'self': 'Kendim',
        'spouse': 'Eşim',
        'mother': 'Anne',
        'father': 'Baba',
        'child': 'Çocuk',
        'sibling': 'Kardeş',
        'relative': 'Akraba',
    }
    if text in fixed:
        return fixed[text]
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


def format_bytes(num_bytes):
    value = float(max(0, num_bytes or 0))
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if value < 1024.0 or unit == 'TB':
            return f'{int(value)} {unit}' if unit == 'B' else f'{value:.1f} {unit}'
        value /= 1024.0


def build_auto_plan(
    inputs,
    dest_root,
    mode='place_time',
    online_location=True,
    group_events=False,
    duplicate_mode='keep',
    separate_blurry=False,
    archive_id=None,
    place_cache_db=None,
    place_fetcher=None,
    face_matcher=None,
    face_extractor=None,
    blur_checker=None,
    progress=None,
    cancel_event=None,
):
    """Build a fast sorting plan for dropped files/folders.

    mode: 'place_time'     -> <dest>/<Yıl>/<Ay>/<Yer or Trip>/<dosya>
          'people'         -> <dest>/<Kişi>/<Yıl>/<Ay>/<dosya>
          'people_cluster' -> unsupervised face clustering ('Kişi 1', 'Kişi 2', ...)
    duplicate_mode: 'keep' | 'separate' | 'delete'
    """
    dest = Path(dest_root)
    files = collect_media_paths(inputs)

    dup_set = set()
    duplicates_found = []
    if duplicate_mode in ('separate', 'delete') and len(files) > 1:
        keepers, duplicates_found = find_exact_duplicates(files)
        dup_set = {str(d[0]).casefold() for d in duplicates_found}

    cluster_assignments = {}
    cluster_info = []
    if mode == 'people' and face_matcher is None:
        face_matcher = _load_face_matcher(archive_id=archive_id)
    elif mode == 'people_cluster':
        extractor = face_extractor or default_face_extractor()
        if extractor is not None:
            active_for_faces = [p for p in files if str(p).casefold() not in dup_set]
            cluster_assignments, cluster_info = cluster_faces(active_for_faces, extractor)

    check_blur = blur_checker or is_blurry
    items = []
    trip_candidates = []
    place_memo = {}
    years = Counter()
    places = Counter()
    people = Counter()
    blurry_count = 0
    total = len(files)

    for idx, src in enumerate(files, 1):
        if cancel_event and cancel_event.is_set():
            break
        src_key = str(src).casefold()
        if src_key in dup_set:
            if duplicate_mode == 'delete':
                try:
                    fsize = src.stat().st_size
                except OSError:
                    fsize = 0
                items.append({
                    'source': str(src),
                    'target': '',
                    'relative': f'[SİLİNECEK - Tekrarlı] {src.name}',
                    'year': '',
                    'month': '',
                    'place': '',
                    'person': '',
                    'size': fsize,
                    'date_source': 'Birebir kopya (SHA-256)',
                    'action': 'delete_duplicate',
                    'already': False,
                })
                if progress and (idx == 1 or idx == total or idx % 10 == 0):
                    progress(idx, total, src.name)
                continue
            elif duplicate_mode == 'separate':
                items.append({
                    'source': str(src),
                    'target': '',
                    'relative': f'{DUPLICATES_FOLDER}/{src.name}',
                    'year': '',
                    'month': '',
                    'place': '',
                    'person': '',
                    'date_source': 'Birebir kopya (SHA-256)',
                    'action': 'move',
                    '_parts': [DUPLICATES_FOLDER],
                    'already': False,
                })
                if progress and (idx == 1 or idx == total or idx % 10 == 0):
                    progress(idx, total, src.name)
                continue

        if separate_blurry and src.suffix.lower() in PHOTO_EXT and check_blur(src):
            blurry_count += 1
            items.append({
                'source': str(src),
                'target': '',
                'relative': f'{REVIEW_BLUR_FOLDER}/{src.name}',
                'year': '',
                'month': '',
                'place': '',
                'person': '',
                'date_source': 'Bulanık kare',
                'action': 'move',
                '_parts': [REVIEW_BLUR_FOLDER],
                'already': False,
            })
            if progress and (idx == 1 or idx == total or idx % 10 == 0):
                progress(idx, total, src.name)
            continue

        exif = extract_exif_metadata(src)
        dt, date_src = choose_best_date(src, exif['capture_date'])
        if exif.get('date_source') == 'Video metaveri' and date_src == 'EXIF':
            date_src = 'Video metaveri'
        year_folder = str(dt.year) if dt else NO_DATE
        month_folder = MONTHS[dt.month - 1] if dt else 'Ayı Belirsiz'
        years[year_folder] += 1

        if mode == 'people':
            person = face_matcher(src) if face_matcher else UNKNOWN_PERSON
            people[person] += 1
            parts = [safe_folder_name(person, UNKNOWN_PERSON), year_folder, month_folder]
            place = ''
        elif mode == 'people_cluster':
            person = cluster_assignments.get(str(src), UNKNOWN_PERSON)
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
            if group_events and dt is not None:
                trip_candidates.append({'source': str(src), 'place': place, 'date': dt.date()})

        items.append({
            'source': str(src),
            'target': '',
            'relative': '',
            'year': year_folder,
            'month': month_folder,
            'place': place,
            'person': person,
            'date_source': date_src,
            'action': 'move',
            '_parts': parts,
            'already': False,
        })
        if progress and (idx == 1 or idx == total or idx % 10 == 0):
            progress(idx, total, src.name)

    # Apply trip/event folder labels if enabled
    trip_labels = {}
    if mode == 'place_time' and group_events and trip_candidates:
        trip_labels = assign_trip_labels(trip_candidates)
        for item in items:
            if item.get('action') == 'move' and item['source'] in trip_labels:
                label = trip_labels[item['source']]
                item['place'] = label
                item['_parts'] = [item['year'], item['month'], label]

    # Finalize target paths with collision safety
    reserved = set()
    skipped_same = 0
    for item in items:
        if item.get('action') == 'delete_duplicate':
            continue
        parts = item.pop('_parts')
        src = Path(item['source'])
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
        item['target'] = str(target)
        item['relative'] = '/'.join(parts + [target.name])
        item['already'] = already

    return {
        'id': uuid.uuid4().hex,
        'mode': mode,
        'dest_root': str(dest),
        'created': datetime.now().isoformat(timespec='seconds'),
        'items': items,
        'clusters': cluster_info,
        'summary': {
            'total': len(items),
            'to_move': sum(1 for x in items if x.get('action') == 'move' and not x['already']),
            'to_delete': sum(1 for x in items if x.get('action') == 'delete_duplicate'),
            'saved_bytes': sum(int(x.get('size', 0)) for x in items if x.get('action') == 'delete_duplicate'),
            'duplicates': len(duplicates_found),
            'blurry': blurry_count,
            'already': skipped_same,
            'years': dict(years),
            'places': dict(places),
            'people': dict(people),
            'has_face_matcher': (
                bool(face_matcher) if mode == 'people'
                else (bool(cluster_info) if mode == 'people_cluster' else None)
            ),
        },
    }


def apply_auto_plan(plan, journal_dir=None, progress=None, cancel_event=None, use_recycle_bin=True):
    """Move planned files and safely delete exact duplicates with an fsynced undo journal."""
    jdir = Path(journal_dir or JOURNAL_DIR)
    jdir.mkdir(parents=True, exist_ok=True)
    jpath = jdir / f"journal_{plan['id']}.jsonl"
    todo = [item for item in plan['items'] if not item['already']]
    moved = 0
    deleted = 0
    saved_bytes = 0
    errors = []
    total = len(todo)
    dest_root = plan.get('dest_root')

    with jpath.open('a', encoding='utf-8') as jf:
        for idx, item in enumerate(todo, 1):
            if cancel_event and cancel_event.is_set():
                break
            src = Path(item['source'])
            action = item.get('action', 'move')
            if action == 'delete_duplicate':
                try:
                    ok, detail = safe_delete_duplicate(
                        src,
                        fallback_root=dest_root,
                        use_recycle_bin=use_recycle_bin,
                    )
                    if ok:
                        deleted += 1
                        saved_bytes += int(item.get('size', 0))
                        jf.write(json.dumps({
                            'action': 'delete_duplicate',
                            'source': str(src),
                            'detail': detail,
                            'moved_at': datetime.now().isoformat(timespec='seconds'),
                        }, ensure_ascii=False) + '\n')
                        jf.flush()
                        os.fsync(jf.fileno())
                    else:
                        errors.append((str(src), detail))
                except OSError as exc:
                    errors.append((str(src), str(exc)))
            else:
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
                        'action': 'move',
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
        'deleted': deleted,
        'saved_bytes': saved_bytes,
        'errors': errors,
    }


def latest_journal(journal_dir=None):
    jdir = Path(journal_dir or JOURNAL_DIR)
    if not jdir.exists():
        return None
    journals = sorted(jdir.glob('journal_*.jsonl'), key=lambda p: p.stat().st_mtime, reverse=True)
    return journals[0] if journals else None


def undo_journal(journal_path):
    """Reverse all moves (and safe-trash deletions) recorded in a quick-sort journal."""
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
        action = event.get('action', 'move')
        src = Path(event['source'])
        if action == 'delete_duplicate':
            detail = str(event.get('detail', ''))
            if detail.startswith('safe_trash:'):
                dst = Path(detail.split('safe_trash:', 1)[1])
            else:
                # Recycle Bin restores are handled by Windows Recycle Bin UI
                continue
        else:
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
