"""Read-only virtual memory suggestions from approved catalog metadata."""
from collections import defaultdict
from datetime import datetime
import re

PERSON_LABELS = frozenset(("self", "spouse", "couple", "family", "friends", "mixed"))

def _date(item):
    payload = item.get("payload") or {}
    for key in ("metadata", "date", "capture_date"):
        raw = str(payload.get(key) or "").strip()
        if not raw:
            continue
        try:
            if re.fullmatch(r"\d{4}:\d{2}:\d{2}(?: \d{2}:\d{2}:\d{2})?", raw):
                raw = raw.replace(":", "-", 2)
            date = datetime.fromisoformat(raw.replace("Z", "+00:00")).date()
            if 1970 <= date.year <= 2100:
                return date
        except ValueError:
            continue
    return None

def suggest_memories(items, *, archive_id=None, minimum=2, cancelled=None):
    """Suggest groups by archive, capture date and approved label; no writes."""
    if not isinstance(minimum, int) or minimum < 2:
        raise ValueError("En az iki fotoğraf gereklidir.")
    buckets = defaultdict(list)
    for item in items:
        if cancelled is not None and cancelled.is_set():
            break
        if item.get("state", "active") != "active":
            continue
        payload = item.get("payload") or {}
        current_archive = payload.get("archive_id")
        if archive_id is not None and current_archive != archive_id:
            continue
        if not item.get("uid") or not item.get("thumbnail"):
            continue
        if str(payload.get("kind") or "").casefold() in ("video", "videos"):
            continue
        date = _date(item)
        if date is None:
            continue
        labels = set(item.get("labels") or ())
        labels.discard("review")
        labels.discard("people")
        eligible = sorted(label for label in labels
                          if label not in PERSON_LABELS or bool(item.get("reviewed")))
        for label in eligible:
            buckets[(current_archive, date.isoformat(), label)].append(str(item["uid"]))
    result = []
    for (current_archive, date, label), uids in sorted(buckets.items(), key=lambda p: p[0]):
        unique_uids = list(dict.fromkeys(uids))
        if len(unique_uids) >= minimum:
            result.append({
                "archive_id": current_archive, "date": date, "label": label,
                "count": len(unique_uids), "uids": unique_uids,
                "suggested_title": f"{date} · {label}", "status": "suggestion",
            })
    return result
