"""Non-destructive, three-step entry point for existing Mizansen workflows."""
from collections import deque
from .guided_state import analysis_can_start, source_can_change, can_stop_guided_analysis, guided_progress_state
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox


def select_source(window, source_id):
    """Select a processing source in the existing smart-group workflow."""
    page = getattr(window, "content_page", None)
    if not source_can_change(window):
        refresh_source_choices(window)
        return False
    index = page.scope.findData(source_id)
    if index < 0:
        refresh_source_choices(window)
        return False
    page.scope.setCurrentIndex(index)
    return True


def refresh_source_choices(window):
    """Populate from processing inputs, not from the permanent library."""
    combo = getattr(window, "guided_source_combo", None)
    if combo is None:
        return
    page = getattr(window, "content_page", None)
    if page is None:
        return
    # The content page owns the authoritative scope; the home selector mirrors it.
    selected = page.scope.currentData()
    combo.blockSignals(True)
    combo.clear()
    combo.addItem("Tüm işlem kaynakları", None)
    for source_id, name, kind, location in getattr(window, "work_archives", []):
        combo.addItem(name, source_id)
    index = combo.findData(selected)
    combo.setCurrentIndex(index if index >= 0 else 0)
    combo.blockSignals(False)


def open_step(window, step):
    """Navigate only; never start analysis or modify photos without an action."""
    if step == "source":
        from PySide6.QtWidgets import QMessageBox
        page = getattr(window, "content_page", None)
        if page is None:
            from .content_page import ensure_content_page
            page = ensure_content_page(window)
        if page is None:
            QMessageBox.warning(window, "Kaynak seçimi", "Kaynak seçme ekranı oluşturulamadı.")
            return
        if not source_can_change(window):
            QMessageBox.information(window, "İşlem sürüyor",
                "Kaynak seçimi için devam eden arşiv işlemini tamamlayın.")
            return
        try:
            result = page.choose_processing_folder()
        except Exception as error:
            QMessageBox.warning(window, "Kaynak seçilemedi",
                f"Klasör seçimi açılamadı: {error}")
            return
        if result is not None:
            refresh_source_choices(window)
            update_guided_progress(window)
        return
    if step == "analysis":
        return start_guided_analysis(window)
    if step == "review":
        return open_guided_review(window)
    return False


def open_guided_review(window):
    """Open the existing group review UI without performing any approval.

    The processing page is installed using a sidebar callback, rather than
    ``navigate('Icerik')``: the latter is not handled by the older navigation
    implementation and can leave users on the home page.
    """
    from .content_page import ensure_content_page
    page = ensure_content_page(window)
    if page is None:
        return False
    navigation = getattr(window, "nav_buttons", None)
    button = navigation.get("Icerik") if isinstance(navigation, dict) else None
    if button is not None:
        button.click()
    else:
        pages = getattr(window, "pages", None)
        index = getattr(window, "content_page_index", None)
        if pages is not None and isinstance(index, int):
            pages.setCurrentIndex(index)
        set_active = getattr(window, "set_active_nav", None)
        if callable(set_active):
            set_active("Icerik")
    # Refresh after analysis to display newly classified items and suggestions.
    page.reload()
    control = getattr(page, "groups", None)
    if control is not None:
        control.setFocus(Qt.FocusReason.OtherFocusReason)
    return True


def start_guided_analysis(window):
    """Explicit user action: reuse the existing cancellable analysis job."""
    page = getattr(window, "content_page", None)
    if not analysis_can_start(window):
        return False
    # A source must be selected explicitly when multiple processing folders exist.
    # Otherwise the implicit 'all sources' scope can silently skip scanning newly
    # registered folders, giving the impression that analysis did nothing.
    sources = getattr(window, "work_archives", None)
    scope = getattr(page, "scope", None)
    if isinstance(sources, (list, tuple)) and sources and scope is not None:
        selected = scope.currentData()
        if selected is None:
            if len(sources) == 1:
                index = scope.findData(sources[0][0])
                if index >= 0:
                    scope.setCurrentIndex(index)
            else:
                status = getattr(window, "guided_progress_label", None)
                if status is not None:
                    status.setText("Kaynak seçin: Analiz için bir işlem klasörü belirleyin.")
                return False
    page.analyze_scope()
    return True


def update_guided_progress(window):
    """Mirror current analysis status; never invent a percentage."""
    page = getattr(window, "content_page", None)
    display = getattr(window, "guided_progress_label", None)
    if page is None or display is None:
        return
    text = page.status.text()
    if not isinstance(text, str):
        text = ""
    label, message = guided_progress_state(window, text)
    display.setText(label + ": " + message)
    history = getattr(window, "guided_history", None)
    if isinstance(history, deque) and text and page.busy():
        entry = label + " · " + text
        if not history or history[-1] != entry:
            history.append(entry)
            output = getattr(window, "guided_history_label", None)
            if output is not None:
                output.setText(chr(10).join(reversed(history)))
                output.setVisible(len(history) > 1)
    action = getattr(window, "guided_analysis_button", None)
    if action is not None:
        action.setEnabled(analysis_can_start(window))
    source_combo = getattr(window, "guided_source_combo", None)
    if source_combo is not None:
        source_combo.setEnabled(source_can_change(window))
    stop = getattr(window, "guided_stop_button", None)
    if stop is not None:
        stop.setEnabled(can_stop_guided_analysis(window))


