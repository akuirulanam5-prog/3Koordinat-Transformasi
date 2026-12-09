# Konvensi Sistem Koordinat — Koordinat Bola Langit

Dokumen ini mendefinisikan **satu sumber kebenaran (*single source of truth*)** untuk konvensi sudut, arah rotasi, tanda koordinat, skala waktu, dan pemetaan sumbu antara mesin matematis dan visualisasi Three.js 3D.

---

## 1. Konvensi Default Aplikasi

| Parameter | Simbol | Rentang / Domain | Arah Positif / Titik Nol | Satuan Internal | Format Tampilan |
|---|---|---|---|---|---|
| **Altitude (Tinggi)** | $h$ | $[-90^\circ, +90^\circ]$ | $0^\circ$ di horizon, $+90^\circ$ di Zenit, $-90^\circ$ di Nadir | Radian | Derajat desimal, DMS |
| **Azimuth** | $A$ | $[0^\circ, 360^\circ)$ | $0^\circ$ di **Utara**, meningkat searah jarum jam: $90^\circ$ Timur, $180^\circ$ Selatan, $270^\circ$ Barat | Radian | Derajat desimal, DMS |
| **Right Ascension (Asensio Rekta)** | $\alpha$ (RA) | $[0^{\mathrm{h}}, 24^{\mathrm{h}})$ / $[0^\circ, 360^\circ)$ | $0^{\mathrm{h}}$ di Titik Ekuinoks Vernal ($\Upsilon$), meningkat ke Timur | Radian | HMS, Derajat desimal |
| **Declination (Deklinasi)** | $\delta$ (Dec) | $[-90^\circ, +90^\circ]$ | $0^\circ$ di Ekuator Langit, $+90^\circ$ di KLU, $-90^\circ$ di KLS | Radian | Derajat desimal, DMS |
| **Hour Angle (Sudut Jam)** | $H$ (HA) | $[-12^{\mathrm{h}}, +12^{\mathrm{h}})$ atau $[0^{\mathrm{h}}, 24^{\mathrm{h}})$ | $0^{\mathrm{h}}$ di meridian atas pengamat, meningkat ke Barat ($H = \text{LST} - \alpha$) | Radian | HMS, Derajat desimal |
| **Ecliptic Longitude (Bujur Ekliptika)** | $\lambda$ | $[0^\circ, 360^\circ)$ | $0^\circ$ di Titik Ekuinoks Vernal ($\Upsilon$), meningkat ke Timur sepanjang ekliptika | Radian | Derajat desimal, DMS |
| **Ecliptic Latitude (Lintang Ekliptika)** | $\beta$ | $[-90^\circ, +90^\circ]$ | $0^\circ$ di bidang ekliptika, $+90^\circ$ di Kutub Ekliptika Utara (KEU) | Radian | Derajat desimal, DMS |
| **Lintang Geografis Pengamat** | $\varphi$ | $[-90^\circ, +90^\circ]$ | Positif ke Utara ($+\text{LU}$), negatif ke Selatan ($-\text{LS}$) | Radian | Derajat desimal, DMS |
| **Bujur Geografis Pengamat** | $\lambda_{\text{geo}}$ | $[-180^\circ, +180^\circ]$ | Positif ke **Timur** ($+\text{BT}$), negatif ke Barat ($-\text{BB}$), sesuai IAU 1982 | Radian | Derajat desimal, DMS |
| **Elevasi Pengamat** | $e$ | $[-500\,\text{m}, +9000\,\text{m}]$ | Meter di atas permukaan laut rata-rata (WGS84) | Meter | Meter |
| **Kemiringan Ekliptika** | $\varepsilon$ | $\approx 23{,}4393^\circ$ (J2000) | Sudut antara ekuator langit dan bidang ekliptika | Radian | Derajat desimal, DMS |

---

## 2. Konvensi Kerangka Referensi & Epoch

Aplikasi memisahkan secara eksplisit kerangka ekuatorial dan ekliptika agar tidak terjadi pencampuran frame:

1. **Mode Basic / Educational**:
   - **Equatorial Frame**: Mean Equator & Equinox of Date (atau J2000 geometris murni sesuai pilihan pengguna; default *of-date* dengan $\varepsilon$ dihitung eksplisit pada tanggal observasi atau J2000 $23{,}4392911^\circ$).
   - **Ecliptic Frame**: Geocentric Mean Ecliptic & Equinox yang sepadan dengan frame ekuatorial aktif.
   - **Sidereal Time**: GMST (Meeus Eq. 12.4) dengan asumsi $\text{UT1} \approx \text{UTC}$.
   - **Refraksi & Paralaks**: Nonaktif secara default (geometri bola ideal).

2. **Mode Advanced / Astronomical**:
   - Pengguna dapat memilih frame input ekuatorial: **ICRS / J2000**, **Mean of Date (MOD)**, atau **True of Date (TOD)**.
   - Konversi otomatis menerapkan matriks **Presesi (IAU 1976)** untuk $\text{J2000} \leftrightarrow \text{MOD}$, **Nutasi (IAU 1980 ringkas)** untuk $\text{MOD} \leftrightarrow \text{TOD}$, **True Obliquity** $\varepsilon = \varepsilon_0 + \Delta\varepsilon$, **GAST** ($\text{GMST} + \Delta\psi\cos\varepsilon$), serta opsi **Refraksi Atmosfer** (Saemundsson/Bennett, default *off* dengan kontrol tekanan $P$ dan suhu $T$) dan **Aberasi Tahunan** (opsional).
   - Untuk ephemeris benda Tata Surya (`astronomy-engine`), posisi dihitung secara **toposentrik** (termasuk paralaks diurnal yang sangat penting untuk Bulan) dan **apparent of-date** pada kerangka horizon, sementara koordinat ekuatorial dan ekliptika menampilkan metadata asal (*geocentric* vs *topocentric*, *of-date* vs *J2000*).

