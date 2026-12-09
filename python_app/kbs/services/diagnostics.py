"""Diagnostics Collection & Privacy-Safe Diagnostic ZIP Export for QELHORA."""

from __future__ import annotations

import json
import platform
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from kbs.app_meta import (
    BUILD_DATE,
    BUILD_NUMBER,
    PRODUCT_NAME,
    RELEASE_CHANNEL,
    VERSION,
    get_logs_dir,
    get_user_data_dir,
    resolve_asset_path,
)
from kbs.services.logging_service import read_recent_error_logs


def _pkg_version(name: str) -> str:
    try:
        mod = __import__(name)
        if name == "vtk":
            return str(mod.vtkVersion.GetVTKVersion())
        return str(getattr(mod, "__version__", "installed"))
    except Exception:
        return "not installed"


def collect_diagnostics(
    settings=None,
    include_logs: bool = True,
    include_location: bool = False,
    observer_summary: Optional[str] = None,
) -> Dict[str, Any]:
    """Collect structured non-sensitive system, runtime, astronomical data & update diagnostics."""
    eph_path = resolve_asset_path("ephemeris", "de421.bsp")
    cap_path = resolve_asset_path("location_database", "world_capitals.json")
    logo_path = resolve_asset_path("icons", "qelhora_logo.png")
    disk = shutil.disk_usage(str(get_user_data_dir()))

    data: Dict[str, Any] = {
        "collectedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "application": {
            "productName": PRODUCT_NAME,
            "version": VERSION,
            "buildNumber": BUILD_NUMBER,
            "buildDate": BUILD_DATE,
            "releaseChannel": RELEASE_CHANNEL,
            "frozen": bool(getattr(sys, "frozen", False)),
            "startupStatus": "Running normally",
        },
        "runtime": {
            "python": platform.python_version(),
            "architecture": platform.architecture()[0],
            "PySide6": _pkg_version("PySide6"),
            "PyVista": _pkg_version("pyvista"),
            "VTK": _pkg_version("vtk"),
            "PyQtGraph": _pkg_version("pyqtgraph"),
            "NumPy": _pkg_version("numpy"),
            "SciPy": _pkg_version("scipy"),
            "Skyfield": _pkg_version("skyfield"),
            "Astropy": _pkg_version("astropy"),
        },
        "astronomicalData": {
            "ephemerisAvailable": bool(eph_path and eph_path.exists()),
            "ephemerisKernel": eph_path.name if eph_path else "Missing (Fallback active)",
            "locationDatabaseAvailable": bool(cap_path and cap_path.exists()),
            "brandingLogoAvailable": bool(logo_path and logo_path.exists()),
            "offlineReady": bool(eph_path and eph_path.exists() and cap_path and cap_path.exists()),
        },
        "system": {
            "os": f"{platform.system()} {platform.release()} ({platform.version()})",
            "machine": platform.machine(),
            "vtkRenderBackend": "VTK OpenGL2 (PyVistaQt)",
            "diskFreeGB": round(disk.free / (1024**3), 2),
        },
        "updateSystem": {
            "channel": settings.update_channel if settings else RELEASE_CHANNEL,
            "autoCheck": settings.auto_check_updates if settings else True,
            "frequency": settings.update_frequency if settings else "24h",
            "lastCheckUtc": (settings.last_update_check_utc or "Belum pernah") if settings else "—",
            "lastSeenLatestVersion": (settings.last_seen_latest_version or "—") if settings else "—",
        },
    }

    if include_location and observer_summary:
        data["optionalObserverContext"] = observer_summary

    if include_logs:
        data["recentLogs"] = read_recent_error_logs(max_lines=50)

    return data


def format_diagnostics_markdown(diag: Dict[str, Any]) -> str:
    app = diag["application"]
    rt = diag["runtime"]
    ad = diag["astronomicalData"]
    sy = diag["system"]
    lines = [
        f"### {PRODUCT_NAME} Diagnostics Summary",
        f"- **Version**: {app['version']} (Build {app['buildNumber']}, {app['releaseChannel']})",
        f"- **OS**: {sy['os']} ({sy['machine']})",
        f"- **Python / Qt / 3D**: Python {rt['python']} | PySide6 {rt['PySide6']} | PyVista {rt['PyVista']} | VTK {rt['VTK']} | PyQtGraph {rt['PyQtGraph']}",
        f"- **Scientific**: NumPy {rt['NumPy']} | SciPy {rt['SciPy']} | Skyfield {rt['Skyfield']} | Astropy {rt['Astropy']}",
        f"- **Offline Data**: Ephemeris `{ad['ephemerisKernel']}` ({'OK' if ad['ephemerisAvailable'] else 'Missing'}), World Capitals DB ({'OK' if ad['locationDatabaseAvailable'] else 'Missing'})",
        f"- **Disk Free**: {sy['diskFreeGB']} GB",
    ]
    if "optionalObserverContext" in diag:
        lines.append(f"- **Observer Context (Opt-in)**: {diag['optionalObserverContext']}")
    if "recentLogs" in diag and diag["recentLogs"]:
        lines.extend(["", "<details><summary>Recent Logs</summary>", "", "```text", diag["recentLogs"][:3000], "```", "</details>"])
    return "\n".join(lines)


def export_diagnostic_zip(
    output_path: str | Path,
    diag: Dict[str, Any],
    issue_summary_text: str = "",
) -> Path:
    """Bundle diagnostic JSON, summary markdown, and non-sensitive log files into a ZIP archive."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("diagnostics.json", json.dumps(diag, indent=2, ensure_ascii=False))
        zf.writestr("diagnostics_summary.md", format_diagnostics_markdown(diag))
        if issue_summary_text:
            zf.writestr("issue_report.md", issue_summary_text)
        log_dir = get_logs_dir()
        for name in ("qelhora_app.log", "qelhora_update.log", "qelhora_error.log"):
            p = log_dir / name
            if p.exists():
                zf.write(p, arcname=f"logs/{name}")
    return out
