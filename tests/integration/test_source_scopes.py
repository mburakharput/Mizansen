import os,sys,unittest
from pathlib import Path
from unittest.mock import patch,Mock
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).parents[2]))
from PySide6.QtWidgets import QApplication
from tests.integration.test_content_groups import ContentTests
from mizansen.window import MizansenWindow
from mizansen.content_page import install_content
from mizansen.sorting_page import install_sorting
from mizansen.workflow_controls import sync_pages
app=QApplication.instance() or QApplication([])

class SourceScopes(unittest.TestCase):
    def setUp(self):
        self.case=ContentTests();self.case.setUp();self.case.photo()
        with patch.object(MizansenWindow,'start_download'):
            self.w=MizansenWindow()
        self.w.start_download=lambda *a:None
        install_sorting(self.w);install_content(self.w)

    def tearDown(self):
        self.w.close();app.processEvents();self.case.tearDown()

    def test_local_folder_only_in_processing_menus(self):
        self.assertEqual(self.w.source_combo.findData(1),-1)
        self.assertGreaterEqual(self.w.source_combo.findData(2),0)
        self.assertNotIn(1,{a[0] for a in self.w.archives})
        self.assertIn(1,{a[0] for a in self.w.work_archives})
        self.w.nav_buttons['Icerik'].click();self.w.nav_buttons['Tasnif'].click()
        sync_pages(self.w)
        for page in (self.w.content_page,self.w.sorting_page):
            self.assertGreaterEqual(page.scope.findData(1),0)

    def test_combined_records_never_import_processing_photos(self):
        self.w.source_combo.setCurrentIndex(self.w.source_combo.findData('__all__'))
        self.w.load_combined()
        self.assertTrue(self.w.records)
        self.assertTrue(all(r['cloud'] for r in self.w.records))
        self.assertTrue(all(r['archive_id']==2 for r in self.w.records))

    def test_finished_processing_filter_does_not_hide_library(self):
        self.w.archive_status={1:{'done':True},2:{'done':True}}
        self.w.refresh_sources()
        self.assertNotIn(1,{a[0] for a in self.w.work_archives})
        self.assertGreaterEqual(self.w.source_combo.findData(2),0)
        self.w.show_completed=True;self.w.refresh_sources()
        self.assertIn(1,{a[0] for a in self.w.work_archives})
        self.assertEqual(self.w.source_combo.findData(1),-1)

    def test_open_folder_button_routes_to_processing_page(self):
        self.w.nav_buttons['Icerik'].click()
        with patch.object(self.w.content_page,'add_folder') as opened:
            self.w.add_archive();opened.assert_called_once()
        self.assertIs(self.w.pages.currentWidget(),self.w.content_page)

    def test_processing_plan_still_contains_local_source(self):
        self.w.nav_buttons['Tasnif'].click();page=self.w.sorting_page
        page.scope.setCurrentIndex(page.scope.findData(1))
        captured=[]
        page.start_job=lambda action,handler:captured.append(action(Mock(),Mock()))
        page.build_plan()
        self.assertEqual(len(captured[0]['rows']),1)
        self.assertEqual(captured[0]['rows'][0]['archive_id'],1)

if __name__=='__main__':
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SourceScopes)).wasSuccessful())
