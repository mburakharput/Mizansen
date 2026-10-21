import sqlite3
from pathlib import Path
from .paths import BASE
DB_PATH = BASE / 'fotoarsiv.db'

class CatalogConnection(sqlite3.Connection):
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()

def connect():
    db = sqlite3.connect(DB_PATH, timeout=30, factory=CatalogConnection)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA foreign_keys=ON')
    return db

def initialize():
    with connect() as db:
        db.execute('CREATE TABLE IF NOT EXISTS archives(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,kind TEXT NOT NULL,location TEXT NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS media(id INTEGER PRIMARY KEY AUTOINCREMENT,archive_id INTEGER NOT NULL,path TEXT NOT NULL,filename TEXT NOT NULL,media_type TEXT NOT NULL,size INTEGER NOT NULL,capture_date TEXT,date_source TEXT,FOREIGN KEY(archive_id) REFERENCES archives(id),UNIQUE(archive_id,path))')
        columns = {row[1] for row in db.execute('PRAGMA table_info(media)')}
        if 'availability' not in columns:
            db.execute("\n                ALTER TABLE media\n                ADD COLUMN availability TEXT NOT NULL\n                DEFAULT 'available'\n            ")
        if 'seen_run' not in columns:
            db.execute('\n                ALTER TABLE media\n                ADD COLUMN seen_run TEXT\n            ')
        db.execute('\n            CREATE TABLE IF NOT EXISTS archives (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                name TEXT NOT NULL,\n                kind TEXT NOT NULL,\n                location TEXT NOT NULL\n            )\n        ')
        db.execute('\n            CREATE TABLE IF NOT EXISTS media (\n                id INTEGER PRIMARY KEY AUTOINCREMENT,\n                archive_id INTEGER NOT NULL,\n                path TEXT NOT NULL,\n                filename TEXT NOT NULL,\n                media_type TEXT NOT NULL,\n                size INTEGER NOT NULL,\n                capture_date TEXT,\n                date_source TEXT,\n                FOREIGN KEY (archive_id) REFERENCES archives(id),\n                UNIQUE(archive_id, path)\n            )\n        ')

def add_archive(name, kind, location):
    with connect() as db:
        cursor = db.execute('INSERT INTO archives(name, kind, location) VALUES (?, ?, ?)', (name, kind, location))
        return cursor.lastrowid

def list_archives():
    with connect() as db:
        return db.execute('SELECT id, name, kind, location FROM archives ORDER BY id').fetchall()

def save_media(db, archive_id, path, filename, media_type, size, capture_date, date_source):
    db.execute('\n        INSERT INTO media(\n            archive_id, path, filename, media_type,\n            size, capture_date, date_source\n        )\n        VALUES (?, ?, ?, ?, ?, ?, ?)\n        ON CONFLICT(archive_id, path) DO UPDATE SET\n            filename=excluded.filename,\n            media_type=excluded.media_type,\n            size=excluded.size,\n            capture_date=excluded.capture_date,\n            date_source=excluded.date_source\n    ', (archive_id, path, filename, media_type, size, capture_date, date_source))

def list_media(archive_id=None, limit=5000):
    query = '\n        SELECT archives.name, media.filename, media.media_type,\n               media.capture_date, media.date_source,\n               media.size, media.path\n        FROM media\n        JOIN archives ON archives.id = media.archive_id\n    '
    params = []
    if archive_id is not None:
        query += ' WHERE media.archive_id = ?'
        params.append(archive_id)
    query += '\n        ORDER BY media.capture_date DESC, media.filename\n        LIMIT ?\n    '
    params.append(limit)
    with connect() as db:
        return db.execute(query, params).fetchall()

def media_count(archive_id=None):
    with connect() as db:
        if archive_id is None:
            return db.execute('SELECT COUNT(*) FROM media').fetchone()[0]
        return db.execute('SELECT COUNT(*) FROM media WHERE archive_id=?', (archive_id,)).fetchone()[0]

def mark_scan_seen(db, archive_id, path, run_id):
    db.execute("\n        UPDATE media\n        SET seen_run = ?, availability = 'available'\n        WHERE archive_id = ? AND path = ?\n    ", (run_id, archive_id, path))

def mark_unseen_missing(db, archive_id, run_id):
    result = db.execute("\n        UPDATE media\n        SET availability = 'missing'\n        WHERE archive_id = ?\n          AND (seen_run IS NULL OR seen_run != ?)\n    ", (archive_id, run_id))
    return result.rowcount

def availability_counts(archive_id):
    with connect() as db:
        rows = db.execute('\n            SELECT availability, COUNT(*)\n            FROM media\n            WHERE archive_id = ?\n            GROUP BY availability\n        ', (archive_id,)).fetchall()
    return dict(rows)
