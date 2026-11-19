import io
import unittest
from threading import Event
from PIL import Image
from mizansen.duplicate_analysis import preview_fingerprint, compare_previews


def picture(color):
    img=Image.new('RGB',(32,32),color)
    out=io.BytesIO();img.save(out,format='PNG');return out.getvalue()


class DuplicateAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.rows=[{'uid':'1','state':'active','thumbnail':'a','payload':{'kind':'Fotoğraf'}},
                   {'uid':'2','state':'active','thumbnail':'b','payload':{'kind':'Fotoğraf'}},
                   {'uid':'3','state':'trashed','thumbnail':'c','payload':{'kind':'Fotoğraf'}}]

    def test_exact_bytes_distinguished_from_visual(self):
        a=picture('red'); b=picture('red')
        found=compare_previews(self.rows,lambda r:{'1':a,'2':b,'3':a}[r['uid']])
        self.assertEqual(found,[('1','2','exact',0)])

    def test_does_not_read_trashed(self):
        called=[]
        compare_previews(self.rows,lambda r:(called.append(r['uid']) or picture('red')))
        self.assertEqual(called,['1','2'])

    def test_cancellation_and_invalid_threshold(self):
        cancel=Event();cancel.set()
        self.assertEqual(compare_previews(self.rows,lambda _:self.fail('must not read'),cancelled=cancel),[])
        with self.assertRaises(ValueError):
            compare_previews(self.rows,lambda _:None,max_distance=65)

    def test_fingerprints_are_deterministic(self):
        self.assertEqual(preview_fingerprint(picture('blue')),preview_fingerprint(picture('blue')))


if __name__=='__main__':unittest.main()
