import os
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QStyle, QPushButton, QLabel
from PySide6.QtGui import QFontDatabase
from .window import ZamoraWindow
from .dashboard import THEME

def main():
    os.chdir(Path(__file__).resolve().parent.parent)
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    for font in ('segoeui.ttf', 'segoeuib.ttf', 'georgia.ttf'):
        QFontDatabase.addApplicationFont(str(Path(os.environ.get('WINDIR','C:/Windows')) / 'Fonts' / font))
    window = ZamoraWindow()
    window.setStyleSheet(window.styleSheet() + THEME)
    window.setWindowTitle('Zamora | Anılar düzen içinde')
    window.resize(1440, 860)
    window.more_button.setText('Daha fazla göster · 24 medya')
    window.statusBar().addWidget(window.info, 1)
    window.info.show()
    for key, text, icon in [
        ('Genel Bakis','Genel Bakış', QStyle.StandardPixmap.SP_ComputerIcon),
        ('Fotograflar','Tüm Fotoğraflar', QStyle.StandardPixmap.SP_FileDialogContentsView),
        ('Videolar','Videolar', QStyle.StandardPixmap.SP_MediaPlay),
        ('Yillar','Yıl Albümleri', QStyle.StandardPixmap.SP_DirIcon),
        ('Etkinlikler','Etkinlikler', QStyle.StandardPixmap.SP_DirOpenIcon),
        ('Tarih','Tarih İnceleme', QStyle.StandardPixmap.SP_FileDialogDetailedView)]:
        button = window.nav_buttons[key]
        button.setText(text)
        button.setIcon(app.style().standardIcon(icon))
    for button in window.findChildren(QPushButton):
        for term, icon in [('Google Drive', QStyle.StandardPixmap.SP_DriveNetIcon), ('Harici Disk', QStyle.StandardPixmap.SP_DriveHDIcon), ('Birleşik Görünüm', QStyle.StandardPixmap.SP_FileDialogListView)]:
            if term in button.text():
                button.setText(term)
                button.setIcon(app.style().standardIcon(icon))
    for label in window.findChildren(QLabel):
        if label.text() == 'KUTUPHANE':
            label.setText('KÜTÜPHANE')
        elif label.text() == 'ARSIVLER':
            label.setText('ARŞİVLER')
    from .toolbar import install_toolbar
    install_toolbar(window)
    from .sorting_page import install_sorting
    install_sorting(window)
    from .content_page import install_content
    install_content(window)
    window.show()
    return app.exec()

if __name__ == '__main__':
    sys.exit(main())
