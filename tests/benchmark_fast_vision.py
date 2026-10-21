import sys,time,json,io
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from mizansen.fast_vision import FastClassifier
scope={}
exec(Path('test_local_vision.py').read_text(encoding='utf-8').split('start=time.monotonic()')[0],scope)
samples={'WhatsApp screenshot':scope['buf'].getvalue()}
receipt=Image.new('RGB',(600,800),'#b9a68c');draw=ImageDraw.Draw(receipt)
draw.rectangle((70,20,530,780),fill='white')
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',25)
for i,line in enumerate(['INVOICE','RECEIPT  #123456','Date: 15 June 2024','-------------------------','Milk                 3.00','Bread                2.00','Coffee               4.00','-------------------------','TOTAL                9.00','TAX                  1.00','PAID BY CREDIT CARD','THANK YOU']):
 draw.text((95,45+i*55),line,font=font,fill='black')
buf=io.BytesIO();receipt.save(buf,format='JPEG');samples['Receipt']=buf.getvalue()
blank=Image.new('RGB',(400,400),'#557766');buf=io.BytesIO();blank.save(buf,format='JPEG');samples['Blank']=buf.getvalue()
start=time.perf_counter();model=FastClassifier();load=time.perf_counter()-start
results=[]
for name,payload in samples.items():
 for repeat in range(2):
  start=time.perf_counter();result=model.predict(payload);elapsed=time.perf_counter()-start
  results.append(dict(sample=name,repeat=repeat,seconds=round(elapsed,3),result=result))
  print(name,repeat,result,round(elapsed,3),'seconds',flush=True)
report={'load_seconds':round(load,3),'samples':results,'model':'CLIP ViT-B/32 quantized ONNX CPU','old_observed_warm_seconds':20.865}
Path('fast_vision_benchmark.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('Load:',round(load,3),'seconds',flush=True)
