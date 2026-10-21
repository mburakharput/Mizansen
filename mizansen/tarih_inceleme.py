"""Date review center integrated into Mizansen main window or runnable standalone."""
import sys
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QTextEdit, QPushButton,
    QComboBox, QDateEdit, QMessageBox, QSplitter
)
from . import database
from .dosya_adi_tarih import find_filename_date, capture_day
from .tarih_analizi import extract_years
from .drive_thumbnails import CACHE
from .drive_full_preview import PreviewDialog


def initialize_reviews():
    with database.connect() as db:
        db.execute('''
            CREATE TABLE IF NOT EXISTS date_reviews (
                archive_id INTEGER NOT NULL,
                drive_id TEXT NOT NULL,
                approved_date TEXT NOT NULL,
                reviewed_at TEXT NOT NULL,
                PRIMARY KEY (archive_id, drive_id),
                FOREIGN KEY (archive_id) REFERENCES archives(id)
            )
        ''')


def load_records(archive_id=None):
    with database.connect() as db:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        if 'archive_settings' not in tables or 'drive_media' not in tables:
            return []
        query = "SELECT s.archive_id, s.root_folder_id FROM archive_settings s JOIN archives a ON a.id = s.archive_id WHERE a.kind = 'google_drive'"
        if archive_id:
            archive = db.execute(query + " AND s.archive_id = ?", (archive_id,)).fetchone()
        else:
            archive = db.execute(query + " ORDER BY s.archive_id LIMIT 1").fetchone()

        if not archive:
            return []
        aid, root_id = archive
        rows = db.execute("""
            WITH RECURSIVE subtree(id) AS (
                SELECT ?
                UNION
                SELECT f.drive_id
                FROM drive_folders f
                JOIN subtree s ON f.parent_id = s.id
                WHERE f.archive_id = ?
            )
            SELECT
                d.drive_id,
                d.name,
                d.folder_path,
                d.capture_time,
                r.approved_date
            FROM drive_media d
            JOIN subtree s ON d.parent_id = s.id
            LEFT JOIN date_reviews r
              ON r.archive_id = d.archive_id
             AND r.drive_id = d.drive_id
            WHERE d.archive_id = ?
              AND d.mime_type LIKE 'image/%'
        """, (root_id, aid, aid)).fetchall()

    records = []
    for file_id, name, folder, capture, approved in rows:
        proposal, confidence = find_filename_date(name)
        known = capture_day(capture)
        years = extract_years(folder or '')
        if proposal is None and known is None:
            status = 'Tarih belirsiz'
        elif proposal is not None and known is not None and (proposal.date() != known):
            status = 'Metadata çelişkisi'
        elif proposal is not None and known is None:
            if years and proposal.year not in years:
                status = 'Klasör çelişkisi'
            else:
                continue
        else:
            continue
        records.append({
            'archive_id': aid,
            'id': file_id,
            'name': name,
            'folder': folder or '',
            'capture': capture or '',
            'proposal': proposal,
            'confidence': confidence,
            'years': years,
            'status': status,
            'approved': approved
        })
    records.sort(key=lambda r: (r['status'], r['name'].casefold()))
    return records


