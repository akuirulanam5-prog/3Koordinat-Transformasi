# Katalog Rumus Astronomi — Koordinat Bola Langit

Setiap persamaan dalam katalog ini memiliki jejak sumber langsung ke dokumen referensi pada `Referensi/`. Apabila terdapat tambahan standar modern eksternal (misalnya standar IAU / ERFA / `atan2` stabil untuk separasi sudut), sumber eksternalnya ditandai secara eksplisit.

---

## 1. Waktu Astronomis: Julian Date & Waktu Sideris

### F-01. Julian Date ($\text{JD}$) dari Kalender Gregorian
Untuk tahun $Y$, bulan $M$, hari desimal $D$ (termasuk pecahan hari $\text{UT}/24$): jika $M \le 2$, ganti $Y \leftarrow Y - 1$, $M \leftarrow M + 12$.
$$A = \lfloor Y / 100 \rfloor, \quad B = 2 - A + \lfloor A / 4 \rfloor$$
$$\text{JD} = \lfloor 365{,}25 (Y + 4716) \rfloor + \lfloor 30{,}6001 (M + 1) \rfloor + D + B - 1524{,}5$$
- **Sumber**: `REF-01` Meeus (1998), Ch. 7, Eq. (7.1), pp. 60–61; `REF-05` Rinto Anugraha, Bab 1.1, pp. 6–8; `REF-02` Montenbruck, §2.1.1, p. 34.

### F-02. Abad Julian dari J2000.0
$$T = \frac{\text{JD} - 2451545{,}0}{36525{,}0}$$
- **Sumber**: `REF-01` Meeus (1998), Ch. 12, Eq. (12.1), p. 87; `REF-05` Rinto Anugraha, Bab 1.3.3, p. 22.

### F-03. Greenwich Mean Sidereal Time ($\text{GMST}$ / $\theta_0$)
Bentuk langsung (dalam derajat, untuk sembarang $\text{JD}$ pada skala UT1/UTC):
$$\theta_0 = 280{,}46061837 + 360{,}98564736629\,(\text{JD} - 2451545{,}0) + 0{,}000387933\,T^2 - \frac{T^3}{38710000}$$
kemudian dinormalisasi ke $[0^\circ, 360^\circ)$ (atau dibagi $15$ untuk jam $[0^{\mathrm{h}}, 24^{\mathrm{h}})$).
- **Sumber**: `REF-01` Meeus (1998), Ch. 12, Eq. (12.4), p. 88.
- **Bentuk ekuivalen 0h UT (Model Dasar/Perkuliahan)**:
  $$\text{GST}_{0\mathrm{h}} = 6{,}6973745583 + 2400{,}0513369072\,T_0 + 0{,}0000258622\,T_0^2 \pmod{24^{\mathrm{h}}}$$
  $$\text{GST} = \text{GST}_{0\mathrm{h}} + 1{,}00273790935 \times \text{UT} \pmod{24^{\mathrm{h}}}$$
  **Sumber**: `REF-05` Rinto Anugraha, Bab 1.3.3, p. 22; `REF-01` Meeus (1998), Eq. (12.2)–(12.3), p. 87.

### F-04. Greenwich Apparent Sidereal Time ($\text{GAST}$)
$$\text{GAST} = \text{GMST} + \Delta\psi \cos\varepsilon$$
dengan $\Delta\psi$ adalah nutasi bujur dan $\varepsilon = \varepsilon_0 + \Delta\varepsilon$ adalah *true obliquity*.
- **Sumber**: `REF-01` Meeus (1998), Ch. 12, p. 88; `REF-05` Rinto Anugraha, Bab 1.3.3, p. 23.

