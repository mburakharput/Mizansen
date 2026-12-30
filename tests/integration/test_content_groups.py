import io,json,sys,threading,copy,sqlite3
from pathlib import Path
import unittest
from unittest.mock import patch
from PIL import Image
from tests.integration.test_sorting import SortingTests,FakeDrive
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from mizansen import content_engine as e


class TrashDrive(FakeDrive):
    def __init__(self):
        super().__init__()
        self.trash_calls=0
        self.fail_after_trash=False
    def update(self,fileId,body,**kw):
        if 'trashed' not in body:
            return super().update(fileId,body,**kw)
        from tests.integration.test_sorting import Request
        def action():
            self.trash_calls+=1
            self.nodes[fileId]['trashed']=body['trashed']
            if self.fail_after_trash:
                raise RuntimeError('Reply lost')
            return copy.deepcopy(self.nodes[fileId])
        return Request(action)


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.case=SortingTests()
        self.case.setUp()
        self.temp=self.case.temp
        self.previous=(e.STORE,e.CACHE,e.REPORTS)
        e.STORE=self.temp/'groups.db'
        e.CACHE=self.temp/'thumbs'
        e.REPORTS=self.temp/'reports'
        self.fake_model=lambda *a:('screenshots',.95,'Ekran görüntüsü')
    def tearDown(self):
        e.STORE,e.CACHE,e.REPORTS=self.previous
        self.case.tearDown()
    def photo(self,name='IMG_20240615.jpg'):
        buf=io.BytesIO()
        Image.new('RGB',(160,240),'#557766').save(buf,format='PNG')
        return self.case.local(name=name,content=buf.getvalue())
    def analyze(self,**kw):
        return e.analyze(1,classifier=self.fake_model,model='fake-vision',**kw)
    def recycler(self,path):
        target=self.temp/'fake_bin'/Path(path).name
        target.parent.mkdir(exist_ok=True)
        Path(path).rename(target)
        return str(target)
    def drive_item(self,service):
        payload=e.sorting.load_photos(2)[0]
        stamp=e.drive_stamp(service,payload)
        item=dict(uid=payload['uid'],payload=payload,label='screenshots',labels=['screenshots'],confidence=.95,
            reason='test',model='fake',stamp=stamp,thumbnail='',state='active',reviewed=False)
        e.save_item(item)
        return item
    def test_prediction_priority_and_uncertainty(self):
        base=dict(category='people',confidence=.98,is_screenshot=True,uncertain=False,reason='UI')
        self.assertEqual(e.normalize_prediction(base)[0],'screenshots')
        self.assertEqual(e.normalize_prediction(dict(base,confidence=.2))[0],'review')
        self.assertEqual(e.normalize_prediction(dict(base,confidence=float('nan')))[0],'review')
        self.assertEqual(e.normalize_prediction(dict(base,is_screenshot=False,category='family'))[0],'review')
    def test_analyze_cache_manual_labels_and_original_preserved(self):
        source=self.photo()
        original=source.read_bytes()
        self.assertEqual(self.analyze()['analyzed'],1)
        self.assertEqual(source.read_bytes(),original)
        self.assertEqual(self.analyze()['cached'],1)
        rows=e.all_items()
        e.assign_group(rows,'family')
        with patch.object(e,'classify',side_effect=AssertionError('manual annotation replaced')):
            self.assertEqual(e.analyze(1,model='different-model')['cached'],1)
        updated=e.all_items()[0]
        self.assertTrue(updated['reviewed'])
        self.assertEqual(updated['labels'],['people','family'])
    def test_cancellation_after_classify_does_not_commit_current(self):
        source=self.photo()
        cancel=threading.Event()
        def prediction(*a):
            cancel.set()
            return self.fake_model()
        result=e.analyze(1,cancel,classifier=prediction,model='fake')
        self.assertTrue(result['cancelled'])
        self.assertEqual(e.all_items(),[])
        self.assertTrue(source.exists())
    def test_group_trash_local_and_external_restore(self):
        source=self.photo()
        self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots')
        result=e.trash_group(plan,recycler=self.recycler)
        self.assertEqual(result['trashed'],1,result)
        self.assertFalse(source.exists())
        self.assertEqual(e.all_items()[0]['state'],'trashed')
        self.assertEqual(e.sorting.load_photos(1),[])
        (self.temp/'fake_bin'/source.name).rename(source)
        e.reconcile_pending()
        self.assertEqual(e.all_items()[0]['state'],'active')
        self.assertEqual(len(e.sorting.load_photos(1)),1)
    def test_modified_file_not_trashed(self):
        source=self.photo()
        self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots')
        source.write_bytes(b'changed')
        result=e.trash_group(plan,recycler=self.recycler)
        self.assertEqual(result['failed'],1)
        self.assertTrue(source.exists())
        self.assertEqual(e.all_items()[0]['state'],'active')
    def test_group_changed_after_confirmation_is_rejected(self):
        source=self.photo()
        self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots')
        e.assign_group(e.all_items(),'people')
        result=e.trash_group(plan,recycler=self.recycler)
        self.assertEqual(result['failed'],1)
        self.assertTrue(source.exists())
    def test_local_recycle_failure_reconciles_without_retry_delete(self):
        source=self.photo()
        self.analyze()
        def refused(path):raise OSError('Recycle unavailable')
        result=e.trash_group(e.trash_plan(e.all_items(),'screenshots'),recycler=refused)
        self.assertEqual(result['failed'],1)
        self.assertEqual(e.all_items()[0]['state'],'pending_trash')
        self.assertTrue(source.exists())
        e.reconcile_pending()
        self.assertEqual(e.all_items()[0]['state'],'active')
    def test_multigroup_warning(self):
        self.photo()
        self.analyze()
        e.assign_group(e.all_items(),'family')
        plan=e.trash_plan(e.all_items(),'family')
        self.assertEqual(plan['other_groups'],{'people':1})
    def test_drive_uses_trash_update_and_hides_other_references(self):
        service=TrashDrive()
        row=self.drive_item(service)
        alias=copy.deepcopy(row)
        alias['uid']='drive:3:photo'
        alias['payload']['archive_id']=3
        e.save_item(alias)
        plan=e.trash_plan(e.all_items(),'screenshots')
        self.assertEqual(len(plan['rows']),1)
        result=e.trash_group(plan,service=service)
        self.assertEqual(result['trashed'],1,result)
        self.assertEqual(service.trash_calls,1)
        self.assertTrue(all(r['state']=='trashed' for r in e.all_items()))
    def test_ambiguous_drive_response_recovered_without_second_trash(self):
        service=TrashDrive();service.fail_after_trash=True
        self.drive_item(service)
        result=e.trash_group(e.trash_plan(e.all_items(),'screenshots'),service=service)
        self.assertTrue(result['cancelled'])
        self.assertEqual(e.all_items()[0]['state'],'pending_trash')
        e.reconcile_pending(service=service)
        self.assertEqual(e.all_items()[0]['state'],'trashed')
        self.assertEqual(service.trash_calls,1)
    def test_changed_drive_file_skipped(self):
        service=TrashDrive()
        self.drive_item(service)
        plan=e.trash_plan(e.all_items(),'screenshots')
        service.nodes['photo']['modifiedTime']='new'
        result=e.trash_group(plan,service=service)
        self.assertEqual(result['failed'],1)
        self.assertEqual(service.trash_calls,0)
    def test_category_filing_and_group_paths_stay_in_sync(self):
        source=self.photo()
        self.analyze()
        e.assign_group(e.all_items(),'family')
        plan=e.sorting.build_plan(1)
        self.assertEqual(plan['rows'][0]['content_group'],'Ailem')
        result=self.case.apply(plan)
        self.assertEqual(result['moved'],1,result)
        target=Path(plan['rows'][0]['target'])
        self.assertIn('/Ailem/2024/Haziran/',str(target).replace('\\','/'))
        self.assertEqual(e.all_items()[0]['payload']['source'],str(target))
        self.assertEqual(e.local_stamp(e.all_items()[0]['payload']),e.all_items()[0]['stamp'])
        restored=e.sorting.undo_run(result['journal'])
        self.assertEqual(restored['restored'],1)
        self.assertEqual(e.all_items()[0]['payload']['source'],str(source))
    def test_person_groups_keep_year_month_event_layout(self):
        self.photo()
        self.analyze()
        for code,name in [('self','Kendim'),('spouse','Eşim'),('couple','Eşimle'),('family','Ailem'),('friends','Arkadaşlar')]:
            e.assign_group(e.all_items(),code)
            saved=e.all_items()[0]
            self.assertTrue(saved['reviewed'])
            self.assertIn('people',saved['labels'])
            row=e.sorting.build_plan(1)['rows'][0]
            self.assertEqual(row['content_group'],name)
            self.assertTrue(row['relative'].startswith(name+'/2024/Haziran/'),row['relative'])
            self.assertNotIn(code,e.AUTO_GROUPS)
    def test_model_groups_need_approval_in_filing_plan(self):
        self.photo()
        self.analyze()
        row=e.sorting.build_plan(1)['rows'][0]
        self.assertEqual(row['status'],'Öneri')
        self.assertFalse(row['selected'])
    def test_unverified_review_item_cannot_be_trashed(self):
        source=self.case.local(content=b'not-an-image')
        result=self.analyze()
        self.assertEqual(result['failed'],1)
        row=e.all_items()[0]
        self.assertEqual(row['label'],'review')
        result=e.trash_group(e.trash_plan([row],'review'),recycler=self.recycler)
        self.assertEqual(result['failed'],1)
        self.assertTrue(source.exists())
    def test_safe_app_trash_fallback_and_restore(self):
        source=self.photo()
        original=source.read_bytes()
        self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots')
        plan['allow_local_quarantine']=True
        def refused(path):raise OSError('Native recycle unavailable')
        result=e.trash_group(plan,recycler=refused)
        self.assertEqual(result['trashed'],1,result)
        self.assertFalse(source.exists())
        receipt=next(x['receipt'] for x in e.sorting.read_journal(result['journal']) if x['type']=='trashed')
        self.assertTrue(Path(receipt).is_relative_to(self.case.root/e.LOCAL_TRASH))
        restored=e.restore_run(result['journal'])
        self.assertEqual(restored['restored'],1,restored)
        self.assertEqual(source.read_bytes(),original)
        self.assertEqual(e.restore_run(result['journal'])['restored'],0)
    def test_restore_does_not_overwrite_replacement(self):
        source=self.photo()
        self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots');plan['allow_local_quarantine']=True
        def refused(path):raise OSError('no recycle')
        result=e.trash_group(plan,recycler=refused)
        source.write_bytes(b'new file at old location')
        restored=e.restore_run(result['journal'])
        self.assertEqual(restored['failed'],1)
        self.assertEqual(source.read_bytes(),b'new file at old location')
    def test_fast_local_trash_skips_shell_and_restores(self):
        source=self.photo();original=source.read_bytes();self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots')
        plan.update(allow_local_quarantine=True,prefer_local_quarantine=True)
        with patch.object(e,'recycle_local',side_effect=AssertionError('Unnecessary shell call')):
            result=e.trash_group(plan)
        self.assertEqual(result['trashed'],1,result)
        self.assertFalse(source.exists())
        self.assertEqual(e.all_items()[0]['state'],'trashed')
        self.assertEqual(e.restore_run(result['journal'])['restored'],1)
        self.assertEqual(source.read_bytes(),original)
    def test_fast_trash_requires_permission_and_guards_changes(self):
        source=self.photo();self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots');plan['prefer_local_quarantine']=True
        with self.assertRaises(ValueError): e.trash_group(plan)
        self.assertTrue(source.exists())
        plan['allow_local_quarantine']=True
        source.write_bytes(b'changed')
        result=e.trash_group(plan)
        self.assertEqual(result['trashed'],0)
        self.assertEqual(result['failed'],1)
        self.assertTrue(source.exists())
    def test_drive_update_confirmation_saves_one_request(self):
        service=TrashDrive();self.drive_item(service)
        with patch.object(service,'get',wraps=service.get) as get:
            result=e.trash_group(e.trash_plan(e.all_items(),'screenshots'),service=service)
        self.assertEqual(result['trashed'],1,result)
        self.assertEqual(get.call_count,1) # preflight; update itself confirms trashed=True
    def test_drive_incomplete_response_still_checks_status(self):
        from tests.integration.test_sorting import Request
        service=TrashDrive();self.drive_item(service)
        original=service.update
        def update(**kwargs):
            request=original(**kwargs)
            def execute(): request.execute();return {'id':'photo'}
            return Request(execute)
        with patch.object(service,'update',side_effect=update),patch.object(service,'get',wraps=service.get) as get:
            result=e.trash_group(e.trash_plan(e.all_items(),'screenshots'),service=service)
        self.assertEqual(result['trashed'],1,result)
        self.assertEqual(get.call_count,2)
    def test_drive_restore_uses_untrash(self):
        service=TrashDrive()
        self.drive_item(service)
        result=e.trash_group(e.trash_plan(e.all_items(),'screenshots'),service=service)
        restored=e.restore_run(result['journal'],service=service)
        self.assertEqual(restored['restored'],1,restored)
        self.assertFalse(service.nodes['photo']['trashed'])
        self.assertEqual(e.all_items()[0]['state'],'active')
    def test_scanner_ignores_app_trash(self):
        from mizansen.scanner import scan_archive
        source=self.photo()
        self.analyze()
        plan=e.trash_plan(e.all_items(),'screenshots');plan['allow_local_quarantine']=True
        def refused(path):raise OSError('no recycle')
        e.trash_group(plan,recycler=refused)
        # Scanner expects the availability columns from normal initialization.
        with sqlite3.connect(self.case.db) as db:
            db.execute("ALTER TABLE media ADD COLUMN availability TEXT NOT NULL DEFAULT 'available'")
            db.execute('ALTER TABLE media ADD COLUMN seen_run TEXT')
        count,*_=scan_archive(1,str(self.case.root))
        self.assertEqual(count,0)
        with sqlite3.connect(self.case.db) as db:
            self.assertFalse(any(e.LOCAL_TRASH in r[0] for r in db.execute('SELECT path FROM media')))


if __name__=='__main__':unittest.main(verbosity=2)
