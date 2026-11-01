"""Non-destructive CLIP smoke check: use an in-memory synthetic image only."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    from mizansen.model_assets import model_dir, missing_files, persistent_dir
    missing = missing_files()
    if missing:
        print('MODEL EKSİK veya DOĞRULANAMADI:', ', '.join(missing))
        print('Kalıcı dizin:', persistent_dir())
        print('Mizansen içindeki Görsel Modeli Hazırla düğmesini kullanın.')
        return 2
    print('MODEL DOSYALARI SHA-256 DOĞRULANDI:', model_dir())
    from PIL import Image
    from mizansen.fast_vision import get_classifier, LABELS
    # Synthetic RGB gradient; no user photo, disk scan, database or network involved.
    image = Image.new('RGB', (256, 256))
    pixels = image.load()
    for y in range(256):
        for x in range(256):
            pixels[x, y] = (x, y, (x + y) // 2)
    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    classifier = get_classifier()
    label, confidence, explanation = classifier.predict(buffer.getvalue())
    if label not in LABELS or not (0 <= confidence <= 1):
        print('MODEL ÇIKTISI GEÇERSİZ:', label, confidence)
        return 1
    print('GERÇEK ONNX ÇIKARIMI BAŞARILI:', LABELS[label], 'güven:', round(confidence, 3))
    print('Not: Sentetik görselle yapılan kontrol, gerçek fotoğraflarda doğruluğu kanıtlamaz.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
