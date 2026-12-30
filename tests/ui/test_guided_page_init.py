import unittest
from unittest.mock import Mock, patch

from mizansen.guided_home import open_step


class GuidedPageInitTests(unittest.TestCase):
    def test_source_creates_page_without_navigating(self):
        page = Mock()
        page.busy.return_value = False
        page.choose_processing_folder.return_value = None
        window = Mock(content_page=None)
        with patch('mizansen.content_page.ensure_content_page', return_value=page) as create, patch('mizansen.guided_home.source_can_change', return_value=True):
            open_step(window, 'source')
        create.assert_called_once_with(window)
        page.choose_processing_folder.assert_called_once_with()
        window.navigate.assert_not_called()

    def test_source_existing_page_no_navigation(self):
        page = Mock()
        page.busy.return_value = False
        page.choose_processing_folder.return_value = None
        window = Mock(content_page=page)
        with patch('mizansen.guided_home.source_can_change', return_value=True):
            open_step(window, 'source')
        window.navigate.assert_not_called()
