import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mizansen.sorting_engine import decide_date
class ArchiveDateScope(unittest.TestCase):
    def test_unrelated_parent_year_does_not_conflict_with_capture_date(self):
        row=dict(kind='local',root='C:/backup/2026/Archive',folder='C:/backup/2026/Archive/Trip',name='IMG_20240615.jpg',metadata='2024-06-15',date_origin='EXIF')
        self.assertEqual(decide_date(row),('2024-06-15','EXIF','Hazır'))
    def test_year_inside_archive_still_requires_review(self):
        row=dict(kind='local',root='C:/backup/Archive',folder='C:/backup/Archive/2023/Trip',name='IMG_20240615.jpg',metadata='2024-06-15',date_origin='EXIF')
        self.assertEqual(decide_date(row)[2],'Çelişkili')
