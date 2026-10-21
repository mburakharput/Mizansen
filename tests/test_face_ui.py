import os,sys,time
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_content_groups import ContentTests,e
from mizansen import faces
from PySide6.QtWidgets import QApplication,QFileDialog,QInputDialog,QMessageBox
from PySide6.QtTest import QTest
from mizansen.window import MizansenWindow
from mizansen.sorting_page import install_sorting
from mizansen.content_page import install_content

app=QApplication([])
case=ContentTests();case.setUp()
previous=faces.DB;faces.DB=case.temp/'faces.db'
window=None
try:
    source=case.photo();case.analyze()
    item=e.all_items()[0];item.update(label='people',labels=['people'],reviewed=False);e.save_item(item)
    MizansenWindow.start_download=lambda *a:None
    window=MizansenWindow();install_sorting(window);install_content(window)
    window.show();window.nav_buttons['Icerik'].click()
    page=window.content_page
    page.scope.setCurrentIndex(page.scope.findData(1))
    errors=[]
    with patch.object(QMessageBox,'warning',side_effect=lambda parent,title,text:errors.append(text)):
        def wait():
            deadline=time.monotonic()+20
            while page.worker is not None and time.monotonic()<deadline:
                app.processEvents();QTest.qWait(5)
            assert page.worker is None
            assert not errors,errors
        with patch.object(QInputDialog,'getItem',return_value=('Kendim (eşiniz)',True)),patch.object(QFileDialog,'getOpenFileNames',return_value=([str(source)],'')),patch.object(faces,'extract',return_value=[{'vector':[1,0,0],'small':False}]):
            page.face_enroll.click()
            assert page.worker is not None
            assert not page.face_match.isEnabled()
            wait()
        assert len(faces.profiles(1))==1
        with patch.object(faces,'extract',return_value=[{'vector':[1,0,0],'small':False}]):
            page.face_match.click();wait()
        item=e.all_items()[0]
        assert item['label']=='self' and not item['reviewed']
        with patch.object(QInputDialog,'getItem',side_effect=[('Kişi Kaydını Sil',True),('self',True)]),patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
            page.face_enroll.click()
        assert not faces.profiles(1)
        assert e.all_items()[0]['label']=='review'
        assert source.exists()
    print('PASS: enrollment, busy controls, matching, unapproved suggestion, profile deletion, originals preserved')
finally:
    if window: window.close()
    faces.DB=previous;case.tearDown()
