"""Spherical Measurement Lab Panel — Angular Separation, Click-on-Sphere Picking & Dihedral Angles."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from kbs.core.angles import format_dms
from kbs.core.ephemeris import CELESTIAL_BODY_CATALOG
from kbs.core.spherical_geometry import compute_plane_angles
from kbs.features.formula_inspector import render_mathtext_pixmap
from kbs.state import AppState


class MeasurementPanel(QScrollArea):
    """Interactive spherical astronomy measurement lab."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self.setWidgetResizable(True)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 12)
        layout.setSpacing(8)

        # 1. Interactive 3D Sphere Picking
        grp_pick = QGroupBox("Pengukuran Langsung pada Bola 3D")
        vp = QVBoxLayout(grp_pick)
        self.btn_pick = QPushButton("Aktifkan Pilih 2 Titik di Bola 3D")
        self.btn_pick.setCheckable(True)
        self.btn_pick.toggled.connect(self._toggle_pick)
        vp.addWidget(self.btn_pick)
        self.lbl_pick_hint = QLabel("Klik tombol di atas lalu klik dua titik pada salah satu viewport bola 3D.")
        self.lbl_pick_hint.setObjectName("MutedText")
        self.lbl_pick_hint.setWordWrap(True)
        vp.addWidget(self.lbl_pick_hint)
        layout.addWidget(grp_pick)

        # 2. Measure Between Two Astronomical Objects
        grp_pair = QGroupBox("Ukur Separasi Antar-Objek Astronomi")
        fp = QFormLayout(grp_pair)
        self.cmb_a = QComboBox()
        self.cmb_b = QComboBox()
        self.cmb_a.addItem("Objek Target X", "target")
        self.cmb_b.addItem("Objek Target X", "target")
        for b in CELESTIAL_BODY_CATALOG:
            self.cmb_a.addItem(f"{b.name_id} ({b.name_en})", b.body_id)
            self.cmb_b.addItem(f"{b.name_id} ({b.name_en})", b.body_id)
        self.cmb_a.setCurrentIndex(1)  # Sun
        self.cmb_b.setCurrentIndex(2)  # Moon
        fp.addRow("Objek A:", self.cmb_a)
        fp.addRow("Objek B:", self.cmb_b)

        btn_meas = QPushButton("Hitung Separasi Sudut (θ)")
        btn_meas.setObjectName("PrimaryBtn")
        btn_meas.clicked.connect(self._measure_pair)
        fp.addRow(btn_meas)
        layout.addWidget(grp_pair)

        # 3. Active Measurement Result
        grp_res = QGroupBox("Hasil Pengukuran Aktif")
        vr = QVBoxLayout(grp_res)
        self.lbl_sep = QLabel("Belum ada pengukuran aktif.")
        self.lbl_sep.setObjectName("MonoValue")
        self.lbl_sep.setWordWrap(True)
        self.lbl_sep.setMinimumHeight(76)
        vr.addWidget(self.lbl_sep)

        self.lbl_formula = QLabel()
        self.lbl_formula.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        vr.addWidget(self.lbl_formula)

        row_m = QHBoxLayout()
        btn_save = QPushButton("Simpan ke Riwayat")
        btn_save.clicked.connect(self.state.save_active_measurement)
        btn_clr = QPushButton("Bersihkan")
        btn_clr.clicked.connect(self.state.clear_active_measurement)
        row_m.addWidget(btn_save)
        row_m.addWidget(btn_clr)
        vr.addLayout(row_m)
        layout.addWidget(grp_res)

        # 4. Plane Dihedral Angles
        grp_dih = QGroupBox("Sudut Dihedral Antar-Bidang Acuan")
        vd = QVBoxLayout(grp_dih)
        self.lbl_dih = QLabel("—")
        self.lbl_dih.setObjectName("MonoValue")
        self.lbl_dih.setWordWrap(True)
        vd.addWidget(self.lbl_dih)
        layout.addWidget(grp_dih)

        # 5. Saved Measurements History
        grp_hist = QGroupBox("Riwayat Pengukuran Sesi")
        vh = QVBoxLayout(grp_hist)
        self.lst_hist = QListWidget()
        self.lst_hist.setMaximumHeight(130)
        vh.addWidget(self.lst_hist)
        layout.addWidget(grp_hist)

        layout.addStretch(1)
        self.setWidget(container)

        state.measurement_updated.connect(self.refresh)
        state.calculation_updated.connect(self.refresh)
        state.theme_updated.connect(lambda _t: self.refresh())
        self.refresh()

    def _toggle_pick(self, active: bool) -> None:
        self.state.measurement_picking_active = active
        if not active:
            self.state.pending_point_a = None
        self.refresh()

    def _measure_pair(self) -> None:
        self.state.measure_objects(
            str(self.cmb_a.currentData()),
            str(self.cmb_b.currentData()),
        )

    def refresh(self) -> None:
        self.btn_pick.blockSignals(True)
        self.btn_pick.setChecked(self.state.measurement_picking_active)
        self.btn_pick.blockSignals(False)

        if self.state.measurement_picking_active:
            if self.state.pending_point_a is None:
                self.lbl_pick_hint.setText("Mode aktif: Klik Titik A pada bola 3D...")
            else:
                self.lbl_pick_hint.setText(f"Titik A dipilih ({self.state.pending_point_a.label}). Klik Titik B pada bola 3D...")
        else:
            self.lbl_pick_hint.setText("Klik tombol di atas lalu klik dua titik pada salah satu viewport bola 3D.")

        m = self.state.active_measurement
        if m is None:
            self.lbl_sep.setText("Belum ada pengukuran aktif.")
            self.lbl_formula.clear()
        else:
            chord = 2.0 * abs(m.cross_norm) / (2.0 * max(1e-9, abs(m.dot_product) + 1.0)) if m.separation_rad < 3.14 else 2.0
            self.lbl_sep.setText(
                f"{m.point_a.label}  ↔  {m.point_b.label}\n"
                f"θ = {m.separation_deg:.6f}° ({format_dms(m.separation_deg, 2)})\n"
                f"Busur satuan s = {m.separation_rad:.6f} rad | u·v = {m.dot_product:.6f}\n"
                f"Δh = {m.delta_alt_deg:+.3f}° | ΔA = {m.delta_az_deg:+.3f}° | Δδ = {m.delta_dec_deg:+.3f}°"
            )
            is_dark = self.state.theme == "dark"
            pm = render_mathtext_pixmap(
                m.formula_mathtext,
                font_size=10,
                dpi=130,
                text_color="#F43F5E" if is_dark else "#BE123C",
                bg_color="#111927" if is_dark else "#FFFFFF",
            )
            if not pm.isNull():
                self.lbl_formula.setPixmap(pm)

        if self.state.result.valid:
            d = compute_plane_angles(self.state.result.m_eq_to_hor, self.state.result.m_ecl_to_hor)
            self.lbl_dih.setText(
                f"Horizon ↔ Ekuator   : {d.horizon_vs_equator_deg:.4f}° (90° − |φ|)\n"
                f"Ekuator ↔ Ekliptika : {d.equator_vs_ecliptic_deg:.4f}° (ε)\n"
                f"Horizon ↔ Ekliptika : {d.horizon_vs_ecliptic_deg:.4f}°"
            )

        self.lst_hist.clear()
        for rec in self.state.saved_measurements:
            self.lst_hist.addItem(
                f"{rec.point_a.label} ↔ {rec.point_b.label} : {rec.separation_deg:.4f}°"
            )
