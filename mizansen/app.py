import os
import sys
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QStyle, QPushButton, QLabel
from PySide6.QtGui import QFontDatabase, QIcon
from .window import MizansenWindow
from .theme import apply_theme, get_current_theme

from .paths import BASE, RESOURCE_DIR

def main():
    os.chdir(BASE)
    from .windows_identity import configure_windows_identity
    configure_windows_identity()
    app = QApplication(sys.argv)
    from .tr_dialogs import install_qt_translator
    install_qt_translator(app)
    app.setStyle('Fusion')
    app.setApplicationName('Mizansen')
    app.setOrganizationName('Mizansen')
    app.setWindowIcon(QIcon(str(RESOURCE_DIR / 'mizansen' / 'assets' / 'mizansen.ico')))
    for font in ('segoeui.ttf', 'segoeuib.ttf', 'georgia.ttf'):
        QFontDatabase.addApplicationFont(str(Path(os.environ.get('WINDIR','C:/Windows')) / 'Fonts' / font))
    window = MizansenWindow()
    window.setWindowIcon(app.windowIcon())
    apply_theme(window)
    window.setWindowTitle('Mizansen | Anılar düzen içinde')
    window.resize(1440, 860)
    window.more_button.setText('Daha fazla göster · 24 medya')
    window.statusBar().addWidget(window.info, 1)

    # Tema Değiştirici Butonu
    theme_btn = QPushButton()
    theme_btn.setObjectName('ThemeToggle')
    theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    window.theme_toggle_btn = theme_btn
    current_mode = get_current_theme()
    theme_btn.setText('☀️ Açık Tema' if current_mode == 'dark' else '🌙 Koyu Tema')
    def on_toggle():
        mode = 'light' if get_current_theme() == 'dark' else 'dark'
        apply_theme(window, mode)
    theme_btn.clicked.connect(on_toggle)
    window.statusBar().addPermanentWidget(theme_btn)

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
                if term == 'Birleşik Görünüm':
                    button.setVisible(False)
    for label in window.findChildren(QLabel):
        if label.text().strip().upper() in ('KUTUPHANE', 'KÜTÜPHANE'):
            label.setText('KÜTÜPHANE')
            label.setObjectName('SidebarSection')
        elif label.text().strip().upper() in ('ARSIVLER', 'ARŞİVLER'):
            label.setText('ARŞİVLER')
            label.setObjectName('SidebarSection')
    from .toolbar import install_toolbar
    install_toolbar(window)
    from .sorting_page import install_sorting
    install_sorting(window)
    from .quick_sort_page import install_quick_sort
    install_quick_sort(window)
    from .content_page import install_content
    install_content(window)
    from .workflow_controls import install_workflow
    install_workflow(window)
    from .guided_home import build_guided_entry
    build_guided_entry(window)
    # Simplify sidebar: keep core pages visible, tuck overlapping power tools under a collapsible toggle.
    advanced_keys = ('Genel Bakis', 'Tarih', 'Icerik', 'Tasnif')
    advanced_buttons = [window.nav_buttons[k] for k in advanced_keys if k in window.nav_buttons]
    if advanced_buttons:
        sidebar = advanced_buttons[0].parentWidget()
        sb_layout = sidebar.layout()
        adv_toggle = QPushButton('▸ Gelişmiş Araçlar')
        adv_toggle.setObjectName('NavButton')
        adv_toggle.setProperty('active', False)
        adv_toggle.setCheckable(True)
        adv_toggle.setChecked(False)
        for b in advanced_buttons:
            b.setVisible(False)
        insert_at = max(0, sb_layout.count() - 1)
        for i in range(sb_layout.count()):
            item = sb_layout.itemAt(i)
            w = item.widget()
            if isinstance(w, QLabel) and w.text().strip().upper() in ('ARŞİVLER', 'ARSIVLER'):
                insert_at = i
                break
        sb_layout.insertWidget(insert_at, adv_toggle)
        def _toggle_advanced(checked):
            adv_toggle.setText('▾ Gelişmiş Araçlar' if checked else '▸ Gelişmiş Araçlar')
            for b in advanced_buttons:
                b.setVisible(checked)
        adv_toggle.toggled.connect(_toggle_advanced)
    # Put Hızlı Tasnif at the very top of the library list and hide irrelevant global scan bar when active.
    if 'HizliTasnif' in window.nav_buttons:
        qbtn = window.nav_buttons['HizliTasnif']
        sb_layout = qbtn.parentWidget().layout()
        sb_layout.removeWidget(qbtn)
        target_idx = 0
        for i in range(sb_layout.count()):
            w = sb_layout.itemAt(i).widget()
            if isinstance(w, QLabel) and w.text().strip().upper() in ('KÜTÜPHANE', 'KUTUPHANE'):
                target_idx = i + 1
                break
        sb_layout.insertWidget(target_idx, qbtn)
    # Merge "Tüm Fotoğraflar" and "Videolar" into a single sidebar item with tabs inside the page.
    if 'Fotograflar' in window.nav_buttons and 'Videolar' in window.nav_buttons:
        from PySide6.QtWidgets import QTabBar, QFrame, QVBoxLayout
        window.nav_buttons['Fotograflar'].setText('Medya Galerisi')
        window.nav_buttons['Videolar'].setVisible(False)
        gallery_widget = window.pages.widget(1)
        if gallery_widget is not None and gallery_widget.layout() is not None:
            orig_g_layout = gallery_widget.layout()
            g_card = QFrame(gallery_widget)
            g_card.setObjectName('TabContentCard')
            g_card_layout = QVBoxLayout(g_card)
            g_card_layout.setContentsMargins(14, 12, 14, 12)
            g_card_layout.setSpacing(8)
            while orig_g_layout.count():
                item = orig_g_layout.takeAt(0)
                if item.widget() is not None:
                    g_card_layout.addWidget(item.widget())
                elif item.layout() is not None:
                    g_card_layout.addLayout(item.layout())
            media_tabs = QTabBar(gallery_widget)
            media_tabs.addTab('📷  Fotoğraflar')
            media_tabs.addTab('🎬  Videolar')
            media_tabs.setExpanding(False)
            media_tabs.setDrawBase(False)
            orig_g_layout.setContentsMargins(0, 0, 0, 0)
            orig_g_layout.setSpacing(6)
            orig_g_layout.addWidget(media_tabs)
            orig_g_layout.addWidget(g_card, 1)
            window._media_tabs = media_tabs
            def _on_media_tab(idx):
                if getattr(window, '_syncing_media_tab', False):
                    return
                window.navigate('Videolar' if idx == 1 else 'Fotograflar')
                orig_set_active('Fotograflar')
            media_tabs.currentChanged.connect(_on_media_tab)
    # Merge "Yıl Albümleri" and "Etkinlikler" into a single sidebar item with tabs inside the page.
    if 'Yillar' in window.nav_buttons and 'Etkinlikler' in window.nav_buttons:
        from PySide6.QtWidgets import QTabBar, QFrame, QVBoxLayout
        window.nav_buttons['Yillar'].setText('Albümler')
        window.nav_buttons['Etkinlikler'].setVisible(False)
        album_widget = window.pages.widget(getattr(window, 'album_page_index', -1))
        if album_widget is not None and album_widget.layout() is not None:
            orig_layout = album_widget.layout()
            card = QFrame(album_widget)
            card.setObjectName('TabContentCard')
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)
            card_layout.setSpacing(10)
            while orig_layout.count():
                item = orig_layout.takeAt(0)
                if item.widget() is not None:
                    card_layout.addWidget(item.widget())
                elif item.layout() is not None:
                    card_layout.addLayout(item.layout())
            album_tabs = QTabBar(album_widget)
            album_tabs.addTab('📅  Yıllar')
            album_tabs.addTab('🗂️  Etkinlikler')
            album_tabs.setExpanding(False)
            album_tabs.setDrawBase(False)
            orig_layout.setContentsMargins(0, 0, 0, 0)
            orig_layout.setSpacing(6)
            orig_layout.addWidget(album_tabs)
            orig_layout.addWidget(card, 1)
            window._album_tabs = album_tabs
            def _on_album_tab(idx):
                if getattr(window, '_syncing_album_tab', False):
                    return
                window.navigate('Etkinlikler' if idx == 1 else 'Yillar')
                orig_set_active('Yillar')
            album_tabs.currentChanged.connect(_on_album_tab)
    orig_set_active = window.set_active_nav
    def _clean_set_active(key):
        if hasattr(window, 'source_combo'):
            window.source_combo.hidePopup()
        if hasattr(window, 'type_combo'):
            window.type_combo.hidePopup()
        if hasattr(window, '_media_tabs') and key in ('Fotograflar', 'Videolar'):
            window._syncing_media_tab = True
            try:
                window._media_tabs.setCurrentIndex(1 if key == 'Videolar' else 0)
            finally:
                window._syncing_media_tab = False
            orig_set_active('Fotograflar')
            return
        if hasattr(window, '_album_tabs') and key in ('Yillar', 'Etkinlikler'):
            window._syncing_album_tab = True
            try:
                window._album_tabs.setCurrentIndex(1 if key == 'Etkinlikler' else 0)
            finally:
                window._syncing_album_tab = False
            orig_set_active('Yillar')
            return
        orig_set_active(key)
    window.set_active_nav = _clean_set_active
    from .update_ui import install_qt
    from .update_config import CONFIG
    from . import release_updater
    window._updater=install_qt(window,CONFIG,release_updater,auto_check=getattr(sys,'frozen',False))
    # Hide the redundant top-left "Güncellemeler" menu bar; the button lives in the bottom-right status bar.
    window.menuBar().setVisible(False)
    from .toast import install_toast_notifications
    install_toast_notifications(window)
    window.show()
    if '--self-test' not in sys.argv:
        window.nav_buttons['HizliTasnif'].click()
        if '--quick-sort' in sys.argv:
            qs_idx = sys.argv.index('--quick-sort')
            if qs_idx + 1 < len(sys.argv):
                target_folder = sys.argv[qs_idx + 1]
                if Path(target_folder).exists():
                    window.quick_sort_page.handle_inputs([target_folder])
    if '--self-test' in sys.argv:
        import json
        from PySide6.QtCore import QTimer
        def finish_self_test():
            report = dict(name=app.applicationName(), frozen=bool(getattr(sys,'frozen',False)),
                          data=str(BASE), resources=str(RESOURCE_DIR),
                          icon=not app.windowIcon().isNull(),
                          image_model=(RESOURCE_DIR/'models/clip-fast/vision_model_quantized.onnx').is_file(),
                          face_model=(RESOURCE_DIR/'models/faces/face_recognition_sface_2021dec.onnx').is_file(),
                          exiftool=(RESOURCE_DIR/'tools/exiftool.exe').is_file(),
                          old_sources_hidden=all(a[2]!='local' for a in window.archives))
            path=os.environ.get('MIZANSEN_SELF_TEST_REPORT')
            if path: Path(path).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            window.close()
        QTimer.singleShot(1500,finish_self_test)
    return app.exec()

if __name__ == '__main__':
    sys.exit(main())
