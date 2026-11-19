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


class DuplicateIndexTests(unittest.TestCase):
    def test_band_index_covers_four_bit_changes(self):
        from mizansen.duplicate_analysis import _bands
        baseline=0x0123456789ABCDEF
        for mask in (1,15,0xF000000000000000,0x1000100010001000):
            candidate=baseline^mask
            self.assertLessEqual((candidate^baseline).bit_count(),4)
            self.assertTrue(set(_bands(baseline)) & set(_bands(candidate)))

    def test_index_matches_exhaustive_pairs(self):
        from unittest.mock import patch
        from mizansen.duplicate_analysis import compare_previews
        numbers=[0x0123456789ABCDEF,0x0123456789ABCDEE,0x0123456789ABC000,0x987654321FEDCBA0]
        rows=[{'uid':str(i),'thumbnail':str(i),'payload':{'kind':'Fotoğraf'}} for i in range(len(numbers))]
        def fake_fingerprint(data):
            index=int(data.decode('ascii'))
            return str(index),numbers[index]
        with patch('mizansen.duplicate_analysis.preview_fingerprint',side_effect=fake_fingerprint):
            actual=compare_previews(rows,lambda row:row['uid'].encode(),max_distance=4)
        expected=[]
        for later in range(len(numbers)):
            for earlier in range(later):
                distance=(numbers[earlier]^numbers[later]).bit_count()
                if distance<=4:
                    expected.append((str(earlier),str(later),'visual',distance))
        self.assertEqual(actual,expected)
