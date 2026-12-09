"""QELHORA Report an Issue Dialog with Opt-In Diagnostics Preview & Diagnostic ZIP Export (Section I)."""

from __future__ import annotations

import urllib.parse
from typing import Optional

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from kbs.app_meta import GITHUB_ISSUES_URL, PRODUCT_NAME
from kbs.services.diagnostics import (
    collect_diagnostics,
    export_diagnostic_zip,
    format_diagnostics_markdown,
)
from kbs.services.settings import SettingsManager

ISSUE_CATEGORIES = (
    ("Bug Report", "bug_report.yml"),
    ("Feature Request", "feature_request.yml"),
    ("Scientific Calculation Issue", "scientific_issue.yml"),
    ("Installation Issue", "installation_issue.yml"),
    ("Visualization Issue", "bug_report.yml"),
    ("Performance Issue", "bug_report.yml"),
)


class ReportIssueDialog(QDialog):
    """Guides users to compose a GitHub issue with transparent diagnostic preview and ZIP export."""

    def __init__(
        self,
        settings_mgr: SettingsManager,
        observer_summary: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.settings_mgr = settings_mgr
        self.observer_summary = observer_summary
        self.setWindowTitle(f"{PRODUCT_NAME} — Report an Issue")
        self.setMinimumSize(620, 560)

        root = QVBoxLayout(self)
        root.setSpacing(8)

        fl = QFormLayout()
        self.cmb_cat = QComboBox()
        for label, tmpl in ISSUE_CATEGORIES:
            self.cmb_cat.addItem(label, tmpl)
        fl.addRow("Kategori:", self.cmb_cat)

        self.txt_title = QLineEdit()
        self.txt_title.setPlaceholderText("Ringkasan singkat masalah atau usulan fitur...")
        self.txt_title.textChanged.connect(self._update_preview)
        fl.addRow("Judul Issue:", self.txt_title)

        self.txt_desc = QPlainTextEdit()
        self.txt_desc.setPlaceholderText("Jelaskan masalah secara ringkas...")
        self.txt_desc.setMaximumHeight(68)
        self.txt_desc.textChanged.connect(self._update_preview)
        fl.addRow("Deskripsi:", self.txt_desc)

        self.txt_steps = QPlainTextEdit()
        self.txt_steps.setPlaceholderText("1. ...\n2. ...")
        self.txt_steps.setMaximumHeight(58)
        self.txt_steps.textChanged.connect(self._update_preview)
        fl.addRow("Langkah Reproduksi:", self.txt_steps)

        self.txt_expected = QLineEdit()
        self.txt_expected.setPlaceholderText("Hasil yang diharapkan...")
        self.txt_expected.textChanged.connect(self._update_preview)
        fl.addRow("Hasil Diharapkan:", self.txt_expected)

        self.txt_actual = QLineEdit()
        self.txt_actual.setPlaceholderText("Hasil aktual yang terjadi...")
        self.txt_actual.textChanged.connect(self._update_preview)
        fl.addRow("Hasil Aktual:", self.txt_actual)
        root.addLayout(fl)

        # Privacy-respecting Opt-in Diagnostics checkboxes
        opt_row = QHBoxLayout()
        self.chk_diag = QCheckBox("Sertakan info diagnostik sistem & versi (tanpa data rahasia)")
        self.chk_diag.setChecked(settings_mgr.settings.diagnostics_consent_default)
        self.chk_diag.toggled.connect(self._update_preview)
        self.chk_logs = QCheckBox("Sertakan log error terbaru")
        self.chk_logs.setChecked(settings_mgr.settings.include_logs_in_report)
        self.chk_logs.toggled.connect(self._update_preview)
        self.chk_loc = QCheckBox("Sertakan lokasi pengamat aktif (opsional)")
        self.chk_loc.setChecked(False)
        self.chk_loc.toggled.connect(self._update_preview)
        for c in (self.chk_diag, self.chk_logs, self.chk_loc):
            opt_row.addWidget(c)
        root.addLayout(opt_row)

        root.addWidget(QLabel("<b>Preview Laporan (periksa sebelum dibagikan):</b>"))
        self.txt_preview = QPlainTextEdit()
        self.txt_preview.setReadOnly(True)
        root.addWidget(self.txt_preview, 1)

        btn_row = QHBoxLayout()
        btn_copy = QPushButton("Copy Report")
        btn_copy.clicked.connect(self._copy_report)
        btn_zip = QPushButton("Save Diagnostic ZIP")
        btn_zip.clicked.connect(self._save_zip)
        btn_open = QPushButton("Open GitHub Issue")
        btn_open.setObjectName("PrimaryBtn")
        btn_open.clicked.connect(self._open_github_issue)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        for b in (btn_copy, btn_zip, btn_open):
            btn_row.addWidget(b)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_cancel)
        root.addLayout(btn_row)

        self._update_preview()

    def _build_report_markdown(self) -> str:
        cat = self.cmb_cat.currentText()
        parts = [
            f"## [{cat}] {self.txt_title.text().strip() or '(Judul belum diisi)'}",
            "",
            "### Description",
            self.txt_desc.toPlainText().strip() or "—",
            "",
            "### Steps to Reproduce",
            self.txt_steps.toPlainText().strip() or "—",
            "",
            f"- **Expected Result**: {self.txt_expected.text().strip() or '—'}",
            f"- **Actual Result**: {self.txt_actual.text().strip() or '—'}",
        ]
        if self.chk_diag.isChecked():
            diag = collect_diagnostics(
                settings=self.settings_mgr.settings,
                include_logs=self.chk_logs.isChecked(),
                include_location=self.chk_loc.isChecked(),
                observer_summary=self.observer_summary,
            )
            parts.extend(["", format_diagnostics_markdown(diag)])
        return "\n".join(parts)

    def _update_preview(self) -> None:
        self.txt_preview.setPlainText(self._build_report_markdown())

    def _copy_report(self) -> None:
        QApplication.clipboard().setText(self.txt_preview.toPlainText())
        QMessageBox.information(self, "Disalin", "Isi laporan telah disalin ke clipboard.")

    def _save_zip(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Simpan Diagnostic ZIP", "QELHORA_Diagnostics.zip", "ZIP Archive (*.zip)")
        if not path:
            return
        diag = collect_diagnostics(
            settings=self.settings_mgr.settings,
            include_logs=self.chk_logs.isChecked(),
            include_location=self.chk_loc.isChecked(),
            observer_summary=self.observer_summary,
        )
        export_diagnostic_zip(path, diag, issue_summary_text=self.txt_preview.toPlainText())
        QMessageBox.information(self, "Diagnostic ZIP Tersimpan", f"Berkas tersimpan di:\n{path}\n\nAnda dapat melampirkannya pada halaman GitHub Issue.")

    def _open_github_issue(self) -> None:
        body = self.txt_preview.toPlainText()
        QApplication.clipboard().setText(body)
        tmpl = str(self.cmb_cat.currentData() or "bug_report.yml")
        title = self.txt_title.text().strip()
        params = urllib.parse.urlencode({"template": tmpl, "title": title})
        url = f"{GITHUB_ISSUES_URL}/new?{params}"
        QDesktopServices.openUrl(QUrl(url))
        QMessageBox.information(
            self,
            "Halaman GitHub Issues Dibuka",
            "Isi laporan telah disalin ke clipboard Anda. Tempelkan (Ctrl+V) pada formulir GitHub Issue "
            "dan lampirkan Diagnostic ZIP jika diperlukan.",
        )
