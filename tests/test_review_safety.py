"""Review filtering and confirmation regression tests on synthetic records."""
import unittest
from unittest.mock import Mock, patch
from mizansen.content_page import ContentPage, filter_review_rows


class ReviewSafetyTests(unittest.TestCase):
    def test_pending_filter_only_excludes_approved_records(self):
        page=Mock()
        ContentPage.filter_pending(page,True)
        self.assertTrue(page.pending_only)
        page.review_search_timer.start.assert_called_once()
        page.show_members.assert_not_called()
        ContentPage.apply_search(page)
        self.assertEqual(page.limit,100)
        page.show_members.assert_called_once()

    def test_filtering_before_pagination_includes_later_matches(self):
        rows=[{"payload":{"name":f"photo_{i}.jpg","folder":"normal"},"reviewed":False}
              for i in range(150)]
        rows.append({"payload":{"name":"tatil_ozel.jpg","folder":"normal"},
                     "reviewed":False})
        result=filter_review_rows(rows,query="TATIL")
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["payload"]["name"],"tatil_ozel.jpg")

    def test_pending_filter_and_folder_search(self):
        rows=[{"payload":{"name":"a.jpg","folder":"Gezi"},"reviewed":True},
              {"payload":{"name":"b.jpg","folder":"GEZİ"},"reviewed":False}]
        self.assertEqual([r["payload"]["name"] for r in
                          filter_review_rows(rows,pending_only=True,query="gezi")],
                         ["b.jpg"])

    def test_review_search_resets_paging(self):
        page=Mock()
        ContentPage.filter_search(page,"  TATİL ")
        self.assertEqual(page.review_search,"tatil")
        self.assertEqual(page.limit,100)
        page.show_members.assert_called_once()

    def test_filtered_group_approval_requires_confirmation(self):
        page=Mock()
        page.busy.return_value=False
        page.members=[{"uid":"match","reviewed":False}]
        page.confirm.return_value=False
        with patch("mizansen.content_page.engine.save_item") as save:
            ContentPage.approve_group(page)
        self.assertIn("1 fotoğraf",page.confirm.call_args.args[1])
        save.assert_not_called()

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
