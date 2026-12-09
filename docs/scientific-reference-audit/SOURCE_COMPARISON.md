# Perbandingan Konvensi dan Rumus Antar Referensi Ilmiah

Dokumen ini membandingkan secara sistematis perbedaan notasi, konvensi tanda, dan formulasi di antara keenam sumber utama pada `Referensi/`, serta mencatat errata yang ditemukan selama audit langsung terhadap dokumen PDF.

---

## 1. Perbandingan Konvensi Kunci

| Aspek | Meeus (`REF-01`) | Montenbruck (`REF-02`) | Duffett-Smith (`REF-03`) | Green (`REF-04`) | Rinto Anugraha (`REF-05`) | J. L. Lawrence (`REF-06`) | **Keputusan Aplikasi** |
|---|---|---|---|---|---|---|---|
| **Titik Nol Azimut ($A$)** | **Selatan** ($0^\circ$), searah Barat ($90^\circ$ W) *(p. 91; catatan $+180^\circ$ untuk Utara di p. 93)* | **Selatan** ($0^\circ$), searah Barat *(§1.2.6, §1.3.5 p. 13)* | **Utara** ($0^\circ$), searah Timur *(§25 p. 36)* | **Utara** ($0^\circ$), searah Timur *(Ch. 2)* | **Utara** ($0^\circ$, simbol $A$); membedakan $A_s$ dari Selatan dengan $A = A_s \pm 180^\circ$ *(§2.3.5 p. 55)* | **Utara** ($0^\circ$), searah Timur *(§4.7 p. 88)* | **Utara = $0^\circ$, meningkat ke Timur** (opsi tampilkan $A_s$ di catatan) |
| **Tanda Bujur Geografis** | **Barat positif** *(boks p. 93, menolak IAU 1982)* | **Timur positif** *(§2.3)* | **Timur positif** *(§14)* | **Timur positif** | **Timur positif** *(§2.1 p. 27, mencatat pengecualian Meeus)* | **Timur positif** *(§3.12 p. 49)* | **Timur positif** ($+\text{BT}$, $-\text{BB}$, standar IAU 1982) |
| **Simbol Altitude** | $h$ | $h$ | $a$ | $a$ | $h$ | $h$ *(sesekali typo $H$ di contoh p. 89–91)* | $h$ |
| **Simbol Hour Angle** | $H$ | $t$ atau $\tau$ | $H$ | $H$ | $HA$ atau $H$ | $H$ | $H$ (atau $HA$) |
| **Metode Kuadran** | `atan2` eksplisit (rekomendasi Ch. 1 & 13) | Persamaan 3-komponen vektor ($\cos\cdot\cos, \cos\cdot\sin, \sin$) | `acos` + uji tanda $\sin H$ / $\sin A$, plus alternatif `atan2` *(pp. 36, 39)* | Trigonometri bola & matriks | `atan` + koreksi kuadran manual | `acos` + uji tanda $\sin H$ / $\sin A$ *(pp. 89–91)* | **Matriks 3×3 + `atan2(y, x)`** (bebas ambiguitas kuadran) |
| **Rumus GMST** | Polinomial langsung JD (Eq. 12.4, p. 88) & 0h UT (Eq. 12.2) | Polinomial JD 0h UT + faktor $1{,}002737909$ | Algoritma 0h UT berbasis 1900.0 | Definisi IAU | Polinomial 0h UT berbasis J2000 (p. 22) + $1{,}00273790935 \cdot \text{UT}$ | Algoritma 0h UT berbasis 1900.0 (Eq. §3.10, p. 47) | **Meeus Eq. 12.4** (konsisten dgn Rinto p. 22 hingga $< 10^{-4}\,\text{s}$) |
| **Mean Obliquity $\varepsilon_0$** | IAU 1976 / Laskar 1986 (Eq. 22.2–22.3, p. 147) | IAU 1976 | Newcomb / IAU | IAU 1976 | IAU 1976 linear (p. 64) | JPL Eq. (4.8.2) p. 93 (dibandingkan dgn Newcomb) | **IAU 1976 / Meeus Eq. 22.2** (termasuk opsi $\varepsilon$ tetap di mode Basic) |

