"""Persistent User Settings & Preferences for QELHORA (stored in %LOCALAPPDATA%\\QELHORA\\settings.json)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from kbs.app_meta import get_settings_path


@dataclass
class QelhoraSettings:
    # General
    language: str = "id"
    theme: str = "dark"
    restore_last_workspace: bool = True
    last_workspace: str = "explore"
    remember_window_size: bool = True
    window_width: int = 1440
    window_height: int = 880

    # Updates
    auto_check_updates: bool = True
    update_channel: str = "Stable"  # Stable | Beta
    update_frequency: str = "startup"  # startup | 24h | manual | disabled
    auto_download_updates: bool = False
    notify_on_update: bool = True
    ask_before_install: bool = True  # Always enforced ON
    auto_restart_after_update: bool = True
    last_update_check_utc: str = ""
    last_seen_latest_version: str = ""

    # Application
    show_splash_screen: bool = True
    confirm_dialogs: bool = True
    auto_save_session: bool = False
    error_notifications: bool = True

    # Privacy
    diagnostics_consent_default: bool = True
    include_logs_in_report: bool = True
    include_location_in_report: bool = False  # Never include exact location unless explicitly opted in

    # Export
    default_export_dir: str = ""
    default_png_resolution: str = "3840x2160"
    default_report_format: str = "pdf"
    include_metadata_footer: bool = True

    # Interface
    font_size_pt: int = 9
    show_toolbar: bool = True


class SettingsManager:
    """Loads, validates, persists, and resets QELHORA user preferences."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path: Path = path or get_settings_path()
        self.settings: QelhoraSettings = self.load()

    def load(self) -> QelhoraSettings:
        if not self.path.exists():
            return QelhoraSettings()
        try:
            raw: Dict[str, Any] = json.loads(self.path.read_text(encoding="utf-8"))
            valid_fields = set(asdict(QelhoraSettings()).keys())
            filtered = {k: v for k, v in raw.items() if k in valid_fields}
            return QelhoraSettings(**filtered)
        except Exception:
            return QelhoraSettings()

    def save(self, settings: Optional[QelhoraSettings] = None) -> Path:
        if settings is not None:
            self.settings = settings
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(asdict(self.settings), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return self.path

    def restore_defaults(self) -> QelhoraSettings:
        self.settings = QelhoraSettings()
        self.save()
        return self.settings