### F-05. Local Sidereal Time ($\text{LST}$) dan Hour Angle ($H$)
Dengan bujur geografis $\lambda_{\text{geo}}$ **positif ke Timur**:
$$\text{LST}_{\text{deg}} = (\theta_0 + \lambda_{\text{geo}}) \bmod 360^\circ, \qquad \text{LST}_{\text{h}} = \left(\text{GST}_{\text{h}} + \frac{\lambda_{\text{geo}}}{15}\right) \bmod 24^{\mathrm{h}}$$
$$H = \text{LST} - \alpha$$
- **Sumber**: `REF-05` Rinto Anugraha, Bab 1.3.4 (p. 23) & Bab 2.3.4 (p. 53); `REF-06` Lawrence, Eq. (4.6.1)–(4.6.2), pp. 86–87; `REF-01` Meeus (1998), Ch. 13, p. 92 (catatan tanda bujur Meeus positif ke Barat sehingga Meeus menulis $H = \theta_0 - L_{\text{West}} - \alpha$, identik secara fisik dengan $\theta_0 + \lambda_{\text{East}} - \alpha$).

---

## 2. Kemiringan Ekliptika (*Obliquity of the Ecliptic*, $\varepsilon$)

### F-06. Mean Obliquity ($\varepsilon_0$) — IAU 1976 / JPL / Meeus
$$\varepsilon_0 = 23^\circ 26' 21{,}448'' - 46{,}8150''\,T - 0{,}00059''\,T^2 + 0{,}001813''\,T^3$$
Dalam derajat: $\varepsilon_0(J2000) = 23{,}439291111^\circ$.
- **Sumber**: `REF-01` Meeus (1998), Ch. 22, Eq. (22.2), p. 147; `REF-06` Lawrence, Eq. (4.8.2), p. 93 (dibulatkan ke $23{,}439292^\circ$); `REF-05` Rinto Anugraha, Bab 3.1, p. 64 (suku linear).
- **Tambahan Lanjutan (Laskar 1986, valid $\pm 10\,000$ tahun)**: `REF-01` Meeus (1998), Eq. (22.3), p. 147.

