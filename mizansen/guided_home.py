"""Non-destructive, three-step entry point for existing Mizansen workflows."""
from collections import deque
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox


def select_source(window, source_id):
    """Select a processing source in the existing smart-group workflow."""
    page = getattr(window, "content_page", None)
    if page is None or page.busy():
        return False
    index = page.scope.findData(source_id)
    if index < 0:
        return False
    page.scope.setCurrentIndex(index)
    return True


def refresh_source_choices(window):
    """Populate from processing inputs, not from the permanent library."""
    combo = getattr(window, "guided_source_combo", None)
    if combo is None:
        return
    selected = combo.currentData()
    page = getattr(window, "content_page", None)
    if page is None:
        return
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
        refresh_source_choices(window)
    window.navigate("Icerik")
    page = getattr(window, "content_page", None)
    if page is None:
        return
    target = {
        "source": "add",
        "analysis": "analyze",
        "review": "groups",
    }.get(step)
    control = getattr(page, target, None)
    if control is not None:
        control.setFocus(Qt.FocusReason.OtherFocusReason)


def start_guided_analysis(window):
    """Explicit user action: reuse the existing cancellable analysis job."""
    page = getattr(window, "content_page", None)
    if page is None or page.busy():
        return False
    controls = getattr(window, "workflow_controls", None)
    if controls is not None and controls.busy():
        return False
    window.navigate("Icerik")
    page.analyze_scope()
    return True


def update_guided_progress(window):
    """Mirror current analysis status; never invent a percentage."""
    page = getattr(window, "content_page", None)
    display = getattr(window, "guided_progress_label", None)
    if page is None or display is None:
        return
    active = bool(page.busy())
    text = page.status.text()
    display.setText(("Analiz çalışıyor: " if active else "Son durum: ") + text)
    history = getattr(window, "guided_history", None)
    if isinstance(history, deque) and text:
        entry = ("Çalışıyor · " if active else "Durum · ") + text
        if not history or history[-1] != entry:
            history.append(entry)
            output = getattr(window, "guided_history_label", None)
            if output is not None:
                output.setText(chr(10).join(reversed(history)))
    action = getattr(window, "guided_analysis_button", None)
    if action is not None:
        action.setEnabled(not active)
    stop = getattr(window, "guided_stop_button", None)
    if stop is not None:
        stop.setEnabled(active)


def stop_guided_analysis(window):
    """Use the existing cancellation mechanism only for active analysis."""
    page = getattr(window, "content_page", None)
    if page is None or not page.busy():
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
    panel.setStyleSheet(
        "QFrame#GuidedWorkflow { background: #FFFCF7; border: 1px solid #E7DFD2;"
        " border-radius: 16px; }"
        "QPushButton#GuidedStep { background: #F0E2D3; color: #284E43;"
        " border: none; border-radius: 10px; padding: 13px;"
        " text-align: left; font-weight: 600; }"
        "QPushButton#GuidedStep:hover { background: #E6D4BC; }"
    )
    outer = QVBoxLayout(panel)
    outer.setContentsMargins(18, 15, 18, 15)
    heading = QLabel("Arşivini üç adımda düzenle")
    heading.setStyleSheet("font-size: 15pt; font-weight: 600;")
    outer.addWidget(heading)
    description = QLabel(
        "Fotoğraflar yerinde kalır. Analiz önerileri onaylanmadan "
        "dosyalar taşınmaz veya silinmez."
    )
    description.setWordWrap(True)
    outer.addWidget(description)
    source_row = QHBoxLayout()
    source_row.addWidget(QLabel("İşlem kaynağı:"))
    combo = QComboBox(panel)
    combo.setObjectName("GuidedSourceSelector")
    combo.setAccessibleName("İşlem kaynağı seç")
    combo.setToolTip("Seçimi Akıllı Gruplar ekranıyla eşitler; tarama başlatmaz.")
    combo.currentIndexChanged.connect(lambda _: select_source(window, combo.currentData()))
    source_row.addWidget(combo, 1)
    outer.addLayout(source_row)
    window.guided_source_combo = combo
    refresh_source_choices(window)

    steps = QHBoxLayout()
    steps.setSpacing(10)
    for step, text, explanation in (
        ("source", "1 · Kaynak seç", "İşlenecek klasörü veya mevcut arşivi seç."),
        ("analysis", "2 · Analiz et", "İçerik ve yüz eşleştirme önerilerini oluştur."),
        ("review", "3 · İncele ve uygula", "Önerileri kontrol et; taşıma ve silmeyi ayrıca onayla."),
    ):
        column = QVBoxLayout()
        button = QPushButton(text)
        button.setObjectName("GuidedStep")
        button.setAccessibleName(text)
        button.setToolTip(explanation)
        button.clicked.connect(lambda checked=False, selected=step: open_step(window, selected))
        column.addWidget(button)
        detail = QLabel(explanation)
        detail.setWordWrap(True)
        detail.setAlignment(Qt.AlignmentFlag.AlignTop)
        column.addWidget(detail)
        steps.addLayout(column, 1)
    outer.addLayout(steps)
    action_row = QHBoxLayout()
    action = QPushButton("Seçili kaynağı analiz et")
    action.setObjectName("GuidedStep")
    action.setAccessibleName("Seçili kaynağın akıllı analizini başlat")
    action.setToolTip("Açık isteğinizle mevcut iptal edilebilir analiz işini başlatır.")
    action.clicked.connect(lambda checked=False: start_guided_analysis(window))
    action_row.addWidget(action)
    status = QLabel("Henüz analiz başlatılmadı.")
    status.setWordWrap(True)
    action_row.addWidget(status, 1)
    outer.addLayout(action_row)
    window.guided_analysis_button = action
    window.guided_progress_label = status
    window.guided_history = deque(maxlen=6)
    history_label = QLabel("Bu oturumdaki işlem durumları burada görünecek.")
    history_label.setObjectName("GuidedHistory")
    history_label.setWordWrap(True)
    history_label.setTextFormat(Qt.TextFormat.PlainText)
    outer.addWidget(history_label)
    window.guided_history_label = history_label
    stop = QPushButton("Analizi durdur")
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
