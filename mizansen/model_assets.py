"""Verified CLIP assets in a persistent per-user directory; never process photos."""
import hashlib
import json
import os
from pathlib import Path
from .paths import RESOURCE_DIR

MANIFEST = RESOURCE_DIR / 'models' / 'clip-fast' / 'manifest.json'
REQUIRED = ('text_model_quantized.onnx', 'vision_model_quantized.onnx', 'tokenizer.json')


def persistent_dir():
    local = Path(os.environ.get('LOCALAPPDATA') or (Path.home() / '.local' / 'share'))
    return local / 'Mizansen' / 'models' / 'clip-fast'


def _manifest_checksums():
    return json.loads(MANIFEST.read_text(encoding='utf-8'))['files']


def _verified(directory, checksums):
    return all((directory / name).is_file() and _sha256(directory / name) == checksums[name]
               for name in REQUIRED)


def model_dir():
    """Use verified shared models, otherwise verified bundled models."""
    checksums = _manifest_checksums()
    shared = persistent_dir()
    if _verified(shared, checksums):
        return shared
    bundled = RESOURCE_DIR / 'models' / 'clip-fast'
    if _verified(bundled, checksums):
        return bundled
    return shared


def missing_files():
    target = model_dir()
    checksums = _manifest_checksums()
    return [name for name in REQUIRED if not (target / name).is_file()
            or _sha256(target / name) != checksums[name]]


def install_models(progress=None):
    """Fetch only pinned public CLIP assets; verify every download before replacing."""
    import requests
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    target = persistent_dir()
    target.mkdir(parents=True, exist_ok=True)
    files = manifest['files']
    for name, digest in files.items():
        destination = target / name
        if destination.is_file() and _sha256(destination) == digest:
            continue
        if progress:
            progress('Model dosyası hazırlanıyor: ' + name)
        folder = 'onnx/' if name.endswith('.onnx') else ''
        url = f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{folder}{name}"
        temporary = destination.with_name(destination.name + '.download')
        try:
            with requests.get(url, stream=True, timeout=(20, 120)) as response:
                response.raise_for_status()
                with temporary.open('wb') as handle:
                    digesting = hashlib.sha256()
                    for chunk in response.iter_content(1024 * 1024):
                        if chunk:
                            handle.write(chunk)
                            digesting.update(chunk)
            if digesting.hexdigest() != digest:
                raise RuntimeError('Model doğrulaması başarısız: ' + name)
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
    if missing_files():
        raise RuntimeError('Görsel modelin gerekli dosyaları tamamlanamadı.')
    return target


def _sha256(path):
    check = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            check.update(block)
    return check.hexdigest()
