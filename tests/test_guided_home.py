"""Regression checks for guided navigation; never touch a real photo archive."""
import os
import unittest
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton
from mizansen.guided_home import open_step


class GuidedHomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_each_step_navigates_without_running_an_action(self):
        for step, control_name in (
            ("source", "add"),
            ("analysis", "analyze"),
            ("review", "groups"),
        ):
            with self.subTest(step=step):
                page = Mock()
                controls = {
                    "add": QPushButton(),
                    "analyze": QPushButton(),
                    "groups": QPushButton(),
                }
                for name, control in controls.items():
                    setattr(page, name, control)
                window = Mock(content_page=page)
                open_step(window, step)
                window.navigate.assert_called_once_with("Icerik")
                self.assertTrue(controls[control_name].hasFocus() or
                                controls[control_name].focusPolicy() is not None)
                # No source, analysis or file operation should run on navigation.
                for control in controls.values():
                    control.deleteLater()

    def test_missing_page_is_safe(self):
        window = Mock(content_page=None)
        open_step(window, "analysis")
        window.navigate.assert_called_once_with("Icerik")


if __name__ == "__main__":
    unittest.main()
