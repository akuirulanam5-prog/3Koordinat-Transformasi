# Manual Pengguna — Koordinat Bola Langit v1.0.0

**Koordinat Bola Langit** adalah perangkat lunak laboratorium astronomi bola 3D berbasis desktop untuk mempelajari, menghitung, mentransformasikan bolak-balik, dan memvisualisasikan tiga sistem koordinat langit utama secara serempak dan *offline*.

---

## 1. Memulai & Navigasi Antarmuka

Antarmuka dibagi menjadi empat area fungsional:

1. **Top Navigation Bar**:
   - **Workspace**: pilih antara `Transform` (konversi cepat & inspektor), `Explore` (eksplorasi objek tata surya), `Measurement` (alat ukur sudut bola), dan `Learning` (animasi transformasi basis & eksperimen lintang).
   - **Layout Viewport**: `4-View` (2×2 serempak), `3-View`, `2-View`, `1-View`, serta tombol pilihan bola (`SKH`, `SKE`, `SKEk`, `Gab.`).
   - **Kontrol Kamera Global**: `Sync` (sinkronisasi rotasi kamera di semua viewport), `Persp/Ortho` (proyeksi perspektif atau ortografik), Reset semua kamera, dan kualitas grafis (`Low`, `Balanced`, `High`).
   - **Berkas & Tema**: Simpan proyek (`.kbsproj`), Buka proyek, **Ekspor** (Export Center), dan Mode Gelap/Terang.
2. **Panel Kiri (Input & Pengamat)**:
   - Pemilih contoh kasus pembelajaran (termasuk contoh buku teks *Mekanika Benda Langit* karya Rinto Anugraha dan kasus perkuliahan Surabaya).
   - Pemilihan Sistem Awal & Sistem Tujuan (6 arah bolak-balik) + tombol Tukar/Balikkan (`⇄`).
   - Parameter Pengamat (lintang $\varphi$, bujur $\lambda$ positif ke Timur, elevasi, zona waktu, dan *slider* eksperimen lintang).
   - Parameter Waktu Observasi (tanggal, jam lokal, tombol "Sekarang", serta kontrol **Simulasi Gerak Semu Harian**).
   - Pemilih Model Astronomi: **Basic / Edukasi** atau **Advanced / IAU** (Presesi, Nutasi, Epoch J2000/MOD/TOD, Aberasi, dan Refraksi Atmosfer default nonaktif).
3. **Area Tengah (Four-View 3D Celestial Sphere)**:
   - Menampilkan **Horizon Sphere (Biru)**, **Equatorial Sphere (Teal)**, **Ecliptic Sphere (Amber)**, dan **Combined Celestial Sphere**.
   - Navigasi mouse: klik-kiri seret untuk memutar, gulir (*scroll*) untuk zoom, klik-kanan seret untuk geser (*pan*), klik langsung objek langit untuk memilihnya.
   - Navigasi keyboard (saat viewport difokuskan): panah `← ↑ ↓ →` untuk memutar, `+`/`-` untuk zoom, `R` untuk reset kamera.
4. **Panel Kanan (5 Tab)**:
   - **Koordinat**: Inspektor terpadu ketiga sistem koordinat, segitiga bola astronomis $Z\text{–}P\text{–}X$, sudut dihedral bidang, dan metadata objek terpilih.
   - **Layer**: Checklist hierarkis seluruh garis, lingkaran, bidang, sumbu, dan geometri lanjutan secara global maupun per-viewport.
   - **Objek**: Kontrol visibilitas real-time untuk Matahari, Bulan (dengan iluminasi fase geometris), Merkurius, Venus, Mars, Jupiter, Saturnus (bercincin), Uranus, Neptunus, dan Pluto.
   - **Rumus**: *Formula Inspector* dengan 3 tingkat kedalaman (L1 Hasil Akhir, L2 Rumus Utama, L3 Penurunan Lengkap) yang dirender offline menggunakan KaTeX langsung dari *Calculation Trace* mesin matematis.
   - **Ukur**: Laboratorium Pengukuran Bola (klik 2 titik langsung pada bola 3D atau pilih pasangan objek) lengkap dengan busur lingkaran besar 3D dan rumus substitusi.

---

## 2. Konvensi Koordinat

- **Azimut ($A$)**: $0^\circ$ di Utara, meningkat searah jarum jam ke Timur ($90^\circ$), Selatan ($180^\circ$), Barat ($270^\circ$). Padanan konvensi Selatan ($A_s$, Meeus) ditampilkan sebagai informasi tambahan.
- **Altitude ($h$)**: $0^\circ$ di horizon, $+90^\circ$ di Zenit, $-90^\circ$ di Nadir.
- **Asensio Rekta ($\alpha$)**: $0^{\mathrm{h}}\text{–}24^{\mathrm{h}}$ dari Titik Ekuinoks Vernal ($\Upsilon$) ke Timur.
- **Deklinasi ($\delta$)**: $-90^\circ$ (KLS) hingga $+90^\circ$ (KLU).
- **Bujur Ekliptika ($\lambda$)**: $0^\circ\text{–}360^\circ$ dari $\Upsilon$ sepanjang bidang ekliptika; **Lintang Ekliptika ($\beta$)**: $-90^\circ\text{–}+90^\circ$.
- **Bujur Geografis**: Positif ke Timur ($+\text{BT}$), negatif ke Barat ($-\text{BB}$) sesuai IAU 1982.

---

## 3. Ekspor Laporan, Proyeksi 3D & Proyek

Klik tombol **Ekspor** pada bilah atas untuk membuka **Export Center**:
- **Laporan Perhitungan**: Unduh PDF ilmiah (memuat 16 komponen standar dengan pilihan kedalaman Level 1/2/3), CSV, JSON, atau Markdown.
- **Proyeksi Gambar 3D (PNG)**: Ekspor Four-View 2×2 atau masing-masing bola individual pada resolusi HD/Full HD/QHD dengan opsi latar transparan.
- **Model 3D (GLB)**: Ekspor geometri scene 3D ke format `.glb` untuk dibuka di Blender atau penampil glTF lain.
- **Proyek Lokal (`.kbsproj`)**: Simpan dan buka kembali seluruh kondisi sesi penelitian atau praktikum Anda.
