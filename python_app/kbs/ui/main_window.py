"""Main Native Desktop Window for QELHORA v2.2.0 (PySide6 + PyVistaQt + PyQtGraph).

Complete Desktop Product Shell:
- Branded QELHORA window title & official QELHORA icon
- Full native Menu Bar: File, View, Tools, Help (all items wired to real functionality)
- 5 Workspaces: Transform, Explore, Daily Motion, Measurement, Learning
- Automatic background GitHub update check (24h throttled, non-blocking)
- Persistent Settings, Diagnostics Center, Report an Issue, About QELHORA, What's New
- Keyboard 3D Navigation (Arrows, Shift+Arrows, +/-, Home, R, Space).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Optional

from PySide6.QtCore import Qt, QThreadPool, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QKeyEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from kbs.app_meta import (
    PRODUCT_NAME,
    TAGLINE,
    VERSION,
    get_logs_dir,
    resolve_asset_path,
)
from kbs.core.astronomical_time import ObserverLocation
from kbs.services.settings import SettingsManager
from kbs.services.updater import (
    UpdateCheckResult,
    UpdateCheckWorker,
    consume_pending_update_result,
    should_auto_check,
)
from kbs.state import AppState, WorkspaceId
from kbs.ui.dialogs.about_dialog import AboutQelhoraDialog
from kbs.ui.dialogs.diagnostics_dialog import DiagnosticsDialog
from kbs.ui.dialogs.docs_viewer_dialog import DocsViewerDialog, open_local_doc
from kbs.ui.dialogs.export_dialog import ExportDialog
from kbs.ui.dialogs.report_issue_dialog import ReportIssueDialog
from kbs.ui.dialogs.settings_dialog import SettingsDialog
from kbs.ui.dialogs.update_dialog import (
    UpdateCompletedDialog,
    UpdateDialog,
    UpdateRecoveryDialog,
)
from kbs.ui.panels.daily_motion_chart import DailyMotionChartPanel
from kbs.ui.panels.formula_panel import FormulaPanel
from kbs.ui.panels.input_panel import InputPanel
from kbs.ui.panels.inspector_panel import InspectorPanel
from kbs.ui.panels.layer_panel import LayerPanel
from kbs.ui.panels.measurement_panel import MeasurementPanel
from kbs.ui.panels.objects_panel import ObjectsPanel
from kbs.ui.styles import get_stylesheet
from kbs.visualization.four_view_widget import FourViewWidget

SHORTCUTS_MD = """# QELHORA — Keyboard Shortcuts

