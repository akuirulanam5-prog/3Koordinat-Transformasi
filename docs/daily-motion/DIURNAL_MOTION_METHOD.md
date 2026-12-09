# Diurnal Motion & Daily Track Calculation Method (v2.1.0)

## 1. Definisi Ilmiah

Lintasan harian (*Diurnal Path*) yang ditampilkan pada bola langit adalah **gerak semu harian arah pandang benda langit terhadap pengamat** selama 24 jam waktu lokal pada lokasi dan tanggal terpilih — **bukan** orbit heliosentris fisik mengelilingi Matahari.

## 2. Algoritma Sampling & Vektorisasi

- Modul: `python_app/kbs/core/daily_motion/__init__.py`.
- Durasi: `00:00` hingga `24:00` waktu lokal, dikonversi ke UTC menggunakan zona waktu lokasi.
- Interval default: **5 menit** (`289` sampel per objek untuk seluruh 10 benda langit: Matahari, Bulan, Merkurius, Venus, Mars, Jupiter, Saturnus, Uranus, Neptunus, Pluto).
- Perhitungan dilakukan secara **tervektorisasi** melalui Skyfield + kernel lokal JPL `de421.bsp` (`topos.at(t_arr).observe(body).apparent()`), sehingga seluruh 10 benda × 289 titik selesai dalam `< 0.5` detik dan dijalankan pada `QThreadPool` dengan `generation_token` agar GUI tetap responsif.
- Setiap sampel diproyeksikan secara konsisten ke ketiga kerangka koordinat (`v_horizon`, `v_equatorial`, `v_ecliptic`).

## 3. Representasi Visual 3D & Grafik

- **Above-Horizon (`h ≥ 0°`)**: garis solid berwarna utama objek dengan opasitas tinggi.
- **Below-Horizon (`h < 0°`)**: garis putus-putus (*dashed*) dengan opasitas rendah.
- **Hour Markers (`00`–`23`)**: diletakkan tepat pada posisi ephemeris tiap jam (opsi: Semua / Tiap 2 jam / Tiap 3 jam / Sembunyikan).
- **Grafik Azimuth**: menyisipkan `NaN` pada transisi `0°/360°` (`|ΔAz| > 180°`) agar tidak muncul garis vertikal palsu.
