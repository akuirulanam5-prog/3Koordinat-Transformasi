# QELHORA — Update Security & Integrity Controls

1. **Trusted HTTPS Host Allowlist**: Hanya mengizinkan URL HTTPS dari `github.com`, `objects.githubusercontent.com`, `release-assets.githubusercontent.com`, dan `github-releases.githubusercontent.com`. Verifikasi sertifikat TLS tidak pernah dinonaktifkan.
2. **Mandatory SHA-256 Verification (Double Check)**:
   - Diverifikasi segera setelah unduhan selesai menggunakan `digest` metadata GitHub Release asset atau berkas checksum resmi `.sha256` / `SHA256SUMS.txt`.
   - Diverifikasi ulang oleh `QELHORA-Updater.exe` tepat sebelum mengeksekusi installer.
   - Jika checksum tidak tersedia atau tidak cocok, berkas dihapus dan instalasi otomatis dibatalkan.
3. **File Size & Incomplete Download Protection**: Unduhan ditulis ke berkas `.part` terlebih dahulu; jika terputus, dibatalkan, atau ukuran tidak cocok dengan metadata rilis, berkas `.part` langsung dihapus.
4. **Optional Authenticode Inspection**: `check_authenticode_signature()` memeriksa status tanda tangan Windows Authenticode sebagai lapisan diagnostik tambahan di samping SHA-256.
5. **No Embedded Secrets & Standard UAC**: Tidak ada GitHub Personal Access Token di dalam kode atau executable. Elevasi hak akses (bila dipasang di Program Files) selalu melalui dialog UAC Windows standar via `ShellExecuteExW`.
6. **Explicit User Consent**: `Ask before installation` selalu aktif dan tidak dapat dimatikan.
