"""Read-only health audit of catalog metadata and thumbnail cache.

Never contact Drive or inspect original photos. Missing thumbnails are cache
warnings, NOT missing originals. No database writes.
"""
from collections import Counter
from pathlib import Path


def audit_indexed_items(items, *, preview_exists=None, cancelled=None):
    """Return a summary and stable per-item warnings without mutating records."""
    preview_exists = preview_exists or (lambda path: Path(path).is_file())
    problems = []
    counts = Counter()
    for item in items:
        if cancelled is not None and cancelled.is_set():
            break
        if item.get("state", "active") != "active":
            continue
        counts["active"] += 1
        payload = item.get("payload") or {}
        uid = item.get("uid")
        flags = []
        if not uid:
            flags.append("missing_uid")
        if not payload.get("archive_id"):
            flags.append("missing_archive_id")
        if not payload.get("name"):
            flags.append("missing_name")
        if not any(payload.get(key) for key in ("metadata", "date", "capture_date")):
            flags.append("missing_capture_date")
        thumb = item.get("thumbnail")
        if not thumb or not preview_exists(thumb):
            flags.append("missing_preview_cache")
        if flags:
            problems.append({"uid": uid, "name": payload.get("name") or "",
                             "archive_id": payload.get("archive_id"), "issues": flags})
            for flag in flags:
                counts[flag] += 1
    return {"checked": counts["active"], "warnings": problems,
            "counts": dict(counts), "cancelled": bool(cancelled and cancelled.is_set())}
