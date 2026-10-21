# Mizansen

Windows için fotoğraf düzenleme, yerel yüz eşleştirme ve kaynakta tasnif uygulaması.

![Mizansen](mizansen/assets/mizansen.svg)

## Windows sürümü

[Releases](https://github.com/mburakharput/zamora/releases) bölümündeki **Mizansen-Windows-2026.10.22.zip** dosyasını indirin. ZIP'in tamamını bir klasöre çıkarıp **Mizansen.exe** dosyasını açın. `_internal` klasörü EXE ile birlikte kalmalıdır. Kullanım için Python kurulumu gerekmez.

Paket kişisel fotoğraf, veritabanı veya erişim anahtarı içermez. Yeni bağımsız kurulumun verileri `%LOCALAPPDATA%/Mizansen` altında tutulur. Önceki `%LOCALAPPDATA%/Zamora` kataloğu varsa korunur. Mevcut kaynak kurulumunun `dist/Mizansen` klasöründe çalıştırıldığında o projenin veri kökü kullanılır. `MIZANSEN_DATA_DIR` veri klasörünü açıkça seçmek için kullanılabilir.

## Fotoğrafları düzenleme

Yerel klasörler yalnızca tasnif ve Akıllı Gruplar için açılır; ana arşiv menüsüne ve albümlere alınmaz. Kaynak dosyalar yerinde kalır. Kişi örnekleri arşiv bazında tanıtılır; öneriler kullanıcı onayı bekler. Kendim, Eşim, Eşimle, Ailem ve Arkadaşlar grupları desteklenir. Fiziksel tasnif ayrıca onaylanır ve **Grup / Yıl / Türkçe ay / Etkinlik** düzenini oluşturur. Etkinlik yoksa Genel kullanılır.

Fotoğraf/video önizlemesi aynı pencere içindedir. Drive video önizlemesinin üst sınırı 512 MB'dır. Arama dosya adı, klasör, tarih ve içerik gruplarında tüm seçili kataloğu tarar. Benzer çekim serisinden seçilen kareler için netlik önerisi bulunur. Kalıcı fotoğraf silme yoktur; çöp kutusu, işlem günlüğü ve güvenli geri alma kullanılır.

## Kaynak kodundan çalıştırma

Windows üzerinde Python 3.14 kullanılmıştır:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/download_models.py
.venv\Scripts\python.exe main.py
```

ExifTool dağıtımını `tools/exiftool.exe` ve destek dosyalarıyla yerel olarak sağlayın. Google Drive için kendi masaüstü OAuth `credentials.json` dosyanız gerekir. Token dosyaları yerelde üretilir.

EXE derlemek için `requirements-build.txt` kurup `build_exe.py` çalıştırın. Çıktı `dist/Mizansen/Mizansen.exe` olur. Paket `mizansen/`, tek giriş `main.py` ve derleme ayarı `Mizansen.spec` dosyasıdır.

## Doğrulama ve kişisel veriler

Derlenmiş EXE ayrı deneme veritabanıyla açılıp kapanarak; logo, kaynak/model/ExifTool yolları kontrol edilerek test edildi. İçerik, yüz ve çekim serisi testleri; ana arşiv/işlem kaynağı ayrımı; önizleme, tasnif ve geri alma arayüzü de deneme verileriyle doğrulandı. Canlı Drive ve gerçek fotoğraflarla otomatik taşıma/silme testi yapılmadı.

Fotoğraflar, SQLite veritabanları, yüz vektörleri, OAuth dosyaları, cache ve kişisel işlem günlükleri Git'e dahil edilmez. Model ağırlıkları kaynak deposuna konmaz; model manifestleri ve ilgili lisanslar tutulur.
