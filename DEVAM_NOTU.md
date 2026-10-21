Mizansen EXE — 22 Ekim 2026

Masaüstündeki Mizansen kısayolu artık dist/Mizansen/Mizansen.exe dosyasını açar. Kök BAT başlatıcıları Yedekler/Mizansen_EXE_TARIH altına taşınmıştır. Kaynak sürüm gerektiğinde python main.py ile çalıştırılabilir. EXE ve _internal destek klasörü birlikte kullanılır. Mevcut kişisel veri yolları korunur.

# Mizansen — 21 Ekim 2026

Tek giriş main.py, mevcut mizansen paketi. Açılış Mizansen.bat; eski Mizansen.bat uyumluluk kısayolu. Yeni isim kullanıcı arayüzü, Windows simgesi, başlık ve Mizansen.spec içinde uygulanır. Kişisel veriler yeniden adlandırılmaz.

Tam katalogda arama ve sonrasında 24'lü sayfalama; içerik etiketi önbelleği DB/WAL değişince yenilenir. Arama dosya/klasör/tarih/grup temellidir, serbest metin görsel arama değildir. Hayvan grubu kedi/köpek diye kesinleştirilmez; kullanılmayan metin modeli oturumu tutulmaz.

Tamamlanan kaynaklar birleşik katalogda da filtrelenir. Tamamlama durumu aynı veri köküne kaydedilir. Kaynak klasör olayları 1,5 saniye gecikmeli kontrol edilir; tam tarama yedeği 5 dakikadır. Katalogdaki alt klasörler izlenir; henüz kataloglanmamış derin klasörlerdeki değişiklikler yedek kontrolde görülür. Tarama, tasnif, geri alma ve içerik işlemi sonrası kontrol istenir.

Drive videoları diske parça parça, 512 MB üst sınırla indirilir; boyut/sürüm yeniden doğrulanır, iptalde geçici dosya kalkar. Desteklenmeyen video türü hata verir. Yerel/Drive oynatıcı kapandığında dosya kaynağını serbest bırakır. Gerçek Drive servisi ve Windows codec oynatımı bu güncellemede canlı denenmedi.

Tarih incelemesi ana görüntüleyiciyi kullanır. İçerik sayfasındaki benzer seri için kullanıcı seçimiyle en net önizleme önerilir: aynı arşiv/klasör/gün, en fazla 120 saniye, CLIP benzerliği en az 0,90. Otomatik silme yok. Manuel gruplar, öneri onayı, fotoğrafları kaynakta tasnif ve günlükle geri alma davranışı korunur.

Kaynaklar RESOURCE_DIR ile, DB/ayar/cache BASE ile çözülür. Rastgele çalışma klasörünün DB'si seçilmez. SQLite katalog bağlantıları bağlamdan çıkarken kapanır. Sıcak krem/yeşil tema, animasyonlu araç çubuğunda da açık/koyu tercihini izler.

Logo: mizansen/assets/mizansen.svg, PNG ve çok boyutlu ICO. Üretim vektör kaynağından Qt ile çizilmiştir. Yeni EXE derlemesi tamamlandı; build_exe.py ve Mizansen.spec hazır. Kişisel veriler Git'e eklenmez.
