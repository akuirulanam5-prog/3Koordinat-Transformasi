# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onedir specification for QELHORA v2.2.0 (Native Windows Desktop)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()
REPO_ROOT = ROOT.parent

datas = [
    (str(ROOT / "assets" / "ephemeris" / "de421.bsp"), "assets/ephemeris"),
    (str(ROOT / "assets" / "location_database" / "world_capitals.json"), "assets/location_database"),
    (str(ROOT / "assets" / "icons" / "qelhora_icon.ico"), "assets/icons"),
    (str(ROOT / "assets" / "icons" / "qelhora_logo.png"), "assets/icons"),
    (str(ROOT / "assets" / "icons" / "qelhora_logo.svg"), "assets/icons"),
    (str(ROOT / "assets" / "icons" / "qelhora_icon_256.png"), "assets/icons"),
    (str(ROOT / "assets" / "icons" / "qelhora_icon_512.png"), "assets/icons"),
]
for doc_name in ("PRODUCT_OVERVIEW.md", "USER_MANUAL.md", "CHANGELOG.md", "UPDATE_SYSTEM.md", "REPORTING_ISSUES.md", "PRIVACY.md", "THIRD_PARTY_LICENSES.md"):
    dp = REPO_ROOT / "docs" / doc_name
    if dp.exists():
        datas.append((str(dp), "docs"))

datas += collect_data_files("skyfield")
datas += collect_data_files("pyvista")
datas += collect_data_files("tzdata")

hiddenimports = [
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
    "qtpy",
    "pyqtgraph",
    "packaging.version",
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
    "matplotlib.backends.backend_svg",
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
    name="QELHORA",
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
    icon=str(ROOT / "assets" / "icons" / "qelhora_icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="QELHORA",
)
