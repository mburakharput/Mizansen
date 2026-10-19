# Devam notu — 20 Ekim 2026

## Çalışan durum
Windows/PySide6 Zamora uygulaması tek main.py ve zamora paketiyle çalışır. Krem/yeşil arayüz, uygulama içinde fotoğraf önizlemesi, yıl ve etkinlik albümleri, yerel disk/Drive arşivleri mevcut.

İçerik analizi yerel CLIP ONNX, yüz eşleştirme yerel YuNet/SFace kullanır. Arşiv bazında kişiler tanıtılır. Eşin telefonuna ait arşivde Kendim=eşi, Eşim=kullanıcı, Eşimle=ikisi; ayrıca Ailem ve Arkadaşlar. Diğer Kişiler ve İncelenecek ayrı tutulur. Kişi grupları İnsanlar bölümünde tekrar gösterilmez.

Yüzü seçilemeyen kareler için aynı klasör/arşivde en fazla 120 saniye yakınlık ve CLIP görsel benzerliğiyle seri önerisi üretilir. İlk 30 saniyede eşik 0,88; diğerlerinde 0,90. Doğrudan yüz eşleşmesi veya açık kullanıcı onayı dayanak olabilir. Otomatik seri önerileri zincirleme yayılmaz; çelişkiler incelemede kalır. Kimlik ve ilişki görünüşten tahmin edilmez.

Gerçek tasnif: Grup / Yıl / Türkçe ay adı / Etkinlik. Etkinlik yoksa Genel. Gruplama ve fiziksel taşıma ayrı onaylardır. Tarih belirsizlikleri ve model önerileri kullanıcı onayı bekler.

Yerel çöp işlemi doğrudan arşivdeki .zamora_cop_kutusu içine taşır; Drive trashed=True kullanır. Kalıcı silme yok. Günlük, değişiklik kontrolü ve geri alma korunur. Drive taşıma cevabı doğrulama içeriyorsa ek GET yapılmaz.

Son değişiklik: sayısal aylar Türkçe adlara çevrildi. Yerel Camera arşivindeki mevcut ay klasörleri ve iki veritabanındaki yollar güncellendi. Raporlar/ay_klasorleri.json yeniden adlandırma eşlemesini tutar; eski günlüklerin geri alınması bu eşlemeyi kullanır. Bu kişisel rapor GitHub'a yüklenmez; yerelde korunmalıdır.

## Korunacak yerel veriler
fotoarsiv.db, content_groups.db, face_profiles.db, credentials.json, token*.json, modeller, önbellekler, Raporlar, Yedekler, Arsiv ve orijinal fotoğraflar bu depoya dahil değildir. GitHub kod yedeğidir; fotoğraf/veritabanı yedeği değildir. Aynı bilgisayarda mevcut dosyalar korunarak devam edilmelidir.

## Doğrulama
İçerik/tasnif için 39 kontrol, ay adları/eski günlük uyumluluğu için 18 kontrol geçti. Yüz kaydı ve seri önerisi testleri ile arayüz akışları da ayrı çalıştırıldı. Canlı Drive taşıma/silme yerine taklit hizmet kullanıldı. Testler tests altında geçici görseller kullanır; kişisel fotoğraf ve erişim dosyalarını testlere eklemeyin.

## Yarın
Uygulamayı yeniden açıp Türkçe aylarla katalog/önizleme ve eski tasnifi geri alma akışını kontrol edin. Gerçek arşivde kullanıcı geri bildirimine göre yüz ve seri eşleştirmeyi değerlendirin; eşikleri doğruluk yüzdesi gibi sunmayın. Grup onayı ile gerçek klasörlere taşıma farkını arayüzde daha anlaşılır hale getirmek uygun sonraki iştir. Arayüzü daha fazla geliştirmek sonraya bırakılmıştı.
