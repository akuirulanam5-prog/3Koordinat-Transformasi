# Ringkasan Audit Referensi Ilmiah

Dokumen ini merangkum fondasi konseptual dan matematis dari keenam buku teks utama di `Referensi/` sebagai landasan spesifikasi mesin komputasi **Koordinat Bola Langit**.

---

## 1. Struktur Pembahasan Lintas Referensi

Keenam buku teks membentuk spektrum pelengkap dari teori geometris fundamental hingga algoritma komputasional modern:

1. **Geometri Bola & Dasar Teoretis (`REF-04` Green; `REF-05` Rinto Anugraha §2.2–2.3)**
   - Bola langit dimodelkan sebagai bola satuan berpusat di pusat Bumi (geosentrik) atau pengamat (toposentrik) dengan jari-jari tak hingga untuk bintang jauh, sehingga setiap arah dinyatakan oleh vektor satuan $\hat{\mathbf{r}} \in \mathbb{R}^3$ ($\|\hat{\mathbf{r}}\| = 1$).
   - Hubungan antarkoordinat diturunkan secara klasik dari **segitiga bola astronomis** $Z\text{–}P\text{–}X$ (Zenit – Kutub Langit Utara – Benda Langit) menggunakan aturan kosinus bola, aturan sinus bola, dan identitas empat unsur berurutan (*analogues* / *cotangent formula*), dan secara aljabar linear menggunakan **matriks rotasi ortogonal** $R_x, R_y, R_z \in SO(3)$.

2. **Tiga Sistem Koordinat Bola Langit Utama**
   - **Sistem Koordinat Horizon / Horizontal (`SKH`)**: Berpusat di pengamat (*topocentric*), bidang dasar adalah bidang horizon pengamat, kutubnya Zenit ($h=+90^\circ$) dan Nadir ($h=-90^\circ$). Koordinat: tinggi/altitude ($h \in [-90^\circ, +90^\circ]$) dan azimut ($A \in [0^\circ, 360^\circ)$). Bergantung pada lokasi pengamat $(\varphi, \lambda_{\text{geo}})$ dan waktu pengamatan. (`REF-01` p. 91; `REF-02` §1.2.6; `REF-03` §25–26; `REF-05` §2.3.5; `REF-06` §4.7).
   - **Sistem Koordinat Ekuatorial (`SKE`)**: Berpusat di pusat Bumi (*geocentric*, atau *topocentric* setelah koreksi paralaks), bidang dasar adalah ekuator langit, kutubnya Kutub Langit Utara (KLU, $\delta = +90^\circ$) dan Kutub Langit Selatan (KLS, $\delta = -90^\circ$), titik nol bujur adalah Titik Ekuinoks Vernal / Titik Aries ($\Upsilon$). Koordinat: Asensio Rekta ($\alpha \in [0^{\mathrm{h}}, 24^{\mathrm{h}})$ atau $[0^\circ, 360^\circ)$) dan Deklinasi ($\delta \in [-90^\circ, +90^\circ]$). Relatif terhadap meridian lokal, digunakan Sudut Jam (*Hour Angle*, $H = \text{LST} - \alpha$). (`REF-01` pp. 91–92; `REF-02` §1.2.4; `REF-04` §1.6; `REF-05` §2.3.4; `REF-06` §4.6).
   - **Sistem Koordinat Ekliptika Geosentrik (`SKEk`)**: Berpusat di pusat Bumi, bidang dasar adalah bidang ekliptika (bidang orbit rata-rata Bumi mengelilingi Matahari), kutubnya Kutub Ekliptika Utara ($\beta = +90^\circ$) dan Selatan ($\beta = -90^\circ$), titik nol adalah Titik Ekuinoks Vernal ($\Upsilon$). Koordinat: Bujur Ekliptika ($\lambda \in [0^\circ, 360^\circ)$) dan Lintang Ekliptika ($\beta \in [-90^\circ, +90^\circ]$). Kemiringan bidang ekliptika terhadap ekuator langit disebut **obliquity of the ecliptic** ($\varepsilon \approx 23{,}4393^\circ$ pada J2000.0). (`REF-01` pp. 91–93; `REF-02` §1.2.3; `REF-05` §2.3.3; `REF-06` §4.8).

