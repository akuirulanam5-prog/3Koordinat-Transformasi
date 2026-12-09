# Astronomical Events Detection Method (v2.1.0)

## 1. Kriteria Horizon (Rise & Set)

| Objek | Mode Refraksi Aktif (Apparent) | Mode Geometris (Refraksi Nonaktif) |
|---|---|---|
| Matahari (`Sun`) | `h₀ = −0.833°` (radius semu 16′ + refraksi horizon 34′) | `h₀ = −0.266°` (radius semu piringan atas) |
| Bulan (`Moon`) | `h₀ = −0.583°` (paralaks toposentris sudah dihitung langsung oleh Skyfield `wgs84.latlon`) | `h₀ = −0.258°` |
| Planet (`Mercury`–`Pluto`) | `h₀ = −0.567°` (refraksi horizon 34′) | `h₀ = 0.000°` |

## 2. Definisi Twilight Standar (Matahari)

- **Civil Dawn / Dusk**: pusat Matahari melintasi `h = −6°`.
- **Nautical Dawn / Dusk**: pusat Matahari melintasi `h = −12°`.
- **Astronomical Dawn / Dusk**: pusat Matahari melintasi `h = −18°`.

Waktu perpotongan dicari melalui deteksi perubahan tanda `h(t) − h₀` antar-sampel dan interpolasi numerik halus, termasuk unwrapped azimuth pada titik terbit/terbenam.

## 3. Kulminasi Atas & Bawah

Waktu dan ketinggian puncak kulminasi atas (`Upper Culmination` / Solar Noon) serta kulminasi bawah (`Lower Culmination`) disempurnakan dengan **interpolasi parabolik 3 titik** di sekitar ekstremum sampel 5 menit, sehingga tidak dibatasi resolusi diskrit 5 menit dan tidak mengasumsikan Solar Noon selalu tepat pukul 12:00. Jika objek tidak terbit atau tidak terbenam (mis. wilayah kutub), sistem menampilkan status eksplisit (*Sirkumpolar* atau *Selalu di bawah horizon*).
