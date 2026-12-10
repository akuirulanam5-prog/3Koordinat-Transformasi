"""QELHORA Settings & Preferences Dialog (Section L)."""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from kbs.app_meta import PRODUCT_NAME, VERSION
from kbs.services.settings import QelhoraSettings, SettingsManager


class SettingsDialog(QDialog):
    """Persistent user preferences across General, Updates, Application, Privacy, Export & Interface."""

    def __init__(
        self,
        settings_mgr: SettingsManager,
        on_check_updates_now: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.settings_mgr = settings_mgr
        self._on_check_updates_now = on_check_updates_now
        self.setWindowTitle(f"{PRODUCT_NAME} — Settings & Preferences")
        self.setMinimumSize(520, 420)

        root = QVBoxLayout(self)
        self.tabs = QTabWidget()

        # 1. General & Interface
        t_gen = QWidget()
        fg = QFormLayout(t_gen)
        self.cmb_lang = QComboBox()
        self.cmb_lang.addItem("Bahasa Indonesia", "id")
        self.cmb_lang.addItem("English", "en")
        fg.addRow("Bahasa (Language):", self.cmb_lang)

        self.cmb_theme = QComboBox()
        self.cmb_theme.addItem("Dark Scientific (Default)", "dark")
        self.cmb_theme.addItem("Light Scientific", "light")
        fg.addRow("Tema (Theme):", self.cmb_theme)

        self.spn_font = QSpinBox()
        self.spn_font.setRange(8, 14)
        self.spn_font.setSuffix(" pt")
        fg.addRow("Ukuran Font:", self.spn_font)

        self.chk_restore_ws = QCheckBox("Pulihkan workspace terakhir saat dibuka")
        self.chk_rem_size = QCheckBox("Ingat ukuran jendela terakhir")
        self.chk_toolbar = QCheckBox("Tampilkan toolbar utama")
        for c in (self.chk_restore_ws, self.chk_rem_size, self.chk_toolbar):
            fg.addRow(c)
        self.tabs.addTab(t_gen, "General & UI")

        # 2. Application Updates
        t_upd = QWidget()
        fu = QFormLayout(t_upd)
        self.chk_auto_upd = QCheckBox("Automatically check for updates on startup")
        fu.addRow(self.chk_auto_upd)

        self.cmb_channel = QComboBox()
        self.cmb_channel.addItem("Stable (Recommended)", "Stable")
        self.cmb_channel.addItem("Beta (Preview / Prerelease)", "Beta")
        fu.addRow("Release Channel:", self.cmb_channel)

        self.cmb_freq = QComboBox()
        self.cmb_freq.addItem("Check on every startup (Default)", "startup")
        self.cmb_freq.addItem("Check every 24 hours", "24h")
        self.cmb_freq.addItem("Check manually only", "manual")
        self.cmb_freq.addItem("Disable automatic checking", "disabled")
        fu.addRow("Check Frequency:", self.cmb_freq)

        self.chk_auto_dl = QCheckBox("Automatic download when update is available")
        fu.addRow(self.chk_auto_dl)

        self.chk_notify_upd = QCheckBox("Notify when update is available")
        fu.addRow(self.chk_notify_upd)

        self.chk_ask_install = QCheckBox("Ask before installation (Always ON for security)")
        self.chk_ask_install.setChecked(True)
        self.chk_ask_install.setEnabled(False)
        fu.addRow(self.chk_ask_install)

        self.chk_auto_restart = QCheckBox("Automatically restart QELHORA after successful update")
        fu.addRow(self.chk_auto_restart)

        s_cur = self.settings_mgr.settings
        self.lbl_upd_info = QLabel(
            f"Installed Version: {VERSION}  |  Latest Available: {s_cur.last_seen_latest_version or '—'}\n"
            f"Last Checked: {s_cur.last_update_check_utc or 'Belum pernah'}"
        )
        self.lbl_upd_info.setObjectName("MutedText")
        fu.addRow("Update Status:", self.lbl_upd_info)

        if self._on_check_updates_now is not None:
            btn_chk_now = QPushButton("Check for Updates Now")
            btn_chk_now.setObjectName("PrimaryBtn")
            btn_chk_now.clicked.connect(lambda: (self._save(), self._on_check_updates_now()))  # type: ignore[misc]
            fu.addRow(btn_chk_now)

        self.tabs.addTab(t_upd, "Application Updates")

        # 3. Application & Privacy
        t_app = QWidget()
        fa = QFormLayout(t_app)
        self.chk_splash = QCheckBox("Tampilkan splash screen saat startup")
        self.chk_confirm = QCheckBox("Tampilkan dialog konfirmasi sebelum aksi penting")
        self.chk_err_not = QCheckBox("Tampilkan notifikasi error yang ramah pengguna")
        self.chk_diag_def = QCheckBox("Default sertakan info diagnostik non-sensitif di Report Issue")
        self.chk_logs_def = QCheckBox("Default sertakan log error terbaru di Report Issue")
        lbl_priv = QLabel("Privasi: QELHORA tidak mengirim telemetry tersembunyi dan tidak pernah menyimpan token/rahasia pengguna.")
        lbl_priv.setWordWrap(True)
        lbl_priv.setObjectName("MutedText")
        for w in (self.chk_splash, self.chk_confirm, self.chk_err_not, self.chk_diag_def, self.chk_logs_def, lbl_priv):
            fa.addRow(w)
        self.tabs.addTab(t_app, "App & Privacy")

        # 4. Export
        t_exp = QWidget()
        fe = QFormLayout(t_exp)
        dir_row = QHBoxLayout()
        self.txt_exp_dir = QLineEdit()
        self.txt_exp_dir.setPlaceholderText("(Gunakan direktori terakhir)")
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_dir)
        dir_row.addWidget(self.txt_exp_dir, 1)
        dir_row.addWidget(btn_browse)
        fe.addRow("Folder Default Ekspor:", dir_row)

        self.cmb_png_res = QComboBox()
        self.cmb_png_res.addItems(["3840x2160", "1920x1080", "2560x1440"])
        fe.addRow("Resolusi Default PNG:", self.cmb_png_res)

        self.cmb_rep_fmt = QComboBox()
        self.cmb_rep_fmt.addItems(["pdf", "csv", "json", "md"])
        fe.addRow("Format Laporan Default:", self.cmb_rep_fmt)

        self.chk_exp_footer = QCheckBox("Sertakan footer metadata ilmiah pada gambar PNG")
        fe.addRow(self.chk_exp_footer)
        self.tabs.addTab(t_exp, "Export")

        root.addWidget(self.tabs, 1)

        btn_row = QHBoxLayout()
        btn_def = QPushButton("Restore Defaults")
        btn_def.clicked.connect(self._restore_defaults)
        btn_row.addWidget(btn_def)
        btn_row.addStretch(1)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton("Save")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.clicked.connect(self._save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        root.addLayout(btn_row)

        self._load_into_ui(self.settings_mgr.settings)

    def _browse_dir(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Pilih Folder Default Ekspor")
        if d:
            self.txt_exp_dir.setText(d)

    def _load_into_ui(self, s: QelhoraSettings) -> None:
        self.cmb_lang.setCurrentIndex(max(0, self.cmb_lang.findData(s.language)))
        self.cmb_theme.setCurrentIndex(max(0, self.cmb_theme.findData(s.theme)))
        self.spn_font.setValue(s.font_size_pt)
        self.chk_restore_ws.setChecked(s.restore_last_workspace)
        self.chk_rem_size.setChecked(s.remember_window_size)
        self.chk_toolbar.setChecked(s.show_toolbar)

        self.chk_auto_upd.setChecked(s.auto_check_updates)
        self.cmb_channel.setCurrentIndex(max(0, self.cmb_channel.findData(s.update_channel)))
        self.cmb_freq.setCurrentIndex(max(0, self.cmb_freq.findData(s.update_frequency)))
        self.chk_auto_dl.setChecked(s.auto_download_updates)
        self.chk_notify_upd.setChecked(s.notify_on_update)
        self.chk_ask_install.setChecked(True)
        self.chk_auto_restart.setChecked(s.auto_restart_after_update)

        self.chk_splash.setChecked(s.show_splash_screen)
        self.chk_confirm.setChecked(s.confirm_dialogs)
        self.chk_err_not.setChecked(s.error_notifications)
        self.chk_diag_def.setChecked(s.diagnostics_consent_default)
        self.chk_logs_def.setChecked(s.include_logs_in_report)

        self.txt_exp_dir.setText(s.default_export_dir)
        self.cmb_png_res.setCurrentText(s.default_png_resolution)
        self.cmb_rep_fmt.setCurrentText(s.default_report_format)
        self.chk_exp_footer.setChecked(s.include_metadata_footer)

    def _restore_defaults(self) -> None:
        self._load_into_ui(QelhoraSettings())

    def _save(self) -> None:
        s = self.settings_mgr.settings
        s.language = str(self.cmb_lang.currentData() or "id")
        s.theme = str(self.cmb_theme.currentData() or "dark")
        s.font_size_pt = self.spn_font.value()
        s.restore_last_workspace = self.chk_restore_ws.isChecked()
        s.remember_window_size = self.chk_rem_size.isChecked()
        s.show_toolbar = self.chk_toolbar.isChecked()

        s.auto_check_updates = self.chk_auto_upd.isChecked()
        s.update_channel = str(self.cmb_channel.currentData() or "Stable")
        s.update_frequency = str(self.cmb_freq.currentData() or "startup")
        s.auto_download_updates = self.chk_auto_dl.isChecked()
        s.notify_on_update = self.chk_notify_upd.isChecked()
        s.ask_before_install = True
        s.auto_restart_after_update = self.chk_auto_restart.isChecked()

        s.show_splash_screen = self.chk_splash.isChecked()
        s.confirm_dialogs = self.chk_confirm.isChecked()
        s.error_notifications = self.chk_err_not.isChecked()
        s.diagnostics_consent_default = self.chk_diag_def.isChecked()
        s.include_logs_in_report = self.chk_logs_def.isChecked()

        s.default_export_dir = self.txt_exp_dir.text().strip()
        s.default_png_resolution = self.cmb_png_res.currentText()
        s.default_report_format = self.cmb_rep_fmt.currentText()
        s.include_metadata_footer = self.chk_exp_footer.isChecked()

        self.settings_mgr.save(s)
        self.accept()
