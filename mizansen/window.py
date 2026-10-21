import sys
import threading
from pathlib import Path
from collections import defaultdict
from PySide6.QtCore import Qt, QObject, QThread, Signal, Slot, QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QComboBox, QTreeWidget, QTreeWidgetItem, QTableWidget, QTableWidgetItem, QTabWidget, QListWidget, QListWidgetItem, QSplitter, QCheckBox, QFileDialog, QInputDialog, QMessageBox, QHeaderView, QStyle, QScrollArea
from . import database
from .scanner import scan_archive
from .thumbnails import thumbnail_for
ROLE = Qt.ItemDataRole.UserRole

class ScanWorker(QObject):
    progress = Signal(int)
    finished = Signal(int, int, bool, int)
    failed = Signal(str)

    def __init__(self, archive_id, folder, cancel_event):
        super().__init__()
        self.archive_id = archive_id
        self.folder = folder
        self.cancel_event = cancel_event

    @Slot()
    def run(self):
        try:
            result = scan_archive(self.archive_id, self.folder, self.progress.emit, self.cancel_event)
            self.finished.emit(*result)
        except Exception as error:
            self.failed.emit(str(error))

import sys
from pathlib import Path
from .media_details import MediaDetailsDialog
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QPushButton, QListWidgetItem, QStyle
from .drive_gallery_worker import DriveGalleryWorker
from .thumbnails import thumbnail_for
ROLE = Qt.ItemDataRole.UserRole
import sys
import sqlite3
from datetime import datetime
from PySide6.QtWidgets import QApplication, QTableWidgetItem
from . import database
import sys
import subprocess
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QMessageBox, QGraphicsDropShadowEffect
from PySide6.QtGui import QColor
from . import database
from .paths import BASE
STYLE = '\nQMainWindow, QWidget {\n    background: #F6F7FB;\n    color: #202736;\n    font-family: "Segoe UI";\n    font-size: 10pt;\n}\n\nQFrame#Sidebar {\n    background: #FFFFFF;\n    border: 1px solid #E8EBF2;\n    border-radius: 18px;\n}\n\nQFrame#Header {\n    background: #FFFFFF;\n    border: 1px solid #E8EBF2;\n    border-radius: 16px;\n}\n\nQLabel#Brand {\n    font-size: 21pt;\n    font-weight: 800;\n    color: #25334B;\n}\n\nQLabel#Subtitle {\n    font-size: 10pt;\n    color: #8490A2;\n}\n\nQLabel#SectionTitle {\n    font-size: 9pt;\n    font-weight: 700;\n    color: #8994A6;\n}\n\nQPushButton {\n    background: #FFFFFF;\n    color: #344054;\n    border: 1px solid #E5EAF2;\n    border-radius: 10px;\n    padding: 10px 14px;\n    font-weight: 500;\n}\n\nQPushButton:hover {\n    background: #F1F5FC;\n    border-color: #C9D9F1;\n}\n\nQPushButton:pressed {\n    background: #E4ECF9;\n}\n\nQPushButton:disabled {\n    color: #ABB3C1;\n    background: #F3F4F6;\n}\n\nQPushButton#NavButton {\n    border: none;\n    background: transparent;\n    text-align: left;\n    padding: 13px 14px;\n    font-size: 10pt;\n}\n\nQPushButton#NavButton:hover {\n    background: #EDF3FC;\n}\n\nQPushButton#NavButton[active="true"] {\n    background: #E7EFFC;\n    color: #285DB5;\n    font-weight: 700;\n}\n\nQComboBox {\n    background: #FFFFFF;\n    border: 1px solid #DDE3ED;\n    border-radius: 10px;\n    padding: 9px 12px;\n    min-height: 18px;\n}\n\nQComboBox:hover {\n    border-color: #9AB9E6;\n}\n\nQComboBox QAbstractItemView {\n    background: #FFFFFF;\n    color: #202736;\n    selection-background-color: #E7EFFC;\n    selection-color: #285DB5;\n}\n\nQTreeWidget, QTableWidget, QListWidget {\n    background: #FFFFFF;\n    border: 1px solid #E8EBF2;\n    border-radius: 14px;\n    padding: 7px;\n    outline: none;\n    alternate-background-color: #F9FAFD;\n}\n\nQTreeWidget::item,\nQTableWidget::item {\n    padding: 7px;\n}\n\nQTreeWidget::item:selected,\nQTableWidget::item:selected,\nQListWidget::item:selected {\n    background: #E7EFFC;\n    color: #225BB2;\n    border-radius: 8px;\n}\n\nQTreeWidget::item:hover,\nQTableWidget::item:hover,\nQListWidget::item:hover {\n    background: #F0F5FC;\n}\n\nQHeaderView::section {\n    background: #F5F7FA;\n    color: #677489;\n    border: none;\n    border-bottom: 1px solid #E5EAF2;\n    padding: 11px;\n    font-weight: 600;\n}\n\nQTabWidget::pane {\n    border: none;\n    background: transparent;\n}\n\nQTabBar::tab {\n    background: transparent;\n    color: #7E899A;\n    padding: 12px 23px;\n    margin-right: 5px;\n    border-bottom: 2px solid transparent;\n}\n\nQTabBar::tab:selected {\n    color: #2D68BC;\n    border-bottom: 2px solid #3B82D6;\n    font-weight: 700;\n}\n\nQLabel {\n    background: transparent;\n}\n\nQCheckBox {\n    spacing: 8px;\n}\n\nQScrollBar:vertical {\n    background: #F4F6F9;\n    width: 10px;\n    border: none;\n    border-radius: 5px;\n}\n\nQScrollBar::handle:vertical {\n    background: #C5CCD7;\n    border-radius: 5px;\n    min-height: 30px;\n}\n\nQScrollBar:horizontal {\n    background: #F4F6F9;\n    height: 10px;\n    border: none;\n}\n\nQScrollBar::handle:horizontal {\n    background: #C5CCD7;\n    border-radius: 5px;\n}\n'
import sys
import re
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QScrollArea, QSizePolicy
from . import database
DASHBOARD_STYLE = '\nQFrame#DashboardHero,\nQFrame#DashboardCard,\nQFrame#DashboardSection {\n    background-color: #FFFFFF;\n    border: 1px solid #E7EBF3;\n    border-radius: 16px;\n}\n\nQLabel#DashboardTitle {\n    color: #25334B;\n    font-size: 22pt;\n    font-weight: 800;\n}\n\nQLabel#DashboardValue {\n    color: #25334B;\n    font-size: 26pt;\n    font-weight: 800;\n}\n\nQLabel#DashboardLabel {\n    color: #7A8799;\n    font-size: 10pt;\n}\n\nQLabel#DashboardHeading {\n    color: #25334B;\n    font-size: 14pt;\n    font-weight: 700;\n}\n\nQPushButton#QuickAction {\n    background-color: #F1F6FF;\n    color: #285FB2;\n    border: 1px solid #DFE9F9;\n    border-radius: 12px;\n    padding: 14px;\n    text-align: left;\n    font-weight: 600;\n}\n\nQPushButton#QuickAction:hover {\n    background-color: #E4EEFF;\n    border-color: #AFC9F2;\n}\n'

def format_number(value):
    return f'{value:,}'.replace(',', '.')

def get_year(value):
    if not value:
        return None
    match = re.match('^(\\d{4})', str(value))
    if not match:
        return None
    year = int(match.group(1))
    if 1900 <= year <= datetime.now().year:
        return year
    return None

class StatCard(QFrame):

    def __init__(self, title, symbol, parent=None):
        super().__init__(parent)
        self.setObjectName('DashboardCard')
        self.setMinimumHeight(150)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(8)
        icon = QLabel(symbol)
        icon.setStyleSheet('font-size: 20pt; color: #407BC8;')
        layout.addWidget(icon)
        self.value = QLabel('0')
        self.value.setObjectName('DashboardValue')
        layout.addWidget(self.value)
        label = QLabel(title)
        label.setObjectName('DashboardLabel')
        label.setWordWrap(True)
        layout.addWidget(label)

    def set_number(self, value):
        self.value.setText(format_number(value))