class DateReviewPage(QWidget):
    def __init__(self, owner=None):
        super().__init__(owner)
        self.owner = owner
        initialize_reviews()
        self.records = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(12)

        # Başlık ve Bilgilendirme
        top_box = QHBoxLayout()
        heading = QLabel('Tarih İnceleme ve Doğrulama Merkezi')
        heading.setObjectName('SectionHeading')
        top_box.addWidget(heading)
        top_box.addStretch()

        self.refresh_btn = QPushButton('🔄 Yenile')
        self.refresh_btn.clicked.connect(self.reload)
        top_box.addWidget(self.refresh_btn)
        layout.addLayout(top_box)

        self.summary = QLabel()
        self.summary.setStyleSheet('background: #FFFCF7; border: 1px solid #E7DFD2; border-radius: 8px; padding: 8px;')
        layout.addWidget(self.summary)

        # Filtre
        filter_box = QHBoxLayout()
        filter_box.addWidget(QLabel('İnceleme Filtresi:'))
        self.filter = QComboBox()
        self.filter.addItems(['Tüm incelemeler', 'Klasör çelişkisi', 'Tarih belirsiz', 'Metadata çelişkisi', 'Onaylananlar'])
        self.filter.currentIndexChanged.connect(self.populate)
        filter_box.addWidget(self.filter, 1)
        layout.addLayout(filter_box)

        # Ana Bölüm (Splitter)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter, 1)

        self.photo_list = QListWidget()
        self.photo_list.currentItemChanged.connect(self.show_selected)
        splitter.addWidget(self.photo_list)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.image = QLabel('İncelemek için fotoğraf seçin.')
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumHeight(240)
        self.image.setStyleSheet('background: #EDE8DF; border-radius: 12px;')
        right_layout.addWidget(self.image)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        right_layout.addWidget(self.details, 1)

        right_layout.addWidget(QLabel('Onaylanacak çekim tarihi:'))
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat('dd.MM.yyyy')
        self.date_input.setMinimumDate(QDate(1900, 1, 1))
        self.date_input.setMaximumDate(QDate.currentDate())
        right_layout.addWidget(self.date_input)

        btn_box = QHBoxLayout()
        self.preview_button = QPushButton('Büyük Önizleme')
        self.preview_button.clicked.connect(self.open_preview)

        self.approve_button = QPushButton('Tarihi Onayla')
        self.approve_button.setObjectName('MizansenPrimary')
        self.approve_button.clicked.connect(self.approve_date)

        self.undo_button = QPushButton('Onayı Kaldır')
        self.undo_button.clicked.connect(self.remove_approval)

        btn_box.addWidget(self.preview_button)
        btn_box.addWidget(self.approve_button)
        btn_box.addWidget(self.undo_button)
        right_layout.addLayout(btn_box)

        splitter.addWidget(right)
        splitter.setSizes([380, 820])

        self.reload()

    def reload(self):
        archive_id = None
        if self.owner and hasattr(self.owner, 'source_combo'):
            archive_id = self.owner.source_combo.currentData()
        try:
            self.records = load_records(archive_id)
        except Exception:
            self.records = []
        self.populate()

    def current_record(self):
        item = self.photo_list.currentItem()
        if not item:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def populate(self, *_):
        mode = self.filter.currentText()
        self.photo_list.clear()
        selected = []
        for record in self.records:
            if mode == 'Onaylananlar':
                if not record['approved']:
                    continue
            elif mode != 'Tüm incelemeler':
                if record['status'] != mode:
                    continue
            selected.append(record)
            label = ('[ONAYLI] ' if record['approved'] else '') + record['name'] + ' | ' + record['status']
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, record)
            self.photo_list.addItem(item)
        approved_count = sum((bool(r['approved']) for r in self.records))
        self.summary.setText(f'<b>İnceleme kaydı:</b> {len(self.records):,} · <b>Onaylanan:</b> {approved_count:,} · <b>Bu filtrede:</b> {len(selected):,}')
        if self.photo_list.count():
            self.photo_list.setCurrentRow(0)
        else:
            self.image.setText('Bu kategoride incelenecek kayıt bulunamadı.')
            self.details.clear()

    def show_selected(self, *_):
        record = self.current_record()
        if not record:
            return
        key = hashlib.sha256(record['id'].encode('utf-8')).hexdigest()
        path = CACHE / f'{key}.jpg'
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.image.setText('Küçük resim önbellekte yok.')
        else:
            self.image.setPixmap(pixmap.scaled(520, 300, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        proposal = record['proposal']
        self.details.setPlainText(
            f"Dosya: {record['name']}\n"
            f"Klasör: {record['folder']}\n"
            f"Durum: {record['status']}\n"
            f"Metadata tarihi: {record['capture'] or 'Yok'}\n"
            f"Dosya adı önerisi: {(proposal.isoformat() if proposal else 'Yok')}\n"
            f"Öneri güveni: {record['confidence']}\n"
            f"Klasör yılları: {record['years'] or 'Yok'}\n"
            f"Onaylanan tarih: {record['approved'] or 'Yok'}"
        )
        if record['approved']:
            date = QDate.fromString(record['approved'], 'yyyy-MM-dd')
        elif proposal:
            date = QDate(proposal.year, proposal.month, proposal.day)
        elif record['capture']:
            known = capture_day(record['capture'])
            date = QDate(known.year, known.month, known.day) if known else QDate.currentDate()
        else:
            date = QDate.currentDate()
        self.date_input.setDate(date)

    def open_preview(self):
        record = self.current_record()
        if not record:
            return
        if hasattr(self.owner, 'open_media_record'):
            self.owner.open_media_record(dict(name=record['name'], path='gdrive://'+record['id'], kind='Fotoğraf', cloud=True), [])
            return
        dialog = PreviewDialog(record['id'], record['name'], '', self)
        dialog.exec()

    def approve_date(self):
        record = self.current_record()
        if not record:
            return
        selected_date = self.date_input.date()
        date_text = selected_date.toString('yyyy-MM-dd')
        answer = QMessageBox.question(
            self, 'Tarih Onayı',
            f"{record['name']} için {date_text} tarihi katalogda onaylansın mı?\n\nAsıl dosya değişmeyecektir."
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        with database.connect() as db:
            db.execute('''
                INSERT INTO date_reviews (
                    archive_id, drive_id, approved_date, reviewed_at
                ) VALUES (?, ?, ?, ?)
                ON CONFLICT(archive_id, drive_id)
                DO UPDATE SET
                    approved_date=excluded.approved_date,
                    reviewed_at=excluded.reviewed_at
            ''', (record['archive_id'], record['id'], date_text, datetime.now().isoformat(timespec='seconds')))
        record['approved'] = date_text
        self.populate()

    def remove_approval(self):
        record = self.current_record()
        if not record or not record['approved']:
            return
        answer = QMessageBox.question(self, 'Onayı Kaldır', 'Bu katalog tarih onayı kaldırılsın mı?')
        if answer != QMessageBox.StandardButton.Yes:
            return
        with database.connect() as db:
            db.execute('DELETE FROM date_reviews WHERE archive_id = ? AND drive_id = ?', (record['archive_id'], record['id']))
        record['approved'] = None
        self.populate()


class DateReviewWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Mizansen - Tarih İnceleme Merkezi')
        self.resize(1200, 780)
        self.page = DateReviewPage(self)
        self.setCentralWidget(self.page)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    try:
        window = DateReviewWindow()
        window.show()
        sys.exit(app.exec())
    except (RuntimeError, sqlite3.Error) as error:
        print('HATA:', error)
        sys.exit(1)
