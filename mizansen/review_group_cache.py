"""In-memory grouping snapshot for the review screen; no file access."""


def build_group_cache(items, group_codes, group_members):
    """Compute each group once per reload, preserving group order."""
    return {code: group_members(items, code) for code in group_codes}


def cached_group_members(cache, code):
    """Return the selected group's cached membership without recomputation."""
    return cache.get(code, [])
