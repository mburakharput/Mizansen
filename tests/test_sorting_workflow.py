import os,sys,time
from pathlib import Path
from unittest.mock import patch
os.environ['QT_QPA_PLATFORM']='offscreen'
from test_sorting import SortingTests, FakeDrive, e
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtTest import QTest
from mizansen.window import MizansenWindow
from mizansen.sorting_page import install_sorting

app=QApplication([])
case=SortingTests()
case.setUp()
source=case.local()
previous_reports=e.REPORTS
e.REPORTS=case.temp/'reports'
MizansenWindow.start_download=lambda *a:None
w=MizansenWindow()
install_sorting(w)
w.show()
w.nav_buttons['Tasnif'].click()
page=w.sorting_page
page.confirm=lambda *args:True
errors=[]
page.job_error=lambda message:errors.append(message)
def wait():
    deadline=time.monotonic()+15
    while page.worker is not None and time.monotonic()<deadline:
        app.processEvents()
        QTest.qWait(5)
    assert page.worker is None
    assert not errors,errors
page.scope.setCurrentIndex(page.scope.findData(1))
page.build.click()
wait()
assert len(page.plan['rows'])==1
target=Path(page.plan['rows'][0]['target'])
page.apply.click()
wait()
assert target.exists() and not source.exists()
with patch.object(QFileDialog,'getOpenFileName',return_value=(page.last_journal,'')):
    page.undo.click()
wait()
assert source.exists() and not target.exists()
service=FakeDrive()
page.scope.setCurrentIndex(page.scope.findData(2))
page.build.click()
wait()
with patch.object(e,'connect_write',return_value=service):
    page.apply.click()
    wait()
assert service.nodes['photo']['parents']!=['event']
with patch.object(QFileDialog,'getOpenFileName',return_value=(page.last_journal,'')),patch.object(e,'connect_write',return_value=service):
    page.undo.click()
    wait()
assert service.nodes['photo']['parents']==['event']
w.close()
e.REPORTS=previous_reports
case.tearDown()
print('PASS: actual UI build/apply/undo buttons and worker lifecycle for local test files and mocked Drive.')