| Shortcut | Fungsi |
|---|---|
| `Arrow Keys` | Putar kamera 3D bertahap (6°) |
| `Shift + Arrow Keys` | Putar kamera 3D langkah besar (20°) |
| `+` / `-` | Zoom In / Zoom Out |
| `Home` / `R` | Reset orientasi kamera semua viewport |
| `Space` | Play / Pause simulasi gerak harian |
| `Ctrl + N` | Proyek Baru |
| `Ctrl + O` | Buka Proyek (`.kbsproj`) |
| `Ctrl + S` | Simpan Proyek (`.kbsproj`) |
| `Ctrl + E` | Export Center (4K UHD PNG / PDF / CSV / JSON / 3D Mesh) |
| `Ctrl + ,` | Settings & Preferences |
"""


class MainWindow(QMainWindow):
    """Primary QELHORA native PySide6 desktop laboratory window."""

    def __init__(
        self,
        state: Optional[AppState] = None,
        settings_mgr: Optional[SettingsManager] = None,
    ) -> None:
        super().__init__()
        self.settings_mgr = settings_mgr or SettingsManager()
        self.state = state or AppState(self)
        self.state.theme = "light" if self.settings_mgr.settings.theme == "light" else "dark"
        self._current_project_path: Optional[str] = None
        self._pool = QThreadPool.globalInstance()

        self.setWindowTitle(f"{PRODUCT_NAME} v{VERSION} — {TAGLINE}")
        s = self.settings_mgr.settings
        if s.remember_window_size:
            self.resize(max(1160, s.window_width), max(700, s.window_height))
        else:
            self.resize(1440, 880)
        self.setMinimumSize(1160, 700)

        icon_path = resolve_asset_path("icons", "qelhora_icon.ico") or resolve_asset_path("icons", "qelhora_icon_256.png")
        if icon_path is not None and icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # Main horizontal splitter: smooth non-opaque resize so VTK OpenGL windows never stutter/jump!
        self.splitter = QSplitter(Qt.Horizontal, self)
        self.splitter.setHandleWidth(5)
        self.splitter.setOpaqueResize(False)
        self.splitter.setChildrenCollapsible(False)

        self.input_panel = InputPanel(self.state, self)
        self.input_panel.setMinimumWidth(355)

        # Center vertical splitter: Top Four-View 3D + Learning Bar | Bottom Interactive PyQtGraph Chart
        self.center_splitter = QSplitter(Qt.Vertical, self)
        self.center_splitter.setHandleWidth(5)
        self.center_splitter.setOpaqueResize(False)
        self.center_splitter.setChildrenCollapsible(False)

        top_3d_box = QWidget(self)
        top_vl = QVBoxLayout(top_3d_box)
        top_vl.setContentsMargins(0, 0, 0, 0)
        top_vl.setSpacing(4)

        self.four_view = FourViewWidget(self.state, top_3d_box)
        top_vl.addWidget(self.four_view, 1)

        self.learning_bar = self._build_learning_bar()
        self.learning_bar.setVisible(False)
        top_vl.addWidget(self.learning_bar)

        self.daily_chart = DailyMotionChartPanel(self.state, self)

        self.center_splitter.addWidget(top_3d_box)
        self.center_splitter.addWidget(self.daily_chart)
        self.center_splitter.setSizes([590, 210])
        self.center_splitter.setStretchFactor(0, 3)
        self.center_splitter.setStretchFactor(1, 1)

        # Right Tabbed Scientific Inspector
        self.right_tabs = QTabWidget(self)
        self.right_tabs.setMinimumWidth(280)

        self.inspector_panel = InspectorPanel(self.state, self)
        self.formula_panel = FormulaPanel(self.state, self)
        self.layer_panel = LayerPanel(self.state, self)
        self.objects_panel = ObjectsPanel(self.state, self)
        self.measurement_panel = MeasurementPanel(self.state, self)

        self.right_tabs.addTab(self.inspector_panel, "Koordinat")
        self.right_tabs.addTab(self.objects_panel, "Objek & Lintasan")
        self.right_tabs.addTab(self.formula_panel, "Rumus")
        self.right_tabs.addTab(self.layer_panel, "Layer 3D")
        self.right_tabs.addTab(self.measurement_panel, "Pengukuran")

        self.splitter.addWidget(self.input_panel)
        self.splitter.addWidget(self.center_splitter)
        self.splitter.addWidget(self.right_tabs)
        self.splitter.setSizes([385, 1055, 360])
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 0)
        self.setCentralWidget(self.splitter)

        # Startup layout: show ONLY wider Left Panel + 4 Celestial Sphere Viewports!
        self.right_tabs.setVisible(False)
        self.daily_chart.setVisible(False)

        self._ws_buttons: Dict[WorkspaceId, QPushButton] = {}
        self._build_menus()
        self._build_toolbar()
        self.main_toolbar.setVisible(s.show_toolbar)

        # Status Bar
        self.status_bar = QStatusBar(self)
        self.setStatusBar(self.status_bar)
        self.lbl_status_model = QLabel("")
        self.status_bar.addPermanentWidget(self.lbl_status_model)

        self.state.status_updated.connect(lambda msg: self.status_bar.showMessage(msg, 6000))
        self.state.calculation_updated.connect(self._update_status_summary)
        self.state.fast_positions_updated.connect(self._update_status_summary)
        self.state.theme_updated.connect(self._apply_theme)

        self._apply_theme(self.state.theme)
        self._update_status_summary()
        self.status_bar.showMessage(f"Ready — {PRODUCT_NAME} v{VERSION} ({TAGLINE})", 6000)

        self._update_reminded_this_session: bool = False

        # Check post-update completion/recovery state first (deferred 600ms after show)
        QTimer.singleShot(600, self._check_post_update_status)

        # Non-blocking Automatic Update Check on EVERY startup (deferred 1.5s, never blocks GUI)
        if s.auto_check_updates and should_auto_check(s.update_frequency, s.last_update_check_utc):
            QTimer.singleShot(1500, self._run_background_update_check)

    def _build_learning_bar(self) -> QFrame:
        bar = QFrame(self)
        bar.setObjectName("CardBox")
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(8, 5, 8, 5)
        hl.setSpacing(6)
        hl.addWidget(QLabel("<b>Eksperimen Lintang:</b>"))
        for label, lat in (
            ("Ekuator (0°)", 0.0),
            ("Jakarta (-6.2°)", -6.2088),
            ("London (+51.5°)", 51.5074),
            ("Kutub Utara (+90°)", 90.0),
            ("Kutub Selatan (-90°)", -90.0),
        ):
            btn = QPushButton(label)
            btn.setObjectName("ViewportMiniBtn")
            btn.clicked.connect(lambda _c=False, lv=lat: self._jump_latitude(lv))
            hl.addWidget(btn)
        hl.addStretch(1)
        btn_anim = QPushButton("Animasi Basis (Hor→Eq→Ekl)")
        btn_anim.setObjectName("ViewportMiniBtn")
        btn_anim.clicked.connect(self._animate_basis)
        hl.addWidget(btn_anim)
        return bar

    def _jump_latitude(self, lat_deg: float) -> None:
        o = self.state.observer
        self.state.set_observer_with_meta(
            ObserverLocation(f"Eksperimen φ={lat_deg:+.1f}°", lat_deg, o.longitude_deg, o.elevation_m, o.timezone_offset_hours),
            source="Manual Entry (Eksperimen)",
            iana_tz=self.state.location_iana_tz,
        )

    def _animate_basis(self) -> None:
        for i, frame in enumerate(("horizon", "equatorial", "ecliptic", "horizon")):
            QTimer.singleShot(i * 900, lambda f=frame: self.state.set_combined_orientation(f))  # type: ignore[arg-type]

    def _build_menus(self) -> None:
        mb = self.menuBar()

        # --- FILE ---
        m_file = mb.addMenu("&File")
        act_new = QAction("New Project", self)
        act_new.setShortcut(QKeySequence.New)
        act_new.triggered.connect(self._new_project)
        m_file.addAction(act_new)

        act_open = QAction("Open Project (.kbsproj)...", self)
        act_open.setShortcut(QKeySequence.Open)
        act_open.triggered.connect(self._open_project)
        m_file.addAction(act_open)

        act_save = QAction("Save Project", self)
        act_save.setShortcut(QKeySequence.Save)
        act_save.triggered.connect(self._save_project)
        m_file.addAction(act_save)

        act_save_as = QAction("Save As...", self)
        act_save_as.setShortcut(QKeySequence.SaveAs)
        act_save_as.triggered.connect(self._save_project_as)
        m_file.addAction(act_save_as)

        m_file.addSeparator()
        act_export = QAction("Export (4K UHD PNG / PDF / CSV / JSON / 3D Mesh)...", self)
        act_export.setShortcut("Ctrl+E")
        act_export.triggered.connect(self.open_export_dialog)
        m_file.addAction(act_export)

        m_file.addSeparator()
        act_settings = QAction("Settings...", self)
        act_settings.setShortcut("Ctrl+,")
        act_settings.triggered.connect(self.open_settings_dialog)
        m_file.addAction(act_settings)

        m_file.addSeparator()
        act_exit = QAction("Exit", self)
        act_exit.setShortcut("Alt+F4")
        act_exit.triggered.connect(self.close)
        m_file.addAction(act_exit)

        # --- VIEW ---
        m_view = mb.addMenu("&View")
        m_ws = m_view.addMenu("Workspace")
        for wid, wlbl in (
            ("transform", "Transform"),
            ("explore", "Explore"),
            ("daily_motion", "Daily Motion"),
            ("measurement", "Measurement"),
            ("learning", "Learning"),
        ):
            a = QAction(wlbl, self)
            a.triggered.connect(lambda _c=False, w=wid: self.set_workspace(w))  # type: ignore[arg-type]
            m_ws.addAction(a)

        m_view.addSeparator()
        for label, mode in (
            ("Four View (2×2)", "four"),
            ("Three View", "three"),
            ("Two View", "two"),
            ("Single View", "single"),
        ):
            act = QAction(label, self)
            act.triggered.connect(lambda _c=False, m=mode: self.state.set_layout_mode(m))  # type: ignore[arg-type]
            m_view.addAction(act)

        m_view.addSeparator()
        act_layers = QAction("Layer Manager", self)
        act_layers.triggered.connect(lambda: self.right_tabs.setCurrentWidget(self.layer_panel))
        m_view.addAction(act_layers)

        m_cam = m_view.addMenu("Camera Controls")
        a_rc = QAction("Reset All Cameras", self)
        a_rc.triggered.connect(lambda: self.state.camera_preset_requested.emit("all", "default"))
        m_cam.addAction(a_rc)
        a_ortho = QAction("Toggle Orthographic / Perspective", self)
        a_ortho.triggered.connect(lambda: self.btn_ortho.setChecked(not self.btn_ortho.isChecked()))
        m_cam.addAction(a_ortho)

        self.act_toggle_chart = QAction("Daily Motion Chart (PyQtGraph)", self)
        self.act_toggle_chart.setCheckable(True)
        self.act_toggle_chart.setChecked(False)
        self.act_toggle_chart.toggled.connect(self.daily_chart.setVisible)
        m_view.addAction(self.act_toggle_chart)

        act_reset_layout = QAction("Reset Layout", self)
        act_reset_layout.triggered.connect(self._reset_layout)
        m_view.addAction(act_reset_layout)

        act_theme = QAction("Toggle Dark / Light Theme", self)
        act_theme.triggered.connect(self._toggle_theme)
        m_view.addAction(act_theme)

        # --- TOOLS ---
        m_tools = mb.addMenu("&Tools")
        a_t1 = QAction("Coordinate Transformation", self)
        a_t1.triggered.connect(lambda: self.set_workspace("transform"))
        m_tools.addAction(a_t1)

        a_t2 = QAction("Daily Motion Simulation", self)
        a_t2.triggered.connect(lambda: self.set_workspace("daily_motion"))
        m_tools.addAction(a_t2)

        a_t3 = QAction("Measurement Laboratory", self)
        a_t3.triggered.connect(lambda: self.set_workspace("measurement"))
        m_tools.addAction(a_t3)

        a_t4 = QAction("Astronomical Calculator (Formula Inspector)", self)
        a_t4.triggered.connect(lambda: self.right_tabs.setCurrentWidget(self.formula_panel))
        m_tools.addAction(a_t4)

        m_tools.addSeparator()
        a_t5 = QAction("Diagnostics Center...", self)
        a_t5.triggered.connect(self.open_diagnostics_dialog)
        m_tools.addAction(a_t5)

        # --- HELP ---
        m_help = mb.addMenu("&Help")
        a_man = QAction("User Manual", self)
        a_man.triggered.connect(self.open_user_manual)
        m_help.addAction(a_man)

        a_qs = QAction("Quick Start Guide", self)
        a_qs.triggered.connect(lambda: open_local_doc("Quick Start Guide", "PRODUCT_OVERVIEW.md", f"# {PRODUCT_NAME}\n\n{TAGLINE}", self))
        m_help.addAction(a_qs)

        a_sc = QAction("Keyboard Shortcuts", self)
        a_sc.triggered.connect(lambda: DocsViewerDialog("Keyboard Shortcuts", SHORTCUTS_MD, self).exec())
        m_help.addAction(a_sc)

        m_help.addSeparator()
        a_upd = QAction("Check for Updates...", self)
        a_upd.triggered.connect(lambda _c=False: self.open_update_dialog())
        m_help.addAction(a_upd)

        a_wn = QAction("Release Notes / What's New", self)
        a_wn.triggered.connect(self.open_whats_new)
        m_help.addAction(a_wn)

        m_help.addSeparator()
        a_rep = QAction("Report an Issue...", self)
        a_rep.triggered.connect(self.open_report_issue_dialog)
        m_help.addAction(a_rep)

        a_diag = QAction("Diagnostics...", self)
        a_diag.triggered.connect(self.open_diagnostics_dialog)
        m_help.addAction(a_diag)

        a_logs = QAction("Open Log Folder", self)
        a_logs.triggered.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(get_logs_dir()))))
        m_help.addAction(a_logs)

        m_help.addSeparator()
        a_about = QAction(f"About {PRODUCT_NAME}", self)
        a_about.triggered.connect(self.open_about_dialog)
        m_help.addAction(a_about)

    def _build_toolbar(self) -> None:
        tb = QToolBar("Kontrol Utama", self)
        tb.setMovable(False)
        self.main_toolbar = tb
        self.addToolBar(tb)

        # Dedicated Left & Right Sidebar Toggle Buttons
        self.btn_toggle_left = QPushButton("◧ Panel Kiri")
        self.btn_toggle_left.setCheckable(True)
        self.btn_toggle_left.setChecked(True)
        self.btn_toggle_left.setToolTip("Buka atau tutup sidebar kiri")
        self.btn_toggle_left.toggled.connect(self.input_panel.setVisible)
        tb.addWidget(self.btn_toggle_left)

        self.btn_toggle_right = QPushButton("◨ Panel Kanan")
        self.btn_toggle_right.setCheckable(True)
        self.btn_toggle_right.setChecked(False)
        self.btn_toggle_right.setToolTip("Buka atau tutup sidebar kanan")
        self.btn_toggle_right.toggled.connect(self.right_tabs.setVisible)
        tb.addWidget(self.btn_toggle_right)

        self.btn_toggle_chart = QPushButton("◫ Grafik")
        self.btn_toggle_chart.setCheckable(True)
        self.btn_toggle_chart.setChecked(False)
        self.btn_toggle_chart.setToolTip("Buka atau tutup grafik Daily Motion di bawah")
        self.btn_toggle_chart.toggled.connect(self.daily_chart.setVisible)
        tb.addWidget(self.btn_toggle_chart)

        tb.addSeparator()

        for ws_id, ws_lbl in (
            ("transform", "Transform"),
            ("explore", "Explore"),
            ("daily_motion", "Daily Motion"),
            ("measurement", "Measurement"),
            ("learning", "Learning"),
        ):
            b = QPushButton(ws_lbl)
            b.setCheckable(True)
            b.setChecked(ws_id == self.state.workspace)
            b.clicked.connect(lambda _c=False, w=ws_id: self.set_workspace(w))  # type: ignore[arg-type]
            self._ws_buttons[ws_id] = b  # type: ignore[index]
            tb.addWidget(b)

        tb.addSeparator()

        self.cmb_layout = QComboBox()
        self.cmb_layout.addItem("4-View (2×2)", "four")
        self.cmb_layout.addItem("3-View", "three")
        self.cmb_layout.addItem("2-View", "two")
        self.cmb_layout.addItem("1-View", "single")
        self.cmb_layout.currentIndexChanged.connect(
            lambda: self.state.set_layout_mode(self.cmb_layout.currentData())
        )
        tb.addWidget(self.cmb_layout)

        self.btn_sync_cam = QPushButton("Sync Cam")
        self.btn_sync_cam.setCheckable(True)
        self.btn_sync_cam.toggled.connect(self._toggle_sync_cam)
        tb.addWidget(self.btn_sync_cam)

        self.cmb_sync_mode = QComboBox()
        self.cmb_sync_mode.addItem("Orient+Zoom", "orientation_zoom")
        self.cmb_sync_mode.addItem("Orient Saja", "orientation_only")
        self.cmb_sync_mode.currentIndexChanged.connect(
            lambda: setattr(self.state, "sync_camera_mode", self.cmb_sync_mode.currentData())
        )
        tb.addWidget(self.cmb_sync_mode)

        self.btn_ortho = QPushButton("Ortografis")
        self.btn_ortho.setCheckable(True)
        self.btn_ortho.setChecked(self.state.camera_projection == "orthographic")
        self.btn_ortho.toggled.connect(self._toggle_projection)
        tb.addWidget(self.btn_ortho)

        btn_reset_cam = QPushButton("Reset Cam")
        btn_reset_cam.clicked.connect(lambda: self.state.camera_preset_requested.emit("all", "default"))
        tb.addWidget(btn_reset_cam)

        tb.addSeparator()

        btn_export = QPushButton("Export 4K")
        btn_export.setObjectName("PrimaryBtn")
        btn_export.clicked.connect(self.open_export_dialog)
        tb.addWidget(btn_export)

    def _reset_layout(self) -> None:
        self.state.set_layout_mode("four")
        self.splitter.setSizes([315, 765, 360])
        self.center_splitter.setSizes([590, 210])
        self.daily_chart.setVisible(True)
        self.act_toggle_chart.setChecked(True)
        self.state.camera_preset_requested.emit("all", "default")

    def set_workspace(self, ws: WorkspaceId) -> None:
        self.state.workspace = ws
        for wid, btn in self._ws_buttons.items():
            btn.setChecked(wid == ws)
        self.learning_bar.setVisible(ws == "learning")
        if ws == "transform":
            self.state.set_target_enabled(True)
            self.right_tabs.setVisible(True)
            self.btn_toggle_right.setChecked(True)
            self.right_tabs.setCurrentWidget(self.formula_panel)
            self.daily_chart.setVisible(False)
            self.btn_toggle_chart.setChecked(False)
        elif ws == "explore":
            self.right_tabs.setVisible(False)
            self.btn_toggle_right.setChecked(False)
            self.daily_chart.setVisible(False)
            self.btn_toggle_chart.setChecked(False)
        elif ws == "daily_motion":
            self.state.set_show_daily_tracks(True)
            self.right_tabs.setVisible(True)
            self.btn_toggle_right.setChecked(True)
            self.right_tabs.setCurrentWidget(self.objects_panel)
            self.daily_chart.setVisible(True)
            self.btn_toggle_chart.setChecked(True)
            self.center_splitter.setSizes([500, 260])
        elif ws == "measurement":
            self.right_tabs.setVisible(True)
            self.btn_toggle_right.setChecked(True)
            self.right_tabs.setCurrentWidget(self.measurement_panel)
            self.daily_chart.setVisible(False)
            self.btn_toggle_chart.setChecked(False)
        elif ws == "learning":
            self.right_tabs.setVisible(True)
            self.btn_toggle_right.setChecked(True)
            self.right_tabs.setCurrentWidget(self.formula_panel)
            self.daily_chart.setVisible(True)
            self.btn_toggle_chart.setChecked(True)
        self.act_toggle_chart.setChecked(self.daily_chart.isVisible())
        self.state.workspace_updated.emit(ws)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        fw = QApplication.focusWidget()
        if isinstance(fw, (QComboBox,)) or (
            fw is not None and fw.metaObject().className() in ("QLineEdit", "QSpinBox", "QDoubleSpinBox")
        ):
            super().keyPressEvent(event)
            return

        key = event.key()
        step = 20.0 if (event.modifiers() & Qt.ShiftModifier) else 6.0
        if key == Qt.Key_Left:
            self.four_view.nudge_active_cameras(d_az=-step); return
        if key == Qt.Key_Right:
            self.four_view.nudge_active_cameras(d_az=step); return
        if key == Qt.Key_Up:
            self.four_view.nudge_active_cameras(d_el=step); return
        if key == Qt.Key_Down:
            self.four_view.nudge_active_cameras(d_el=-step); return
        if key in (Qt.Key_Plus, Qt.Key_Equal):
            self.four_view.nudge_active_cameras(zoom=1.15); return
        if key == Qt.Key_Minus:
            self.four_view.nudge_active_cameras(zoom=0.87); return
        if key in (Qt.Key_Home, Qt.Key_R):
            self.state.camera_preset_requested.emit("all", "default"); return
        if key == Qt.Key_Space:
            self.daily_chart.toggle_play_shortcut(); return
        super().keyPressEvent(event)

    # --- Product Lifecycle Dialog Launchers ---

    def _graceful_close_for_update(self) -> None:
        """Persist settings/session cleanly and exit QELHORA so QELHORA-Updater can run Inno Setup."""
        if self._current_project_path:
            try:
                self.state.save_project_file(self._current_project_path)
            except Exception:
                pass
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def _check_post_update_status(self) -> None:
        comp = consume_pending_update_result()
        if comp is None:
            return
        if comp.status == "success":
            dlg = UpdateCompletedDialog(comp, on_view_whats_new=self.open_whats_new, parent=self)
            dlg.exec()
        elif comp.status == "failed":
            dlg = UpdateRecoveryDialog(
                comp,
                self.settings_mgr,
                on_request_app_close=self._graceful_close_for_update,
                parent=self,
            )
            dlg.exec()
        else:
            self.status_bar.showMessage(comp.message, 8000)

    def _run_background_update_check(self) -> None:
        worker = UpdateCheckWorker(self.settings_mgr.settings.update_channel)
        worker.signals.finished.connect(self._on_bg_update_checked)
        self._pool.start(worker)

    def _on_bg_update_checked(self, res: UpdateCheckResult) -> None:
        self.settings_mgr.settings.last_update_check_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if res.release is not None:
            self.settings_mgr.settings.last_seen_latest_version = res.release.version
        self.settings_mgr.save()
        if (
            res.status == "update_available"
            and self.settings_mgr.settings.notify_on_update
            and not self._update_reminded_this_session
        ):
            dlg = UpdateDialog(
                self.settings_mgr,
                preloaded_result=res,
                on_request_app_close=self._graceful_close_for_update,
                popup_mode=True,
                parent=self,
            )
            if self.settings_mgr.settings.auto_download_updates and res.release and (
                res.release.expected_sha256 or res.release.checksum_url
            ):
                QTimer.singleShot(250, dlg._start_download)
            code = dlg.exec()
            if code == 0:  # Remind Me Later (reject)
                self._update_reminded_this_session = True
        elif res.status in ("no_internet", "rate_limited", "check_failed"):
            self.status_bar.showMessage(f"Info pembaruan: {res.message}", 5000)

    def open_update_dialog(self, preloaded: Optional[UpdateCheckResult] = None) -> None:
        if not isinstance(preloaded, UpdateCheckResult):
            preloaded = None
        dlg = UpdateDialog(
            self.settings_mgr,
            preloaded_result=preloaded,
            on_request_app_close=self._graceful_close_for_update,
            popup_mode=False,
            parent=self,
        )
        dlg.exec()

    def open_about_dialog(self) -> None:
        dlg = AboutQelhoraDialog(
            on_check_updates=lambda _c=False: self.open_update_dialog(),
            on_open_manual=self.open_user_manual,
            on_open_licenses=lambda: open_local_doc("Third-Party Licenses", "THIRD_PARTY_LICENSES.md", "# Third-Party Licenses\n\nPySide6 (LGPLv3), PyVista (MIT), VTK (BSD-3), NumPy/SciPy (BSD-3), Skyfield (MIT), ReportLab (BSD), PyQtGraph (MIT).", self),
            parent=self,
        )
        dlg.exec()

    def open_report_issue_dialog(self) -> None:
        o = self.state.observer
        obs_str = f"{o.name} (φ={o.latitude_deg:+.4f}°, λ={o.longitude_deg:+.4f}°)"
        dlg = ReportIssueDialog(self.settings_mgr, observer_summary=obs_str, parent=self)
        dlg.exec()

    def open_diagnostics_dialog(self) -> None:
        dlg = DiagnosticsDialog(self.settings_mgr, parent=self)
        dlg.exec()

    def open_settings_dialog(self) -> None:
        dlg = SettingsDialog(
            self.settings_mgr,
            on_check_updates_now=self.open_update_dialog,
            parent=self,
        )
        if dlg.exec():
            s = self.settings_mgr.settings
            self.state.theme = "light" if s.theme == "light" else "dark"
            self.state.theme_updated.emit(self.state.theme)
            self.main_toolbar.setVisible(s.show_toolbar)
            self.state.status_updated.emit("Pengaturan QELHORA disimpan.")

    def open_user_manual(self) -> None:
        open_local_doc("User Manual", "USER_MANUAL.md", f"# {PRODUCT_NAME} User Manual\n\nDokumentasi lokal.", self)

    def open_whats_new(self) -> None:
        open_local_doc("Release Notes / What's New", "CHANGELOG.md", f"# {PRODUCT_NAME} v{VERSION}\n\nLihat docs/CHANGELOG.md.", self)

    def open_export_dialog(self) -> None:
        dlg = ExportDialog(self.state, self.four_view, self)
        dlg.exec()

    # --- Project File Operations ---

    def _new_project(self) -> None:
        self._current_project_path = None
        self.state.reset_defaults()
        self.state.set_target_enabled(False)
        self.state.status_updated.emit("Proyek baru dibuat.")

    def _save_project(self) -> None:
        if self._current_project_path:
            self.state.save_project_file(self._current_project_path)
            self.state.status_updated.emit(f"Proyek disimpan: {self._current_project_path}")
        else:
            self._save_project_as()

    def _save_project_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save QELHORA Project", "QELHORA_Session.kbsproj", "QELHORA Project (*.kbsproj)")
        if path:
            self._current_project_path = path
            self.state.save_project_file(path)
            self.state.status_updated.emit(f"Proyek disimpan: {path}")

    def _open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open QELHORA Project", "", "QELHORA Project (*.kbsproj)")
        if path:
            try:
                self.state.load_project_file(path)
                self._current_project_path = path
            except Exception as exc:
                QMessageBox.critical(self, "Gagal Membuka Proyek", str(exc))

    def _toggle_sync_cam(self, checked: bool) -> None:
        self.state.sync_cameras = checked
        self.state.status_updated.emit(
            "Sinkronisasi kamera 4 viewport aktif." if checked else "Kamera tiap viewport kembali independen."
        )

    def _toggle_projection(self, ortho: bool) -> None:
        self.state.camera_projection = "orthographic" if ortho else "perspective"
        self.btn_ortho.setText("Ortografis" if ortho else "Perspektif")
        self.state.projection_updated.emit()

    def _toggle_theme(self) -> None:
        self.state.theme = "light" if self.state.theme == "dark" else "dark"
        self.settings_mgr.settings.theme = self.state.theme
        self.settings_mgr.save()
        self.state.theme_updated.emit(self.state.theme)

    def _apply_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(get_stylesheet(theme))

    def _update_status_summary(self) -> None:
        res = self.state.result
        if res.valid:
            tgt_txt = f"{self.state.source_system.upper()}→{self.state.target_system.upper()}" if self.state.target_enabled else "Target: Nonaktif"
            self.lbl_status_model.setText(
                f"{self.state.observer.name} | JD {res.time_state.jd_utc:.5f} | "
                f"LST {res.time_state.active_lst_deg / 15.0:.3f}h | {tgt_txt}"
            )

    def closeEvent(self, event) -> None:
        if self.settings_mgr.settings.remember_window_size:
            self.settings_mgr.settings.window_width = self.width()
            self.settings_mgr.settings.window_height = self.height()
            self.settings_mgr.settings.last_workspace = self.state.workspace
            self.settings_mgr.save()
        self.daily_chart._stop_play()
        self.four_view.close_all()
        super().closeEvent(event)
