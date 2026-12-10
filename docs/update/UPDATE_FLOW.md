# QELHORA — End-to-End Update Flow

```mermaid
flowchart TD
    A["QELHORA Startup"] --> B["Show MainWindow"]
    B --> C["Check pending update_result.json"]
    C --> D["Async UpdateCheckWorker (GitHub API)"]
    D -->|Newer SemVer| E["Show Update Available Popup"]
    D -->|Up to Date / Offline| F["Continue Normal Astronomy Session"]
    E -->|Update Now| G["Download Installer to %LOCALAPPDATA%\\QELHORA\\Updates"]
    G --> H["Verify Size + SHA-256 Digest"]
    H -->|Valid| I["User Confirms: Install Update & Restart"]
    I --> J["Copy & Launch QELHORA-Updater.exe in Temp Dir"]
    J --> K["Graceful QELHORA Close (Save Settings/Project)"]
    K --> L["Updater Waits via WaitForSingleObject(PID)"]
    L --> M["Launch Verified Inno Setup 6 Installer"]
    M --> N["Write update_result.json + Relaunch QELHORA.exe"]
    N --> O["Show QELHORA SUCCESSFULLY UPDATED + Cleanup Temp"]
```

## Prosedur Membuat Rilis Baru (GitHub Releases)
1. Perbarui `VERSION` di `python_app/kbs/app_meta.py` dan `installer/python/QELHORA.iss`.
2. Jalankan `powershell -ExecutionPolicy Bypass -File installer\python\build-qelhora-installer.ps1`.
3. Skrip otomatis menjalankan seluruh suite `pytest`, membangun `QELHORA.exe` dan `QELHORA-Updater.exe`, mengompilasi `release\QELHORA-Setup-X.Y.Z.exe`, dan menghasilkan `QELHORA-Setup-X.Y.Z.exe.sha256` + `SHA256SUMS.txt`.
4. Buat tag `vX.Y.Z` dan publikasikan GitHub Release dengan melampirkan ketiga asset tersebut (jangan commit file `.exe` besar ke dalam Git repository).
