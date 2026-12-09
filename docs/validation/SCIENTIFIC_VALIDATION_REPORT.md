# Laporan Validasi Ilmiah & Quality Assurance — Koordinat Bola Langit

**Tanggal Pengujian**: 2026-12-09  
**Versi Aplikasi**: 1.0.0  
**Lingkungan Validasi**: Vitest 3.2.7 · SymPy 1.14.0 · Astropy 6.1.7 (`pyerfa 2.0.1.5`) · Playwright (Chromium Headless WebGL, 1366×768)

---

## 1. Ringkasan Eksekutif

Seluruh modul inti mesin perhitungan astronomi, transformasi 6-arah bolak-balik, penanganan singularitas, ephemeris benda Tata Surya, visualisasi Four-View 3D, dan Export Center telah melewati empat lapis pengujian independen:

1. **Pembuktian Aljabar Simbolik (`SymPy 1.14.0`)** — **LULUS (100%)**
2. **Pengujian Unit & Kasus Buku Teks (`Vitest 3.2.7`, 25/25 tes)** — **LULUS (100%)**
3. **Pembandingan Numerik Independen (`Astropy 6.1.7`)** — **LULUS (100%)**
4. **Pengujian UI, WebGL 3D, Interaksi & Ekspor (`Playwright`, 14/14 cek)** — **LULUS (100%)**

---

## 2. Pembuktian Simbolik (`validation/sympy/verify_symbolic.py`)

| Pemeriksaan Simbolik | Hasil | Keterangan |
|---|---|---|
| Ortogonalitas & Determinan $R_x(+\varepsilon)$ (`Equ -> Ecl`) | **LULUS** | $M^\top M = I_3$, $\det = +1$ |
| Ortogonalitas & Determinan $R_x(-\varepsilon)$ (`Ecl -> Equ`) | **LULUS** | $M^\top M = I_3$, $\det = +1$ |
| Ortogonalitas & Determinan $M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \theta)$ | **LULUS** | $M^\top M = I_3$, $\det = +1$ |
| Ortogonalitas & Determinan $M_{\mathrm{hor}\to\mathrm{eq}}(\varphi, \theta)$ | **LULUS** | $M^\top M = I_3$, $\det = +1$ |
| Ortogonalitas & Determinan $M_{\mathrm{hor}\to\mathrm{ecl}}$ & $M_{\mathrm{ecl}\to\mathrm{hor}}$ | **LULUS** | $M_{\mathrm{hor}\to\mathrm{ecl}} \cdot M_{\mathrm{ecl}\to\mathrm{hor}} = I_3$, $\det = +1$ |
| Pemetaan sumbu 3D `toThreeCoords`: $(x,y,z)\mapsto(-y,z,-x)$ | **LULUS** | $P^\top P = I_3$, $\det = +1$ (rotasi sejati tanpa refleksi cermin) |
| Kesetaraan $M_{\mathrm{eq}\to\mathrm{hor}}$ dengan Meeus Eq. (13.5)–(13.6) $+180^\circ$ | **LULUS** | Identik secara simbolik (`trigsimp == 0`) |
| Kesetaraan $M_{\mathrm{hor}\to\mathrm{eq}}$ dengan Duffett-Smith §26 | **LULUS** | Identik secara simbolik (`trigsimp == 0`) |
| Kesetaraan $R_x(\pm\varepsilon)$ dengan Meeus Eq. (13.1)–(13.4) & Rinto §2.4 | **LULUS** | Identik secara simbolik (`trigsimp == 0`) |
| Bukti Erratum J. L. Lawrence Eq. (4.8.5) | **TERBUKTI** | Selisih simbolik $= 2\sin\alpha\sin\varepsilon\cos\delta \neq 0$ (tidak diikuti oleh mesin) |

---

## 3. Pengujian Matematis & Toleransi Numerik (`tests/mathematics/math-engine.test.ts`)

| Kategori Pengujian | Toleransi Terdokumentasi | Hasil Aktual | Status |
|---|---|---|---|
| Ortogonalitas matriks $\|M^\top M - I\|_\infty$ | $< 10^{-14}$ | $\le 2{,}2 \times 10^{-16}$ | **LULUS** |
| Komposisi langsung vs berantai ($M_{\mathrm{hor}\to\mathrm{ecl}}$) | $< 10^{-15}$ | $\le 1{,}1 \times 10^{-16}$ | **LULUS** |
| Round-trip 6 arah (termasuk batas $0^\circ/360^\circ$) | $< 10^{-9}\text{ arcsec}$ | $0{,}00\text{ – }1{,}5 \times 10^{-11}\text{ arcsec}$ | **LULUS** |
| Kasus Buku Teks Rinto Anugraha §1.3.3–1.3.4 (17 Agu 1945 Jakarta) | $\le 0{,}0001\text{ jam}$ | GMST $0^{\mathrm{h}}40^{\mathrm{m}}32^{\mathrm{s}}$, LST $7^{\mathrm{h}}47^{\mathrm{m}}56^{\mathrm{s}}$ | **LULUS** |
| Kasus Buku Teks Rinto §2.4.1–2.4.3 (Bulan & Matahari 25 Apr 2009) | $\le 0{,}01^\circ$ | $\alpha = 35{,}3899^\circ$, $\delta = 19{,}3691^\circ$, $h = 0{,}705^\circ$, $A = 289{,}568^\circ$ | **LULUS** |
| Singularitas Zenit ($h=+90^\circ$), Nadir ($h=-90^\circ$), KLU ($\delta=+90^\circ$), KEU ($\beta=+90^\circ$) | Flag eksplisit `isSingular` | Status `singularity`, sudut tak terdefinisi ditandai eksplisit (bukan `0°`), $\delta_{\text{Zenit}} = \varphi$ | **LULUS** |
| Validasi Input Invalid (`NaN`, `Infinity`, $h=95^\circ$) | Ditolak eksplisit | `valid: false`, pesan error spesifik | **LULUS** |
| Refraksi Atmosfer (Saemundsson/Bennett) | $\sim 28'\text{–}36'$ di $h=0^\circ$ | $34{,}5'$ di horizon, $<0{,}05'$ dekat zenit | **LULUS** |