---

## 2. Rekonsiliasi Aljabar Rumus Azimut Utara vs Selatan

Untuk membuktikan bahwa rumus Meeus/Montenbruck ($A_s$ dari Selatan) dan rumus Duffett-Smith/Lawrence ($A$ dari Utara) sepenuhnya ekuivalen:
- Substitusikan $A_s = A - 180^\circ \implies \sin A_s = -\sin A$, $\cos A_s = -\cos A$.
- Pada Montenbruck §1.3.5 (p. 13):
  $$\cos h \sin A_s = \cos\delta \sin H \implies \cos h \sin A = -\cos\delta \sin H$$
  $$\cos h \cos A_s = \sin\varphi \cos\delta \cos H - \cos\varphi \sin\delta \implies \cos h \cos A = \cos\varphi \sin\delta - \sin\varphi \cos\delta \cos H$$
- Rasio keduanya menghasilkan:
  $$\tan A = \frac{-\cos\delta \sin H}{\cos\varphi \sin\delta - \sin\varphi \cos\delta \cos H}$$
  yang identik dengan bentuk alternatif `atan2` Duffett-Smith §25 (p. 36) karena $\sin\delta - \sin\varphi\sin h = \cos\varphi(\cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H)$.

Dengan demikian **tidak ada pencampuran konvensi**: aplikasi menghitung secara internal pada satu basis konsisten (Utara = $0^\circ$, Timur = $+90^\circ$), dan hanya menampilkan keterangan padanan $A_s = (A + 180^\circ)\bmod 360^\circ$ sebagai informasi pembanding akademis.

---

## 3. Errata & Ketidakkonsistenan yang Ditemukan pada Buku Referensi

Audit langsung terhadap teks dan pindaian referensi menemukan beberapa kesalahan cetak asli pada buku sumber yang **wajib tidak diikuti** oleh mesin perhitungan:

1. **ERRATUM KRITIS — `REF-06` J. L. Lawrence, Ch. 4.8, p. 94, Eq. (4.8.5)–(4.8.6)**:
   - Di buku tertulis:
     - $\sin\beta = \sin\delta\cos\varepsilon + \cos\delta\sin\varepsilon\sin\alpha$ *(tanda $+$ salah; seharusnya **$-$**)*
     - $\tan\lambda = (\sin\alpha\cos\varepsilon - \tan\delta\sin\varepsilon)/\cos\alpha$ *(tanda $-$ salah; seharusnya **$+$**)*
   - Penulis secara keliru menyalin tanda persamaan Ecliptic $\to$ Equatorial (4.8.3–4.8.4) ke Equatorial $\to$ Ecliptic.
   - **Verifikasi silang**: `REF-01` Meeus Eq. (13.1)–(13.2) (p. 93), `REF-02` Montenbruck §1.3.3 (p. 12), dan `REF-05` Rinto Anugraha §2.4.2 (p. 58) semuanya konsisten menggunakan tanda **$-$** untuk $\sin\beta$ dan **$+$** untuk pembilang $\tan\lambda$. Mesin aplikasi menggunakan rumus yang benar dan terverifikasi oleh SymPy & Astropy.
2. **Typo minor — `REF-05` Rinto Anugraha, Bab 2.3.4, p. 53**:
   - Pada paragraf penjelasan tertulis *"bagilah dengan 12 untuk memperoleh satuan derajat"* dan pada definisi $\delta$ tertulis *"dengan bidang ekliptika"* (seharusnya dibagi **15** dari derajat ke jam, dan deklinasi diukur dari **bidang ekuator**). Pada contoh hitungan di halaman 58–59, Rinto sendiri telah menggunakan faktor **15** dan bidang ekuator dengan benar.
3. **Typo notasi minor — `REF-06` J. L. Lawrence, Ch. 4.7, pp. 89–91**:
   - Dalam langkah contoh soal, simbol $H$ sesekali dipakai untuk altitude ($h$) maupun hour angle ($H$). Aplikasi memisahkan tegas: $h$ = altitude, $H$ = hour angle.