import sys
from PySide6.QtWidgets import QApplication, QLabel, QFrame, QPushButton, QTabWidget
from . import database
MIZANSEN_THEME = '\nQMainWindow, QWidget {\n    background-color: #FAF8F5;\n    color: #2E2E2E;\n    font-family: "Segoe UI";\n    font-size: 10pt;\n}\n\nQFrame#Sidebar {\n    background-color: #FFFFFF;\n    border: 1px solid #E9E2DA;\n    border-radius: 18px;\n}\n\nQFrame#Header {\n    background-color: #FFFFFF;\n    border: 1px solid #E9E2DA;\n    border-radius: 18px;\n}\n\nQLabel#Brand {\n    font-family: Georgia;\n    font-size: 26pt;\n    font-weight: bold;\n    color: #2F6F6B;\n}\n\nQLabel#Subtitle {\n    color: #817F7A;\n    font-size: 10pt;\n}\n\nQLabel#SectionTitle {\n    color: #2F6F6B;\n    font-size: 9pt;\n    font-weight: bold;\n}\n\nQPushButton {\n    background-color: #FFFFFF;\n    color: #344844;\n    border: 1px solid #E5DED6;\n    border-radius: 12px;\n    padding: 10px 14px;\n}\n\nQPushButton:hover {\n    background-color: #F2EAE1;\n    border-color: #D2BFAF;\n}\n\nQPushButton:pressed {\n    background-color: #E9D7C1;\n}\n\nQPushButton#NavButton {\n    background: transparent;\n    border: none;\n    color: #4F5753;\n    text-align: left;\n    padding: 13px 14px;\n    border-radius: 11px;\n}\n\nQPushButton#NavButton:hover {\n    background-color: #F3EEE7;\n}\n\nQPushButton#NavButton[active="true"] {\n    background-color: #DFEBE7;\n    color: #205853;\n    font-weight: bold;\n}\n\nQPushButton#QuickAction {\n    background-color: #EDF5F1;\n    color: #28625D;\n    border: 1px solid #D7E6DF;\n    border-radius: 13px;\n    padding: 15px;\n    text-align: left;\n    font-weight: bold;\n}\n\nQPushButton#QuickAction:hover {\n    background-color: #DCECE5;\n    border-color: #9EBDB2;\n}\n\nQComboBox, QLineEdit, QSpinBox {\n    background-color: #FFFFFF;\n    border: 1px solid #DFD9D0;\n    border-radius: 11px;\n    padding: 9px 12px;\n    color: #2E2E2E;\n    min-height: 19px;\n}\n\nQComboBox:focus, QLineEdit:focus {\n    border: 1px solid #2F6F6B;\n}\n\nQComboBox QAbstractItemView {\n    background-color: #FFFFFF;\n    color: #2E2E2E;\n    selection-background-color: #DFEBE7;\n    selection-color: #205853;\n}\n\nQTreeWidget, QTableWidget, QListWidget {\n    background-color: #FFFFFF;\n    color: #2E2E2E;\n    border: 1px solid #E9E2DA;\n    border-radius: 15px;\n    padding: 8px;\n    outline: none;\n    alternate-background-color: #FAF8F5;\n}\n\nQTreeWidget::item:selected,\nQTableWidget::item:selected,\nQListWidget::item:selected {\n    background-color: #DFEBE7;\n    color: #205853;\n    border-radius: 8px;\n}\n\nQTreeWidget::item:hover,\nQTableWidget::item:hover,\nQListWidget::item:hover {\n    background-color: #F3EEE7;\n}\n\nQHeaderView::section {\n    background-color: #F5F0EA;\n    color: #52635D;\n    border: none;\n    border-bottom: 1px solid #E5DED6;\n    padding: 12px;\n    font-weight: bold;\n}\n\nQTabWidget::pane {\n    border: none;\n    background: transparent;\n}\n\nQTabBar::tab {\n    background: transparent;\n    color: #82817E;\n    padding: 12px 22px;\n    border-bottom: 3px solid transparent;\n}\n\nQTabBar::tab:selected {\n    color: #2F6F6B;\n    border-bottom: 3px solid #E07A5F;\n    font-weight: bold;\n}\n\nQFrame#DashboardHero,\nQFrame#DashboardCard,\nQFrame#DashboardSection {\n    background-color: #FFFFFF;\n    border: 1px solid #E9E2DA;\n    border-radius: 18px;\n}\n\nQLabel#DashboardTitle {\n    color: #2F6F6B;\n    font-family: Georgia;\n    font-size: 24pt;\n    font-weight: bold;\n}\n\nQLabel#DashboardHeading {\n    color: #2F6F6B;\n    font-size: 14pt;\n    font-weight: bold;\n}\n\nQLabel#DashboardValue {\n    color: #2F6F6B;\n    font-size: 27pt;\n    font-weight: bold;\n}\n\nQLabel#DashboardLabel {\n    color: #817F7A;\n    font-size: 10pt;\n}\n\nQScrollBar:vertical {\n    background-color: #F5F0EA;\n    width: 10px;\n    border: none;\n}\n\nQScrollBar::handle:vertical {\n    background-color: #C3CFC7;\n    border-radius: 5px;\n    min-height: 30px;\n}\n\nQScrollBar:horizontal {\n    background-color: #F5F0EA;\n    height: 10px;\n    border: none;\n}\n\nQScrollBar::handle:horizontal {\n    background-color: #C3CFC7;\n    border-radius: 5px;\n}\n\nQCheckBox {\n    spacing: 8px;\n    color: #465650;\n}\n\nQLabel {\n    background: transparent;\n}\n'
import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget, QFrame, QLabel, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout, QSplitter, QStackedWidget, QScrollArea
from . import database
ROLE = Qt.ItemDataRole.UserRole
EXTRA_STYLE = '\nQFrame#MizansenTop {\n    background-color: #FFFFFF;\n    border: 1px solid #E9E2DA;\n    border-radius: 16px;\n}\n\nQFrame#MizansenDetails {\n    background-color: #FFFFFF;\n    border: 1px solid #E9E2DA;\n    border-radius: 16px;\n}\n\nQLabel#MizansenWordmark {\n    color: #2F6F6B;\n    font-family: Georgia;\n    font-size: 20pt;\n    font-weight: bold;\n}\n\nQLabel#MizansenHeading {\n    color: #2F6F6B;\n    font-size: 15pt;\n    font-weight: bold;\n}\n\nQLabel#MizansenMuted {\n    color: #81817B;\n    font-size: 9pt;\n}\n\nQLineEdit#MizansenSearch {\n    background-color: #F7F5F1;\n    border: 1px solid #ECE6DE;\n    border-radius: 14px;\n    padding: 12px;\n    font-size: 10pt;\n}\n\nQLineEdit#MizansenSearch:focus {\n    border: 1px solid #2F6F6B;\n}\n\nQPushButton#MizansenPrimary {\n    background-color: #2F6F6B;\n    color: #FFFFFF;\n    border: none;\n    border-radius: 12px;\n    padding: 12px;\n    font-weight: bold;\n}\n\nQPushButton#MizansenPrimary:hover {\n    background-color: #245854;\n}\n\nQLabel#MizansenPreview {\n    background-color: #F3EEE7;\n    border-radius: 12px;\n    color: #887C71;\n}\n'
import sys
import hashlib
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout, QScrollArea, QToolButton, QStyle, QFrame
from . import database
from .dosya_adi_tarih import find_filename_date
from .thumbnails import thumbnail_for
from .drive_thumbnails import CACHE as DRIVE_CACHE
PAGE_SIZE = 24
ALBUM_STYLE = '\nQFrame#AlbumHeader {\n    background-color: #FFFFFF;\n    border: 1px solid #E9E2DA;\n    border-radius: 16px;\n}\n\nQToolButton#AlbumCard {\n    background-color: #FFFFFF;\n    color: #2E2E2E;\n    border: 1px solid #E9E2DA;\n    border-radius: 16px;\n    padding: 12px;\n    font-size: 11pt;\n    font-weight: 600;\n}\n\nQToolButton#AlbumCard:hover {\n    background-color: #F4EEE7;\n    border: 2px solid #2F6F6B;\n}\n\nQPushButton#AlbumBack {\n    background-color: #E2EEE9;\n    color: #245E58;\n    border: none;\n    border-radius: 10px;\n    font-weight: bold;\n    padding: 10px 14px;\n}\n'
EVENT_WORDS = ('tatil', 'düğün', 'dugun', 'nişan', 'nisan', 'doğum günü', 'dogum gunu', 'mezuniyet', 'gezi', 'seyahat', 'bayram', 'piknik', 'kamp', 'konser', 'yılbaşı', 'yilbasi', 'kına', 'kina', 'nikah')

def photo_year(record):
    raw = str(record.get('date') or '')
    match = re.match('^(\\d{4})', raw)
    if match:
        year = int(match.group(1))
        if 1950 <= year <= datetime.now().year:
            return year
    proposed, _ = find_filename_date(record.get('name', ''))
    if proposed is not None:
        if 1950 <= proposed.year <= datetime.now().year:
            return proposed.year
    return None