### F-07. Nutasi dalam Bujur ($\Delta\psi$) & Obliquity ($\Delta\varepsilon$) — Model Ringkas Akurat ($\sim 0{,}5''$)
Dengan $\Omega = 125{,}04452^\circ - 1934{,}136261^\circ T$, $L_\odot = 280{,}4665^\circ + 36000{,}7698^\circ T$, $L'_{\text{Moon}} = 218{,}3165^\circ + 481267{,}8813^\circ T$:
$$\Delta\psi = -17{,}20''\sin\Omega - 1{,}32''\sin(2L_\odot) - 0{,}23''\sin(2L'_{\text{Moon}}) + 0{,}21''\sin(2\Omega)$$
$$\Delta\varepsilon = +9{,}20''\cos\Omega + 0{,}57''\cos(2L_\odot) + 0{,}10''\cos(2L'_{\text{Moon}}) - 0{,}09''\cos(2\Omega)$$
$$\varepsilon_{\text{true}} = \varepsilon_0 + \Delta\varepsilon$$
- **Sumber**: `REF-01` Meeus (1998), Ch. 22, p. 144; `REF-05` Rinto Anugraha, Bab 3.1, p. 64 (2 suku utama).

---

## 3. Representasi Vektor Satuan Bola (Single Source of Truth)

Semua tiga sistem koordinat dinyatakan sebagai **vektor satuan tangan kanan (*right-handed*)** pada bola langit satuan:

### F-08. Kerangka Ekuatorial ($\mathbf{r}_{\mathrm{eq}}$)
Sumbu $+x_{\mathrm{eq}} \to \Upsilon$ ($\alpha=0, \delta=0$), $+y_{\mathrm{eq}} \to (\alpha=6^{\mathrm{h}}, \delta=0)$, $+z_{\mathrm{eq}} \to \text{KLU}$ ($\delta=+90^\circ$):
$$\mathbf{r}_{\mathrm{eq}} = \begin{bmatrix} \cos\delta\cos\alpha \\ \cos\delta\sin\alpha \\ \sin\delta \end{bmatrix}$$
- **Sumber**: `REF-02` Montenbruck, §1.3.3, p. 12; `REF-04` Green, Ch. 1–2; Mandat Proyek §7.

### F-09. Kerangka Ekliptika Geosentrik ($\mathbf{r}_{\mathrm{ecl}}$)
Sumbu $+x_{\mathrm{ecl}} \to \Upsilon$ ($\lambda=0, \beta=0$), $+y_{\mathrm{ecl}} \to (\lambda=90^\circ, \beta=0)$, $+z_{\mathrm{ecl}} \to \text{KEU}$ ($\beta=+90^\circ$):
$$\mathbf{r}_{\mathrm{ecl}} = \begin{bmatrix} \cos\beta\cos\lambda \\ \cos\beta\sin\lambda \\ \sin\beta \end{bmatrix}$$
- **Sumber**: `REF-02` Montenbruck, §1.3.3, p. 12.

### F-10. Kerangka Horizon Lokal ($\mathbf{r}_{\mathrm{hor}}$, Azimut dari Utara searah Timur — Konvensi Default)
Untuk menjaga sistem **tangan kanan** (*right-handed*, $\det = +1$), definisikan basis lokal **North–West–Zenith (NWZ)**:
- $+x_{\mathrm{hor}}$: arah **Utara** ($A = 0^\circ, h = 0^\circ$)
- $+y_{\mathrm{hor}}$: arah **Barat** ($A = 270^\circ, h = 0^\circ$) sehingga $\hat{\mathbf{x}}_{\mathrm{hor}} \times \hat{\mathbf{y}}_{\mathrm{hor}} = \hat{\mathbf{z}}_{\mathrm{hor}}$ (Zenit)
- $+z_{\mathrm{hor}}$: arah **Zenit** ($h = +90^\circ$)

Maka dengan Azimut $A$ diukur dari **Utara ke Timur** ($N=0^\circ, E=90^\circ, S=180^\circ, W=270^\circ$):
$$\mathbf{r}_{\mathrm{hor}} = \begin{bmatrix} \cos h \cos A \\ -\cos h \sin A \\ \sin h \end{bmatrix}$$
(Catatan: Jika menggunakan basis ENU $[E, N, Z]^\top = [\cos h \sin A,\; \cos h \cos A,\; \sin h]^\top$, keduanya terkait melalui rotasi sederhana $R_z(-90^\circ)$ dan tetap tangan kanan. Kami menggunakan NWZ sebagai basis internal transformasi karena terhubung langsung dengan rotasi meridian $R_y$ tanpa refleksi, sedangkan pemetaan ke Three.js terdokumentasi eksplisit pada `COORDINATE_CONVENTIONS.md`.)
- **Sumber**: `REF-02` Montenbruck, §1.3.5, p. 13 (dalam konvensi Selatan–Barat–Zenit, diubah dengan substitusi eksak $A_{\text{South}} = A_{\text{North}} - 180^\circ$); `REF-05` Rinto Anugraha, §2.3.5, p. 55.

---

## 4. Matriks Transformasi Ortogonal & Persamaan Trigonometri Bola (6 Arah)

### F-11. Ekuatorial ($\alpha, \delta$) $\leftrightarrow$ Ekliptika ($\lambda, \beta$)
Matriks rotasi mengelilingi sumbu-$x$ ($\Upsilon$):
$$R_{\mathrm{eq}\to\mathrm{ecl}}(\varepsilon) = R_x(+\varepsilon) = \begin{bmatrix} 1 & 0 & 0 \\ 0 & \cos\varepsilon & \sin\varepsilon \\ 0 & -\sin\varepsilon & \cos\varepsilon \end{bmatrix}, \qquad R_{\mathrm{ecl}\to\mathrm{eq}}(\varepsilon) = R_x(-\varepsilon) = R_{\mathrm{eq}\to\mathrm{ecl}}^\top$$

**Arah 3: Ekuatorial $\to$ Ekliptika** ($\mathbf{r}_{\mathrm{ecl}} = R_x(+\varepsilon)\,\mathbf{r}_{\mathrm{eq}}$):
$$\sin\beta = \sin\delta\cos\varepsilon - \cos\delta\sin\varepsilon\sin\alpha$$
$$\lambda = \operatorname{atan2}\!\left(\sin\alpha\cos\varepsilon + \tan\delta\sin\varepsilon,\; \cos\alpha\right) = \operatorname{atan2}\!\left(\cos\delta\sin\alpha\cos\varepsilon + \sin\delta\sin\varepsilon,\; \cos\delta\cos\alpha\right)$$
- **Sumber**: `REF-01` Meeus (1998), Eq. (13.1)–(13.2), p. 93; `REF-02` Montenbruck, §1.3.3, p. 12; `REF-05` Rinto Anugraha, §2.4.2, p. 58.

**Arah 4: Ekliptika $\to$ Ekuatorial** ($\mathbf{r}_{\mathrm{eq}} = R_x(-\varepsilon)\,\mathbf{r}_{\mathrm{ecl}}$):
$$\sin\delta = \sin\beta\cos\varepsilon + \cos\beta\sin\varepsilon\sin\lambda$$
$$\alpha = \operatorname{atan2}\!\left(\sin\lambda\cos\varepsilon - \tan\beta\sin\varepsilon,\; \cos\lambda\right) = \operatorname{atan2}\!\left(\cos\beta\sin\lambda\cos\varepsilon - \sin\beta\sin\varepsilon,\; \cos\beta\cos\lambda\right)$$
- **Sumber**: `REF-01` Meeus (1998), Eq. (13.3)–(13.4), p. 93; `REF-02` Montenbruck, §1.3.3, p. 12; `REF-05` Rinto Anugraha, §2.4.1, p. 57; `REF-06` Lawrence, Eq. (4.8.3)–(4.8.4), p. 94.

### F-12. Ekuatorial ($\alpha, \delta$) $\leftrightarrow$ Horizon ($h, A$)
Dengan lintang pengamat $\varphi$ dan waktu sideris lokal $\theta = \text{LST}$ (radian), kerangka ekuatorial lokal (Hour Angle) diperoleh dari rotasi $R_z(\theta)$ diikuti refleksi tanda sudut jam atau langsung dirakit sebagai satu matriks ortogonal **determinan $+1$** dari $\mathbf{r}_{\mathrm{eq}}$ ke $\mathbf{r}_{\mathrm{hor}}$ (basis NWZ):
$$M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \theta) = \begin{bmatrix} -\sin\varphi\cos\theta & -\sin\varphi\sin\theta & \cos\varphi \\ \sin\theta & -\cos\theta & 0 \\ \cos\varphi\cos\theta & \cos\varphi\sin\theta & \sin\varphi \end{bmatrix}$$
dan inversnya (ortogonal):
$$M_{\mathrm{hor}\to\mathrm{eq}}(\varphi, \theta) = M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \theta)^\top = \begin{bmatrix} -\sin\varphi\cos\theta & \sin\theta & \cos\varphi\cos\theta \\ -\sin\varphi\sin\theta & -\cos\theta & \cos\varphi\sin\theta \\ \cos\varphi & 0 & \sin\varphi \end{bmatrix}$$
*Bukti kesesuaian*: Kalikan $M_{\mathrm{eq}\to\mathrm{hor}} \mathbf{r}_{\mathrm{eq}}$ menggunakan $H = \theta - \alpha$:
- Baris 1 ($x_{\mathrm{hor}} = \cos h\cos A$, komponen Utara): $-\sin\varphi\cos\delta\cos H + \cos\varphi\sin\delta$
- Baris 2 ($y_{\mathrm{hor}} = -\cos h\sin A$, komponen Barat): $+\cos\delta\sin H \implies \cos h\sin A = -\cos\delta\sin H$
- Baris 3 ($z_{\mathrm{hor}} = \sin h$, komponen Zenit): $\cos\varphi\cos\delta\cos H + \sin\varphi\sin\delta$

