"""Pure review filtering for large photo groups; does not access files."""
from .catalog_search import normalized


def build_review_search_index(rows):
    """Cache normalized name/folder text once per catalogue snapshot."""
    return tuple((row.get('uid'), normalized(row.get('payload', {}).get('name', '')),
                  normalized(row.get('payload', {}).get('folder', ''))) for row in rows)


def filter_review_rows(rows, pending_only=False, query='', search_index=None):
    """Filter a whole group before pagination, preserving original order.

    search_index must correspond to the same rows in the same order. The
    caller rebuilds it whenever the catalogue snapshot is replaced.
    """
    term = normalized(query).strip()
    if not term:
        return [row for row in rows if not pending_only or not row.get('reviewed', False)]
    if search_index is None:
        search_index = build_review_search_index(rows)
    if len(search_index) != len(rows) or any(
        row.get('uid') != entry[0] for row, entry in zip(rows, search_index)
    ):
        raise ValueError('Search index and review rows are out of sync')
    return [row for row, (_, name, folder) in zip(rows, search_index)
            if (not pending_only or not row.get('reviewed', False))
            and (term in name or term in folder)]
