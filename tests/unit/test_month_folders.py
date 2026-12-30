import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from mizansen import month_folders as months
from tests.integration.test_sorting import SortingTests,e

class MonthTests(unittest.TestCase):
    def setUp(self): self.case=SortingTests();self.case.setUp()
    def tearDown(self): self.case.tearDown()
    def test_all_months(self):
        for month,name in enumerate(months.MONTHS,1):
            self.case.local(name=f'photo{month}.jpg',date=f'2024-{month:02d}-15')
        plan=e.build_plan(1)
        for row in plan['rows']:
            month=int(row['metadata'][5:7])
            self.assertEqual(Path(row['relative']).parts[1],months.MONTHS[month-1])
    def test_old_journal_undo_after_month_rename(self):
        source=self.case.local()
        plan=e.build_plan(1)
        row=plan['rows'][0]
        row['relative']=row['relative'].replace('/Haziran/','/06/')
        row['target']=str(self.case.root/row['relative'])
        result=self.case.apply(plan)
        self.assertEqual(result['moved'],1,result)
        old=self.case.root/'2024'/'06';new=old.with_name('Haziran');old.rename(new)
        manifest=self.case.temp/'months.json'
        manifest.write_text(json.dumps({'moves':[{'old':str(old),'new':str(new),'state':'done'}]}),encoding='utf-8')
        with patch.object(months,'MANIFEST',manifest):
            self.assertEqual(months.relocated(old/'Düğün'/'test.jpg'),new/'Düğün'/'test.jpg')
            restored=e.undo_run(result['journal'])
        self.assertEqual(restored['restored'],1,restored)
        self.assertEqual(source.read_bytes(),b'original-photo')

if __name__=='__main__':unittest.main()
