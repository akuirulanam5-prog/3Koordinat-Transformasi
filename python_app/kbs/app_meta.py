"""Single Source of Truth for QELHORA Product Identity, Version Metadata & User Data Paths.

All Python modules, About Dialog, Export Center, PyInstaller spec, and Inno Setup build scripts
read product identity and semantic version metadata from this module.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Optional

PRODUCT_NAME: str = "QELHORA"
TAGLINE: str = "Three Celestial Coordinate Systems. One Universe."
DESCRIPTION: str = "Celestial Coordinate Transformation & Visualization"
BRAND_EXPLANATION: str = (
    "QELHORA combines Horizon, Equatorial, and Ecliptic coordinate systems "
    "in one integrated astronomical visualization and computation environment."
)
LEGACY_PRODUCT_NAME: str = "Koordinat Bola Langit"

VERSION: str = "2.4.1"
BUILD_NUMBER: str = "20261213.2"
BUILD_DATE: str = "2026-12-13"
RELEASE_CHANNEL: str = "Stable"  # Stable | Beta
GIT_COMMIT: str = "HEAD"

PUBLISHER: str = "QELHORA Astronomy Project"
APP_ID: str = "{8E9B2F4A-7C1D-4B5E-9A3F-2026KBS20001}"
EXECUTABLE_NAME: str = "QELHORA.exe"
UPDATER_EXECUTABLE_NAME: str = "QELHORA-Updater.exe"
INSTALLER_PREFIX: str = "QELHORA-Setup-"

GITHUB_OWNER: str = "akuirulanam5-prog"
GITHUB_REPO: str = "3Koordinat-Transformasi"
GITHUB_REPO_URL: str = f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}"
GITHUB_ISSUES_URL: str = f"{GITHUB_REPO_URL}/issues"
GITHUB_RELEASES_URL: str = f"{GITHUB_REPO_URL}/releases"
GITHUB_API_LATEST_RELEASE: str = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
GITHUB_API_ALL_RELEASES: str = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases"
ALLOWED_DOWNLOAD_HOSTS = (
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "github-releases.githubusercontent.com",
)


def get_user_data_dir() -> Path:
    """Return persistent per-user data directory (%LOCALAPPDATA%\\QELHORA) with safe legacy migration."""
    base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    qdir = base / PRODUCT_NAME
    qdir.mkdir(parents=True, exist_ok=True)

    # Safe one-time migration from legacy %LOCALAPPDATA%\KoordinatBolaLangit without deleting legacy files
    legacy_dir = base / "KoordinatBolaLangit"
    marker = qdir / ".migrated_from_legacy"
    if legacy_dir.exists() and not marker.exists():
        try:
            for item in legacy_dir.iterdir():
                dst = qdir / item.name
                if not dst.exists():
                    if item.is_dir():
                        shutil.copytree(item, dst, dirs_exist_ok=True)
                    else:
                        shutil.copy2(item, dst)
            marker.write_text("Migrated safely from KoordinatBolaLangit\n", encoding="utf-8")
        except Exception:
            pass
    return qdir


def get_logs_dir() -> Path:
    d = get_user_data_dir() / "Logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_updates_dir() -> Path:
    """Return persistent per-user temporary updates directory (%LOCALAPPDATA%\\QELHORA\\Updates)."""
    d = get_user_data_dir() / "Updates"
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_update_result_path() -> Path:
    return get_user_data_dir() / "update_result.json"


def get_update_log_path() -> Path:
    return get_logs_dir() / "qelhora_updater.log"


def get_settings_path() -> Path:
    return get_user_data_dir() / "settings.json"


def resolve_asset_path(*parts: str) -> Optional[Path]:
    """Locate bundled asset in PyInstaller _MEIPASS or source tree."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = Path(getattr(sys, "_MEIPASS")).joinpath("assets", *parts)
        if p.exists():
            return p
    p_dev = Path(__file__).resolve().parents[1].joinpath("assets", *parts)
    if p_dev.exists():
        return p_dev
    return None


def resolve_docs_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = Path(getattr(sys, "_MEIPASS")) / "docs"
        if p.exists():
            return p
    # Installed sibling docs folder
    if getattr(sys, "frozen", False):
        p_inst = Path(sys.executable).resolve().parent / "docs"
        if p_inst.exists():
            return p_inst
    return Path(__file__).resolve().parents[2] / "docs"
