"""Synthetic grouping cache tests; never touch a user's photo library."""
import unittest
from mizansen.review_group_cache import build_group_cache, cached_group_members


class ReviewGroupCacheTests(unittest.TestCase):
    def test_each_group_is_calculated_once(self):
        rows=[{'uid':'a'}]
        calls=[]
        def group_members(items,code):
            calls.append(code)
            return list(items) if code=='review' else []
        cache=build_group_cache(rows,('review','family'),group_members)
        self.assertEqual(calls,['review','family'])
        self.assertEqual(cached_group_members(cache,'review'),rows)
        self.assertEqual(cached_group_members(cache,'review'),rows)
        self.assertEqual(len(calls),2)

    def test_new_reload_builds_fresh_snapshot(self):
        def group_members(items,code):
            return list(items)
        earlier=build_group_cache([{'uid':'a'}],('review',),group_members)
        later=build_group_cache([{'uid':'b'}],('review',),group_members)
        self.assertEqual(cached_group_members(earlier,'review')[0]['uid'],'a')
        self.assertEqual(cached_group_members(later,'review')[0]['uid'],'b')

    def test_unknown_group_is_empty(self):
        self.assertEqual(cached_group_members({},'missing'),[])


if __name__=='__main__':
    unittest.main()
