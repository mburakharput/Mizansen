"""Compact Mizansen overview, populated only from the current catalog/cache."""
from collections import defaultdict
from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import (QWidget, QFrame, QLabel, QPushButton, QToolButton,
                             QVBoxLayout, QHBoxLayout, QScrollArea, QSizePolicy)

THEME = '''
QMainWindow, QWidget { background: #F7F3ED; color: #263E38; font-family: "Segoe UI"; font-size: 10pt; }
QLabel { background: transparent; }
QFrame#Sidebar { background: #EDE8DF; border: none; border-radius: 18px; }
QFrame#MizansenTop { background: #FFFCF7; border: 1px solid #E7DFD2; border-radius: 16px; }
QFrame#MemoryHero { background: #284E43; border: none; border-radius: 20px; }
QFrame#MemoryHero QLabel { color: #FFF6E9; background: transparent; }
QLabel#HeroTitle { font-family: Georgia; font-size: 28pt; }
QLabel#Eyebrow { color: #A16F50; font-size: 9pt; font-weight: 600; }
QLabel#SectionHeading { font-family: Georgia; font-size: 17pt; color: #284E43; }
QFrame#CompactStat { background: #FFFCF7; border: 1px solid #E7DFD2; border-radius: 14px; }
QLabel#StatNumber { font-size: 22pt; font-weight: 600; color: #284E43; }
QLabel#Muted { color: #847D70; font-size: 9pt; }
QPushButton#HeroAction { background: #F0D2A8; color: #284E43; border: none; border-radius: 11px; padding: 10px 18px; font-weight: 600; }
QToolButton#MemoryCard { background: #FFFCF7; color: #284E43; border: 1px solid #E4DBCF; border-radius: 14px; padding: 10px; font-size: 10pt; }
QToolButton#MemoryCard:hover { background: #EEE5D7; border-color: #BC8C69; }
QPushButton#NavButton { padding: 10px 12px; }
QPushButton#NavButton[active="true"] { background: #284E43; color: #FFF6E9; }
QPushButton#QuickAction { background: #F0E2D3; color: #6D4C38; border: none; padding: 11px; }
QLabel#MizansenWordmark { color: #284E43; font-family: Georgia; font-size: 20pt; }
QLabel#MizansenMuted { color: #81796E; }
QPushButton { padding: 8px 11px; }
'''

def label(text, name=None):
    w = QLabel(text)
    if name:
        w.setObjectName(name)
    return w

def build_dashboard(window):
    content = window.centralWidget().layout().itemAt(window.centralWidget().layout().count()-1).layout()
    window.dashboard = QScrollArea()
    window.dashboard.setWidgetResizable(True)
    window.dashboard.setFrameShape(QFrame.Shape.NoFrame)
    canvas = QWidget()
    layout = QVBoxLayout(canvas)
    layout.setContentsMargins(6, 4, 6, 10)
    layout.setSpacing(15)
    layout.addWidget(label('KİŞİSEL FOTOĞRAF ARŞİVİNİZ', 'Eyebrow'))
    hero = QFrame()
    hero.setObjectName('MemoryHero')
    row = QHBoxLayout(hero)
    row.setContentsMargins(25, 20, 18, 20)
    text = QVBoxLayout()
    text.addWidget(label('Her fotoğraf,\nbir hikâye.', 'HeroTitle'))
    text.addWidget(label('Anılarını yeniden keşfet. Hepsi bir arada.'))
    window.source_label = label('')
    window.source_label.setWordWrap(True)
    text.addWidget(window.source_label)
    button = QPushButton('Koleksiyonumu keşfet  →')
    button.setObjectName('HeroAction')
    button.clicked.connect(lambda: window.navigate('Fotograflar'))
    text.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
    row.addLayout(text, 3)
    window.hero_images = []
    for i in range(2):
        image = label('MİZANSEN' if i == 0 else 'ANILAR')
        image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image.setFixedSize(148, 170)
        image.setStyleSheet('background: #496B5D; border: 7px solid #F3E5D0; border-radius: 5px; color: #E5D1AF;')
        window.hero_images.append(image)
        row.addWidget(image)
    layout.addWidget(hero)
    stats = QHBoxLayout()
    window.dashboard_values = {}
    for key, title in [('photos','Fotoğraf'), ('videos','Video'), ('folders','Klasör'), ('years','Yıl albümü')]:
        card = QFrame()
        card.setObjectName('CompactStat')
        box = QVBoxLayout(card)
        box.setContentsMargins(18, 10, 18, 10)
        value = label('0', 'StatNumber')
        window.dashboard_values[key] = value
        box.addWidget(value)
        box.addWidget(label(title, 'Muted'))
        stats.addWidget(card)
    layout.addLayout(stats)
    title_row = QHBoxLayout()
    title_row.addWidget(label('Anılarına açılan albümler', 'SectionHeading'))
    title_row.addStretch()
    more = QPushButton('Tüm yıllar  →')
    more.clicked.connect(lambda: window.navigate('Yillar'))
    title_row.addWidget(more)
    layout.addLayout(title_row)
    window.dashboard_albums = QHBoxLayout()
    layout.addLayout(window.dashboard_albums)
    shortcuts = QHBoxLayout()
    for title, key in [('Etkinlik ve klasörler','Etkinlikler'), ('Tarih inceleme','Tarih'), ('Tüm fotoğraflar','Fotograflar')]:
        button = QPushButton(title)
        button.setObjectName('QuickAction')
        button.clicked.connect(lambda checked=False, k=key: window.navigate(k))
        shortcuts.addWidget(button)
    layout.addLayout(shortcuts)
    layout.addWidget(label('Mizansen  •  Anılar düzen içinde', 'Muted'))
    layout.addStretch()
    window.dashboard.setWidget(canvas)
    content.addWidget(window.dashboard, 1)
    window.dashboard.hide()
    update_dashboard(window)

