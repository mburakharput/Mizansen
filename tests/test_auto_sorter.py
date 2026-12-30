import tempfile
import unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch

from mizansen.location import (
    _dms_to_decimal,
    _format_nominatim_address,
    coord_bucket,
    offline_place_label,
    resolve_place,
)
from mizansen.auto_sorter import (
    apply_auto_plan,
    build_auto_plan,
    undo_journal,
)


class LocationTests(unittest.TestCase):
    def test_dms_to_decimal_hemispheres(self):
        self.assertAlmostEqual(_dms_to_decimal((41, 0, 36), 'N'), 41.01, places=4)
        self.assertAlmostEqual(_dms_to_decimal((28, 58, 48), 'E'), 28.98, places=4)
        self.assertAlmostEqual(_dms_to_decimal((33, 52, 8), 'S'), -33.868889, places=4)
        self.assertAlmostEqual(_dms_to_decimal((74, 0, 21), 'W'), -74.005833, places=4)

    def test_format_nominatim_address_turkish_style(self):
        payload = {'address': {'city': 'İstanbul', 'city_district': 'Kadıköy'}}
        self.assertEqual(_format_nominatim_address(payload), 'İstanbul - Kadıköy')
        self.assertEqual(_format_nominatim_address({'address': {'province': 'İzmir'}}), 'İzmir')

    def test_resolve_place_uses_cache_and_offline_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache_db = Path(tmp) / 'loc.db'
            calls = []

            def fake_fetcher(lat, lon, timeout=4.0):
                calls.append((lat, lon))
                return 'İstanbul - Beşiktaş'

            first = resolve_place((41.042, 29.007), online=True, db_path=cache_db, fetcher=fake_fetcher)
            second = resolve_place((41.041, 29.006), online=True, db_path=cache_db, fetcher=fake_fetcher)
            self.assertEqual(first, 'İstanbul - Beşiktaş')
            self.assertEqual(second, 'İstanbul - Beşiktaş')
            self.assertEqual(len(calls), 1)
            self.assertEqual(coord_bucket(41.042, 29.007), '41.04,29.01')

            offline = resolve_place((38.42, 27.14), online=False, db_path=cache_db)
            self.assertEqual(offline, offline_place_label(38.42, 27.14))
            self.assertEqual(resolve_place(None, online=True, db_path=cache_db), 'Konumsuz')


class AutoSorterTests(unittest.TestCase):
    def test_place_time_plan_apply_and_undo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            incoming = root / 'incoming'
            dest = root / 'sorted'
            jdir = root / 'journals'
            cache_db = root / 'loc.db'
            incoming.mkdir()

            p1 = incoming / 'IMG_20240615_120000.jpg'
            p2 = incoming / 'tatil.jpg'
            p1.write_bytes(b'photo1')
            p2.write_bytes(b'photo2')

            meta_map = {
                str(p1): {'capture_date': datetime(2024, 6, 15, 12, 0), 'date_source': 'EXIF', 'gps': (41.01, 28.98)},
                str(p2): {'capture_date': None, 'date_source': '', 'gps': None},
            }

            with patch('mizansen.auto_sorter.extract_exif_metadata', side_effect=lambda p: meta_map[str(p)]):
                plan = build_auto_plan(
                    [incoming],
                    dest,
                    mode='place_time',
                    online_location=True,
                    place_cache_db=cache_db,
                    place_fetcher=lambda lat, lon, timeout=4.0: 'İstanbul - Fatih',
                )

            self.assertEqual(plan['summary']['total'], 2)
            self.assertEqual(plan['summary']['to_move'], 2)
            targets = {Path(i['source']).name: i['relative'] for i in plan['items']}
            self.assertEqual(targets['IMG_20240615_120000.jpg'], '2024/Haziran/İstanbul - Fatih/IMG_20240615_120000.jpg')
            self.assertTrue(targets['tatil.jpg'].endswith('/Konumsuz/tatil.jpg'))

            applied = apply_auto_plan(plan, journal_dir=jdir)
            self.assertEqual(applied['moved'], 2)
            self.assertEqual(applied['errors'], [])
            self.assertFalse(p1.exists())
            self.assertTrue((dest / '2024/Haziran/İstanbul - Fatih/IMG_20240615_120000.jpg').is_file())

            undone = undo_journal(applied['journal_path'])
            self.assertEqual(undone['restored'], 2)
            self.assertEqual(undone['errors'], [])
            self.assertTrue(p1.is_file())
            self.assertTrue(p2.is_file())

    def test_people_mode_and_collision_handling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / 'a'
            b = root / 'b'
            dest = root / 'out'
            a.mkdir()
            b.mkdir()
            f1 = a / 'IMG_20250110_090000.jpg'
            f2 = b / 'IMG_20250110_090000.jpg'
            f1.write_bytes(b'1')
            f2.write_bytes(b'2')

            with patch('mizansen.auto_sorter.extract_exif_metadata', return_value={'capture_date': None, 'date_source': '', 'gps': None}):
                plan = build_auto_plan(
                    [f1, f2],
                    dest,
                    mode='people',
                    face_matcher=lambda p: 'Ayşe' if Path(p).parent.name == 'a' else 'Diğer Kişiler',
                )
            rels = {i['source']: i['relative'] for i in plan['items']}
            self.assertEqual(rels[str(f1)], 'Ayşe/2025/Ocak/IMG_20250110_090000.jpg')
            self.assertEqual(rels[str(f2)], 'Diğer Kişiler/2025/Ocak/IMG_20250110_090000.jpg')

            # Collision inside same target folder gets __1 suffix
            f3 = b / 'dup.jpg'
            f3.write_bytes(b'3')
            existing = dest / 'Ayşe/2025/Ocak/dup.jpg'
            existing.parent.mkdir(parents=True, exist_ok=True)
            existing.write_bytes(b'existing')
            with patch('mizansen.auto_sorter.extract_exif_metadata', return_value={'capture_date': datetime(2025, 1, 10), 'date_source': 'EXIF', 'gps': None}):
                cplan = build_auto_plan([f3], dest, mode='people', face_matcher=lambda _: 'Ayşe')
            self.assertEqual(cplan['items'][0]['relative'], 'Ayşe/2025/Ocak/dup__1.jpg')


if __name__ == '__main__':
    unittest.main()
