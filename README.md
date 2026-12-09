# Koordinat Bola Langit

**Desktop Scientific Astronomy Software — 3D Coordinate Transformation & Simulation Laboratory**

Aplikasi desktop ilmiah untuk mempelajari, menghitung, mentransformasikan secara bolak-balik, mengukur, dan memvisualisasikan tiga sistem koordinat bola langit utama:

- **Sistem Koordinat Horizon (`SKH`)** — Altitude ($h$), Azimuth ($A$, Utara = $0^\circ$ searah Timur), Zenit, Nadir, Meridian Pengamat, Lingkaran Vertikal.
- **Sistem Koordinat Ekuatorial (`SKE`)** — Asensio Rekta ($\alpha$), Deklinasi ($\delta$), Sudut Jam ($H$), Ekuator Langit, KLU/KLS, Titik Ekuinoks Vernal ($\Upsilon$).
- **Sistem Koordinat Ekliptika (`SKEk`)** — Bujur Ekliptika ($\lambda$), Lintang Ekliptika ($\beta$), Bidang Ekliptika, KEU/KES, Kemiringan Ekliptika ($\varepsilon$).

---

## Fitur Utama

1. **Four-View Celestial Sphere (3D Three.js Single-Renderer Scissor Architecture)**:
   - Empat bola langit tersinkron secara bersamaan: *Horizon Sphere*, *Equatorial Sphere*, *Ecliptic Sphere*, dan *Combined Celestial Sphere*.
   - Mode tata letak: `4-View`, `3-View`, `2-View`, `1-View`, dan `Focus View`.
   - Kamera independen maupun tersinkronisasi (`Sync`), proyeksi Perspektif/Ortografik, preset sudut pandang, serta kontrol mouse & keyboard.
2. **Mesin Transformasi 6-Arah Bolak-Balik**:
   - Horizon ↔ Ekuatorial, Ekuatorial ↔ Ekliptika, Horizon ↔ Ekliptika melalui satu sumber kebenaran berbasis vektor satuan dan matriks rotasi ortogonal $3\times 3$ ($\det = +1$).
   - Dua tingkat model astronomi: **Basic / Edukasi** dan **Advanced / IAU** (Presesi IAU 1976, Nutasi IAU 1980, GAST, Aberasi Tahunan, dan Refraksi Atmosfer Saemundsson/Bennett).
   - Deteksi eksplisit singularitas geometris (Zenit, Nadir, KLU/KLS, KEU/KES) dan verifikasi *round-trip* otomatis.
3. **Layer Manager Hierarkis**: Kontrol visibilitas real-time untuk seluruh bidang, lingkaran besar/kecil, sumbu, vektor, segitiga bola $Z\text{–}P\text{–}X$, dan label — secara global maupun per-viewport.
4. **Objek Astronomis 3D Real-Time (`astronomy-engine`)**: Matahari, Bulan (dengan terminator fase sesuai geometri Matahari–Bumi–Bulan & paralaks toposentrik), Merkurius, Venus, Mars, Jupiter, Saturnus (dengan cincin), Uranus, Neptunus, dan Pluto.
5. **Formula Inspector (3 Tingkat Kedalaman, Offline KaTeX)**: Level 1 (Hasil Akhir), Level 2 (Rumus Utama + Substitusi), dan Level 3 (Penurunan Lengkap, Matriks, Validasi Round-Trip, dan Sumber Buku).
6. **Geometric Measurement Laboratory**: Pengukuran separasi sudut bola langsung pada bola 3D atau antarobjek, sudut dihedral bidang, dan geometri lingkaran kecil.
7. **Export Center & Proyek Lokal**: Ekspor Laporan PDF Ilmiah, CSV, JSON, Markdown, Proyeksi PNG (individual & Four-View 2×2 hingga QHD), Model 3D GLB/glTF, serta Simpan/Buka sesi `.kbsproj`.

---

## Cara Menjalankan

### Mode Pengembangan Web / Preview (Node.js 20+)
```powershell
npm.cmd install
npm.cmd run dev        # Jalankan server pengembangan di http://127.0.0.1:1420
npm.cmd test           # Jalankan 25 pengujian matematis, Astropy cross-check & ekspor
npm.cmd run build      # Bangun bundel produksi offline di dist/
```

### Mode Desktop Windows (Tauri 2)
Prasyarat lokal Windows untuk kompilasi native Tauri 2:
- Node.js (terpasang: v24.20.0)
- Microsoft Edge WebView2 Runtime (terpasang)
- Visual Studio C++ Build Tools (MSVC)
- Rust Toolchain (`rustup` / `cargo` — https://rustup.rs)

```powershell
npm.cmd run tauri dev      # Jalankan aplikasi desktop Windows secara lokal
npm.cmd run tauri build    # Bangun installer Windows (.exe NSIS dan .msi)
```

---

## Struktur Direktori

- `Referensi/` — 6 buku teks astronomi referensi asli pengguna (dipertahankan utuh).
- `docs/scientific-reference-audit/` — 7 dokumen hasil audit referensi ilmiah.
- `docs/validation/` — Laporan validasi ilmiah & tangkapan layar QA langsung.
- `docs/user-manual/` — Manual pengguna lengkap berbahasa Indonesia.
- `src/core/` — Mesin matematis & astronomi murni TypeScript (tanpa ketergantungan Three.js/UI).
- `src/visualization/` — Mesin 3D Four-View Three.js, geometri bola, dan objek astronomis prosedural.
- `src/panels/` — Panel UI ilmiah (Input/Observer, Inspector, Layer Manager, Objects, Formula, Measurement, Export).
- `src-tauri/` — Backend desktop Tauri v2 (Rust IPC, dialog file native, capabilities keamanan minimum).
- `validation/` — Skrip verifikasi simbolik SymPy (`sympy/`) dan pembanding independen Astropy (`astropy/`).
- `tests/` — Suite pengujian Vitest & Playwright E2E/WebGL.
