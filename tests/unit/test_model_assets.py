import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from mizansen import model_assets

class ModelAssetsTests(unittest.TestCase):
    def test_shared_model_directory_stays_stable_across_sources(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict('os.environ', {'LOCALAPPDATA': tmp}):
            self.assertEqual(model_assets.persistent_dir(), Path(tmp) / 'Mizansen' / 'models' / 'clip-fast')

    def test_missing_assets_are_reported(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(model_assets, 'persistent_dir', return_value=Path(tmp)):
            with patch.object(model_assets, 'RESOURCE_DIR', Path(tmp)):
                self.assertEqual(set(model_assets.missing_files()), set(model_assets.REQUIRED))

    def test_corrupt_shared_file_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in model_assets.REQUIRED:
                (root / name).write_bytes(name.encode('utf-8'))
            expected = {name: model_assets._sha256(root / name) for name in model_assets.REQUIRED}
            with patch.object(model_assets, 'persistent_dir', return_value=root), \
                 patch.object(model_assets, 'RESOURCE_DIR', root / 'empty'), \
                 patch.object(model_assets, '_manifest_checksums', return_value=expected):
                self.assertEqual(model_assets.missing_files(), [])
                (root / model_assets.REQUIRED[0]).write_bytes(b'corrupted')
                self.assertEqual(model_assets.missing_files(), [model_assets.REQUIRED[0]])

    def test_checksum_helper(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'test.txt'
            target.write_bytes(b'abc')
            self.assertEqual(model_assets._sha256(target), 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')

if __name__ == '__main__':
    unittest.main()
