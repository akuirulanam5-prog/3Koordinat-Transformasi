# QELHORA — Inno Setup 6 Upgrade Configuration

- **AppId Konsisten**: `{{8E9B2F4A-7C1D-4B5E-9A3F-2026KBS20001}` dipertahankan dari versi 2.0/2.1/2.2 agar Windows mengenali instalasi baru sebagai *in-place upgrade* tanpa membuat entri ganda di *Apps & Features*.
- **Upgrade Directives**:
  - `UsePreviousAppDir=yes`
  - `UsePreviousGroup=yes`
  - `CloseApplications=yes`
  - `RestartApplications=no` (proses restart dikendalikan secara terverifikasi oleh `QELHORA-Updater.exe`)
  - `PrivilegesRequired=lowest` dengan `PrivilegesRequiredOverridesAllowed=dialog`
- **Perlindungan Data Pengguna**: Seluruh konfigurasi, preferensi, log, dan hasil pengamatan berada di `%LOCALAPPDATA%\QELHORA\`, di luar direktori `{app}`. Installer hanya memperbarui biner aplikasi (`QELHORA.exe`, `QELHORA-Updater.exe`, aset resmi, dan dokumentasi).