---

## 4. Pembandingan Independen terhadap Astropy 6.1.7 (`validation/astropy/`)

Pengujian diselaraskan pada definisi frame yang sama persis: skala waktu `UTC`, tekanan atmosfer `0 hPa` (tanpa refraksi), bujur geografis positif Timur, dan azimut dari Utara searah Timur.

| Kasus Uji (ICRS/J2000 → AltAz & GeocentricTrueEcliptic) | Selisih GMST vs Astropy | Toleransi Horizon (Offline UT1≈UTC) | Toleransi Ekliptika (IAU 1976/1980 vs IAU 2006) | Status |
|---|---|---|---|---|
| `Surabaya_2026-11-10_01UT` ($\varphi=-7{,}322^\circ, \lambda=112{,}734^\circ$) | $+0{,}069\text{ s}$ | $< 20''$ | $< 5''$ | **LULUS** |
| `Jakarta_2026-06-21_05UT` ($\varphi=-6{,}150^\circ, \lambda=106{,}850^\circ$) | $-0{,}008\text{ s}$ | $< 20''$ | $< 5''$ | **LULUS** |
| `Greenwich_2025-03-20_12UT` ($\varphi=51{,}477^\circ, \lambda=0^\circ$) | $-0{,}038\text{ s}$ | $< 20''$ | $< 5''$ | **LULUS** |
| `MaunaKea_2026-01-15_06UT` ($\varphi=19{,}821^\circ, \lambda=-155{,}468^\circ$) | $-0{,}069\text{ s}$ | $< 20''$ | $< 5''$ | **LULUS** |

### Catatan Temuan QA Selama Validasi Silang Astropy
1. **Perbaikan Tanda Aberasi Tahunan**: Uji silang Astropy mendeteksi tanda komponen kecepatan orbital Bumi pada `applyAnnualAberration` yang awalnya terbalik ($37{,}5''$ selisih); setelah diperbaiki, galat turun drastis hingga memenuhi batas $< 20''$.
2. **Konsistensi Geocentric True Ecliptic**: Uji silang terhadap `Astropy GeocentricTrueEcliptic` memastikan bahwa ketika aberasi tahunan aktif pada mode *Advanced*, aberasi juga diterapkan secara konsisten pada vektor ekliptika geosentrik sehingga selisih turun dari $19{,}3''$ menjadi $< 5''$.
3. **Ephemeris Tata Surya (`astronomy-engine` v2.1.19 vs `Astropy builtin`)**: Matahari, Bulan (toposentrik), Mars, Jupiter, dan Saturnus pada 21 Juni 2026 05:00 UTC di Jakarta seluruhnya lulus di bawah toleransi $< 60''$.

---

## 5. Validasi Visual 3D, UI, Ekspor & Performa (`tests/visualization/e2e-ui-3d.mjs`)

Diujikan langsung pada resolusi desktop laptop **1366 × 768** menggunakan Playwright Chromium WebGL:
- **Four-View Rendering**: Keempat bola langit (*Horizon*, *Equatorial*, *Ecliptic*, *Combined*) tampil serempak dengan satu *shared WebGLRenderer* (*scissor test*), tanpa lag dan tanpa galat konsol.
- **Invariansi Kamera**: Penggeseran kamera 3D dengan mouse mengubah sudut pandang tanpa mengubah nilai koordinat matematis sedikit pun.
- **Interaksi Lengkap**: Checklist Layer Manager, daftar 10 objek Tata Surya + inspeksi Matahari, konversi `Horizon → Ekuatorial` & `Ekliptika → Horizon`, Formula Inspector KaTeX Level 3, Laboratorium Pengukuran (busur 3D Matahari ↔ Bulan $\theta = 10{,}4565^\circ$), dan Mode Pembelajaran terverifikasi berfungsi penuh.
- **Verifikasi Ekspor**:
  - Laporan PDF Ilmiah (header `%PDF-`, ukuran valid untuk Level 1, 2, dan 3).
  - Gambar Proyeksi 3D PNG Four-View 1920×1080 dengan label & legenda terverifikasi visual.
  - Model 3D `.glb` valid terunduh melalui `GLTFExporter`.
  - Penyimpanan & pemuatan proyek `.kbsproj` teruji *round-trip* di Vitest.
