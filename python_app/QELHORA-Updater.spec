# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onefile specification for QELHORA-Updater.exe (Lightweight Self-Update Helper)."""

from pathlib import Path

ROOT = Path(SPECPATH).resolve()

a = Analysis(
    [str(ROOT / "kbs" / "updater_helper.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6",
        "PyQt5",
        "PyQt6",
        "vtk",
        "vtkmodules",
        "pyvista",
        "numpy",
        "scipy",
        "matplotlib",
        "astropy",
        "sympy",
        "skyfield",
        "tkinter",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="QELHORA-Updater",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(ROOT / "assets" / "icons" / "qelhora_icon.ico"),
)
