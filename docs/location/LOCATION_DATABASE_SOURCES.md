# Location Database Sources & Governance (v2.1.0)

## 1. Lokasi Dataset Offline

- Berkas: `python_app/assets/location_database/world_capitals.json` (dibundel pula ke `_internal/assets/location_database/world_capitals.json` pada installer).
- Versi Dataset: `2.1.0` (2026-12-09).
- Cakupan: **195 negara berdaulat** (anggota & pengamat PBB, termasuk entri ibu kota ganda seperti Bolivia: Sucre & La Paz; Afrika Selatan: Pretoria, Cape Town, Bloemfontein) + **15 teritori/wilayah terpisah** = **213 entri terverifikasi**.

## 2. Sumber & Lisensi

- **Natural Earth** (Public Domain): koordinat ibu kota & batas negara.
- **GeoNames** (CC BY 4.0): nama geografis, kode ISO 3166-1 alpha-2/alpha-3, dan elevasi perkiraan.
- **UNGEGN** (United Nations Group of Experts on Geographical Names): standardisasi nama negara & ibu kota.
- **IANA Time Zone Database** (Public Domain, via Python `zoneinfo` + `tzdata`): penentuan offset UTC lokal yang akurat.

## 3. Metode Validasi

Setiap entri diverifikasi secara otomatis saat generasi dataset dan melalui `pytest` (`test_n3_offline_world_capitals_database`):
1. `latitude ∈ [-90, 90]`, `longitude ∈ [-180, 180]` (Bujur Timur positif).
2. Seluruh string `iana_timezone` valid terhadap `zoneinfo.ZoneInfo`.
3. Kategori `sovereign` dan `territory` terpisah jelas.
4. Deteksi otomatis (`Detect My Location`) meminta persetujuan eksplisit pengguna, mengutamakan **Windows Location Service**, mencantumkan label **IP-based Approximate Location** jika fallback IP digunakan, dan menyediakan fallback offline penuh.
