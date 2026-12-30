"""Non-destructive, real-Qt smoke test of the guided dashboard.

Runs against synthetic widgets only: no archive, photo, database or network access.
On Windows: python -m unittest discover -s tests -p test_guided_qt_smoke.py -v
"""
import os
import unittest
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtWidgets import QApplication, QComboBox, QFrame, QScrollArea, QVBoxLayout, QPushButton, QLabel
    from mizansen.guided_home import build_guided_entry, update_guided_progress
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, 'PySide6 must be installed for real Qt smoke tests')
class GuidedQtSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = QFrame()
        self.canvas.setLayout(QVBoxLayout())
        self.dashboard = QScrollArea()
        self.dashboard.setWidget(self.canvas)
        scope = QComboBox()
        scope.addItem('Tüm işlem kaynakları', None)
        scope.addItem('Deneme A', 'A')
        scope.addItem('Deneme B', 'B')
        self.page = SimpleNamespace(
            scope=scope, add=QPushButton('Ekle'), analyze=QPushButton('Analiz'),
            groups=QFrame(), status=QLabel('Hazır'), job_kind=None,
            busy=lambda: False)
        self.visited = []
        self.window = SimpleNamespace(
            dashboard=self.dashboard, content_page=self.page,
            thread=None, sorting_page=None, workflow_controls=None,
            work_archives=[('A', 'Deneme A', 'local', 'fake-a'),
                           ('B', 'Deneme B', 'local', 'fake-b')],
            navigate=self.visited.append)
        build_guided_entry(self.window)
        self.app.processEvents()

    def tearDown(self):
        self.window.guided_progress_timer.stop()
        self.dashboard.close()
        self.canvas.deleteLater()
        self.app.processEvents()

    def test_panel_and_controls_exist_without_starting_analysis(self):
        self.assertEqual(self.window.guided_entry.objectName(), 'GuidedWorkflow')
        self.assertEqual(self.window.guided_source_combo.count(), 3)
        self.assertFalse(self.window.guided_stop_button.isEnabled())
        self.assertTrue(self.window.guided_analysis_button.isEnabled())
        self.assertEqual(self.visited, [])

    def test_two_way_source_selection_uses_actual_qt_signals(self):
        self.window.guided_source_combo.setCurrentIndex(2)
        self.assertEqual(self.page.scope.currentData(), 'B')
        self.page.scope.setCurrentIndex(1)
        self.assertEqual(self.window.guided_source_combo.currentData(), 'A')

    def test_source_selector_is_disabled_during_external_scan(self):
        self.window.thread = object()
        update_guided_progress(self.window)
        self.assertFalse(self.window.guided_source_combo.isEnabled())
        self.assertFalse(self.window.guided_analysis_button.isEnabled())
        self.window.thread = None
        update_guided_progress(self.window)
        self.assertTrue(self.window.guided_source_combo.isEnabled())
        self.assertTrue(self.window.guided_analysis_button.isEnabled())

    def test_unavailable_source_selection_restores_authoritative_scope(self):
        from mizansen.guided_home import select_source
        self.page.scope.setCurrentIndex(1)
        self.assertFalse(select_source(self.window, 'missing'))
        self.assertEqual(self.page.scope.currentData(), 'A')
        self.assertEqual(self.window.guided_source_combo.currentData(), 'A')

    def test_no_processing_sources_disable_analysis_but_allow_source_setup(self):
        self.window.work_archives = []
        update_guided_progress(self.window)
        self.assertFalse(self.window.guided_analysis_button.isEnabled())
        self.assertTrue(self.window.guided_source_combo.isEnabled())
        # Source setup remains accessible via the first workflow step.
        from mizansen.guided_home import open_step
        picked = []
        self.page.choose_processing_folder = lambda: picked.append('dialog')
        open_step(self.window, 'source')
        self.assertEqual(picked, ['dialog'])
        self.assertEqual(self.visited, [])

    def test_analysis_button_reuses_existing_handler_once(self):
        calls = []
        self.page.analyze_scope = lambda: calls.append('analyze')
        # Two sources require an explicit choice; all-sources must not start.
        self.window.guided_analysis_button.click()
        self.assertEqual(calls, [])
        self.page.scope.setCurrentIndex(1)
        self.window.guided_analysis_button.click()
        self.assertEqual(calls, ['analyze'])
        self.assertEqual(self.visited, [])

    def test_home_stop_does_not_cancel_unrelated_content_job(self):
        from mizansen.guided_home import stop_guided_analysis
        calls = []
        self.page.busy = lambda: True
        self.page.job_kind = 'trash'
        self.page.stop_job = lambda: calls.append('stop')
        update_guided_progress(self.window)
        self.assertFalse(self.window.guided_stop_button.isEnabled())
        self.assertFalse(stop_guided_analysis(self.window))
        self.assertEqual(calls, [])
        self.page.job_kind = 'analysis'
        update_guided_progress(self.window)
        self.assertTrue(self.window.guided_stop_button.isEnabled())
        self.window.guided_stop_button.click()
        self.assertEqual(calls, ['stop'])

    def test_repeat_build_does_not_duplicate_widgets(self):
        first = self.window.guided_entry
        first_count = self.canvas.layout().count()
        build_guided_entry(self.window)
        self.assertIs(self.window.guided_entry, first)
        self.assertEqual(self.canvas.layout().count(), first_count)

    def test_status_and_inactive_cancellation(self):
        self.page.status.setText('Tamamlandı')
        update_guided_progress(self.window)
        self.assertIn('Tamamlandı', self.window.guided_progress_label.text())
        self.assertFalse(self.window.guided_stop_button.isEnabled())


if __name__ == '__main__':
    unittest.main()
