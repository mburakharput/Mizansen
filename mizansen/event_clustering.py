"""Smart trip/event clustering based on consecutive capture dates and shared location."""
from collections import defaultdict
from datetime import date

from .location import safe_folder_name

SHORT_MONTHS = ('Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki', 'Kas', 'Ara')


def _format_range(start_day, end_day):
    if start_day == end_day:
        return f'{start_day.day} {SHORT_MONTHS[start_day.month - 1]}'
    if start_day.month == end_day.month and start_day.year == end_day.year:
        return f'{start_day.day}-{end_day.day} {SHORT_MONTHS[start_day.month - 1]}'
    return (
        f'{start_day.day} {SHORT_MONTHS[start_day.month - 1]}'
        f'-{end_day.day} {SHORT_MONTHS[end_day.month - 1]}'
    )


def assign_trip_labels(records, max_gap_days=2, min_photos=3):
    """Group records with the same resolved place across consecutive days into trip folder names.

    Each record is a dict with keys: 'source', 'place', 'date' (datetime.date | None).
    Returns dict: source -> folder_label (e.g. 'Antalya - Kaş (12-16 Tem)').
    """
    by_place = defaultdict(list)
    for rec in records:
        place = (rec.get('place') or '').strip()
        day = rec.get('date')
        if not place or place == 'Konumsuz' or not isinstance(day, date):
            continue
        by_place[place].append(rec)

    labels = {}
    for place, items in by_place.items():
        ordered = sorted(items, key=lambda r: (r['date'], r['source']))
        clusters = []
        current = [ordered[0]]
        for item in ordered[1:]:
            prev_day = current[-1]['date']
            if (item['date'] - prev_day).days <= max_gap_days:
                current.append(item)
            else:
                clusters.append(current)
                current = [item]
        clusters.append(current)

        for cluster in clusters:
            start_day = cluster[0]['date']
            end_day = cluster[-1]['date']
            if len(cluster) >= min_photos and start_day != end_day:
                folder = safe_folder_name(f'{place} ({_format_range(start_day, end_day)})')
            else:
                folder = safe_folder_name(place)
            for item in cluster:
                labels[item['source']] = folder
    return labels
