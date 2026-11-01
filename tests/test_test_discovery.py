"""A test discovery must not run interactive smoke scenarios at import time."""
from pathlib import Path
import unittest


class TestDiscoverySafety(unittest.TestCase):
    def test_interactive_smokes_are_not_test_modules(self):
        root = Path(__file__).parent
        for stem in ('content_ui', 'face_ui', 'sorting_workflow'):
            self.assertFalse((root / ('test_' + stem + '.py')).exists())
            self.assertTrue((root / ('smoke_' + stem + '.py')).exists())

    def test_pipeline_benchmark_is_a_regular_test(self):
        source = (Path(__file__).parent / 'test_fast_pipeline.py').read_text(encoding='utf-8')
        self.assertIn('def test_synthetic_pipeline_and_cache(self):', source)

if __name__ == '__main__':
    unittest.main()
