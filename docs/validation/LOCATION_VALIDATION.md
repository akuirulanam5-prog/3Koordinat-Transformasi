# Observer Location System Validation Report (v2.1.0)

| Kriteria (N3) | Hasil Pengujian (`test_n3_offline_world_capitals_database`) | Status |
|---|---|---|
| Negara Berdaulat Offline | **195 negara berdaulat** (`sovereign`) terverifikasi `lat/lon` & `IANA timezone` | **PASS** |
| Teritori Terpisah | **15 teritori/wilayah** (`territory`) dipisahkan dari negara berdaulat | **PASS** |
| Pencarian Cepat | `Indonesia→Jakarta`, `Japan→Tokyo`, `France→Paris`, `UK→London`, `US→Washington, D.C.` | **PASS** |
| Resolusi Timezone IANA | `Asia/Jakarta = +7.0`, `Asia/Tokyo = +9.0` via `zoneinfo` offline | **PASS** |
| Manual Decimal ↔ DMS | Validasi batas `−90..+90` / `−180..+180`, konversi otomatis DMS ↔ Desimal | **PASS** |
| Deteksi Otomatis & Fallback Offline | Meminta persetujuan pengguna, Windows Location Service → IP Approximate (berlabel jelas) → Manual Fallback | **PASS** |
