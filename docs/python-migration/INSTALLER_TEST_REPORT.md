# Installer & Distribution Test Report — Koordinat Bola Langit v2.0.0

## 1. Build Artifacts

| Artifact | Path | Verified Size |
|---|---|---|
| PyInstaller Main Executable | `python_app/dist/KoordinatBolaLangit/KoordinatBolaLangit.exe` | **10.8 MB** |
| PyInstaller `--onedir` Portable Folder | `python_app/dist/KoordinatBolaLangit/` | **467.42 MB** |
| Inno Setup 6 Windows Installer | `release/KoordinatBolaLangit-Setup-2.0.0.exe` | **150.1 MB** |
| Bundled Offline Ephemeris | `_internal/assets/ephemeris/de421.bsp` | **16.01 MB** |

## 2. Automated Silent Install, Launch & Uninstall Verification

Executed on Windows 10/11 x64 (`ISCC.exe` Inno Setup 6):

| Check | Command / Condition | Result | Status |
|---|---|---|---|
| Inno Setup 6 Compilation | `ISCC.exe installer/python/KoordinatBolaLangit-Python.iss` | Compiled in 54.1s | **PASS** |
| Silent Per-User Install | `KoordinatBolaLangit-Setup-2.0.0.exe /VERYSILENT /DIR=%TEMP%\KBS200_InstallTest` | Exit code `0` | **PASS** |
| Executable & Resources Present | `KoordinatBolaLangit.exe`, `_internal/assets/ephemeris/de421.bsp`, `unins000.exe` | All present (`True`) | **PASS** |
| Live Installed Executable Launch | Launched installed `KoordinatBolaLangit.exe` directly | Alive after 6s, zero runtime errors in `%LOCALAPPDATA%\KoordinatBolaLangit\logs\kbs_runtime.log`, clean `CloseMainWindow()` exit | **PASS** |
| Silent Uninstall | `unins000.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART` | Exit code `0`, `TEST_DIR_REMAINS_AFTER_UNINSTALL = False` | **PASS** |
