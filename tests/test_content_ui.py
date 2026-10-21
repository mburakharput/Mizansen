import os,sys,time,copy
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
from test_content_groups import ContentTests,e
from PySide6.QtWidgets import QApplication,QFileDialog
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from mizansen.window import MizansenWindow
from mizansen.sorting_page import install_sorting
from mizansen.content_page import install_content
from mizansen.dashboard import THEME

app=QApplication([])
for name in ['segoeui.ttf','segoeuib.ttf','georgia.ttf']:
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/'+name)
case=ContentTests()
case.setUp()
first=case.photo()
second=case.photo(name='IMG_20240615_120000.jpg')
MizansenWindow.start_download=lambda *a:None
w=MizansenWindow()
w.setStyleSheet(w.styleSheet()+THEME)
w.resize(1500,930)
install_sorting(w)
install_content(w)
w.show()
w.nav_buttons['Icerik'].click()
page=w.content_page
page.scope.setCurrentIndex(page.scope.findData(1))
errors=[]
page.failed=lambda message:errors.append(message)
def wait(page=page):
    deadline=time.monotonic()+20
    while page.worker is not None and time.monotonic()<deadline:
        app.processEvents()
        QTest.qWait(5)
    assert page.worker is None
    assert not errors,errors
def choose(code):
    for i in range(page.groups.count()):
        if page.groups.item(i).data(Qt.ItemDataRole.UserRole)==code:
            page.groups.setCurrentRow(i)
            return
with patch.object(e,'ensure_model',return_value='fake'),patch.object(e,'classify',return_value=('screenshots',.95,'Telefon arayüzü görüldü')):
    page.analyze.click()
    wait()
assert len(page.items)==2
choose('screenshots')
assert len(page.members)==2
page.photos.setCurrentRow(0)
page.photos.itemDoubleClicked.emit(page.photos.currentItem())
assert w.pages.currentWidget() is w.photo_viewer
w.photo_viewer.back.click()
assert w.pages.currentWidget() is page
messages=[]
page.confirm=lambda title,text,yes:messages.append(text) or False
page.trash.click()
assert page.worker is None and first.exists() and second.exists()
page.photos.setCurrentRow(0)
page.destination.setCurrentIndex(page.destination.findData('family'))
page.assign.click()
choose('family')
assert len(page.members)==1
page.trash.click()
assert 'İnsanlar' in messages[-1]
choose('screenshots')
page.confirm=lambda *a:True
with patch.object(e,'recycle_local',side_effect=OSError('Native bin unavailable in fixture')):
    page.trash.click()
    wait()
assert len(e.group_members(e.all_items(),'screenshots'))==0
assert len(e.group_members(e.all_items(),'family'))==1
assert len(e.sorting.load_photos(1))==1
with patch.object(QFileDialog,'getOpenFileName',return_value=(page.last_journal,'')):
    page.restore.click()
    wait()
assert len(e.sorting.load_photos(1))==2
assert len(e.group_members(e.all_items(),'screenshots'))==1
choose('family')
page.file.click()
wait(w.sorting_page)
assert len(w.sorting_page.plan['rows'])==1
assert w.sorting_page.plan['rows'][0]['content_group']=='Ailem'
w.nav_buttons['Icerik'].click()
app.processEvents()
w.grab().save(str(Path(__file__).parent/'content_groups_preview.png'))
w.close()
case.tearDown()
print('PASS: local analyze button, group counts, embedded preview, cancelled deletion, family tagging, cross-group warning, fixture recycle and category filing plan.')
