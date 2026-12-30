"""Build a self-contained portable Windows ZIP bundle for Mizansen (no installer)."""
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC_FILE = ROOT / 'packaging' / 'Mizansen.spec'
DIST_DIR = ROOT / 'dist' / 'Mizansen'
RELEASE_DIR = ROOT / 'release'

BANNED_NAMES = {
    'credentials.json',
    'token.json',
    'token_preview.json',
    'token_tasnif.json',
    'quick_sort_settings.json',
    'session.dpapi',
}
BANNED_SUFFIXES = {'.db', '.sqlite3', '.wal', '.shm'}


def validate_clean_bundle(bundle_dir):
    exe = bundle_dir / 'Mizansen.exe'
    if not exe.is_file():
        raise RuntimeError(f'Beklenen EXE bulunamadı: {exe}')
    for entry in bundle_dir.rglob('*'):
        if not entry.is_file():
            continue
        low = entry.name.lower()
        if low in BANNED_NAMES or entry.suffix.lower() in BANNED_SUFFIXES or low.endswith(('-wal', '-shm')):
            raise RuntimeError(f'Paket içinde kişisel/çalışma zamanı verisi tespit edildi: {entry}')


def build_portable(output_name='Mizansen-Portable-x64.zip'):
    venv_pyinstaller = ROOT / '.venv' / 'Scripts' / 'pyinstaller.exe'
    pyinstaller_cmd = str(venv_pyinstaller) if venv_pyinstaller.exists() else 'pyinstaller'
    if not SPEC_FILE.is_file():
        raise RuntimeError(f'Spec dosyası bulunamadı: {SPEC_FILE}')

    subprocess.run(
        [pyinstaller_cmd, '--noconfirm', '--clean', str(SPEC_FILE)],
        cwd=str(ROOT),
        check=True,
    )
    validate_clean_bundle(DIST_DIR)

    # Enable true portable mode: keep all DBs, caches, settings, and journals in ./data
    (DIST_DIR / 'portable.flag').write_text('portable\n', encoding='utf-8')
    (DIST_DIR / 'data').mkdir(exist_ok=True)

    RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    archive_path = RELEASE_DIR / output_name
    if archive_path.exists():
        archive_path.unlink()

    with zipfile.ZipFile(archive_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file in sorted(DIST_DIR.rglob('*')):
            if file.is_file():
                zf.write(file, arcname=str(Path('Mizansen') / file.relative_to(DIST_DIR)))
        data_rel = Path('Mizansen') / 'data'
        zf.writestr(str(data_rel) + '/', '')

    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    checksum_path = archive_path.with_name(archive_path.name + '.sha256')
    checksum_path.write_text(f'{digest}  {archive_path.name}\n', encoding='ascii')

    size_mb = archive_path.stat().st_size / (1024 * 1024)
    print(f'Portable paket hazır: {archive_path} ({size_mb:.1f} MB)')
    print(f'SHA-256: {digest}')
    return archive_path


def main():
    try:
        build_portable()
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f'Portable derleme başarısız: {exc}') from exc


if __name__ == '__main__':
    main()