Sehingga:

**Arah 2: Ekuatorial $\to$ Horizon**:
$$\sin h = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos H$$
$$A = \operatorname{atan2}\!\left(-\cos\delta\sin H,\; \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H\right) \bmod 360^\circ$$
- **Sumber**: `REF-01` Meeus (1998), Eq. (13.5)–(13.6), p. 93 (dengan $A = A_s + 180^\circ$); `REF-02` Montenbruck, §1.3.5, p. 13; `REF-03` Duffett-Smith, §25, p. 36; `REF-05` Rinto Anugraha, §2.4.3, p. 60; `REF-06` Lawrence, Eq. (4.7.3)–(4.7.4), p. 89.

**Arah 1: Horizon $\to$ Ekuatorial**:
$$\sin\delta = \sin\varphi\sin h + \cos\varphi\cos h\cos A$$
$$H = \operatorname{atan2}\!\left(-\cos h\sin A,\; \cos\varphi\sin h - \sin\varphi\cos h\cos A\right)$$
$$\alpha = (\theta - H) \bmod 360^\circ$$
- **Sumber**: `REF-02` Montenbruck, §1.3.5, p. 13 (dengan $A_s = A - 180^\circ$); `REF-03` Duffett-Smith, §26, pp. 38–39; `REF-05` Rinto Anugraha, §2.4.4, p. 62; `REF-06` Lawrence, Eq. (4.7.1)–(4.7.2), p. 89.

