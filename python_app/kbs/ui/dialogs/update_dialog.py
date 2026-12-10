"""QELHORA In-App Update Center, Startup Notification Popup, Completion & Recovery Dialogs."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import Qt, QThreadPool, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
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

from kbs.app_meta import (
    GITHUB_RELEASES_URL,
    PRODUCT_NAME,
    VERSION,
    get_logs_dir,
    resolve_asset_path,
)
from kbs.services.settings import SettingsManager
from kbs.services.updater import (
    UpdateCheckResult,
    UpdateCheckWorker,
    UpdateCompletionResult,
    UpdateDownloadWorker,
    compute_file_sha256,
    prepare_and_launch_self_update,
)


def _format_bytes(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024 or unit == "GB":
            return f"{num_bytes:.1f} {unit}" if unit != "B" else f"{num_bytes} B"
        num_bytes /= 1024.0  # type: ignore[assignment]
    return f"{num_bytes:.1f} GB"


def _make_logo_label(size_px: int = 44) -> QLabel:
    lbl = QLabel()
    logo_path = resolve_asset_path("icons", "qelhora_icon_256.png") or resolve_asset_path("icons", "qelhora_logo.png")
    if logo_path and logo_path.exists():
        pm = QPixmap(str(logo_path)).scaled(size_px, size_px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        lbl.setPixmap(pm)
    lbl.setFixedSize(size_px, size_px)
    return lbl


class UpdateDialog(QDialog):
    """Unified Startup Update Notification Popup & In-App Update Center with Self-Update."""

    def __init__(
        self,
        settings_mgr: SettingsManager,
        preloaded_result: Optional[UpdateCheckResult] = None,
        on_request_app_close: Optional[Callable[[], None]] = None,
        popup_mode: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.settings_mgr = settings_mgr
        self.on_request_app_close = on_request_app_close
        self.popup_mode = popup_mode
        if not isinstance(preloaded_result, UpdateCheckResult):
            preloaded_result = None
        self._result: Optional[UpdateCheckResult] = preloaded_result
        self._dl_worker: Optional[UpdateDownloadWorker] = None
        self._verified_installer_path: Optional[Path] = None
        self._verified_sha256: str = ""
        self._pool = QThreadPool.globalInstance()

        title_suffix = "Update Available" if popup_mode else "Update Center"
        self.setWindowTitle(f"{PRODUCT_NAME} — {title_suffix}")
        self.setMinimumSize(580, 460)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        # Header with official QELHORA logo
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        hdr.addWidget(_make_logo_label(44))
        hdr_text = QVBoxLayout()
        hdr_text.setSpacing(2)
        self.lbl_heading = QLabel(
            f"<b>{PRODUCT_NAME} UPDATE AVAILABLE</b>" if popup_mode else f"<b>{PRODUCT_NAME} UPDATE CENTER</b>"
        )
        self.lbl_heading.setStyleSheet("font-size: 13pt;")
        self.lbl_status = QLabel("Status: Checking...")
        self.lbl_status.setWordWrap(True)
        hdr_text.addWidget(self.lbl_heading)
        hdr_text.addWidget(self.lbl_status)
        hdr.addLayout(hdr_text, 1)
        root.addLayout(hdr)

        # Metadata card
        info_box = QFrame()
        info_box.setObjectName("CardBox")
        ivl = QVBoxLayout(info_box)
        ivl.setSpacing(4)
        self.lbl_versions = QLabel(f"Current Version: {VERSION}  |  Channel: {settings_mgr.settings.update_channel}")
        self.lbl_versions.setObjectName("MonoValue")
        self.lbl_meta = QLabel("")
        self.lbl_meta.setObjectName("MutedText")
        self.lbl_meta.setWordWrap(True)
        last_chk = settings_mgr.settings.last_update_check_utc or "Belum pernah"
        self.lbl_last_check = QLabel(f"Last Checked: {last_chk}")
        self.lbl_last_check.setObjectName("MutedText")
        ivl.addWidget(self.lbl_versions)
        ivl.addWidget(self.lbl_meta)
        ivl.addWidget(self.lbl_last_check)
        root.addWidget(info_box)

        root.addWidget(QLabel("<b>What's New / Release Notes:</b>"))
        self.txt_notes = QTextBrowser()
        self.txt_notes.setOpenExternalLinks(True)
        root.addWidget(self.txt_notes, 1)

        # Download progress section
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        self.lbl_dl_status = QLabel("")
        self.lbl_dl_status.setObjectName("MutedText")
        self.lbl_dl_status.setWordWrap(True)
        root.addWidget(self.lbl_dl_status)

        # Action buttons
        btn_row = QHBoxLayout()
        self.btn_download = QPushButton("Update Now" if popup_mode else "Download Update")
        self.btn_download.setObjectName("PrimaryBtn")
        self.btn_download.setVisible(False)
        self.btn_download.clicked.connect(self._start_download)
        btn_row.addWidget(self.btn_download)

        self.btn_install = QPushButton("Install Update && Restart")
        self.btn_install.setObjectName("PrimaryBtn")
        self.btn_install.setVisible(False)
        self.btn_install.clicked.connect(self._install_verified_update)
        btn_row.addWidget(self.btn_install)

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
        self._verified_installer_path = None
        self._verified_sha256 = ""
        self.lbl_status.setText("<b>Status: Checking</b> — Menghubungi GitHub Releases API...")
        self.btn_download.setVisible(False)
        self.btn_install.setVisible(False)
        self.btn_retry.setEnabled(False)
        worker = UpdateCheckWorker(self.settings_mgr.settings.update_channel)
        worker.signals.finished.connect(self._on_check_finished)
        self._pool.start(worker)

    def _on_check_finished(self, res: UpdateCheckResult) -> None:
        self.btn_retry.setEnabled(True)
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.settings_mgr.settings.last_update_check_utc = now_iso
        if res.release is not None:
            self.settings_mgr.settings.last_seen_latest_version = res.release.version
        self.settings_mgr.save()
        self.lbl_last_check.setText(f"Last Checked: {now_iso}")
        self.apply_result(res)

    def apply_result(self, res: UpdateCheckResult) -> None:
        self._result = res
        rel = res.release
        if res.status == "update_available" and rel is not None:
            self.lbl_status.setText(f"<b>Status: Update Available</b> — A new version of {PRODUCT_NAME} is ready.")
            size_txt = _format_bytes(rel.installer_size_bytes) if rel.installer_size_bytes else "—"
            self.lbl_versions.setText(f"Current Version: {res.current_version}   →   Latest Version: {rel.version}")
            has_sha = bool(rel.expected_sha256 or rel.checksum_url)
            sha_txt = "SHA-256 verified source" if has_sha else "SHA-256 tidak tersedia (cek manual)"
            self.lbl_meta.setText(
                f"Channel: {self.settings_mgr.settings.update_channel}  |  Release Date: {rel.published_at or '—'}  |  "
                f"Installer: {rel.installer_name or 'Tidak ada .exe'} ({size_txt})  |  {sha_txt}"
            )
            self.txt_notes.setMarkdown(rel.release_notes)
            self.btn_download.setVisible(bool(rel.installer_url))
            self.btn_download.setEnabled(True)
            self.btn_install.setVisible(False)
        elif res.status == "up_to_date" and rel is not None:
            self.lbl_status.setText(f"<b>Status: Up to Date</b> — {res.message}")
            self.lbl_versions.setText(f"Current Version: {res.current_version}  |  Latest Version: {rel.version}")
            self.lbl_meta.setText(
                f"Channel: {self.settings_mgr.settings.update_channel}  |  Release Date: {rel.published_at or '—'}"
            )
            self.txt_notes.setMarkdown(rel.release_notes)
            self.btn_download.setVisible(False)
            self.btn_install.setVisible(False)
        else:
            self.lbl_status.setText(f"<b>Status: Update Check Notice</b> — {res.message}")
            self.lbl_versions.setText(
                f"Current Version: {res.current_version}  |  Channel: {self.settings_mgr.settings.update_channel}"
            )
            self.lbl_meta.setText("Pemeriksaan tidak menemukan pembaruan yang dapat diunduh.")
            self.txt_notes.setPlainText(res.message)
            self.btn_download.setVisible(False)
            self.btn_install.setVisible(False)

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
                "Rilis ini tidak menyertakan checksum SHA-256 yang dapat diverifikasi. Demi keamanan, "
                "QELHORA tidak menjalankan installer otomatis tanpa SHA-256.\n\n"
                "Buka halaman resmi GitHub Release untuk pemeriksaan manual?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if ans == QMessageBox.Yes:
                self._open_release_page()
            return

        self.progress.setVisible(True)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.btn_download.setEnabled(False)
        self.btn_install.setVisible(False)
        self.btn_retry.setEnabled(False)
        self.btn_cancel_dl.setVisible(True)
        self.lbl_status.setText("<b>Status: Downloading</b> — Mengunduh installer resmi dari GitHub Releases...")
        self.lbl_dl_status.setText(f"Menghubungkan HTTPS ke {rel.installer_name}...")

        self._dl_worker = UpdateDownloadWorker(rel)
        self._dl_worker.signals.progress_detailed.connect(self._on_dl_progress_detailed)
        self._dl_worker.signals.finished.connect(self._on_dl_finished)
        self._dl_worker.signals.failed.connect(self._on_dl_failed)
        self._pool.start(self._dl_worker)

    def _cancel_download(self) -> None:
        if self._dl_worker is not None:
            self._dl_worker.cancel()
        self.lbl_dl_status.setText("Membatalkan unduhan...")

    def _on_dl_progress_detailed(self, downloaded: int, total: int, speed_bps: float, eta_sec: float) -> None:
        if total > 0:
            pct = int(min(100, (downloaded * 100) // total))
            self.progress.setValue(pct)
            speed_txt = f"{_format_bytes(int(speed_bps))}/s"
            eta_txt = f" | ETA ~{int(eta_sec)}s" if eta_sec >= 1.0 else ""
            if pct >= 100:
                self.lbl_status.setText("<b>Status: Verifying</b> — Memverifikasi integritas SHA-256...")
            self.lbl_dl_status.setText(
                f"Mengunduh: {_format_bytes(downloaded)} / {_format_bytes(total)} ({pct}%) — {speed_txt}{eta_txt}"
            )
        else:
            self.lbl_dl_status.setText(f"Mengunduh: {_format_bytes(downloaded)} ({_format_bytes(int(speed_bps))}/s)...")

    def _on_dl_finished(self, installer_path_str: str, verified_sha256: str) -> None:
        self._verified_installer_path = Path(installer_path_str)
        self._verified_sha256 = verified_sha256
        self.btn_cancel_dl.setVisible(False)
        self.btn_download.setVisible(False)
        self.btn_install.setVisible(True)
        self.btn_install.setEnabled(True)
        self.btn_retry.setEnabled(True)
        self.progress.setValue(100)
        self.lbl_status.setText("<b>Status: Ready to Install</b> — Unduhan selesai & SHA-256 valid.")
        self.lbl_dl_status.setText(
            f"SHA-256 terverifikasi: {verified_sha256[:16]}...{verified_sha256[-8:]}\n"
            "Klik 'Install Update & Restart' untuk memasang pembaruan secara otomatis."
        )

    def _install_verified_update(self) -> None:
        if not self._verified_installer_path or not self._result or not self._result.release:
            return
        rel = self._result.release
        auto_restart = bool(self.settings_mgr.settings.auto_restart_after_update)
        restart_note = (
            "Setelah instalasi selesai, QELHORA akan dijalankan kembali secara otomatis."
            if auto_restart
            else "Setelah instalasi selesai, Anda dapat membuka QELHORA kembali dari Start Menu."
        )
        ans = QMessageBox.question(
            self,
            f"Pasang Pembaruan {PRODUCT_NAME} v{rel.version}",
            f"Installer {rel.installer_name} telah diverifikasi dengan SHA-256.\n\n"
            f"• Pengaturan dan data pengguna di %LOCALAPPDATA%\\QELHORA tetap aman.\n"
            f"• {PRODUCT_NAME} akan ditutup secara teratur sebelum installer Inno Setup berjalan.\n"
            f"• {restart_note}\n\n"
            "Lanjutkan pemasangan pembaruan sekarang?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            return

        try:
            self.lbl_status.setText("<b>Status: Installing</b> — Menyiapkan QELHORA-Updater...")
            self.btn_install.setEnabled(False)
            self.settings_mgr.save()
            prepare_and_launch_self_update(
                installer_path=self._verified_installer_path,
                expected_sha256=self._verified_sha256,
                new_version=rel.version,
                release_notes=rel.release_notes,
                auto_restart=auto_restart,
            )
            self.accept()
            if self.on_request_app_close is not None:
                self.on_request_app_close()
        except Exception as exc:
            self.btn_install.setEnabled(True)
            self.lbl_status.setText("<b>Status: Update Failed</b>")
            QMessageBox.critical(self, "Gagal Menjalankan Updater", str(exc))

    def _on_dl_failed(self, err: str) -> None:
        self.btn_cancel_dl.setVisible(False)
        self.btn_download.setEnabled(True)
        self.btn_retry.setEnabled(True)
        self.progress.setVisible(False)
        self.lbl_status.setText("<b>Status: Update Failed</b>")
        self.lbl_dl_status.setText(f"Unduhan gagal: {err}")
        QMessageBox.warning(
            self,
            "Unduhan Pembaruan Gagal",
            f"{err}\n\nAnda dapat mencoba mengunduh ulang atau membuka halaman GitHub Release resmi.",
        )


class UpdateCompletedDialog(QDialog):
    """Post-restart popup confirming QELHORA was updated and verified successfully."""

    def __init__(
        self,
        result: UpdateCompletionResult,
        on_view_whats_new: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{PRODUCT_NAME} — Successfully Updated")
        self.setMinimumSize(500, 360)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        hdr.addWidget(_make_logo_label(44))
        v = QVBoxLayout()
        lbl_t = QLabel(f"<b>{PRODUCT_NAME} SUCCESSFULLY UPDATED</b>")
        lbl_t.setStyleSheet("font-size: 13pt;")
        lbl_s = QLabel("Your application has been updated successfully.")
        v.addWidget(lbl_t)
        v.addWidget(lbl_s)
        hdr.addLayout(v, 1)
        root.addLayout(hdr)

        box = QFrame()
        box.setObjectName("CardBox")
        bl = QVBoxLayout(box)
        bl.addWidget(QLabel(f"Previous Version: <b>{result.previous_version or '—'}</b>"))
        bl.addWidget(QLabel(f"Current Version: <b>{VERSION}</b>"))
        root.addWidget(box)

        root.addWidget(QLabel("<b>What's New:</b>"))
        txt = QTextBrowser()
        txt.setOpenExternalLinks(True)
        txt.setMarkdown(result.release_notes or f"Pembaruan ke {PRODUCT_NAME} v{VERSION} berhasil dipasang.")
        root.addWidget(txt, 1)

        btns = QHBoxLayout()
        btns.addStretch(1)
        if on_view_whats_new is not None:
            b_wn = QPushButton("View What's New")
            b_wn.clicked.connect(lambda: (self.accept(), on_view_whats_new()))
            btns.addWidget(b_wn)
        b_ok = QPushButton("Continue")
        b_ok.setObjectName("PrimaryBtn")
        b_ok.clicked.connect(self.accept)
        btns.addWidget(b_ok)
        root.addLayout(btns)


class UpdateRecoveryDialog(QDialog):
    """Recovery dialog shown when a previous in-app update failed or was cancelled."""

    def __init__(
        self,
        result: UpdateCompletionResult,
        settings_mgr: SettingsManager,
        on_request_app_close: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._result = result
        self._settings_mgr = settings_mgr
        self._on_close = on_request_app_close
        self.setWindowTitle(f"{PRODUCT_NAME} — Update Recovery")
        self.setMinimumSize(480, 260)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        lbl_h = QLabel(f"<b>Pembaruan {PRODUCT_NAME} Belum Selesai</b>")
        lbl_h.setStyleSheet("font-size: 12pt;")
        root.addWidget(lbl_h)

        lbl_msg = QLabel(
            f"{result.message}\n\n"
            f"Kode Keluar Installer: {result.exit_code}\n"
            "Seluruh data pengguna, pengaturan, dan proyek Anda tetap aman."
        )
        lbl_msg.setWordWrap(True)
        root.addWidget(lbl_msg)

        btns = QHBoxLayout()
        inst_path = Path(result.installer_path) if result.installer_path else None
        if inst_path and inst_path.exists():
            b_retry = QPushButton("Retry Installation")
            b_retry.setObjectName("PrimaryBtn")
            b_retry.clicked.connect(self._retry_install)
            btns.addWidget(b_retry)

        b_log = QPushButton("Open Update Log")
        b_log.clicked.connect(self._open_log)
        btns.addWidget(b_log)

        btns.addStretch(1)
        b_close = QPushButton("Close")
        b_close.clicked.connect(self.accept)
        btns.addWidget(b_close)
        root.addLayout(btns)

    def _open_log(self) -> None:
        lp = Path(self._result.log_path) if self._result.log_path else get_logs_dir()
        target = lp if lp.exists() else get_logs_dir()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def _retry_install(self) -> None:
        inst = Path(self._result.installer_path)
        if not inst.exists():
            QMessageBox.warning(self, "Installer Tidak Ditemukan", "Silakan unduh ulang melalui Help → Check for Updates.")
            return
        try:
            sha = compute_file_sha256(inst)
            prepare_and_launch_self_update(
                installer_path=inst,
                expected_sha256=sha,
                new_version=self._result.new_version or VERSION,
                release_notes=self._result.release_notes,
                auto_restart=bool(self._settings_mgr.settings.auto_restart_after_update),
            )
            self.accept()
            if self._on_close is not None:
                self._on_close()
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Menjalankan Ulang", str(exc))
