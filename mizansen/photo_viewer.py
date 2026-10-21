"""Photo and video viewer hosted inside the main Mizansen page stack."""
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QSlider, QSizePolicy, QStackedWidget
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
from .drive_full_preview import PreviewWorker, VideoPreviewWorker


def format_time(ms):
    s = max(0, int(ms) // 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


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
        self.current_record = None
        self.current_index = -1
        self.is_video = False

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        layout = QVBoxLayout(self)

        # Üst Başlık ve Gezinme Çubuğu
        header = QHBoxLayout()
        self.back = QPushButton('← Galeriye Dön')
        self.back.clicked.connect(self.go_back)

        self.prev_btn = QPushButton('◀ Önceki')
        self.prev_btn.setToolTip('Önceki Medya (Sol Ok)')
        self.prev_btn.clicked.connect(self.show_previous)

        self.next_btn = QPushButton('Sonraki ▶')
        self.next_btn.setToolTip('Sonraki Medya (Sağ Ok)')
        self.next_btn.clicked.connect(self.show_next)

        self.title = QLabel()
        self.title.setWordWrap(True)

        header.addWidget(self.back)
        header.addWidget(self.prev_btn)
        header.addWidget(self.next_btn)
        header.addWidget(self.title, 1)
        layout.addLayout(header)

        # Durum Çubuğu
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        # Medya Alanı: Fotoğraf veya Video için Stack
        self.media_stack = QStackedWidget()

        # 1. Fotoğraf Alanı
        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.image)
        self.media_stack.addWidget(self.scroll)

        # 2. Video Alanı
        self.video_container = QWidget()
        video_layout = QVBoxLayout(self.video_container)
        video_layout.setContentsMargins(0, 0, 0, 0)
        self.video_widget = QVideoWidget()
        video_layout.addWidget(self.video_widget, 1)

        # Video Kontrolleri
        self.video_controls = QWidget()
        v_ctrl_layout = QHBoxLayout(self.video_controls)
        v_ctrl_layout.setContentsMargins(0, 4, 0, 0)

        self.play_button = QPushButton('▶ Oynat')
        self.play_button.clicked.connect(self.toggle_play)

        self.time_slider = QSlider(Qt.Orientation.Horizontal)
        self.time_slider.setRange(0, 0)
        self.time_slider.sliderMoved.connect(self.set_position)

        self.time_label = QLabel('00:00 / 00:00')

        self.mute_button = QPushButton('🔊')
        self.mute_button.setFixedWidth(40)
        self.mute_button.clicked.connect(self.toggle_mute)

        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.setFixedWidth(80)
        self.volume_slider.valueChanged.connect(self.set_volume)

        v_ctrl_layout.addWidget(self.play_button)
        v_ctrl_layout.addWidget(self.time_slider, 1)
        v_ctrl_layout.addWidget(self.time_label)
        v_ctrl_layout.addWidget(self.mute_button)
        v_ctrl_layout.addWidget(self.volume_slider)

        video_layout.addWidget(self.video_controls)
        self.media_stack.addWidget(self.video_container)

        layout.addWidget(self.media_stack, 1)

        # Fotoğraf Zoom Kontrolleri
        self.photo_controls = QWidget()
        photo_btn_layout = QHBoxLayout(self.photo_controls)
        photo_btn_layout.setContentsMargins(0, 0, 0, 0)
        self.minus = QPushButton('− Küçült')
        self.plus = QPushButton('+ Büyüt')
        self.fit = QPushButton('Ekrana Sığdır')
        self.minus.clicked.connect(lambda: self.set_zoom(self.zoom / 1.25))
        self.plus.clicked.connect(lambda: self.set_zoom(self.zoom * 1.25))
        self.fit.clicked.connect(self.fit_image)
        for button in (self.minus, self.plus, self.fit):
            photo_btn_layout.addWidget(button)
        layout.addWidget(self.photo_controls)

        # QMediaPlayer Yapılandırması
        self.player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.setVideoOutput(self.video_widget)
        self.audio_output.setVolume(0.8)

        self.player.positionChanged.connect(self.position_changed)
        self.player.durationChanged.connect(self.duration_changed)
        self.player.playbackStateChanged.connect(self.state_changed)
        self.player.errorOccurred.connect(self.handle_player_error)

        self.set_controls(False)

    def set_controls(self, enabled):
        for button in (self.minus, self.plus, self.fit):
            button.setEnabled(enabled)

    def cancel(self):
        self.generation += 1
        if hasattr(self, 'player'):
            self.player.stop()
            self.player.setSource(QUrl())
        for worker in self.workers:
            worker.requestInterruption()

    def open_record(self, record, record_list=None):
        self.cancel()
        generation = self.generation
        self.current_record = record
        self.pixmap = None
        self.image.clear()
        self.image.resize(1, 1)
        self.set_controls(False)

        # Aktif kayıt listesinde sıra bulma
        records = record_list if record_list is not None else getattr(self.owner, 'visible_records', [])
        if record in records:
            self.current_index = records.index(record)
        else:
            self.current_index = -1

        self.prev_btn.setEnabled(self.current_index > 0)
        self.next_btn.setEnabled(0 <= self.current_index < len(records) - 1)

        self.is_video = (record.get('kind') == 'Video')
        self.title.setText(record.get('name', 'Medya'))

        if self.is_video:
            self.media_stack.setCurrentWidget(self.video_container)
            self.photo_controls.hide()
            self.status.setText('Video yükleniyor…')
            self.time_slider.setValue(0)
            self.time_label.setText('00:00 / 00:00')
        else:
            self.media_stack.setCurrentWidget(self.scroll)
            self.photo_controls.show()
            self.status.setText('Fotoğraf yükleniyor…')

        if record.get('cloud'):
            file_id = record.get('path', '').removeprefix('gdrive://')
            if not file_id:
                self.show_error('Google Drive dosya kimliği bulunamadı.')
                return
            self.status.setText('Google Drive önizlemesi yükleniyor…')
            worker_type = VideoPreviewWorker if self.is_video else PreviewWorker
            worker = worker_type(file_id, record.get('modified_time', ''), self.owner)
            self.workers.append(worker)
            worker.ready.connect(lambda path, g=generation: self.show_media(path) if g == self.generation else None)
            worker.error.connect(lambda message, g=generation: self.show_error(message) if g == self.generation else None)
            worker.finished.connect(lambda w=worker: self.worker_finished(w))
            worker.start()
        else:
            self.show_media(record.get('path', ''))

    def show_media(self, path):
        if self.is_video:
            self.show_video(path)
        else:
            self.show_image(path)

    def show_video(self, path):
        file_path = Path(path)
        if not file_path.is_file():
            self.show_error('Video dosyasına ulaşılamıyor.')
            return
        self.status.setText(f'Video: {file_path.name}')
        self.player.setSource(QUrl.fromLocalFile(str(file_path.resolve())))
        self.player.play()
        self.setFocus()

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
        self.setFocus()

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def state_changed(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.play_button.setText('⏸ Duraklat')
        else:
            self.play_button.setText('▶ Oynat')

    def position_changed(self, position):
        if not self.time_slider.isSliderDown():
            self.time_slider.setValue(position)
        duration = self.player.duration()
        self.time_label.setText(f"{format_time(position)} / {format_time(duration)}")

    def duration_changed(self, duration):
        self.time_slider.setRange(0, duration)
        position = self.player.position()
        self.time_label.setText(f"{format_time(position)} / {format_time(duration)}")

    def set_position(self, position):
        self.player.setPosition(position)

    def toggle_mute(self):
        muted = self.audio_output.isMuted()
        self.audio_output.setMuted(not muted)
        self.mute_button.setText('🔇' if not muted else '🔊')

    def set_volume(self, value):
        self.audio_output.setVolume(value / 100.0)
        if value == 0:
            self.mute_button.setText('🔇')
        else:
            self.mute_button.setText('🔊')

    def handle_player_error(self, error, error_string):
        self.show_error(f"Video yürütülemedi: {error_string}")

    def show_previous(self):
        records = getattr(self.owner, 'visible_records', [])
        if 0 < self.current_index < len(records):
            self.open_record(records[self.current_index - 1], records)

    def show_next(self):
        records = getattr(self.owner, 'visible_records', [])
        if 0 <= self.current_index < len(records) - 1:
            self.open_record(records[self.current_index + 1], records)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Left:
            self.show_previous()
            event.accept()
        elif key == Qt.Key.Key_Right:
            self.show_next()
            event.accept()
        elif key == Qt.Key.Key_Space:
            if self.is_video:
                self.toggle_play()
                event.accept()
        elif key in (Qt.Key.Key_Escape, Qt.Key.Key_Backspace):
            self.go_back()
            event.accept()
        else:
            super().keyPressEvent(event)

    def worker_finished(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)
        worker.deleteLater()
        if getattr(self.owner, '_closing_preview', False) and not self.workers:
            self.owner.close()

    def show_error(self, message):
        self.status.setText('Önizleme açılamadı: ' + message)
        self.set_controls(False)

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
        if self.auto_fit and not self.is_video:
            QTimer.singleShot(0, self.fit_image)

    def go_back(self):
        self.cancel()
        self.owner.pages.setCurrentIndex(self.return_index)

    def hideEvent(self, event):
        self.cancel()
        super().hideEvent(event)
