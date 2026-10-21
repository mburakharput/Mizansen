"""Search the whole selected catalog before pagination; no inferred species."""
from pathlib import Path

def normalized(value):
    return str(value or '').replace('İ', 'i').replace('I', 'ı').casefold()

def store_signature(path):
    result=[]
    for candidate in (Path(path), Path(str(path)+'-wal')):
        try:
            stat=candidate.stat(); result.append((stat.st_mtime_ns, stat.st_size))
        except FileNotFoundError:
            result.append(None)
    return tuple(result)

ALIASES={
    'manzara': {'scenery','doğa','deniz','dağ','orman'},
    'yemek': {'food','içecek','tatlı','kahvaltı'},
    'hayvan': {'animals'},
    'belge': {'documents','evrak','fatura','fiş'},
    'ekran': {'screenshots','ekran görüntüsü'},
    'caps': {'memes','paylaşım'},
    'insan': {'people','self','spouse','couple','family','friends','mixed'},
    'aile': {'family','ailem'}, 'arkadaş': {'friends','arkadaşlar'},
    'eşim': {'spouse','couple'}, 'kendim': {'self','couple'},
}

def matching_records(records,text,tags):
    term=normalized(text).strip()
    if not term: return list(records)
    matched={term}
    for name,aliases in ALIASES.items():
        values={normalized(v) for v in aliases|{name}}
        if term in values: matched.update(values)
    return [r for r in records if
            any(term in normalized(r.get(k)) for k in ('name','folder','date','source'))
            or matched.intersection(tags.get(str(r.get('path','')),set()))]
