Mizansen EXE — 22 Ekim 2026

Masaüstündeki Mizansen kısayolu artık dist/Mizansen/Mizansen.exe dosyasını açar. Kök BAT başlatıcıları Yedekler/Mizansen_EXE_TARIH altına taşınmıştır. Kaynak sürüm gerektiğinde python main.py ile çalıştırılabilir. EXE ve _internal destek klasörü birlikte kullanılır. Mevcut kişisel veri yolları korunur.

# Mizansen

Fotoğrafları kendi arşivlerinde düzenleyen Windows/PySide6 uygulaması. **Mizansen.bat** ile açılır; tek giriş main.py, kod mizansen paketindedir. Önceki Mizansen.bat aynı açılışa yönlendirir. Eski Lumina.exe güncel değildir.

Kişiler: Kendim, Eşim, Eşimle, Ailem, Arkadaşlar. Kişi örnekleri arşiv bazında tanıtılır. İçerik ve yüz önerileri onaylanır; belirsizlikler incelemede kalır. Kimlik/ilişki görünüşten tahmin edilmez. Kaynakta fiziksel tasnif ayrı onayla Grup / Yıl / Türkçe ay / Etkinlik düzenini oluşturur. Etkinlik yoksa Genel kullanılır.

Fotoğraf/video önizlemesi ana pencere içindedir. Drive video indirmesi en fazla 512 MB'dır; codec desteği Windows ortamına bağlıdır. Arama dosya adı, klasör, tarih ve içerik gruplarını tüm seçili katalogda tarar. Serbest metin görsel arama değildir. Aynı çekim serisindeki seçili kareler için netlik önerisi bulunur; otomatik fotoğraf silinmez.

Tamamlanan kaynaklar bekleyen listeden gizlenebilir ve yeniden gösterilebilir. Fotoğraflar uygulamaya yüklenmez. Yeni fotoğrafı görmek için kaynak taramasını yenileyin. Yerel çöp kutusu aynı arşivde .zamora_cop_kutusu dizinidir; Drive kendi çöp kutusunu kullanır. İşlem günlüğünden güvenli geri alma korunur.

## Kurulum ve derleme

Mevcut kurulumda .venv, models ve tools korunur. Yeni kurulum: Python 3.14 ile .venv oluşturun; requirements.txt kurun; scripts/download_models.py ile modelleri indirin. ExifTool dağıtımını tools/exiftool.exe ve destek dosyalarıyla sağlayın. Drive için kendi masaüstü OAuth credentials.json dosyanız gerekir. Kişisel DB, yüz vektörleri, fotoğraflar, token ve önbellekler Git'e girmez.

EXE derlemesi için requirements-build.txt ve build_exe.py kullanılır; çıktı dist/Mizansen/Mizansen.exe. Model ve araçlar _internal kaynaklarından okunur. Veri dizini kaynak sürümde proje kökü, bağımsız yeni EXE kurulumunda LOCALAPPDATA/Mizansen olur; var olan LOCALAPPDATA/Mizansen kataloğu korunur. MIZANSEN_DATA_DIR açıkça seçilmiş veri klasörünü belirler; eski ZAMORA_DATA_DIR de desteklenir. Çalışma klasöründe rastgele bir DB açılmaz.

Bu güncellemede yeni EXE derlenmedi. Kaynak sürüm, sahte Drive ve deneme arşivleriyle test edildi. Gerçek fotoğraflar taşınmadı; canlı Drive/Windows codec doğrulaması yapılmadı. Düzeltme ve temizlik kuralları için DEVAM_NOTU.md; güncelleyici için KURULUM.md.


## İşlem kaynakları ve Windows kimliği

Yerel klasörler yalnızca tasnif ve akıllı gruplama için açılır. Üst arşiv menüsüne, ana sayfa sayımlarına, birleşik arşive ve albümlere alınmaz. Önceki yerel kaynaklar da bu kurala tabidir; dosyalar ve analiz kayıtları korunur. İşlem kaynakları Akıllı Gruplar ve Fotoğrafları Klasörle sayfalarında seçilir. Drive kalıcı arşiv olarak kalır. Tamamlananları göster / İşim Bitti yalnızca işlem sayfalarında bulunur.

Tek giriş main.py; uygulama kodu mizansen/, açılış Mizansen.bat. Güncelleyici eski zamora klasörü ve Zamora.bat dosyasını yedeğe taşır. Windows için Mizansen.lnk masaüstü kısayolu ve Mizansen.PhotoArchive.Desktop görev çubuğu kimliği kullanılır. Logo mizansen/assets/mizansen.ico dosyasıdır. Mevcut DB adları, eski AppData/Zamora veri yolu, ZAMORA_DATA_DIR uyumluluğu ve .zamora_cop_kutusu geri alma yolları değiştirilmez.

Bu güncellemede EXE yeniden derlenmedi; yeni logo Python sürümünün masaüstü/pencere/görev çubuğu simgesine uygulanır. EXE derleme dosyası Mizansen.spec yeni paketi ve aynı logoyu kullanır.
