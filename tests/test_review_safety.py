"""Review filtering and confirmation regression tests on synthetic records."""
import unittest
from unittest.mock import Mock, patch
from mizansen.content_page import ContentPage


class ReviewSafetyTests(unittest.TestCase):
    def test_pending_filter_only_excludes_approved_records(self):
        page=Mock()
        ContentPage.filter_pending(page,True)
        self.assertTrue(page.pending_only)
        self.assertEqual(page.limit,100)
        page.show_members.assert_called_once()

    def test_review_search_resets_paging(self):
        page=Mock()
        ContentPage.filter_search(page,"  TATİL ")
        self.assertEqual(page.review_search,"tatil")
        self.assertEqual(page.limit,100)
        page.show_members.assert_called_once()

    def test_group_approval_requires_confirmation(self):
        page=Mock()
        page.busy.return_value=False
        page.members=[{"uid":"a","reviewed":False}]
        page.confirm.return_value=False
        with patch("mizansen.content_page.engine.save_item") as save:
            ContentPage.approve_group(page)
        save.assert_not_called()
        page.reload.assert_not_called()

    def test_confirmed_group_saves_without_file_operations(self):
        page=Mock()
        page.busy.return_value=False
        page.members=[{"uid":"a","reviewed":False}]
        page.confirm.return_value=True
        with patch("mizansen.content_page.engine.save_item") as save:
            ContentPage.approve_group(page)
        save.assert_called_once()
        self.assertTrue(save.call_args.args[0]["reviewed"])
        page.reload.assert_called_once()


if __name__=="__main__":
    unittest.main()
