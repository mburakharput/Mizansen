"""Read-only and explainable technical quality hints from indexed previews."""
import io
from PIL import Image, ImageOps, ImageStat, ImageFilter

def evaluate_preview(image_bytes):
    if not isinstance(image_bytes,bytes) or not image_bytes:
        raise ValueError('Önizleme verisi bulunamadı.')
    with Image.open(io.BytesIO(image_bytes)) as source:
        image=ImageOps.exif_transpose(source).convert('RGB')
        width,height=image.size
        if width<=0 or height<=0:
            raise ValueError('Geçersiz fotoğraf boyutları.')
        image.thumbnail((512,512),Image.Resampling.LANCZOS)
        grey=image.convert('L')
        stats=ImageStat.Stat(grey)
        brightness=float(stats.mean[0]/255)
        contrast=float(stats.stddev[0]/127.5)
        histogram=grey.histogram()
        total=sum(histogram)
        dark=sum(histogram[:12])/total
        bright=sum(histogram[244:])/total
        sharpness=float(ImageStat.Stat(grey.filter(ImageFilter.FIND_EDGES)).var[0])
    warnings=[]
    if dark>=0.5 or brightness<0.13:
        warnings.append('çok karanlık')
    if bright>=0.5 or brightness>0.9:
        warnings.append('çok parlak')
    if sharpness<12.0:
        warnings.append('düşük kenar ayrıntısı (bulanıklık olabilir)')
    if width<640 or height<480:
        warnings.append('düşük çözünürlük')
    return dict(width=width,height=height,brightness=round(brightness,4),
        contrast=round(contrast,4),dark_fraction=round(dark,4),
        bright_fraction=round(bright,4),sharpness=round(sharpness,4),flags=warnings)

def rank_review_candidates(items,read_preview,cancelled=None):
    """No original-photo access or automatic deletion."""
    results=[]
    for item in items:
        if cancelled is not None and cancelled.is_set():
            break
        if item.get('state','active')!='active' or not item.get('thumbnail'):
            continue
        if str((item.get('payload') or {}).get('kind','')).casefold()=='video':
            continue
        data=read_preview(item)
        if data:
            results.append((item,evaluate_preview(data)))
    return results
