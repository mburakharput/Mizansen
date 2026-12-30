import unittest

from mizansen.theme import LIGHT_THEME, DARK_THEME


class ThemeStyleTests(unittest.TestCase):
    def test_dark_theme_styles_guided_workflow_panel(self):
        self.assertIn('QFrame#GuidedWorkflow', DARK_THEME)
        self.assertIn('QPushButton#GuidedStep', DARK_THEME)
        self.assertIn('QLabel#GuidedWorkflowStatus', DARK_THEME)

    def test_dark_theme_styles_date_review_widgets(self):
        self.assertIn('QLabel#DateReviewSummary', DARK_THEME)
        self.assertIn('QLabel#DateReviewPreview', DARK_THEME)
        self.assertIn('QTextEdit#DateReviewDetails', DARK_THEME)

    def test_light_theme_keeps_same_named_selectors(self):
        self.assertIn('QFrame#GuidedWorkflow', LIGHT_THEME)
        self.assertIn('QLabel#DateReviewSummary', LIGHT_THEME)
        self.assertIn('QTextEdit#DateReviewDetails', LIGHT_THEME)


if __name__ == '__main__':
    unittest.main()

class GuidedWorkflowStatusRegression(unittest.TestCase):
    def test_no_sources_is_not_reported_as_concurrent_job(self):
        from unittest.mock import Mock
        from mizansen.guided_state import guided_progress_state
        page = Mock()
        page.busy.return_value = False
        window = Mock(content_page=page, thread=None, sorting_page=None,
                      workflow_controls=None, work_archives=[])
        label, description = guided_progress_state(window, 'Henüz analiz başlatılmadı')
        self.assertEqual(label, 'Kaynak bekleniyor')
        self.assertIn('önce bir klasör', description)
