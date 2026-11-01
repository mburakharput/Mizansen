"""Pagination tests use only in-memory fakes, never personal photos."""
import unittest
from unittest.mock import Mock
from mizansen.content_page import ContentPage


class PaginationTests(unittest.TestCase):
    def test_next_batch_appends_and_preserves_existing_items(self):
        page=Mock()
        page.busy.return_value=False
        page.photos.count.return_value=100
        page.members=[{"uid":i} for i in range(260)]
        ContentPage.show_more(page)
        page.append_photo_items.assert_called_once_with(100,200)
        page.photos.clear.assert_not_called()
        page.more.setEnabled.assert_called_with(True)
        page.more.setText.assert_called_with('Sonraki 100 fotoğrafı göster · 200/260')
        self.assertEqual(page.limit,200)

    def test_last_page_disables_more(self):
        page=Mock()
        page.busy.return_value=False
        page.photos.count.return_value=200
        page.members=[{"uid":i} for i in range(230)]
        ContentPage.show_more(page)
        page.append_photo_items.assert_called_once_with(200,230)
        page.more.setEnabled.assert_called_with(False)
        page.more.setText.assert_called_with('Sonraki 100 fotoğrafı göster · 230/230')

    def test_busy_does_not_append(self):
        page=Mock()
        page.busy.return_value=True
        ContentPage.show_more(page)
        page.append_photo_items.assert_not_called()


if __name__=="__main__":
    unittest.main()
