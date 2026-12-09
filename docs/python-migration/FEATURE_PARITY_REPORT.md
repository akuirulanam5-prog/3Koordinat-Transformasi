# Feature Parity Report — v1.0 (Tauri/Three.js) vs v2.0 (Native Python 3.10)

| Feature Category | v1.0 Legacy (TS/Three.js) | v2.0 Native Python (PySide6/VTK) | Notes |
|---|---|---|---|
| Runtime Architecture | WebView2 / Browser / Localhost | **100% Native Desktop (Qt 6 + VTK)** | Zero browser, zero localhost, zero Node/Rust |
| 6-Way Bidirectional Transforms | TypeScript | **NumPy orthogonal matrices (`det=+1`)** | Round-trip `< 1e-10"` |
| Basic & Advanced IAU Models | TS analytical | **NumPy IAU 1976/1980 + Refraction** | Cross-checked vs Astropy 6.1.7 (`< 20"`) |
| Ephemeris (Sun, Moon, 8 Planets + Pluto) | `astronomy-engine` JS | **Skyfield + offline JPL `de421.bsp`** | Sub-arcsecond JPL ephemeris, real Moon phase terminator |
| Four-View 3D Spheres | Three.js WebGL | **4× `pyvistaqt.QtInteractor` VTK** | Native Z-up right-handed geometry, 4/3/2/1/Focus layouts |
| Camera Controls | OrbitControls | **VTK Interactor + Sync + Ortho + Presets** | 8 camera presets, synchronized camera option |
| Layer Manager | React checklist | **Hierarchical `QTreeWidget` (Global/Per-VP)** | Controls real VTK geometry |
| Formula Inspector (L1 / L2 / L3) | KaTeX (HTML) | **Offline Matplotlib MathText (`QPixmap`)** | 100% offline, driven by structured calculation trace |
| Measurement Lab | Raycast 3D | **VTK Surface Picking + Object-Pair + Dihedral** | Spherical `atan2(||u×v||, u·v)` |
| Export Center | Browser Print / Canvas | **ReportLab PDF (with 4-View img), Pillow PNG, VTK `.vtp`/`.obj`, CSV/JSON/MD, `.kbsproj`** | Native Qt file dialogs |
| Windows Installer | C# / Web launcher | **PyInstaller `--onedir` + Inno Setup 6** | Standalone `.exe`, no Python required on target PC |
