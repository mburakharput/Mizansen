import unittest
from pathlib import Path

from mizansen.navigation_labels import NAV_LABELS, ARCHIVE_LABELS, FEATURE_LABELS


class NavigationLabelTests(unittest.TestCase):
    def test_window_imports_shared_labels(self):
        window_source = (Path(__file__).resolve().parents[1] / "mizansen" / "window.py").read_text(encoding="utf-8")
        self.assertIn("from .navigation_labels import NAV_LABELS, ARCHIVE_LABELS", window_source)

    def test_navigation_labels_are_unique(self):
        labels = list(NAV_LABELS.values())
        self.assertEqual(len(labels), len(set(labels)))

    def test_archive_labels_are_unique(self):
        labels = list(ARCHIVE_LABELS.values())
        self.assertEqual(len(labels), len(set(labels)))

    def test_feature_labels_have_expected_icons(self):
        self.assertTrue(FEATURE_LABELS['smart_groups'].startswith('🧠'))
        self.assertTrue(FEATURE_LABELS['sorting'].startswith('🗂️'))


if __name__ == '__main__':
    unittest.main()
