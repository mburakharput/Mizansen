import unittest
from threading import Event
from mizansen.semantic_search import rank_indexed_items


class SemanticSearchTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {'uid':'a','thumbnail':'a.jpg','state':'active','payload':{'kind':'Fotoğraf'}},
            {'uid':'b','thumbnail':'b.jpg','state':'active','payload':{'kind':'Fotoğraf'}},
            {'uid':'c','thumbnail':'c.jpg','state':'trashed','payload':{'kind':'Fotoğraf'}},
            {'uid':'d','thumbnail':None,'state':'active','payload':{'kind':'Fotoğraf'}},
            {'uid':'e','thumbnail':'e.jpg','state':'active','payload':{'kind':'Video'}},
        ]

    def test_ranks_photos_without_modifying_items(self):
        before=[dict(r) for r in self.rows]
        vectors={'a':[0.8,0.6],'b':[0.2,0.98]}
        matches=rank_indexed_items(self.rows,'sea',encode_text=lambda _: [1,0],
            encode_image=lambda r: vectors[r['uid']],limit=5)
        self.assertEqual([r['uid'] for _,r in matches],['a','b'])
        self.assertEqual(self.rows,before)

    def test_stops_on_cancellation(self):
        e=Event();e.set()
        rows=rank_indexed_items(self.rows,'sea',encode_text=lambda _:[1,0],
             encode_image=lambda _:self.fail('No images should be encoded'),cancelled=e)
        self.assertEqual(rows,[])

    def test_invalid_inputs(self):
        for query in ('', '   ', 'x'*513):
            with self.assertRaises(ValueError):
                rank_indexed_items(self.rows,query,encode_text=lambda _:[1],encode_image=lambda _:[1])
        with self.assertRaises(ValueError):
            rank_indexed_items(self.rows,'valid',encode_text=lambda _:[1],encode_image=lambda _:[1],limit=0)

    def test_nonfinite_scores_not_returned(self):
        matches=rank_indexed_items(self.rows,'sea',encode_text=lambda _:[1,0],
           encode_image=lambda r: [float('nan'),0] if r['uid']=='a' else [0.5,0.5])
        self.assertEqual([r['uid'] for _,r in matches],['b'])


if __name__=='__main__': unittest.main()
