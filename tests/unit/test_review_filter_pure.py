"""Review filtering without Qt or user archive access."""
import unittest
from mizansen.review_filter import filter_review_rows, build_review_search_index

class ReviewFilterTests(unittest.TestCase):
    def test_query_searches_all_rows_before_pagination(self):
        records=[{'uid':str(i),'payload':{'name':f'photo_{i}.jpg','folder':'Normal'},'reviewed':False} for i in range(10000)]
        records.append({'uid':'last','payload':{'name':'YAZ_TATİLİ.jpg','folder':'Gezi'},'reviewed':False})
        self.assertEqual([r['uid'] for r in filter_review_rows(records,query='TATİL')],['last'])

    def test_pending_filter_combines_with_search(self):
        rows=[{'uid':'a','payload':{'name':'gezi.jpg','folder':'TATİL'},'reviewed':True},
              {'uid':'b','payload':{'name':'gezi.jpg','folder':'TATİL'},'reviewed':False}]
        self.assertEqual([r['uid'] for r in filter_review_rows(rows,True,'tatil')],['b'])

    def test_empty_search_and_missing_metadata(self):
        rows=[{'uid':'a','payload':{},'reviewed':False}, {'uid':'b','payload':{'name':None},'reviewed':True}]
        self.assertEqual(len(filter_review_rows(rows)),2)
        self.assertEqual(len(filter_review_rows(rows,True)),1)

    def test_cached_index_matches_plain_filter(self):
        rows=[{'uid':str(i),'payload':{'name':f'YAZ_{i}.jpg', 'folder':'İzmir'},
               'reviewed':i%3==0} for i in range(12000)]
        index=build_review_search_index(rows)
        for query in ('İZMİR', 'yaz_19', '', 'not-found'):
            for pending in (True,False):
                self.assertEqual(filter_review_rows(rows,pending,query,index),
                                 filter_review_rows(rows,pending,query))

    def test_stale_index_rejected(self):
        rows=[{'uid':'a','payload':{'name':'a.jpg'},'reviewed':False}]
        with self.assertRaises(ValueError):
            filter_review_rows(rows,query='a',search_index=())

    def test_same_length_reordered_index_rejected(self):
        rows=[{'uid':'a','payload':{'name':'bir.jpg'}},
              {'uid':'b','payload':{'name':'iki.jpg'}}]
        index=build_review_search_index(rows)
        with self.assertRaises(ValueError):
            filter_review_rows(list(reversed(rows)),query='bir',search_index=index)

    def test_same_length_replaced_index_rejected(self):
        rows=[{'uid':'a','payload':{'name':'bir.jpg'}}]
        index=build_review_search_index(rows)
        changed=[{'uid':'b','payload':{'name':'iki.jpg'}}]
        with self.assertRaises(ValueError):
            filter_review_rows(changed,query='bir',search_index=index)

    def test_no_mutation(self):
        rows=[{'uid':'a','payload':{'name':'bir.jpg'},'reviewed':False}]
        self.assertEqual(filter_review_rows(rows,query='BİR'),rows)
        self.assertEqual(rows[0]['payload']['name'],'bir.jpg')

if __name__=='__main__':
    unittest.main()
