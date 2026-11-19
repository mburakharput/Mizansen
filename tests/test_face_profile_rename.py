"""Synthetic-only tests for confirmed private face reference renaming."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mizansen import faces


class RenamePersonTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.previous=faces.DB
        faces.DB=Path(self.temp.name)/'faces.db'
        with faces.database() as db:
            db.execute("INSERT INTO samples VALUES(?,?,?,?,?)",
                       ('1','family:Ayşe','family','hash-1','[1,0]'))
            db.execute("INSERT INTO samples VALUES(?,?,?,?,?)",
                       ('1','family:Ayşe','family','hash-2','[1,0]'))
            db.execute("INSERT INTO samples VALUES(?,?,?,?,?)",
                       ('1','friends:Deniz','friends','hash-3','[0,1]'))
            db.execute("INSERT INTO samples VALUES(?,?,?,?,?)",
                       ('2','family:Ayşe','family','hash-4','[1,0]'))

    def tearDown(self):
        faces.DB=self.previous
        self.temp.cleanup()

    def test_rename_only_requested_archive(self):
        with patch('mizansen.content_engine.all_items',return_value=[]):
            changed=faces.rename_person(1,'family:Ayşe','Zeynep')
        self.assertEqual(changed,2)
        self.assertEqual(len([s for s in faces.profiles(1) if s['person']=='family:Zeynep']),2)
        self.assertEqual(faces.profiles(2)[0]['person'],'family:Ayşe')

    def test_duplicate_name_is_rejected_without_write(self):
        with self.assertRaises(ValueError):
            faces.rename_person(1,'family:Ayşe','Ayşe:Invalid')

    def test_collision_with_existing_profile_rejected(self):
        with faces.database() as db:
            db.execute("INSERT INTO samples VALUES(?,?,?,?,?)",
                       ('1','family:Zeynep','family','hash-extra','[0,1]'))
        with self.assertRaises(ValueError):
            faces.rename_person(1,'family:Ayşe','Zeynep')
        self.assertEqual(len([s for s in faces.profiles(1) if s['person']=='family:Ayşe']),2)

    def test_same_name_is_no_op(self):
        self.assertEqual(faces.rename_person(1,'family:Ayşe','Ayşe'),0)

    def test_missing_and_unsafe_name_rejected(self):
        for name in ('','A'*61,'Ali\\nVeli','Anne:Zeynep'):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    faces.rename_person(1,'family:Ayşe',name)
        with self.assertRaises(ValueError):
            faces.rename_person(1,'family:DoesNotExist','Yeni')

    def test_unreviewed_automatic_labels_only_are_invalidated(self):
        items=[{'state':'active','reviewed':False,'model':'sface|v1','label':'family','labels':['family'],'confidence':1},
               {'state':'active','reviewed':True,'model':'sface|v1','label':'family','labels':['family'],'confidence':1},
               {'state':'active','reviewed':False,'model':'manual','label':'family','labels':['family'],'confidence':1}]
        saved=[]
        with patch('mizansen.content_engine.all_items',return_value=items),patch('mizansen.content_engine.save_item',side_effect=saved.append):
            faces.rename_person(1,'family:Ayşe','Zeynep')
        self.assertEqual(len(saved),1)
        self.assertEqual(saved[0]['label'],'review')
        self.assertEqual(items[0]['label'],'family')

    def test_fixed_identity_cannot_be_renamed(self):
        with faces.database() as db:
            db.execute("INSERT INTO samples VALUES(?,?,?,?,?)",('1','self','self','hash-x','[1,0]'))
        with self.assertRaises(ValueError):
            faces.rename_person(1,'self','Else')


if __name__=='__main__':
    unittest.main()
