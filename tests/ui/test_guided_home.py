"""Regression tests for guided navigation without reading user archives."""
import unittest
from collections import deque
from unittest.mock import Mock
from mizansen.guided_home import open_step, select_source, refresh_source_choices, start_guided_analysis, stop_guided_analysis, update_guided_progress


class GuidedHomeTests(unittest.TestCase):
    def test_source_step_opens_processing_folder_without_analysis(self):
        from unittest.mock import patch
        page = Mock()
        page.busy.return_value = False
        page.choose_processing_folder.return_value = 1
        window = Mock(content_page=page, guided_source_combo=None,
                      work_archives=[], thread=None, sorting_page=None,
                      workflow_controls=None, guided_progress_label=None)
        with patch('mizansen.guided_home.source_can_change', return_value=True):
            open_step(window, 'source')
        page.choose_processing_folder.assert_called_once_with()
        page.analyze_scope.assert_not_called()
        window.navigate.assert_not_called()

    def test_source_step_does_not_open_picker_when_busy(self):
        from unittest.mock import patch
        page = Mock()
        window = Mock(content_page=page)
        with patch('mizansen.guided_home.source_can_change', return_value=False), \
             patch('PySide6.QtWidgets.QMessageBox.information') as notice:
            open_step(window, 'source')
        page.choose_processing_folder.assert_not_called()
        notice.assert_called_once()

    def test_review_opens_existing_groups_via_sidebar_without_approval(self):
        from unittest.mock import patch
        page = Mock()
        window = Mock(content_page=page, nav_buttons={'Icerik': Mock()})
        with patch('mizansen.content_page.ensure_content_page', return_value=page):
            self.assertTrue(open_step(window, 'review'))
        window.nav_buttons['Icerik'].click.assert_called_once()
        page.reload.assert_called_once()
        page.groups.setFocus.assert_called_once()
        page.approve.assert_not_called()
        page.trash.assert_not_called()
        window.navigate.assert_not_called()

    def test_review_without_sidebar_uses_stacked_page_without_approval(self):
        from unittest.mock import patch
        page = Mock()
        window = Mock(content_page=page, nav_buttons={}, content_page_index=3)
        with patch('mizansen.content_page.ensure_content_page', return_value=page):
            self.assertTrue(open_step(window, 'review'))
        window.pages.setCurrentIndex.assert_called_once_with(3)
        window.set_active_nav.assert_called_once_with('Icerik')
        page.reload.assert_called_once()
        page.approve.assert_not_called()

    def test_analysis_step_starts_existing_job_without_extra_navigation(self):
        from unittest.mock import patch
        window = Mock()
        with patch('mizansen.guided_home.start_guided_analysis', return_value=True) as start:
            self.assertTrue(open_step(window, 'analysis'))
        start.assert_called_once_with(window)
        window.navigate.assert_not_called()

    def test_home_source_choices_follow_content_scope(self):
        from unittest.mock import call
        combo = Mock()
        combo.findData.return_value = 1
        page = Mock()
        page.scope.currentData.return_value = "archive-b"
        window = Mock(content_page=page, guided_source_combo=combo,
                      work_archives=[("archive-a", "A", "local", "a"),
                                     ("archive-b", "B", "local", "b")])
        refresh_source_choices(window)
        combo.findData.assert_called_once_with("archive-b")
        combo.setCurrentIndex.assert_called_once_with(1)
        combo.blockSignals.assert_has_calls([call(True), call(False)])

    def test_source_selection_updates_only_existing_scope(self):
        scope = Mock()
        scope.findData.return_value = 2
        page = Mock(scope=scope)
        page.busy.return_value = False
        window = Mock(content_page=page, thread=None, sorting_page=None, workflow_controls=None)
        self.assertTrue(select_source(window, 4))
        scope.setCurrentIndex.assert_called_once_with(2)
        page.analyze_scope.assert_not_called()

    def test_busy_source_selection_is_rejected(self):
        page = Mock()
        page.busy.return_value = True
        window = Mock(content_page=page, work_archives=[], guided_source_combo=None)
        self.assertFalse(select_source(window, 4))
        page.scope.setCurrentIndex.assert_not_called()

    def test_missing_source_does_not_change_selection(self):
        page = Mock()
        page.busy.return_value = False
        page.scope.findData.return_value = -1
        self.assertFalse(select_source(Mock(content_page=page, thread=None, sorting_page=None, workflow_controls=None, work_archives=[], guided_source_combo=None), 99))
        page.scope.setCurrentIndex.assert_not_called()

    def test_explicit_analysis_starts_existing_job(self):
        page = Mock()
        page.busy.return_value = False
        controls = Mock()
        controls.busy.return_value = False
        controls.worker = None
        window = Mock(content_page=page, workflow_controls=controls, thread=None, sorting_page=None,
                      work_archives=[(1, "Örnek", "local", "sentetik")])
        self.assertTrue(start_guided_analysis(window))
        window.navigate.assert_not_called()
        page.analyze_scope.assert_called_once()

    def test_one_source_is_selected_before_starting_analysis(self):
        scope = Mock()
        scope.currentData.return_value = None
        scope.findData.return_value = 1
        page = Mock(scope=scope)
        page.busy.return_value = False
        window = Mock(content_page=page, thread=None, sorting_page=None,
                      workflow_controls=None,
                      work_archives=[(21, "Deneme", "local", "test")])
        self.assertTrue(start_guided_analysis(window))
        scope.findData.assert_called_once_with(21)
        scope.setCurrentIndex.assert_called_once_with(1)
        page.analyze_scope.assert_called_once()

    def test_multiple_sources_require_explicit_selection(self):
        scope = Mock()
        scope.currentData.return_value = None
        page = Mock(scope=scope)
        page.busy.return_value = False
        window = Mock(content_page=page, thread=None, sorting_page=None,
                      workflow_controls=None,
                      work_archives=[(21, "A", "local", "a"),
                                     (22, "B", "local", "b")])
        self.assertFalse(start_guided_analysis(window))
        page.analyze_scope.assert_not_called()
        window.guided_progress_label.setText.assert_called_once()

    def test_busy_analysis_does_not_start(self):
        page = Mock()
        page.busy.return_value = True
        window = Mock(content_page=page)
        self.assertFalse(start_guided_analysis(window))
        page.analyze_scope.assert_not_called()

    def test_progress_mirrors_worker_without_guessing_percentage(self):
        page = Mock()
        page.busy.return_value = True
        page.status.text.return_value = "Çekim serisi karşılaştırılıyor"
        page.job_kind = "analysis"
        window = Mock(content_page=page)
        update_guided_progress(window)
        window.guided_progress_label.setText.assert_called_once_with(
            "Analiz çalışıyor: Çekim serisi karşılaştırılıyor")
        window.guided_analysis_button.setEnabled.assert_called_once_with(False)
        window.guided_stop_button.setEnabled.assert_called_once_with(True)

    def test_progress_ignores_uninitialized_mock_history(self):
        page = Mock()
        page.busy.return_value = True
        page.status.text.return_value = "Analiz sürüyor"
        page.job_kind = "analysis"
        window = Mock(content_page=page)
        update_guided_progress(window)
        window.guided_progress_label.setText.assert_called_once_with(
            "Analiz çalışıyor: Analiz sürüyor")

    def test_stop_uses_existing_cancel_path(self):
        page = Mock()
        page.busy.return_value = True
        page.job_kind = "analysis"
        self.assertTrue(stop_guided_analysis(Mock(content_page=page)))
        page.stop_job.assert_called_once()

    def test_other_archive_job_is_not_stopped_from_home(self):
        page = Mock()
        page.busy.return_value = True
        page.job_kind = "trash"
        page.status.text.return_value = "Çöp işlemi devam ediyor"
        window = Mock(content_page=page)
        self.assertFalse(stop_guided_analysis(window))
        page.stop_job.assert_not_called()
        update_guided_progress(window)
        window.guided_stop_button.setEnabled.assert_called_once_with(False)

    def test_idle_stop_is_noop(self):
        page = Mock()
        page.busy.return_value = False
        self.assertFalse(stop_guided_analysis(Mock(content_page=page)))
        page.stop_job.assert_not_called()

    def test_status_history_is_bounded_and_deduplicated(self):
        page = Mock()
        # Only active work enters the history; idle status is not an event.
        page.busy.return_value = False
        page.status.text.return_value = "Tamamlandı"
        window = Mock(content_page=page)
        window.guided_history = deque(maxlen=6)
        update_guided_progress(window)
        self.assertEqual(len(window.guided_history), 0)
        page.busy.return_value = True
        page.job_kind = 'analysis'
        page.status.text.return_value = 'Başladı'
        update_guided_progress(window)
        update_guided_progress(window)
        self.assertEqual(len(window.guided_history), 1)
        for i in range(10):
            page.status.text.return_value = f"Aşama {i}"
            update_guided_progress(window)
        self.assertEqual(len(window.guided_history), 6)
        self.assertTrue(window.guided_history[-1].endswith("Aşama 9"))

    def test_missing_page_is_safe(self):
        window = Mock(content_page=None)
        self.assertFalse(open_step(window, "analysis"))
        window.navigate.assert_not_called()


if __name__ == "__main__":
    unittest.main()
