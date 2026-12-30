# Akıllı Gruplar

Mizansen'yı kapatıp `Mizansen.bat` ile yeniden açın. Sol menüde **Akıllı Gruplar** bölümüne girin.

## WhatsApp klasörünü analiz etme

1. **Fotoğraf Klasörü Ekle** ile WhatsApp fotoğraf klasörünü seçin. Klasör arşive kaydedilir, taranır ve içerik analizi başlar. Fotoğraflar bu aşamada taşınmaz veya silinmez.
2. Zaten kayıtlı bir arşiv için üstten arşivi seçip **Analiz Et / Devam Et** düğmesine basın.
3. Sonuçlar **İnsanlar, Ekran Görüntüleri, Belgeler, Paylaşımlar ve Caps, Manzara ve Doğa, Hayvanlar, Yemekler, Eşyalar ve Diğer, İncelenecek** gruplarında görünür.
4. Gruba tıklayarak önizlemeleri açın. Çift tıklama fotoğrafı uygulama içinde büyütür. İlk 100 görsel gösterilir; devam düğmesiyle daha fazlasını açabilirsiniz.

Analiz, bilgisayardaki yerel görsel modelle yapılır. Harici yapay zekâ sunucusuna fotoğraf gönderilmez; bulut modelleri seçilmez. Google Drive kaynağı kullanılıyorsa fotoğrafın kendisi Drive'dan okunur; inceltilmiş görsel yalnızca bilgisayardaki modele gider. 25 MB üzerindeki veya açılamayan görseller incelemeye ayrılır.

Varsayılan toplu analiz modeli artık küçük ve yerel **CLIP ViT-B/32 (ONNX)** modelidir. Ağır sohbet modeli toplu taramada başlatılmaz. Bu bilgisayarda örnek testlerde modelin yüklenmesi yaklaşık 1 saniye, görsel başına model işlemi 0,04–0,05 saniye sürdü. Dosya okuma, küçük kapak oluşturma ve kaydetme dahil 12 küçük test görseli toplam 2,18 saniyede tamamlandı. Bunlar örnek ölçümlerdir; büyük dosyalar ve Drive indirme süresi ayrıca eklenir.

Daha hafif model ayrıntılı açıklama üretmez. Kararları yakın veya belirsiz olan fotoğrafları İncelenecek grubunda bırakır. Tamamlanmış eski model sonuçları ve elle verdiğiniz etiketler korunur; devam ederken yeniden analiz edilmez. **Durdur** ile son tamamlanan görselde durabilirsiniz.

## Aile, arkadaş ve yanlış gruplama

Model bir kişinin aileden mi arkadaş mı olduğunu görünüşten belirlemez. **Kişileri Tanıt** ile açıkça tanıttığınız kişiler yerel yüz karşılaştırmasıyla eşleştirilir. Örnek tanıtmadığınız kişiler için kimlik tahmini yapılmaz. Ayrıntılı adımlar: `YUZ_TANIMA_KULLANIM.md`. İnsan bulunan gerçek fotoğraflar önce **İnsanlar** grubuna gelir. İlgili fotoğrafları seçip açılır listeden **Kendim**, **Eşim**, **Eşimle**, **Ailem**, **Arkadaşlar**, **Aile ve Arkadaşlar** veya **Diğer Kişiler** seçerek **Seçilenlerin Grubunu Değiştir** düğmesine basın.

Aynı yöntemle yanlış gruplandırılan ekran görüntüsü veya belgeyi de düzeltebilirsiniz. Aile/arkadaş grupları dosyayı çoğaltmaz. İnsanlar bölümünde yalnızca henüz kişi grubuna ayrılmamış fotoğraflar gösterilir. **Bu Grubu Onayla** yalnızca kategori kararını onaylar, dosyaları taşımaz.

Model kararları öneridir; modelin güven puanı ölçülmüş doğruluk değildir. Belirsiz veya düşük puanlı sonuçlar **İncelenecek** grubunda tutulur. Fotoğraflar otomatik olarak silinmez.

## İçerik grubunu gerçek klasörlere yerleştirme

**Bu Grubu Klasörle** seçili grubun tasnif planını açar. Hedef düzeni:

```
Arşiv / İçerik grubu / Yıl / Ay / mevcut etkinlik klasörü / fotoğraf
```

Örnek: `Arşiv / Ailem / 2024 / Haziran / Nişan / IMG_20240615.jpg`

Tarih belirsizliği için mevcut tarih onayı akışı kullanılır. Onaylanmamış model grupları tasnif planında öneri olarak görünür. Dosyalar, tasnif planındaki ayrı taşıma onayından sonra yer değiştirir. Mevcut hedefin üzerine yazılmaz.

## Grubu veya seçilen fotoğrafları silme

