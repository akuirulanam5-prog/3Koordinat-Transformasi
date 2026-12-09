# Export System Specification — High-Fidelity 4K UHD (v2.1.0)

## 1. Single Source of Truth

Seluruh ekspor PNG menggunakan fungsi geometri yang persis sama dengan viewport aktif (`kbs.visualization.scene_builder.populate_celestial_scene`) melalui **native VTK offscreen rendering** (`pv.Plotter(off_screen=True, window_size=...)`).

Parameter yang dipertahankan 100% dari viewport aktif sebelum render:
- `camera.position`, `camera.focal_point`, `camera.up`
- `camera.parallel_projection` (Orthographic default) & `parallel_scale` / `view_angle`
- Visibilitas seluruh layer, objek astronomi, lintasan diurnal, penanda jam, dan anotasi pengukuran.

## 2. Standar Resolusi 4K UHD Seragam

| Jenis Proyeksi | Dimensi PNG | Rasio Aspek | Metode Render |
|---|---|---|---|
| Horizon Sphere (SKH) | `3840 × 2160` | 16:9 | Native VTK Offscreen (`3840 × 2088` + footer `72px`) |
| Equatorial Sphere (SKE) | `3840 × 2160` | 16:9 | Native VTK Offscreen (`3840 × 2088` + footer `72px`) |
| Ecliptic Sphere (SKEk) | `3840 × 2160` | 16:9 | Native VTK Offscreen (`3840 × 2088` + footer `72px`) |
| Combined Celestial Sphere | `3840 × 2160` | 16:9 | Native VTK Offscreen (`3840 × 2088` + footer `72px`) |
| Four View 2×2 | `3840 × 2160` | 16:9 | 4× Native VTK Offscreen (`1920 × 1044`/kuadran + footer `72px`) |

**Anti-Distorsi**: Tidak ada stretching atau upscaling interpolasi. Skala sumbu X, Y, Z identik 1:1, sehingga proyeksi bola langit tetap bulat sempurna.

## 3. Metadata Ilmiah & Penamaan Berkas

- Footer mencantumkan aplikasi, versi, jenis proyeksi, lokasi pengamat, tanggal/jam/zona waktu, mode astronomi, objek aktif, resolusi `3840 × 2160 px`, dan waktu ekspor (metadata target otomatis disembunyikan jika `Enable Target Coordinates` tidak dicentang).
- Pola nama file otomatis: `KBS_{Horizon|Equatorial|Ecliptic|Combined|FourView}_YYYYMMDD_HHMMSS.png`.
