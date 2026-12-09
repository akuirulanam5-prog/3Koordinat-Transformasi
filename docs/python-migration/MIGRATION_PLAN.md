# Rencana Migrasi ke Native Python 3.10 Desktop — Koordinat Bola Langit v2.0.0

Dokumen ini merinci rencana migrasi penuh dari implementasi awal berbasis web/Tauri (React + TypeScript + Three.js + Tauri v2) menuju perangkat lunak desktop Windows **native Python 3.10** menggunakan **PySide6**, **PyVista/VTK**, **NumPy/SciPy**, **Astropy/SymPy**, **Skyfield + JPL SPK**, **ReportLab**, **PyInstaller**, dan **Inno Setup 6**.

---

## 1. Aset Ilmiah & Legacy Reference yang Dipertahankan

Seluruh hasil audit dan pengujian dari versi sebelumnya tetap dipertahankan utuh di direktori proyek:
- `Referensi/` (6 buku teks astronomi klasik) & `Contoh apk/` (2 gambar perkuliahan).
- `docs/scientific-reference-audit/` (7 dokumen audit ilmiah termasuk erratum J. L. Lawrence Eq. 4.8.5–4.8.6).
- `validation/sympy/` & `validation/astropy/astropy_reference.json` (digunakan kembali sebagai *regression fixtures* independen!).
- Source code Tauri/TypeScript lama (`src/`, `src-tauri/`, `tests/`) dipertahankan sebagai *legacy reference* tanpa dihapus.

---

## 2. Pemetaan Arsitektur: Versi Lama (v1.0) → Native Python 3.10 (v2.0)

| Modul | Legacy (v1.0 Web/Tauri) | Native Python 3.10 (v2.0) |
|---|---|---|
| **Runtime** | Node/Vite + Edge App Mode | **Python 3.10.11 native executable** (`PyInstaller --onedir`) |
| **GUI Framework** | React + HTML/CSS | **PySide6 (Qt 6 Widgets)** — `QMainWindow`, `QDockWidget`, `QSplitter`, `QTabWidget`, `QTreeWidget`, QSS tema gelap/terang |
| **3D Engine** | Three.js (WebGL) | **PyVista + VTK + PyVistaQt (`QtInteractor`)** — OpenGL native, 4 viewport independen/sinkron |
| **Math Engine** | TypeScript (`src/core/`) | **Python + NumPy + SciPy** (`python_app/kbs/core/`) — vektor satuan tangan kanan, 6 matriks ortogonal $\det=+1$, deteksi singularitas |
| **Ephemeris** | `astronomy-engine` (JS) | **Skyfield + JPL SPK (`de421.bsp`)** lokal offline di `python_app/assets/ephemeris/` |
| **Formula Renderer** | KaTeX (browser) | **Matplotlib MathText** offline dirender ke `QPixmap` beresolusi tinggi |
| **PDF Report** | jsPDF | **ReportLab** native Python (16 komponen ilmiah, Level 1/2/3) |
| **3D Export** | `GLTFExporter` | **PyVista / VTK** (`.vtp`/`.vtk`/`.obj`/`.ply` + PNG resolusi kustom & Four-View 2×2 via Pillow) |
| **Testing** | Vitest + Playwright | **pytest + pytest-qt** + validasi silang Astropy 6.1.7 & SymPy 1.14.0 |
| **Packaging** | C# Launcher + Inno Setup | **PyInstaller `--onedir`** → **Inno Setup 6** (`release/KoordinatBolaLangit-Setup-2.0.0.exe`) |

---

## 3. Tahapan Eksekusi

1. **Phase 0**: Audit Python 3.10.11, pembuatan `.venv-kbs310`, instalasi dependensi teruji, unduh kernel JPL `de421.bsp` ke `python_app/assets/ephemeris/`, dan pembuatan `requirements-lock.txt` + `environment-report.md`.
2. **Phase 1–2**: Porting penuh `python_app/kbs/core/` (angles, vectors, matrices, astronomical_time, coordinates, transformations + Formula Trace, spherical_geometry, ephemeris Skyfield) dan verifikasi `pytest` + Astropy + SymPy.
3. **Phase 3–4**: Mesin visualisasi 3D `PyVista + VTK + QtInteractor` untuk 4 bola langit (Horizon, Equatorial, Ecliptic, Combined), Layer Manager hierarkis, kamera independen/sinkron, dan 10 objek Tata Surya 3D (Matahari, Bulan dengan terminator fase geometris, planet + cincin Saturnus).
4. **Phase 5–6**: Antarmuka PySide6 (4 workspace, 5 tab kanan, Formula Inspector MathText, Measurement Lab, Learning Bar, Export Center PDF/CSV/JSON/TXT/MD/PNG/3D/Proyek `.kbsproj`).
5. **Phase 7–8**: Pengujian `pytest` + `pytest-qt`, pengambilan tangkapan layar aplikasi berjalan nyata, packaging PyInstaller `--onedir`, kompilasi Inno Setup 6 (`release/KoordinatBolaLangit-Setup-2.0.0.exe`), dan uji pasang/copot nyata.
