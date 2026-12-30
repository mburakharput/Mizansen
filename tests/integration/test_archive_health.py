import unittest
from threading import Event
from mizansen.archive_health import audit_indexed_items

def item(uid="a", *, state="active", date="2025-07-02", thumbnail="cache/a.jpg"):
    return {"uid":uid,"state":state,"thumbnail":thumbnail,
            "payload":{"archive_id":1,"name":"a.jpg","date":date,"kind":"local"}}

class ArchiveHealthTests(unittest.TestCase):
    def test_clean_index(self):
        report=audit_indexed_items([item()],preview_exists=lambda _:True)
        self.assertEqual(report["checked"],1)
        self.assertEqual(report["warnings"],[])

    def test_missing_preview_is_cache_warning(self):
        report=audit_indexed_items([item()],preview_exists=lambda _:False)
        self.assertEqual(report["counts"]["missing_preview_cache"],1)
        self.assertNotIn("missing_original",str(report))

    def test_missing_date_is_reported(self):
        report=audit_indexed_items([item(date="")],preview_exists=lambda _:True)
        self.assertEqual(report["warnings"][0]["issues"],["missing_capture_date"])

    def test_ignored_inactive_records(self):
        report=audit_indexed_items([item(state="trashed")],
                                  preview_exists=lambda _:self.fail("Do not inspect"))
        self.assertEqual(report["checked"],0)

    def test_stop_without_mutating(self):
        rows=[item()]
        stop=Event();stop.set()
        self.assertTrue(audit_indexed_items(rows,cancelled=stop)["cancelled"])
        self.assertEqual(rows[0]["thumbnail"],"cache/a.jpg")

if __name__=="__main__":unittest.main()
