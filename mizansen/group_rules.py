"""Persistent user-configurable sub-group hierarchy for Akıllı Gruplar."""
import json
from pathlib import Path

from .paths import BASE

HIERARCHY_FILE = BASE / 'group_hierarchy.json'

DEFAULT_HIERARCHY = {
    'family': ['mother', 'father', 'child', 'sibling', 'relative'],
}


def load_hierarchy(path=None):
    target = Path(path or HIERARCHY_FILE)
    if not target.exists():
        return {k: list(v) for k, v in DEFAULT_HIERARCHY.items()}
    try:
        raw = json.loads(target.read_text(encoding='utf-8'))
        if not isinstance(raw, dict):
            return {k: list(v) for k, v in DEFAULT_HIERARCHY.items()}
        cleaned = {}
        for parent, children in raw.items():
            if isinstance(parent, str) and isinstance(children, list):
                cleaned[parent] = [c for c in dict.fromkeys(children) if isinstance(c, str) and c != parent]
        return cleaned
    except (OSError, ValueError):
        return {k: list(v) for k, v in DEFAULT_HIERARCHY.items()}


def save_hierarchy(data, path=None):
    target = Path(path or HIERARCHY_FILE)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    except OSError:
        pass


def expand_group_codes(code, hierarchy):
    """Return ordered list containing code and all recursive child group codes."""
    result = [code]
    seen = {code}
    idx = 0
    while idx < len(result):
        current = result[idx]
        idx += 1
        for child in hierarchy.get(current, []):
            if child not in seen:
                seen.add(child)
                result.append(child)
    return result


def parent_of(child_code, hierarchy):
    for parent, children in hierarchy.items():
        if child_code in children:
            return parent
    return None


def set_parent_group(child_code, new_parent, path=None, hierarchy=None):
    """Assign child_code under new_parent (or None to detach), preventing cycles."""
    data = dict(hierarchy if hierarchy is not None else load_hierarchy(path))
    # Prevent cycles: new_parent cannot be inside child_code's subtree
    if new_parent is not None and (new_parent == child_code or new_parent in expand_group_codes(child_code, data)):
        return data, False
    # Remove child_code from any previous parent
    for parent in list(data.keys()):
        if child_code in data[parent]:
            data[parent] = [c for c in data[parent] if c != child_code]
            if not data[parent]:
                data.pop(parent, None)
    if new_parent is not None:
        children = data.setdefault(new_parent, [])
        if child_code not in children:
            children.append(child_code)
    save_hierarchy(data, path=path)
    return data, True


def rollup_members(group_cache, code, hierarchy):
    """Return deduplicated list of member items across code and all linked sub-groups."""
    codes = expand_group_codes(code, hierarchy)
    seen = set()
    merged = []
    for c in codes:
        for item in group_cache.get(c, []):
            uid = item.get('uid') or id(item)
            if uid not in seen:
                seen.add(uid)
                merged.append(item)
    return merged