### F-13. Horizon ($h, A$) $\leftrightarrow$ Ekliptika ($\lambda, \beta$) — Komposisi Matriks
**Arah 5: Horizon $\to$ Ekliptika**:
$$M_{\mathrm{hor}\to\mathrm{ecl}}(\varphi, \theta, \varepsilon) = R_x(+\varepsilon)\,M_{\mathrm{hor}\to\mathrm{eq}}(\varphi, \theta), \qquad \mathbf{r}_{\mathrm{ecl}} = M_{\mathrm{hor}\to\mathrm{ecl}}\,\mathbf{r}_{\mathrm{hor}}$$
**Arah 6: Ekliptika $\to$ Horizon**:
$$M_{\mathrm{ecl}\to\mathrm{hor}}(\varphi, \theta, \varepsilon) = M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \theta)\,R_x(-\varepsilon) = M_{\mathrm{hor}\to\mathrm{ecl}}^\top, \qquad \mathbf{r}_{\mathrm{hor}} = M_{\mathrm{ecl}\to\mathrm{hor}}\,\mathbf{r}_{\mathrm{ecl}}$$
- **Sumber**: Komposisi standar melalui kerangka ekuatorial (`REF-06` Lawrence, Fig. 4.13, p. 84; `REF-03` Duffett-Smith, §31, p. 45). Bentuk matriks memastikan konversi langsung dan konversi berantai (melalui Ekuatorial) identik hingga presisi *floating-point* IEEE 754 ($\sim 10^{-15}$ rad).

---

## 5. Geometri Bola & Pengukuran Sudut

### F-14. Separasi Sudut Stabil Numerik (*Angular Separation*)
Untuk dua vektor satuan $\hat{\mathbf{u}}, \hat{\mathbf{v}}$:
$$\theta = \operatorname{atan2}\!\left(\|\hat{\mathbf{u}} \times \hat{\mathbf{v}}\|,\; \hat{\mathbf{u}} \cdot \hat{\mathbf{v}}\right)$$
- **Sumber**: Formula klasik $\cos\theta = \sin\delta_1\sin\delta_2 + \cos\delta_1\cos\delta_2\cos(\alpha_1 - \alpha_2)$ (`REF-01` Meeus Ch. 17, Eq. 17.1, p. 109; `REF-03` Duffett-Smith §32, p. 51; `REF-04` Green Eq. 1.22, p. 14). Bentuk vektor `atan2(||u×v||, u·v)` adalah formulasi numerik stabil (eksternal: Kahan / Vincenty / IAU SOFA) yang menghindari kehilangan presisi pada sudut sangat kecil ($\theta \to 0$) maupun antipodal ($\theta \to 180^\circ$).

### F-15. Sudut Dihedral Antara Dua Bidang
Untuk dua bidang dengan vektor normal satuan $\hat{\mathbf{n}}_1, \hat{\mathbf{n}}_2$:
$$\gamma = \operatorname{atan2}\!\left(\|\hat{\mathbf{n}}_1 \times \hat{\mathbf{n}}_2\|,\; |\hat{\mathbf{n}}_1 \cdot \hat{\mathbf{n}}_2|\right) \in [0^\circ, 90^\circ]$$
- Contoh langsung:
  - Horizon vs Ekuator Langit: $\gamma = 90^\circ - |\varphi|$
  - Ekuator Langit vs Ekliptika: $\gamma = \varepsilon$
  - Horizon vs Ekliptika: bergantung pada $\varphi, \varepsilon, \theta$ ($\cos\gamma = |\hat{\mathbf{z}}_{\mathrm{hor}} \cdot \hat{\mathbf{z}}_{\mathrm{ecl}}|$).

