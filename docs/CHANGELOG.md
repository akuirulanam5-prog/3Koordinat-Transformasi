# Changelog — QELHORA

Semua perubahan penting pada QELHORA dicatat dalam dokumen ini mengikuti Semantic Versioning (`MAJOR.MINOR.PATCH`).

## [2.4.1] — 2026-12-13

### Fixed
- **Resilient In-App Update Download (`WinError 10053` Auto-Resume)**: menambahkan dukungan **HTTP Range Resume + Retry otomatis hingga 5×** dengan backoff pada `download_and_verify_installer()` agar unduhan installer besar (~165 MB) otomatis menyambung kembali jika koneksi terputus sementara oleh host/jaringan Windows.
- **Repository URL Updated**: memperbarui endpoint resmi ke `akuirulanam5-prog/3Koordinat-Transformasi` agar tidak melewati redirect tambahan.

## [2.4.0] — 2026-12-13

### Added
- **Universal Master `SimulationClock`** (`kbs/core/time_engine/simulation_clock.py`): jam simulasi UTC-aware tunggal bebas drift ($t_{\mathrm{sim}} = t_{\mathrm{anchor}} + \Delta t_{\mathrm{real}} \times S$) dengan **Continuous Playback** melewati tengah malam (`23:59:50 → 00:00:00` otomatis berganti tanggal, bulan, tahun, dan tahun kabisat tanpa reset modulo 24 jam).
- **Sinkronisasi 4 Viewport In-Place (`< 2 ms`)**: menambahkan *dynamic observer overlay* (lingkaran horizon lokal, meridian lokal, zenit, penanda LST, lingkaran jam & busur *Hour Angle* objek terpilih) pada **Bola Ekuatorial** dan **Bola Ekliptika** yang bergerak real-time tanpa memutar grid inersia secara artifisial.
- **Grid Referensi Ilmiah Lengkap**: lingkaran altitude `15°–75°` & azimuth `30°` (Horizon), meridian RA `2h` + label `0h..20h` & paralel deklinasi `±15°..±75°` (Ekuatorial), bujur ekliptika `30°` + titik ekuinoks/solstis & paralel lintang `±15°..±75°` (Ekliptika).
- **Tabel Coordinate Inspector 3-Kerangka + Export CSV**: menampilkan seluruh 10 benda Tata Surya (Horizon, Ekuatorial, Ekliptika) pada satu timestamp sinkron dengan ekspor CSV bermetadata ilmiah.
- **Grafik Ilmiah Tambahan**: menambahkan mode grafik *Hour Angle (°)*, *Airmass (X)*, *RA α (jam)*, *Dec δ (°)*, *Ecliptic Longitude λ (°)*, dan *Ecliptic Latitude β (°)* yang seluruhnya tersinkron dengan kursor `SimulationClock`.

## [2.3.2] — 2026-12-10

### Added
- **Mode Play Real-Time (Live & 1×)**: menambahkan pilihan kecepatan **`Real-Time (Live)`** (sinkron langsung dengan jam sistem saat ini dan otomatis berganti hari saat lewat tengah malam) serta **`1× (Real-Time)`** dengan akumulator waktu presisi `time.monotonic()` sehingga detik berjalan mulus tanpa *rounding stall*.
- **Langkah Step Detik**: menambahkan opsi `1 dtk` dan `10 dtk` di samping `1m`, `5m`, `10m`, `30m`, dan `1j`, serta melebarkan tampilan jam `HH:MM:SS` agar tidak terpotong.

## [2.3.1] — 2026-12-10

### Fixed
- **Perbaikan Build GitHub Actions (`pyqtgraph` & `QELHORA-Updater.exe`)**: menambahkan `pyqtgraph`, `packaging`, dan `tzdata` ke `python_app/requirements.txt` serta menyertakan kompilasi `QELHORA-Updater.exe` dan verifikasi otomatis modul `pyqtgraph` di dalam bundle PyInstaller pada `.github/workflows/release-windows.yml`, memperbaiki galat `AttributeError: module 'pyqtgraph' has no attribute 'setConfigOptions'` pada installer hasil build CI.
- **Penutupan VTK/Qt Lebih Bersih**: mengabaikan *race condition* teardown `RuntimeError: Internal C++ object ... already deleted` saat jendela utama ditutup.

## [2.3.0] — 2026-12-10

