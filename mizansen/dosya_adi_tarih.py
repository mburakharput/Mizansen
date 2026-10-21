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
DATE_PATTERN = re.compile('(?<!\\d)(?P<year>(?:19|20)\\d{2})[-_.]?(?P<month>\\d{2})[-_.]?(?P<day>\\d{2})(?!\\d)')
TIME_PATTERN = re.compile('^[-_. ]+(?P<hour>[0-2]\\d)[-_.]?(?P<minute>[0-5]\\d)[-_.]?(?P<second>[0-5]\\d)(?=$|[-_. ]|\\d{3}$)')

def find_filename_date(filename):
    stem = Path(filename).stem
    candidates = []
    for match in DATE_PATTERN.finditer(stem):
        try:
            year = int(match.group('year'))
            month = int(match.group('month'))
            day = int(match.group('day'))
            if not MIN_YEAR <= year <= MAX_YEAR:
                continue
            value = datetime(year, month, day)
            confidence = 'Orta'
            remainder = stem[match.end():]
            time_match = TIME_PATTERN.match(remainder)
            if time_match:
                hour = int(time_match.group('hour'))
                minute = int(time_match.group('minute'))
                second = int(time_match.group('second'))
                if hour <= 23:
                    value = value.replace(hour=hour, minute=minute, second=second)
            prefix = stem[:match.start()].upper()
            if re.fullmatch('(IMG|VID|PXL|MVIMG|PHOTO|VIDEO|WHATSAPP IMAGE|WHATSAPP VIDEO)[-_ .]*', prefix):
                confidence = 'Yuksek'
            candidates.append((value, confidence))
        except (ValueError, OverflowError):
            continue
    unique_days = {date.date() for date, confidence in candidates}
    if len(unique_days) > 1:
        return (None, 'Coklu tarih - incele')
    if not candidates:
        return (None, 'Tarih bulunamadi')
    return (candidates[0][0], candidates[0][1])

def capture_day(value):
    if not value:
        return None
    text = str(value).strip()
    try:
        normalized = text.replace('Z', '+00:00')
        return datetime.fromisoformat(normalized).date()
    except ValueError:
        pass
    try:
        return datetime.strptime(text[:10], '%Y:%m:%d').date()
    except ValueError:
        return None

def load_photos():
    with database.connect() as db:
        archive = db.execute("\n            SELECT s.archive_id, s.root_folder_id\n            FROM archive_settings s\n            JOIN archives a\n              ON a.id = s.archive_id\n            WHERE a.kind = 'google_drive'\n            ORDER BY s.archive_id\n            LIMIT 1\n        ").fetchone()
        if not archive:
            raise RuntimeError('Google Drive arsivi bulunamadi.')
        archive_id, root_id = archive
        return db.execute("\n            WITH RECURSIVE subtree(id) AS (\n                SELECT ?\n                UNION\n                SELECT f.drive_id\n                FROM drive_folders f\n                JOIN subtree s\n                  ON f.parent_id = s.id\n                WHERE f.archive_id = ?\n            )\n            SELECT\n                d.drive_id,\n                d.name,\n                d.folder_path,\n                d.capture_time\n            FROM drive_media d\n            JOIN subtree s\n              ON d.parent_id = s.id\n            WHERE d.archive_id = ?\n              AND d.mime_type LIKE 'image/%'\n        ", (root_id, archive_id, archive_id)).fetchall()

def run():
    photos = load_photos()
    counts = Counter()
    report_rows = []
    for file_id, filename, folder, capture in photos:
        proposed, confidence = find_filename_date(filename)
        known_day = capture_day(capture)
        if proposed is None:
            if confidence == 'Coklu tarih - incele':
                status = 'Coklu tarih - incele'
            elif known_day:
                status = 'Mevcut cekim tarihi var'
            else:
                status = 'Tarih hala belirsiz'
        elif known_day:
            if proposed.date() == known_day:
                status = 'Mevcut tarihle uyumlu'
            else:
                status = 'Tarih celiskisi - incele'
        else:
            status = 'Yeni tarih onerisi'
        counts[status] += 1
        report_rows.append({'drive_id': file_id, 'dosya_adi': filename, 'klasor': folder or '', 'mevcut_cekim_tarihi': capture or '', 'onerilen_tarih': proposed.isoformat(timespec='seconds') if proposed else '', 'guven': confidence if proposed else '', 'durum': status})
    REPORT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_path = REPORT_DIR / f'dosya_adi_tarih_{stamp}.csv'
    fields = ['drive_id', 'dosya_adi', 'klasor', 'mevcut_cekim_tarihi', 'onerilen_tarih', 'guven', 'durum']
    with output_path.open('w', newline='', encoding='utf-8-sig') as output:
        writer = csv.DictWriter(output, fieldnames=fields, delimiter=';')
        writer.writeheader()
        writer.writerows(report_rows)
    print('\nFOTOARSIV - DOSYA ADI TARIH ANALIZI')
    print('-' * 45)
    print('Analiz edilen fotograf:', len(photos))
    print('\nSONUCLAR')
    print('-' * 45)
    statuses = ['Yeni tarih onerisi', 'Mevcut tarihle uyumlu', 'Tarih celiskisi - incele', 'Coklu tarih - incele', 'Mevcut cekim tarihi var', 'Tarih hala belirsiz']
    for status in statuses:
        print(f'{status}: {counts[status]}')
    new_proposals = [row for row in report_rows if row['durum'] == 'Yeni tarih onerisi']
    confidence_counts = Counter((row['guven'] for row in new_proposals))
    print('\nYENI ONERILERIN GUVEN DAGILIMI')
    print('Yuksek:', confidence_counts['Yuksek'])
    print('Orta:', confidence_counts['Orta'])
    print('\nRapor:', output_path)
    print('Veritabani tarihleri degistirilmedi.')
    print('Google Drive dosyalari degistirilmedi.')
if __name__ == '__main__':
    try:
        database.initialize()
        run()
    except (sqlite3.Error, OSError, RuntimeError) as error:
        print('HATA:', error)
