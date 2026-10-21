import hashlib
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError
from .paths import BASE
CACHE_DIR = BASE / 'thumbnail_cache'
CACHE_DIR.mkdir(exist_ok=True)
SUPPORTED = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif', '.tif', '.tiff'}

def thumbnail_for(source_path, size=180):
    source = Path(source_path)
    if source.suffix.lower() not in SUPPORTED:
        return None
    try:
        stat = source.stat()
        identity = f'{source}|{stat.st_size}|{stat.st_mtime_ns}|{size}'
        key = hashlib.sha256(identity.encode('utf-8')).hexdigest()
        target = CACHE_DIR / f'{key}.jpg'
        if target.exists():
            return str(target)
        with Image.open(source) as original:
            image = ImageOps.exif_transpose(original)
            image = image.convert('RGB')
            image.thumbnail((size, size))
            image.save(target, format='JPEG', quality=82)
        return str(target)
    except (OSError, ValueError, UnidentifiedImageError):
        return None