### Added
- **Automatic Update Check on Every Startup**: memeriksa GitHub Releases secara non-blocking setiap kali QELHORA dibuka, menampilkan popup notifikasi profesional dengan logo QELHORA dan *Release Notes* asli ketika versi baru tersedia.
- **In-App Self-Update & Restart (`QELHORA-Updater.exe`)**: unduh installer langsung dari dalam aplikasi dengan progres real-time (ukuran, persentase, kecepatan, ETA, tombol batal), verifikasi ganda **SHA-256**, penutupan aplikasi teratur, instalasi Inno Setup 6 in-place (`UsePreviousAppDir=yes`, `AppId` konsisten), restart otomatis, popup **QELHORA SUCCESSFULLY UPDATED**, dan dialog pemulihan bila gagal.
- **Centralized SVG Mathematical Formula Engine**: mesin rendering rumus berbasis `QSvgRenderer` + Matplotlib MathText + font STIX offline (`FORMULA_REGISTRY`, normalizer *depth-aware*, validator `MathTextParser("path")`) dengan 0 error pada seluruh 11 rumus registry dan 77 klausa trace 6-arah.
- **Side-by-Side Daily Motion Panel**: grafik di sisi kiri dengan ruang atas lega (tanpa slider bawah) dan grid peristiwa astronomis interaktif (*Astro/Naut/Civil Dawn & Dusk, Sunrise, Sunset, Golden Pagi/Sore, Kulminasi, Moonrise/Kulm/Moonset, Midnight*) di sisi kanan.

### Improved
- **60 FPS Synced Planet Labels & All-Body Orbit Hour Labels (`0–23`)**: label nama Matahari, Bulan, dan planet bergerak sinkron secara real-time di keempat proyeksi saat grafik digeser, dan penanda jam `0–23` tampil pada seluruh lintasan orbit benda langit aktif.
- **1-Click Accurate Windows Location Service**: polling *cold-start* `GeoCoordinateWatcher` diperpanjang hingga 6 detik + *reverse geocoding* nama kota/provinsi akurat pada klik pertama.
- **Tampilan Awal Bersih**: hanya Panel Kiri lebar (~385 px, bebas teks terpotong, tanpa dropdown Preset target manual) + 4 Bola Langit saat startup.

## [2.2.0] — 2026-12-09

### Added
- Rebranding resmi produk menjadi **QELHORA** (*Three Celestial Coordinate Systems. One Universe.*) dengan integrasi aset logo resmi (`qelhora_logo.png`, `qelhora_logo.svg`, multi-resolution `qelhora_icon.ico`) pada jendela utama, splash screen, taskbar, About dialog, `QELHORA.exe`, dan `QELHORA-Setup-2.2.0.exe`.
- **Check for Updates & Automatic Update Checker**: terhubung ke GitHub Releases (`akuirulanam5-prog/Koordinat`), mendukung channel `Stable` & `Beta`, throttle 24 jam, unduhan HTTPS latar belakang, dan verifikasi **SHA-256 wajib** sebelum menjalankan installer Inno Setup.
- **About QELHORA Dialog**, **What's New / Release Notes Viewer**, **Report an Issue Dialog** (dengan opt-in Diagnostic Preview & Diagnostic ZIP), **Diagnostics Center**, dan **Settings & Preferences** persisten (`%LOCALAPPDATA%\QELHORA\settings.json`).
- **Rotating File Logging** (`%LOCALAPPDATA%\QELHORA\Logs\`) dan global exception handler ramah pengguna.
- **GitHub Actions CI & Release Workflows** (`.github/workflows/ci-windows.yml`, `release-windows.yml`) serta **GitHub Issue Templates** (`.github/ISSUE_TEMPLATE/`).

### Improved
- Menu bar profesional lengkap (`File`, `View`, `Tools`, `Help`) dan kompatibilitas upgrade mulus dari instalasi `Koordinat Bola Langit 2.1.0` menggunakan Inno Setup `AppId` yang sama serta migrasi konfigurasi aman.

### Scientific Changes
- Tidak ada perubahan pada persamaan matematis inti yang telah tervalidasi terhadap Astropy 6.1.7 dan SymPy 1.14.0.

## [2.1.0] — 2026-12-09
- Ditambahkan 3D Orientation Cube & Axis Widget, High-Fidelity 4K UHD (`3840 × 2160`) offscreen VTK export, sistem lokasi 3-mode dengan 195 ibu kota negara offline, Daily Celestial Motion + PyQtGraph Altitude/Azimuth draggable timeline, serta Optional Target Coordinates.

## [2.0.0] — 2026-12-09
- Migrasi penuh ke aplikasi desktop Windows native Python 3.10 + PySide6 + PyVista/VTK + Skyfield JPL DE421 + PyInstaller + Inno Setup 6.
