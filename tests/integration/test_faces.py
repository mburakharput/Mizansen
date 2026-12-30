import json
import threading
import unittest
from unittest.mock import patch
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from mizansen import faces as f
from tests.integration.test_content_groups import ContentTests,e

def face(vector,small=False): return {'vector':vector,'small':small}
def sample(person,role,vector): return {'person':person,'role':role,'vector':json.dumps(vector)}

class MatchTests(unittest.TestCase):
    def setUp(self):
        self.samples=[sample('self','self',[1,0,0]),sample('spouse','spouse',[0,1,0])]
    def test_self_partner_together(self):
        for vectors,label in [([[1,0,0]],'self'),([[0,1,0]],'spouse'),([[1,0,0],[0,1,0]],'couple')]:
            self.assertEqual(f.match([face(v) for v in vectors],self.samples)[0],label)
    def test_unknown_bystander_prevents_couple(self):
        self.assertEqual(f.match([face([1,0,0]),face([0,0,1])],self.samples)[0],'other_people')
    def test_ambiguous_and_small_review(self):
        self.assertEqual(f.match([face([.707,.707,0])],self.samples)[0],'review')
        self.assertEqual(f.match([face([1,0,0],True)],self.samples)[0],'review')
        self.assertIsNone(f.match([],self.samples))
    def test_family_and_friends(self):
        for role in ('family','friends'):
            samples=self.samples+[sample('new',role,[0,0,1])]
            self.assertEqual(f.match([face([1,0,0]),face([0,0,1])],samples)[0],role)

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.case=ContentTests();self.case.setUp()
        self.previous=f.DB;f.DB=self.case.temp/'faces.db'
        self.path=self.case.photo()
        self.case.analyze()
        item=e.all_items()[0];item.update(label='people',labels=['people'],reviewed=False);e.save_item(item)
        with patch.object(f,'extract',return_value=[face([1,0,0])]):
            self.assertEqual(f.enroll(1,'self','self',[self.path])['added'],1)
    def tearDown(self):
        f.DB=self.previous;self.case.tearDown()
    def test_enrollment_isolated_and_rejects_multiple(self):
        self.assertEqual(f.profiles(2),[])
        with patch.object(f,'extract',return_value=[face([1,0,0]),face([0,1,0])]):
            result=f.enroll(1,'spouse','spouse',[self.path])
            self.assertEqual(result['added'],0)
            self.assertTrue(result['errors'])
    def test_cross_identity_sample_rejected(self):
        with patch.object(f,'extract',return_value=[face([1,0,0])]):
            result=f.enroll(1,'spouse','spouse',[self.path])
            self.assertEqual(result['added'],0)
            self.assertTrue(result['errors'])
    def test_match_cached_and_plan_needs_approval(self):
        with patch.object(f,'extract',return_value=[face([1,0,0])]) as extract:
            result=f.identify(1)
            self.assertEqual(result['matched'],1,result)
            self.assertEqual(extract.call_count,1)
        row=e.all_items()[0]
        self.assertEqual(row['label'],'self')
        self.assertFalse(row['reviewed'])
        plan=e.sorting.build_plan(1)['rows'][0]
        self.assertTrue(plan['relative'].startswith('Kendim/2024/Haziran/'))
        self.assertFalse(plan['selected'])
        with patch.object(f,'extract',side_effect=AssertionError('Cache ignored')):
            self.assertEqual(f.identify(1)['matched'],1)
        f.forget(1,'self')
        f.identify(1)
        self.assertEqual(e.all_items()[0]['label'],'review')
    def test_manual_and_cancel_preserved(self):
        e.assign_group(e.all_items(),'family')
        with patch.object(f,'extract',side_effect=AssertionError('Manual assignment replaced')):
            self.assertEqual(f.identify(1)['matched'],0)
        row=e.all_items()[0];row.update(reviewed=False,label='people');e.save_item(row)
        cancel=threading.Event();cancel.set()
        self.assertTrue(f.identify(1,cancel)['cancelled'])
        self.assertEqual(e.all_items()[0]['label'],'people')
    def test_cached_changed_source_rejected(self):
        with patch.object(f,'extract',return_value=[face([1,0,0])]): f.identify(1)
        self.path.write_bytes(b'changed')
        result=f.identify(1)
        self.assertEqual(result['matched'],0)
        self.assertTrue(result['errors'])
    def test_resolved_people_not_repeated_in_people_group(self):
        self.assertEqual(len(e.group_members(e.all_items(),'people')),1)
        with patch.object(f,'extract',return_value=[face([1,0,0])]): f.identify(1)
        self.assertEqual(e.group_members(e.all_items(),'people'),[])
        self.assertEqual(len(e.group_members(e.all_items(),'self')),1)
        e.assign_group(e.all_items(),'family')
        self.assertEqual(e.group_members(e.all_items(),'people'),[])
        self.assertEqual(len(e.group_members(e.all_items(),'family')),1)
    def test_no_detectable_face_goes_to_review(self):
        with patch.object(f,'extract',return_value=[]): result=f.identify(1)
        self.assertEqual(result['matched'],1,result)
        self.assertEqual(e.all_items()[0]['label'],'review')
        self.assertEqual(e.group_members(e.all_items(),'people'),[])
    def test_general_people_approval_can_be_refined(self):
        e.assign_group(e.all_items(),'people')
        with patch.object(f,'extract',return_value=[face([1,0,0])]): result=f.identify(1)
        self.assertEqual(result['matched'],1,result)
        self.assertEqual(e.all_items()[0]['label'],'self')
        self.assertFalse(e.all_items()[0]['reviewed'])
    def test_new_content_automatically_matched_and_cached(self):
        from mizansen.face_ui import analyze_contents
        self.case.photo(name='IMG_20240615_120001.jpg')
        with patch.object(e,'ensure_model',return_value='fake'),patch.object(e,'classify',return_value=('people',.9,'Portrait')),patch.object(f,'extract',return_value=[face([1,0,0])]):
            result=analyze_contents(1,threading.Event(),None)
        self.assertEqual(result['analyzed'],1)
        self.assertEqual(result['faces']['matched'],2)
        with patch.object(e,'ensure_model',return_value='fake'),patch.object(e,'classify',side_effect=AssertionError('Content cache ignored')),patch.object(f,'extract',side_effect=AssertionError('Face cache ignored')):
            result=analyze_contents(1,threading.Event(),None)
        self.assertEqual(result['cached'],2)
        self.assertEqual(result['faces']['matched'],2)
    def test_drive_stamp_change_cannot_reuse_face_cache(self):
        from tests.integration.test_content_groups import TrashDrive
        service=TrashDrive()
        item=self.case.drive_item(service)
        item.update(label='people',labels=['people']);e.save_item(item)
        with patch.object(f,'extract',return_value=[face([0,1,0])]):
            f.enroll(2,'spouse','spouse',[self.path])
        with patch.object(f,'image_bytes',return_value=self.path.read_bytes()),patch.object(f,'extract',return_value=[face([0,1,0])]):
            result=f.identify(2,service=service)
        self.assertEqual(result['matched'],1,result)
        service.nodes['photo']['modifiedTime']='changed'
        with patch.object(f,'extract',side_effect=AssertionError('Invalid cache read')):
            result=f.identify(2,service=service)
        self.assertEqual(result['matched'],0)
        self.assertTrue(result['errors'])

if __name__=='__main__': unittest.main()
