import sys
import hashlib
import io
import warnings
from pathlib import Path
from PIL import Image, ImageOps
from googleapiclient.http import MediaIoBaseDownload
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QMessageBox
from . import database
from .drive_auth import connect
from .paths import BASE
CACHE = BASE / 'drive_preview_cache'
CACHE.mkdir(exist_ok=True)
MAX_DOWNLOAD = 25 * 1024 * 1024
MAX_PIXELS = 50000000
MAX_SIDE = 2200
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

class PreviewWorker(QThread):
    ready = Signal(str)
    error = Signal(str)

    def __init__(self, file_id, modified_time, parent=None):
        super().__init__(parent)
        self.file_id = file_id
        self.modified_time = modified_time or ''

    def cache_path(self):
        identity = self.file_id + '|' + self.modified_time
        key = hashlib.sha256(identity.encode('utf-8')).hexdigest()
        return CACHE / f'{key}.jpg'

    def run(self):
        target = self.cache_path()
        if target.is_file():
            self.ready.emit(str(target))
            return
        temp = target.with_suffix('.tmp')
        try:
            if self.isInterruptionRequested():
                return
            service, session = connect()
            info = service.files().get(fileId=self.file_id, fields='id,mimeType,size,modifiedTime').execute()
            mime = info.get('mimeType', '')
            size = int(info.get('size', 0))
            if not mime.startswith('image/'):
                raise ValueError('Seçilen dosya fotoğraf değil.')
            if size > MAX_DOWNLOAD:
                raise ValueError('Dosya 25 MB sınırını aşıyor.')
            if not size:
                raise ValueError('Dosya boyutu belirlenemedi.')
            live_time = info.get('modifiedTime', '')
            if live_time != self.modified_time:
                self.modified_time = live_time
                target = self.cache_path()
                temp = target.with_suffix('.tmp')
                if target.is_file():
                    self.ready.emit(str(target))
                    return
            buffer = io.BytesIO()
            request = service.files().get_media(fileId=self.file_id)
            downloader = MediaIoBaseDownload(buffer, request, chunksize=256 * 1024)
            completed = False
            while not completed:
                if self.isInterruptionRequested():
                    return
                _, completed = downloader.next_chunk()
                if buffer.tell() > MAX_DOWNLOAD:
                    raise ValueError('İndirme boyutu sınırı aşıldı.')
            if self.isInterruptionRequested():
                return
            buffer.seek(0)
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                with Image.open(buffer) as source:
                    image = ImageOps.exif_transpose(source)
                    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
                    image = image.convert('RGB')
                    image.save(temp, format='JPEG', quality=90)
            if self.isInterruptionRequested():
                return
            temp.replace(target)
            self.ready.emit(str(target))
        except Exception as exc:
            self.error.emit(f'{type(exc).__name__}: {exc}')
        finally:
            try:
                if temp.exists():
                    temp.unlink()
            except OSError:
                pass

class VideoPreviewWorker(PreviewWorker):
    """Download bounded video to disk, preserving image-only preview safeguards."""
    MAX_VIDEO = 512 * 1024 * 1024
    EXTENSIONS = {'video/mp4': '.mp4', 'video/quicktime': '.mov',
                  'video/webm': '.webm', 'video/x-matroska': '.mkv',
                  'video/x-msvideo': '.avi', 'video/3gpp': '.3gp',
                  'video/x-ms-wmv': '.wmv', 'video/x-m4v': '.m4v'}

    def run(self):
        import uuid
        temporary = None
        try:
            if self.isInterruptionRequested(): return
            service, session = connect()
            info = service.files().get(fileId=self.file_id, fields='id,mimeType,size,modifiedTime,trashed').execute()
            mime = info.get('mimeType', '')
            if mime not in self.EXTENSIONS or info.get('trashed'):
                raise ValueError('Desteklenen bir video dosyası seçin.')
            size = int(info.get('size', 0))
            if not 0 < size <= self.MAX_VIDEO:
                raise ValueError('Video önizlemesi en fazla 512 MB olabilir.')
            self.modified_time = info.get('modifiedTime', '')
            identity = 'video-v1|' + self.file_id + '|' + self.modified_time
            key = hashlib.sha256(identity.encode()).hexdigest()
            target = CACHE / (key + self.EXTENSIONS[mime])
            if target.is_file() and target.stat().st_size == size:
                if not self.isInterruptionRequested(): self.ready.emit(str(target))
                return
            temporary = target.with_name(target.name + '.' + uuid.uuid4().hex + '.part')
            with temporary.open('xb') as handle:
                request = service.files().get_media(fileId=self.file_id)
                download = MediaIoBaseDownload(handle, request, chunksize=1024*1024)
                complete = False
                while not complete:
                    if self.isInterruptionRequested(): return
                    _, complete = download.next_chunk()
                    if handle.tell() > size or handle.tell() > self.MAX_VIDEO:
                        raise ValueError('Video boyutu indirme sırasında değişti.')
                if handle.tell() != size:
                    raise ValueError('Video eksik indirildi.')
            if self.isInterruptionRequested(): return
            live = service.files().get(fileId=self.file_id, fields='size,modifiedTime,trashed').execute()
            if live.get('trashed') or int(live.get('size', 0)) != size or live.get('modifiedTime', '') != self.modified_time:
                raise ValueError('Video değişti; arşivi yenileyip tekrar deneyin.')
            if self.isInterruptionRequested(): return
            temporary.replace(target)
            self.ready.emit(str(target))
        except Exception as exc:
            if not self.isInterruptionRequested(): self.error.emit(f'{type(exc).__name__}: {exc}')
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

