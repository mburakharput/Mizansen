import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QUrl
from tests.integration.test_content_groups import ContentTests
from mizansen import database,content_engine,drive_full_preview,photo_series
from mizansen.window import MizansenWindow
from mizansen.catalog_search import matching_records

app=QApplication.instance() or QApplication([])

class Repairs(unittest.TestCase):
    def setUp(self):
        self.case=ContentTests();self.case.setUp();self.window=None

    def tearDown(self):
        if self.window: self.window.close();app.processEvents()
        self.case.tearDown()

    def window_with_photos(self):
        for index in range(31): self.case.photo(name=f'IMG_20240615_{index:06}.jpg')
        with patch.object(MizansenWindow,'start_download'):
            self.window=MizansenWindow()
        self.window.archives.append(next(a for a in self.window.work_archives if a[0]==1))
        self.window.source_combo.addItem('Search test fixture',1)
        self.window.start_download=lambda *args:None
        self.window.source_combo.setCurrentIndex(self.window.source_combo.findData(1))
        self.window.navigate('Fotograflar')
        return self.window

    def test_search_finds_unloaded_record_and_clears(self):
        w=self.window_with_photos()
        self.assertEqual(len(w.visible_records),31)
        self.assertEqual(w.gallery.count(),24)
        w.search.setText('000000.jpg')
        self.assertEqual([r['name'] for r in w.visible_records],['IMG_20240615_000000.jpg'])
        self.assertEqual(w.gallery.count(),1)
        self.assertEqual(w.table.rowCount(),1)
        w.search.clear()
        self.assertEqual(len(w.visible_records),31)
        self.assertEqual(w.gallery.count(),24)

    def test_completed_sources_absent_in_combined(self):
        w=self.window_with_photos()
        w.source_combo.setCurrentIndex(0)
        w.archives=[];w.load_combined()
        self.assertEqual(w.records,[])
        w.archives=[(1,'local','local',str(self.case.case.root))]
        w.load_combined()
        self.assertEqual(len(w.records),31)
        self.assertTrue(all(r['archive_id']==1 for r in w.records))

    def test_label_search_refreshes_after_edit(self):
        w=self.window_with_photos()
        with patch.object(content_engine,'ensure_model',return_value='fake'):
            content_engine.analyze(1,classifier=self.case.fake_model,model='fake')
        rows=content_engine.all_items(1)
        w.search.setText('aile')
        self.assertEqual(len(w.visible_records),0)
        content_engine.assign_group(rows[:1],'family')
        w.show_records()
        self.assertEqual(len(w.visible_records),1)

    def test_animals_does_not_claim_a_species(self):
        records=[dict(path='a',name='photo.jpg')]
        self.assertEqual(matching_records(records,'kedi',{'a':{'animals'}}),[])
        self.assertEqual(matching_records(records,'hayvan',{'a':{'animals'}}),records)

    def test_database_context_releases_connection(self):
        with database.connect() as db: db.execute('SELECT 1')
        import sqlite3
        with self.assertRaises(sqlite3.ProgrammingError): db.execute('SELECT 1')

    def test_empty_visible_scope_keeps_completed_sources_out_of_plans(self):
        self.case.photo()
        self.assertEqual(content_engine.sorting.build_plan(archive_ids=[])['rows'],[])
        with patch.object(content_engine,'ensure_model',return_value='fake'):
            result=content_engine.analyze(classifier=Mock(side_effect=AssertionError('hidden photo analyzed')),archive_ids=[])
        self.assertEqual(result['total'],0)

    def test_cancel_releases_media_file(self):
        from mizansen.photo_viewer import PhotoViewer
        fake=Mock(generation=2,workers=[])
        PhotoViewer.cancel(fake)
        fake.player.stop.assert_called_once()
        self.assertTrue(fake.player.setSource.call_args.args[0].isEmpty())

    def test_date_preview_uses_main_page(self):
        from mizansen.tarih_inceleme import DateReviewPage
        fake=Mock()
        fake.current_record.return_value=dict(id='abc',name='image.jpg')
        DateReviewPage.open_preview(fake)
        args=fake.owner.open_media_record.call_args.args
        self.assertEqual(args[0]['path'],'gdrive://abc')

    def test_video_download_success_and_source_change(self):
        for changed in (False,True):
            with self.subTest(changed=changed),tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
                info=dict(size='6',mimeType='video/mp4',modifiedTime='v1')
                service=Mock();service.files.return_value.get.return_value.execute.side_effect=[info,dict(info,modifiedTime='v2' if changed else 'v1')]
                class Download:
                    def __init__(self,handle,*a,**kw):self.handle=handle
                    def next_chunk(self):self.handle.write(b'video!');return None,True
                worker=drive_full_preview.VideoPreviewWorker('id','v1')
                ready=[];errors=[];worker.ready.connect(ready.append);worker.error.connect(errors.append)
                with patch.object(drive_full_preview,'CACHE',Path(directory)),patch.object(drive_full_preview,'connect',return_value=(service,None)),patch.object(drive_full_preview,'MediaIoBaseDownload',Download):
                    worker.run()
                if changed:
                    self.assertFalse(ready);self.assertTrue(errors);self.assertEqual(list(Path(directory).iterdir()),[])
                else:
                    self.assertFalse(errors);self.assertEqual(Path(ready[0]).read_bytes(),b'video!')

    def test_video_limit_and_cancellation(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            service=Mock();service.files.return_value.get.return_value.execute.return_value=dict(size=str(600*1024**2),mimeType='video/mp4')
            worker=drive_full_preview.VideoPreviewWorker('id','v1');errors=[];worker.error.connect(errors.append)
            with patch.object(drive_full_preview,'CACHE',Path(directory)),patch.object(drive_full_preview,'connect',return_value=(service,None)):
                worker.run()
            self.assertTrue(errors);service.files.return_value.get_media.assert_not_called()
            with patch.object(worker,'isInterruptionRequested',return_value=True),patch.object(drive_full_preview,'connect') as connect:
                worker.run();connect.assert_not_called()

    def test_best_shot_rejects_unrelated_and_accepts_similar(self):
        import numpy as np
        a=dict(uid='a',payload=dict(archive_id=1,kind='local',folder='a',name='IMG_20240615_120000.jpg'))
        b=dict(uid='b',payload=dict(archive_id=1,kind='local',folder='a',name='IMG_20240615_120020.jpg'))
        with patch.object(photo_series,'scene',side_effect=[np.array([1.,0.]),np.array([0.,1.])]):
            with self.assertRaises(ValueError): photo_series.best_comparable_shot([a,b],threading.Event())
        with patch.object(photo_series,'scene',return_value=np.array([1.,0.])),patch.object(photo_series,'pick_best_shot',return_value=b):
            self.assertEqual(photo_series.best_comparable_shot([a,b],threading.Event()),'b')

    def test_frozen_paths_ignore_working_directory(self):
        import importlib.util
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as directory:
            root=Path(directory);exe=root/'application';exe.mkdir();bundle=exe/'_internal';bundle.mkdir()
            wrong=root/'wrong';wrong.mkdir();(wrong/'fotoarsiv.db').write_bytes(b'other')
            profile=root/'profile';prior=Path.cwd()
            try:
                os.chdir(wrong)
                with patch.object(sys,'frozen',True,create=True),patch.object(sys,'executable',str(exe/'Mizansen.exe')),patch.object(sys,'_MEIPASS',str(bundle),create=True),patch.dict(os.environ,{'LOCALAPPDATA':str(profile),'MIZANSEN_DATA_DIR':'','ZAMORA_DATA_DIR':''}):
                    spec=importlib.util.spec_from_file_location('isolated_paths',Path(__file__).parents[2]/'mizansen'/'paths.py')
                    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
                self.assertEqual(module.BASE,profile/'Mizansen')
                self.assertEqual(module.RESOURCE_DIR,bundle)
            finally:os.chdir(prior)

if __name__=='__main__':
    sys.exit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Repairs)).wasSuccessful())

