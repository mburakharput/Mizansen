import csv
import re
import sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path
from . import database
from .paths import BASE
REPORT_DIR = BASE / 'Raporlar'
MIN_YEAR = 1950
MAX_YEAR = datetime.now().year
YEAR_PATTERN = re.compile('(?<!\\d)(?:19\\d{2}|20\\d{2})(?!\\d)')
REPORT_FIELDS = ['dosya_adi', 'klasor', 'cekim_tarihi', 'cekim_yili', 'klasor_yillari', 'durum']

def extract_years(folder_path):
    """
    Klasor adlarindan olasi yillari cikarir.
    Cozunurluk gibi degerlerde yanlis eslesmeleri
    azaltir.
    """
    years = set()
    for part in (folder_path or '').split(' / '):
        if re.search('\\d{3,5}\\s*[xX]\\s*\\d{3,5}', part):
            continue
        for match in YEAR_PATTERN.finditer(part):
            year = int(match.group())
            if MIN_YEAR <= year <= MAX_YEAR:
                years.add(year)
    return sorted(years)

def get_capture_year(raw):
    """
    Drive imageMediaMetadata.time bilgisi.
    Eksik veya gecersizse kesin tarih uretmez.
    """
    if not raw:
        return None
    text = str(raw).strip()
    patterns = ('%Y:%m:%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f', '%Y-%m-%d')
    normalized = text.replace('Z', '+00:00')
    try:
        result = datetime.fromisoformat(normalized)
        return result.year
    except ValueError:
        pass
    for pattern in patterns:
        try:
            return datetime.strptime(text, pattern).year
        except ValueError:
            continue
    return None

def classify(capture_year, folder_years):
    if not capture_year and (not folder_years):
        return 'Tarih belirsiz'
    if not capture_year and folder_years:
        return 'Klasorden tarih onerisi'
    if capture_year and (not folder_years):
        return 'Klasorde tarih yok'
    if capture_year in folder_years:
        return 'Uyumlu'
    if len(folder_years) > 1:
        return 'Cok yilli klasor - incele'
    return 'Tarih uyusmazligi - incele'

def load_drive_media():
    with database.connect() as db:
        archive = db.execute("\n            SELECT s.archive_id, s.root_folder_id\n            FROM archive_settings s\n            JOIN archives a ON a.id = s.archive_id\n            WHERE a.kind = 'google_drive'\n            ORDER BY s.archive_id\n            LIMIT 1\n        ").fetchone()
        if archive is None:
            raise RuntimeError('Google Drive arsiv koku bulunamadi.')
        archive_id, root_id = archive
        rows = db.execute("\n            WITH RECURSIVE subtree(id) AS (\n                SELECT ?\n                UNION\n                SELECT f.drive_id\n                FROM drive_folders f\n                JOIN subtree s ON f.parent_id = s.id\n                WHERE f.archive_id = ?\n            )\n            SELECT\n                d.name,\n                d.folder_path,\n                d.capture_time\n            FROM drive_media d\n            JOIN subtree s ON d.parent_id = s.id\n            WHERE d.archive_id = ?\n              AND d.mime_type LIKE 'image/%'\n        ", (root_id, archive_id, archive_id)).fetchall()
    return rows

def run_analysis():
    database.initialize()
    rows = load_drive_media()
    results = []
    counts = Counter()
    for filename, folder, capture_time in rows:
        folder_years = extract_years(folder)
        capture_year = get_capture_year(capture_time)
        status = classify(capture_year, folder_years)
        counts[status] += 1
        results.append({'dosya_adi': filename, 'klasor': folder or '', 'cekim_tarihi': capture_time or '', 'cekim_yili': capture_year or '', 'klasor_yillari': ', '.join((str(y) for y in folder_years)), 'durum': status})
    REPORT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = REPORT_DIR / f'tarih_analizi_{stamp}.csv'
    with report_path.open('w', encoding='utf-8-sig', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=REPORT_FIELDS, delimiter=';')
        writer.writeheader()
        writer.writerows(results)
    print('\nFOTOARSIV - TARIH ANALIZ RAPORU')
    print('-' * 45)
    print('Analiz edilen fotograf:', len(results))
    print()
    for status, count in counts.most_common():
        print(f'{status}: {count}')
    print('\nRapor dosyasi:', report_path)
    print('Drive dosyalari degistirilmedi.')
if __name__ == '__main__':
    try:
        run_analysis()
    except (sqlite3.Error, OSError, RuntimeError) as exc:
        print('HATA:', exc)
