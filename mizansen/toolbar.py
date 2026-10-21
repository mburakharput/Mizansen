"""Warm, animated toolbar controls using native Qt interactions."""
from pathlib import Path
from PySide6.QtCore import QObject, QEvent, QVariantAnimation, QEasingCurve, Qt
from PySide6.QtGui import QColor


class SoftControl(QObject):
    def __init__(self, widget, primary=False, arrow=''):
        super().__init__(widget)
        self.widget = widget
        self.primary = primary
        self.arrow = arrow
        self.hover = False
        self.pressed = False
        self.color = QColor('#E4EDE7' if primary else '#F6F3EC')
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(170)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self.paint)
        widget.installEventFilter(self)
        widget.setCursor(Qt.CursorShape.PointingHandCursor)
        widget.setFixedHeight(40)
        self.update_color()

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind == QEvent.Type.Enter:
            self.hover = True
        elif kind == QEvent.Type.Leave:
            self.hover = False
            self.pressed = False
        elif kind == QEvent.Type.MouseButtonPress:
            self.pressed = True
        elif kind == QEvent.Type.MouseButtonRelease:
            self.pressed = False
        elif kind not in (QEvent.Type.FocusIn, QEvent.Type.FocusOut, QEvent.Type.EnabledChange):
            return False
        self.update_color()
        return False

    def update_color(self):
        widget = self.widget
        dark = bool(widget.window().property('mizansenDark'))
        if dark:
            target = QColor('#365E4E' if self.hover or self.pressed else '#253D35')
        elif not widget.isEnabled():
            target = QColor('#F2F0EB')
        elif self.pressed:
            target = QColor('#C8DACE' if self.primary else '#E1E9E0')
        elif self.hover or widget.hasFocus():
            target = QColor('#D5E4D9' if self.primary else '#EAF0E7')
        else:
            target = QColor('#E4EDE7' if self.primary else '#F6F3EC')
        self.animation.stop()
        self.animation.setStartValue(self.color)
        self.animation.setEndValue(target)
        self.animation.start()

    def paint(self, color):
        self.color = QColor(color)
        widget = self.widget
        enabled = widget.isEnabled()
        border = '#9EB8A7' if enabled and (self.hover or widget.hasFocus()) else '#E3DFD4'
        ink = '#284E43' if enabled else '#ABAFA7'
        dark = bool(widget.window().property('mizansenDark'))
        if dark:
            border = '#709584' if enabled else '#3B5147'
            ink = '#F1F5EF' if enabled else '#87978E'
        popup = '#253D35' if dark else '#FFFCF7'
        selection = '#365E4E' if dark else '#E0EBE1'
        top = self.color.lighter(102).name()
        bottom = self.color.name()
        common = f'''background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {top},stop:1 {bottom});
            color: {ink}; border: 1px solid {border}; border-radius: 13px;
            font-size: 9pt; padding: 0px 13px; min-height: 0px;'''
        if self.arrow:
            style = f'''QComboBox {{ {common} padding-right: 35px; }}
                QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right;
                    width: 30px; border: none; background: transparent; }}
                QComboBox::down-arrow {{ image: url("{self.arrow}"); width: 12px; height: 8px; }}
                QComboBox QAbstractItemView {{ background: {popup}; color: {ink};
                    border: 1px solid #DCDDD2; padding: 6px; outline: none;
                    selection-background-color: {selection}; selection-color: {ink}; }}'''
        else:
            style = f'QPushButton {{ {common} font-weight: {600 if self.primary else 500}; }}'
        widget.setStyleSheet(style)


def install_toolbar(window):
    arrow = (Path(__file__).parent / 'assets' / 'chevron.svg').as_posix()
    window._soft_controls = []
    for widget, primary, dropdown in [
        (window.source_combo, False, True),
        (window.type_combo, False, True),
        (window.add_button, True, False),
        (window.scan_button, False, False),
        (window.stop_button, False, False),
    ]:
        control = SoftControl(widget, primary, arrow if dropdown else '')
        control.paint(control.color)
        window._soft_controls.append(control)
    window.type_combo.setMinimumWidth(115)
    window.add_button.setMinimumWidth(92)
    window.scan_button.setMinimumWidth(62)
    window.stop_button.setMinimumWidth(72)
