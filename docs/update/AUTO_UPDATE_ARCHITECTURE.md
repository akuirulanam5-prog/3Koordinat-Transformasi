# QELHORA — Automatic Update & Self-Update Architecture

## Arsitektur Komponen
1. **Startup Background Checker (`kbs/ui/main_window.py` + `kbs/services/updater.py`)**:
   - Berjalan asynchronous di `QThreadPool` setiap kali QELHORA dibuka (default `update_frequency = "startup"`, ditunda 1,5 detik agar jendela utama tampil instan tanpa delay).
   - Memeriksa GitHub Releases API resmi (`https://api.github.com/repos/akuirulanam5-prog/Koordinat/releases/latest` untuk Stable, `/releases` untuk Beta) menggunakan `packaging.version.Version`.
2. **Startup Notification Popup & In-App Update Center (`kbs/ui/dialogs/update_dialog.py`)**:
   - Popup notifikasi dengan logo QELHORA, perbandingan versi, tanggal rilis, *What's New* asli dari GitHub, dan tombol `Update Now`, `View Release Notes`, `Remind Me Later`, `Close`.
   - Dialog `Help → Check for Updates` menyediakan pemantauan status penuh (`Checking`, `Update Available`, `Downloading`, `Verifying`, `Ready to Install`, `Installing`, `Update Failed`, `Up to Date`), kecepatan unduh (MB/s), ETA, dan tombol `Install Update & Restart`.
3. **Standalone Self-Update Helper (`kbs/updater_helper.py` → `QELHORA-Updater.exe`)**:
   - Dikemas terpisah dengan PyInstaller `--onefile` (~8 MB, tanpa dependensi Qt/VTK).
   - Disalin ke `%LOCALAPPDATA%\QELHORA\Updates\run\` sebelum dijalankan agar direktori instalasi tidak pernah terkunci.
   - Menunggu proses utama keluar secara teratur melalui Windows `WaitForSingleObject` (tanpa `taskkill /F`), memverifikasi ulang SHA-256 installer, menjalankan installer Inno Setup 6 via `ShellExecuteExW` (kompatibel UAC), mencatat hasil di `%LOCALAPPDATA%\QELHORA\update_result.json`, dan menjalankan kembali `QELHORA.exe`.
