import copy
import json
import os
import sqlite3
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mizansen import sorting_engine as e


class Request:
    def __init__(self,fn):self.fn=fn
    def execute(self):return self.fn()


class FakeDrive:
    def __init__(self):
        self.nodes={'root':dict(id='root',name='Arşiv',mimeType='application/vnd.google-apps.folder',parents=[]),
                    'event':dict(id='event',name='Düğün',mimeType='application/vnd.google-apps.folder',parents=['root']),
                    'photo':dict(id='photo',name='IMG_20240615.jpg',mimeType='image/jpeg',parents=['event'],size='8',modifiedTime='2024-06-15T12:00:00Z',md5Checksum='checksum')}
        self.counter=0
        self.fail_after_move=False
    def files(self):return self
    def get(self,fileId,**kw):return Request(lambda:copy.deepcopy(self.nodes[fileId]))
    def list(self,q,**kw):
        import re
        parent=re.match("'([^']+)'",q)[1]
        name=q.split('name = ',1)[1].rsplit(' and trashed',1)[0][1:-1].replace("\\'","'").replace('\\\\','\\')
        return Request(lambda:{'files':[copy.deepcopy(n) for n in self.nodes.values() if parent in n.get('parents',[]) and n['name']==name]})
    def create(self,body,**kw):
        def run():
            self.counter+=1
            uid='created-'+str(self.counter)
            self.nodes[uid]=dict(body,id=uid)
            return {'id':uid}
        return Request(run)
    def update(self,fileId,body,addParents,removeParents,**kw):
        def run():
            n=self.nodes[fileId]
            n.update(body)
            n['parents']=[p for p in n['parents'] if p!=removeParents]+[addParents]
            if self.fail_after_move:
                self.fail_after_move=False
                raise RuntimeError('Connection lost after server move')
            return copy.deepcopy(n)
        return Request(run)


