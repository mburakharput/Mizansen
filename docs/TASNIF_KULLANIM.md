# Mizansen — otomatik fotoğraf tasnifi

Uygulamayı kapatıp `Mizansen.bat` ile yeniden açın. Sol menüde **Fotoğrafları Klasörle** bölümüne girin.

1. İşlenecek arşivi veya **Tüm arşivler** seçeneğini belirleyin.
2. **Tasnif Planı Hazırla** düğmesine basın. Bu adım dosya taşımaz ve Google bağlantısı açmaz; mevcut katalogdan plan üretir.
3. Klasör ağacını, tarih kararlarını ve hedef yollarını inceleyin. Bir satırı seçince hedef yolu altta tam olarak görünür. Durum filtresiyle öneri ve çelişkileri ayırabilirsiniz.
4. **Hazır Olanları Seç** güvenilir çekim bilgisi veya önceki tarih onayına sahip kayıtları seçer. **Görünen Önerileri Seç** dosya adından tarih önerilerini ayrıca onaylayarak seçime ekler. Belirsiz/çelişkili kayıtlar bu iki işlemde seçilmez.
5. Bir veya daha fazla satırı seçip `YYYY-AA-GG` biçiminde tarih girerek **Tarihi Onayla** düğmesine basabilirsiniz. Etkinlik klasörünü de aynı şekilde değiştirebilirsiniz. Ayı olmayan bir yıl tek başına otomatik taşımaya yetmez.
6. **Seçilenleri Klasörle ve Taşı** düğmesi, sayı ve arşivleri gösteren son bir onay açar. Onaydan sonra gerçek klasörler oluşturulur ve seçilen fotoğraflar taşınır.

## Klasör düzeni

Her arşivin kendi kökü kullanılır. Örnekler:

```
Disk arşivi / 2024 / 06 / Mustafa Nişan / IMG_20240615.jpg
Drive arşivi / 2024 / 06 / Mustafa Nişan / IMG_20240615.jpg
```

Etkinlik adı mevcut klasörün son bölümünden alınır. Fotoğraf arşiv kökündeyse veya klasör yalnızca sayısal bir tarih adı taşıyorsa `Genel` kullanılır. Görsel içerikten etkinlik tahmin edilmez. Her arşiv ayrı kalır; Drive fotoğrafları diske indirilmez.

Tarih önceliği: tam tarih onayı; yıl onayıyla uyumlu çekim bilgisi; katalogdaki EXIF/Drive çekim tarihi; dosya adından öneri. Dosya değişiklik/yükleme tarihi çekim tarihi yerine kullanılmaz. Dosya adı, çekim bilgisi ve klasör yılı çelişiyorsa kayıt incelemeye ayrılır.

## Google Drive

Mevcut önizleme yetkisi salt okunurdur. İlk gerçek Drive tasnifinde Google tarayıcıda ayrıca **Drive düzenleme izni** ister. Arşivin bulunduğu hesapla giriş yapın. Bu izin yalnızca planı uygulama veya Drive geri alma adımında istenir.

Yeni yetki `token_tasnif.json` dosyasında tutulur. `token.json`, `token_preview.json` ve `credentials.json` dosyalarının yerleri değiştirilmez.

## İşlem kayıtları, durdurma ve geri alma

Her gerçek işlemden önce `Raporlar/Tasnif/` içinde plan JSON dosyası, tutarlı SQLite veritabanı yedeği ve satır satır işlem günlüğü (`.jsonl`) oluşturulur. Katalog yolları başarılı taşımadan sonra güncellenir. İşlem sırasında pencere kapatılırsa devam eden dosya adımı tamamlanana kadar beklenir.

**Durdur** sonraki dosyaya geçilmesini engeller; tamamlanmış işlemleri otomatik geri almaz. **Tasnifi Geri Al** düğmesiyle ilgili `.jsonl` kaydını seçin. Geri alma yalnızca o işlemin dosyalarını eski konuma döndürür. Eski konum doluysa veya dosya içeriği sonradan değişmişse ilgili kayıt atlanır. Oluşturulan boş klasörler otomatik silinmez. Veritabanı yedeğini canlı katalog üzerine elle kopyalamak gerekmez.

Mevcut hedef dosyalarının üzerine yazılmaz. Plan içindeki aynı ad çakışmalarında kararlı bir kimlik eki gösterilir; sonradan oluşan bir çakışma hata olarak kaydedilir. Kaynak plan sonrasında değişmiş veya taşınmışsa işlem yapılmaz.

## Doğrulama kapsamı

Yerel test dosyaları üzerinde gerçek taşıma/geri alma; dosya çakışmaları; tarih kararları; iptal; değişmiş dosya koruması; yarım kalan günlükten kurtarma; taklit Drive hizmetiyle klasör oluşturma, taşıma ve geri alma kontrol edildi. Gerçek 5.260 kayıtla plan ekranı ve onaydan vazgeçme kontrol edildi. Kullanıcının gerçek fotoğrafları taşınmadı; canlı Drive yazma/OAuth işlemi yapılmadı.

Kaynak modüller: `mizansen/sorting_engine.py`, `mizansen/sorting_page.py`. Testler: `tests/test_sorting.py`, `tests/test_sorting_workflow.py`.