---

## 3. Pemetaan Eksak Sumbu Matematis $\leftrightarrow$ Scene 3D Three.js

Three.js menggunakan sistem tangan kanan dengan sumbu **Y mengarah ke atas (*Y-up*)**.

Agar visualisasi tidak pernah bertentangan dengan hasil matematis, setiap viewport bola langit menggunakan satu fungsi pemetaan tunggal:

$$\text{toThree}(x, y, z) = \begin{bmatrix} X_{\text{three}} \\ Y_{\text{three}} \\ Z_{\text{three}} \end{bmatrix} = \begin{bmatrix} -y \\ z \\ -x \end{bmatrix}$$

**Verifikasi sifat pemetaan $\text{toThree}$**:
- Matriks pemetaan $P_{\text{3D}} = \begin{bmatrix} 0 & -1 & 0 \\ 0 & 0 & 1 \\ -1 & 0 & 0 \end{bmatrix}$ adalah **matriks rotasi sejati** ($\det P_{\text{3D}} = +1$, $P_{\text{3D}}^\top P_{\text{3D}} = I_3$, terverifikasi simbolik oleh SymPy). Artinya: **orientasi tangan kanan dan seluruh sudut antarkomponen terjaga 100% tanpa refleksi cermin!**
- Pada **Viewport Horizon** (basis matematis NWZ: $+x=\text{Utara}, +y=\text{Barat}, +z=\text{Zenit}$):
  - Zenit $(0, 0, 1) \mapsto (0, +1, 0)$ (atas / $+Y_{\text{three}}$)
  - Nadir $(0, 0, -1) \mapsto (0, -1, 0)$ (bawah / $-Y_{\text{three}}$)
  - Utara $(1, 0, 0) \mapsto (0, 0, -1)$ ($-Z_{\text{three}}$)
  - Selatan $(-1, 0, 0) \mapsto (0, 0, +1)$ ($+Z_{\text{three}}$)
  - Timur $(0, -1, 0) \mapsto (+1, 0, 0)$ ($+X_{\text{three}}$)
  - Barat $(0, +1, 0) \mapsto (-1, 0, 0)$ ($-X_{\text{three}}$)
  - Arah peningkatan Azimut $N \to E \to S \to W$ berjalan **searah jarum jam jika dilihat dari Zenit ke bawah**, tepat seperti kompas di permukaan Bumi!
- Pada **Viewport Ekuatorial** (basis matematis: $+x=\Upsilon, +y=\text{RA }6^{\mathrm{h}}, +z=\text{KLU}$):
  - KLU $(0, 0, 1) \mapsto (0, +1, 0)$ (atas)
  - $\Upsilon$ $(1, 0, 0) \mapsto (0, 0, -1)$
  - $\text{RA } 6^{\mathrm{h}}$ $(0, 1, 0) \mapsto (-1, 0, 0)$ (meningkat berlawanan arah jarum jam dilihat dari KLU — arah prograde astronomis!)
- Pada **Viewport Ekliptika** (basis matematis: $+x=\Upsilon, +y=\lambda\;90^\circ, +z=\text{KEU}$):
  - KEU $(0, 0, 1) \mapsto (0, +1, 0)$ (atas)
  - $\Upsilon$ $(1, 0, 0) \mapsto (0, 0, -1)$
  - $\lambda = 90^\circ$ $(0, 1, 0) \mapsto (-1, 0, 0)$ (meningkat berlawanan arah jarum jam dilihat dari KEU!)
- Pada **Viewport Combined (Gabungan)**:
  - Kerangka dasar kanonis menggunakan **Horizon lokal (Zenit di atas)** (dapat dialihkan ke orientasi Ekuatorial atau Ekliptika oleh pengguna tanpa mengubah koordinat matematis!), sementara bidang Ekuator Langit, KLU/KLS, bidang Ekliptika, KEU/KES, dan titik $\Upsilon$ diproyeksikan langsung dengan mengalikan vektor basis masing-masing oleh $M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \theta)$ dan $M_{\mathrm{ecl}\to\mathrm{hor}}(\varphi, \theta, \varepsilon)$.

---

## 4. Penanganan Singularitas & Kondisi Batas

Ketika suatu sudut secara geometris tidak terdefinisi (deklinasi $|\delta| = 90^\circ$, lintang ekliptika $|\beta| = 90^\circ$, atau benda tepat di Zenit/Nadir $|h| = 90^\circ$ dalam ambang $\cos(\cdot) < 10^{-12}$):
- Mesin menandai status singularitas eksplisit (`status: "singularity"`, `undefinedAngles: [...]`),
- Tidak mengembalikan angka `0°` seolah-olah terukur, melainkan menampilkan keterangan matematis `"Tidak terdefinisi (di Zenit/Nadir/Kutub)"` di Coordinate Inspector, Formula Inspector, dan laporan ekspor.
