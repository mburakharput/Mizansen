"""Unified modern Light & Dark theme system for Mizansen."""
import json
from pathlib import Path
from .paths import BASE

CONFIG_FILE = BASE / 'theme_config.json'
_ARROW = (Path(__file__).parent / 'assets' / 'chevron.svg').as_posix()
_CHECK = (Path(__file__).parent / 'assets' / 'check.svg').as_posix()

_TEMPLATE = '''
/* ====== Base & Windows ====== */
QMainWindow, QWidget, QDialog {{
    background: {bg};
    color: {text};
    font-family: "Segoe UI", -apple-system, sans-serif;
    font-size: 9.5pt;
}}
QLabel {{
    background: transparent;
    color: {text};
}}
QLabel:disabled {{
    color: {disabled_text};
}}
QStatusBar {{
    background: {surface};
    color: {muted};
    border-top: 1px solid {border};
    padding: 2px 8px;
}}
QToolTip {{
    background: {elevated};
    color: {text};
    border: 1px solid {border_strong};
    border-radius: 6px;
    padding: 5px 8px;
}}

/* ====== Menu Bar & Popups ====== */
QMenuBar {{
    background: {surface};
    color: {text};
    border-bottom: 1px solid {border};
    padding: 2px 6px;
}}
QMenuBar::item {{
    background: transparent;
    padding: 5px 10px;
    border-radius: 6px;
}}
QMenuBar::item:selected {{
    background: {hover};
    color: {text};
}}
QMenu {{
    background: {elevated};
    color: {text};
    border: 1px solid {border_strong};
    border-radius: 10px;
    padding: 5px;
}}
QMenu::item {{
    padding: 7px 16px;
    border-radius: 6px;
    color: {text};
}}
QMenu::item:selected {{
    background: {accent_soft};
    color: {text};
}}
QMenu::separator {{
    height: 1px;
    background: {border};
    margin: 4px 8px;
}}

/* ====== Main Structural Frames ====== */
QFrame#Sidebar {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 18px;
}}
QFrame#MizansenTop {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 16px;
}}
QFrame#MemoryHero {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {hero_a}, stop:1 {hero_b});
    border: none;
    border-radius: 20px;
}}
QFrame#MemoryHero QLabel {{
    color: #FFFFFF;
    background: transparent;
}}
QLabel#HeroTitle {{
    font-size: 22pt;
    font-weight: 700;
    color: #FFFFFF;
}}
QLabel#Eyebrow {{
    color: {eyebrow};
    font-size: 9pt;
    font-weight: 700;
    letter-spacing: 1px;
}}
QLabel#SectionHeading {{
    font-size: 16pt;
    font-weight: 700;
    color: {heading};
}}
QLabel#MizansenWordmark {{
    color: {accent_text};
    font-size: 21pt;
    font-weight: 700;
}}
QLabel#MizansenMuted, QLabel#Muted {{
    color: {muted};
    font-size: 9pt;
}}
QLabel#SidebarSection {{
    background: {input_bg};
    color: {accent_text};
    border: 1px solid {border};
    border-radius: 7px;
    padding: 4px 10px;
    margin-top: 4px;
    margin-bottom: 2px;
    font-size: 8pt;
    font-weight: 700;
    letter-spacing: 1px;
}}

/* ====== Stat & Album Cards ====== */
QFrame#CompactStat {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 14px;
}}
QFrame#CompactStat:hover {{
    border-color: {accent};
    background: {hover};
}}
QLabel#StatNumber {{
    font-size: 19pt;
    font-weight: 700;
    color: {accent_text};
}}
QToolButton#MemoryCard, QToolButton#AlbumCard {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    border-radius: 14px;
    padding: 12px;
    font-weight: 500;
}}
QToolButton#MemoryCard:hover, QToolButton#AlbumCard:hover {{
    background: {hover};
    border-color: {accent};
}}

/* ====== Quick Sort Drop Zone & Preview ====== */
QFrame#QuickDropZone {{
    background: {drop_bg};
    border: 2px dashed {border_strong};
    border-radius: 14px;
}}
QFrame#QuickDropZone[hovering="true"] {{
    background: {accent_soft};
    border: 2px dashed {accent};
}}
QFrame#QuickPreviewCard, QFrame#TabContentCard {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 14px;
}}
QFrame#TabContentCard > QWidget,
QFrame#TabContentCard QScrollArea,
QFrame#TabContentCard QScrollArea > QWidget > QWidget {{
    background: transparent;
    border: none;
}}

/* ====== Buttons ====== */
QPushButton {{
    background: {elevated};
    color: {text};
    border: 1px solid {border_strong};
    border-radius: 10px;
    padding: 7px 14px;
    font-weight: 500;
}}
QPushButton:hover {{
    background: {hover};
    border-color: {accent};
}}
QPushButton:pressed {{
    background: {accent_soft};
}}
QPushButton:disabled {{
    background: {disabled_bg};
    color: {disabled_text};
    border-color: {border};
}}
QPushButton#NavButton {{
    background: transparent;
    text-align: left;
    padding: 10px 14px;
    border-radius: 11px;
    border: none;
    font-weight: 500;
    color: {nav_text};
}}
QPushButton#NavButton:hover {{
    background: {hover};
    color: {text};
}}
QPushButton#NavButton[active="true"] {{
    background: {accent};
    color: #FFFFFF;
    font-weight: 600;
}}
QPushButton#MizansenPrimary, QPushButton#QuickPrimary, QPushButton#GuidedAnalyzeAction {{
    background: {accent};
    color: #FFFFFF;
    border: 1px solid {accent};
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 600;
}}
QPushButton#MizansenPrimary:hover, QPushButton#QuickPrimary:hover, QPushButton#GuidedAnalyzeAction:hover {{
    background: {accent_hover};
    border-color: {accent_hover};
}}
QPushButton#MizansenPrimary:disabled, QPushButton#QuickPrimary:disabled, QPushButton#GuidedAnalyzeAction:disabled {{
    background: {disabled_bg};
    color: {disabled_text};
    border-color: {border};
}}
QPushButton#HeroAction {{
    background: #10B981;
    color: #FFFFFF;
    border: none;
    border-radius: 12px;
    padding: 11px 22px;
    font-weight: 700;
}}
QPushButton#HeroAction:hover {{
    background: #059669;
}}
QPushButton#QuickAction {{
    background: {elevated};
    color: {text};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 9px 14px;
    font-weight: 600;
}}
QPushButton#QuickAction:hover {{
    background: {hover};
    border-color: {accent};
}}
QPushButton#ThemeToggle {{
    background: {elevated};
    color: {text};
    border: 1px solid {border_strong};
    border-radius: 8px;
    padding: 4px 11px;
    font-weight: 500;
}}
QPushButton#ThemeToggle:hover {{
    border-color: {accent};
    background: {hover};
}}
QPushButton#IconClearBtn {{
    padding: 4px 8px;
    min-width: 28px;
    border-radius: 8px;
}}

/* ====== Inputs & Dropdowns ====== */
QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background: {input_bg};
    color: {text};
    border: 1px solid {border_strong};
    border-radius: 9px;
    padding: 6px 11px;
    selection-background-color: {accent};
    selection-color: #FFFFFF;
}}
QLineEdit:hover, QComboBox:hover, QDateEdit:hover {{
    border-color: {accent};
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {{
    border: 1.5px solid {accent};
}}
QLineEdit:disabled, QComboBox:disabled, QDateEdit:disabled {{
    background: {disabled_bg};
    color: {disabled_text};
    border-color: {border};
}}
QLineEdit#MizansenSearch {{
    background: {input_bg};
    border: 1px solid {border_strong};
    border-radius: 12px;
    padding: 8px 14px;
}}
QLineEdit#MizansenSearch:focus {{
    border: 1.5px solid {accent};
}}
QComboBox {{
    combobox-popup: 0;
    padding-right: 30px;
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    border: none;
    width: 26px;
    background: transparent;
}}
QComboBox::down-arrow {{
    image: url("{arrow}");
    width: 12px;
    height: 8px;
}}
QComboBox QAbstractItemView, QComboBox QListView {{
    background: {elevated};
    color: {text};
    border: 1px solid {border_strong};
    outline: none;
    selection-background-color: {accent_soft};
    selection-color: {text};
}}

/* ====== CheckBoxes ====== */
QCheckBox {{
    color: {text};
    spacing: 7px;
    padding: 2px 4px;
}}
QCheckBox:disabled {{
    color: {disabled_text};
}}
QCheckBox::indicator {{
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1.5px solid {border_strong};
    background: {input_bg};
}}
QCheckBox::indicator:hover {{
    border-color: {accent};
}}
QCheckBox::indicator:checked {{
    background: {accent};
    border-color: {accent};
    image: url("{check}");
}}

/* ====== Tabs ====== */
QTabWidget::pane {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 12px;
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {muted};
    padding: 8px 16px;
    margin-right: 4px;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    border: 1px solid transparent;
    font-weight: 500;
}}
QTabBar::tab:hover {{
    color: {text};
    background: {hover};
}}
QTabBar::tab:selected {{
    background: {surface};
    color: {accent_text};
    border: 1px solid {border};
    border-bottom-color: {surface};
    font-weight: 600;
}}

/* ====== Tables, Trees & Lists ====== */
QTableView, QTableWidget, QListWidget, QTreeWidget, QTextEdit {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    border-radius: 12px;
    outline: none;
    alternate-background-color: {alt_row};
    selection-background-color: {accent_soft};
    selection-color: {text};
}}
QTableWidget::item, QTableView::item, QTreeWidget::item, QListWidget::item {{
    padding: 5px 8px;
    border-radius: 5px;
    color: {text};
}}
QTableWidget::item:hover, QTreeWidget::item:hover, QListWidget::item:hover {{
    background: {hover};
}}
QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected {{
    background: {accent_soft};
    color: {text};
}}
QHeaderView::section {{
    background: {header_bg};
    color: {muted};
    font-weight: 600;
    padding: 7px 10px;
    border: none;
    border-bottom: 1px solid {border};
}}
QTableCornerButton::section {{
    background: {header_bg};
    border: none;
    border-bottom: 1px solid {border};
}}

/* ====== Progress Bar ====== */
QProgressBar {{
    background: {input_bg};
    color: {text};
    border: 1px solid {border};
    border-radius: 7px;
    text-align: center;
    min-height: 12px;
}}
QProgressBar::chunk {{
    background: {accent};
    border-radius: 6px;
}}

/* ====== Guided Workflow & Date Review ====== */
QFrame#GuidedWorkflow {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 16px;
}}
QFrame#GuidedWorkflow QLabel {{
    color: {text};
}}
QLabel#GuidedWorkflowHeading {{
    color: {heading};
    font-size: 14pt;
    font-weight: 700;
}}
QLabel#GuidedWorkflowDescription, QLabel#GuidedWorkflowMeta {{
    color: {muted};
}}
QLabel#GuidedWorkflowStatus {{
    color: {text};
    font-weight: 600;
}}
QLabel#GuidedHistory {{
    color: {muted};
    background: {input_bg};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 10px 12px;
}}
QComboBox#GuidedSourceSelector {{
    background: {input_bg};
    color: {text};
    border: 1px solid {border_strong};
}}
QPushButton#GuidedStep {{
    background: {accent_soft};
    color: {text};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 9px 12px;
    text-align: left;
    font-weight: 600;
}}
QPushButton#GuidedStep:hover {{
    border-color: {accent};
}}
QPushButton#GuidedStep:disabled {{
    background: {disabled_bg};
    color: {disabled_text};
}}
QPushButton#GuidedStopAction {{
    background: transparent;
    border: 1px solid {border_strong};
    color: {text};
    border-radius: 10px;
    padding: 9px 14px;
}}
QPushButton#GuidedStopAction:disabled {{
    color: {disabled_text};
    border-color: {border};
}}
QLabel#DateReviewSummary {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    border-radius: 10px;
    padding: 9px;
}}
QLabel#DateReviewPreview {{
    background: {input_bg};
    color: {muted};
    border: 1px solid {border};
    border-radius: 12px;
    padding: 12px;
}}
QTextEdit#DateReviewDetails {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
}}

/* ====== Splitters & Scrollbars ====== */
QSplitter::handle {{
    background: {border};
    border-radius: 2px;
    margin: 2px;
}}
QSplitter::handle:hover {{
    background: {accent};
}}
QScrollBar:vertical {{
    background: transparent;
    width: 9px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {scroll_handle};
    border-radius: 4px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{
    background: {scroll_hover};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 9px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {scroll_handle};
    border-radius: 4px;
    min-width: 28px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {scroll_hover};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}
'''

