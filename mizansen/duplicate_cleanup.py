"""Exact duplicate detection (size + SHA-256), safe Recycle Bin deletion, and blur detection."""
import ctypes
import hashlib
import os
import shutil
import sys
from collections import defaultdict
from ctypes import wintypes
from pathlib import Path

from .paths import BASE

SAFE_TRASH_DIR = '.mizansen_cop_kutusu'
DUPLICATES_FOLDER = '_Kopyalar'
REVIEW_BLUR_FOLDER = '_İnceleme'


def file_sha256(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _keep_sort_key(path):
    """Prefer shortest clean path and oldest modification time as the canonical original."""
    p = Path(path)
    try:
        mtime = p.stat().st_mtime
    except OSError:
        mtime = float('inf')
    return (mtime, len(str(p)), str(p).casefold())


def find_exact_duplicates(paths):
    """Return (keepers, duplicates) where each duplicate is byte-identical to a keeper."""
    by_size = defaultdict(list)
    for raw in paths:
        p = Path(raw)
        try:
            if p.is_file() and not p.is_symlink():
                by_size[p.stat().st_size].append(p)
        except OSError:
            continue

    keepers = []
    duplicates = []  # list of (dup_path, keeper_path, sha256)
    for size, group in by_size.items():
        if len(group) == 1:
            keepers.append(group[0])
            continue
        by_hash = defaultdict(list)
        for p in group:
            try:
                by_hash[file_sha256(p)].append(p)
            except OSError:
                keepers.append(p)
        for digest, same_files in by_hash.items():
            ordered = sorted(same_files, key=_keep_sort_key)
            keepers.append(ordered[0])
            for dup in ordered[1:]:
                duplicates.append((dup, ordered[0], digest))
    return keepers, duplicates


def _send_to_windows_recycle_bin(path):
    """Move a file to Windows Recycle Bin using SHFileOperationW (FOF_ALLOWUNDO)."""
    if sys.platform != 'win32':
        return False

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ('hwnd', wintypes.HWND),
            ('wFunc', wintypes.UINT),
            ('pFrom', wintypes.LPCWSTR),
            ('pTo', wintypes.LPCWSTR),
            ('fFlags', ctypes.c_ushort),
            ('fAnyOperationsAborted', wintypes.BOOL),
            ('hNameMappings', ctypes.c_void_p),
            ('lpszProgressTitle', wintypes.LPCWSTR),
        ]

    FO_DELETE = 3
    FOF_SILENT = 0x0004
    FOF_NOCONFIRMATION = 0x0010
    FOF_ALLOWUNDO = 0x0040
    FOF_NOERRORUI = 0x0400

    op = SHFILEOPSTRUCTW()
    op.wFunc = FO_DELETE
    op.pFrom = str(Path(path).resolve()) + '\0\0'
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    return result == 0 and not op.fAnyOperationsAborted and not Path(path).exists()


def safe_delete_duplicate(path, fallback_root=None, use_recycle_bin=True):
    """Delete an exact duplicate safely (Windows Recycle Bin, else .mizansen_cop_kutusu)."""
    p = Path(path)
    if not p.exists():
        return False, 'missing'
    if use_recycle_bin and _send_to_windows_recycle_bin(p):
        return True, 'recycle_bin'
    trash_base = Path(fallback_root or BASE) / SAFE_TRASH_DIR
    trash_base.mkdir(parents=True, exist_ok=True)
    target = trash_base / p.name
    idx = 1
    while target.exists():
        target = trash_base / f'{p.stem}__{idx}{p.suffix}'
        idx += 1
    shutil.move(str(p), str(target))
    return True, f'safe_trash:{target}'


def blur_score(path):
    """Return Laplacian variance sharpness score (lower = blurrier), or None if unavailable."""
    try:
        import cv2
        import numpy as np
        data = np.fromfile(str(path), dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
        if img is None:
            return None
        h, w = img.shape[:2]
        if max(h, w) > 800:
            scale = 800.0 / max(h, w)
            img = cv2.resize(img, (max(1, int(w * scale)), max(1, int(h * scale))))
        return float(cv2.Laplacian(img, cv2.CV_64F).var())
    except Exception:
        return None


def is_blurry(path, threshold=45.0):
    score = blur_score(path)
    return score is not None and score < threshold
