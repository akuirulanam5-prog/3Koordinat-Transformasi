# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onedir specification for Koordinat Bola Langit v2.0.0 (Native Windows Desktop).

Uses clean targeted collection for PySide6, VTK, PyVista, PyVistaQt, Skyfield, and Matplotlib
while bundling the offline JPL DE421 SPK ephemeris kernel and application icons.
"""

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()

datas = [
    (str(ROOT / "assets" / "ephemeris" / "de421.bsp"), "assets/ephemeris"),
    (str(ROOT / "assets" / "location_database" / "world_capitals.json"), "assets/location_database"),
    (str(ROOT / "assets" / "icons" / "icon.ico"), "assets/icons"),
    (str(ROOT / "assets" / "icons" / "icon.png"), "assets/icons"),
]
datas += collect_data_files("skyfield")
datas += collect_data_files("pyvista")
datas += collect_data_files("tzdata")

hiddenimports = [
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtSvg",
    "qtpy",
    "pyqtgraph",
    "tzdata",
    "zoneinfo",
    "pyvistaqt",
    "pyvistaqt.plotting",
    "vtkmodules.all",
    "vtkmodules.qt.QVTKRenderWindowInteractor",
    "vtkmodules.util.numpy_support",
    "skyfield.api",
    "skyfield.almanac",
    "jplephem",
    "jplephem.spk",
    "reportlab.graphics.barcode",
    "matplotlib.backends.backend_agg",
]
hiddenimports += collect_submodules("vtkmodules")

excludes = [
    "PyQt5",
    "PyQt6",
    "tkinter",
    "IPython",
    "jupyter",
    "notebook",
    "pytest",
    "sympy",
    "astropy",
]

a = Analysis(
    [str(ROOT / "kbs" / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="KoordinatBolaLangit",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "icons" / "icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="KoordinatBolaLangit",
)
