import copy
import json
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mizansen import photo_series as s,faces as f
from test_content_groups import ContentTests,e

def frame(uid,clock,label='review',archive=1,folder='photos',reviewed=False):
    return {'uid':uid,'payload':{'archive_id':archive,'kind':'local','folder':folder,'name':'20250526_'+clock+'.jpg','metadata':''},'label':label,'reviewed':reviewed}
def face(v=(1,0),small=False): return {'vector':list(v),'small':small}

class SeriesTests(unittest.TestCase):
    def setUp(self):
        self.anchor=frame('a','102600','self')
        self.target=frame('b','102633')
        self.saved=[]
        self.save=patch.object(e,'save_item',side_effect=lambda r:self.saved.append(copy.deepcopy(r)))
        self.save.start()
    def tearDown(self): self.save.stop()
    def run_series(self,checked,similarity=1):
        return s.suggest(checked,threading.Event(),embed=lambda item:[1.,0.] if item['uid']=='a' else [similarity,(1-similarity**2)**.5])
    def test_close_scene_recommended_without_approval(self):
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()])]),1)
        self.assertEqual(self.target['label'],'self')
        self.assertFalse(self.target['reviewed'])
        self.assertIn(self.anchor['payload']['name'],self.target['reason'])
        self.assertEqual(self.target['model'],'sface|series-v1')
    def test_not_just_time_or_appearance(self):
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()])],.85),0)
        self.target['payload']['name']='20250526_103000.jpg'
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()])]),0)
    def test_burst_uses_time_and_similarity_together(self):
        self.target['payload']['name']='20250526_102618.jpg'
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()])],.89),1)
        self.target=frame('b','102633')
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()])],.89),0)
    def test_cross_folder_and_archive_blocked(self):
        for key,value in [('folder','another'),('archive_id',2)]:
            target=copy.deepcopy(self.target);target['payload'][key]=value
            self.assertEqual(self.run_series([(target,[]),(self.anchor,[face()])]),0)
    def test_conflicting_people_blocked(self):
        other=frame('c','102640','spouse')
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()]),(other,[face()])]),0)
    def test_multiple_or_incompatible_face_blocked(self):
        for detected in [[face(),face()],[face((0,1))]]:
            self.assertEqual(self.run_series([(self.target,detected),(self.anchor,[face()])]),0)
    def test_compatible_uncertain_face_can_use_series(self):
        self.assertEqual(self.run_series([(self.target,[face((.6,.8))]),(self.anchor,[face()])]),1)
    def test_no_chain(self):
        self.target['payload']['name']='20250526_102730.jpg'
        far=frame('c','102900')
        self.assertEqual(self.run_series([(self.target,[]),(far,[]),(self.anchor,[face()])]),1)
        self.assertEqual(far['label'],'review')
    def test_no_document_or_reviewed_override(self):
        for target in [frame('b','102633','documents'),frame('b','102633',reviewed=True)]:
            self.assertEqual(self.run_series([(target,[]),(self.anchor,[face()])]),0)
    def test_missing_clock_conflict_and_no_mtime_fallback(self):
        for name in ['IMG_20250526.jpg','20250230_102633.jpg']:
            row={'name':name,'modified':'2025-05-26T10:26:33'}
            self.assertIsNone(s.capture_time(row))
        self.assertIsNone(s.capture_time({'name':'20250526_102633.jpg','metadata':'2025:05:27 10:26:33'}))
        self.assertEqual(s.capture_time({'name':'photo.jpg','metadata':'2025:05:26 10:26:33'}).hour,10)
    def test_no_derived_anchor_no_face_anchor_or_couple_inference(self):
        self.anchor['label']='couple'
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face(),face()])]),0)
        self.anchor['label']='self'
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[])]),0)
    def test_cancel_and_missing_embedding(self):
        cancel=threading.Event();cancel.set()
        self.assertEqual(s.suggest([(self.target,[]),(self.anchor,[face()])],cancel,embed=lambda r:[1,0]),0)
        self.assertEqual(s.suggest([(self.target,[]),(self.anchor,[face()])],threading.Event(),embed=lambda r:None),0)
    def test_previous_series_is_not_an_independent_anchor(self):
        self.anchor['model']='sface|series-v1'
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[face()])]),0)
    def test_manual_solo_assignment_is_independent_evidence(self):
        self.anchor['reviewed']=True
        self.anchor['model']='sface|series-v1'
        self.assertEqual(self.run_series([(self.target,[]),(self.anchor,[])]),1)

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.case=ContentTests();self.case.setUp();self.old=f.DB;f.DB=self.case.temp/'faces.db'
    def tearDown(self): f.DB=self.old;self.case.tearDown()
    def test_identify_series_then_cache_and_approved_anchor(self):
        first=self.case.photo(name='20250526_102600.jpg');self.case.photo(name='20250526_102633.jpg')
        self.case.analyze()
        for item in e.all_items():
            item.update(label='people',labels=['people']);e.save_item(item)
        with patch.object(f,'extract',return_value=[face()]): f.enroll(1,'self','self',[first])
        with patch.object(f,'extract',side_effect=[[face()],[]]),patch.object(s,'scene',return_value=[1,0]):
            result=f.identify(1)
        self.assertEqual(result['series'],1,result)
        rows=e.all_items();self.assertEqual([r['label'] for r in rows],['self','self'])
        self.assertFalse(rows[1]['reviewed'])
        self.assertTrue(rows[1]['model'].startswith('sface|series'))
        e.assign_group([rows[0]],'self')
        with patch.object(f,'extract',side_effect=AssertionError('Face cache ignored')),patch.object(s,'scene',return_value=[1,0]):
            result=f.identify(1)
        self.assertEqual(result['series'],1,result)
        self.assertTrue(e.all_items()[0]['reviewed'])
        self.assertFalse(e.all_items()[1]['reviewed'])
        self.assertTrue(first.exists())
    def test_scene_embedding_cached(self):
        import numpy as np
        self.case.photo();self.case.analyze();item=e.all_items()[0]
        with patch('mizansen.fast_vision.get_classifier') as classifier:
            classifier.return_value.embed.return_value=np.array([1.,0.])
            self.assertEqual(s.scene(item).tolist(),[1.,0.])
            self.assertEqual(s.scene(item).tolist(),[1.,0.])
            self.assertEqual(classifier.return_value.embed.call_count,1)

if __name__=='__main__':unittest.main()
