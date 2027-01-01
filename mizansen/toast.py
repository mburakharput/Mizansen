"""Modern bottom-right color-coded toast notification manager for Mizansen."""
from PySide6.QtCore import QEvent, QObject, QPoint, QTimer, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

_STYLES = {
    'info': {
        'icon': 'ℹ️',
        'accent': '#2563EB',
        'light_bg': '#EFF6FF',
        'light_border': '#BFDBFE',
        'light_fg': '#1E3A5F',
        'dark_bg': '#17283A',
        'dark_border': '#2563EB',
        'dark_fg': '#DBEAFE',
    },
    'success': {
        'icon': '✅',
        'accent': '#10B981',
        'light_bg': '#ECFDF5',
        'light_border': '#A7F3D0',
        'light_fg': '#064E3B',
        'dark_bg': '#132A23',
        'dark_border': '#10B981',
        'dark_fg': '#D1FAE5',
    },
    'warning': {
        'icon': '⚠️',
        'accent': '#D97706',
        'light_bg': '#FFFBEB',
        'light_border': '#FDE68A',
        'light_fg': '#78350F',
        'dark_bg': '#2E2212',
        'dark_border': '#D97706',
        'dark_fg': '#FEF3C7',
    },
    'error': {
        'icon': '❌',
        'accent': '#DC2626',
        'light_bg': '#FEF2F2',
        'light_border': '#FECACA',
        'light_fg': '#7F1D1D',
        'dark_bg': '#321818',
        'dark_border': '#DC2626',
        'dark_fg': '#FEE2E2',
    },
}


class _ToastCard(QFrame):
    def __init__(self, parent, message, kind='info', title='', dark=False, duration_ms=4200, on_close=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._on_close = on_close
        cfg = _STYLES.get(kind, _STYLES['info'])
        bg = cfg['dark_bg'] if dark else cfg['light_bg']
        border = cfg['dark_border'] if dark else cfg['light_border']
        fg = cfg['dark_fg'] if dark else cfg['light_fg']
        accent = cfg['accent']

        self.setObjectName('MizansenToast')
        self.setStyleSheet(
            f'QFrame#MizansenToast {{ background: {bg}; border: 1px solid {border}; '
            f'border-left: 5px solid {accent}; border-radius: 10px; }}'
        )
        self.setFixedWidth(370)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 10, 10)
        lay.setSpacing(10)

        icon_lbl = QLabel(cfg['icon'])
        icon_lbl.setStyleSheet('font-size: 14pt; background: transparent; border: none;')
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(icon_lbl)

        text_lay = QVBoxLayout()
        text_lay.setSpacing(2)
        if title:
            title_lbl = QLabel(str(title))
            title_lbl.setStyleSheet(f'color: {fg}; font-weight: 700; font-size: 9.5pt; background: transparent; border: none;')
            title_lbl.setWordWrap(True)
            text_lay.addWidget(title_lbl)
        msg_lbl = QLabel(str(message))
        msg_lbl.setStyleSheet(f'color: {fg}; font-size: 9pt; background: transparent; border: none;')
        msg_lbl.setWordWrap(True)
        text_lay.addWidget(msg_lbl)
        lay.addLayout(text_lay, 1)

        close_btn = QPushButton('✕')
        close_btn.setFixedSize(24, 24)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(
            f'QPushButton {{ background: transparent; border: none; color: {fg}; '
            f'font-weight: 700; padding: 0px; border-radius: 6px; }}'
            f'QPushButton:hover {{ background: rgba(128,128,128,0.22); }}'
        )
        close_btn.clicked.connect(self.dismiss)
        lay.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignTop)

        self.adjustSize()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        self._timer.start(duration_ms)

    def dismiss(self):
        self._timer.stop()
        if self._on_close:
            cb = self._on_close
            self._on_close = None
            cb(self)
        self.deleteLater()


class ToastManager(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self._cards = []
        window.installEventFilter(self)

    def eventFilter(self, watched, event):
        if watched is self.window and event.type() in (QEvent.Type.Resize, QEvent.Type.Move, QEvent.Type.Show):
            self._reposition()
        return False

    def show(self, message, kind='info', title='', duration_ms=None):
        if not message:
            return
        if QObject.thread(self.window) is not None and QObject.thread(self) is not None:
            from PySide6.QtCore import QThread
            if QThread.currentThread() != QObject.thread(self.window):
                QTimer.singleShot(0, self.window, lambda: self.show(message, kind=kind, title=title, duration_ms=duration_ms))
                return
        if duration_ms is None:
            duration_ms = 6000 if kind == 'error' else 4200
        dark = bool(self.window.property('mizansenDark'))
        card = _ToastCard(
            self.window,
            message=message,
            kind=kind,
            title=title,
            dark=dark,
            duration_ms=duration_ms,
            on_close=self._remove,
        )
        self._cards.append(card)
        while len(self._cards) > 4:
            oldest = self._cards.pop(0)
            oldest.dismiss()
        card.show()
        card.raise_()
        self._reposition()

    def _remove(self, card):
        if card in self._cards:
            self._cards.remove(card)
        self._reposition()

    def _reposition(self):
        margin_x = 18
        status_h = 0
        if hasattr(self.window, 'statusBar') and self.window.statusBar() is not None:
            if self.window.statusBar().isVisible():
                status_h = self.window.statusBar().height()
        base_bottom = self.window.mapToGlobal(QPoint(self.window.width(), self.window.height() - status_h))
        y = base_bottom.y() - 14
        for card in reversed(self._cards):
            if card.layout() is not None:
                card.layout().activate()
            h = max(56, card.heightForWidth(card.width()) if card.hasHeightForWidth() else 0, card.sizeHint().height())
            card.resize(card.width(), h)
            x = base_bottom.x() - card.width() - margin_x
            y -= h
            card.move(max(12, x), max(12, y))
            card.raise_()
            y -= 8


def show_toast(window, message, kind='info', title='', duration_ms=None):
    manager = getattr(window, '_toast_manager', None)
    if manager is not None:
        manager.show(message, kind=kind, title=title, duration_ms=duration_ms)


def install_toast_notifications(window):
    """Install bottom-right color-coded toasts and route non-blocking QMessageBox calls to them."""
    manager = ToastManager(window)
    window._toast_manager = manager

    def _wrap(kind, original):
        def _handler(parent, title, text, *args, **kwargs):
            # Only intercept standard single-OK notifications; keep multi-button dialogs modal.
            if args or kwargs:
                return original(parent, title, text, *args, **kwargs)
            manager.show(text, kind=kind, title=title)
            return QMessageBox.StandardButton.Ok
        return _handler

    if not getattr(QMessageBox, '_mizansen_toast_patched', False):
        QMessageBox._orig_information = QMessageBox.information
        QMessageBox._orig_warning = QMessageBox.warning
        QMessageBox._orig_critical = QMessageBox.critical
        QMessageBox.information = staticmethod(_wrap('info', QMessageBox._orig_information))
        QMessageBox.warning = staticmethod(_wrap('warning', QMessageBox._orig_warning))
        QMessageBox.critical = staticmethod(_wrap('error', QMessageBox._orig_critical))
        QMessageBox._mizansen_toast_patched = True
    return manager
