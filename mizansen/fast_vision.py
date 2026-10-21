"""Small local CLIP classifier: one fixed image encoder, no text generation."""
import io
import os
import threading
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from PIL import Image,ImageOps

MODEL='clip-fast-v1'
from .paths import BASE, RESOURCE_DIR
ROOT=RESOURCE_DIR/'models'/'clip-fast'
PROMPTS={
 'screenshots':['a screenshot of a smartphone app with interface buttons and text','a screenshot of a computer screen, software or chat messages'],
 'documents':['a photo of a printed document, receipt, invoice or paper page','a scanned document with printed text on white paper'],
 'memes':['an internet meme, funny captioned image or quote graphic','a greeting card, motivational quote or social media text poster'],
 'people':['a real life photograph of people posing together','a portrait photograph of a person'],
 'scenery':['a photograph of a landscape, mountains, sea or nature','a photograph of outdoor scenery, trees, buildings or a street'],
 'animals':['a photograph of a pet, cat or dog','a photograph of an animal or bird'],
 'food':['a photograph of food, a meal or a plate of food','a photograph of a drink, cake or fruit'],
 'objects':['a photograph of everyday objects, furniture or equipment','a photograph of a product, vehicle, tool or household item'],
 'review':['a blurry unrecognizable image','an abstract pattern, blank image or unclear picture'],
}
LABELS={'screenshots':'Ekran Görüntüleri','documents':'Belgeler','memes':'Paylaşımlar ve Caps',
 'people':'İnsanlar','scenery':'Manzara ve Doğa','animals':'Hayvanlar','food':'Yemekler','objects':'Eşyalar ve Diğer','review':'İncelenecek'}
_instance=None
_lock=threading.Lock()


def normalize(values):
    return values/np.maximum(np.linalg.norm(values,axis=-1,keepdims=True),1e-8)


class FastClassifier:
    def __init__(self):
        needed=['text_model_quantized.onnx','vision_model_quantized.onnx','tokenizer.json']
        if any(not (ROOT/n).is_file() for n in needed):
            raise RuntimeError('Hızlı görsel model dosyaları eksik. models/clip-fast klasörünü kontrol edin.')
        options=ort.SessionOptions()
        options.intra_op_num_threads=min(4,max(1,(os.cpu_count() or 4)//2))
        options.inter_op_num_threads=1
        options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        tokenizer=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
        tokenizer.enable_truncation(max_length=77)
        tokenizer.enable_padding(length=77,pad_id=49407,pad_token='<|endoftext|>')
        texts=[text for prompts in PROMPTS.values() for text in prompts]
        self.tokenizer=tokenizer
        ids=np.array([r.ids for r in tokenizer.encode_batch(texts)],dtype=np.int64)
        text_session=ort.InferenceSession(str(ROOT/'text_model_quantized.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
        self.texts=normalize(text_session.run(['text_embeds'],{'input_ids':ids})[0])
        self.vision=ort.InferenceSession(str(ROOT/'vision_model_quantized.onnx'),sess_options=options,providers=['CPUExecutionProvider'])
        self.codes=list(PROMPTS)
        self.mean=np.array([.48145466,.4578275,.40821073],dtype=np.float32)
        self.std=np.array([.26862954,.26130258,.27577711],dtype=np.float32)

    def tensor(self,image_bytes):
        with Image.open(io.BytesIO(image_bytes)) as original:
            image=ImageOps.exif_transpose(original).convert('RGB')
            # Match the model's published CLIP processor: short edge 224, center crop.
            ratio=224/min(image.size)
            image=image.resize((max(224,int(image.width*ratio)),max(224,int(image.height*ratio))),Image.Resampling.BICUBIC)
            x=(image.width-224)//2;y=(image.height-224)//2
            image=image.crop((x,y,x+224,y+224))
            array=np.asarray(image,dtype=np.float32)/255.0
        return np.ascontiguousarray(((array-self.mean)/self.std).transpose(2,0,1)[None])

    def embed(self,image_bytes):
        return normalize(self.vision.run(['image_embeds'],{'pixel_values':self.tensor(image_bytes)})[0])[0]

    def predict(self,image_bytes):
        embedding=self.embed(image_bytes)[None,:]
        similarities=(embedding@self.texts.T)[0].reshape(len(self.codes),2).max(axis=1)
        order=np.argsort(similarities)[::-1]
        first,second=int(order[0]),int(order[1])
        weights=np.exp((similarities-similarities.max())*100)
        scores=weights/weights.sum()
        confidence=float(scores[first])
        label=self.codes[first]
        if similarities[first]<.24 or similarities[first]-similarities[second]<.025 or confidence<.65:
            label='review'
        reason=('İçerik grupları birbirine yakın; kontrol edin.' if label=='review'
                else f'Hızlı görsel eşleştirme önerisi: {LABELS[label]}.')
        return label,confidence,reason


def get_classifier():
    global _instance
    with _lock:
        if _instance is None:
            _instance=FastClassifier()
    return _instance
