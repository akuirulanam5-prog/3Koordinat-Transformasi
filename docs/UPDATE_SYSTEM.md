# QELHORA — Update System & Security Policy

## Sumber Rilis Resmi
QELHORA memeriksa rilis terbaru melalui GitHub Releases API resmi:
- Repository: `https://github.com/akuirulanam5-prog/Koordinat`
- Stable endpoint: `https://api.github.com/repos/akuirulanam5-prog/Koordinat/releases/latest`
- Beta endpoint: `https://api.github.com/repos/akuirulanam5-prog/Koordinat/releases`

## Mekanisme Keamanan
1. **Trusted HTTPS Hosts Only**: Unduhan hanya diizinkan dari `github.com` dan subdomain resmi `githubusercontent.com` dengan verifikasi TLS aktif.
2. **Mandatory SHA-256 Verification**: Setiap installer `QELHORA-Setup-X.Y.Z.exe` wajib cocok dengan digest SHA-256 metadata GitHub Release atau file `.sha256` / `SHA256SUMS.txt`. Jika checksum tidak tersedia atau tidak cocok, QELHORA menolak eksekusi otomatis dan menawarkan membuka halaman GitHub Release untuk pemeriksaan manual.
3. **User Consent**: Pembaruan tidak pernah dipasang secara diam-diam tanpa persetujuan pengguna, dan data/pengaturan pengguna di `%LOCALAPPDATA%\QELHORA` tetap dipertahankan.
4. **No Embedded Tokens**: Tidak ada Personal Access Token (PAT) GitHub yang disimpan di dalam source code maupun executable.
