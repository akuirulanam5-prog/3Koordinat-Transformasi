# QELHORA — Auto-Update & Self-Update Test Report (v2.3.0)

## 1. Automated Test Suite (`pytest tests`)
- **Total Suite**: **34 / 34 PASSED** (termasuk `test_auto_update_system.py`, `test_qelhora_lifecycle.py`, `test_formula_engine.py`, serta seluruh uji matematika & ephemeris).
- **Formula Registry Validation**: **11 / 11 VALID**, **77 / 77** klausa trace 6-arah VALID, **0 error SVG**.

### 20 Skenario Update Teruji (`tests/integration/test_auto_update_system.py`)
1. No update available (`up_to_date`) — **PASS**
2. Update available (`update_available`) — **PASS**
3. Newer stable release — **PASS**
4. Beta release (`Beta` channel vs `Stable` filter) — **PASS**
5. Draft release ignored — **PASS**
6. Invalid version (tag & local) — **PASS**
7. No internet (`URLError`) — **PASS**
8. API timeout (`TimeoutError`) — **PASS**
9. Rate limit (`HTTP 403`) — **PASS**
10. Installer asset missing — **PASS**
11. Download interrupted (`.part` file cleaned up) — **PASS**
12. Checksum SHA-256 mismatch (rejected & deleted) — **PASS**
13. Installer integrity / size mismatch failure — **PASS**
14. User cancels download — **PASS**
15. User cancels installation (Inno Setup exit code 2 / UAC 1223) — **PASS**
16. Permission denied (`PermissionError`) — **PASS**
17. Installation successful (`status: "success"`, `version_verified: True`) — **PASS**
18. Installation failed (`UpdateRecoveryDialog`) — **PASS**
19. Application restart (`QELHORA.exe` relaunched by `QELHORA-Updater.exe`) — **PASS**
20. User data preserved (`settings.json` in `%LOCALAPPDATA%\QELHORA\`) — **PASS**

## 2. Real Windows Upgrade Integration Test (Inno Setup 6 + `QELHORA-Updater.exe`)
- **Installer**: `release\QELHORA-Setup-2.3.0.exe` (**161.35 MB**)
- **SHA-256**: `da33ec4a2deaf8c9042c74be0209e4afd7dfe96b3164302184cc77d4c15f1fed`
- **Eksekusi Nyata**: `QELHORA-Updater.exe` memverifikasi SHA-256 installer, menjalankan `QELHORA-Setup-2.3.0.exe` (Inno Setup 6, `AppId={{8E9B2F4A-7C1D-4B5E-9A3F-2026KBS20001}}`, `UsePreviousAppDir=yes`), dan menunggu hingga selesai.
- **Hasil**:
  - `UpdaterExitCode = 0`
  - `update_result.json`: `status = "success"`, `exit_code = 0`, `previous_version = "2.2.1"`, `new_version = "2.3.0"`
  - Berkas terpasang: `QELHORA.exe = True`, `QELHORA-Updater.exe = True`, `unins000.exe = True`
  - Uninstall bersih pada direktori uji sementara: **PASS**
