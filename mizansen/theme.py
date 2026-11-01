"""Theme definitions and switcher for Mizansen (Light and Dark modes)."""
import json
from .paths import BASE

CONFIG_FILE = BASE / 'theme_config.json'

LIGHT_THEME = '''
QMainWindow, QWidget {
    background: #F7F4ED;
    color: #253D35;
    font-family: "Segoe UI", -apple-system, sans-serif;
    font-size: 10pt;
}
QLabel { background: transparent; }

/* Kenar Çubuğu */
QFrame#Sidebar {
    background: #FFFCF7;
    border: 1px solid #E5DFD3;
    border-radius: 20px;
}

/* Üst Başlık Çubuğu */
QFrame#MizansenTop {
    background: #FFFCF7;
    border: 1px solid #E5DFD3;
    border-radius: 18px;
}

/* Kahraman Kartı (Hero) */
QFrame#MemoryHero {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2F6F5B, stop:1 #245845);
    border: none;
    border-radius: 22px;
}
QFrame#MemoryHero QLabel { color: #FFFCF7; background: transparent; }
QLabel#HeroTitle { font-family: "Segoe UI", sans-serif; font-size: 27pt; font-weight: bold; }
QLabel#Eyebrow { color: #93C5FD; font-size: 9pt; font-weight: 700; letter-spacing: 1px; }
QLabel#SectionHeading { font-family: "Segoe UI", sans-serif; font-size: 18pt; font-weight: bold; color: #253D35; }

/* İstatistik Kartları */
QFrame#CompactStat {
    background: #FFFCF7;
    border: 1px solid #E5DFD3;
    border-radius: 16px;
}
QFrame#CompactStat:hover {
    border-color: #2F6F5B;
    background: #EDF2E8;
}
QLabel#StatNumber { font-size: 24pt; font-weight: 700; color: #2F6F5B; }
QLabel#Muted { color: #64748B; font-size: 9pt; }

/* Aksiyon Düğmeleri */
QPushButton#HeroAction {
    background: #10B981;
    color: #FFFCF7;
    border: none;
    border-radius: 12px;
    padding: 11px 22px;
    font-weight: 700;
}
QPushButton#HeroAction:hover {
    background: #059669;
}

/* Albüm / Bellek Kartları */
QToolButton#MemoryCard, QToolButton#AlbumCard {
    background: #FFFCF7;
    color: #253D35;
    border: 1px solid #E5DFD3;
    border-radius: 16px;
    padding: 12px;
    font-size: 10pt;
    font-weight: 500;
}
QToolButton#MemoryCard:hover, QToolButton#AlbumCard:hover {
    background: #EDF2E8;
    border-color: #2F6F5B;
}

/* Sol Navigasyon Butonları */
QPushButton#NavButton {
    text-align: left;
    padding: 11px 16px;
    border-radius: 12px;
    border: none;
    font-weight: 500;
    color: #475569;
}
QPushButton#NavButton:hover {
    background: #F1F5F9;
    color: #253D35;
}
QPushButton#NavButton[active="true"] {
    background: #2F6F5B;
    color: #FFFCF7;
    font-weight: 600;
}

QPushButton#QuickAction {
    background: #F1F5F9;
    color: #475569;
    border: none;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 600;
}
QPushButton#QuickAction:hover {
    background: #E5DFD3;
}

QLabel#MizansenWordmark {
    color: #2F6F5B;
    font-family: "Segoe UI", sans-serif;
    font-size: 22pt;
    font-weight: bold;
}
QLabel#MizansenMuted { color: #64748B; }

/* Standart Butonlar */
QPushButton {
    background: #FFFCF7;
    color: #253D35;
    border: 1px solid #E5DFD3;
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background: #F7F4ED;
    border-color: #2F6F5B;
}
QPushButton#MizansenPrimary {
    background: #2F6F5B;
    color: #FFFCF7;
    border: none;
    border-radius: 10px;
    padding: 9px 16px;
    font-weight: 600;
}
QPushButton#MizansenPrimary:hover {
    background: #245845;
}
QPushButton#ThemeToggle {
    background: #FFFCF7;
    border: 1px solid #E5DFD3;
    border-radius: 8px;
    padding: 4px 10px;
}

/* Tablolar ve Listeler */
QTableView, QListWidget, QTreeWidget, QTextEdit {
    background: #FFFCF7;
    color: #253D35;
    border: 1px solid #E5DFD3;
    border-radius: 12px;
    outline: none;
    selection-background-color: #DFEBDE;
    selection-color: #253D35;
}
QHeaderView::section {
    background: #F7F4ED;
    color: #475569;
    font-weight: 600;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #E5DFD3;
}

/* Giriş Alanları */
QLineEdit, QComboBox, QDateEdit {
    background: #FFFCF7;
    color: #253D35;
    border: 1px solid #E5DFD3;
    border-radius: 10px;
    padding: 7px 12px;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 2px solid #2F6F5B;
}
QLineEdit#MizansenSearch {
    background: #FFFCF7;
    border: 1px solid #E5DFD3;
    border-radius: 12px;
    padding: 8px 14px;
    font-size: 10pt;
}
QLineEdit#MizansenSearch:focus {
    border: 2px solid #2F6F5B;
}

/* ComboBox Dropdown Menü */
QComboBox QAbstractItemView, QComboBox QListView {
    background: #FFFCF7;
    color: #253D35;
    border: 1px solid #E5DFD3;
    selection-background-color: #DFEBDE;
    selection-color: #253D35;
    outline: none;
}
QComboBox::item {
    background: #FFFCF7;
    color: #253D35;
}
QComboBox::item:selected {
    background: #DFEBDE;
    color: #253D35;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid #64748B;
}


/* Yönlendirmeli ana ekran */
QFrame#GuidedWorkflow {
    background: #FFFCF7;
    border: 1px solid #E7DFD2;
    border-radius: 16px;
}
QFrame#GuidedWorkflow QLabel {
    color: #253D35;
}
QLabel#GuidedWorkflowHeading {
    color: #253D35;
    font-size: 15pt;
    font-weight: 700;
}
QLabel#GuidedWorkflowDescription, QLabel#GuidedWorkflowMeta {
    color: #5B6B65;
}
QLabel#GuidedWorkflowStatus {
    color: #253D35;
    font-weight: 600;
}
QLabel#GuidedHistory {
    color: #64748B;
    background: #F7F4ED;
    border: 1px solid #E7DFD2;
    border-radius: 10px;
    padding: 10px 12px;
}
QComboBox#GuidedSourceSelector {
    background: #FFFCF7;
}
QPushButton#GuidedStep {
    background: #F0E2D3;
    color: #284E43;
    border: none;
    border-radius: 10px;
    padding: 13px;
    text-align: left;
    font-weight: 600;
}
QPushButton#GuidedStep:hover {
    background: #E6D4BC;
}
QPushButton#GuidedStep:disabled {
    background: #E9E2DA;
    color: #8A8F8C;
}

QPushButton#GuidedAnalyzeAction {
    background: #2F6F5B;
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 11px 15px;
    font-weight: 700;
}
QPushButton#GuidedAnalyzeAction:disabled {
    background: #D8DCD6;
    color: #58675F;
}
QPushButton#GuidedStopAction {
    background: transparent;
    border: 1px solid #B8C8BC;
    color: #284E43;
    border-radius: 10px;
    padding: 10px 14px;
}
QPushButton#GuidedStopAction:disabled {
    color: #7A827B;
    border-color: #D8DCD6;
}

/* Tarih inceleme merkezi */
QLabel#DateReviewSummary {
    background: #FFFCF7;
    color: #253D35;
    border: 1px solid #E7DFD2;
    border-radius: 8px;
    padding: 8px;
}
QLabel#DateReviewPreview {
    background: #EDE8DF;
    color: #6E6258;
    border: 1px solid #E7DFD2;
    border-radius: 12px;
    padding: 12px;
}
QTextEdit#DateReviewDetails {
    background: #FFFCF7;
    color: #253D35;
}
QSplitter::handle {
    background: #E5DFD3;
    border-radius: 2px;
}

/* İnce Modern Kaydırma Çubuğu */
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #CBD5E1;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::handle:horizontal:hover {
    background: #94A3B8;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
'''

