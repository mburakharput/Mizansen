"""Persistent user-configurable sub-group hierarchy and custom groups for Akıllı Gruplar."""
import json
import re
from pathlib import Path

from .paths import BASE

HIERARCHY_FILE = BASE / 'group_hierarchy.json'

DEFAULT_HIERARCHY = {
    'family': ['mother', 'father', 'child', 'sibling', 'relative'],
}


def _load_raw(path=None):
    target = Path(path or HIERARCHY_FILE)
    if not target.exists():
        return {'hierarchy': {k: list(v) for k, v in DEFAULT_HIERARCHY.items()}, 'custom_groups': {}, 'order': []}
    try:
        raw = json.loads(target.read_text(encoding='utf-8'))
        if not isinstance(raw, dict):
            return {'hierarchy': {k: list(v) for k, v in DEFAULT_HIERARCHY.items()}, 'custom_groups': {}, 'order': []}
        # Support both new wrapper format and legacy flat dict format
        if 'hierarchy' in raw and isinstance(raw['hierarchy'], dict):
            h_raw = raw['hierarchy']
            custom = raw.get('custom_groups') if isinstance(raw.get('custom_groups'), dict) else {}
            order = raw.get('order') if isinstance(raw.get('order'), list) else []
        else:
            h_raw = raw
            custom = {}
            order = []
        cleaned = {}
        for parent, children in h_raw.items():
            if isinstance(parent, str) and isinstance(children, list):
                cleaned[parent] = [c for c in dict.fromkeys(children) if isinstance(c, str) and c != parent]
        return {
            'hierarchy': cleaned,
            'custom_groups': {str(k): str(v) for k, v in custom.items() if str(k).startswith('custom_')},
            'order': [c for c in dict.fromkeys(order) if isinstance(c, str)],
        }
    except (OSError, ValueError):
        return {'hierarchy': {k: list(v) for k, v in DEFAULT_HIERARCHY.items()}, 'custom_groups': {}, 'order': []}


def _save_raw(state, path=None):
    target = Path(path or HIERARCHY_FILE)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
    except OSError:
        pass


def load_hierarchy(path=None):
    return _load_raw(path)['hierarchy']


def load_custom_groups(path=None):
    return _load_raw(path)['custom_groups']


def load_group_order(path=None):
    return _load_raw(path)['order']


def reorder_group(source_code, target_code, place_after=False, current_order=None, path=None):
    """Move source_code before/after target_code persistently within sibling or global order."""
    if not source_code or not target_code or source_code == target_code:
        return False
    state = _load_raw(path)
    hierarchy = state['hierarchy']
    src_parent = parent_of(source_code, hierarchy)
    dst_parent = parent_of(target_code, hierarchy)

    # Reorder directly inside the parent's children list when both share the same parent.
    if src_parent is not None and src_parent == dst_parent:
        siblings = [c for c in hierarchy.get(src_parent, []) if c != source_code]
        if target_code not in siblings:
            return False
        idx = siblings.index(target_code) + (1 if place_after else 0)
        siblings.insert(idx, source_code)
        hierarchy[src_parent] = siblings
        state['hierarchy'] = hierarchy
        _save_raw(state, path=path)
        return True

    # Otherwise persist in the top-level display order list.
    order = [c for c in dict.fromkeys(current_order or state['order']) if c != source_code]
    if target_code not in order:
        order.append(target_code)
    idx = order.index(target_code) + (1 if place_after else 0)
    order.insert(idx, source_code)
    state['order'] = order
    _save_raw(state, path=path)
    return True


def save_hierarchy(data, path=None):
    state = _load_raw(path)
    state['hierarchy'] = data
    _save_raw(state, path=path)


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
    state = _load_raw(path)
    data = {k: list(v) for k, v in (hierarchy if hierarchy is not None else state['hierarchy']).items()}
    if new_parent is not None and (new_parent == child_code or new_parent in expand_group_codes(child_code, data)):
        return data, False
    for parent in list(data.keys()):
        if child_code in data[parent]:
            data[parent] = [c for c in data[parent] if c != child_code]
            if not data[parent]:
                data.pop(parent, None)
    if new_parent is not None:
        children = data.setdefault(new_parent, [])
        if child_code not in children:
            children.append(child_code)
    state['hierarchy'] = data
    _save_raw(state, path=path)
    return data, True


def add_custom_group(name, parent_code=None, path=None):
    """Create a persistent custom group (optionally nested under parent_code)."""
    clean = str(name or '').strip()
    if not clean:
        return None, None
    state = _load_raw(path)
    slug = re.sub(r'[^a-z0-9]+', '_', clean.lower()).strip('_') or 'grup'
    code = f'custom_{slug}'
    idx = 2
    while code in state['custom_groups']:
        code = f'custom_{slug}_{idx}'
        idx += 1
    state['custom_groups'][code] = clean
    if parent_code:
        children = state['hierarchy'].setdefault(parent_code, [])
        if code not in children:
            children.append(code)
    _save_raw(state, path=path)
    return code, clean


def delete_custom_group(code, path=None):
    """Remove a custom group and detach it from any parent/children."""
    if not str(code).startswith('custom_'):
        return False
    state = _load_raw(path)
    if code not in state['custom_groups']:
        return False
    state['custom_groups'].pop(code, None)
    state['hierarchy'].pop(code, None)
    for parent in list(state['hierarchy'].keys()):
        if code in state['hierarchy'][parent]:
            state['hierarchy'][parent] = [c for c in state['hierarchy'][parent] if c != code]
            if not state['hierarchy'][parent]:
                state['hierarchy'].pop(parent, None)
    _save_raw(state, path=path)
    return True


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
