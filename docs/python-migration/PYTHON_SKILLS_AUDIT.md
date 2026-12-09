# Audit Skills untuk Migrasi Native Python 3.10

Dokumen ini mencatat pemilihan *Agent Skills* yang aktif dan dinonaktifkan untuk pengembangan **Koordinat Bola Langit — Python 3.10 Edition (v2.0.0)**.

---

## 1. Skills yang Digunakan pada Migrasi Python

| Skill | Lokasi | Tahap Penggunaan | Peran |
|---|---|---|---|
| `astropy` | `.agents/skills/astropy/SKILL.md` | Phase 2, 7 | Panduan penggunaan `SkyCoord`, `AltAz`, `GeocentricTrueEcliptic`, `EarthLocation`, `Time` sebagai pembanding independen dan kontrol frame/skala waktu. |
| `sympy` | `.agents/skills/sympy/SKILL.md` | Phase 2, 7 | Verifikasi simbolik ortogonalitas 6 matriks transformasi dan kesetaraan persamaan trigonometri bola. |
| `scientific-visualization` | `.agents/skills/scientific-visualization/SKILL.md` | Phase 3, 5, 6 | Prinsip visualisasi ilmiah jujur, kontras aksesibel, skema warna konsisten (Horizon biru, Ekuatorial teal, Ekliptika amber), serta standar ekspor gambar. |
| `scientific-writing` | `.agents/skills/scientific-writing/SKILL.md` | Phase 0, 7, 8 | Dokumentasi migrasi, laporan validasi ilmiah, laporan uji installer, dan manual pengguna tanpa klaim tanpa bukti. |
| `literature-review` | `.agents/skills/literature-review/SKILL.md` | Phase 0 | Mempertahankan integritas sitasi dan rujukan 6 buku teks di `Referensi/`. |

## 2. Skills yang Sengaja Dinonaktifkan pada Implementasi Baru (v2.0)

Sesuai Mandat Final §2 & §6, seluruh skills khusus stack web/Tauri berikut **tidak digunakan** pada implementasi Python native v2.0 (hanya dipertahankan di `.agents/skills/` sebagai arsip *legacy*):
- `tauri-*` (11 skills Tauri/Rust).
- `threejs-*` (10 skills Three.js/WebGL).
- `better-web-ui-main`, `ui-ux-pro-max-skill-main`, `design-slop-main` (tetap menjadi prinsip umum anti-clutter/hairline 1px pada styling Qt QSS, namun tidak dipakai untuk menghasilkan kode web/React).

## 3. Catatan Ketersediaan Skills Khusus PySide6 / PyVista / VTK / PyInstaller / Inno Setup

- Tidak ditemukan *Agent Skill* lokal berformat `SKILL.md` khusus untuk PySide6, PyVistaQt, VTK, Skyfield, PyInstaller, atau Inno Setup pada direktori `.agents/skills/`.
- Sesuai aturan §6 (*"Jangan menganggap setiap repository Python atau VTK otomatis merupakan Agent Skill. Gunakan dokumentasi resmi jika skill khusus tidak tersedia."*), implementasi modul-modul tersebut mengacu langsung pada dokumentasi resmi PySide6, PyVista, PyVistaQt, VTK, Skyfield, ReportLab, PyInstaller, dan Inno Setup 6, serta diverifikasi langsung pada environment `.venv-kbs310`.