DARK_THEME = '''
QMainWindow, QWidget {
    background: #12231E;
    color: #F1F5F9;
    font-family: "Segoe UI", -apple-system, sans-serif;
    font-size: 10pt;
}
QLabel { background: transparent; color: #F1F5F9; }

/* Kenar Çubuğu */
QFrame#Sidebar {
    background: #253D35;
    border: 1px solid #334155;
    border-radius: 20px;
}

/* Üst Başlık Çubuğu */
QFrame#MizansenTop {
    background: #253D35;
    border: 1px solid #334155;
    border-radius: 18px;
}

/* Kahraman Kartı (Hero) */
QFrame#MemoryHero {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2F6F5B, stop:1 #245845);
    border: none;
    border-radius: 22px;
}
QFrame#MemoryHero QLabel { color: #FFFCF7; background: transparent; }
QLabel#HeroTitle { font-family: "Segoe UI", sans-serif; font-size: 27pt; font-weight: bold; color: #FFFCF7; }
QLabel#Eyebrow { color: #93C5FD; font-size: 9pt; font-weight: 700; letter-spacing: 1px; }
QLabel#SectionHeading { font-family: "Segoe UI", sans-serif; font-size: 18pt; font-weight: bold; color: #94C8AA; }

/* İstatistik Kartları */
QFrame#CompactStat {
    background: #253D35;
    border: 1px solid #334155;
    border-radius: 16px;
}
QFrame#CompactStat:hover {
    border-color: #2F6F5B;
    background: #284B3E;
}
QLabel#StatNumber { font-size: 24pt; font-weight: 700; color: #94C8AA; }
QLabel#Muted { color: #94A3B8; font-size: 9pt; }

/* Aksiyon Düğmeleri */
QPushButton#HeroAction {
    background: #10B981;
    color: #FFFCF7;
    border: none;
    border-radius: 12px;
    padding: 11px 22px;
    font-weight: 700;
}
QPushButton#HeroAction:hover {
    background: #059669;
}

/* Albüm / Bellek Kartları */
QToolButton#MemoryCard, QToolButton#AlbumCard {
    background: #253D35;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 16px;
    padding: 12px;
    font-size: 10pt;
    font-weight: 500;
}
QToolButton#MemoryCard:hover, QToolButton#AlbumCard:hover {
    background: #284B3E;
    border-color: #2F6F5B;
}

/* Sol Navigasyon Butonları */
QPushButton#NavButton {
    text-align: left;
    padding: 11px 16px;
    border-radius: 12px;
    border: none;
    color: #94A3B8;
    font-weight: 500;
}
QPushButton#NavButton:hover {
    background: #334155;
    color: #F1F5F9;
}
QPushButton#NavButton[active="true"] {
    background: #2F6F5B;
    color: #FFFCF7;
    font-weight: 600;
}

QPushButton#QuickAction {
    background: #334155;
    color: #F1F5F9;
    border: none;
    border-radius: 10px;
    padding: 10px 14px;
    font-weight: 600;
}
QPushButton#QuickAction:hover {
    background: #475569;
}

QLabel#MizansenWordmark {
    color: #94C8AA;
    font-family: "Segoe UI", sans-serif;
    font-size: 22pt;
    font-weight: bold;
}
QLabel#MizansenMuted { color: #94A3B8; }

/* Standart Butonlar */
QPushButton {
    background: #253D35;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 8px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background: #334155;
    border-color: #2F6F5B;
}
QPushButton#MizansenPrimary {
    background: #2F6F5B;
    color: #FFFCF7;
    border: none;
    border-radius: 10px;
    padding: 9px 16px;
    font-weight: 600;
}
QPushButton#MizansenPrimary:hover {
    background: #245845;
}
QPushButton#ThemeToggle {
    background: #253D35;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 4px 10px;
}

/* Tablolar ve Listeler */
QTableView, QListWidget, QTreeWidget, QTextEdit {
    background: #253D35;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 12px;
    outline: none;
    selection-background-color: #284B3E;
    selection-color: #FFFCF7;
}
QHeaderView::section {
    background: #12231E;
    color: #94A3B8;
    font-weight: 600;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #334155;
}

/* Giriş Alanları */
QLineEdit, QComboBox, QDateEdit {
    background: #253D35;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 7px 12px;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
    border: 2px solid #2F6F5B;
}
QLineEdit#MizansenSearch {
    background: #253D35;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 8px 14px;
    font-size: 10pt;
}
QLineEdit#MizansenSearch:focus {
    border: 2px solid #2F6F5B;
}

/* ComboBox Dropdown Menü */
QComboBox QAbstractItemView, QComboBox QListView {
    background: #253D35;
    color: #F1F5F9;
    border: 1px solid #334155;
    selection-background-color: #284B3E;
    selection-color: #FFFCF7;
    outline: none;
}
QComboBox::item {
    background: #253D35;
    color: #F1F5F9;
}
QComboBox::item:selected {
    background: #284B3E;
    color: #FFFCF7;
}
QComboBox::drop-down {
    border: none;
    width: 20px;
}
QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 5px solid #94A3B8;
}


/* Yönlendirmeli ana ekran */
QFrame#GuidedWorkflow {
    background: #F5F1E8;
    border: 1px solid #D7CCBC;
    border-radius: 16px;
}
QFrame#GuidedWorkflow QLabel {
    color: #244238;
}
QLabel#GuidedWorkflowHeading {
    color: #244238;
    font-size: 15pt;
    font-weight: 700;
}
QLabel#GuidedWorkflowDescription, QLabel#GuidedWorkflowMeta {
    color: #4F635B;
}
QLabel#GuidedWorkflowStatus {
    color: #244238;
    font-weight: 600;
}
QLabel#GuidedHistory {
    color: #3E524A;
    background: #ECE4D6;
    border: 1px solid #D7CCBC;
    border-radius: 10px;
    padding: 10px 12px;
}
QComboBox#GuidedSourceSelector {
    background: #214036;
    color: #FFFCF7;
    border-color: #315448;
}
QPushButton#GuidedStep {
    background: #E7DAC9;
    color: #214036;
    border: none;
    border-radius: 10px;
    padding: 13px;
    text-align: left;
    font-weight: 700;
}
QPushButton#GuidedStep:hover {
    background: #DCCCB5;
}
QPushButton#GuidedStep:disabled {
    background: #E1D7CA;
    color: #7B807D;
}

QPushButton#GuidedAnalyzeAction {
    background: #2F6F5B;
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 11px 15px;
    font-weight: 700;
}
QPushButton#GuidedAnalyzeAction:disabled {
    background: #47564F;
    color: #CBD8D0;
}
QPushButton#GuidedStopAction {
    background: transparent;
    border: 1px solid #668475;
    color: #D7E7DA;
    border-radius: 10px;
    padding: 10px 14px;
}
QPushButton#GuidedStopAction:disabled {
    color: #A2B1A8;
    border-color: #47564F;
}

/* Tarih inceleme merkezi */
QLabel#DateReviewSummary {
    background: #F5F1E8;
    color: #244238;
    border: 1px solid #D7CCBC;
    border-radius: 8px;
    padding: 8px;
}
QLabel#DateReviewPreview {
    background: #F5F1E8;
    color: #5B615E;
    border: 1px solid #D7CCBC;
    border-radius: 12px;
    padding: 12px;
}
QTextEdit#DateReviewDetails {
    background: #173028;
    color: #F1F5F9;
    border-color: #315448;
}
QSplitter::handle {
    background: #315448;
    border-radius: 2px;
}

/* İnce Modern Kaydırma Çubuğu */
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #475569;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #64748B;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #475569;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::handle:horizontal:hover {
    background: #64748B;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
'''


def get_current_theme():
    if CONFIG_FILE.exists():
        try:
            data = json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
            return data.get('theme', 'light')
        except Exception:
            pass
    return 'light'


def set_current_theme(mode):
    try:
        CONFIG_FILE.write_text(json.dumps({'theme': mode}), encoding='utf-8')
    except Exception:
        pass


def apply_theme(window, mode=None):
    if mode is None:
        mode = get_current_theme()
    style = DARK_THEME if mode == 'dark' else LIGHT_THEME
    window.setProperty('mizansenDark', mode == 'dark')
    window.setStyleSheet(style)
    for control in getattr(window, '_soft_controls', []):
        control.update_color()
    set_current_theme(mode)
    if hasattr(window, 'theme_toggle_btn'):
        window.theme_toggle_btn.setText('☀️ Açık Tema' if mode == 'dark' else '🌙 Koyu Tema')
