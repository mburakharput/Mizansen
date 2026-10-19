import sys
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QListWidget, QListWidgetItem, QTextEdit, QPushButton, QComboBox, QDateEdit, QMessageBox, QSplitter
from . import database
from .dosya_adi_tarih import find_filename_date, capture_day
from .tarih_analizi import extract_years
from .drive_thumbnails import CACHE
from .drive_full_preview import PreviewDialog

def initialize_reviews():
    with database.connect() as db:
        db.execute('\n            CREATE TABLE IF NOT EXISTS date_reviews (\n                archive_id INTEGER NOT NULL,\n                drive_id TEXT NOT NULL,\n                approved_date TEXT NOT NULL,\n                reviewed_at TEXT NOT NULL,\n                PRIMARY KEY (archive_id, drive_id),\n                FOREIGN KEY (archive_id)\n                    REFERENCES archives(id)\n            )\n        ')

def load_records():
    with database.connect() as db:
        archive = db.execute("\n            SELECT s.archive_id, s.root_folder_id\n            FROM archive_settings s\n            JOIN archives a ON a.id = s.archive_id\n            WHERE a.kind = 'google_drive'\n            ORDER BY s.archive_id\n            LIMIT 1\n        ").fetchone()
        if not archive:
            raise RuntimeError('Google Drive arsiv koku bulunamadi.')
        archive_id, root_id = archive
        rows = db.execute("\n            WITH RECURSIVE subtree(id) AS (\n                SELECT ?\n                UNION\n                SELECT f.drive_id\n                FROM drive_folders f\n                JOIN subtree s ON f.parent_id = s.id\n                WHERE f.archive_id = ?\n            )\n            SELECT\n                d.drive_id,\n                d.name,\n                d.folder_path,\n                d.capture_time,\n                r.approved_date\n            FROM drive_media d\n            JOIN subtree s ON d.parent_id = s.id\n            LEFT JOIN date_reviews r\n              ON r.archive_id = d.archive_id\n             AND r.drive_id = d.drive_id\n            WHERE d.archive_id = ?\n              AND d.mime_type LIKE 'image/%'\n        ", (root_id, archive_id, archive_id)).fetchall()
    records = []
    for file_id, name, folder, capture, approved in rows:
        proposal, confidence = find_filename_date(name)
        known = capture_day(capture)
        years = extract_years(folder or '')
        if proposal is None and known is None:
            status = 'Tarih belirsiz'
        elif proposal is not None and known is not None and (proposal.date() != known):
            status = 'Metadata celiskisi'
        elif proposal is not None and known is None:
            if years and proposal.year not in years:
                status = 'Klasor celiskisi'
            else:
                continue
        else:
            continue
        records.append({'archive_id': archive_id, 'id': file_id, 'name': name, 'folder': folder or '', 'capture': capture or '', 'proposal': proposal, 'confidence': confidence, 'years': years, 'status': status, 'approved': approved})
    records.sort(key=lambda r: (r['status'], r['name'].casefold()))
    return records

class DateReviewWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle('FotoArsiv v1.3 - Tarih Inceleme Merkezi')
        self.resize(1200, 780)
        initialize_reviews()
        self.records = load_records()
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        heading = QLabel('FotoArsiv | Tarih Inceleme Merkezi')
        heading.setStyleSheet('font-size: 21px; font-weight: bold;padding: 10px;')
        layout.addWidget(heading)
        self.summary = QLabel()
        layout.addWidget(self.summary)
        self.filter = QComboBox()
        self.filter.addItems(['Tum incelemeler', 'Klasor celiskisi', 'Tarih belirsiz', 'Metadata celiskisi', 'Onaylananlar'])
        self.filter.currentIndexChanged.connect(self.populate)
        layout.addWidget(self.filter)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)
        self.photo_list = QListWidget()
        self.photo_list.currentItemChanged.connect(self.show_selected)
        splitter.addWidget(self.photo_list)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.image = QLabel('Incelemek icin fotograf sec.')
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setMinimumHeight(240)
        right_layout.addWidget(self.image)
        self.details = QTextEdit()
        self.details.setReadOnly(True)
        right_layout.addWidget(self.details)
        right_layout.addWidget(QLabel('Onaylanacak cekim tarihi:'))
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDisplayFormat('dd.MM.yyyy')
        self.date_input.setMinimumDate(QDate(1900, 1, 1))
        self.date_input.setMaximumDate(QDate.currentDate())
        right_layout.addWidget(self.date_input)
        self.preview_button = QPushButton('Yuksek Kaliteli Onizleme')
        self.preview_button.clicked.connect(self.open_preview)
        right_layout.addWidget(self.preview_button)
        self.approve_button = QPushButton('Tarihi Onayla')
        self.approve_button.clicked.connect(self.approve_date)
        right_layout.addWidget(self.approve_button)
        self.undo_button = QPushButton('Onayi Kaldir')
        self.undo_button.clicked.connect(self.remove_approval)
        right_layout.addWidget(self.undo_button)
        splitter.addWidget(right)
        splitter.setSizes([420, 780])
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
            elif mode != 'Tum incelemeler':
                if record['status'] != mode:
                    continue
            selected.append(record)
            label = ('[ONAYLI] ' if record['approved'] else '') + record['name'] + ' | ' + record['status']
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, record)
            self.photo_list.addItem(item)
        approved_count = sum((bool(r['approved']) for r in self.records))
        self.summary.setText(f'Inceleme kaydi: {len(self.records)} | Onaylanan: {approved_count} | Bu filtrede: {len(selected)}')
        if self.photo_list.count():
            self.photo_list.setCurrentRow(0)
        else:
            self.image.clear()
            self.details.clear()

    def show_selected(self, *_):
        record = self.current_record()
        if not record:
            return
        key = hashlib.sha256(record['id'].encode('utf-8')).hexdigest()
        path = CACHE / f'{key}.jpg'
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.image.setText('Kucuk resim onbellekte yok.')
        else:
            self.image.setPixmap(pixmap.scaled(520, 300, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        proposal = record['proposal']
        self.details.setPlainText(f"Dosya: {record['name']}\nKlasor: {record['folder']}\nDurum: {record['status']}\nMetadata tarihi: {record['capture'] or 'Yok'}\nDosya adi onerisi: {(proposal.isoformat() if proposal else 'Yok')}\nOneri guveni: {record['confidence']}\nKlasor yillari: {record['years'] or 'Yok'}\nOnaylanan tarih: {record['approved'] or 'Yok'}")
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
        dialog = PreviewDialog(record['id'], record['name'], '', self)
        dialog.exec()

    def approve_date(self):
        record = self.current_record()
        if not record:
            return
        selected_date = self.date_input.date()
        date_text = selected_date.toString('yyyy-MM-dd')
        answer = QMessageBox.question(self, 'Tarih Onayi', f"{record['name']} icin {date_text} tarihi katalogda onaylansin mi?\n\nGoogle Drive dosyasi degismeyecek.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        with database.connect() as db:
            db.execute('\n                INSERT INTO date_reviews (\n                    archive_id, drive_id,\n                    approved_date, reviewed_at\n                )\n                VALUES (?, ?, ?, ?)\n                ON CONFLICT(archive_id, drive_id)\n                DO UPDATE SET\n                    approved_date=excluded.approved_date,\n                    reviewed_at=excluded.reviewed_at\n            ', (record['archive_id'], record['id'], date_text, datetime.now().isoformat(timespec='seconds')))
        record['approved'] = date_text
        self.populate()

    def remove_approval(self):
        record = self.current_record()
        if not record or not record['approved']:
            return
        answer = QMessageBox.question(self, 'Onayi Kaldir', 'Bu katalog tarih onayi kaldirilsin mi?')
        if answer != QMessageBox.StandardButton.Yes:
            return
        with database.connect() as db:
            db.execute('\n                DELETE FROM date_reviews\n                WHERE archive_id = ? AND drive_id = ?\n            ', (record['archive_id'], record['id']))
        record['approved'] = None
        self.populate()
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
