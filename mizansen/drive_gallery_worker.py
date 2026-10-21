from PySide6.QtCore import QThread, Signal
from .drive_thumbnails import DriveThumbnailManager

class DriveGalleryWorker(QThread):
    thumbnail_ready = Signal(int, str)
    thumbnail_error = Signal(int)

    def __init__(self, records, parent=None):
        super().__init__(parent)
        self.records = list(records)

    def run(self):
        try:
            manager = DriveThumbnailManager()
            for index, record in enumerate(self.records):
                if self.isInterruptionRequested():
                    break
                path = record.get('path', '')
                if not path.startswith('gdrive://'):
                    continue
                if record.get('kind') != 'Fotoğraf':
                    continue
                file_id = path.removeprefix('gdrive://')
                thumbnail = manager.get_thumbnail(file_id)
                if self.isInterruptionRequested():
                    break
                if thumbnail:
                    self.thumbnail_ready.emit(index, thumbnail)
                else:
                    self.thumbnail_error.emit(index)
        except Exception as error:
            print('Drive galeri hatasi:', type(error).__name__)
