# Zamora

Başlatmak için **Zamora.bat** dosyasını açın. Tek Python giriş noktası `main.py`; uygulama kodu `zamora/` paketindedir. Eski v08–v41 dosyalarını çalıştırmayın.

## Yapı
- `zamora/window.py`: tek pencere sınıfı; katalog, sayfalama, tarih onayları, galeri ve albümler.
- `zamora/dashboard.py`: sıcak krem/orman yeşili ana sayfa; gerçek katalog sayıları ve mevcut önbellekten kapaklar.
- `zamora/app.py`: uygulama başlatma ve tema.
- `zamora/tarih_inceleme.py`: mevcut tarih onaylama aracı; menüden açılır.
- Veritabanı, erişim dosyaları, `tools/`, önbellekler ve raporlar mevcut konumlarını kullanır.

## Yedek ve eski araçlar
Geçiş öncesi kaynaklar, erişim dosyaları ve SQLite tutarlı yedeği: `Yedekler\zamora_oncesi_20261019_230610`.
Eski kök betikler silinmeden `Arsiv\zamora_oncesi_20261019_230610` klasörüne taşındı. Bunlar tarihsel referanstır; eski başlatıcıları çalıştırmak eski ekranı açar. Bakım araçlarının asılları ve önceki Yedek_v2/Yedekler klasörleri korunur.

Geri dönmek için uygulamayı kapatın, mevcut kodu ayrı bir klasöre alın ve yedekteki Python dosyalarını köke kopyalayın. Veritabanı geri yüklemesi ancak özellikle gerekiyorsa, uygulama kapalıyken yapılmalıdır; normal kod geri dönüşünde mevcut veritabanını koruyun.

## Doğrulama
Kopya veritabanında iki kaynak ve birleşik görünüm, yıl/klasör albümleri, galeri sayfalama başlangıcı, arama, ayrıntı seçimi ve ana sayfaya dönüş test edildi. Ağ bağlantısı ve OAuth testlerde kapalıydı; canlı Drive indirme ve gerçek disk taraması çalıştırılmadı. `DOGRULAMA.json` ve `PROJE_ENVANTERI.json` ayrıntıları içerir.

Önceki ikinci konsept görseli erişilebilir olmadığı için mevcut Zamora renklerinden yeni yerleşim oluşturuldu. Videolar listelenir; önceki sürümdeki video oynatıcı eksikliği sürer. Tarih inceleme mevcut ayrı pencerede açılır.

## Otomatik tasnif
Sol menüde **Fotoğrafları Klasörle**: plan, tarih onayı, aynı arşivde Yıl/Ay/etkinlik düzenine taşıma ve işlem kaydından geri alma. Ayrıntılar için [TASNIF_KULLANIM.md](TASNIF_KULLANIM.md). Gerçek dosyalar yalnızca uygulamadaki plan onayından sonra taşınır.

## Akıllı içerik grupları
Sol menüde **Akıllı Gruplar**: yerel görsel modelle içerik önerileri, elle Aile/Arkadaş etiketleri, kategoriye göre tasnif planı, onaylı çöp kutusu işlemi ve geri alma. Ayrıntılar: [AKILLI_GRUPLAR_KULLANIM.md](AKILLI_GRUPLAR_KULLANIM.md).

## GitHub'dan kurulum

Windows üzerinde Python 3.14 ve sanal ortam kullanılmıştır. Önce python -m venv .venv, ardından .venv\Scripts\python.exe -m pip install -r requirements.txt çalıştırın. Modelleri scripts/download_models.py ile kurun. ExifTool dağıtımını tools/exiftool.exe ve destek dosyalarıyla yerel olarak sağlayın. Google Drive için kendi masaüstü OAuth credentials.json dosyanız gerekir; token dosyaları yerelde üretilir. Zamora.bat uygulamayı başlatır.

GitHub yalnızca kod, testler, model doğrulama manifestleri ve kullanım belgelerini içerir. Fotoğraflar, veritabanları, yüz kayıtları, erişim bilgileri ve kişisel günlükler yüklenmez. Devam etmek için DEVAM_NOTU.md dosyasını okuyun.
