"""One-step drag-and-drop Quick Auto-Sort page for Mizansen.

Includes: persistent preferences, Place/Time (EXIF + Video GPS + OSM cache),
Trip/Event clustering, People (registered & automatic face clustering with
thumbnail rename dialog), exact duplicate auto-delete (Recycle Bin) with
reclaimed space summary, blur separation, collapsible folder summary tree,
Watch Folder, Open Destination button, and durable Undo.
"""
import json
import os
import sys
import threading
from collections import defaultdict
from pathlib import Path
from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .auto_sorter import (
    apply_auto_plan,
    build_auto_plan,
    format_bytes,
    latest_journal,
    undo_journal,
)
from .face_clustering import rename_cluster_in_plan
from .paths import BASE
from .toast import show_toast
from .watch_folder import WatchFolderMonitor

PREFS_PATH = BASE / 'quick_sort_settings.json'


def load_quick_sort_prefs(path=None):
    target = Path(path or PREFS_PATH)
    try:
        data = json.loads(target.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_quick_sort_prefs(data, path=None):
    target = Path(path or PREFS_PATH)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    except OSError:
        pass


class _PlanWorker(QThread):
    progressed = Signal(int, int, str)
    finished_plan = Signal(dict)
    failed = Signal(str)

    def __init__(self, inputs, dest_root, mode, opts, cancel_event):
        super().__init__()
        self.inputs = inputs
        self.dest_root = dest_root
        self.mode = mode
        self.opts = opts
        self.cancel_event = cancel_event

    def run(self):
        try:
            plan = build_auto_plan(
                self.inputs,
                self.dest_root,
                mode=self.mode,
                online_location=self.opts['online_location'],
                group_events=self.opts['group_events'],
                duplicate_mode=self.opts['duplicate_mode'],
                separate_blurry=self.opts['separate_blurry'],
                progress=lambda i, t, n: self.progressed.emit(i, t, n),
                cancel_event=self.cancel_event,
            )
            applied = None
            has_work = plan['summary']['to_move'] > 0 or plan['summary']['to_delete'] > 0
            if self.opts['auto_apply'] and not self.cancel_event.is_set() and has_work:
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


class _RenameClustersDialog(QDialog):
    def __init__(self, clusters, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Yüz Kümelerini Adlandır')
        self.setMinimumWidth(500)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel('Her yüz kümesi için bir isim yaz (boş bırakılanlar aynı kalır):'))
        self.inputs = {}
        for info in clusters:
            row = QHBoxLayout()
            thumbs = QHBoxLayout()
            for sample in info.get('samples', [])[:3]:
                thumb_lbl = QLabel()
                thumb_lbl.setFixedSize(56, 56)
                thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                thumb_lbl.setStyleSheet('border: 1px solid #555; border-radius: 6px; background: #222;')
                pix = QPixmap(str(sample))
                if not pix.isNull():
                    thumb_lbl.setPixmap(
                        pix.scaled(56, 56, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                    )
                else:
                    thumb_lbl.setText('🖼️')
                thumbs.addWidget(thumb_lbl)
            row.addLayout(thumbs)

            meta = QVBoxLayout()
            meta.addWidget(QLabel(f"<b>{info['label']}</b> · {info['count']} fotoğraf"))
            edit = QComboBox()
            edit.setEditable(True)
            edit.addItems(['', 'Kendim', 'Eşim', 'Anne', 'Baba', 'Çocuk', 'Kardeş', 'Akraba', 'Arkadaş'])
            edit.lineEdit().setPlaceholderText(f"{info['label']} için seç veya isim yaz")
            meta.addWidget(edit)
            row.addLayout(meta, 1)
            lay.addLayout(row)
            self.inputs[info['label']] = edit

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        from .tr_dialogs import localize_button_box
        localize_button_box(buttons, ok_text='Kaydet', cancel_text='İptal')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)

    def mapping(self):
        return {old: edit.currentText().strip() for old, edit in self.inputs.items() if edit.currentText().strip()}


class DropZone(QFrame):
    paths_dropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName('QuickDropZone')
        self.setMinimumHeight(88)
        self._set_hover(False)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(4)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel('Fotoğrafları veya klasörü buraya sürükleyip bırak')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet('font-size: 15px; font-weight: 600;')
        sub = QLabel(
            'Yer–Zaman (GPS), gezi gruplama, kişi kümeleme, tekrarlı silme ve bulanık filtresi tek ekranda.'
        )
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        lay.addWidget(title)
        lay.addWidget(sub)

    def _set_hover(self, hovering):
        self.setProperty('hovering', bool(hovering))
        self.style().unpolish(self)
        self.style().polish(self)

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
        self.last_dest_root = None
        self.dest_override = None
        self._preview_path = None
        self._preview_items = []
        self._preview_index = -1
        self.worker = None
        self.cancel_event = threading.Event()
        self.watch_monitor = None
        self.watch_timer = QTimer(self)
        self.watch_timer.setInterval(2000)
        self.watch_timer.timeout.connect(self._poll_watch_folder)
        self._restoring = False
        self._build_ui()
        self._restore_prefs()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(10)

        header = QLabel('Hızlı Otomatik Tasnif')
        header.setStyleSheet('font-size: 22px; font-weight: 700;')
        root.addWidget(header)

        # Row 1: Mode + duplicate policy
        row1 = QHBoxLayout()
        row1.addWidget(QLabel('Düzen:'))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem('Yer – Zaman (Yıl / Ay / Konum)', 'place_time')
        self.mode_combo.addItem('Kişiler (Kayıtlı Profiller)', 'people')
        self.mode_combo.addItem('Kişiler (Otomatik Kümeleme)', 'people_cluster')
        row1.addWidget(self.mode_combo)

        row1.addSpacing(12)
        row1.addWidget(QLabel('Tekrarlılar:'))
        self.dup_combo = QComboBox()
        self.dup_combo.addItem('Dokunma', 'keep')
        self.dup_combo.addItem('Kopyalar klasörüne ayır', 'separate')
        self.dup_combo.addItem('Otomatik sil (Geri Dönüşüm)', 'delete')
        self.dup_combo.setCurrentIndex(2)
        row1.addWidget(self.dup_combo)
        row1.addStretch(1)
        root.addLayout(row1)

        # Row 2: Toggles
        row2 = QHBoxLayout()
        self.online_check = QCheckBox('Yer adı çöz (OSM + önbellek)')
        self.online_check.setChecked(True)
        self.trip_check = QCheckBox('Gezi/etkinlik grupla')
        self.trip_check.setChecked(True)
        self.blur_check = QCheckBox("Bulanıkları İnceleme'ye ayır")
        self.blur_check.setChecked(False)
        self.auto_apply_check = QCheckBox('Bırakınca direkt ayır')
        self.auto_apply_check.setChecked(False)
        row2.addWidget(self.online_check)
        row2.addWidget(self.trip_check)
        row2.addWidget(self.blur_check)
        row2.addWidget(self.auto_apply_check)
        row2.addStretch(1)
        root.addLayout(row2)

        # Persist settings on any change
        for widget in (self.mode_combo, self.dup_combo):
            widget.currentIndexChanged.connect(self._save_prefs)
        for check in (self.online_check, self.trip_check, self.blur_check, self.auto_apply_check):
            check.toggled.connect(self._save_prefs)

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
        btn_dest = QPushButton('🎯 Hedef Klasör')
        btn_dest.clicked.connect(self._pick_dest)
        self.dest_clear_btn = QPushButton('✕')
        self.dest_clear_btn.setObjectName('IconClearBtn')
        self.dest_clear_btn.setToolTip('Seçili hedef klasörü kaldır')
        self.dest_clear_btn.setEnabled(False)
        self.dest_clear_btn.clicked.connect(self._clear_dest)
        self.dest_label = QLabel('Hedef: Bırakılan klasörün içi')
        pickers.addWidget(btn_folder)
        pickers.addWidget(btn_files)
        pickers.addWidget(btn_dest)
        pickers.addWidget(self.dest_clear_btn)
        pickers.addWidget(self.dest_label, 1)
        root.addLayout(pickers)

        # Watch folder row
        watch_row = QHBoxLayout()
        self.watch_pick_btn = QPushButton('👁️ İzlenen Klasör Seç')
        self.watch_pick_btn.clicked.connect(self._pick_watch_folder)
        self.watch_toggle_btn = QPushButton('İzlemeyi Başlat')
        self.watch_toggle_btn.setEnabled(False)
        self.watch_toggle_btn.clicked.connect(self._toggle_watch)
        self.watch_clear_btn = QPushButton('✕')
        self.watch_clear_btn.setObjectName('IconClearBtn')
        self.watch_clear_btn.setToolTip('İzlenen klasörü kaldır')
        self.watch_clear_btn.setEnabled(False)
        self.watch_clear_btn.clicked.connect(self._clear_watch_folder)
        self.watch_label = QLabel('İzlenen klasör: seçilmedi')
        watch_row.addWidget(self.watch_pick_btn)
        watch_row.addWidget(self.watch_toggle_btn)
        watch_row.addWidget(self.watch_clear_btn)
        watch_row.addWidget(self.watch_label, 1)
        root.addLayout(watch_row)

        # Summary + view toggle
        summary_row = QHBoxLayout()
        self.summary_label = QLabel('Başlamak için fotoğraf veya klasör sürükleyin.')
        self.summary_label.setStyleSheet('font-weight: 600;')
        self.view_toggle_btn = QPushButton('Dosya Listesi Görünümü')
        self.view_toggle_btn.clicked.connect(self._toggle_preview_view)
        summary_row.addWidget(self.summary_label, 1)
        summary_row.addWidget(self.view_toggle_btn)
        root.addLayout(summary_row)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        # Preview stack + large image preview side-by-side
        self.preview_stack = QStackedWidget()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(['Klasör / İşlem', 'Sayı'])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.currentItemChanged.connect(self._on_tree_selection_changed)
        self.tree.itemClicked.connect(lambda item, _col: self._on_tree_selection_changed(item, None))
        self.tree.itemDoubleClicked.connect(self._on_tree_double_clicked)
        self.preview_stack.addWidget(self.tree)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['Dosya', 'İşlem / Yeni Klasör Yolu', 'Bilgi'])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.currentCellChanged.connect(self._on_table_selection_changed)
        self.table.cellDoubleClicked.connect(self._on_table_double_clicked)
        self.preview_stack.addWidget(self.table)

        preview_card = QFrame()
        preview_card.setObjectName('QuickPreviewCard')
        preview_card.setMinimumWidth(300)
        p_lay = QVBoxLayout(preview_card)
        p_lay.setContentsMargins(10, 10, 10, 10)
        self.preview_image = QLabel('Önizlemek için bir fotoğrafa tıklayın')
        self.preview_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_image.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.preview_image.setMinimumSize(240, 140)
        self.preview_image.setWordWrap(True)
        self.preview_image.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_image.setToolTip('Tam boyutta görüntülemek için çift tıklayın')
        self.preview_image.mouseDoubleClickEvent = lambda _e: self._open_lightbox()
        self.preview_caption = QLabel('')
        self.preview_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_caption.setWordWrap(True)
        self.preview_caption.setMaximumHeight(42)
        self.preview_caption.setStyleSheet('font-size: 8.5pt;')
        p_nav = QHBoxLayout()
        self.prev_photo_btn = QPushButton('◀ Önceki')
        self.prev_photo_btn.setEnabled(False)
        self.prev_photo_btn.clicked.connect(lambda: self._step_preview(-1))
        self.preview_counter = QLabel('')
        self.preview_counter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.next_photo_btn = QPushButton('Sonraki ▶')
        self.next_photo_btn.setEnabled(False)
        self.next_photo_btn.clicked.connect(lambda: self._step_preview(1))
        p_nav.addWidget(self.prev_photo_btn)
        p_nav.addWidget(self.preview_counter, 1)
        p_nav.addWidget(self.next_photo_btn)
        p_lay.addWidget(self.preview_image, 1)
        p_lay.addWidget(self.preview_caption, 0)
        p_lay.addLayout(p_nav)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.preview_stack)
        splitter.addWidget(preview_card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        root.addWidget(splitter, 1)

        # Actions row
        actions = QHBoxLayout()
        self.apply_btn = QPushButton('Şimdi Ayır')
        self.apply_btn.setObjectName('QuickPrimary')
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self.apply_current_plan)

        self.clear_plan_btn = QPushButton('🗑️ Listeyi Temizle')
        self.clear_plan_btn.setEnabled(False)
        self.clear_plan_btn.clicked.connect(self.clear_current_plan)

        self.open_dest_btn = QPushButton('📂 Hedef Klasörü Aç')
        self.open_dest_btn.setEnabled(False)
        self.open_dest_btn.clicked.connect(self._open_dest_folder)

        self.rename_clusters_btn = QPushButton('Yüz Kümelerini Adlandır')
        self.rename_clusters_btn.setEnabled(False)
        self.rename_clusters_btn.clicked.connect(self._rename_clusters)

        self.undo_btn = QPushButton('Son İşlemi Geri Al')
        self.undo_btn.setEnabled(self.last_journal is not None)
        self.undo_btn.clicked.connect(self.undo_last)

        self.cancel_btn = QPushButton('Durdur')
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self.cancel_event.set)

        actions.addWidget(self.apply_btn)
        actions.addWidget(self.clear_plan_btn)
        actions.addWidget(self.open_dest_btn)
        actions.addWidget(self.rename_clusters_btn)
        actions.addWidget(self.undo_btn)
        actions.addWidget(self.cancel_btn)
        actions.addStretch(1)
        root.addLayout(actions)

    def _restore_prefs(self):
        prefs = load_quick_sort_prefs()
        if not prefs:
            return
        self._restoring = True
        try:
            idx = self.mode_combo.findData(prefs.get('mode'))
            if idx >= 0:
                self.mode_combo.setCurrentIndex(idx)
            didx = self.dup_combo.findData(prefs.get('duplicate_mode'))
            if didx >= 0:
                self.dup_combo.setCurrentIndex(didx)
            if 'online_location' in prefs:
                self.online_check.setChecked(bool(prefs['online_location']))
            if 'group_events' in prefs:
                self.trip_check.setChecked(bool(prefs['group_events']))
            if 'separate_blurry' in prefs:
                self.blur_check.setChecked(bool(prefs['separate_blurry']))
            if 'auto_apply' in prefs:
                self.auto_apply_check.setChecked(bool(prefs['auto_apply']))
            saved_dest = prefs.get('dest_override')
            if saved_dest and Path(saved_dest).is_dir():
                self.dest_override = saved_dest
                self.last_dest_root = saved_dest
                self.dest_label.setText(f'Hedef: {saved_dest}')
                self.dest_clear_btn.setEnabled(True)
                self.open_dest_btn.setEnabled(True)
            saved_watch = prefs.get('watch_folder')
            if saved_watch and Path(saved_watch).is_dir():
                self.watch_monitor = WatchFolderMonitor(saved_watch)
                self.watch_monitor.seed_existing()
                self.watch_label.setText(f'İzlenen klasör: {saved_watch}')
                self.watch_toggle_btn.setEnabled(True)
                self.watch_clear_btn.setEnabled(True)
        finally:
            self._restoring = False

    def _save_prefs(self, *_args):
        if self._restoring:
            return
        save_quick_sort_prefs({
            'mode': self.mode_combo.currentData(),
            'duplicate_mode': self.dup_combo.currentData(),
            'online_location': self.online_check.isChecked(),
            'group_events': self.trip_check.isChecked(),
            'separate_blurry': self.blur_check.isChecked(),
            'auto_apply': self.auto_apply_check.isChecked(),
            'dest_override': self.dest_override,
            'watch_folder': str(self.watch_monitor.folder) if self.watch_monitor else None,
        })

    def _toggle_preview_view(self):
        if self.preview_stack.currentIndex() == 0:
            self.preview_stack.setCurrentIndex(1)
            self.view_toggle_btn.setText('Klasör Özeti Görünümü')
        else:
            self.preview_stack.setCurrentIndex(0)
            self.view_toggle_btn.setText('Dosya Listesi Görünümü')

    def _current_opts(self, force_auto_apply=None):
        return {
            'online_location': self.online_check.isChecked(),
            'group_events': self.trip_check.isChecked(),
            'duplicate_mode': self.dup_combo.currentData(),
            'separate_blurry': self.blur_check.isChecked(),
            'auto_apply': self.auto_apply_check.isChecked() if force_auto_apply is None else force_auto_apply,
        }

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
            self.last_dest_root = folder
            self.dest_label.setText(f'Hedef: {folder}')
            self.dest_clear_btn.setEnabled(True)
            self.open_dest_btn.setEnabled(True)
            self._save_prefs()

    def _clear_dest(self):
        self.dest_override = None
        self.dest_label.setText('Hedef: Bırakılan klasörün içi')
        self.dest_clear_btn.setEnabled(False)
        if not self.current_plan:
            self.last_dest_root = None
            self.open_dest_btn.setEnabled(False)
        self._save_prefs()

    def _open_dest_folder(self):
        target = self.last_dest_root or self.dest_override
        if not target or not Path(target).is_dir():
            return
        if sys.platform == 'win32':
            os.startfile(target)

    def _pick_watch_folder(self):
        folder = QFileDialog.getExistingDirectory(self, 'İzlenecek gelen kutusu klasörünü seç')
        if folder:
            self.watch_monitor = WatchFolderMonitor(folder)
            self.watch_monitor.seed_existing()
            self.watch_label.setText(f'İzlenen klasör: {folder}')
            self.watch_toggle_btn.setEnabled(True)
            self.watch_clear_btn.setEnabled(True)
            self.watch_toggle_btn.setText('İzlemeyi Başlat')
            self.watch_timer.stop()
            self._save_prefs()

    def _clear_watch_folder(self):
        self.watch_timer.stop()
        self.watch_monitor = None
        self.watch_label.setText('İzlenen klasör: seçilmedi')
        self.watch_toggle_btn.setEnabled(False)
        self.watch_toggle_btn.setText('İzlemeyi Başlat')
        self.watch_clear_btn.setEnabled(False)
        self._save_prefs()

    def clear_current_plan(self):
        if self.worker and self.worker.isRunning():
            return
        self.current_plan = None
        self.tree.clear()
        self.table.setRowCount(0)
        self._clear_preview()
        self.apply_btn.setEnabled(False)
        self.clear_plan_btn.setEnabled(False)
        self.rename_clusters_btn.setEnabled(False)
        if not self.dest_override:
            self.last_dest_root = None
            self.open_dest_btn.setEnabled(False)
        self.summary_label.setText('Liste temizlendi. Yeni fotoğraf veya klasör sürükleyebilirsiniz.')
        show_toast(self.window, 'Liste temizlendi.', kind='info', title='Hızlı Tasnif')

    def _toggle_watch(self):
        if self.watch_timer.isActive():
            self.watch_timer.stop()
            self.watch_toggle_btn.setText('İzlemeyi Başlat')
            self.summary_label.setText('Klasör izleme durduruldu.')
            show_toast(self.window, 'Klasör izleme durduruldu.', kind='info', title='İzlenen Klasör')
        elif self.watch_monitor is not None:
            self.watch_monitor.seed_existing()
            self.watch_timer.start()
            self.watch_toggle_btn.setText('İzlemeyi Durdur')
            self.summary_label.setText(f'Canlı izleme aktif: {self.watch_monitor.folder}')
            show_toast(self.window, f'Canlı izleme başlatıldı:\n{self.watch_monitor.folder}', kind='success', title='İzlenen Klasör')

    def _poll_watch_folder(self):
        if self.watch_monitor is None or (self.worker and self.worker.isRunning()):
            return
        new_files = self.watch_monitor.poll()
        if new_files:
            dest = self.dest_override or str(self.watch_monitor.folder)
            self._start_plan_worker(
                [str(p) for p in new_files],
                dest,
                self._current_opts(force_auto_apply=True),
                'Yeni dosya algılandı, otomatik ayrılıyor…',
            )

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
            self.clear_plan_btn.setEnabled(False)
            self.rename_clusters_btn.setEnabled(False)
            self.undo_btn.setEnabled(False)
            self.progress.setRange(0, 0)
            if text:
                self.summary_label.setText(text)
        else:
            self.undo_btn.setEnabled(self.last_journal is not None)

    def _start_plan_worker(self, inputs, dest, opts, message):
        self.last_dest_root = dest
        self.open_dest_btn.setEnabled(Path(dest).is_dir())
        self.cancel_event = threading.Event()
        self._set_busy(True, message)
        self.worker = _PlanWorker(inputs, dest, self.mode_combo.currentData(), opts, self.cancel_event)
        self.worker.progressed.connect(self._on_progress)
        self.worker.finished_plan.connect(self._on_plan_finished)
        self.worker.failed.connect(self._on_error)
        self.worker.start()

    def handle_inputs(self, inputs):
        if not inputs or (self.worker and self.worker.isRunning()):
            return
        self._start_plan_worker(inputs, self._infer_dest(inputs), self._current_opts(), 'Fotoğraflar taranıyor…')

    def _clear_preview(self, message='Önizlemek için bir fotoğrafa tıklayın'):
        self._preview_path = None
        self._current_pixmap = None
        self._preview_index = -1
        self.preview_image.clear()
        self.preview_image.setText(message)
        self.preview_caption.setText('')
        if hasattr(self, 'preview_counter'):
            self.preview_counter.setText('')
            self.prev_photo_btn.setEnabled(False)
            self.next_photo_btn.setEnabled(False)

    def _update_nav_buttons(self):
        total = len(self._preview_items)
        idx = self._preview_index
        has_nav = total > 0 and 0 <= idx < total
        self.prev_photo_btn.setEnabled(has_nav and idx > 0)
        self.next_photo_btn.setEnabled(has_nav and idx < total - 1)
        self.preview_counter.setText(f'{idx + 1} / {total}' if has_nav else '')

    def _step_preview(self, delta):
        if not self._preview_items:
            return
        new_idx = self._preview_index + delta
        if 0 <= new_idx < len(self._preview_items):
            self._show_preview(self._preview_items[new_idx])

    def _show_preview(self, item_data):
        if not item_data:
            self._clear_preview()
            return
        if self._preview_items:
            src_str = str(item_data.get('source', ''))
            for i, it in enumerate(self._preview_items):
                if str(it.get('source', '')) == src_str:
                    self._preview_index = i
                    break
        self._update_nav_buttons()
        src = Path(item_data['source'])
        self._preview_path = src
        if not src.is_file():
            self._clear_preview(f'Dosya bulunamadı:\n{src.name}')
            return
        info_text = f"{src.name}\n{item_data.get('relative', '')} · {item_data.get('date_source', '')}"
        self.preview_caption.setText(info_text)
        ext = src.suffix.lower()
        if ext in {'.mp4', '.mov', '.m4v', '.3gp', '.mkv', '.webm', '.avi', '.wmv'}:
            self.preview_image.clear()
            self.preview_image.setText(f'🎬 Video dosyası\n\n{src.name}\n\n(Çift tıklayarak açabilirsiniz)')
            return
        reader = QImageReader(str(src))
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            self.preview_image.clear()
            self.preview_image.setText(f'Önizleme yüklenemedi:\n{src.name}')
            return
        pix = QPixmap.fromImage(image)
        self._current_pixmap = pix
        self._update_preview_pixmap()

    def _update_preview_pixmap(self):
        pix = getattr(self, '_current_pixmap', None)
        if pix is None or pix.isNull():
            return
        rect = self.preview_image.contentsRect()
        w = max(80, rect.width() - 4)
        h = max(80, rect.height() - 4)
        self.preview_image.setPixmap(
            pix.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )

    def _open_lightbox(self):
        if not self._preview_items or self._preview_index < 0:
            return
        dlg = QDialog(self)
        dlg.resize(960, 740)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(10, 10, 10, 10)
        lbl = QLabel()
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        caption = QLabel('')
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav = QHBoxLayout()
        btn_prev = QPushButton('◀ Önceki')
        counter = QLabel('')
        counter.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_next = QPushButton('Sonraki ▶')
        nav.addWidget(btn_prev)
        nav.addWidget(counter, 1)
        nav.addWidget(btn_next)
        lay.addWidget(lbl, 1)
        lay.addWidget(caption)
        lay.addLayout(nav)

        def render():
            idx = self._preview_index
            total = len(self._preview_items)
            item = self._preview_items[idx]
            src = Path(item['source'])
            dlg.setWindowTitle(src.name)
            caption.setText(f"{src.name}  ·  {item.get('relative', '')}")
            counter.setText(f'{idx + 1} / {total}')
            btn_prev.setEnabled(idx > 0)
            btn_next.setEnabled(idx < total - 1)
            self._show_preview(item)
            reader = QImageReader(str(src))
            reader.setAutoTransform(True)
            img = reader.read()
            if img.isNull():
                lbl.clear()
                lbl.setText(f'Önizleme yüklenemedi:\n{src.name}')
            else:
                lbl.setPixmap(
                    QPixmap.fromImage(img).scaled(
                        max(200, dlg.width() - 32),
                        max(200, dlg.height() - 100),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )

        def step(delta):
            new_idx = self._preview_index + delta
            if 0 <= new_idx < len(self._preview_items):
                self._preview_index = new_idx
                render()

        btn_prev.clicked.connect(lambda: step(-1))
        btn_next.clicked.connect(lambda: step(1))

        def on_key(event):
            if event.key() == Qt.Key.Key_Left:
                step(-1)
            elif event.key() == Qt.Key.Key_Right:
                step(1)
            else:
                QDialog.keyPressEvent(dlg, event)

        dlg.keyPressEvent = on_key
        render()
        dlg.exec()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_preview_pixmap()

    def _on_tree_selection_changed(self, current, _previous):
        if current is None:
            return
        data = current.data(0, Qt.ItemDataRole.UserRole)
        if data:
            self._show_preview(data)

    def _on_tree_double_clicked(self, item, _column):
        data = item.data(0, Qt.ItemDataRole.UserRole) if item else None
        if data and sys.platform == 'win32' and Path(data['source']).is_file():
            os.startfile(data['source'])

    def _on_table_selection_changed(self, row, _col, _prev_row, _prev_col):
        if row < 0:
            return
        cell = self.table.item(row, 0)
        data = cell.data(Qt.ItemDataRole.UserRole) if cell else None
        if data:
            self._show_preview(data)

    def _on_table_double_clicked(self, row, _col):
        cell = self.table.item(row, 0)
        data = cell.data(Qt.ItemDataRole.UserRole) if cell else None
        if data and sys.platform == 'win32' and Path(data['source']).is_file():
            os.startfile(data['source'])

    def _populate_views(self, items):
        self._preview_items = list(items)
        # Populate flat file table
        self.table.setRowCount(min(len(items), 250))
        for row, item in enumerate(items[:250]):
            first_cell = QTableWidgetItem(Path(item['source']).name)
            first_cell.setData(Qt.ItemDataRole.UserRole, item)
            self.table.setItem(row, 0, first_cell)
            self.table.setItem(row, 1, QTableWidgetItem(item['relative']))
            self.table.setItem(row, 2, QTableWidgetItem(item['date_source']))

        # Populate collapsible folder summary tree
        self.tree.clear()
        self._clear_preview()
        groups = defaultdict(list)
        for item in items:
            if item.get('action') == 'delete_duplicate':
                folder_key = '🗑️ Silinecek Tekrarlılar (Geri Dönüşüm)'
            else:
                rel = str(item.get('relative', '')).replace('\\', '/')
                folder_key = rel.rsplit('/', 1)[0] if '/' in rel else '(Kök)'
            groups[folder_key].append(item)

        for folder_key in sorted(groups.keys()):
            group_items = groups[folder_key]
            parent = QTreeWidgetItem([folder_key, f'{len(group_items)} dosya'])
            for gitem in group_items[:50]:
                child = QTreeWidgetItem([Path(gitem['source']).name, ''])
                child.setData(0, Qt.ItemDataRole.UserRole, gitem)
                parent.addChild(child)
            if len(group_items) > 50:
                parent.addChild(QTreeWidgetItem([f'… ve {len(group_items) - 50} dosya daha', '']))
            self.tree.addTopLevelItem(parent)

    def _on_progress(self, current, total, name):
        self.progress.setRange(0, max(total, 1))
        self.progress.setValue(current)
        self.summary_label.setText(f'İşleniyor: {current}/{total} · {name}')

    def _on_plan_finished(self, plan):
        self.current_plan = plan
        self.last_dest_root = plan.get('dest_root')
        self.open_dest_btn.setEnabled(bool(self.last_dest_root and Path(self.last_dest_root).is_dir()))
        self._set_busy(False)
        s = plan['summary']
        self._populate_views(plan['items'])

        extras = []
        if s.get('duplicates'):
            extras.append(f"{s['duplicates']} tekrarlı")
        if s.get('blurry'):
            extras.append(f"{s['blurry']} bulanık")
        extra_str = (' · ' + ', '.join(extras)) if extras else ''

        if plan['mode'] in ('people', 'people_cluster'):
            detail = f"{len(s['people'])} kişi/grup"
            if not s['has_face_matcher']:
                detail += ' (yüz modeli/profili bulunamadı → Diğer Kişiler)'
        else:
            detail = f"{len(s['places'])} yer"

        self.rename_clusters_btn.setEnabled(bool(plan.get('clusters')))
        self.clear_plan_btn.setEnabled(bool(plan.get('items')))

        applied = plan.get('_applied')
        if applied is not None:
            self.last_journal = Path(applied['journal_path'])
            self.undo_btn.setEnabled(True)
            self.apply_btn.setEnabled(False)
            self.rename_clusters_btn.setEnabled(False)
            space_note = f" · {format_bytes(applied['saved_bytes'])} yer açıldı" if applied.get('saved_bytes') else ''
            del_note = f", {applied['deleted']} tekrarlı silindi{space_note}" if applied.get('deleted') else ''
            err_note = f" · {len(applied['errors'])} hata" if applied['errors'] else ''
            msg = f"Tamamlandı: {applied['moved']} dosya ayrıldı{del_note} ({len(s['years'])} yıl · {detail}){err_note}"
            self.summary_label.setText(msg)
            show_toast(self.window, msg, kind='warning' if applied['errors'] else 'success', title='Hızlı Tasnif')
        else:
            has_work = s['to_move'] > 0 or s['to_delete'] > 0
            self.apply_btn.setEnabled(has_work)
            space_note = f" (~{format_bytes(s['saved_bytes'])})" if s.get('saved_bytes') else ''
            del_note = f", {s['to_delete']} tekrarlı silinecek{space_note}" if s.get('to_delete') else ''
            self.summary_label.setText(
                f"Hazır: {s['to_move']} dosya ayrılacak{del_note}, {s['already']} zaten düzenli "
                f"({len(s['years'])} yıl · {detail}{extra_str})."
            )

    def _rename_clusters(self):
        if not self.current_plan or not self.current_plan.get('clusters'):
            return
        dlg = _RenameClustersDialog(self.current_plan['clusters'], self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            changed = 0
            for old_label, new_name in dlg.mapping().items():
                changed += rename_cluster_in_plan(self.current_plan, old_label, new_name)
            if changed:
                self._populate_views(self.current_plan['items'])
                self.summary_label.setText(f'{changed} dosya yeni kişi adıyla güncellendi.')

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
        self.rename_clusters_btn.setEnabled(False)
        space_note = f" · {format_bytes(result['saved_bytes'])} yer açıldı" if result.get('saved_bytes') else ''
        del_note = f", {result['deleted']} tekrarlı silindi{space_note}" if result.get('deleted') else ''
        err_note = f" · {len(result['errors'])} hata" if result['errors'] else ''
        msg = f"Tamamlandı: {result['moved']} dosya ayrıldı{del_note}{err_note}."
        self.summary_label.setText(msg)
        show_toast(self.window, msg, kind='warning' if result['errors'] else 'success', title='Tasnif Tamamlandı')

    def undo_last(self):
        if not self.last_journal or not Path(self.last_journal).exists():
            QMessageBox.information(self, 'Geri Al', 'Geri alınacak bir hızlı tasnif işlemi bulunamadı.')
            return
        result = undo_journal(self.last_journal)
        err_note = f" · {len(result['errors'])} hata" if result['errors'] else ''
        msg = f"Geri alındı: {result['restored']} dosya eski konumuna döndü{err_note}."
        self.summary_label.setText(msg)
        show_toast(self.window, msg, kind='warning' if result['errors'] else 'info', title='Geri Al')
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
