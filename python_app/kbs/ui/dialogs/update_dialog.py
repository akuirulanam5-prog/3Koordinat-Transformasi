"""QELHORA Check for Updates & Update Download Dialog (Section F)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import QThreadPool, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from kbs.app_meta import GITHUB_RELEASES_URL, PRODUCT_NAME, VERSION
from kbs.services.settings import SettingsManager
from kbs.services.updater import (
    UpdateCheckResult,
    UpdateCheckWorker,
    UpdateDownloadWorker,
    launch_verified_installer,
)


class UpdateDialog(QDialog):
    """Handles manual update check, release notes display, SHA-256 verified download & safe install."""

    def __init__(
        self,
        settings_mgr: SettingsManager,
        preloaded_result: Optional[UpdateCheckResult] = None,
        on_request_app_close: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.settings_mgr = settings_mgr
        self.on_request_app_close = on_request_app_close
        if not isinstance(preloaded_result, UpdateCheckResult):
            preloaded_result = None
        self._result: Optional[UpdateCheckResult] = preloaded_result
        self._dl_worker: Optional[UpdateDownloadWorker] = None
        self._pool = QThreadPool.globalInstance()

        self.setWindowTitle(f"{PRODUCT_NAME} — Check for Updates")
        self.setMinimumSize(540, 400)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        self.lbl_heading = QLabel(f"<b>{PRODUCT_NAME} UPDATE</b>")
        self.lbl_heading.setStyleSheet("font-size: 13pt;")
        root.addWidget(self.lbl_heading)

        self.lbl_status = QLabel("Memeriksa rilis terbaru di GitHub Releases...")
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)

        info_box = QFrame()
        info_box.setObjectName("CardBox")
        ivl = QVBoxLayout(info_box)
        self.lbl_versions = QLabel(f"Current Version: {VERSION}  |  Channel: {settings_mgr.settings.update_channel}")
        self.lbl_versions.setObjectName("MonoValue")
        self.lbl_meta = QLabel("")
        self.lbl_meta.setObjectName("MutedText")
        ivl.addWidget(self.lbl_versions)
        ivl.addWidget(self.lbl_meta)
        root.addWidget(info_box)

        root.addWidget(QLabel("<b>What's New / Release Notes:</b>"))
        self.txt_notes = QTextBrowser()
        self.txt_notes.setOpenExternalLinks(True)
        root.addWidget(self.txt_notes, 1)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        self.lbl_dl_status = QLabel("")
        self.lbl_dl_status.setObjectName("MutedText")
        self.lbl_dl_status.setWordWrap(True)
        root.addWidget(self.lbl_dl_status)

        btn_row = QHBoxLayout()
        self.btn_download = QPushButton("Download and Install")
        self.btn_download.setObjectName("PrimaryBtn")
        self.btn_download.setVisible(False)
        self.btn_download.clicked.connect(self._start_download)
        btn_row.addWidget(self.btn_download)

        self.btn_cancel_dl = QPushButton("Cancel Download")
        self.btn_cancel_dl.setVisible(False)
        self.btn_cancel_dl.clicked.connect(self._cancel_download)
        btn_row.addWidget(self.btn_cancel_dl)

        self.btn_view_gh = QPushButton("View Release Notes")
        self.btn_view_gh.clicked.connect(self._open_release_page)
        btn_row.addWidget(self.btn_view_gh)

        self.btn_retry = QPushButton("Check Again")
        self.btn_retry.clicked.connect(self.start_check)
        btn_row.addWidget(self.btn_retry)

        btn_row.addStretch(1)
        self.btn_later = QPushButton("Remind Me Later")
        self.btn_later.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_later)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        if preloaded_result is not None:
            self.apply_result(preloaded_result)
        else:
            self.start_check()

    def start_check(self) -> None:
        self.lbl_status.setText("Menghubungi GitHub Releases API...")
        self.btn_download.setVisible(False)
        self.btn_retry.setEnabled(False)
        worker = UpdateCheckWorker(self.settings_mgr.settings.update_channel)
        worker.signals.finished.connect(self._on_check_finished)
        self._pool.start(worker)

    def _on_check_finished(self, res: UpdateCheckResult) -> None:
        self.btn_retry.setEnabled(True)
        self.settings_mgr.settings.last_update_check_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if res.release is not None:
            self.settings_mgr.settings.last_seen_latest_version = res.release.version
        self.settings_mgr.save()
        self.apply_result(res)

    def apply_result(self, res: UpdateCheckResult) -> None:
        self._result = res
        self.lbl_status.setText(f"<b>{res.message}</b>")
        rel = res.release
        if res.status == "update_available" and rel is not None:
            size_mb = rel.installer_size_bytes / (1024 * 1024) if rel.installer_size_bytes else 0.0
            self.lbl_versions.setText(f"Current Version: {res.current_version}   →   New Version: {rel.version}")
            has_sha = bool(rel.expected_sha256 or rel.checksum_url)
            sha_txt = "SHA-256 tersedia" if has_sha else "SHA-256 tidak tersedia (verifikasi manual)"
            self.lbl_meta.setText(
                f"Release Date: {rel.published_at or '—'}  |  Asset: {rel.installer_name or 'Tidak ada .exe'} "
                f"({size_mb:.1f} MB)  |  {sha_txt}"
            )
            self.txt_notes.setMarkdown(rel.release_notes)
            self.btn_download.setVisible(bool(rel.installer_url))
        elif res.status == "up_to_date" and rel is not None:
            self.lbl_versions.setText(f"Current Version: {res.current_version}  |  Latest Release: {rel.version}")
            self.lbl_meta.setText(f"Release Date: {rel.published_at or '—'}  |  Channel: {self.settings_mgr.settings.update_channel}")
            self.txt_notes.setMarkdown(rel.release_notes)
            self.btn_download.setVisible(False)
        else:
            self.lbl_versions.setText(f"Current Version: {res.current_version}  |  Channel: {self.settings_mgr.settings.update_channel}")
            self.lbl_meta.setText("Pemeriksaan tidak menemukan pembaruan yang dapat diunduh.")
            self.txt_notes.setPlainText(res.message)
            self.btn_download.setVisible(False)

    def _open_release_page(self) -> None:
        url = self._result.release.html_url if (self._result and self._result.release) else GITHUB_RELEASES_URL
        QDesktopServices.openUrl(QUrl(url))

    def _start_download(self) -> None:
        if not self._result or not self._result.release:
            return
        rel = self._result.release
        if not (rel.expected_sha256 or rel.checksum_url):
            ans = QMessageBox.warning(
                self,
                "Verifikasi Checksum Diperlukan",
                "Rilis ini tidak menyertakan checksum SHA-256. Demi keamanan, QELHORA tidak menjalankan "
                "installer otomatis tanpa SHA-256.\n\nBuka halaman resmi GitHub Release sekarang?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if ans == QMessageBox.Yes:
                self._open_release_page()
            return

        self.progress.setVisible(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.btn_download.setEnabled(False)
        self.btn_cancel_dl.setVisible(True)
        self.lbl_dl_status.setText(f"Mengunduh {rel.installer_name} melalui HTTPS...")

        self._dl_worker = UpdateDownloadWorker(rel)
        self._dl_worker.signals.progress.connect(self._on_dl_progress)
        self._dl_worker.signals.finished.connect(self._on_dl_finished)
        self._dl_worker.signals.failed.connect(self._on_dl_failed)
        self._pool.start(self._dl_worker)

    def _cancel_download(self) -> None:
        if self._dl_worker is not None:
            self._dl_worker.cancel()

    def _on_dl_progress(self, done: int, total: int) -> None:
        if total > 0:
            pct = int(min(100, (done * 100) // total))
            self.progress.setValue(pct)
            self.lbl_dl_status.setText(f"Mengunduh: {done / (1024*1024):.1f} MB / {total / (1024*1024):.1f} MB ({pct}%)")
        else:
            self.lbl_dl_status.setText(f"Mengunduh: {done / (1024*1024):.1f} MB...")

    def _on_dl_finished(self, installer_path_str: str) -> None:
        self.btn_cancel_dl.setVisible(False)
        self.btn_download.setEnabled(True)
        self.progress.setValue(100)
        self.lbl_dl_status.setText("Unduhan & verifikasi SHA-256 BERHASIL!")
        ans = QMessageBox.question(
            self,
            f"Pasang Pembaruan {PRODUCT_NAME}",
            f"Installer {Path(installer_path_str).name} telah diverifikasi (SHA-256 cocok).\n\n"
            f"{PRODUCT_NAME} akan ditutup sementara agar proses pembaruan berjalan aman "
            "tanpa menghapus konfigurasi dan data Anda.\n\nLanjutkan instalasi sekarang?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            try:
                launch_verified_installer(Path(installer_path_str))
                self.accept()
                if self.on_request_app_close:
                    self.on_request_app_close()
            except Exception as exc:
                QMessageBox.critical(self, "Gagal Menjalankan Installer", str(exc))

    def _on_dl_failed(self, err: str) -> None:
        self.btn_cancel_dl.setVisible(False)
        self.btn_download.setEnabled(True)
        self.progress.setVisible(False)
        self.lbl_dl_status.setText(f"Gagal: {err}")
        QMessageBox.warning(self, "Pembaruan Gagal", err)