def stop_guided_analysis(window):
    """Use the existing cancellation mechanism only for active analysis."""
    page = getattr(window, "content_page", None)
    if not can_stop_guided_analysis(window):
        return False
    page.stop_job()
    return True


def build_guided_entry(window):
    """Add a guided start to the existing overview without replacing its tools."""
    dashboard = getattr(window, "dashboard", None)
    if dashboard is None or getattr(window, "guided_entry", None) is not None:
        return
    canvas = dashboard.widget()
    if canvas is None:
        return
    layout = canvas.layout()
    if layout is None:
        return

    panel = QFrame(canvas)
    panel.setObjectName("GuidedWorkflow")
    outer = QVBoxLayout(panel)
    outer.setContentsMargins(14, 10, 14, 10)
    outer.setSpacing(6)
    heading = QLabel("Arşivini üç adımda düzenle")
    heading.setObjectName("GuidedWorkflowHeading")
    outer.addWidget(heading)
    description = QLabel(
        "Fotoğraflar yerinde kalır. Analiz önerileri onaylanmadan "
        "dosyalar taşınmaz veya silinmez."
    )
    description.setObjectName("GuidedWorkflowDescription")
    description.setWordWrap(True)
    outer.addWidget(description)
    source_row = QHBoxLayout()
    source_label = QLabel("İşlem kaynağı:")
    source_label.setObjectName("GuidedWorkflowMeta")
    source_row.addWidget(source_label)
    combo = QComboBox(panel)
    combo.setObjectName("GuidedSourceSelector")
    combo.setAccessibleName("İşlem kaynağı seç")
    combo.setToolTip("Önceden eklenen işlem kaynağını seçer; tarama başlatmaz.")
    combo.currentIndexChanged.connect(lambda _: select_source(window, combo.currentData()))
    source_row.addWidget(combo, 1)
    outer.addLayout(source_row)
    window.guided_source_combo = combo
    refresh_source_choices(window)
    # Keep the home selector current when users change the scope on the content page.
    content_page = getattr(window, "content_page", None)
    if content_page is not None:
        content_page.scope.currentIndexChanged.connect(
            lambda _: refresh_source_choices(window))

    steps = QHBoxLayout()
    steps.setSpacing(8)
    for step, text, explanation in (
        ("source", "📁  1 · Kaynak seç", "Fotoğraf klasörünü kaydet; analiz yalnızca ikinci adımda başlar."),
        ("analysis", "🔎  2 · Analiz et", "İçerik ve yüz eşleştirme önerilerini oluştur."),
        ("review", "✅  3 · İncele ve uygula", "Önerileri kontrol et; taşıma ve silmeyi ayrıca onayla."),
    ):
        column = QVBoxLayout()
        button = QPushButton(text)
        button.setObjectName("GuidedStep")
        button.setAccessibleName(text)
        button.setToolTip(explanation)
        button.clicked.connect(lambda checked=False, selected=step: open_step(window, selected))
        if step == "analysis":
            window.guided_analysis_button = button
        column.addWidget(button)
        detail = QLabel(explanation)
        detail.setObjectName("GuidedWorkflowMeta")
        detail.setWordWrap(True)
        detail.setAlignment(Qt.AlignmentFlag.AlignTop)
        column.addWidget(detail)
        steps.addLayout(column, 1)
    outer.addLayout(steps)
    action_row = QHBoxLayout()
    status = QLabel("Henüz analiz başlatılmadı.")
    status.setObjectName("GuidedWorkflowStatus")
    status.setWordWrap(True)
    action_row.addWidget(status, 1)
    outer.addLayout(action_row)
    window.guided_progress_label = status
    window.guided_history = deque(maxlen=6)
    history_label = QLabel("")
    history_label.setObjectName("GuidedHistory")
    history_label.setWordWrap(True)
    history_label.setTextFormat(Qt.TextFormat.PlainText)
    history_label.setVisible(False)
    outer.addWidget(history_label)
    window.guided_history_label = history_label
    stop = QPushButton("Analizi durdur")
    stop.setObjectName("GuidedStopAction")
    stop.setToolTip("Var olan güvenli iptal mekanizmasını kullanır; bitmiş analizler korunur.")
    stop.clicked.connect(lambda checked=False: stop_guided_analysis(window))
    stop.setEnabled(False)
    action_row.addWidget(stop)
    window.guided_stop_button = stop
    timer = QTimer(panel)
    timer.setInterval(750)
    timer.timeout.connect(lambda: update_guided_progress(window))
    timer.start()
    window.guided_progress_timer = timer
    update_guided_progress(window)

    # Existing hero remains first; guided entry precedes the statistical cards.
    layout.insertWidget(2, panel)
    window.guided_entry = panel
