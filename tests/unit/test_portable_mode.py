import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class PortableModeTests(unittest.TestCase):
    def test_portable_flag_uses_adjacent_data_dir(self):
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            exe_dir = Path(tmp) / 'MizansenPortable'
            exe_dir.mkdir()
            (exe_dir / 'portable.flag').write_text('portable\n', encoding='utf-8')
            profile = Path(tmp) / 'profile'
            profile.mkdir()
            with (
                patch.object(sys, 'frozen', True, create=True),
                patch.object(sys, 'executable', str(exe_dir / 'Mizansen.exe')),
                patch.object(sys, '_MEIPASS', str(exe_dir / '_internal'), create=True),
                patch.dict(os.environ, {'LOCALAPPDATA': str(profile), 'MIZANSEN_DATA_DIR': '', 'ZAMORA_DATA_DIR': ''}),
            ):
                spec = importlib.util.spec_from_file_location('portable_paths_test', root / 'mizansen' / 'paths.py')
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                self.assertEqual(mod.BASE.resolve(), (exe_dir / 'data').resolve())
                self.assertTrue(mod.BASE.is_dir())


if __name__ == '__main__':
    unittest.main()