def update_dashboard(window):
    from .window import photo_year, cover_image, format_number
    records = window.records
    photos = [r for r in records if r.get('kind') == 'Fotoğraf']
    groups = defaultdict(list)
    for record in photos:
        year = photo_year(record)
        groups[str(year) if year else 'Tarihi Belirsiz'].append(record)
    values = dict(photos=len(photos), videos=sum(r.get('kind')=='Video' for r in records),
                  folders=len({(r.get('source'),r.get('folder')) for r in records}),
                  years=sum(k.isdigit() for k in groups))
    for key, value in values.items():
        window.dashboard_values[key].setText(format_number(value))
    window.source_label.setText(window.source_combo.currentText() + '  ·  ' + format_number(len(records)) + ' anı')
    # Never download or scan an external disk to decorate the overview.
    from .drive_thumbnails import CACHE
    from .thumbnails import CACHE_DIR
    import hashlib
    def cached_cover(record):
        if record.get('cloud'):
            identity = str(record.get('path','')).removeprefix('gdrive://')
            p = Path(CACHE) / (hashlib.sha256(identity.encode()).hexdigest()+'.jpg')
        else:
            source = Path(record.get('path',''))
            try:
                stat = source.stat()
            except OSError:
                return None
            identity = f'{source}|{stat.st_size}|{stat.st_mtime_ns}|180'
            p = Path(CACHE_DIR) / (hashlib.sha256(identity.encode()).hexdigest()+'.jpg')
        return str(p) if p.is_file() else None
    covers = []
    group_covers = {}
    for key, group in groups.items():
        for record in group[:120]:
            path = cached_cover(record)
            if path:
                group_covers[key] = path
                covers.append(path)
                break
    if len(covers)<2:
        for record in photos[:120]:
            path = cached_cover(record)
            if path and path not in covers:
                covers.append(path)
            if len(covers)>=2:
                break
    for i, image in enumerate(window.hero_images):
        image.clear()
        if i < len(covers):
            image.setPixmap(QPixmap(covers[i]).scaled(134,156,Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation))
        else:
            image.setText('ANILARIN\nBURADA')
    while window.dashboard_albums.count():
        item = window.dashboard_albums.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()
    keys = sorted(groups, key=lambda k: (not k.isdigit(), -int(k) if k.isdigit() else 0))[:4]
    for key in keys:
        button = QToolButton()
        button.setObjectName('MemoryCard')
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.setIconSize(QSize(190,100))
        button.setMinimumHeight(156)
        button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        button.setText(f'{key}\n{format_number(len(groups[key]))} fotoğraf')
        if key in group_covers:
            pix = QPixmap(group_covers[key]).scaled(190,100,Qt.AspectRatioMode.KeepAspectRatioByExpanding,Qt.TransformationMode.SmoothTransformation)
            pix = pix.copy(max(0,(pix.width()-190)//2),max(0,(pix.height()-100)//2),190,100)
            button.setIcon(QIcon(pix))
        def open_year(checked=False, year=key):
            window.navigate('Yillar')
            window.open_album(year)
        button.clicked.connect(open_year)
        window.dashboard_albums.addWidget(button)
    if not keys:
        window.dashboard_albums.addWidget(label('İlk arşivini ekle; anıların burada hayat bulsun.', 'Muted'))
