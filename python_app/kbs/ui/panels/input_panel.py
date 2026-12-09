"""Left Input Control Panel:
- 3-Mode Observer Location (Country Capital DB, Manual Decimal/DMS, Automatic)
- Observation Date & Time
- Optional Target Coordinates (Checkbox 'Enable Target Coordinates', default unchecked!)
- Astronomical Model & Refraction
- 3D Navigation Stability Settings (Lock Roll, Free Rotation, Rotation Gizmo, Camera HUD)
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from kbs.core.astronomical_time import ObservationTime
from kbs.core.coordinates import AdvancedCorrectionOptions, RefractionSettings
from kbs.core.transformations import TransformationInput
from kbs.state import AppState, EDUCATIONAL_PRESETS
from kbs.ui.panels.collapsible import CollapsibleSection
from kbs.ui.panels.location_widget import LocationSelectorWidget


class InputPanel(QScrollArea):
    """Unified Left Control Panel with 3-Mode Location & Optional Target Coordinates."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating = False
        self.setWidgetResizable(True)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 12)
        layout.setSpacing(8)

        # --- 1. 3-Mode Observer Location (Collapsible, default expanded) ---
        sec_loc = CollapsibleSection("Lokasi Pengamat (Otomatis / Manual / Ibu Kota)", expanded=True)
        self.location_widget = LocationSelectorWidget(state, sec_loc.body)
        sec_loc.body_layout.addWidget(self.location_widget)
        layout.addWidget(sec_loc)

        # --- 2. Observation Date & Time (Collapsible, default expanded) ---
        sec_time = CollapsibleSection("Tanggal & Waktu Pengamatan", expanded=True)
        vl_t = sec_time.body_layout

        row_date = QHBoxLayout()
        self.spn_year = QSpinBox(); self.spn_year.setRange(1900, 2100)
        self.spn_month = QSpinBox(); self.spn_month.setRange(1, 12)
        self.spn_day = QSpinBox(); self.spn_day.setRange(1, 31)
        for sp in (self.spn_year, self.spn_month, self.spn_day):
            sp.valueChanged.connect(self._on_time_changed)
        row_date.addWidget(QLabel("Tgl:"))
        row_date.addWidget(self.spn_year)
        row_date.addWidget(self.spn_month)
        row_date.addWidget(self.spn_day)
        vl_t.addLayout(row_date)

        row_hms = QHBoxLayout()
        self.spn_hour = QSpinBox(); self.spn_hour.setRange(0, 23)
        self.spn_min = QSpinBox(); self.spn_min.setRange(0, 59)
        self.spn_sec = QDoubleSpinBox(); self.spn_sec.setRange(0.0, 59.99); self.spn_sec.setDecimals(1)
        for sp in (self.spn_hour, self.spn_min, self.spn_sec):
            sp.valueChanged.connect(self._on_time_changed)
        row_hms.addWidget(QLabel("Jam:"))
        row_hms.addWidget(self.spn_hour)
        row_hms.addWidget(self.spn_min)
        row_hms.addWidget(self.spn_sec)
        vl_t.addLayout(row_hms)

        row_tbtn = QHBoxLayout()
        btn_now = QPushButton("Waktu Kini"); btn_now.clicked.connect(self.state.set_time_now)
        btn_m1 = QPushButton("-1 Jam"); btn_m1.clicked.connect(lambda: self.state.step_time_minutes(-60))
        btn_p1 = QPushButton("+1 Jam"); btn_p1.clicked.connect(lambda: self.state.step_time_minutes(60))
        for b in (btn_now, btn_m1, btn_p1):
            row_tbtn.addWidget(b)
        vl_t.addLayout(row_tbtn)
        layout.addWidget(sec_time)

        # --- 3. Optional Target Coordinates (Collapsible, default expanded header with unchecked box) ---
        sec_tgt = CollapsibleSection("Koordinat Target Manual (Opsional)", expanded=True)
        vl_tgt = sec_tgt.body_layout

        self.chk_enable_target = QCheckBox("Enable Target Coordinates")
        self.chk_enable_target.setChecked(self.state.target_enabled)
        self.chk_enable_target.toggled.connect(self._on_target_toggled)
        vl_tgt.addWidget(self.chk_enable_target)

        self.target_body = QWidget()
        fl_t = QFormLayout(self.target_body)
        fl_t.setContentsMargins(0, 4, 0, 0)
        fl_t.setSpacing(5)

        self.cmb_preset = QComboBox()
        self.cmb_preset.addItem("— Contoh Kasus Transformasi —", "")
        for p in EDUCATIONAL_PRESETS:
            self.cmb_preset.addItem(p["label"], p["id"])
        self.cmb_preset.currentIndexChanged.connect(self._on_preset)
        fl_t.addRow("Preset:", self.cmb_preset)

        self.txt_target_label = QLineEdit(self.state.target_label)
        self.txt_target_label.textChanged.connect(self._on_target_label_changed)
        fl_t.addRow("Label:", self.txt_target_label)

        self.cmb_source = QComboBox()
        self.cmb_target = QComboBox()
        for cid, label in (
            ("horizon", "Horizon (Alt / Az)"),
            ("equatorial", "Ekuatorial (RA / Dec)"),
            ("ecliptic", "Ekliptika (λ / β)"),
        ):
            self.cmb_source.addItem(label, cid)
            self.cmb_target.addItem(label, cid)
        self.cmb_source.currentIndexChanged.connect(self._on_systems_changed)
        self.cmb_target.currentIndexChanged.connect(self._on_systems_changed)
        fl_t.addRow("Asal:", self.cmb_source)
        fl_t.addRow("Tujuan:", self.cmb_target)

        self.lbl_c1 = QLabel("Asensio Rekta α (jam):")
        self.spn_c1 = QDoubleSpinBox(); self.spn_c1.setDecimals(6); self.spn_c1.setSingleStep(0.25)
        self.spn_c1.valueChanged.connect(self._on_coords_changed)
        self.lbl_c2 = QLabel("Deklinasi δ (°):")
        self.spn_c2 = QDoubleSpinBox(); self.spn_c2.setDecimals(6); self.spn_c2.setSingleStep(1.0)
        self.spn_c2.valueChanged.connect(self._on_coords_changed)
        fl_t.addRow(self.lbl_c1, self.spn_c1)
        fl_t.addRow(self.lbl_c2, self.spn_c2)

        btn_row = QHBoxLayout()
        btn_swap = QPushButton("Tukar Arah (⇄)"); btn_swap.clicked.connect(self.state.swap_systems)
        btn_row.addWidget(btn_swap)
        fl_t.addRow(btn_row)

        self.target_body.setVisible(self.state.target_enabled)
        vl_tgt.addWidget(self.target_body)
        layout.addWidget(sec_tgt)

        # --- 4. 3D Navigation Stability Settings (Collapsible, default collapsed to keep sidebar compact) ---
        sec_nav = CollapsibleSection("Stabilitas Navigasi 3D & Gizmo", expanded=False)
        vl_n = sec_nav.body_layout
        self.chk_lock_roll = QCheckBox("Kunci Roll Kamera (Lock Roll)")
        self.chk_lock_roll.setChecked(self.state.lock_roll)
        self.chk_lock_roll.toggled.connect(self._on_nav_changed)
        self.chk_free_rot = QCheckBox("Rotasi Bebas (Free Rotation)")
        self.chk_free_rot.setChecked(self.state.free_rotation)
        self.chk_free_rot.toggled.connect(self._on_nav_changed)
        self.chk_gizmo = QCheckBox("Tampilkan 3-Cincin Rotation Gizmo (X/Y/Z)")
        self.chk_gizmo.setChecked(self.state.show_rotation_gizmo)
        self.chk_gizmo.toggled.connect(self._on_nav_changed)
        self.chk_hud = QCheckBox("Tampilkan Info Kamera (Az/El/Roll/Dist)")
        self.chk_hud.setChecked(self.state.show_camera_hud)
        self.chk_hud.toggled.connect(self._on_nav_changed)
        for c in (self.chk_lock_roll, self.chk_free_rot, self.chk_gizmo, self.chk_hud):
            vl_n.addWidget(c)
        layout.addWidget(sec_nav)

        # --- 5. Astronomical Model & Refraction (Collapsible, default collapsed) ---
        sec_model = CollapsibleSection("Model Astronomi & Refraksi", expanded=False)
        vl_m = sec_model.body_layout
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItem("Basic / Edukasi (Bola Langit Ideal)", "basic")
        self.cmb_mode.addItem("Advanced / IAU (Presesi, Nutasi, GAST)", "advanced")
        self.cmb_mode.currentIndexChanged.connect(self._on_model_changed)
        vl_m.addWidget(self.cmb_mode)

        self.chk_aberr = QCheckBox("Aberasi Tahunan (Annual Aberration)")
        self.chk_aberr.toggled.connect(self._on_adv_changed)
        vl_m.addWidget(self.chk_aberr)

        self.chk_refr = QCheckBox("Refraksi Atmosfer (Saemundsson / Bennett)")
        self.chk_refr.toggled.connect(self._on_adv_changed)
        vl_m.addWidget(self.chk_refr)

        row_pt = QHBoxLayout()
        self.spn_press = QDoubleSpinBox(); self.spn_press.setRange(500.0, 1100.0); self.spn_press.setValue(1010.0); self.spn_press.setSuffix(" hPa")
        self.spn_press.valueChanged.connect(self._on_adv_changed)
        self.spn_temp = QDoubleSpinBox(); self.spn_temp.setRange(-40.0, 55.0); self.spn_temp.setValue(10.0); self.spn_temp.setSuffix(" °C")
        self.spn_temp.valueChanged.connect(self._on_adv_changed)
        row_pt.addWidget(self.spn_press); row_pt.addWidget(self.spn_temp)
        vl_m.addLayout(row_pt)
        layout.addWidget(sec_model)

        layout.addStretch(1)
        self.setWidget(container)

        state.calculation_updated.connect(self.sync_from_state)
        state.target_updated.connect(self.sync_from_state)
        self.sync_from_state()

    def _on_target_toggled(self, checked: bool) -> None:
        self.target_body.setVisible(checked)
        if not self._updating:
            self.state.set_target_enabled(checked)

    def _on_target_label_changed(self, text: str) -> None:
        if not self._updating:
            self.state.target_label = text.strip() or "X (Target)"
            self.state.calculation_updated.emit()

    def _on_preset(self, idx: int) -> None:
        if self._updating or idx <= 0:
            return
        pid = self.cmb_preset.currentData()
        if pid:
            self.state.target_enabled = True
            self.state.apply_preset(pid)

    def _on_systems_changed(self) -> None:
        if self._updating:
            return
        src = self.cmb_source.currentData()
        tgt = self.cmb_target.currentData()
        if src == tgt:
            order = ["horizon", "equatorial", "ecliptic"]
            tgt = order[(order.index(src) + 1) % 3]
        self.state.set_systems(src, tgt)

    def _on_coords_changed(self) -> None:
        if self._updating:
            return
        c = self.state.coords
        v1, v2 = self.spn_c1.value(), self.spn_c2.value()
        if self.state.source_system == "horizon":
            nxt = TransformationInput(v1, v2, c.ra_hours, c.dec_deg, c.ecl_lon_deg, c.ecl_lat_deg)
        elif self.state.source_system == "equatorial":
            nxt = TransformationInput(c.altitude_deg, c.azimuth_deg, v1, v2, c.ecl_lon_deg, c.ecl_lat_deg)
        else:
            nxt = TransformationInput(c.altitude_deg, c.azimuth_deg, c.ra_hours, c.dec_deg, v1, v2)
        self.state.set_coords(nxt)

    def _on_time_changed(self) -> None:
        if self._updating:
            return
        t = ObservationTime(
            year=self.spn_year.value(),
            month=self.spn_month.value(),
            day=min(self.spn_day.value(), 28 if self.spn_month.value() == 2 else 31),
            hour=self.spn_hour.value(),
            minute=self.spn_min.value(),
            second=self.spn_sec.value(),
            timezone_offset_hours=self.state.observer.timezone_offset_hours,
        )
        self.state.set_time(t)

    def _on_nav_changed(self) -> None:
        if self._updating:
            return
        self.state.lock_roll = self.chk_lock_roll.isChecked()
        self.state.free_rotation = self.chk_free_rot.isChecked()
        self.state.show_rotation_gizmo = self.chk_gizmo.isChecked()
        self.state.show_camera_hud = self.chk_hud.isChecked()
        self.state.navigation_updated.emit()

    def _on_model_changed(self) -> None:
        if not self._updating:
            self.state.set_model_mode(self.cmb_mode.currentData())

    def _on_adv_changed(self) -> None:
        if self._updating:
            return
        opts = AdvancedCorrectionOptions(
            equatorial_epoch=self.state.advanced_options.equatorial_epoch,
            enable_aberration=self.chk_aberr.isChecked(),
            refraction=RefractionSettings(
                enabled=self.chk_refr.isChecked(),
                pressure_hpa=self.spn_press.value(),
                temperature_c=self.spn_temp.value(),
            ),
        )
        self.state.set_advanced_options(opts)

    def sync_from_state(self) -> None:
        self._updating = True
        try:
            self.chk_enable_target.setChecked(self.state.target_enabled)
            self.target_body.setVisible(self.state.target_enabled)
            self.cmb_source.setCurrentIndex(self.cmb_source.findData(self.state.source_system))
            self.cmb_target.setCurrentIndex(self.cmb_target.findData(self.state.target_system))

            if self.state.source_system == "horizon":
                self.lbl_c1.setText("Altitude h (°):")
                self.spn_c1.setRange(-90.0, 90.0); self.spn_c1.setValue(self.state.coords.altitude_deg)
                self.lbl_c2.setText("Azimuth A (°):")
                self.spn_c2.setRange(0.0, 360.0); self.spn_c2.setValue(self.state.coords.azimuth_deg)
            elif self.state.source_system == "equatorial":
                self.lbl_c1.setText("Asensio Rekta α (jam):")
                self.spn_c1.setRange(0.0, 24.0); self.spn_c1.setValue(self.state.coords.ra_hours)
                self.lbl_c2.setText("Deklinasi δ (°):")
                self.spn_c2.setRange(-90.0, 90.0); self.spn_c2.setValue(self.state.coords.dec_deg)
            else:
                self.lbl_c1.setText("Bujur Ekliptika λ (°):")
                self.spn_c1.setRange(0.0, 360.0); self.spn_c1.setValue(self.state.coords.ecl_lon_deg)
                self.lbl_c2.setText("Lintang Ekliptika β (°):")
                self.spn_c2.setRange(-90.0, 90.0); self.spn_c2.setValue(self.state.coords.ecl_lat_deg)

            t = self.state.time
            self.spn_year.setValue(t.year); self.spn_month.setValue(t.month); self.spn_day.setValue(t.day)
            self.spn_hour.setValue(t.hour); self.spn_min.setValue(t.minute); self.spn_sec.setValue(t.second)

            self.cmb_mode.setCurrentIndex(self.cmb_mode.findData(self.state.model_mode))
            is_adv = self.state.model_mode == "advanced"
            self.chk_aberr.setEnabled(is_adv)
            self.chk_refr.setEnabled(is_adv)
            self.spn_press.setEnabled(is_adv and self.state.advanced_options.refraction.enabled)
            self.spn_temp.setEnabled(is_adv and self.state.advanced_options.refraction.enabled)
            self.chk_aberr.setChecked(self.state.advanced_options.enable_aberration)
            self.chk_refr.setChecked(self.state.advanced_options.refraction.enabled)
        finally:
            self._updating = False
