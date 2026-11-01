"""Side-effect-free eligibility checks for the guided analysis controls.

This module deliberately avoids Qt and all access to photo files or databases.
"""


def _workers_idle(window):
    """Check shared workers without relying on processing-source availability."""
    page = getattr(window, 'content_page', None)
    if page is None or page.busy():
        return False
    if getattr(window, 'thread', None) is not None:
        return False
    sorting = getattr(window, 'sorting_page', None)
    if sorting is not None and getattr(sorting, 'worker', None) is not None:
        return False
    controls = getattr(window, 'workflow_controls', None)
    if controls is not None:
        if getattr(controls, 'worker', None) is not None or controls.busy():
            return False
    return True


def analysis_can_start(window):
    """Reject concurrent work and a scan with no processing sources."""
    if not _workers_idle(window):
        return False
    sources = getattr(window, "work_archives", None)
    return not (isinstance(sources, (tuple, list)) and not sources)


def source_can_change(window):
    """Permit source setup even when the processing-source list is empty."""
    return _workers_idle(window)


def can_stop_guided_analysis(window):
    """Home stop controls only content analysis, never trash or restore jobs."""
    page = getattr(window, 'content_page', None)
    return (page is not None and page.busy()
            and getattr(page, 'job_kind', None) == 'analysis')


def guided_progress_state(window, message):
    """Describe the actual work without calling unrelated jobs photo analysis."""
    page = getattr(window, 'content_page', None)
    if page is None:
        return 'Durum', message
    if page.busy():
        kind = getattr(page, 'job_kind', None)
        if kind == 'analysis':
            return 'Analiz çalışıyor', message
        return 'Arşiv işlemi çalışıyor', message
    if not _workers_idle(window):
        return 'Başka bir arşiv işlemi çalışıyor', message
    sources = getattr(window, 'work_archives', None)
    if isinstance(sources, (tuple, list)) and not sources:
        return 'Kaynak bekleniyor', 'Analiz için önce bir klasör veya arşiv ekleyin.'
    return 'Son durum', message
