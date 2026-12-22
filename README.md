<p align="center">
  <img src="mizansen/assets/mizansen.png" alt="Mizansen Logo" width="96" height="96" />
</p>

<h1 align="center">Mizansen</h1>

<p align="center">
  <strong>Windows için tamamen yerel çalışan fotoğraf/video arşivi, yüz eşleştirme, akıllı gruplama ve klasör tasnifi uygulaması.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/PySide6-Qt6-41CD52?logo=qt&logoColor=white" alt="PySide6" />
  <img src="https://img.shields.io/badge/ONNX%20Runtime-Local%20AI-005CED" alt="ONNX Runtime" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-indigo" alt="MIT License" />
</p>

<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/Dil-Türkçe-E30A17?style=for-the-badge" alt="Türkçe" /></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-2563EB?style=for-the-badge" alt="English" /></a>
</p>

---

## Öne Çıkan Özellikler

- **Yerel Yüz Eşleştirme & Kişi Klasörleri:** Arşiv bazında tanıtılan kişi örnekleriyle yerel ONNX/OpenCV tabanlı yüz önerileri; belirsiz eşleşmeler otomatik karar yerine inceleme kuyruğunda kalır.
- **Güvenli Fiziksel Tasnif:** Ayrı kullanıcı onayıyla `Grup / Yıl / Türkçe Ay / Etkinlik` klasör düzenini oluşturur (`TASNIF_KULLANIM.md`).
- **Dahili Önizleme & Netlik Önerisi:** Fotoğraf ve video önizlemesi ana pencere içindedir; aynı çekim serisindeki kareler arasında en net olanı önerir, hiçbir fotoğrafı otomatik silmez.
- **Google Drive & Yerel Arşiv Desteği:** Fotoğrafları uygulamaya yüklemeden kendi arşivlerinde yönetir; yerel çöp kutusu ve işlem günlüğünden güvenli geri alma sunar.
- **Hızlı Katalog Araması:** Dosya adı, klasör, tarih ve içerik gruplarını tüm seçili katalogda tarar.

---

## Kurulum & Çalıştırma

```powershell
git clone https://github.com/mburakharput/Mizansen.git
cd Mizansen
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe scripts/download_models.py
.\.venv\Scripts\python.exe main.py
```

### Testleri Çalıştırma
```powershell
.\testleri_çalıştır.bat
```

---

## Proje Yapısı

```text
Mizansen/
├── main.py                  # Tek giriş noktası
├── mizansen/                # Ana uygulama paketi
├── models/                  # Yerel yüz/görüntü analiz modelleri
├── scripts/                 # Model indirme ve yardımcı betikler
├── packaging/               # Windows paketleme yapılandırması
├── tests/                   # Birim ve entegrasyon testleri
├── build_exe.py             # PyInstaller EXE derleme betiği
└── AKILLI_GRUPLAR_KULLANIM.md / YUZ_TANIMA_KULLANIM.md / TASNIF_KULLANIM.md
```

---

## İndirme

Yayınlanmış Windows sürümleri [Software Releases](https://github.com/mburakharput/Software-Releases) deposunda sunulmaktadır.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