3. **Waktu Astronomis & Waktu Sideris (`REF-01` Ch. 7, 12; `REF-02` §2.1–2.3; `REF-05` §1.1, §1.3; `REF-06` Ch. 3)**
   - Tanggal dan waktu sipil lokal ($\text{LT}$, zona waktu $TZ$) dikonversi ke Universal Time ($\text{UT} = \text{LT} - TZ$), lalu ke Julian Date ($\text{JD}$).
   - Abad Julian dari J2000.0 (JD $2451545{,}0$): $T = (\text{JD} - 2451545{,}0)/36525{,}0$.
   - Waktu Sideris Rerata Greenwich ($\text{GMST}$ / $\theta_0$) dihitung langsung dari $\text{JD}$ (Meeus Eq. 12.4) atau dari $\text{JD}_{0\text{h UT}}$ + $1{,}00273790935 \times \text{UT}$ (Rinto §1.3.3 p. 22).
   - Waktu Sideris Lokal ($\text{LST}$): $\text{LST} = \text{GST} + \lambda_{\text{East}}/15$ (dalam jam) atau $\theta = \theta_0 + \lambda_{\text{East}}$ (dalam derajat).
   - Pada model lanjutan (*Advanced*), $\text{GAST} = \text{GMST} + \Delta\psi \cos\varepsilon$ (*Equation of the Equinoxes*) dan $\text{TT} = \text{UT} + \Delta T$.

4. **Hubungan Geometris & Matriks Rotasi (`REF-02` §1.3.3, §1.3.5; `REF-04` §9.6)**
   - **Ekliptika ↔ Ekuatorial**: Rotasi murni satu sumbu mengelilingi sumbu-$x$ ($\Upsilon$) sebesar sudut kemiringan ekliptika $\varepsilon$: $\mathbf{r}_{\mathrm{eq}} = R_x(-\varepsilon)\,\mathbf{r}_{\mathrm{ecl}}$ dan $\mathbf{r}_{\mathrm{ecl}} = R_x(+\varepsilon)\,\mathbf{r}_{\mathrm{eq}}$.
   - **Ekuatorial ↔ Horizon**: Melibatkan dua tahap geometris yang setara dengan satu matriks ortogonal $M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \theta)$: (a) rotasi dari kerangka ekuatorial sideris $(\alpha, \delta)$ ke kerangka ekuatorial lokal sudut jam $(H, \delta)$ menggunakan $\text{LST} = \theta$, lalu (b) rotasi meridian sebesar $(90^\circ - \varphi)$ di bidang meridian lokal sehingga sumbu kutub KLU miring sebesar lintang $\varphi$ terhadap horizon utara.
   - **Horizon ↔ Ekliptika**: Komposisi langsung matriks $M_{\mathrm{hor}\to\mathrm{ecl}} = M_{\mathrm{eq}\to\mathrm{ecl}}\,M_{\mathrm{hor}\to\mathrm{eq}}$ dan inversnya $M_{\mathrm{ecl}\to\mathrm{hor}} = M_{\mathrm{hor}\to\mathrm{ecl}}^\top$ (karena ortogonal).

5. **Koreksi Astronomis Lanjutan (`REF-01` Ch. 16, 21, 22, 23; `REF-02` §1.3.4, §1.4–1.5; `REF-03` §34–39; `REF-04` Ch. 4, 9, 12; `REF-06` §4.10)**
   - **Presesi** (IAU 1976 / Lieske / Meeus Ch. 21): rotasi sumbu ekuator & ekliptika antara J2000.0 dan *mean equinox of date*.
   - **Nutasi** (IAU 1980 seri pendek / Meeus Ch. 22): $\Delta\psi$ (nutasi bujur) dan $\Delta\varepsilon$ (nutasi obliquity) untuk berpindah dari *mean* ke *true equator & equinox of date*.
   - **Aberasi tahunan**: pergeseran arah tampak hingga $\approx 20{,}4955''$ akibat kecepatan orbit Bumi.
   - **Paralaks toposentrik**: sangat krusial untuk Bulan (hingga $\sim 1^\circ$); untuk Matahari $\sim 8{,}79''$; untuk bintang dapat diabaikan. (`REF-02` §1.3.4 p. 12–13; `REF-05` p. 75).
   - **Refraksi atmosfer**: membengkokkan sinar ke atas (hingga $\approx 34'$ di horizon), dihitung dengan rumus Bennett / Saemundsson (Meeus Ch. 16, Eq. 16.3–16.4) dan dikalibrasi dengan tekanan $P$ (hPa) dan suhu $T$ ($^\circ$C).

---

## 2. Pengaruh Audit terhadap Arsitektur Mesin Perhitungan

Berdasarkan audit referensi, mesin perhitungan aplikasi menetapkan **vektor satuan Kartesius + matriks transformasi ortogonal $3\times 3$** sebagai *single source of truth*, dengan fungsi `atan2(y, x)` untuk resolusi kuadran tanpa ambiguitas (mengatasi keterbatasan `acos`/`atan` satu-argumen yang harus diperiksa manual seperti dijelaskan pada `REF-03` p. 36 & `REF-06` p. 90). Pada saat yang sama, *Formula Inspector* menyajikan bentuk trigonometri bola klasiknya sekaligus bentuk vektor/matriksnya yang secara matematis identik (diverifikasi simbolik dengan SymPy).
