# Changelog — QELHORA

Semua perubahan penting pada QELHORA dicatat dalam dokumen ini mengikuti Semantic Versioning (`MAJOR.MINOR.PATCH`).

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
