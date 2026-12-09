# Inventarisasi Referensi Ilmiah — Koordinat Bola Langit

Dokumen ini mencatat seluruh berkas referensi ilmiah dan materi acuan visual yang tersedia pada folder kerja proyek (`Referensi/` dan `Contoh apk/`). Seluruh berkas asli dipertahankan tanpa modifikasi.

---

## 1. Buku Teks Ilmiah (`Referensi/`)

| ID | Nama Berkas | Penulis & Judul | Jumlah Halaman (PDF) | Format & Lapisan Teks | Cakupan Relevan untuk Proyek |
|---|---|---|---|---|---|
| **REF-01** | `Jean Meeus - Astronomical Algorithm edisi 1998.pdf` | Jean Meeus, *Astronomical Algorithms* (2nd ed., Willmann-Bell, 1998) | 485 | PDF pindaian gambar (dibaca langsung tanpa OCR) | Ch. 7 Julian Day, Ch. 12 Sidereal Time (GMST/GAST), Ch. 13 Transformation of Coordinates (Eq. 13.1–13.6, pp. 91–94), Ch. 16 Atmospheric Refraction, Ch. 17 Angular Separation, Ch. 21 Precession, Ch. 22 Nutation & Obliquity of the Ecliptic, Ch. 25 Solar Coordinates, Ch. 47 Position of the Moon, Ch. 48 Illuminated Fraction of the Moon. |
| **REF-02** | `Oliver Montenbruck - Practical Ephemeris Calculations.pdf` | Oliver Montenbruck, *Practical Ephemeris Calculations* (Springer-Verlag, 1989) | 155 | PDF pindaian dari DjVu (dibaca langsung tanpa OCR) | §1.1–1.2 Coordinate Systems (pp. 1–8), §1.3.3 Geocentric Ecliptic–Equatorial (p. 11–12), §1.3.4 Geocentric–Topocentric Parallax (pp. 12–13), §1.3.5 Equatorial–Horizontal (p. 13–14), §1.4 Precession & Nutation (pp. 15–22), §1.5 Aberration (p. 22), §2.1–2.3 Julian Date & Sidereal Time (pp. 33–38). |
| **REF-03** | `Peter Duffett Smith - Practical Astronomy With Your Calculator.pdf` | Peter Duffett-Smith, *Practical Astronomy With Your Calculator* (3rd ed., Cambridge Univ. Press, 1988) | 198 | PDF pindaian dari DjVu (dibaca langsung tanpa OCR) | §12–14 GST/LST, §23–28 Coordinate Conversions (Equatorial ↔ Horizon pp. 36–39, Ecliptic ↔ Equatorial pp. 40–42), §31 Generalised Coordinate Transformations (p. 45), §32 Angle Between Two Celestial Objects (p. 51), §34–39 Precession, Nutation, Aberration, Refraction, Parallax (pp. 56–71), §44–70 Sun, Planets, Moon Phases. |
| **REF-04** | `Robin M Green - Spherical Astronomy.pdf` | Robin M. Green, *Spherical Astronomy* (Cambridge Univ. Press, 1985) | 533 | PDF pindaian 2-halaman/lembar (dibaca langsung tanpa OCR) | Ch. 1 Basic Formulae & Spherical Trigonometry (§1.5–1.6, pp. 14–15, Eq. 1.22–1.24), Ch. 2 Celestial Coordinate Systems, Ch. 4 Refraction & Geocentric Parallax (pp. 87–109), Ch. 9 Precession & Nutation Rotation Matrices (§9.6, pp. 220–230), Ch. 10 Time (§10.1–10.4, pp. 236–249), Ch. 12 Mean & Apparent Coordinates (pp. 284–303). |
| **REF-05** | `Rinto Anugraha - Mekanika Benda Langit (1).pdf` | Dr. Eng. Rinto Anugraha, M.Si. (FMIPA UGM), *Mekanika Benda Langit* | 206 | PDF digital dengan lapisan teks lengkap | Bab I Waktu & Kalender (§1.1 JD, §1.3.1 UT/TD & $\Delta T$, §1.3.3 GST pp. 21–23, §1.3.4 LST pp. 23–24); Bab II Bumi & Koordinat Bola (§2.2 Segitiga Bola, §2.3.2–2.3.5 Sistem Koordinat pp. 50–55, §2.4.1–2.4.4 Transformasi Koordinat pp. 56–62); Bab III Posisi Matahari & EoT (pp. 63–80); Bab IV–V Bulan & Fase Bulan. |
| **REF-06** | `J L Lawrence - Celestial Calculations A Gentle Introduction to Computational Astronomy.pdf` | J. L. Lawrence, *Celestial Calculations: A Gentle Introduction to Computational Astronomy* (MIT Press, 2019) | 396 | PDF digital dengan lapisan teks lengkap | Ch. 3 Time Conversions (§3.6 JD, §3.10–3.13 UT/GST/LST pp. 47–50); Ch. 4 Orbits & Coordinate Systems (§4.6 Equatorial pp. 84–87, §4.7 Horizon pp. 88–91, §4.8 Ecliptic & Obliquity pp. 91–95, §4.10 Precession/Refraction/Parallax p. 101); Ch. 6–8 Sun, Moon, Planets; Ch. 9.3 Geocentric/Topocentric. |

---

## 2. Referensi Aplikasi Visual & Konteks Pedagogis (`Contoh apk/`)

| ID | Nama Berkas | Jenis | Informasi Pedagogis yang Diekstraksi |
|---|---|---|---|
| **APP-01** | `WhatsApp Image 2026-12-09 at 05.24.42.jpeg` | Tangkapan layar referensi perkuliahan | Aplikasi edukasi *Simulasi Bola Langit 3D — SKH ↔ SKE* untuk perkuliahan astronomi posisi / ilmu falak Indonesia. Menampilkan input lintang/bujur pengamat (contoh $\varphi = -7{,}3218^\circ$, $\lambda = 112{,}7336^\circ$, UTC+7), tanggal & waktu lokal, mode konversi SKE ↔ SKH, satu bola 3D, serta checklist layer (Altitude, Azimuth, Asensio Rekta, Deklinasi, Meridian, Bidang Horizon, Bidang Ekuator). |
| **APP-02** | `WhatsApp Image 2026-12-09 at 05.26.54.jpeg` | Tangkapan layar referensi perkuliahan | Menunjukkan fitur pembelajaran *Segitiga Bola (Z–P–X)* dengan sisi-sisi $90^\circ - |\varphi|$, $90^\circ - h$, $90^\circ \pm \delta$, titik KLU/KLS, Titik Aries ($\text{RA}=0$), nilai sudut langsung pada busur, dan tombol penjelasan detail. |

*Catatan Desain*: Referensi `APP-01` dan `APP-02` hanya digunakan untuk memahami konteks pembelajaran mahasiswa di Indonesia (terminologi SKH/SKE, segitiga bola astronomis $Z\text{–}P\text{–}X$, kasus lokasi lintang selatan Indonesia). Desain antarmuka, arsitektur Four-View, tema gelap ilmiah, mesin vektor/matriks 6 arah, serta integrasi ephemeris 3D dibangun sepenuhnya secara orisinal.
