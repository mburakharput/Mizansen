"""Fast EXIF date + GPS extraction and cached reverse geocoding (online + offline)."""
import json
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from PIL import Image

from .paths import BASE

CACHE_DB = BASE / 'location_cache.db'
NOMINATIM_URL = 'https://nominatim.openstreetmap.org/reverse'
USER_AGENT = 'Mizansen/1.0 (local photo organizer)'
_rate_lock = threading.Lock()
_last_request_at = 0.0


def safe_folder_name(value, fallback='Genel'):
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(value or '')).strip(' .')
    if not cleaned:
        return fallback
    reserved = {'CON', 'PRN', 'AUX', 'NUL',
                *{f'COM{i}' for i in range(1, 10)},
                *{f'LPT{i}' for i in range(1, 10)}}
    if cleaned.split('.')[0].upper() in reserved:
        cleaned = '_' + cleaned
    return cleaned[:80].rstrip(' .')


def _to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError, ZeroDivisionError):
        if isinstance(value, tuple) and len(value) == 2 and value[1]:
            return float(value[0]) / float(value[1])
        return None


def _dms_to_decimal(dms, ref):
    if not dms or len(dms) != 3:
        return None
    deg = _to_float(dms[0])
    minute = _to_float(dms[1])
    sec = _to_float(dms[2])
    if deg is None or minute is None or sec is None:
        return None
    decimal = deg + minute / 60.0 + sec / 3600.0
    if isinstance(ref, bytes):
        ref = ref.decode('ascii', errors='ignore')
    if str(ref or '').upper().startswith(('S', 'W')):
        decimal = -decimal
    return round(decimal, 6)


def extract_exif_metadata(path):
    """Return dict with capture_date (datetime|None), date_source (str), gps ((lat,lon)|None)."""
    p = Path(path)
    result = {'capture_date': None, 'date_source': '', 'gps': None}
    if p.suffix.lower() not in {'.jpg', '.jpeg', '.tif', '.tiff', '.webp', '.heic', '.heif'}:
        return result
    try:
        with Image.open(p) as image:
            exif = image.getexif()
            if not exif:
                return result
            sub = exif.get_ifd(34665) or {}
            raw = sub.get(36867) or exif.get(36867) or exif.get(306)
            if raw:
                try:
                    result['capture_date'] = datetime.strptime(str(raw).strip()[:19], '%Y:%m:%d %H:%M:%S')
                    result['date_source'] = 'EXIF'
                except ValueError:
                    pass
            gps_ifd = exif.get_ifd(34853) or {}
            lat = _dms_to_decimal(gps_ifd.get(2), gps_ifd.get(1))
            lon = _dms_to_decimal(gps_ifd.get(4), gps_ifd.get(3))
            if lat is not None and lon is not None and -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                if not (lat == 0.0 and lon == 0.0):
                    result['gps'] = (lat, lon)
    except Exception:
        return result
    return result


def coord_bucket(lat, lon, precision=2):
    """Round coordinates to ~1.1 km grid (precision=2) so nearby photos share one lookup."""
    return f'{round(float(lat), precision):.{precision}f},{round(float(lon), precision):.{precision}f}'


def offline_place_label(lat, lon):
    return safe_folder_name(f'Konum {lat:.2f}, {lon:.2f}', 'Konumsuz')


@contextmanager
def _cache_db(db_path=None):
    target = Path(db_path or CACHE_DB)
    target.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(target, timeout=15)
    try:
        db.execute(
            'CREATE TABLE IF NOT EXISTS places ('
            'bucket TEXT PRIMARY KEY, place TEXT NOT NULL, source TEXT NOT NULL, updated_at REAL NOT NULL)'
        )
        with db:
            yield db
    finally:
        db.close()


def get_cached_place(bucket, db_path=None):
    target = Path(db_path or CACHE_DB)
    if not target.exists():
        return None
    with _cache_db(target) as db:
        row = db.execute('SELECT place FROM places WHERE bucket=?', (bucket,)).fetchone()
        return row[0] if row else None


def save_cached_place(bucket, place, source='nominatim', db_path=None):
    with _cache_db(db_path) as db:
        db.execute(
            'INSERT INTO places(bucket, place, source, updated_at) VALUES (?,?,?,?) '
            'ON CONFLICT(bucket) DO UPDATE SET place=excluded.place, source=excluded.source, updated_at=excluded.updated_at',
            (bucket, place, source, time.time()),
        )


def _format_nominatim_address(payload):
    addr = payload.get('address') or {}
    primary = (
        addr.get('city_district')
        or addr.get('district')
        or addr.get('suburb')
        or addr.get('town')
        or addr.get('village')
        or addr.get('municipality')
        or ''
    )
    city = (
        addr.get('city')
        or addr.get('province')
        or addr.get('state')
        or addr.get('county')
        or ''
    )
    if city and primary and primary.casefold() != city.casefold():
        return safe_folder_name(f'{city} - {primary}')
    chosen = city or primary or addr.get('country') or payload.get('name') or ''
    return safe_folder_name(chosen, '') if chosen else ''


def fetch_nominatim_place(lat, lon, timeout=4.0):
    """Fetch a human-readable Turkish place name from OpenStreetMap Nominatim."""
    global _last_request_at
    with _rate_lock:
        elapsed = time.monotonic() - _last_request_at
        if elapsed < 1.05:
            time.sleep(1.05 - elapsed)
        _last_request_at = time.monotonic()
    url = f'{NOMINATIM_URL}?format=jsonv2&lat={lat:.6f}&lon={lon:.6f}&zoom=14&accept-language=tr'
    req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    return _format_nominatim_address(data)


def resolve_place(gps, online=True, db_path=None, fetcher=None, timeout=4.0):
    """Resolve (lat, lon) to a safe folder name using cache -> online -> offline fallback."""
    if not gps:
        return 'Konumsuz'
    lat, lon = gps
    bucket = coord_bucket(lat, lon)
    cached = get_cached_place(bucket, db_path=db_path)
    if cached:
        return cached
    if online:
        try:
            name = (fetcher or fetch_nominatim_place)(lat, lon, timeout=timeout)
            if name:
                save_cached_place(bucket, name, source='nominatim', db_path=db_path)
                return name
        except (OSError, ValueError, KeyError, urllib.error.URLError):
            pass
    return offline_place_label(lat, lon)
