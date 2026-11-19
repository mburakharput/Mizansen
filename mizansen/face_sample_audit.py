"""Read-only review of archive-scoped face reference samples.

This module NEVER merges people, changes labels, or writes to databases.
Similarity is a review hint, not proof of identity or a relationship.
"""
import json
import math
from collections import Counter


def _vector(row):
    try:
        raw = row.get("vector")
        values = json.loads(raw) if isinstance(raw, str) else raw
        values = [float(value) for value in values]
        if not values or len(values) > 4096 or not all(math.isfinite(v) for v in values):
            return None
        norm = math.sqrt(sum(v*v for v in values))
        if norm <= 1e-8:
            return None
        return tuple(v/norm for v in values)
    except (TypeError, ValueError, OverflowError):
        return None


def audit_face_samples(rows, *, archive, max_warnings=100, cancelled=None):
    """Analyze only explicit samples belonging to one requested archive.

    Report suspicious within-person inconsistencies and possible cross-person
    conflicts, preserving all current user choices and records.
    """
    if archive is None:
        raise ValueError("Tek bir arşiv seçilmelidir.")
    if not isinstance(max_warnings, int) or not 1 <= max_warnings <= 1000:
        raise ValueError("Uyarı sınırı 1-1000 arasında olmalıdır.")
    wanted = str(archive)
    valid = []
    counts = Counter()
    invalid = 0
    for row in rows:
        if cancelled is not None and cancelled.is_set():
            break
        if str(row.get("archive", "")) != wanted:
            continue
        person = str(row.get("person") or "").strip()
        role = str(row.get("role") or "").strip()
        vector = _vector(row)
        if not person or not role or vector is None:
            invalid += 1
            continue
        counts[person] += 1
        valid.append((person, role, vector))
    warnings = []
    for later, (person, role, vector) in enumerate(valid):
        if cancelled is not None and cancelled.is_set():
            break
        for earlier in range(later):
            other_person, other_role, other_vector = valid[earlier]
            if len(vector) != len(other_vector):
                continue
            similarity = sum(a*b for a, b in zip(vector, other_vector))
            if person == other_person and similarity < 0.45:
                category = "inconsistent_same_person"
            elif person != other_person and similarity >= 0.50:
                category = "possible_cross_person_conflict"
            else:
                continue
            if len(warnings) < max_warnings:
                warnings.append({
                    "issue": category,
                    "person_a": other_person,
                    "person_b": person,
                    "score": round(similarity, 3),
                })
    return {
        "archive": wanted,
        "people": len(counts),
        "samples": len(valid),
        "invalid_samples": invalid,
        "counts": dict(sorted(counts.items())),
        "warnings": warnings,
        "limited": len(warnings) >= max_warnings,
        "cancelled": bool(cancelled and cancelled.is_set()),
    }
