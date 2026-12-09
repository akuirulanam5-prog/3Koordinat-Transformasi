# Koordinat Bola Langit v2.0.0 — Python 3.10 Native Desktop Edition

**Interactive Spherical Astronomy Laboratory** — Native Windows desktop software built on **Python 3.10.11**, **PySide6 (Qt 6)**, **PyVista / VTK**, **NumPy / SciPy**, **Skyfield + offline JPL DE421 SPK**, **Matplotlib MathText**, and **ReportLab**.

## Running from Source

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-dev.ps1
```

## Running Automated Tests (`pytest` + `pytest-qt` + Astropy/SymPy)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run-tests.ps1
```

## Building Standalone `.exe` & Inno Setup 6 Installer

```powershell
powershell -ExecutionPolicy Bypass -File installer\python\build-installer.ps1
```

Outputs:
- Portable executable: `python_app/dist/KoordinatBolaLangit/KoordinatBolaLangit.exe`
- Windows Installer: `release/KoordinatBolaLangit-Setup-2.0.0.exe`
