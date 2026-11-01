"""Regression tests for guided navigation without reading user archives."""
import unittest
from collections import deque
from unittest.mock import Mock
from mizansen.guided_home import open_step, select_source, refresh_source_choices, start_guided_analysis, stop_guided_analysis, update_guided_progress


class GuidedHomeTests(unittest.TestCase):
    def test_steps_focus_existing_controls_only(self):
        for step, name in (("source", "add"), ("analysis", "analyze"),
                           ("review", "groups")):
            with self.subTest(step=step):
                page = Mock()
                window = Mock(content_page=page, guided_source_combo=None, work_archives=[])
                open_step(window, step)
                window.navigate.assert_called_once_with("Icerik")
                getattr(page, name).setFocus.assert_called_once()
                for other in ("add", "analyze", "groups"):
                    getattr(page, other).click.assert_not_called()

    def test_source_selection_updates_only_existing_scope(self):
        scope = Mock()
        scope.findData.return_value = 2
        page = Mock(scope=scope)
        page.busy.return_value = False
        window = Mock(content_page=page)
        self.assertTrue(select_source(window, 4))
        scope.setCurrentIndex.assert_called_once_with(2)
        page.analyze_scope.assert_not_called()

    def test_busy_source_selection_is_rejected(self):
        page = Mock()
        page.busy.return_value = True
        window = Mock(content_page=page)
        self.assertFalse(select_source(window, 4))
        page.scope.setCurrentIndex.assert_not_called()

    def test_missing_source_does_not_change_selection(self):
        page = Mock()
        page.busy.return_value = False
        page.scope.findData.return_value = -1
        self.assertFalse(select_source(Mock(content_page=page), 99))
        page.scope.setCurrentIndex.assert_not_called()

    def test_explicit_analysis_starts_existing_job(self):
        page = Mock()
        page.busy.return_value = False
        controls = Mock()
        controls.busy.return_value = False
        window = Mock(content_page=page, workflow_controls=controls)
        self.assertTrue(start_guided_analysis(window))
        window.navigate.assert_called_once_with("Icerik")
        page.analyze_scope.assert_called_once()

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
        window = Mock(content_page=page)
        update_guided_progress(window)
        window.guided_progress_label.setText.assert_called_once_with(
            "Analiz çalışıyor: Analiz sürüyor")

    def test_stop_uses_existing_cancel_path(self):
        page = Mock()
        page.busy.return_value = True
        self.assertTrue(stop_guided_analysis(Mock(content_page=page)))
        page.stop_job.assert_called_once()

    def test_idle_stop_is_noop(self):
        page = Mock()
        page.busy.return_value = False
        self.assertFalse(stop_guided_analysis(Mock(content_page=page)))
        page.stop_job.assert_not_called()

    def test_status_history_is_bounded_and_deduplicated(self):
        page = Mock()
        page.busy.return_value = False
        page.status.text.return_value = "Tamamlandı"
        window = Mock(content_page=page)
        window.guided_history = deque(maxlen=6)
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
        open_step(window, "analysis")
        window.navigate.assert_called_once_with("Icerik")


if __name__ == "__main__":
    unittest.main()
