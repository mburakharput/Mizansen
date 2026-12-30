import os
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime
from PIL import Image
from .database import connect, save_media, mark_scan_seen, mark_unseen_missing
PHOTO_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.tif', '.tiff', '.bmp', '.gif', '.heic', '.heif'}
VIDEO_EXT = {'.mp4', '.mov', '.mkv', '.avi', '.wmv', '.m4v', '.3gp', '.mts', '.webm'}

def get_date(path, stat):
    if path.suffix.lower() in {'.jpg', '.jpeg', '.tif', '.tiff'}:
        try:
            with Image.open(path) as image:
                exif = image.getexif()
                sub = exif.get_ifd(34665)
                raw = sub.get(36867) or exif.get(36867) or exif.get(306)
                if raw:
                    value = datetime.strptime(str(raw), '%Y:%m:%d %H:%M:%S')
                    return (value.isoformat(timespec='seconds'), 'EXIF')
        except (OSError, ValueError, TypeError, OverflowError):
            pass
    try:
        value = datetime.fromtimestamp(stat.st_mtime)
        return (value.isoformat(timespec='seconds'), 'Dosya değişiklik tarihi')
    except (OSError, ValueError, OverflowError):
        return (None, 'Bilinmiyor')

def scan_archive(archive_id, folder, progress_callback=None, cancel_event=None):
    root_path = Path(folder)
    if not root_path.is_dir():
        raise FileNotFoundError(f'Arşiv klasörü bulunamadı: {folder}')
    count = 0
    errors = 0
    cancelled = False
    run_id = uuid.uuid4().hex
    batch = 0
    missing_count = 0
    with connect() as db:

        def walk_error(error):
            nonlocal errors
            errors += 1
        for root, directories, files in os.walk(root_path, topdown=True, followlinks=False, onerror=walk_error):
            if cancel_event and cancel_event.is_set():
                cancelled = True
                break
            filtered = []
            for directory in directories:
                candidate = Path(root) / directory
                if directory in (".mizansen_cop_kutusu", ".zamora_cop_kutusu"):
                    continue
                try:
                    if not candidate.is_symlink():
                        filtered.append(directory)
                except OSError:
                    errors += 1
            directories[:] = filtered
            for filename in files:
                if cancel_event and cancel_event.is_set():
                    cancelled = True
                    break
                path = Path(root) / filename
                ext = path.suffix.lower()
                if ext in PHOTO_EXT:
                    media_type = 'Fotoğraf'
                elif ext in VIDEO_EXT:
                    media_type = 'Video'
                else:
                    continue
                try:
                    if path.is_symlink():
                        continue
                    stat = path.stat()
                    date, source = get_date(path, stat)
                    save_media(db, archive_id, str(path), filename, media_type, stat.st_size, date, source)
                    mark_scan_seen(db, archive_id, str(path), run_id)
                    count += 1
                    batch += 1
                    if batch >= 100:
                        db.commit()
                        batch = 0
                        if progress_callback:
                            progress_callback(count)
                except (OSError, ValueError, sqlite3.Error):
                    errors += 1
            if cancelled:
                break
        db.commit()
        if not cancelled and errors == 0:
            missing_count = mark_unseen_missing(db, archive_id, run_id)
            db.commit()
    if progress_callback:
        progress_callback(count)
    return (count, errors, cancelled, missing_count)
