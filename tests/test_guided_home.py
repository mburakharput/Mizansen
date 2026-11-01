"""Regression tests for guided navigation without reading user archives."""
import unittest
from unittest.mock import Mock
from mizansen.guided_home import open_step


class GuidedHomeTests(unittest.TestCase):
    def test_steps_focus_existing_controls_only(self):
        for step, name in (("source", "add"), ("analysis", "analyze"),
                           ("review", "groups")):
            with self.subTest(step=step):
                page = Mock()
                window = Mock(content_page=page)
                open_step(window, step)
                window.navigate.assert_called_once_with("Icerik")
                getattr(page, name).setFocus.assert_called_once()
                for other in ("add", "analyze", "groups"):
                    getattr(page, other).click.assert_not_called()

    def test_missing_page_is_safe(self):
        window = Mock(content_page=None)
        open_step(window, "analysis")
        window.navigate.assert_called_once_with("Icerik")


if __name__ == "__main__":
    unittest.main()