def cover_image(record):
    """
    Album kapaklari sadece hazir onbellekten
    alinir. Bu islem Drive'a baglanmaz.
    """
    path = record.get('path', '')
    if record.get('cloud'):
        if not path.startswith('gdrive://'):
            return None
        file_id = path[len('gdrive://'):]
        key = hashlib.sha256(file_id.encode('utf-8')).hexdigest()
        cached = Path(DRIVE_CACHE) / (key + '.jpg')
        return str(cached) if cached.is_file() else None
    if record.get('kind') == 'Fotoğraf':
        return thumbnail_for(path)
    return None

class MizansenWindow(QMainWindow):

    def _initialize_catalog(self):
        super().__init__()
        database.initialize()
        self.setWindowTitle('FotoArsiv v0.6')
        self.resize(1400, 850)
        self.thread = None
        self.worker = None
        self.cancel_event = None
        self.archives = []
        self.records = []
        self.visible_records = []
        self.folder_children = defaultdict(list)
        self.folder_paths = {}
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        title = QLabel('FotoArsiv | Fotograf ve Video Arsiv Yoneticisi')
        title.setStyleSheet('font-size: 22px; font-weight: bold; padding: 12px;')
        layout.addWidget(title)
        toolbar = QHBoxLayout()
        self.source_combo = QComboBox()
        self.source_combo.currentIndexChanged.connect(self.source_changed)
        self.add_button = QPushButton('Arsiv Ekle')
        self.add_button.clicked.connect(self.add_archive)
        self.scan_button = QPushButton('Yerel Arsivi Tara')
        self.scan_button.clicked.connect(self.start_scan)
        self.stop_button = QPushButton('Durdur')
        self.stop_button.clicked.connect(self.stop_scan)
        self.stop_button.setEnabled(False)
        self.type_combo = QComboBox()
        self.type_combo.addItems(['Tum Medya', 'Fotograf', 'Video'])
        self.type_combo.currentIndexChanged.connect(self.show_records)
        toolbar.addWidget(self.source_combo, 3)
        toolbar.addWidget(self.add_button)
        toolbar.addWidget(self.scan_button)
        toolbar.addWidget(self.stop_button)
        toolbar.addWidget(self.type_combo)
        layout.addLayout(toolbar)
        self.info = QLabel('Hazir')
        layout.addWidget(self.info)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.splitter)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel('Klasorler'))
        self.include_subfolders = QCheckBox('Alt klasorleri de dahil et')
        self.include_subfolders.setChecked(True)
        self.include_subfolders.toggled.connect(self.show_records)
        left_layout.addWidget(self.include_subfolders)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel('Arsiv Klasorleri')
        self.tree.itemSelectionChanged.connect(self.show_records)
        left_layout.addWidget(self.tree)
        self.splitter.addWidget(left)
        right = QWidget()
        right_layout = QVBoxLayout(right)
        self.tabs = QTabWidget()
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(['Dosya Adi', 'Tur', 'Tarih', 'Boyut (MB)', 'Klasor', 'Kaynak'])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tabs.addTab(self.table, 'Dosya Listesi')
        self.gallery = QListWidget()
        self.gallery.setViewMode(QListWidget.ViewMode.IconMode)
        self.gallery.setIconSize(QSize(160, 160))
        self.gallery.setGridSize(QSize(195, 215))
        self.gallery.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.gallery.setMovement(QListWidget.Movement.Static)
        self.gallery.setWordWrap(True)
        self.gallery.itemDoubleClicked.connect(self.open_preview)
        self.tabs.addTab(self.gallery, 'Galeri')
        self.tabs.currentChanged.connect(self.tab_changed)
        right_layout.addWidget(self.tabs)
        self.splitter.addWidget(right)
        self.splitter.setSizes([360, 1040])
        self.refresh_sources()

    def refresh_sources(self):
        previous = self.source_combo.currentData()
        self.all_archives = database.list_archives()
        from .archive_workflow import visible
        self.archive_status=getattr(self,'archive_status',{})
        self.show_completed=getattr(self,'show_completed',False)
        # Local folders are processing inputs, not permanent library imports.
        self.work_archives = visible(self.all_archives,self.archive_status,self.show_completed)
        self.archives = [a for a in self.all_archives if a[2] != 'local']
        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        for archive_id, name, kind, location in self.archives:
            label = ('[Drive] ' if kind == 'google_drive' else '[Disk] ') + name

            self.source_combo.addItem(label, archive_id)
        self.source_combo.addItem('Tüm Arşivler - Birleşik Liste', '__all__')
        index = self.source_combo.findData(previous)
        if index >= 0:
            self.source_combo.setCurrentIndex(index)
        elif self.source_combo.count():
            self.source_combo.setCurrentIndex(0)
        self.source_combo.blockSignals(False)
        from .workflow_controls import sync_pages
        sync_pages(self)
        self.source_changed()

    def current_archive(self):
        archive_id = self.source_combo.currentData()
        for archive in self.archives:
            if archive[0] == archive_id:
                return archive
        return None

    def add_archive(self):
        # Opening a source for sorting never registers it in the library selector.
        button = self.nav_buttons.get('Icerik')
        if button is None:
            return
        button.click()
        self.content_page.add_folder()

    def _catalog_source_changed(self, *_):
        if self.thread is not None:
            return
        archive = self.current_archive()
        self.records = []
        self.folder_children = defaultdict(list)
        self.folder_paths = {}
        self.tree.clear()
        if archive is None:
            self.scan_button.setEnabled(False)
            self.load_combined()
            return
        archive_id, name, kind, location = archive
        self.scan_button.setEnabled(kind == 'local')
        if kind == 'google_drive':
            self.load_drive(archive_id)
        else:
            self.load_local(archive_id, location)

    def load_drive(self, archive_id):
        with database.connect() as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            if 'archive_settings' not in tables or 'drive_folders' not in tables or 'drive_media' not in tables:
                self.info.setText('Google Drive veritabanı tabloları henüz oluşturulmamış.')
                return
            setting = db.execute('''
                SELECT root_folder_id
                FROM archive_settings
                WHERE archive_id = ?
            ''', (archive_id,)).fetchone()
            if not setting:
                self.info.setText('Google Drive arsiv koku bulunamadi.')
                return
            root_id = setting[0]
            folders = db.execute('\n                SELECT drive_id, name, parent_id, full_path\n                FROM drive_folders\n                WHERE archive_id = ?\n            ', (archive_id,)).fetchall()
            media = db.execute('\n                SELECT drive_id, name, mime_type,\n                       size, capture_time, folder_path,\n                       parent_id\n                FROM drive_media\n                WHERE archive_id = ?\n            ', (archive_id,)).fetchall()
        info = {row[0]: {'name': row[1], 'parent': row[2], 'path': row[3]} for row in folders}
        if root_id not in info:
            self.info.setText('Kok klasor katalogda yok.')
            return
        for fid, item in info.items():
            self.folder_children[item['parent']].append(fid)
            self.folder_paths[fid] = item['path']
        allowed = self.descendants(root_id)
        for fid, filename, mime, size, date, path, parent in media:
            if parent not in allowed:
                continue
            kind = 'Fotoğraf' if mime.startswith('image/') else 'Video'
            self.records.append({'name': filename, 'kind': kind, 'date': date or '', 'size': size or 0, 'folder': path or '', 'parent': parent, 'path': f'gdrive://{fid}', 'source': 'Google Drive', 'cloud': True})
        items = {}
        root_item = QTreeWidgetItem([info[root_id]['name']])
        root_item.setData(0, ROLE, root_id)
        self.tree.addTopLevelItem(root_item)
        items[root_id] = root_item
        for fid in sorted(allowed - {root_id}, key=lambda x: (info[x]['name'].casefold(), x)):
            item = QTreeWidgetItem([info[fid]['name']])
            item.setData(0, ROLE, fid)
            item.setToolTip(0, info[fid]['path'] or '')
            items[fid] = item
        for fid in allowed - {root_id}:
            parent = info[fid]['parent']
            if parent in items:
                items[parent].addChild(items[fid])
            else:
                root_item.addChild(items[fid])
        root_item.setExpanded(True)
        self.tree.setCurrentItem(root_item)

    def load_local(self, archive_id, location):
        with database.connect() as db:
            rows = db.execute('\n                SELECT filename, media_type, size,\n                       capture_date, path\n                FROM media\n                WHERE archive_id = ?\n            ', (archive_id,)).fetchall()
        folders = {str(Path(location))}
        root_path = Path(location)
        for filename, kind, size, date, path in rows:
            parent = str(Path(path).parent)
            self.records.append({'name': filename, 'kind': kind, 'date': date or '', 'size': size, 'folder': parent, 'parent': parent, 'path': path, 'source': 'Harici Disk / Yerel', 'cloud': False})
            current = Path(parent)
            while True:
                folders.add(str(current))
                if current == root_path or current.parent == current:
                    break
                current = current.parent
        items = {}
        for folder in sorted(folders, key=lambda p: (len(Path(p).parts), p.casefold())):
            folder_path = Path(folder)
            title = folder_path.name or folder
            item = QTreeWidgetItem([title])
            item.setData(0, ROLE, folder)
            items[folder] = item
            if folder == str(root_path):
                self.tree.addTopLevelItem(item)
            else:
                parent = str(folder_path.parent)
                if parent in items:
                    items[parent].addChild(item)
                else:
                    self.tree.addTopLevelItem(item)
            self.folder_children[str(folder_path.parent)].append(folder)
        root_item = items.get(str(root_path))
        if root_item:
            root_item.setExpanded(True)
            self.tree.setCurrentItem(root_item)
        else:
            self.show_records()

    def load_combined(self):
        self.tree.clear()
        root_item = QTreeWidgetItem(['Tum Arsivler - Birlesik Liste'])
        root_item.setData(0, ROLE, '__all__')
        self.tree.addTopLevelItem(root_item)
        with database.connect() as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            rows = db.execute("\n                SELECT a.id, a.name, a.kind,\n                       m.filename, m.media_type,\n                       m.size, m.capture_date, m.path\n                FROM media m\n                JOIN archives a ON a.id = m.archive_id\n                WHERE a.kind = 'local'\n            ").fetchall()
            drive_rows = []
            roots = {}
            folder_rows = []
            if 'drive_media' in tables and 'archive_settings' in tables and 'drive_folders' in tables:
                drive_rows = db.execute('\n                SELECT a.name, d.drive_id, d.name,\n                       d.mime_type, d.size,\n                       d.capture_time, d.folder_path,\n                       d.parent_id, d.archive_id\n                FROM drive_media d\n                JOIN archives a ON a.id = d.archive_id\n                JOIN archive_settings s\n                  ON s.archive_id = d.archive_id\n            ').fetchall()
                roots = dict(db.execute('\n                SELECT archive_id, root_folder_id\n                FROM archive_settings\n            ').fetchall())
                folder_rows = db.execute('\n                SELECT archive_id, drive_id, parent_id\n                FROM drive_folders\n            ').fetchall()
        self.records = []
        allowed_ids = {a[0] for a in self.archives}
        for aid, source, source_kind, name, kind, size, date, path in rows:
            if aid not in allowed_ids:
                continue
            self.records.append({'archive_id': aid, 'name': name, 'kind': kind, 'date': date or '', 'size': size or 0, 'folder': str(Path(path).parent), 'parent': None, 'path': path, 'source': source, 'cloud': False})
        parents = {(aid, fid): parent for aid, fid, parent in folder_rows}

        def inside_root(aid, folder_id):
            root_id = roots.get(aid)
            seen = set()
            while folder_id and folder_id not in seen:
                if folder_id == root_id:
                    return True
                seen.add(folder_id)
                folder_id = parents.get((aid, folder_id))
            return False
        for source, fid, name, mime, size, date, folder, parent, aid in drive_rows:
            if aid not in allowed_ids or not inside_root(aid, parent):
                continue
            self.records.append({'archive_id': aid, 'name': name, 'kind': 'Fotoğraf' if mime.startswith('image/') else 'Video', 'date': date or '', 'size': size or 0, 'folder': folder or '', 'parent': None, 'path': f'gdrive://{fid}', 'source': source, 'cloud': True})
        self.tree.setCurrentItem(root_item)

    def descendants(self, root_id):
        result = set()
        pending = [root_id]
        while pending:
            fid = pending.pop()
            if fid in result:
                continue
            result.add(fid)
            pending.extend(self.folder_children.get(fid, []))
        return result

    def _catalog_show_records(self, *_):
        selected = self.tree.selectedItems()
        archive = self.current_archive()
        if archive and selected:
            folder_id = selected[0].data(0, ROLE)
            if self.include_subfolders.isChecked():
                allowed = self.descendants(folder_id)
            else:
                allowed = {folder_id}
            records = [r for r in self.records if r['parent'] in allowed]
        else:
            records = list(self.records)
        selected_type = self.type_combo.currentIndex()
        if selected_type == 1:
            records = [r for r in records if r['kind'] == 'Fotoğraf']
        elif selected_type == 2:
            records = [r for r in records if r['kind'] == 'Video']
        records.sort(key=lambda r: (r['date'] or '', r['name'].casefold()), reverse=True)
        self.visible_records = self.search_records(records)
        records = self.visible_records
        display = records[:5000]
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(display))
        for row_index, record in enumerate(display):
            values = [record['name'], record['kind'], record['date'] or 'Bilinmiyor', f"{record['size'] / 1048576:.2f}", record['folder'], record['source']]
            for col, value in enumerate(values):
                self.table.setItem(row_index, col, QTableWidgetItem(str(value)))
        self.table.setSortingEnabled(True)
        self.info.setText(f'{len(records)} medya kaydi | Listede ilk {len(display)} kayit')
        self.gallery.clear()
        if self.tabs.currentIndex() == 1:
            self.load_gallery()

    def start_scan(self):
        if self.thread is not None:
            return
        archive = self.current_archive()
        if not archive or archive[2] != 'local':
            return
        archive_id, name, kind, folder = archive
        if not Path(folder).is_dir():
            QMessageBox.warning(self, 'Kaynak Yok', 'Yerel arsiv klasoru erisilebilir degil.')
            return
        self.cancel_event = threading.Event()
        self.thread = QThread()
        self.worker = ScanWorker(archive_id, folder, self.cancel_event)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.progress.connect(lambda n: self.info.setText(f'Taranan: {n}'))
        self.worker.finished.connect(self.scan_finished)
        self.worker.failed.connect(self.scan_failed)
        self.worker.finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.failed.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.finished.connect(self.scan_cleanup)
        self.scan_button.setEnabled(False)
        self.add_button.setEnabled(False)
        self.source_combo.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.info.setText(f'Taranıyor: {name}')
        self.thread.start()

    def stop_scan(self):
        if self.cancel_event:
            self.cancel_event.set()
            self.stop_button.setEnabled(False)
            self.info.setText('Durdurma bekleniyor...')

    def scan_finished(self, count, errors, cancelled, missing):
        self.info.setText(f'Tarama: {count} dosya, {errors} hata, iptal={cancelled}, eksik={missing}')

    def scan_failed(self, message):
        QMessageBox.critical(self, 'Tarama Hatasi', message)

    def scan_cleanup(self):
        self.worker = None
        self.thread = None
        self.cancel_event = None
        self.stop_button.setEnabled(False)
        self.add_button.setEnabled(True)
        self.source_combo.setEnabled(True)
        self.source_changed()
        from .workflow_controls import request_refresh
        request_refresh(self)

    def _catalog_closeEvent(self, event):
        if self.thread is not None:
            self.stop_scan()
            QMessageBox.information(self, 'Tarama', 'Taramanin durmasini bekleyin.')
            event.ignore()
        else:
            event.accept()

    def _initialize_paging(self):
        self.gallery_generation = 0
        self.gallery_offset = 0
        self.active_worker = None
        self.pending_download = None
        self.closing_requested = False
        self._initialize_catalog()
        self.setWindowTitle('FotoArsiv v0.8 - Birlesik Akilli Galeri')
        self.gallery.setIconSize(QSize(180, 180))
        self.gallery.setGridSize(QSize(215, 230))
        self.more_button = QPushButton('Sonraki 100 Fotograf / Video')
        self.more_button.clicked.connect(self.load_next_page)
        right_layout = self.tabs.parentWidget().layout()
        right_layout.addWidget(self.more_button)
        self.more_button.setEnabled(False)
        if self.tabs.currentIndex() == 1:
            self.load_gallery()

    def _paging_show_records(self, *_):
        self.gallery_generation += 1
        self.gallery_offset = 0
        self.pending_download = None
        if self.active_worker is not None:
            self.active_worker.requestInterruption()
        self._catalog_show_records()
        if hasattr(self, 'more_button'):
            if self.tabs.currentIndex() != 1:
                self.more_button.setEnabled(False)

    def start_download(self, requests, generation):
        if self.active_worker is not None:
            self.pending_download = (requests, generation)
            return
        records = [record for _, record in requests]
        indexes = [index for index, _ in requests]
        worker = DriveGalleryWorker(records, self)
        self.active_worker = worker

        def ready(local_index, image_path):
            if generation != self.gallery_generation:
                return
            if local_index >= len(indexes):
                return
            gallery_index = indexes[local_index]
            item = self.gallery.item(gallery_index)
            if item is not None:
                item.setIcon(QIcon(image_path))
        worker.thumbnail_ready.connect(ready)
        worker.finished.connect(lambda: self.download_finished(worker))
        worker.start()

    def _paging_tab_changed(self, index):
        if index == 1:
            self.load_gallery()

    def open_preview(self, item):
        record = item.data(ROLE)
        if not record:
            return
        self.open_media_record(record)

    def open_media_record(self, record, records=None):
        if not hasattr(self, 'photo_viewer'):
            from .photo_viewer import PhotoViewer
            self.photo_viewer = PhotoViewer(self)
            self.preview_page_index = self.pages.addWidget(self.photo_viewer)
        if self.pages.currentIndex() != self.preview_page_index:
            self.photo_viewer.return_index = self.pages.currentIndex()
        self.pages.setCurrentIndex(self.preview_page_index)
        self.photo_viewer.open_record(record, records if records is not None else getattr(self, 'visible_records', []))


    def closeEvent(self, event):
        controls=getattr(self,'workflow_controls',None)
        if controls and controls.close(event): return
        content = getattr(self, 'content_page', None)
        if content is not None and content.worker is not None:
            content.closing = True
            content.stop_job()
            event.ignore()
            return
        sorting = getattr(self, 'sorting_page', None)
        if sorting is not None and sorting.worker is not None:
            sorting.closing = True
            sorting.stop_job()
            event.ignore()
            return
        viewer = getattr(self, 'photo_viewer', None)
        if viewer is not None and viewer.workers:
            self._closing_preview = True
            viewer.cancel()
            self.info.setText('Önizleme indirmesi durduruluyor…')
            event.ignore()
            return
        if self.active_worker is not None:
            self.closing_requested = True
            self.active_worker.requestInterruption()
            self.info.setText('Indirme islemi durduruluyor...')
            event.ignore()
            return
        self._catalog_closeEvent(event)

    def _initialize_date_reviews(self):
        self._initialize_paging()
        self.setWindowTitle('FotoArsiv v1.9 - Akilli Tarih Galerisi')

    def get_date_reviews(self):
        """Onaylari arsiv ve dosya kimligiyle oku."""
        reviews = {}
        with database.connect() as db:
            tables = {row[0] for row in db.execute("\n                    SELECT name FROM sqlite_master\n                    WHERE type = 'table'\n                ")}
            if 'date_reviews' in tables:
                for aid, fid, date in db.execute('\n                    SELECT archive_id, drive_id, approved_date\n                    FROM date_reviews\n                '):
                    reviews[aid, fid] = {'date': date, 'kind': 'full'}
            if 'year_reviews' in tables:
                for aid, fid, year in db.execute('\n                    SELECT archive_id, drive_id, approved_year\n                    FROM year_reviews\n                '):
                    key = (aid, fid)
                    if key not in reviews:
                        reviews[key] = {'date': str(year), 'kind': 'year'}
        return reviews

    def drive_archive_for(self, record):
        """Kaydin ait oldugu Drive arsivini bul."""
        if not record.get('cloud'):
            return None
        archive = self.current_archive()
        if archive is not None:
            if archive[2] == 'google_drive':
                return archive[0]
            return None
        matches = [a[0] for a in self.archives if a[2] == 'google_drive' and a[1] == record.get('source')]
        if len(matches) == 1:
            return matches[0]
        return None

    def apply_date_information(self):
        reviews = self.get_date_reviews()
        for record in self.records:
            if 'original_date' not in record:
                record['original_date'] = record.get('date') or ''
            record['date'] = record['original_date']
            record['date_label'] = 'Tarih bilinmiyor'
            record['date_origin'] = 'Bilinmiyor'
            if not record.get('cloud'):
                if record['date']:
                    record['date_label'] = record['date'] + ' · Yerel dosya'
                    record['date_origin'] = 'Yerel katalog'
                continue
            path = record.get('path', '')
            if not path.startswith('gdrive://'):
                continue
            file_id = path[len('gdrive://'):]
            aid = self.drive_archive_for(record)
            if aid is None:
                continue
            review = reviews.get((aid, file_id))
            if review:
                date_text = review['date']
                if review['kind'] == 'full':
                    try:
                        date = datetime.strptime(date_text[:10], '%Y-%m-%d')
                        record['date'] = date.strftime('%Y-%m-%d')
                        record['date_label'] = date.strftime('%d.%m.%Y') + ' · Onaylı'
                        record['date_origin'] = 'Manuel tam tarih'
                        continue
                    except ValueError:
                        pass
                elif review['kind'] == 'year':
                    try:
                        year = int(date_text)
                        if 1900 <= year <= datetime.now().year:
                            record['date'] = str(year)
                            record['date_label'] = str(year) + ' · Yıl onaylı'
                            record['date_origin'] = 'Manuel yıl'
                            continue
                    except ValueError:
                        pass
            raw = record['original_date']
            if raw:
                try:
                    parsed = datetime.fromisoformat(raw.replace('Z', '+00:00'))
                    record['date'] = parsed.strftime('%Y-%m-%dT%H:%M:%S')
                    record['date_label'] = parsed.strftime('%d.%m.%Y') + ' · Metadata'
                    record['date_origin'] = 'Drive metadata'
                except ValueError:
                    record['date_label'] = raw + ' · Metadata'
                    record['date_origin'] = 'Drive metadata'

    def _date_reviews_show_records(self, *_):
        self.apply_date_information()
        self._paging_show_records()
        self.table.setSortingEnabled(False)
        for row_index, record in enumerate(self.visible_records[:5000]):
            item = QTableWidgetItem(record.get('date_label', 'Tarih bilinmiyor'))
            item.setToolTip('Tarih kaynagi: ' + record.get('date_origin', 'Bilinmiyor'))
            self.table.setItem(row_index, 2, item)
        self.table.setSortingEnabled(True)

    def _initialize_navigation(self):
        self._initialize_date_reviews()
        self.setWindowTitle('FotoArsiv v3.0 | Fotograf Arsiv Yoneticisi')
        self.resize(1500, 900)
        self.setMinimumSize(1050, 660)
        self.setStyleSheet(STYLE)
        self.nav_buttons = {}
        self.build_modern_layout()
        self.gallery.setSpacing(8)
        self.gallery.setUniformItemSizes(True)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.set_active_nav('Fotograflar')

    def build_modern_layout(self):
        root = self.centralWidget()
        old_layout = root.layout()
        for index in range(old_layout.count()):
            item = old_layout.itemAt(index)
            widget = item.widget()
            if isinstance(widget, QLabel):
                if 'FotoArsiv' in widget.text():
                    widget.hide()
                    break
        old_layout.removeWidget(self.splitter)
        header = QFrame()
        header.setObjectName('Header')
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 14, 20, 14)
        heading = QVBoxLayout()
        brand = QLabel('FotoArsiv')
        brand.setObjectName('Brand')
        subtitle = QLabel('Fotograflarin, anilarin, tek bir yerde.')
        subtitle.setObjectName('Subtitle')
        heading.addWidget(brand)
        heading.addWidget(subtitle)
        header_layout.addLayout(heading)
        header_layout.addStretch()
        version = QLabel('v3.0')
        version.setStyleSheet('background: #EAF2FF;color: #3266AE;padding: 8px 14px;border-radius: 10px;font-weight: bold;')
        header_layout.addWidget(version)
        old_layout.insertWidget(0, header)
        content_layout = QHBoxLayout()
        content_layout.setSpacing(14)
        sidebar = QFrame()
        sidebar.setObjectName('Sidebar')
        sidebar.setFixedWidth(224)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(12, 18, 12, 18)
        nav.setSpacing(5)
        library_title = QLabel('KUTUPHANE')
        library_title.setObjectName('SectionTitle')
        nav.addWidget(library_title)
        nav.addSpacing(8)
        entries = [('Genel Bakis', '⌂  Genel Bakış'), ('Fotograflar', '▦  Tüm Fotoğraflar'), ('Videolar', '▷  Videolar'), ('Yillar', '▤  Yıl Albümleri'), ('Etkinlikler', '◇  Etkinlikler'), ('Tarih', '◷  Tarih İnceleme')]
        for key, title in entries:
            button = QPushButton(title)
            button.setObjectName('NavButton')
            button.setProperty('active', False)
            button.clicked.connect(lambda checked=False, k=key: self.navigate(k))
            nav.addWidget(button)
            self.nav_buttons[key] = button
        nav.addSpacing(22)
        sources_title = QLabel('ARSIVLER')
        sources_title.setObjectName('SectionTitle')
        nav.addWidget(sources_title)
        nav.addSpacing(7)
        cloud_button = QPushButton('☁  Google Drive')
        cloud_button.setObjectName('NavButton')
        cloud_button.clicked.connect(lambda: self.select_archive_kind('google_drive'))
        nav.addWidget(cloud_button)
        disk_button = QPushButton('▣  Harici Disk')
        disk_button.setObjectName('NavButton')
        disk_button.clicked.connect(lambda: self.select_archive_kind('local'))
        nav.addWidget(disk_button)
        combined_button = QPushButton('▦  Birleşik Görünüm')
        combined_button.setObjectName('NavButton')
        combined_button.clicked.connect(self.select_combined)
        nav.addWidget(combined_button)
        nav.addStretch()
        note = QLabel('Orijinal dosyalar korunur.\nArsivler birbirine karistirilmaz.')
        note.setWordWrap(True)
        note.setObjectName('Subtitle')
        nav.addWidget(note)
        content_layout.addWidget(sidebar)
        content_layout.addWidget(self.splitter, 1)
        old_layout.addLayout(content_layout, 1)
        old_layout.setContentsMargins(16, 16, 16, 16)
        old_layout.setSpacing(12)
        self.splitter.setSizes([250, 1000])

    def set_active_nav(self, key):
        for name, button in self.nav_buttons.items():
            button.setProperty('active', name == key)
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

    def _navigation_navigate(self, key):
        if key == 'Fotograflar':
            self.type_combo.setCurrentIndex(1)
            self.tabs.setCurrentIndex(1)
        elif key == 'Videolar':
            self.type_combo.setCurrentIndex(2)
            self.tabs.setCurrentIndex(0)
        elif key == 'Genel Bakis':
            self.type_combo.setCurrentIndex(0)
            self.tabs.setCurrentIndex(0)
            self.show_overview()
        elif key == 'Yillar':
            if hasattr(self, 'album_page_index'):
                self.pages.setCurrentIndex(self.album_page_index)
                self.show_album_cards('Yillar')
        elif key == 'Etkinlikler':
            if hasattr(self, 'album_page_index'):
                self.pages.setCurrentIndex(self.album_page_index)
                self.show_album_cards('Etkinlikler')
        elif key == 'Tarih':
            if hasattr(self, 'date_review_page'):
                self.pages.setCurrentIndex(self.date_review_index)
                self.date_review_page.reload()
        self.set_active_nav(key)

    def select_archive_kind(self, kind):
        for archive in self.archives:
            if archive[2] == kind:
                index = self.source_combo.findData(archive[0])
                if index >= 0:
                    self.source_combo.setCurrentIndex(index)
                return
        QMessageBox.information(self, 'Arsiv', 'Bu turde kayitli arsiv bulunamadi.')

    def select_combined(self):
        index = self.source_combo.findData('__all__')
        if index >= 0:
            self.source_combo.setCurrentIndex(index)

    def _initialize_overview(self):
        self._initialize_navigation()
        self.setWindowTitle('FotoArsiv v3.1 | Modern Genel Bakış')
        self.setStyleSheet(self.styleSheet() + DASHBOARD_STYLE)
        self.dashboard = None
        self.cards = {}
        self.build_dashboard()
        self.navigate('Genel Bakis')

    def show_overview(self):
        self.update_dashboard()
        self.splitter.hide()
        self.dashboard.show()
        self.set_active_nav('Genel Bakis')

    def _overview_navigate(self, key):
        if key != 'Genel Bakis':
            if self.dashboard is not None:
                self.dashboard.hide()
                self.splitter.show()
        self._navigation_navigate(key)

    def _overview_source_changed(self, *args):
        self._catalog_source_changed(*args)
        if getattr(self, 'dashboard', None) is not None:
            self.update_dashboard()

    def _initialize_branding(self):
        self._initialize_overview()
        self.setWindowTitle('Mizansen | Fotoğraf ve Anı Arşivi')
        self.setStyleSheet(self.styleSheet() + MIZANSEN_THEME)
        self.apply_branding()
        self.apply_navigation()
        self.apply_gallery_style()
        self.navigate('Genel Bakis')

    def apply_branding(self):
        for label in self.findChildren(QLabel):
            if label.objectName() == 'Brand':
                label.setText('Mizansen')
            elif label.objectName() == 'Subtitle' and 'Fotograflarin' in label.text():
                label.setText('Fotoğraf ve Anı Arşivi')
        for frame in self.findChildren(QFrame):
            if frame.objectName() != 'Header':
                continue
            for label in frame.findChildren(QLabel):
                if label.text() == 'v3.0':
                    label.setText('Mizansen')
                    label.setStyleSheet('background-color: #EDF5F1;color: #2F6F6B;padding: 8px 14px;border-radius: 10px;font-weight: bold;')
        if hasattr(self, 'dashboard'):
            for label in self.dashboard.findChildren(QLabel):
                if label.text() == 'Genel Bakış':
                    label.setText('Anıların bir arada')
                elif 'Fotoğrafların, videoların' in label.text():
                    label.setText('Fotoğraflarını keşfet, anılarının izini sür.')

    def apply_navigation(self):
        names = {'Genel Bakis': '⌂  Genel Bakış', 'Fotograflar': '▦  Tüm Fotoğraflar', 'Videolar': '▷  Videolar', 'Yillar': '◷  Yıl Albümleri', 'Etkinlikler': '◇  Etkinlikler', 'Tarih': '▤  Tarih İnceleme'}
        for key, title in names.items():
            button = self.nav_buttons.get(key)
            if button is not None:
                button.setText(title)
        self.tabs.setTabText(0, 'Dosya Listesi')
        self.tabs.setTabText(1, 'Fotoğraf Galerisi')
        self.add_button.setText('Arşiv Ekle')
        self.scan_button.setText('Yerel Arşivi Tara')
        self.stop_button.setText('Durdur')
        self.include_subfolders.setText('Alt klasörleri de göster')
        self.type_combo.setItemText(0, 'Tüm Medya')
        self.type_combo.setItemText(1, 'Fotoğraf')
        self.type_combo.setItemText(2, 'Video')
        self.table.setHorizontalHeaderLabels(['Dosya Adı', 'Tür', 'Tarih', 'Boyut (MB)', 'Klasör', 'Kaynak'])
        self.tree.setHeaderLabel('Arşiv Klasörleri')

    def apply_gallery_style(self):
        self.gallery.setSpacing(12)
        self.gallery.setUniformItemSizes(True)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.splitter.setChildrenCollapsible(False)

    def _initialize_gallery_shell(self):
        self._initialize_branding()
        self.setWindowTitle('Mizansen | Fotoğraf ve Anı Arşivi')
        self.resize(1550, 920)
        self.detail_record = None
        self.build_new_interface()
        self.setStyleSheet(self.styleSheet() + EXTRA_STYLE)
        self.gallery.currentItemChanged.connect(self.gallery_selection_changed)
        self.navigate('Genel Bakis')

    def build_new_interface(self):
        root = self.centralWidget()
        root_layout = root.layout()
        for frame in self.findChildren(QFrame):
            if frame.objectName() == 'Header':
                frame.hide()
        top = QFrame()
        top.setObjectName('MizansenTop')
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(20, 12, 20, 12)
        top_layout.setSpacing(12)
        brand_area = QVBoxLayout()
        brand_area.setSpacing(2)
        brand = QLabel('Mizansen')
        brand.setObjectName('MizansenWordmark')
        subtitle = QLabel('Fotoğraf ve Anı Arşivi')
        subtitle.setObjectName('MizansenMuted')
        brand_area.addWidget(brand)
        brand_area.addWidget(subtitle)
        from PySide6.QtGui import QPixmap
        from .paths import RESOURCE_DIR
        logo = QLabel()
        logo.setPixmap(QPixmap(str(RESOURCE_DIR / 'mizansen' / 'assets' / 'mizansen.png')).scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo.setFixedSize(44,44)
        top_layout.addWidget(logo)
        top_layout.addLayout(brand_area)
        self.search = QLineEdit()
        self.search.setObjectName('MizansenSearch')
        self.search.setPlaceholderText('Dosya, klasör, tarih veya içerik grubu ara…')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_visible_gallery)
        top_layout.addWidget(self.search, 1)
        self.source_combo.setMinimumWidth(190)
        self.source_combo.setMaximumWidth(290)
        top_layout.addWidget(self.source_combo)
        top_layout.addWidget(self.type_combo)
        actions = QHBoxLayout()
        actions.setSpacing(5)
        self.add_button.setText('Arşiv Ekle')
        self.scan_button.setText('Tara')
        self.stop_button.setText('Durdur')
        actions.addWidget(self.add_button)
        actions.addWidget(self.scan_button)
        actions.addWidget(self.stop_button)
        top_layout.addLayout(actions)
        root_layout.insertWidget(0, top)
        self.info.hide()
        content_item = root_layout.itemAt(root_layout.count() - 1)
        content = content_item.layout()
        if content is None:
            raise RuntimeError('Ana içerik düzeni bulunamadı.')
        content.removeWidget(self.splitter)
        content.removeWidget(self.dashboard)
        self.pages = QStackedWidget()
        self.pages.setObjectName('MizansenPages')
        content.addWidget(self.pages, 1)
        self.pages.addWidget(self.dashboard)
        gallery_page = QWidget()
        gallery_layout = QVBoxLayout(gallery_page)
        gallery_layout.setContentsMargins(0, 0, 0, 0)
        gallery_layout.setSpacing(10)
        heading_row = QHBoxLayout()
        self.page_title = QLabel('Fotoğraf Koleksiyonum')
        self.page_title.setObjectName('MizansenHeading')
        self.page_subtitle = QLabel('')
        self.page_subtitle.setObjectName('MizansenMuted')
        heading_row.addWidget(self.page_title)
        heading_row.addStretch()
        heading_row.addWidget(self.page_subtitle)
        gallery_layout.addLayout(heading_row)
        self.gallery_split = QSplitter(Qt.Orientation.Horizontal)
        self.gallery_split.setChildrenCollapsible(False)
        self.gallery_split.addWidget(self.splitter)
        details = QFrame()
        details.setObjectName('MizansenDetails')
        details.setMinimumWidth(245)
        details.setMaximumWidth(330)
        detail_layout = QVBoxLayout(details)
        detail_layout.setContentsMargins(18, 22, 18, 22)
        detail_layout.setSpacing(12)
        detail_title = QLabel('Fotoğraf Ayrıntıları')
        detail_title.setObjectName('MizansenHeading')
        detail_layout.addWidget(detail_title)
        self.detail_preview = QLabel('Fotoğraf seçilmedi')
        self.detail_preview.setObjectName('MizansenPreview')
        self.detail_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.detail_preview.setWordWrap(True)
        self.detail_preview.setMinimumHeight(170)
        detail_layout.addWidget(self.detail_preview)
        self.detail_name = QLabel('Galeriden bir fotoğraf seç.')
        self.detail_name.setWordWrap(True)
        self.detail_name.setStyleSheet('font-size: 11pt;font-weight: bold;color: #2E2E2E;')
        detail_layout.addWidget(self.detail_name)
        self.detail_info = QLabel('')
        self.detail_info.setWordWrap(True)
        self.detail_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.detail_info.setObjectName('MizansenMuted')
        detail_layout.addWidget(self.detail_info)
        self.detail_open = QPushButton('Fotoğrafı Aç')
        self.detail_open.setObjectName('MizansenPrimary')
        self.detail_open.setEnabled(False)
        self.detail_open.clicked.connect(self.open_selected_preview)
        detail_layout.addWidget(self.detail_open)
        detail_layout.addStretch()
        self.gallery_split.addWidget(details)
        self.gallery_split.setSizes([1030, 290])
        gallery_layout.addWidget(self.gallery_split, 1)
        self.pages.addWidget(gallery_page)
        self.splitter.setSizes([215, 1000])
        self.tabs.setCurrentIndex(1)
        root_layout.setContentsMargins(12, 12, 12, 12)

    def _gallery_shell_navigate(self, key):
        if not hasattr(self, 'pages'):
            return self._overview_navigate(key)
        if key == 'Genel Bakis':
            self.update_dashboard()
            self.pages.setCurrentIndex(0)
        elif key == 'Fotograflar':
            self.pages.setCurrentIndex(1)
            self.splitter.show()
            self.type_combo.setCurrentIndex(1)
            self.tabs.setCurrentIndex(1)
            self.page_title.setText('Tüm Fotoğraflar')
        elif key == 'Videolar':
            self.pages.setCurrentIndex(1)
            self.splitter.show()
            self.type_combo.setCurrentIndex(2)
            self.tabs.setCurrentIndex(0)
            self.page_title.setText('Videolar')
        elif key == 'Yillar':
            if hasattr(self, 'album_page_index'):
                self.pages.setCurrentIndex(self.album_page_index)
                self.show_album_cards('Yillar')
        elif key == 'Etkinlikler':
            if hasattr(self, 'album_page_index'):
                self.pages.setCurrentIndex(self.album_page_index)
                self.show_album_cards('Etkinlikler')
        elif key == 'Tarih':
            if hasattr(self, 'date_review_page'):
                self.pages.setCurrentIndex(self.date_review_index)
                self.date_review_page.reload()
        else:
            return
        self.set_active_nav(key)

    def gallery_selection_changed(self, current, previous=None):
        if current is None:
            self.detail_record = None
            self.detail_name.setText('Galeriden bir fotoğraf seç.')
            self.detail_info.clear()
            self.detail_preview.setText('Fotoğraf seçilmedi')
            self.detail_preview.setPixmap(__import__('PySide6.QtGui', fromlist=['QPixmap']).QPixmap())
            self.detail_open.setEnabled(False)
            return
        record = current.data(ROLE)
        if not isinstance(record, dict):
            return
        self.detail_record = record
        self.detail_name.setText(record.get('name', ''))
        date = record.get('date_label') or record.get('date') or 'Tarih bilinmiyor'
        size = (record.get('size') or 0) / 1048576
        self.detail_info.setText(f"Tarih: {date}\n\nTür: {record.get('kind', '')}\n\nBoyut: {size:.2f} MB\n\nKaynak: {record.get('source', '')}\n\nKlasör:\n{record.get('folder', '')}")
        self.detail_preview.setText('')
        pixmap = current.icon().pixmap(240, 180)
        if not pixmap.isNull():
            self.detail_preview.setPixmap(pixmap)
        self.detail_open.setEnabled(True)

    def open_selected_preview(self):
        item = self.gallery.currentItem()
        if item is not None:
            self.open_preview(item)

    def search_records(self, records):
        from .catalog_search import store_signature, matching_records, normalized
        from . import content_engine as engine
        term = self.search.text() if hasattr(self, 'search') else ''
        if not term.strip():
            return list(records)
        signature = store_signature(engine.STORE)
        if getattr(self, '_search_tags_signature', None) != signature:
            tags = {}
            for item in engine.all_items():
                payload = item.get('payload', {})
                source = payload.get('source') or payload.get('path')
                if source and item.get('state', 'active') == 'active':
                    labels = [item.get('label', '')] + list(item.get('labels', []))
                    names = [engine.GROUPS.get(label, label) for label in labels]
                    tags[str(source)] = {normalized(label) for label in labels + names}
            self._search_tags_cache = tags
            self._search_tags_signature = signature
        return matching_records(records, term, self._search_tags_cache)

    def filter_visible_gallery(self, text):
        self.show_records()

    def _gallery_shell_source_changed(self, *args):
        self._overview_source_changed(*args)
        if hasattr(self, 'pages'):
            self.update_dashboard()

    def _previous_show_records(self, *args):
        self._date_reviews_show_records(*args)
        if hasattr(self, 'page_subtitle'):
            self.page_subtitle.setText(f'{len(self.visible_records):,} medya kaydı')

    def tab_changed(self, index):
        self._paging_tab_changed(index)

    def __init__(self):
        self.album_mode = None
        self.selected_album = None
        self._initialize_gallery_shell()
        self.setWindowTitle('Mizansen | Akıllı Albümler')
        self.setStyleSheet(self.styleSheet() + ALBUM_STYLE)
        self.album_groups = {}
        self.build_album_page()
        gallery_page = self.pages.widget(1)
        gallery_layout = gallery_page.layout()
        self.back_button = QPushButton('← Albümlere Dön')
        self.back_button.setObjectName('AlbumBack')
        gallery_layout.insertWidget(0, self.back_button)
        self.back_button.clicked.connect(self.back_to_albums)
        self.back_button.hide()
        self.navigate('Genel Bakis')

    def build_album_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)
        header = QFrame()
        header.setObjectName('AlbumHeader')
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(24, 20, 24, 20)
        self.album_title = QLabel('Albümlerim')
        self.album_title.setObjectName('MizansenHeading')
        self.album_description = QLabel()
        self.album_description.setWordWrap(True)
        self.album_description.setObjectName('MizansenMuted')
        header_layout.addWidget(self.album_title)
        header_layout.addWidget(self.album_description)
        outer.addWidget(header)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.album_canvas = QWidget()
        self.album_grid = QGridLayout(self.album_canvas)
        self.album_grid.setContentsMargins(6, 6, 6, 6)
        self.album_grid.setSpacing(16)
        self.album_grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self.album_canvas)
        outer.addWidget(scroll, 1)
        self.album_page_index = self.pages.addWidget(page)
        from .tarih_inceleme import DateReviewPage
        self.date_review_page = DateReviewPage(self)
        self.date_review_index = self.pages.addWidget(self.date_review_page)

    def make_groups(self, mode):
        groups = defaultdict(list)
        for record in self.records:
            if record.get('kind') != 'Fotoğraf':
                continue
            if mode == 'Yillar':
                year = photo_year(record)
                key = str(year) if year is not None else 'Tarihi Belirsiz'
            else:
                folder = (record.get('folder') or '').replace('\\', '/').rstrip('/')
                source = record.get('source', 'Bilinmeyen kaynak')
                key = (source, folder)
            groups[key].append(record)
        return groups

    def sorted_keys(self, mode):
        keys = list(self.album_groups.keys())
        if mode == 'Yillar':
            return sorted(keys, key=lambda value: (value == 'Tarihi Belirsiz', -int(value) if value.isdigit() else 0))

        def event_sort(key):
            source, path = key
            name = Path(path).name if path else 'Ana Klasör'
            candidate = any((word in name.casefold() for word in EVENT_WORDS))
            return (not candidate, name.casefold(), source.casefold(), path.casefold())
        return sorted(keys, key=event_sort)

    def clear_cards(self):
        while self.album_grid.count():
            item = self.album_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def find_cover(self, records):
        for record in records[:24]:
            image = cover_image(record)
            if image:
                return image
        return None

    def album_label(self, key):
        if self.album_mode == 'Yillar':
            return key
        source, path = key
        name = Path(path).name if path else 'Ana Klasör'
        return name

    def show_album_cards(self, mode):
        self.album_mode = mode
        self.selected_album = None
        self.album_groups = self.make_groups(mode)
        self.clear_cards()
        if mode == 'Yillar':
            self.album_title.setText('Yıl Albümleri')
            self.album_description.setText('Fotoğraflarının yıllara göre oluşturulmuş sanal albümleri.')
        else:
            self.album_title.setText('Etkinlik ve Klasör Albümleri')
            self.album_description.setText('Mevcut klasörlerden oluşturulan albümler. Fotoğrafların yeri değiştirilmez.')
        keys = self.sorted_keys(mode)
        for index, key in enumerate(keys):
            records = self.album_groups[key]
            button = QToolButton()
            button.setObjectName('AlbumCard')
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(175, 120))
            button.setFixedSize(205, 190)
            cover = self.find_cover(records)
            if cover:
                button.setIcon(QIcon(cover))
            else:
                button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon))
            title = self.album_label(key)
            button.setText(f'{title}\n{len(records)} fotoğraf')
            if mode == 'Etkinlikler':
                source, path = key
                button.setToolTip(f'Kaynak: {source}\nKlasör: {path}')
            button.clicked.connect(lambda checked=False, k=key: self.open_album(k))
            self.album_grid.addWidget(button, index // 3, index % 3)
        if not keys:
            empty = QLabel('Bu arşivde gösterilecek albüm bulunamadı.')
            self.album_grid.addWidget(empty, 0, 0)
        total = sum((len(records) for records in self.album_groups.values()))
        self.album_description.setText(self.album_description.text() + f'\n{len(keys)} albüm · ' + f'{total} fotoğraf')
        self.pages.setCurrentIndex(self.album_page_index)
        self.back_button.hide()
        self.set_active_nav(mode)

    def back_to_albums(self):
        if self.album_mode:
            self.show_album_cards(self.album_mode)

    def _previous_navigate(self, key):
        if not hasattr(self, 'album_page_index'):
            return self._gallery_shell_navigate(key)
        if key in ('Yillar', 'Etkinlikler'):
            self.show_album_cards(key)
            return
        if key == 'Tarih':
            if hasattr(self, 'date_review_page'):
                self.pages.setCurrentIndex(self.date_review_index)
                self.date_review_page.reload()
                self.set_active_nav(key)
            return
        self.album_mode = None
        self.selected_album = None
        self.splitter.widget(0).show()
        self.back_button.hide()
        self._gallery_shell_navigate(key)
        if key in ('Fotograflar', 'Videolar'):
            self.show_records()

    def source_changed(self, *args):
        self._gallery_shell_source_changed(*args)
        if hasattr(self, 'album_page_index') and self.album_mode:
            self.show_album_cards(self.album_mode)

    def build_dashboard(self):
        from .dashboard import build_dashboard
        build_dashboard(self)

    def update_dashboard(self):
        if getattr(self, 'dashboard', None) is None:
            return
        from .dashboard import update_dashboard
        update_dashboard(self)

    def open_module(self, filename):
        import subprocess
        module = Path(filename).stem
        if not (BASE / 'mizansen' / (module + '.py')).is_file():
            QMessageBox.warning(self, 'Modül bulunamadı', filename)
            return
        subprocess.Popen([sys.executable, '-m', 'mizansen.' + module], cwd=str(BASE), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

    def load_next_page(self):
        if self.closing_requested or self.active_worker is not None:
            return
        start = self.gallery_offset
        end = min(start + PAGE_SIZE, len(self.visible_records))
        requests = []
        for record in self.visible_records[start:end]:
            image = cover_image(record)
            icon = QIcon(image) if image else self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay if record['kind'] == 'Video' else QStyle.StandardPixmap.SP_FileIcon)
            item = QListWidgetItem(icon, record['name'])
            item.setData(ROLE, record)
            item.setToolTip(f"{record['source']}\n{record['folder']}\n{record.get('date_label', '')}")
            self.gallery.addItem(item)
            if record.get('cloud') and record['kind'] == 'Fotoğraf' and (not image):
                requests.append((self.gallery.count() - 1, record))
        self.gallery_offset = end
        self.more_button.setEnabled(end < len(self.visible_records))
        self.info.setText(f'{end}/{len(self.visible_records)} medya listelendi.')
        if requests:
            self.more_button.setEnabled(False)
            self.start_download(requests, self.gallery_generation)

    def load_gallery(self):
        self.gallery_generation += 1
        self.gallery_offset = 0
        self.pending_download = None
        if self.active_worker is not None:
            self.active_worker.requestInterruption()
            self.reload_after_worker = True
        self.gallery.clear()
        if hasattr(self, 'more_button'):
            self.more_button.setEnabled(False)
        if self.tabs.currentIndex() == 1 and self.visible_records:
            self.load_next_page()

    def download_finished(self, worker):
        if self.active_worker is not worker:
            return
        self.active_worker = None
        worker.deleteLater()
        if self.closing_requested:
            self.close()
            return
        if getattr(self, 'reload_after_worker', False):
            self.reload_after_worker = False
            if self.tabs.currentIndex() == 1:
                self.load_next_page()
            return
        self.more_button.setEnabled(self.gallery_offset < len(self.visible_records))

    def open_album(self, key):
        records = self.album_groups.get(key, [])
        if not records:
            return
        self.selected_album = key
        self.pages.setCurrentIndex(1)
        self.splitter.show()
        self.type_combo.blockSignals(True)
        self.type_combo.setCurrentIndex(1)
        self.type_combo.blockSignals(False)
        self.tabs.blockSignals(True)
        self.tabs.setCurrentIndex(1)
        self.tabs.blockSignals(False)
        self.splitter.widget(0).hide()
        self.visible_records = self.search_records(sorted(records, key=lambda r: (str(r.get('date') or ''), r['name'].casefold()), reverse=True))
        self.page_title.setText(self.album_label(key))
        self.page_subtitle.setText(f'{len(records)} fotoğraf')
        self.back_button.show()
        self.load_gallery()

    def show_records(self, *args):
        from .content_engine import filter_hidden
        self.records = filter_hidden(self.records)
        if getattr(self, 'selected_album', None) is not None and hasattr(self, 'album_groups'):
            self.open_album(self.selected_album)
            return
        self._previous_show_records(*args)

    def navigate(self, key):
        self._previous_navigate(key)
        if key == 'Genel Bakis' and hasattr(self, 'pages'):
            self.dashboard.show()
        if key in ('Yillar', 'Etkinlikler') and hasattr(self, 'album_grid'):
            width = max(600, self.pages.width() - 60)
            columns = max(2, width // 230)
            widgets = [self.album_grid.itemAt(i).widget() for i in range(self.album_grid.count())]
            for i, widget in enumerate(widgets):
                self.album_grid.removeWidget(widget)
                self.album_grid.addWidget(widget, i // columns, i % columns)
