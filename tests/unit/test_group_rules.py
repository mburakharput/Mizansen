import tempfile
import unittest
from pathlib import Path

from mizansen.group_rules import (
    add_custom_group,
    delete_custom_group,
    expand_group_codes,
    load_custom_groups,
    load_group_order,
    load_hierarchy,
    parent_of,
    reorder_group,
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

    def test_custom_group_create_and_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'h.json'
            code, label = add_custom_group('Kuzenler', parent_code='family', path=p)
            self.assertEqual(code, 'custom_kuzenler')
            self.assertEqual(label, 'Kuzenler')
            self.assertEqual(load_custom_groups(p)[code], 'Kuzenler')
            self.assertEqual(parent_of(code, load_hierarchy(p)), 'family')
            self.assertTrue(delete_custom_group(code, path=p))
            self.assertNotIn(code, load_custom_groups(p))
            self.assertIsNone(parent_of(code, load_hierarchy(p)))

    def test_reorder_siblings_and_roots(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'h.json'
            h = load_hierarchy(p)
            self.assertEqual(h['family'], ['mother', 'father', 'child', 'sibling', 'relative'])
            ok = reorder_group('sibling', 'mother', place_after=False, path=p)
            self.assertTrue(ok)
            self.assertEqual(load_hierarchy(p)['family'][0], 'sibling')

            ok = reorder_group('documents', 'scenery', place_after=True,
                               current_order=['screenshots', 'documents', 'memes', 'scenery'], path=p)
            self.assertTrue(ok)
            order = load_group_order(p)
            self.assertGreater(order.index('documents'), order.index('scenery'))


if __name__ == '__main__':
    unittest.main()