LIGHT_THEME = _TEMPLATE.format(
    bg='#F5F2EB',
    surface='#FFFFFF',
    elevated='#FDFBF7',
    input_bg='#F8F6F1',
    header_bg='#F3EFE6',
    alt_row='#FAF8F3',
    drop_bg='#FAF8F3',
    hover='#ECF2EE',
    border='#E2DCD0',
    border_strong='#C9C1B2',
    text='#1E2F29',
    heading='#1A2E27',
    nav_text='#43544D',
    muted='#5F716A',
    accent='#2F6F5B',
    accent_hover='#245948',
    accent_text='#255E4C',
    accent_soft='#DFECE6',
    hero_a='#2F6F5B',
    hero_b='#214F40',
    eyebrow='#B7E4D3',
    disabled_bg='#ECEAE4',
    disabled_text='#8C9691',
    scroll_handle='#C9D1CD',
    scroll_hover='#99A8A1',
    arrow=_ARROW,
    check=_CHECK,
)

DARK_THEME = _TEMPLATE.format(
    bg='#0F1916',
    surface='#162520',
    elevated='#1C2F29',
    input_bg='#13201C',
    header_bg='#1B2D27',
    alt_row='#182823',
    drop_bg='#13201C',
    hover='#223931',
    border='#2A443B',
    border_strong='#3C5F53',
    text='#EBF3EF',
    heading='#D9EFE5',
    nav_text='#C2D7CE',
    muted='#93B0A4',
    accent='#3B9275',
    accent_hover='#47A888',
    accent_text='#7BD1B3',
    accent_soft='#244439',
    hero_a='#2A6653',
    hero_b='#1B4739',
    eyebrow='#9DE5C9',
    disabled_bg='#1A2924',
    disabled_text='#6D857B',
    scroll_handle='#3A5A4E',
    scroll_hover='#4E7868',
    arrow=_ARROW,
    check=_CHECK,
)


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
