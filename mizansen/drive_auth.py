from pathlib import Path
from urllib.parse import urlparse
import requests
from google.auth.transport.requests import Request, AuthorizedSession
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from . import database
from .paths import BASE
CREDENTIALS = BASE / 'credentials.json'
TOKEN = BASE / 'token_preview.json'
CACHE = BASE / 'drive_thumbnail_cache'
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

def connect():
    if not CREDENTIALS.is_file():
        raise FileNotFoundError('credentials.json bulunamadi.')
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS), SCOPES)
        creds = flow.run_local_server(port=0)
    TOKEN.write_text(creds.to_json(), encoding='utf-8')
    service = build('drive', 'v3', credentials=creds, cache_discovery=False)
    return (service, AuthorizedSession(creds))

def get_test_ids():
    with database.connect() as db:
        row = db.execute("\n            SELECT root_folder_id\n            FROM archive_settings s\n            JOIN archives a ON a.id = s.archive_id\n            WHERE a.kind = 'google_drive'\n            LIMIT 1\n        ").fetchone()
        if not row:
            raise RuntimeError('Drive arsiv koku yok.')
        root_id = row[0]
        folders = db.execute('\n            SELECT drive_id, parent_id\n            FROM drive_folders\n        ').fetchall()
        media = db.execute("\n            SELECT drive_id, parent_id\n            FROM drive_media\n            WHERE mime_type LIKE 'image/%'\n        ").fetchall()
    children = {}
    for folder_id, parent_id in folders:
        children.setdefault(parent_id, []).append(folder_id)
    allowed = set()
    pending = [root_id]
    while pending:
        current = pending.pop()
        if current in allowed:
            continue
        allowed.add(current)
        pending.extend(children.get(current, []))
    return [file_id for file_id, parent_id in media if parent_id in allowed][:20]

def trusted_thumbnail_url(url):
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    return parsed.scheme == 'https' and (host == 'googleusercontent.com' or host.endswith('.googleusercontent.com') or host == 'google.com' or host.endswith('.google.com'))

def main():
    CACHE.mkdir(exist_ok=True)
    service, session = connect()
    candidates = get_test_ids()
    successful = 0
    for file_id in candidates:
        if successful >= 5:
            break
        try:
            item = service.files().get(fileId=file_id, fields='id,mimeType,thumbnailLink').execute()
            url = item.get('thumbnailLink')
            if not url or not trusted_thumbnail_url(url):
                print('Kucuk resim baglantisi yok/uygun degil.')
                continue
            response = session.get(url, timeout=25, allow_redirects=False)
            response.raise_for_status()
            content_type = response.headers.get('Content-Type', '').lower()
            if not content_type.startswith('image/'):
                print('Gorsel disi yanit atlandi.')
                continue
            if len(response.content) > 5 * 1024 * 1024:
                print('Boyut siniri asildi.')
                continue
            from io import BytesIO
            from PIL import Image
            with Image.open(BytesIO(response.content)) as image:
                image.thumbnail((240, 240))
                image.convert('RGB').save(CACHE / f'test_{successful + 1}.jpg', quality=85)
            successful += 1
            print(f'Kucuk resim {successful} kaydedildi.')
        except (OSError, ValueError, requests.RequestException) as exc:
            print('Gorsel alinamadi:', type(exc).__name__)
        except Exception as exc:
            print('Drive hatasi:', type(exc).__name__)
    print('\nTEST TAMAMLANDI')
    print('Basarili kucuk resim:', successful)
    print('Klasor:', CACHE)
    print('Drive dosyalari degistirilmedi.')
if __name__ == '__main__':
    main()
