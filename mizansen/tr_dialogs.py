"""Turkish localization helpers for Qt built-in dialogs and standard buttons."""
import sys
from pathlib import Path
from PySide6.QtCore import QTranslator
from PySide6.QtWidgets import QDialogButtonBox, QInputDialog, QMessageBox


def _translation_dirs():
    dirs = []
    try:
        import PySide6
        dirs.append(Path(PySide6.__file__).resolve().parent / 'translations')
    except Exception:
        pass
    try:
        from .paths import RESOURCE_DIR
        dirs.append(Path(RESOURCE_DIR) / 'translations')
        dirs.append(Path(RESOURCE_DIR) / 'PySide6' / 'translations')
    except Exception:
        pass
    if getattr(sys, 'frozen', False):
        exe_dir = Path(sys.executable).resolve().parent
        dirs.append(exe_dir / '_internal' / 'translations')
        dirs.append(exe_dir / '_internal' / 'PySide6' / 'translations')
    return dirs


def install_qt_translator(app):
    """Load Qt's Turkish translation catalogs so built-in dialogs use Turkish buttons."""
    translators = getattr(app, '_mizansen_translators', [])
    for catalog in ('qtbase_tr.qm', 'qt_tr.qm'):
        for base in _translation_dirs():
            candidate = base / catalog
            if candidate.is_file():
                tr = QTranslator(app)
                if tr.load(str(candidate)):
                    app.installTranslator(tr)
                    translators.append(tr)
                    break
    app._mizansen_translators = translators
    return len(translators) > 0


def get_item(parent, title, label, items, current=0, editable=False,
             ok_text='Tamam', cancel_text='İptal'):
    dialog = QInputDialog(parent)
    dialog.setWindowTitle(title)
    dialog.setLabelText(label)
    dialog.setComboBoxItems(list(items))
    dialog.setComboBoxEditable(editable)
    if items:
        safe_idx = max(0, min(current, len(items) - 1))
        dialog.setTextValue(str(items[safe_idx]))
    dialog.setOkButtonText(ok_text)
    dialog.setCancelButtonText(cancel_text)
    ok = dialog.exec() == QInputDialog.DialogCode.Accepted
    return dialog.textValue(), ok


def get_text(parent, title, label, text='', ok_text='Tamam', cancel_text='İptal'):
    dialog = QInputDialog(parent)
    dialog.setWindowTitle(title)
    dialog.setLabelText(label)
    dialog.setTextValue(str(text or ''))
    dialog.setOkButtonText(ok_text)
    dialog.setCancelButtonText(cancel_text)
    ok = dialog.exec() == QInputDialog.DialogCode.Accepted
    return dialog.textValue(), ok


def ask_yes_no(parent, title, text, yes_text='Evet', no_text='Hayır', default_no=True):
    box = QMessageBox(
        QMessageBox.Icon.Question,
        title,
        text,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        parent,
    )
    box.setDefaultButton(
        QMessageBox.StandardButton.No if default_no else QMessageBox.StandardButton.Yes
    )
    yes_btn = box.button(QMessageBox.StandardButton.Yes)
    no_btn = box.button(QMessageBox.StandardButton.No)
    if yes_btn is not None:
        yes_btn.setText(yes_text)
    if no_btn is not None:
        no_btn.setText(no_text)
    return box.exec() == QMessageBox.StandardButton.Yes


def localize_button_box(box, ok_text='Tamam', cancel_text='İptal'):
    mapping = {
        QDialogButtonBox.StandardButton.Ok: ok_text,
        QDialogButtonBox.StandardButton.Cancel: cancel_text,
        QDialogButtonBox.StandardButton.Yes: 'Evet',
        QDialogButtonBox.StandardButton.No: 'Hayır',
        QDialogButtonBox.StandardButton.Close: 'Kapat',
        QDialogButtonBox.StandardButton.Save: 'Kaydet',
        QDialogButtonBox.StandardButton.Apply: 'Uygula',
        QDialogButtonBox.StandardButton.Reset: 'Sıfırla',
    }
    for std_btn, label in mapping.items():
        btn = box.button(std_btn)
        if btn is not None:
            btn.setText(label)
    return box
