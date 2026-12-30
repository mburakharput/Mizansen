import io
import unittest
from threading import Event
from PIL import Image
from mizansen.quality_analysis import evaluate_preview,rank_review_candidates

def picture(color,size=(800,600)):
    out=io.BytesIO()
    Image.new('RGB',size,color).save(out,format='PNG')
    return out.getvalue()

class QualityAnalysisTests(unittest.TestCase):
    def test_black_photo_warns_dark_and_low_res(self):
        result=evaluate_preview(picture('black',(80,60)))
        self.assertIn('çok karanlık',result['flags'])
        self.assertIn('düşük çözünürlük',result['flags'])
        self.assertEqual(result['width'],80)

    def test_white_photo_warns_bright(self):
        result=evaluate_preview(picture('white'))
        self.assertIn('çok parlak',result['flags'])
        self.assertGreater(result['bright_fraction'],0.99)

    def test_cancel_and_hidden_rows_are_not_read(self):
        rows=[{'uid':'a','thumbnail':'a','payload':{'kind':'Fotoğraf'}},
              {'uid':'b','thumbnail':'b','state':'trashed'}]
        seen=[]
        result=rank_review_candidates(rows,lambda r:(seen.append(r['uid']) or picture('blue')))
        self.assertEqual(len(result),1)
        self.assertEqual(seen,['a'])
        stop=Event();stop.set()
        result=rank_review_candidates(rows,lambda r:self.fail('read while stopped'),cancelled=stop)
        self.assertEqual(result,[])

    def test_invalid_preview_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_preview(b'')

if __name__=='__main__':
    unittest.main()
