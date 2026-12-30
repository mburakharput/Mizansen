import tempfile
import time
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

from mizansen.auto_sorter import apply_auto_plan, build_auto_plan, format_bytes, undo_journal
from mizansen.quick_sort_page import load_quick_sort_prefs, save_quick_sort_prefs
from mizansen.duplicate_cleanup import find_exact_duplicates
from mizansen.event_clustering import assign_trip_labels
from mizansen.face_clustering import cluster_faces, rename_cluster_in_plan
from mizansen.location import (
    _dms_to_decimal,
    _format_nominatim_address,
    coord_bucket,
    offline_place_label,
    parse_iso6709_location,
    resolve_place,
)
from mizansen.watch_folder import WatchFolderMonitor


class LocationTests(unittest.TestCase):
    def test_dms_to_decimal_hemispheres(self):
        self.assertAlmostEqual(_dms_to_decimal((41, 0, 36), 'N'), 41.01, places=4)
        self.assertAlmostEqual(_dms_to_decimal((28, 58, 48), 'E'), 28.98, places=4)
        self.assertAlmostEqual(_dms_to_decimal((33, 52, 8), 'S'), -33.868889, places=4)
        self.assertAlmostEqual(_dms_to_decimal((74, 0, 21), 'W'), -74.005833, places=4)

    def test_parse_iso6709_video_location(self):
        self.assertEqual(parse_iso6709_location('+41.0082+028.9784/'), (41.0082, 28.9784))
        self.assertEqual(parse_iso6709_location('-33.8688+151.2093+019.0/'), (-33.8688, 151.2093))
        self.assertIsNone(parse_iso6709_location('invalid'))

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

    def test_duplicate_auto_delete_and_separate_and_blur(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            incoming = root / 'in'
            dest = root / 'out'
            jdir = root / 'journals'
            incoming.mkdir()

            orig = incoming / 'a.jpg'
            dup = incoming / 'b_copy.jpg'
            blurry = incoming / 'blur.jpg'
            orig.write_bytes(b'IDENTICAL-BYTES')
            dup.write_bytes(b'IDENTICAL-BYTES')
            blurry.write_bytes(b'BLURRY-BYTES')

            keepers, dups = find_exact_duplicates([orig, dup, blurry])
            self.assertEqual(len(keepers), 2)
            self.assertEqual(len(dups), 1)

            with patch('mizansen.auto_sorter.extract_exif_metadata', return_value={'capture_date': datetime(2025, 2, 10), 'date_source': 'EXIF', 'gps': None}):
                # Separate mode puts dup into _Kopyalar and blurry into _İnceleme
                sep_plan = build_auto_plan(
                    [incoming],
                    dest,
                    duplicate_mode='separate',
                    separate_blurry=True,
                    blur_checker=lambda p: Path(p).name == 'blur.jpg',
                )
                rels = {Path(i['source']).name: i['relative'] for i in sep_plan['items']}
                self.assertEqual(rels['b_copy.jpg'], '_Kopyalar/b_copy.jpg')
                self.assertEqual(rels['blur.jpg'], '_İnceleme/blur.jpg')

                # Delete mode removes exact duplicate safely (safe_trash fallback when use_recycle_bin=False)
                del_plan = build_auto_plan([incoming], dest, duplicate_mode='delete')
                self.assertEqual(del_plan['summary']['to_delete'], 1)
                applied = apply_auto_plan(del_plan, journal_dir=jdir, use_recycle_bin=False)
                self.assertEqual(applied['deleted'], 1)
                self.assertEqual(applied['saved_bytes'], len(b'IDENTICAL-BYTES'))
                self.assertEqual(format_bytes(1536), '1.5 KB')
                self.assertEqual(applied['moved'], 2)
                self.assertFalse(dup.exists())

                undone = undo_journal(applied['journal_path'])
                self.assertEqual(undone['restored'], 3)
                self.assertTrue(dup.is_file())

    def test_trip_event_clustering(self):
        records = [
            {'source': '1.jpg', 'place': 'Antalya - Kaş', 'date': date(2024, 7, 12)},
            {'source': '2.jpg', 'place': 'Antalya - Kaş', 'date': date(2024, 7, 14)},
            {'source': '3.jpg', 'place': 'Antalya - Kaş', 'date': date(2024, 7, 16)},
            {'source': '4.jpg', 'place': 'Antalya - Kaş', 'date': date(2024, 8, 25)},
        ]
        labels = assign_trip_labels(records, max_gap_days=2, min_photos=3)
        self.assertEqual(labels['1.jpg'], 'Antalya - Kaş (12-16 Tem)')
        self.assertEqual(labels['3.jpg'], 'Antalya - Kaş (12-16 Tem)')
        self.assertEqual(labels['4.jpg'], 'Antalya - Kaş')

    def test_unsupervised_face_clustering_and_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1 = root / 'p1.jpg'
            p2 = root / 'p2.jpg'
            p3 = root / 'p3.jpg'
            p4 = root / 'p4.jpg'
            for p in (p1, p2, p3, p4):
                p.write_bytes(b'img')

            vectors = {
                str(p1): [{'vector': [1.0, 0.0, 0.0]}],
                str(p2): [{'vector': [0.98, 0.05, 0.0]}],
                str(p3): [{'vector': [0.0, 1.0, 0.0]}],
                str(p4): [],
            }
            assignments, info = cluster_faces([p1, p2, p3, p4], lambda p: vectors[str(p)])
            self.assertEqual(assignments[str(p1)], 'Kişi 1')
            self.assertEqual(assignments[str(p2)], 'Kişi 1')
            self.assertEqual(assignments[str(p3)], 'Kişi 2')
            self.assertEqual(assignments[str(p4)], 'Diğer Kişiler')
            self.assertEqual(info[0]['label'], 'Kişi 1')
            self.assertEqual(info[0]['count'], 2)

            with patch('mizansen.auto_sorter.extract_exif_metadata', return_value={'capture_date': datetime(2025, 3, 5), 'date_source': 'EXIF', 'gps': None}):
                plan = build_auto_plan(
                    [p1, p2, p3, p4],
                    root / 'out',
                    mode='people_cluster',
                    face_extractor=lambda p: vectors[str(p)],
                )
            changed = rename_cluster_in_plan(plan, 'Kişi 1', 'Ali')
            self.assertEqual(changed, 2)
            rels = {i['source']: i['relative'] for i in plan['items']}
            self.assertEqual(rels[str(p1)], 'Ali/2025/Mart/p1.jpg')

    def test_watch_folder_monitor(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox = Path(tmp)
            old = inbox / 'old.jpg'
            old.write_bytes(b'old')
            mon = WatchFolderMonitor(inbox, settle_seconds=0.05)
            mon.seed_existing()
            self.assertEqual(mon.poll(), [])

            new = inbox / 'new.jpg'
            new.write_bytes(b'new-photo')
            self.assertEqual(mon.poll(), [])  # first sighting starts settle timer
            time.sleep(0.08)
            ready = mon.poll()
            self.assertEqual([p.name for p in ready], ['new.jpg'])
            self.assertEqual(mon.poll(), [])  # never emitted twice

    def test_quick_sort_prefs_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'prefs.json'
            save_quick_sort_prefs({'mode': 'people_cluster', 'duplicate_mode': 'delete'}, path=p)
            self.assertEqual(load_quick_sort_prefs(path=p), {'mode': 'people_cluster', 'duplicate_mode': 'delete'})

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
