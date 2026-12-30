# Kişileri tanıtma ve yüz eşleştirme

1. Mizansen’yı kapatıp Mizansen.bat ile yeniden açın. Akıllı Gruplar bölümüne girin.
2. Üstten eşinizin telefonundan eklenen arşivi seçin. Kişi tanıtırken tek arşiv seçilmelidir; kayıtlar arşivler arasında karışmaz.
3. Kişileri Tanıt → Kendim (eşiniz) seçin. Yalnızca eşinizin yüzünün net göründüğü 3–5 farklı fotoğraf seçin. Bir fotoğrafta birden fazla yüz varsa örnek kabul edilmez. Kayıtları daha sonra yeni örneklerle artırabilirsiniz.
4. Kişileri Tanıt → Eşim (siz) ile sizin net örneklerinizi ekleyin.
5. Yüzleri Eşleştir düğmesine basın. Daha önce analiz edilmiş İnsanlar, İncelenecek ve kişi grubu önerileri taranır. Elle onayladığınız gruplar korunur. Ekran görüntüsü, belge gibi diğer içerik grupları bu adımda değiştirilmez.
6. Sonuçları inceleyin. Bu Grubu Onayla ardından Bu Grubu Klasörle ile Yıl / Ay / Etkinlik planını açın. Taşıma ayrıca onaylanır.

## Gruplar

- Eşiniz tek başına: Kendim.
- Siz tek başınıza: Eşim.
- Yalnızca ikiniz: Eşimle.
- Tanıtılmamış başka yüz varsa: Diğer Kişiler.
- Belirsiz eşleşme veya çok küçük yüz: İncelenecek.
- Tanıtılmış aile/arkadaş içeren fotoğraflar: Ailem veya Arkadaşlar. Her ikisi birlikte varsa Aile ve Arkadaşlar.

Aileden Bir Kişi/Ailem veya Arkadaşlar seçeneğiyle her kişiye ayrı bir isim verip örneklerini ekleyebilirsiniz. Böylece sonraki eşleştirmelerde bu kişi ilgili gruba önerilir. Diğer Kişiler içindeki fotoğrafları topluca elle gruplandırmak mümkündür; bu işlem tek başına kişinin yüz kaydını oluşturmaz. Sonraki fotoğraflarında da tanınması için Kişileri Tanıt adımını kullanın.

Yeni fotoğraflar için Analiz Et / Devam Et içerik analizinden sonra yüz karşılaştırmasını da çalıştırır. Yüzleri Eşleştir eski içerik analizini baştan yapmaz. İlk yüz taramasında orijinal dosyalar okunur; Drive görselleri indirileceği için internet hızı süreyi etkiler. Sonraki yüz eşleştirmelerinde aynı dosyanın yüz vektörleri önbellekten kullanılır; Drive durum kontrolü yine yapılır. Durdur düğmesi kullanılabilir, biten sonuçlar korunur.

## Yerel kayıtlar ve silme

Yüz modelleri models/faces altında; kişi örneklerinden çıkarılan vektörler ve yüz önbelleği face_profiles.db içinde tutulur. Referans fotoğrafları başka bir yere kopyalanmaz. Fotoğraflar harici yapay zekâ servisine gönderilmez. Drive kaynakları Google Drive’dan okunur.

Kişileri Tanıt → Kişi Kaydını Sil ile referans vektörleri silinebilir. Eski otomatik yüz önerileri incelemeye geri alınır. Elle onaylanan etiketler ve orijinal fotoğraflar korunur. Fotoğraflar yalnızca ayrı çöp kutusu veya tasnif onaylarıyla değişir.

Yüz tespiti her yüzü bulamayabilir; açı, kapalı yüz, küçük yüz ve ışık eşleşmeyi etkiler. Eşikler temkinli seçilmiştir; eşleşme puanı ölçülmüş bir doğruluk yüzdesi değildir. Yanlış öneriyi grubu değiştirerek düzeltebilirsiniz.

## Kontroller

OpenCV’nin örnek fotoğrafında yüz tespiti ve yeniden boyutlandırılmış/sıkıştırılmış sürümde aynı referansın eşleştirilmesi doğrulandı. İlk işlem 0,345 saniye, hazır modelde bir yüzlü örnek işlem 0,043 saniye sürdü; dosya indirme bu ölçümlere dahil değildir. Bu bir işlev kontrolüdür, gerçek arşivde doğruluk ölçümü değildir. Kullanıcının fotoğraflarına otomatik kimlik ataması yapılmadı.

Modeller: OpenCV Zoo YuNet ve SFace. İndirilen sürüm, SHA-256 doğrulamaları ve lisanslar models/faces altında bulunur. Teknik kaynak: https://docs.opencv.org/doc/doxygen/html/d0/dd4/tutorial_dnn_face.html

İnsanlar bölümü yalnızca henüz kişi grubuna ayrılmamış fotoğrafları gösterir; Kendim/Eşim/Eşimle/Ailem/Arkadaşlar burada tekrar listelenmez. İnsanlar için verilmiş genel içerik onayı yüz eşleştirmesini engellemez; özel kişi gruplarına elle verilmiş onaylar korunur. Yüz bulunamayan fotoğraflar İncelenecek bölümüne ayrılır.

## Aynı çekim serisi desteği

Yüzleri Eşleştir ve Analiz Et / Devam Et, yüz karşılaştırmasının ardından çekim serisi önerilerini de oluşturur. Aynı arşiv ve klasörde, aynı gün içinde en fazla 120 saniye yakınlık ve yüksek görsel benzerlik aranır. Çekim saati EXIF/çekim bilgisinden veya YYYYMMDD_HHMMSS dosya adından alınır; yalnızca gün bilgisi ya da dosyanın değiştirilme tarihi yeterli değildir. Çelişen tarihlerde seri önerisi yapılmaz.

Dayanak, doğrudan yüz eşleşmesi olan tek kişilik Kendim/Eşim fotoğrafı veya sizin açıkça onayladığınız tek kişilik fotoğraftır. İlk 30 saniye içindeki karelerde benzerlik eşiği 0,88; kalan iki dakikalık aralıkta 0,90 olarak kullanılır. Bu değerler doğruluk yüzdesi değildir. Genel görsel benzerlik kıyafet ve ortam görünümünü de kapsar; ilişki veya kimlik kanıtı sayılmaz.

Birden fazla yüz görünen, görünür yüzü dayanakla uyuşmayan veya hem Kendim hem Eşim dayanağına benzeyen kareler incelemede kalır. Yeni seri önerilerinden başka karelere zincirleme öneri üretilmez. Eşimle/Ailem/Arkadaşlar grupları yalnızca ortam benzerliğinden çıkarılmaz. Elle onaylanan gruplar değiştirilmez.

Önerinin açıklamasında Çekim serisi önerisi, dayanak dosya, saniye yakınlığı ve görsel benzerlik yazılır. Öneriler otomatik onaylanmaz ve dosya taşımaz. Görsel karşılaştırma mevcut küçük kapakları kullanır; bunun için Drive’dan yeniden orijinal indirilmez. Eksik kapak veya dayanak yoksa fotoğraf incelemede kalır. İsterseniz serideki bir kareyi elle Kendim/Eşim olarak onaylayıp Yüzleri Eşleştir işlemini yeniden çalıştırabilirsiniz.

Ay klasörlerinde Türkçe adlar kullanılır: Ocak, Şubat, Mart, Nisan, Mayıs, Haziran, Temmuz, Ağustos, Eylül, Ekim, Kasım, Aralık.
