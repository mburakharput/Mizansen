<p align="center">
  <img src="mizansen/assets/mizansen.png" alt="Mizansen Logo" width="96" height="96" />
</p>

<h1 align="center">Mizansen</h1>

<p align="center">
  <strong>A fully local Windows application for photo and video archiving, face matching, smart grouping, and folder organization.</strong>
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

## Key Features

- **Local Face Matching & Person Folders:** Local ONNX/OpenCV-based face suggestions using person samples registered for each archive; uncertain matches remain in a review queue rather than being decided automatically.
- **Safe Physical Organization:** Creates a `Group / Year / Turkish Month / Event` folder structure with separate user approval (`TASNIF_KULLANIM.md`).
- **Built-in Preview & Sharpness Suggestions:** Photo and video previews are integrated into the main window; the application suggests the sharpest image in a shooting sequence and never automatically deletes photos.
- **Google Drive & Local Archive Support:** Manage photos in their existing archives without uploading them to the application; safely undo operations using the local trash and operation log.
- **Fast Catalog Search:** Searches filenames, folders, dates, and content groups throughout the selected catalog.

---

## Installation & Usage

```powershell
git clone https://github.com/mburakharput/Mizansen.git
cd Mizansen
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe scripts/download_models.py
.\.venv\Scripts\python.exe main.py
```

### Running Tests
```powershell
.\testleri_çalıştır.bat
```

---

## Project Structure

```text
Mizansen/
├── main.py                  # Single entry point
├── mizansen/                # Main application package
├── models/                  # Local face/image analysis models
├── scripts/                 # Model download and utility scripts
├── packaging/               # Windows packaging configuration
├── tests/                   # Unit and integration tests
├── build_exe.py             # PyInstaller EXE build script
└── AKILLI_GRUPLAR_KULLANIM.md / YUZ_TANIMA_KULLANIM.md / TASNIF_KULLANIM.md
```

---

## Download

Published Windows releases are available in the [Software Releases](https://github.com/mburakharput/Software-Releases) repository.

---

## License

This project is licensed under the [MIT License](LICENSE).