class SortingTests(unittest.TestCase):
    def setUp(self):
        import uuid
        self.temp=Path(__file__).parent/'qa_data'/('sorting_'+uuid.uuid4().hex)
        self.temp.mkdir(parents=True)
        self.root=self.temp/'archive'
        self.root.mkdir()
        self.db=self.temp/'test.db'
        self.previous_db=e.database.DB_PATH
        e.database.DB_PATH=self.db
        with sqlite3.connect(self.db) as db:
            db.executescript('''CREATE TABLE archives(id INTEGER PRIMARY KEY,name TEXT,kind TEXT,location TEXT);
            CREATE TABLE media(id INTEGER PRIMARY KEY,archive_id INTEGER,path TEXT,filename TEXT,media_type TEXT,size INTEGER,capture_date TEXT,date_source TEXT,UNIQUE(archive_id,path));
            CREATE TABLE drive_folders(archive_id INTEGER,drive_id TEXT,name TEXT,parent_id TEXT,full_path TEXT,PRIMARY KEY(archive_id,drive_id));
            CREATE TABLE archive_settings(archive_id INTEGER,root_folder_id TEXT);
            CREATE TABLE drive_media(archive_id INTEGER,drive_id TEXT,name TEXT,parent_id TEXT,folder_path TEXT,capture_time TEXT,size INTEGER,modified_time TEXT,mime_type TEXT,PRIMARY KEY(archive_id,drive_id));
            CREATE TABLE date_reviews(archive_id INTEGER,drive_id TEXT,approved_date TEXT,reviewed_at TEXT,PRIMARY KEY(archive_id,drive_id));
            CREATE TABLE year_reviews(archive_id INTEGER,drive_id TEXT,approved_year INTEGER,PRIMARY KEY(archive_id,drive_id));''')
            db.execute('INSERT INTO archives VALUES(1,?,?,?)',('Disk','local',str(self.root)))
            db.execute("INSERT INTO archives VALUES(2,'Drive','google_drive','Drive')")
            db.execute("INSERT INTO archive_settings VALUES(2,'root')")
            db.execute("INSERT INTO drive_folders VALUES(2,'root','Arşiv',NULL,'Arşiv')")
            db.execute("INSERT INTO drive_folders VALUES(2,'event','Düğün','root','Arşiv/Düğün')")
            db.execute("INSERT INTO drive_media VALUES(2,'photo','IMG_20240615.jpg','event','Arşiv/Düğün','2024-06-15T12:00:00',8,'2024-06-15T12:00:00Z','image/jpeg')")
    def tearDown(self):e.database.DB_PATH=self.previous_db
    def local(self,name='IMG_20240615.jpg',folder='Düğün',date='2024-06-15',origin='EXIF',content=b'original-photo'):
        p=self.root/folder/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(content)
        with sqlite3.connect(self.db) as db:
            db.execute('INSERT INTO media(archive_id,path,filename,media_type,size,capture_date,date_source) VALUES(1,?,?,\'Fotoğraf\',?,?,?)',(str(p),name,len(content),date,origin))
        return p
    def apply(self,plan,**kw):return e.execute_plan(plan,report_dir=self.temp/'reports',**kw)
    def test_local_move_catalog_and_undo(self):
        source=self.local()
        plan=e.build_plan(1)
        row=plan['rows'][0]
        target=self.root/'2024'/'Haziran'/'Düğün'/source.name
        self.assertEqual(row['target'],str(target))
        result=self.apply(plan)
        self.assertEqual((result['moved'],result['failed']),(1,0))
        self.assertFalse(source.exists())
        self.assertEqual(target.read_bytes(),b'original-photo')
        self.assertTrue(Path(result['journal']).with_suffix('.db').exists())
        self.assertEqual(e.build_plan(1)['rows'][0]['status'],'Zaten düzenli')
        undone=e.undo_run(result['journal'])
        self.assertEqual(undone['restored'],1)
        self.assertTrue(source.exists())
        self.assertFalse(target.exists())
        self.assertEqual(e.undo_run(result['journal'])['restored'],0)
    def test_mtime_not_capture_and_manual_date(self):
        source=self.local(name='unknown.jpg',date='2024-06-15',origin='Dosya değişiklik tarihi')
        plan=e.build_plan(1)
        row=plan['rows'][0]
        self.assertEqual(row['status'],'Belirsiz')
        self.assertFalse(row['selected'])
        e.approve_date(row,'2020-03-04')
        result=self.apply(plan)
        self.assertEqual(result['moved'],1)
        self.assertIn('/2020/Mart/',row['target'].replace('\\','/'))
        self.assertEqual(e.build_plan(1)['rows'][0]['status'],'Zaten düzenli')
        e.undo_run(result['journal'])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('SELECT date_source FROM media').fetchone()[0],'Dosya değişiklik tarihi')
    def test_conflicts_excluded_and_validated(self):
        self.local(date='2023-06-15')
        plan=e.build_plan(1)
        self.assertEqual(plan['rows'][0]['status'],'Çelişkili')
        self.assertFalse(plan['rows'][0]['selected'])
        plan['rows'][0]['selected']=True
        with self.assertRaises(ValueError):self.apply(plan)
        with self.assertRaises(ValueError):e.approve_date(plan['rows'][0],'2024-02-30')
    def test_collision_no_overwrite(self):
        source=self.local()
        plan=e.build_plan(1)
        target=Path(plan['rows'][0]['target'])
        target.parent.mkdir(parents=True)
        target.write_bytes(b'keep-existing')
        result=self.apply(plan)
        self.assertEqual(result['failed'],1)
        self.assertEqual(target.read_bytes(),b'keep-existing')
        self.assertTrue(source.exists())
    def test_source_change_rejected(self):
        source=self.local()
        plan=e.build_plan(1)
        source.write_bytes(b'new-photo-content')
        self.assertEqual(self.apply(plan)['failed'],1)
        self.assertTrue(source.exists())
    def test_duplicate_names_get_stable_distinct_targets(self):
        self.local(folder='A/Düğün')
        self.local(folder='B/Düğün',content=b'other-photo')
        plan=e.build_plan(1)
        self.assertEqual(len(set(r['target'].casefold() for r in plan['rows'])),2)
        result=self.apply(plan)
        self.assertEqual(result['moved'],2)
        self.assertEqual(e.undo_run(result['journal'])['restored'],2)
    def test_cancel_and_changed_target_guard(self):
        source=self.local()
        event=threading.Event();event.set()
        result=self.apply(e.build_plan(1),cancel=event)
        self.assertEqual(result['moved'],0)
        self.assertTrue(result['cancelled'])
        plan=e.build_plan(1)
        result=self.apply(plan)
        Path(plan['rows'][0]['target']).write_bytes(b'edited')
        undone=e.undo_run(result['journal'])
        self.assertEqual(undone['failed'],1)
        self.assertFalse(source.exists())
    def test_path_escape_and_reserved_names(self):
        self.local()
        row=e.build_plan(1)['rows'][0]
        row['relative']='../../outside.jpg'
        with self.assertRaises(ValueError):e.local_paths(row)
        self.assertEqual(e.safe_name('CON'),'_CON')
        self.assertNotIn('/',e.safe_name('../unsafe/name'))
    def test_drive_move_database_and_undo(self):
        service=FakeDrive()
        plan=e.build_plan(2)
        result=self.apply(plan,service=service)
        self.assertEqual((result['moved'],result['failed']),(1,0),result)
        self.assertNotEqual(service.nodes['photo']['parents'],['event'])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('SELECT folder_path FROM drive_media').fetchone()[0],'Arşiv/2024/Haziran/Düğün')
        undone=e.undo_run(result['journal'],service=service)
        self.assertEqual(undone['restored'],1,undone)
        self.assertEqual(service.nodes['photo']['parents'],['event'])
    def test_drive_plan_change_and_ambiguous_folder(self):
        service=FakeDrive()
        plan=e.build_plan(2)
        service.nodes['photo']['modifiedTime']='changed'
        self.assertEqual(self.apply(plan,service=service)['failed'],1)
        self.assertEqual(service.nodes['photo']['parents'],['event'])
    def test_drive_uncertain_response_recovered_from_intent(self):
        service=FakeDrive();service.fail_after_move=True
        result=self.apply(e.build_plan(2),service=service)
        self.assertEqual(result['failed'],1)
        self.assertNotEqual(service.nodes['photo']['parents'],['event'])
        undone=e.undo_run(result['journal'],service=service)
        self.assertEqual(undone['restored'],1,undone)
        self.assertEqual(service.nodes['photo']['parents'],['event'])
    def test_approved_date_overrides_conflict(self):
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO date_reviews VALUES(2,'photo','2020-01-02','original')")
        row=e.build_plan(2)['rows'][0]
        self.assertEqual((row['chosen_date'],row['status']),('2020-01-02','Hazır'))
    def test_year_only_not_automatic(self):
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO year_reviews VALUES(2,'photo',2020)")
        row=e.build_plan(2)['rows'][0]
        self.assertEqual(row['status'],'İncele')
        self.assertFalse(row['selected'])
    def test_drive_duplicate_folder_rejected(self):
        service=FakeDrive()
        service.nodes['a']=dict(id='a',name='2024',mimeType='application/vnd.google-apps.folder',parents=['root'])
        service.nodes['b']=dict(id='b',name='2024',mimeType='application/vnd.google-apps.folder',parents=['root'])
        result=self.apply(e.build_plan(2),service=service)
        self.assertEqual(result['failed'],1)
        self.assertEqual(service.nodes['photo']['parents'],['event'])
    def test_truncated_final_journal_line_recovery(self):
        self.local()
        result=self.apply(e.build_plan(1))
        with Path(result['journal']).open('a',encoding='utf-8') as f:
            f.write('{"type":')
        restored=e.undo_run(result['journal'])
        self.assertEqual(restored['restored'],1,restored)
        self.assertEqual(e.undo_run(result['journal'])['restored'],0)
    def test_manual_drive_date_roundtrip(self):
        service=FakeDrive()
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO date_reviews VALUES(2,'photo','2020-01-02','original-time')")
        plan=e.build_plan(2)
        e.approve_date(plan['rows'][0],'2021-02-03')
        result=self.apply(plan,service=service)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('SELECT approved_date FROM date_reviews').fetchone()[0],'2021-02-03')
        e.undo_run(result['journal'],service=service)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute('SELECT approved_date,reviewed_at FROM date_reviews').fetchone(),('2020-01-02','original-time'))

if __name__=='__main__':unittest.main(verbosity=2)
