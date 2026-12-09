# Asumsi Matematis dan Astronomis

Dokumen ini menjabarkan secara transparan seluruh asumsi, domain validitas, dan batas presisi yang menyertai model perhitungan pada aplikasi **Koordinat Bola Langit**.

---

## 1. Asumsi Geometris Dasar (Berlaku pada Mode Basic & Transformasi Bola)

1. **Bola Langit Satuan Ideal**: Arah benda langit dimodelkan sebagai titik pada bola satuan $S^2 = \{\mathbf{r} \in \mathbb{R}^3 : \|\mathbf{r}\| = 1\}$. Untuk transformasi murni antarkerangka pada epoch yang sama, jarak fisik $d \to \infty$ (tidak ada paralaks diurnal maupun tahunan kecuali diaktifkan secara eksplisit pada mode ephemeris/toposentrik).
2. **Aritmetika IEEE 754 Double Precision (64-bit)**: Seluruh sudut internal diproses dalam **radian** menggunakan `number` 64-bit (~15–17 digit signifikan). Input `arcsin` di-clamp secara aman ke $[-1, +1]$ hanya untuk mengatasi galat pembulatan kecil ($|\cdot| \le 1 + 10^{-12}$).
3. **Normalisasi Vektor**: Setiap vektor hasil transformasi ortogonal mempertahankan $\|\mathbf{r}\| = 1$ hingga $\sim 10^{-15}$, dan dinormalisasi ulang sebelum ekstraksi koordinat bola apabila terjadi akumulasi komposisi.

---

## 2. Asumsi Skala Waktu & Rotasi Bumi

1. **Aproksimasi $\text{UT1} \approx \text{UTC}$ (Offline)**:
   - Karena aplikasi harus berjalan 100% lokal tanpa koneksi internet dan tanpa tabel IERS Bulletin A/B terbaru yang diunduh saat runtime, perhitungan waktu sideris dalam mode *Basic* dan *Advanced* mengasumsikan $|\text{UT1} - \text{UTC}| < 0{,}9\,\text{s}$ (batas pemeliharaan detik kabisat UTC).
   - Implikasi akurasi: selisih maksimum akibat $|\text{UT1} - \text{UTC}| \le 0{,}9\,\text{s}$ terhadap azimut/sudut jam adalah $\le 13{,}5''$ busur. Keterbatasan ini dinyatakan secara jujur pada panel metadata dan laporan ekspor.
2. **Skala Waktu Dinamis ($\Delta T = \text{TT} - \text{UT}$)**:
   - Untuk perhitungan ephemeris (`astronomy-engine`) dan model presesi/nutasi lanjutan, digunakan polinomial $\Delta T$ Espenak & Meeus (terintegrasi dalam `astronomy-engine` dan modul `astronomical-time`), yang akurat dalam orde beberapa detik pada rentang 1900–2100 M.
3. **Gerak Kutub (*Polar Motion*)**:
   - Komponen gerak kutub Bumi ($x_p, y_p < 0{,}5''$) tidak dimodelkan karena memerlukan data observasi IERS terkini.

---

## 3. Asumsi Model Lanjutan (*Advanced Astronomical Model*)

| Komponen | Model / Algoritma | Sumber | Rentang Validitas | Estimasi Akurasi |
|---|---|---|---|---|
| **Presesi** | Matriks presesi ekuatorial IAU 1976 (Lieske 1979) | `REF-01` Ch. 21, `REF-02` §1.4.1.5 | 1500–2500 M | $< 0{,}5''$ terhadap IAU 2006 dalam rentang $\pm 200$ tahun dari J2000 |
| **Nutasi** | Seri nutasi ringkas IAU 1980 (4 suku utama $\Omega, 2L_\odot, 2L'_{\text{Moon}}, 2\Omega$) | `REF-01` Ch. 22, p. 144 | 1800–2200 M | $\approx 0{,}5''$ pada $\Delta\psi$ dan $\approx 0{,}1''$ pada $\Delta\varepsilon$ |
| **Mean Obliquity** | Polinomial kubik IAU 1976 / JPL | `REF-01` Eq. (22.2), `REF-06` Eq. (4.8.2) | 1800–2200 M | $< 0{,}01''$ dalam $\pm 100$ tahun dari J2000 |
| **Aberasi Tahunan** | Pendekatan kecepatan orbit Bumi melingkar/elips ($\kappa = 20{,}49552''$) | `REF-01` Ch. 23, Eq. (23.2)–(23.3) | 1800–2200 M | $\approx 0{,}3''$ |
| **Refraksi Atmosfer** | Rumus Saemundsson (true $\to$ apparent) & Bennett (apparent $\to$ true) | `REF-01` Ch. 16, Eq. (16.3)–(16.4) | $h > 0^\circ$ (diandalkan untuk $h > 5^\circ$) | $\approx 0{,}1'$ untuk $h > 15^\circ$; $\approx 1'$ dekat horizon ($h \approx 0^\circ$) |
| **Ephemeris Tata Surya** | `astronomy-engine` v2.1.19 (berbasis VSOP87 / NOVAS C 3.1 / ELP/MPP02) | Don Cross (`cosinekitty/astronomy`, lisensi MIT) | $\pm 1000$ tahun dari J2000 | $\le 1'$ (umumnya $\sim 1''\text{–}10''$) terhadap JPL Horizons |

---

## 4. Asumsi Visualisasi 3D

1. **Proyeksi Arah pada Bola Satuan**: Matahari, Bulan, dan planet ditampilkan pada **arah pandang (*line of sight*) yang benar** pada bola langit satuan ($R_{\text{sphere}} = 1{,}0$), bukan menurut skala jarak tata surya yang sesungguhnya.
2. **Skala Ukuran Marker**: Diameter bola 3D Matahari, Bulan, dan planet diperbesar secara terkontrol agar mudah diamati dan dipilih di viewport. Aplikasi secara eksplisit mencantumkan keterangan bahwa ukuran dan jarak visual bukan skala fisik sebenarnya.
3. **Orientasi Fase Bulan**: Terminator pencahayaan pada model 3D Bulan dihitung dari vektor arah Matahari aktual relatif terhadap Bulan dan Bumi pada waktu observasi, sehingga fase (sabit, perbani, purnama, mati) dan fraksi iluminasi sesuai dengan geometri astronomis.
