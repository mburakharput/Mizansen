"""Read-only semantic ranking of already indexed photo thumbnails.

This module never scans originals, moves files or infers identity. A caller
supplies catalog items and the existing CLIP feature encoder; UI work must
run away from the Qt main thread.
"""
from __future__ import annotations

import math
from typing import Callable


def rank_indexed_items(items, query, *, encode_text: Callable, encode_image: Callable,
                       limit=100, min_similarity=0.0, cancelled=None):
    """Return (score, item) pairs, sorted by cosine similarity.

    Only active, photo-backed items with valid previews are eligible. Model
    failures are reported to the caller; missing previews are skipped.
    ``encode_image(item)`` may return None for missing or invalid previews.
    """
    if not isinstance(query, str) or not query.strip() or len(query) > 512:
        raise ValueError('Arama metni 1-512 karakter arasında olmalı.')
    if not isinstance(limit, int) or not 1 <= limit <= 1000:
        raise ValueError('Sonuç sınırı 1-1000 arasında olmalı.')
    text_vec = encode_text(query.strip())
    if text_vec is None:
        raise ValueError('Metin modeli sonuç üretmedi.')
    results = []
    for item in items:
        if cancelled is not None and cancelled.is_set():
            break
        if item.get('state', 'active') != 'active':
            continue
        payload = item.get('payload') or {}
        if payload.get('kind') == 'Video' or not item.get('thumbnail'):
            continue
        vector = encode_image(item)
        if vector is None:
            continue
        if len(vector) != len(text_vec):
            continue
        score = float(sum(float(a) * float(b) for a, b in zip(vector, text_vec)))
        if math.isfinite(score) and score >= min_similarity:
            results.append((score, item))
    results.sort(key=lambda pair: (-pair[0], str(pair[1].get('uid', ''))))
    return results[:limit]


def search_indexed_photos(items, query, *, limit=100, cancelled=None):
    """Search existing indexed thumbnails using Mizansen's shared CLIP model.

    The packaged CLIP tokenizer is primarily English-language: Turkish free
    text is not guaranteed to produce reliable semantic matches yet.
    """
    from .fast_vision import get_classifier
    from .photo_series import scene
    model = get_classifier()
    return rank_indexed_items(items, query, encode_text=model.embed_text,
                              encode_image=scene, limit=limit, cancelled=cancelled)
