"""QELHORA Diagnostics Center Dialog (Section J)."""

from __future__ import annotations

import json
from typing import Optional

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from kbs.app_meta import PRODUCT_NAME, get_logs_dir
from kbs.services.diagnostics import (
    collect_diagnostics,
    export_diagnostic_zip,
    format_diagnostics_markdown,
)
from kbs.services.settings import SettingsManager


class DiagnosticsDialog(QDialog):
    """Structured Diagnostics Center showing Application, Runtime, Astronomical Data, System & Update health."""

    def __init__(self, settings_mgr: SettingsManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.settings_mgr = settings_mgr
        self._diag = {}
        self.setWindowTitle(f"{PRODUCT_NAME} — Diagnostics Center")
        self.setMinimumSize(620, 480)

        root = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.txt_summary = QPlainTextEdit(); self.txt_summary.setReadOnly(True)
        self.txt_json = QPlainTextEdit(); self.txt_json.setReadOnly(True)
        self.txt_logs = QPlainTextEdit(); self.txt_logs.setReadOnly(True)
        self.tabs.addTab(self.txt_summary, "Ringkasan Kesehatan")
        self.tabs.addTab(self.txt_json, "Detail Sistem (JSON)")
        self.tabs.addTab(self.txt_logs, "Log Terbaru")
        root.addWidget(self.tabs, 1)

        btn_row = QHBoxLayout()
        btn_run = QPushButton("Run Diagnostics")
        btn_run.setObjectName("PrimaryBtn")
        btn_run.clicked.connect(self.run_diagnostics)
        btn_save = QPushButton("Save Report (ZIP)")
        btn_save.clicked.connect(self._save_report)
        btn_logs = QPushButton("Open Logs Folder")
        btn_logs.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(get_logs_dir()))))
        btn_copy = QPushButton("Copy System Info")
        btn_copy.clicked.connect(self._copy_info)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        for b in (btn_run, btn_save, btn_logs, btn_copy):
            btn_row.addWidget(b)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_close)
        root.addLayout(btn_row)

        self.run_diagnostics()

    def run_diagnostics(self) -> None:
        self._diag = collect_diagnostics(settings=self.settings_mgr.settings, include_logs=True)
        self.txt_summary.setPlainText(format_diagnostics_markdown(self._diag))
        self.txt_json.setPlainText(json.dumps({k: v for k, v in self._diag.items() if k != "recentLogs"}, indent=2, ensure_ascii=False))
        self.txt_logs.setPlainText(self._diag.get("recentLogs", ""))

    def _save_report(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Simpan Diagnostic Report", "QELHORA_Diagnostics_Report.zip", "ZIP Archive (*.zip)")
        if path:
            export_diagnostic_zip(path, self._diag)
            QMessageBox.information(self, "Tersimpan", f"Laporan diagnostik tersimpan di:\n{path}")

    def _copy_info(self) -> None:
        QApplication.clipboard().setText(self.txt_summary.toPlainText())
        QMessageBox.information(self, "Disalin", "Informasi sistem telah disalin ke clipboard.")
