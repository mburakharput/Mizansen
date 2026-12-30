"""Deterministic trash receipts: app fallback versus Windows manual restore."""
import unittest,shutil
from pathlib import Path
from unittest.mock import patch
from tests.integration.test_content_groups import ContentTests,e

class TrashReceipts(unittest.TestCase):
    def setUp(self):
        self.case=ContentTests();self.case.setUp();self.addCleanup(self.case.tearDown)
        self.source=self.case.photo();self.original=self.source.read_bytes();self.case.analyze()
        self.plan=e.trash_plan(e.all_items(),'screenshots');self.plan['allow_local_quarantine']=True
    def test_native_unavailable_falls_back_and_restores_exact_bytes(self):
        with patch.object(e,'recycle_local',side_effect=OSError('Native recycle unavailable in this test')):
            result=e.trash_group(self.plan)
        self.assertEqual(result['trashed'],1,result);self.assertFalse(self.source.exists())
        restored=e.restore_run(result['journal'])
        self.assertEqual(restored['restored'],1,restored)
        self.assertEqual(self.source.read_bytes(),self.original)
    def test_native_success_reports_windows_manual_restore_without_losing_receipt(self):
        destination=self.case.temp/'fake_native_recycle'/'photo.jpg';destination.parent.mkdir()
        def recycler(source):
            shutil.move(str(source),destination);return str(destination)
        result=e.trash_group(self.plan,recycler=recycler)
        self.assertEqual(result['trashed'],1,result)
        restored=e.restore_run(result['journal'])
        self.assertEqual(restored['restored'],0);self.assertEqual(restored['failed'],1)
        self.assertIn('Windows Geri Dönüşüm Kutusu',restored['errors'][0])
        self.assertEqual(destination.read_bytes(),self.original)
        self.assertTrue(Path(result['journal']).is_file())
