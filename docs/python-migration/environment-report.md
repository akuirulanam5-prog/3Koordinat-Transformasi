# Environment Audit Report — Koordinat Bola Langit (Python 3.10 Edition)

- **OS**: Windows 64-bit
- **System Python 3.10**: `Python 3.10.11` (64-bit) at `C:\Users\user\AppData\Local\Programs\Python\Python310\python.exe` (resolved via `py -3.10`)
- **Project Virtual Environment**: `c:\Koordinat Bola Langit\.venv-kbs310`
- **Global Python Modified?**: No (isolated venv only)
- **Qt Binding Policy**: **PySide6-only** (`PySide6 6.9.3`, `QT_API=pyside6`); PyQt5 and PyQt6 are not installed.
- **Inno Setup 6**: Verified at `C:\Users\user\AppData\Local\Programs\Inno Setup 6\ISCC.exe`

## Verified Installed Stack (`requirements-lock.txt`)

| Component | Package | Verified Version |
|---|---|---|
| Desktop GUI | `PySide6` | `6.9.3` |
| 3D Rendering Backend | `vtk` | `9.4.2` |
| 3D Scientific Visualization | `pyvista` | `0.46.5` |
| Qt–VTK Integration | `pyvistaqt` | `0.14.1` |
| Numerical Core | `numpy` | `2.2.6` |
| Scientific Computing | `scipy` | `1.15.3` |
| Independent Validation | `astropy` | `6.1.7` |
| Symbolic Verification | `sympy` | `1.14.0` |
| Ephemeris Engine | `skyfield` + `jplephem` | `1.55` + `2.24` |
| Offline JPL SPK Kernel | `de421.bsp` | Local bundled (`python_app/assets/ephemeris/de421.bsp`) |
| Offline Formula Renderer | `matplotlib` | `3.10.9` |
| PDF Report Generator | `reportlab` | `5.1.0` |
| Image Compositing | `Pillow` | `12.3.0` |
| Automated Testing | `pytest` + `pytest-qt` | `9.2.0` + `4.5.0` |
| Executable Packaging | `pyinstaller` | `6.22.3` |
