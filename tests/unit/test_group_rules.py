import tempfile
import unittest
from pathlib import Path

from mizansen.group_rules import (
    expand_group_codes,
    load_hierarchy,
    parent_of,
    rollup_members,
    set_parent_group,
)


class GroupRulesTests(unittest.TestCase):
    def test_defaults_and_rollup(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'h.json'
            h = load_hierarchy(p)
            self.assertIn('mother', h['family'])
            self.assertIn('father', h['family'])
            self.assertIn('sibling', h['family'])
            codes = expand_group_codes('family', h)
            self.assertTrue({'family', 'mother', 'father', 'sibling', 'child', 'relative'}.issubset(codes))

            cache = {
                'family': [{'uid': '1'}],
                'mother': [{'uid': '2'}, {'uid': '1'}],  # duplicate uid deduplicated
                'father': [{'uid': '3'}],
            }
            merged = rollup_members(cache, 'family', h)
            self.assertEqual([m['uid'] for m in merged], ['1', '2', '3'])

    def test_assign_detach_and_cycle_prevention(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'h.json'
            h = load_hierarchy(p)
            h, ok = set_parent_group('friends', 'family', path=p, hierarchy=h)
            self.assertTrue(ok)
            self.assertEqual(parent_of('friends', load_hierarchy(p)), 'family')

            # Cycle must be blocked
            h, ok = set_parent_group('family', 'friends', path=p, hierarchy=h)
            self.assertFalse(ok)

            h, ok = set_parent_group('friends', None, path=p, hierarchy=h)
            self.assertTrue(ok)
            self.assertIsNone(parent_of('friends', load_hierarchy(p)))


if __name__ == '__main__':
    unittest.main()
