import hashlib
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QTextEdit, QScrollArea
from .drive_thumbnails import CACHE as DRIVE_CACHE

class MediaDetailsDialog(QDialog):

    def __init__(self, record, parent=None):
        super().__init__(parent)
        self.setWindowTitle('FotoArsiv - Fotograf Ayrintilari')
        self.resize(950, 760)
        layout = QVBoxLayout(self)
        name = QLabel(record['name'])
        name.setStyleSheet('font-size: 18px; font-weight: bold;')
        name.setWordWrap(True)
        layout.addWidget(name)
        preview = QLabel()
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setMinimumHeight(350)
        path = record['path']
        if record['cloud']:
            file_id = path.removeprefix('gdrive://')
            key = hashlib.sha256(file_id.encode('utf-8')).hexdigest()
            image_path = DRIVE_CACHE / f'{key}.jpg'
        else:
            image_path = Path(path)
        pixmap = QPixmap(str(image_path))
        if not pixmap.isNull():
            preview.setPixmap(pixmap.scaled(850, 530, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            preview.setText('Bu dosya icin onizleme bulunamadi.')
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(preview)
        layout.addWidget(scroll)
        details = QTextEdit()
        details.setReadOnly(True)
        details.setMaximumHeight(175)
        size_mb = record['size'] / 1048576
        details.setPlainText(f"Dosya adi: {record['name']}\nTur: {record['kind']}\nBoyut: {size_mb:.2f} MB\nTarih: {record['date'] or 'Bilinmiyor'}\nKaynak: {record['source']}\nKlasor: {record['folder']}\nDepolama: {('Google Drive' if record['cloud'] else 'Yerel disk')}")
        layout.addWidget(details)
