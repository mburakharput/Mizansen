"""Safe approval of selected suggestions, using synthetic rows only."""
import unittest
from unittest.mock import Mock, patch
from mizansen.content_page import ContentPage


class SelectionApprovalTests(unittest.TestCase):
    def test_only_selected_rows_saved_after_confirmation(self):
        page = Mock()
        page.busy.return_value = False
        page.selected_items.return_value = [
            {"uid": "one", "reviewed": False},
            {"uid": "two", "reviewed": False},
        ]
        page.confirm.return_value = True
        with patch("mizansen.content_page.engine.save_item") as save:
            ContentPage.approve_selected_items(page)
        self.assertEqual(save.call_count, 2)
        self.assertEqual([call.args[0]["uid"] for call in save.call_args_list],
                         ["one", "two"])
        self.assertTrue(all(call.args[0]["reviewed"] for call in save.call_args_list))
        page.reload.assert_called_once()

    def test_rejection_changes_nothing(self):
        page = Mock()
        page.busy.return_value = False
        page.selected_items.return_value = [{"uid": "one", "reviewed": False}]
        page.confirm.return_value = False
        with patch("mizansen.content_page.engine.save_item") as save:
            ContentPage.approve_selected_items(page)
        save.assert_not_called()
        page.reload.assert_not_called()


if __name__ == "__main__":
    unittest.main()
