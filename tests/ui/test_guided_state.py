"""Pure tests of cross-worker safety, with synthetic objects only."""
import unittest
from types import SimpleNamespace
from mizansen.guided_state import analysis_can_start, source_can_change, can_stop_guided_analysis, guided_progress_state


class Worker:
    def __init__(self, busy=False):
        self._busy = busy

    def busy(self):
        return self._busy


class AnalysisEligibilityTests(unittest.TestCase):
    def window(self, **kwargs):
        result = dict(content_page=Worker(), thread=None, sorting_page=None,
                      workflow_controls=None)
        result.update(kwargs)
        return SimpleNamespace(**result)

    def test_progress_label_distinguishes_analysis_from_trash(self):
        page=Worker(True)
        page.job_kind='analysis'
        self.assertEqual(guided_progress_state(self.window(content_page=page), 'İlerliyor'),
                         ('Analiz çalışıyor', 'İlerliyor'))
        page.job_kind='trash'
        self.assertEqual(guided_progress_state(self.window(content_page=page), 'İlerliyor'),
                         ('Arşiv işlemi çalışıyor', 'İlerliyor'))

    def test_progress_label_detects_external_worker(self):
        self.assertEqual(guided_progress_state(self.window(thread=object()), 'Hazır'),
                         ('Başka bir arşiv işlemi çalışıyor', 'Hazır'))

    def test_idle_system_allows_analysis(self):
        self.assertTrue(analysis_can_start(self.window()))

    def test_empty_processing_sources_block_analysis(self):
        self.assertFalse(analysis_can_start(self.window(work_archives=[])))

    def test_empty_sources_still_allow_source_setup(self):
        self.assertTrue(source_can_change(self.window(work_archives=[])))

    def test_available_source_allows_analysis(self):
        self.assertTrue(analysis_can_start(self.window(
            work_archives=[('a', 'Deneme', 'local', 'synthetic')])))

    def test_active_content_analysis_blocks_start(self):
        self.assertFalse(analysis_can_start(self.window(content_page=Worker(True))))

    def test_active_scanner_blocks_start(self):
        self.assertFalse(analysis_can_start(self.window(thread=object())))

    def test_active_sorter_blocks_start(self):
        self.assertFalse(analysis_can_start(self.window(
            sorting_page=SimpleNamespace(worker=object()))))

    def test_active_workflow_refresh_blocks_start(self):
        controls = Worker()
        controls.worker = object()
        self.assertFalse(analysis_can_start(self.window(workflow_controls=controls)))

    def test_workflow_busy_blocks_start(self):
        controls = Worker(True)
        controls.worker = None
        self.assertFalse(analysis_can_start(self.window(workflow_controls=controls)))

    def test_source_change_blocked_during_scanning(self):
        self.assertFalse(source_can_change(self.window(thread=object())))

    def test_source_change_blocked_during_sorting(self):
        self.assertFalse(source_can_change(self.window(
            sorting_page=SimpleNamespace(worker=object()))))

    def test_stop_is_enabled_for_active_analysis_only(self):
        page=Worker(True)
        page.job_kind='analysis'
        self.assertTrue(can_stop_guided_analysis(self.window(content_page=page)))
        page.job_kind='trash'
        self.assertFalse(can_stop_guided_analysis(self.window(content_page=page)))
        page.job_kind='restore'
        self.assertFalse(can_stop_guided_analysis(self.window(content_page=page)))
        page.job_kind=None
        self.assertFalse(can_stop_guided_analysis(self.window(content_page=page)))

    def test_stop_is_disabled_when_idle(self):
        page=Worker(False)
        page.job_kind='analysis'
        self.assertFalse(can_stop_guided_analysis(self.window(content_page=page)))

    def test_idle_source_change_allowed(self):
        self.assertTrue(source_can_change(self.window()))

    def test_missing_page_blocks_start(self):
        self.assertFalse(analysis_can_start(self.window(content_page=None)))


if __name__ == '__main__':
    unittest.main()
