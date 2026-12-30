"""One-step drag-and-drop Quick Auto-Sort page for Mizansen (Place/Time and People)."""
import threading
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .auto_sorter import (
    apply_auto_plan,
    build_auto_plan,
    latest_journal,
    undo_journal,
)


class _PlanWorker(QThread):
    progressed = Signal(int, int, str)
    finished_plan = Signal(dict)
    failed = Signal(str)

    def __init__(self, inputs, dest_root, mode, online_location, auto_apply, cancel_event):
        super().__init__()
        self.inputs = inputs
        self.dest_root = dest_root
        self.mode = mode
        self.online_location = online_location
        self.auto_apply = auto_apply
        self.cancel_event = cancel_event

    def run(self):
        try:
            plan = build_auto_plan(
                self.inputs,
                self.dest_root,
                mode=self.mode,
                online_location=self.online_location,
                progress=lambda i, t, n: self.progressed.emit(i, t, n),
                cancel_event=self.cancel_event,
            )
            applied = None
            if self.auto_apply and not self.cancel_event.is_set() and plan['summary']['to_move'] > 0:
                applied = apply_auto_plan(
                    plan,
                    progress=lambda i, t, n: self.progressed.emit(i, t, n),
                    cancel_event=self.cancel_event,
                )
            plan['_applied'] = applied
            self.finished_plan.emit(plan)
        except Exception as exc:
            self.failed.emit(str(exc))


