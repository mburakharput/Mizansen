"""Non-destructive duplicate previews analysis; no original photos are opened.

Exact bytes and perceptual matches are intentionally separate signals. Never
use a perceptual match alone as justification for removing a file.
"""
from __future__ import annotations

import hashlib
import io
from PIL import Image, ImageOps


def preview_fingerprint(image_bytes):
    """Return (sha256, 64-bit dHash) from a preview; no filesystem writes."""
    exact = hashlib.sha256(image_bytes).hexdigest()
    with Image.open(io.BytesIO(image_bytes)) as original:
        image = ImageOps.exif_transpose(original).convert('L').resize((9, 8), Image.Resampling.LANCZOS)
        pixels = [image.getpixel((x, y)) for y in range(8) for x in range(9)]
    visual = 0
    for y in range(8):
        for x in range(8):
            visual = (visual << 1) | int(pixels[y * 9 + x] > pixels[y * 9 + x + 1])
    return exact, visual


def hamming_distance(first, second):
    return (first ^ second).bit_count()


def compare_previews(items, read_preview, *, max_distance=4, cancelled=None):
    """Inspect active photo previews and return exact/similar UID pairs.

    Visual comparisons only suggest review; threshold is not proof of same
    original. The API deliberately does not expose any deletion operation.
    """
    if not isinstance(max_distance, int) or not 0 <= max_distance <= 64:
        raise ValueError('Benzerlik eşiği 0-64 arasında olmalı.')
    seen = []
    output = []
    for row in items:
        if cancelled is not None and cancelled.is_set():
            break
        if row.get('state', 'active') != 'active' or not row.get('thumbnail'):
            continue
        if (row.get('payload') or {}).get('kind') == 'Video':
            continue
        data = read_preview(row)
        if not data:
            continue
        exact, visual = preview_fingerprint(data)
        uid = str(row['uid'])
        for old_uid, old_exact, old_visual in seen:
            if exact == old_exact:
                output.append((old_uid, uid, 'exact', 0))
            else:
                distance = hamming_distance(visual, old_visual)
                if distance <= max_distance:
                    output.append((old_uid, uid, 'visual', distance))
        seen.append((uid, exact, visual))
    return output
