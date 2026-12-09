# Daily Motion & Astronomical Events Validation Report (v2.1.0)

- **Lokasi Uji**: Jakarta, Indonesia (`φ = −6.2088°`, `λ = +106.8456°`, `UTC+7`), Tanggal `2026-12-09`.
- **Sumber Ephemeris**: Skyfield 1.55 + JPL `de421.bsp` (offline, 289 sampel / 5 menit × 10 objek).

| Kriteria (N4 & N5) | Hasil Terukur (`test_n4_daily_celestial_motion_and_events`) | Status |
|---|---|---|
| 10 Objek Tata Surya | Matahari, Bulan, Merkurius–Neptunus, Pluto lengkap (`10/10`) | **PASS** |
| Urutan Kronologis Twilight & Matahari | `Astro Dawn < Nautical Dawn < Civil Dawn < Sunrise (05:33) < Solar Noon (11:44, +73.4°) < Sunset (17:56) < Civil Dusk < Nautical Dusk < Astro Dusk` | **PASS** |
| Bulan (Rise/Culmination/Set) | Terbit `05:27`, Kulminasi `11:50 (+68.4°)`, Terbenam `18:14` | **PASS** |
| Pemisahan Above/Below Horizon 3D | Solid di atas horizon, dashed di bawah horizon, penanda jam `00`–`23` | **PASS** |
| PyQtGraph Altitude & Azimuth Chart | Shading twilight, draggable `InfiniteLine` cursor, wrap-around `NaN` Azimuth bebas garis palsu | **PASS** |
| Sinkronisasi Timeline Real-Time | `state.set_local_hour(16.5)` memperbarui 4 viewport & panel inspeksi secara serentak | **PASS** |