**Grubu Sil → Çöp Kutusu**, sadece ekrandaki ilk 100 fotoğrafı değil o grubun tüm kayıtlarını kapsar. **Seçilenleri Çöp Kutusuna Taşı** sadece seçtiğiniz görselleri işler. Son onay ekranında dosya sayısı, kaynak arşivler ve aynı dosyaların kaybolacağı diğer gruplar gösterilir. Vazgeçerseniz hiçbir dosya işlenmez.

- Yerel dosyalar hızlı işlem için doğrudan aynı arşivdeki `.mizansen_cop_kutusu` klasörüne taşınır; Windows çöp kutusu her dosyada yeniden denenmez. Onay ekranında bu konum belirtilir. Dosyalar Silme İşlemini Geri Al ile geri getirilebilir. Kalıcı silme yapılmaz.
- Drive dosyaları Google Drive çöp kutusuna taşınır. İlk işlemde Google düzenleme izni istenebilir. Kalıcı silme API'si kullanılmaz.
- Kaynak dosya analizden sonra değişmiş, taşınmış veya grup etiketi son onaydan sonra değiştirilmişse işlem atlanır. Doğrulanamayan dosyalar silinmez.
- İşlem günlüğü `Raporlar/Icerik/cop_kutusu_*.jsonl` altında tutulur. Sonucu belirsiz kalan bir işlem tekrar silinmez; **Çöp İşlemlerini Güncelle** mevcut durumu okuyarak çözer.

`.mizansen_cop_kutusu` klasörü yeniden taramalarda arşive eklenmez. Dosyaları elle kalıcı olarak silmek yerine geri alma düğmesini kullanın.

## Geri yükleme

**Silme İşlemini Geri Al** ile ilgili işlem günlüğünü seçin. Mizansen yerel çöp kutusundaki dosyalar ve Drive çöp kutusundaki dosyalar geri yüklenebilir. Eski konum doluysa veya dosya içeriği değişmişse üzerine yazılmaz.

Windows sistem çöp kutusuna başarıyla gönderilmiş bir dosya, **Çöp Kutusunu Aç → Windows Geri Dönüşüm Kutusu** yoluyla Windows üzerinden geri yüklenir. Ardından **Çöp İşlemlerini Güncelle** düğmesiyle uygulamada tekrar görünür hale gelir.

## Doğrulama ve sınırlar

İçerik ve tasnif motorları birlikte 34 otomatik kontrolden geçti. Ekrandaki analiz, grup düzeltme, silmeden vazgeçme, çoklu etiket bildirimi, test fotoğrafını yerel çöp kutusuna taşıma, geri alma ve kategoriyle tasnif planı akışı kontrol edildi. Windows yerel çöp API'si bu kısıtlı oturumda işlemi reddetti; gerçek bir tek kullanımlık test fotoğrafının Mizansen çöp kutusuna taşınıp içeriği aynı kalacak şekilde geri alınması doğrulandı.

Yerel görsel model, örnek WhatsApp ekran görselini **Ekran Görüntüleri** olarak sınıflandırdı. Bu yalnızca bir işlev kontrolüdür; geniş veri kümesiyle doğruluk ölçümü yapılmadı. Canlı Google Drive silme/geri alma yapılmadı; bu yollar taklit hizmetle test edildi. Kullanıcının gerçek fotoğrafları analiz edilmedi, taşınmadı veya silinmedi.

Teknik kaynaklar: `mizansen/content_engine.py`, `mizansen/content_page.py`. Kayıtlar `content_groups.db` içinde, küçük kapaklar `content_preview_cache/` içinde saklanır. Ana veritabanı ve mevcut erişim dosyaları korunur.

Hızlı analiz [CLIP ONNX modelini](https://huggingface.co/Xenova/clip-vit-base-patch32) ve [ONNX Runtime](https://onnxruntime.ai/docs/api/python/api_summary.html) kullanır. Ayrıntılı model kodu korunmuştur ancak varsayılan analizde çağrılmaz. Çöp kutusu işlemi [Windows geri dönüşüm işaretli dosya işlemini](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ifileoperation-setoperationflags) kullanır.

Hız iyileştirmesi: Drive taşıma cevabı trashed=True içeriyorsa ayrı durum isteği gönderilmez; eksik cevapta ek kontrol korunur. Veritabanındaki kaynak yolu indeksi ve birleştirilmiş durum güncellemesi dosya başına tekrarlı işleri azaltır. Dosya değişikliği kontrolleri ve işlem günlükleri korunur.

Ay klasörlerinde Türkçe adlar kullanılır: Ocak, Şubat, Mart, Nisan, Mayıs, Haziran, Temmuz, Ağustos, Eylül, Ekim, Kasım, Aralık.
