"""Rotating File Logging Service for QELHORA (%LOCALAPPDATA%\\QELHORA\\Logs\\)."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Dict

from kbs.app_meta import PRODUCT_NAME, VERSION, get_logs_dir

_INITIALIZED = False


def setup_logging() -> Dict[str, Path]:
    """Configure rotating application, update, and error logs."""
    global _INITIALIZED
    log_dir = get_logs_dir()
    paths = {
        "app": log_dir / "qelhora_app.log",
        "update": log_dir / "qelhora_update.log",
        "error": log_dir / "qelhora_error.log",
    }
    if _INITIALIZED:
        return paths

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    # Root application logger
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    app_h = RotatingFileHandler(str(paths["app"]), maxBytes=2 * 1024 * 1024, backupCount=4, encoding="utf-8")
    app_h.setFormatter(fmt)
    root.addHandler(app_h)

    # Error-only rotating handler
    err_h = RotatingFileHandler(str(paths["error"]), maxBytes=2 * 1024 * 1024, backupCount=4, encoding="utf-8")
    err_h.setLevel(logging.ERROR)
    err_h.setFormatter(fmt)
    root.addHandler(err_h)

    # Dedicated update logger
    upd_logger = logging.getLogger("qelhora.updater")
    upd_h = RotatingFileHandler(str(paths["update"]), maxBytes=1 * 1024 * 1024, backupCount=3, encoding="utf-8")
    upd_h.setFormatter(fmt)
    upd_logger.addHandler(upd_h)

    _INITIALIZED = True
    logging.info("Initialized %s v%s logging at %s", PRODUCT_NAME, VERSION, log_dir)
    return paths


def read_recent_error_logs(max_lines: int = 80) -> str:
    """Read tail of error & app logs safely for Diagnostics Preview (no secrets)."""
    log_dir = get_logs_dir()
    out = []
    for name in ("qelhora_error.log", "qelhora_app.log"):
        p = log_dir / name
        if p.exists():
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                if lines:
                    out.append(f"--- {name} (last {min(len(lines), max_lines)} lines) ---")
                    out.extend(lines[-max_lines:])
            except Exception:
                pass
    return "\n".join(out) if out else "(Tidak ada catatan error terbaru)"
