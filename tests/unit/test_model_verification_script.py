import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ModelVerificationScriptTests(unittest.TestCase):
    def test_model_verification_script_has_no_import_time_execution(self):
        tree = ast.parse((ROOT / 'scripts' / 'verify_clip_model.py').read_text(encoding='utf-8'))
        self.assertTrue(any(isinstance(node, ast.If) and isinstance(node.test, ast.Compare)
                            for node in tree.body))

    def test_model_verification_uses_synthetic_image(self):
        text = (ROOT / 'scripts' / 'verify_clip_model.py').read_text(encoding='utf-8')
        self.assertIn("Image.new('RGB'", text)
        self.assertIn('classifier.predict(buffer.getvalue())', text)
        self.assertNotIn('scan_archive', text)

    def test_windows_entry_point_exists(self):
        text = (ROOT / 'scripts' / 'modeli_dogrula.bat').read_text(encoding='utf-8')
        self.assertIn('scripts\\verify_clip_model.py', text)
        self.assertIn('pause', text)


if __name__ == '__main__':
    unittest.main()