class PreviewDialog(QDialog):

    def __init__(self, file_id, filename, modified_time, parent=None):
        super().__init__(parent)
        self.setWindowTitle('FotoArsiv | ' + filename)
        self.resize(1050, 800)
        self.pixmap = None
        self.zoom = 1.0
        self.closing = False
        layout = QVBoxLayout(self)
        self.status = QLabel('Google Drive önizlemesi yükleniyor...')
        layout.addWidget(self.status)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(False)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.image_label)
        layout.addWidget(self.scroll)
        controls = QHBoxLayout()
        self.minus = QPushButton('− Küçült')
        self.plus = QPushButton('+ Büyüt')
        self.fit = QPushButton('Pencereye Sığdır')
        controls.addWidget(self.minus)
        controls.addWidget(self.plus)
        controls.addWidget(self.fit)
        layout.addLayout(controls)
        self.minus.clicked.connect(lambda: self.set_zoom(self.zoom / 1.25))
        self.plus.clicked.connect(lambda: self.set_zoom(self.zoom * 1.25))
        self.fit.clicked.connect(self.fit_to_window)
        self.worker = PreviewWorker(file_id, modified_time, self)
        self.worker.ready.connect(self.show_image)
        self.worker.error.connect(self.show_error)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def show_image(self, path):
        if self.closing:
            return
        pixmap = QPixmap(path)
        if pixmap.isNull():
            self.status.setText('Görüntü açılamadı.')
            return
        self.pixmap = pixmap
        self.fit_to_window()
        self.status.setText(f'Önizleme: {pixmap.width()} x {pixmap.height()} piksel')

    def set_zoom(self, value):
        if self.pixmap is None:
            return
        self.zoom = max(0.1, min(value, 4.0))
        width = max(1, int(self.pixmap.width() * self.zoom))
        height = max(1, int(self.pixmap.height() * self.zoom))
        scaled = self.pixmap.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.image_label.setPixmap(scaled)
        self.image_label.resize(scaled.size())

    def fit_to_window(self):
        if self.pixmap is None:
            return
        viewport = self.scroll.viewport().size()
        self.zoom = min(viewport.width() / self.pixmap.width(), viewport.height() / self.pixmap.height(), 1.0)
        self.set_zoom(self.zoom)

    def show_error(self, message):
        if not self.closing:
            self.status.setText('Önizleme oluşturulamadı.')
            QMessageBox.warning(self, 'Önizleme Hatası', message)

    def worker_finished(self):
        if self.closing:
            self.accept()

    def closeEvent(self, event):
        if self.worker.isRunning():
            self.closing = True
            self.worker.requestInterruption()
            self.status.setText('İndirme durduruluyor...')
            event.ignore()
        else:
            event.accept()

def select_test_photo():
    with database.connect() as db:
        row = db.execute("\n            SELECT s.archive_id, s.root_folder_id\n            FROM archive_settings s\n            JOIN archives a ON a.id = s.archive_id\n            WHERE a.kind = 'google_drive'\n            LIMIT 1\n        ").fetchone()
        if row is None:
            raise RuntimeError('Google Drive arşivi bulunamadi.')
        archive_id, root_id = row
        candidate = db.execute("\n            WITH RECURSIVE subtree(id) AS (\n                SELECT ?\n                UNION\n                SELECT f.drive_id\n                FROM drive_folders f\n                JOIN subtree s ON f.parent_id = s.id\n                WHERE f.archive_id = ?\n            )\n            SELECT d.drive_id, d.name,\n                   d.modified_time\n            FROM drive_media d\n            JOIN subtree s ON d.parent_id = s.id\n            WHERE d.archive_id = ?\n              AND d.mime_type IN (\n                  'image/jpeg',\n                  'image/png',\n                  'image/webp'\n              )\n              AND d.size > 0\n              AND d.size <= ?\n            ORDER BY d.size ASC\n            LIMIT 1\n        ", (root_id, archive_id, archive_id, MAX_DOWNLOAD)).fetchone()
    if candidate is None:
        raise RuntimeError('Teste uygun fotograf bulunamadi.')
    return candidate
if __name__ == '__main__':
    database.initialize()
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    try:
        file_id, filename, modified_time = select_test_photo()
        dialog = PreviewDialog(file_id, filename, modified_time)
        dialog.exec()
    except Exception as exc:
        QMessageBox.critical(None, 'FotoArsiv', str(exc))
        sys.exit(1)
