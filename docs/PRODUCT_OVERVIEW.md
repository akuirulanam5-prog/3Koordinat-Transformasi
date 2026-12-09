# QELHORA — Product Overview

**Tagline**: *Three Celestial Coordinate Systems. One Universe.*  
**Description**: *Celestial Coordinate Transformation & Visualization*  
**Pronunciation**: *Kel-ho-ra* (Q = Equatorial, EL = Ecliptic, HOR = Horizon, A = Astronomy)

QELHORA (sebelumnya dikembangkan dengan nama proyek *Koordinat Bola Langit*) adalah perangkat lunak astronomi desktop Windows native berbasis Python 3.10, PySide6 (Qt 6), PyVista/VTK, PyQtGraph, NumPy/SciPy, dan Skyfield + JPL `de421.bsp` (offline).

## Fitur Utama

- **Transformasi 6 Arah Bolak-Balik**: Horizon ↔ Ekuatorial ↔ Ekliptika dengan matriks rotasi ortogonal (`det = +1`) dan round-trip `< 1e-10"`.
- **Empat Viewport Bola Langit 3D**: Horizon Sphere, Equatorial Sphere, Ecliptic Sphere, dan Combined Celestial Sphere dengan Orientation Cube, Axis Widget, Trackball + Fixed Pivot, dan Sync Cameras.
- **Daily Celestial Motion**: Lintasan diurnal 24 jam (10 objek Tata Surya), event Sunrise/Sunset/Twilight/Culmination, serta grafik interaktif Altitude & Azimuth vs Waktu dengan draggable cursor.
- **Sistem Lokasi 3-Mode**: Database offline 195 negara berdaulat + 15 teritori, input Manual (Desimal/DMS), dan Deteksi Otomatis.
- **High-Fidelity 4K UHD Export**: Render offscreen VTK native `3840 × 2160` (16:9) tanpa distorsi, PDF ReportLab, CSV/JSON/Markdown, 3D Mesh `.vtp`/`.obj`, dan sesi proyek `.kbsproj`.
- **Application Lifecycle**: Check for Updates (GitHub Releases + SHA-256), Diagnostics Center, Report an Issue, Settings persisten, dan Rotating Logs.
