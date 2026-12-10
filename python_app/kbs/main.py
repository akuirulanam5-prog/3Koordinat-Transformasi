"""Application Entry Point for QELHORA v2.2.0 (Native Windows Desktop)."""

from __future__ import annotations

import logging
import os
import sys
import traceback
from pathlib import Path

os.environ["QT_API"] = "pyside6"
os.environ.setdefault("PYVISTA_OFF_SCREEN", "false")

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox, QSplashScreen

from kbs.app_meta import (
    DESCRIPTION,
    PRODUCT_NAME,
    PUBLISHER,
    TAGLINE,
    VERSION,
    get_logs_dir,
    resolve_asset_path,
)
from kbs.services.logging_service import setup_logging
from kbs.services.settings import SettingsManager


def _build_splash_pixmap() -> QPixmap:
    w, h = 520, 280
    pm = QPixmap(w, h)
    pm.fill(QColor("#0B111C"))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QColor("#1E293B"))
    p.drawRect(0, 0, w - 1, h - 1)

    logo_path = resolve_asset_path("icons", "qelhora_icon_256.png")
    if logo_path and logo_path.exists():
        logo = QPixmap(str(logo_path)).scaled(112, 112, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        p.drawPixmap((w - 112) // 2, 26, logo)

    p.setPen(QColor("#F8FAFC"))
    p.setFont(QFont("Segoe UI", 20, QFont.Bold))
    p.drawText(0, 146, w, 34, Qt.AlignHCenter | Qt.AlignVCenter, PRODUCT_NAME)

    p.setPen(QColor("#38BDF8"))
    p.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
    p.drawText(0, 182, w, 24, Qt.AlignHCenter | Qt.AlignVCenter, TAGLINE)

    p.setPen(QColor("#94A3B8"))
    p.setFont(QFont("Segoe UI", 9))
    p.drawText(0, 208, w, 22, Qt.AlignHCenter | Qt.AlignVCenter, f"{DESCRIPTION}  •  v{VERSION}")
    p.drawText(0, 244, w, 22, Qt.AlignHCenter | Qt.AlignVCenter, "Initializing celestial engine & 3D viewports...")
    p.end()
    return pm


def main() -> int:
    log_paths = setup_logging()
    logging.info("Launching %s v%s", PRODUCT_NAME, VERSION)

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(PRODUCT_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(PUBLISHER)

    icon_path = resolve_asset_path("icons", "qelhora_icon.ico") or resolve_asset_path("icons", "qelhora_icon_256.png")
    if icon_path and icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    settings_mgr = SettingsManager()
    splash = None
    if settings_mgr.settings.show_splash_screen:
        splash = QSplashScreen(_build_splash_pixmap())
        splash.show()
        app.processEvents()

    def _excepthook(exc_type, exc_value, exc_tb):
        # Ignore benign Qt/VTK teardown race when QOpenGLContext/QOffscreenSurface closes during exit
        if exc_type is RuntimeError and "already deleted" in str(exc_value):
            logging.debug("Ignored benign Qt teardown error: %s", exc_value)
            return
        tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logging.error("Unhandled runtime exception:\n%s", tb_text)
        box = QMessageBox()
        box.setIcon(QMessageBox.Critical)
        box.setWindowTitle(f"{PRODUCT_NAME} — Unexpected Error")
        box.setText(
            f"{PRODUCT_NAME} mengalami kesalahan tak terduga:\n{exc_value}\n\n"
            f"Detail teknis telah disimpan ke log aplikasi:\n{log_paths['error']}"
        )
        btn_logs = box.addButton("Open Log Folder", QMessageBox.ActionRole)
        box.addButton(QMessageBox.Ok)
        box.exec()
        if box.clickedButton() == btn_logs:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(get_logs_dir())))

    sys.excepthook = _excepthook

    from kbs.ui.main_window import MainWindow

    win = MainWindow(settings_mgr=settings_mgr)
    win.show()
    if splash is not None:
        splash.finish(win)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
