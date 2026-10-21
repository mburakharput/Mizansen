import hashlib
import os
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse
from PIL import Image, ImageOps
from google.auth.transport.requests import AuthorizedSession
from googleapiclient.discovery import build
from .drive_auth import connect
from .paths import BASE
CACHE = BASE / 'drive_thumbnail_cache'
CACHE.mkdir(exist_ok=True)
MAX_BYTES = 5 * 1024 * 1024

def trusted_url(url):
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    return parsed.scheme == 'https' and (host == 'googleusercontent.com' or host.endswith('.googleusercontent.com') or host == 'google.com' or host.endswith('.google.com'))

class DriveThumbnailManager:

    def __init__(self):
        self.service, self.session = connect()

    def get_thumbnail(self, file_id):
        key = hashlib.sha256(file_id.encode('utf-8')).hexdigest()
        target = CACHE / f'{key}.jpg'
        if target.is_file():
            return str(target)
        try:
            item = self.service.files().get(fileId=file_id, fields='id,mimeType,thumbnailLink').execute()
            if not item.get('mimeType', '').startswith('image/'):
                return None
            url = item.get('thumbnailLink')
            if not url or not trusted_url(url):
                return None
            response = self.session.get(url, timeout=25, allow_redirects=False, stream=True)
            response.raise_for_status()
            content_type = response.headers.get('Content-Type', '').lower()
            if not content_type.startswith('image/'):
                return None
            data = bytearray()
            for chunk in response.iter_content(65536):
                data.extend(chunk)
                if len(data) > MAX_BYTES:
                    return None
            with Image.open(BytesIO(data)) as source:
                image = ImageOps.exif_transpose(source)
                image.thumbnail((240, 240))
                image = image.convert('RGB')
                temp = target.with_suffix('.tmp')
                try:
                    image.save(temp, format='JPEG', quality=85)
                    os.replace(temp, target)
                finally:
                    if temp.exists():
                        temp.unlink()
            return str(target)
        except Exception as error:
            print('Kucuk resim hatasi:', type(error).__name__)
            return None