class _ApplyWorker(QThread):
    progressed = Signal(int, int, str)
    finished_apply = Signal(dict)
    failed = Signal(str)

    def __init__(self, plan, cancel_event):
        super().__init__()
        self.plan = plan
        self.cancel_event = cancel_event

    def run(self):
        try:
            result = apply_auto_plan(
                self.plan,
                progress=lambda i, t, n: self.progressed.emit(i, t, n),
                cancel_event=self.cancel_event,
            )
            self.finished_apply.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class DropZone(QFrame):
    paths_dropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName('QuickDropZone')
        self.setMinimumHeight(130)
        self._set_hover(False)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel('Fotoğrafları veya klasörü buraya sürükleyip bırak')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet('font-size: 16px; font-weight: 600;')
        sub = QLabel('Yer–Zaman (EXIF + GPS) veya Kişiler moduna göre anında klasörlere ayrılır. Geri Al her zaman aktiftir.')
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        lay.addWidget(title)
        lay.addWidget(sub)

    def _set_hover(self, hovering):
        border = '#4f8cff' if hovering else '#667085'
        bg = 'rgba(79,140,255,0.10)' if hovering else 'rgba(128,128,128,0.06)'
        self.setStyleSheet(
            f'QFrame#QuickDropZone {{ border: 2px dashed {border}; border-radius: 12px; background: {bg}; }}'
        )

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_hover(True)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_hover(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._set_hover(False)
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            self.paths_dropped.emit(paths)
            event.acceptProposedAction()


class QuickSortPage(QWidget):
    def __init__(self, window=None):
        super().__init__()
        self.window = window
        self.current_plan = None
        self.last_journal = latest_journal()
        self.dest_override = None
        self.worker = None
        self.cancel_event = threading.Event()
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        header = QLabel('Hızlı Otomatik Tasnif')
        header.setStyleSheet('font-size: 22px; font-weight: 700;')
        root.addWidget(header)

        # Controls row
        controls = QHBoxLayout()
        controls.addWidget(QLabel('Düzen:'))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem('Yer – Zaman (Yıl / Ay / Konum)', 'place_time')
        self.mode_combo.addItem('Kişiler (Kişi / Yıl / Ay)', 'people')
        controls.addWidget(self.mode_combo)

        self.online_check = QCheckBox('İnternetten yer adı çöz (OSM + önbellek)')
        self.online_check.setChecked(True)
        controls.addWidget(self.online_check)

        self.auto_apply_check = QCheckBox('Bırakınca direkt ayır (Geri Al aktif)')
        self.auto_apply_check.setChecked(False)
        controls.addWidget(self.auto_apply_check)
        controls.addStretch(1)
        root.addLayout(controls)

        # Drop zone
        self.drop_zone = DropZone()
        self.drop_zone.paths_dropped.connect(self.handle_inputs)
        root.addWidget(self.drop_zone)

        # Pickers + destination row
        pickers = QHBoxLayout()
        btn_folder = QPushButton('📁 Klasör Seç')
        btn_folder.clicked.connect(self._pick_folder)
        btn_files = QPushButton('🖼️ Fotoğraf Seç')
        btn_files.clicked.connect(self._pick_files)
        btn_dest = QPushButton('🎯 Hedef Klasör Seç')
        btn_dest.clicked.connect(self._pick_dest)
        self.dest_label = QLabel('Hedef: Bırakılan klasörün içi')
        pickers.addWidget(btn_folder)
        pickers.addWidget(btn_files)
        pickers.addWidget(btn_dest)
        pickers.addWidget(self.dest_label, 1)
        root.addLayout(pickers)

        # Progress & summary
        self.summary_label = QLabel('Başlamak için fotoğraf veya klasör sürükleyin.')
        self.summary_label.setStyleSheet('font-weight: 600;')
        root.addWidget(self.summary_label)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        # Preview table
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['Dosya', 'Yeni Klasör Yolu', 'Tarih Kaynağı'])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        root.addWidget(self.table, 1)

        # Actions row
        actions = QHBoxLayout()
        self.apply_btn = QPushButton('Şimdi Ayır')
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self.apply_current_plan)

        self.undo_btn = QPushButton('Son İşlemi Geri Al')
        self.undo_btn.setEnabled(self.last_journal is not None)
        self.undo_btn.clicked.connect(self.undo_last)

        self.cancel_btn = QPushButton('Durdur')
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_event.set)

        actions.addWidget(self.apply_btn)
        actions.addWidget(self.undo_btn)
        actions.addWidget(self.cancel_btn)
        actions.addStretch(1)
        root.addLayout(actions)

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, 'Tasnif edilecek klasörü seç')
        if folder:
            self.handle_inputs([folder])

    def _pick_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, 'Fotoğraf veya video seç')
        if files:
            self.handle_inputs(files)

    def _pick_dest(self):
        folder = QFileDialog.getExistingDirectory(self, 'Hedef klasörü seç')
        if folder:
            self.dest_override = folder
            self.dest_label.setText(f'Hedef: {folder}')

    def _infer_dest(self, inputs):
        if self.dest_override:
            return self.dest_override
        first = Path(inputs[0])
        return str(first if first.is_dir() else first.parent)

    def _set_busy(self, busy, text=''):
        self.progress.setVisible(busy)
        self.cancel_btn.setVisible(busy)
        self.drop_zone.setEnabled(not busy)
        if busy:
            self.apply_btn.setEnabled(False)
            self.undo_btn.setEnabled(False)
            self.progress.setRange(0, 0)
            if text:
                self.summary_label.setText(text)
        else:
            self.undo_btn.setEnabled(self.last_journal is not None)

    def handle_inputs(self, inputs):
        if not inputs or (self.worker and self.worker.isRunning()):
            return
        dest = self._infer_dest(inputs)
        mode = self.mode_combo.currentData()
        online = self.online_check.isChecked()
        auto_apply = self.auto_apply_check.isChecked()
        self.cancel_event = threading.Event()
        self._set_busy(True, 'Fotoğraflar taranıyor…')
        self.worker = _PlanWorker(inputs, dest, mode, online, auto_apply, self.cancel_event)
        self.worker.progressed.connect(self._on_progress)
        self.worker.finished_plan.connect(self._on_plan_finished)
        self.worker.failed.connect(self._on_error)
        self.worker.start()

    def _on_progress(self, current, total, name):
        self.progress.setRange(0, max(total, 1))
        self.progress.setValue(current)
        self.summary_label.setText(f'İşleniyor: {current}/{total} · {name}')

    def _on_plan_finished(self, plan):
        self.current_plan = plan
        self._set_busy(False)
        s = plan['summary']
        items = plan['items']
        self.table.setRowCount(min(len(items), 200))
        for row, item in enumerate(items[:200]):
            self.table.setItem(row, 0, QTableWidgetItem(Path(item['source']).name))
            self.table.setItem(row, 1, QTableWidgetItem(item['relative']))
            self.table.setItem(row, 2, QTableWidgetItem(item['date_source']))

        if plan['mode'] == 'people':
            detail = f"{len(s['people'])} kişi/grup"
            if not s['has_face_matcher']:
                detail += ' (kayıtlı yüz profili bulunamadı → Diğer Kişiler)'
        else:
            detail = f"{len(s['places'])} yer"

        applied = plan.get('_applied')
        if applied is not None:
            self.last_journal = Path(applied['journal_path'])
            self.undo_btn.setEnabled(True)
            self.apply_btn.setEnabled(False)
            self.summary_label.setText(
                f"Tamamlandı: {applied['moved']} dosya ayrıldı ({len(s['years'])} yıl · {detail})"
                + (f" · {len(applied['errors'])} hata" if applied['errors'] else '')
            )
        else:
            self.apply_btn.setEnabled(s['to_move'] > 0)
            self.summary_label.setText(
                f"Hazır: {s['to_move']} dosya ayrılacak, {s['already']} zaten düzenli "
                f"({len(s['years'])} yıl · {detail})."
            )

    def apply_current_plan(self):
        if not self.current_plan or (self.worker and self.worker.isRunning()):
            return
        self.cancel_event = threading.Event()
        self._set_busy(True, 'Dosyalar klasörlere ayrılıyor…')
        self.worker = _ApplyWorker(self.current_plan, self.cancel_event)
        self.worker.progressed.connect(self._on_progress)
        self.worker.finished_apply.connect(self._on_apply_finished)
        self.worker.failed.connect(self._on_error)
        self.worker.start()

    def _on_apply_finished(self, result):
        self.last_journal = Path(result['journal_path'])
        self._set_busy(False)
        self.apply_btn.setEnabled(False)
        err_note = f" · {len(result['errors'])} hata" if result['errors'] else ''
        self.summary_label.setText(f"Tamamlandı: {result['moved']} dosya klasörlere ayrıldı{err_note}.")

    def undo_last(self):
        if not self.last_journal or not Path(self.last_journal).exists():
            QMessageBox.information(self, 'Geri Al', 'Geri alınacak bir hızlı tasnif işlemi bulunamadı.')
            return
        result = undo_journal(self.last_journal)
        err_note = f" · {len(result['errors'])} hata" if result['errors'] else ''
        self.summary_label.setText(f"Geri alındı: {result['restored']} dosya eski konumuna döndü{err_note}.")
        self.apply_btn.setEnabled(False)

    def _on_error(self, message):
        self._set_busy(False)
        QMessageBox.warning(self, 'Hızlı Tasnif', f'İşlem tamamlanamadı: {message}')


def install_quick_sort(window):
    button = QPushButton('⚡  Hızlı Tasnif')
    button.setObjectName('NavButton')
    button.setProperty('active', False)
    sidebar = window.nav_buttons['Genel Bakis'].parentWidget()
    layout = sidebar.layout()
    index = layout.indexOf(window.nav_buttons['Genel Bakis'])
    layout.insertWidget(index + 1, button)
    window.nav_buttons['HizliTasnif'] = button

    def open_page():
        if not hasattr(window, 'quick_sort_page'):
            window.quick_sort_page = QuickSortPage(window)
            window.quick_sort_page_index = window.pages.addWidget(window.quick_sort_page)
        window.pages.setCurrentIndex(window.quick_sort_page_index)
        window.set_active_nav('HizliTasnif')

    button.clicked.connect(open_page)