---

## 6. Koreksi Model Lanjutan (*Advanced Astronomical Model*)

### F-16. Presesi Ekuatorial (J2000.0 $\leftrightarrow$ Mean of Date, IAU 1976 / Lieske)
Dengan $T = (\text{JD} - 2451545{,}0)/36525{,}0$:
$$\zeta = (2306{,}2181''\,T + 0{,}30188''\,T^2 + 0{,}017998''\,T^3)$$
$$z = (2306{,}2181''\,T + 1{,}09468''\,T^2 + 0{,}018203''\,T^3)$$
$$\theta_p = (2004{,}3109''\,T - 0{,}42665''\,T^2 - 0{,}041833''\,T^3)$$
$$P = R_z(-z)\,R_y(+\theta_p)\,R_z(-\zeta)$$
- **Sumber**: `REF-01` Meeus (1998), Ch. 21, Eq. (21.2)–(21.4), pp. 134–135; `REF-02` Montenbruck, §1.4.1.5, p. 19; `REF-04` Green, §9.6, p. 220.

### F-17. Matriks Nutasi ($N$)
$$N = R_x(-\varepsilon_{\text{true}})\,R_z(-\Delta\psi)\,R_x(+\varepsilon_0)$$
- **Sumber**: `REF-02` Montenbruck, §1.4.2.2, p. 22; `REF-04` Green, §9.8, p. 225.

### F-18. Refraksi Atmosfer (Saemundsson & Bennett — Opsional, Default Nonaktif)
Dari ketinggian sejati $h_0$ (derajat) ke koreksi refraksi $R$ (menit busur) pada tekanan $P$ (hPa, default $1010$) dan suhu $T_{\mathrm{C}}$ ($^\circ$C, default $10^\circ$C):
$$R = \frac{1{,}02}{\tan\!\left(h_0 + \frac{10{,}3}{h_0 + 5{,}11}\right)} \cdot \frac{P}{1010} \cdot \frac{283}{273 + T_{\mathrm{C}}} \quad [\text{arcmin}]$$
Invers dari ketinggian tampak $h_{\text{app}}$ ke $h_0$ (Bennett):
$$R_{\text{inv}} = \frac{1}{\tan\!\left(h_{\text{app}} + \frac{7{,}31}{h_{\text{app}} + 4{,}4}\right)} \cdot \frac{P}{1010} \cdot \frac{283}{273 + T_{\mathrm{C}}} \quad [\text{arcmin}]$$
- **Sumber**: `REF-01` Meeus (1998), Ch. 16, Eq. (16.3)–(16.4), p. 106. Berlaku untuk $h > -1^\circ$; di bawah horizon jauh, refraksi diredam halus agar tidak memunculkan singularitas tangen.

### F-19. Fase & Fraksi Iluminasi Bulan
Dari vektor geosentrik Matahari $\mathbf{r}_\odot$ dan Bulan $\mathbf{r}_{\text{Moon}}$:
- Elongasi geosentrik $\psi = \arccos(\hat{\mathbf{r}}_\odot \cdot \hat{\mathbf{r}}_{\text{Moon}})$
- Sudut fase selenosenrik $i = \operatorname{atan2}(R_\odot \sin\psi,\; \Delta_{\text{Moon}} - R_\odot \cos\psi)$
- Fraksi iluminasi $k = \frac{1 + \cos i}{2} \in [0, 1]$
- **Sumber**: `REF-01` Meeus (1998), Ch. 48, Eq. (48.1)–(48.3), p. 345; diterapkan konsisten dengan ephemeris `astronomy-engine` (`Illumination`, `MoonPhase`).
