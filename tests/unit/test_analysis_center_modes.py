"""Qt smoke test for five-mode analysis center; no real archive is opened."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from mizansen.analysis_center import AnalysisCenter


class AnalysisCenterModesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_five_read_only_modes_exist(self):
        dialog = AnalysisCenter()
        try:
            self.assertEqual(dialog.mode.count(), 5)
            self.assertEqual(dialog.mode.itemText(4), "Arşiv sağlığı")
            self.assertTrue(dialog.start.isEnabled())
            self.assertFalse(dialog.cancel.isEnabled())
        finally:
            dialog.close()

    def test_health_mode_does_not_require_text_query(self):
        dialog = AnalysisCenter()
        try:
            dialog.mode.setCurrentIndex(4)
            self.assertFalse(dialog.query.isEnabled())
        finally:
            dialog.close()


if __name__ == "__main__":
    unittest.main()
