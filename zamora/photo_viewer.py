"""Photo viewer hosted inside the main Zamora page stack."""
from pathlib import Path
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea
from .drive_full_preview import PreviewWorker


class PhotoViewer(QWidget):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.generation = 0
        self.workers = []
        self.pixmap = None
        self.zoom = 1.0
        self.auto_fit = True
        self.return_index = 1
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        self.back = QPushButton('← Galeriye Dön')
        self.back.clicked.connect(self.go_back)
        self.title = QLabel()
        self.title.setWordWrap(True)
        header.addWidget(self.back)
        header.addWidget(self.title, 1)
        layout.addLayout(header)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.image)
        layout.addWidget(self.scroll, 1)
        buttons = QHBoxLayout()
        self.minus = QPushButton('− Küçült')
        self.plus = QPushButton('+ Büyüt')
        self.fit = QPushButton('Ekrana Sığdır')
        self.minus.clicked.connect(lambda: self.set_zoom(self.zoom / 1.25))
        self.plus.clicked.connect(lambda: self.set_zoom(self.zoom * 1.25))
        self.fit.clicked.connect(self.fit_image)
        for button in (self.minus, self.plus, self.fit):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.set_controls(False)

    def set_controls(self, enabled):
        for button in (self.minus, self.plus, self.fit):
            button.setEnabled(enabled)

    def cancel(self):
        self.generation += 1
        for worker in self.workers:
            worker.requestInterruption()

    def open_record(self, record):
        self.cancel()
        generation = self.generation
        self.pixmap = None
        self.image.clear()
        self.image.resize(1, 1)
        self.set_controls(False)
        self.title.setText(record.get('name', 'Fotoğraf'))
        self.status.setText('Fotoğraf yükleniyor…')
        if record.get('cloud'):
            file_id = record.get('path', '').removeprefix('gdrive://')
            if not file_id:
                self.show_error('Google Drive dosya kimliği bulunamadı.')
                return
            self.status.setText('Google Drive önizlemesi yükleniyor…')
            worker = PreviewWorker(file_id, record.get('modified_time', ''), self.owner)
            self.workers.append(worker)
            worker.ready.connect(lambda path, g=generation: self.show_image(path) if g == self.generation else None)
            worker.error.connect(lambda message, g=generation: self.show_error(message) if g == self.generation else None)
            worker.finished.connect(lambda w=worker: self.worker_finished(w))
            worker.start()
        else:
            self.show_image(record.get('path', ''))

    def worker_finished(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)
        worker.deleteLater()
        if getattr(self.owner, '_closing_preview', False) and not self.workers:
            self.owner.close()

    def show_error(self, message):
        self.status.setText('Önizleme açılamadı: ' + message)
        self.set_controls(False)

    def show_image(self, path):
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            self.show_error('Fotoğrafa ulaşılamıyor. Dosyayı veya disk bağlantısını kontrol edin.')
            return
        self.pixmap = pixmap
        self.status.setText(f'{pixmap.width()} × {pixmap.height()} piksel')
        self.set_controls(True)
        self.fit_image()
        QTimer.singleShot(0, self.fit_image)

    def set_zoom(self, value, fit=False):
        if self.pixmap is None:
            return
        self.auto_fit = fit
        self.zoom = max(0.01, min(value, 4.0))
        scaled = self.pixmap.scaled(max(1, int(self.pixmap.width()*self.zoom)),
                                    max(1, int(self.pixmap.height()*self.zoom)),
                                    Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
        self.image.setPixmap(scaled)
        self.image.resize(scaled.size())

    def fit_image(self):
        if self.pixmap is None:
            return
        size = self.scroll.viewport().size()
        self.set_zoom(min(max(1,size.width()-4)/self.pixmap.width(),
                          max(1,size.height()-4)/self.pixmap.height(), 1.0), fit=True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.auto_fit:
            QTimer.singleShot(0, self.fit_image)

    def go_back(self):
        self.cancel()
        self.owner.pages.setCurrentIndex(self.return_index)

    def hideEvent(self, event):
        self.cancel()
        super().hideEvent(event)
