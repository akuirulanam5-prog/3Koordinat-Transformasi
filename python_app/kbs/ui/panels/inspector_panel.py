"""Coordinate & Ephemeris Inspector Panel — Synchronized 3-Frame Readout + Triangle Z-P-X."""

from __future__ import annotations

import csv
from typing import Optional

from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from kbs.core.angles import format_dms, format_hms
from kbs.core.spherical_geometry import compute_plane_angles, solve_astronomical_triangle
from kbs.state import AppState
from kbs.ui.panels.collapsible import CollapsibleSection


class InspectorPanel(QScrollArea):
    """Displays synchronized Horizon, Equatorial, Ecliptic coordinates, Z-P-X triangle, and round-trip QA."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self.setWidgetResizable(True)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 12)
        layout.setSpacing(8)

        # Format toggle bar
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Format Sudut:"))
        self.btn_dms = QPushButton("DMS / HMS")
        self.btn_dms.setCheckable(True)
        self.btn_dms.setChecked(True)
        self.btn_deg = QPushButton("Desimal (°)")
        self.btn_deg.setCheckable(True)
        self.btn_dms.clicked.connect(lambda: self.state.set_angle_format("dms"))
        self.btn_deg.clicked.connect(lambda: self.state.set_angle_format("deg"))
        bar.addWidget(self.btn_dms)
        bar.addWidget(self.btn_deg)
        bar.addStretch(1)
        layout.addLayout(bar)

        # Horizon card (Collapsible)
        sec_hor = CollapsibleSection("Sistem Koordinat Horizon (SKH)", expanded=True)
        g_h = QGridLayout()
        sec_hor.body_layout.addLayout(g_h)
        self.lbl_alt = self._mono_row(g_h, 0, "Altitude (h):")
        self.lbl_az = self._mono_row(g_h, 1, "Azimuth (A, dari Utara):")
        self.lbl_az_s = self._mono_row(g_h, 2, "Azimuth (A_S, dari Selatan):")
        self.lbl_refr = self._mono_row(g_h, 3, "Refraksi Atmosfer:")
        layout.addWidget(sec_hor)

        # Equatorial card (Collapsible)
        sec_eq = CollapsibleSection("Sistem Koordinat Ekuatorial (SKE)", expanded=True)
        g_e = QGridLayout()
        sec_eq.body_layout.addLayout(g_e)
        self.lbl_ra = self._mono_row(g_e, 0, "Asensio Rekta (α):")
        self.lbl_dec = self._mono_row(g_e, 1, "Deklinasi (δ):")
        self.lbl_ha = self._mono_row(g_e, 2, "Sudut Jam (H):")
        self.lbl_lst = self._mono_row(g_e, 3, "LST / LAST:")
        layout.addWidget(sec_eq)

        # Ecliptic card (Collapsible)
        sec_ecl = CollapsibleSection("Sistem Koordinat Ekliptika (SKEk)", expanded=True)
        g_ec = QGridLayout()
        sec_ecl.body_layout.addLayout(g_ec)
        self.lbl_lon = self._mono_row(g_ec, 0, "Bujur Ekliptika (λ):")
        self.lbl_lat = self._mono_row(g_ec, 1, "Lintang Ekliptika (β):")
        self.lbl_eps = self._mono_row(g_ec, 2, "Obliquitas (ε):")
        layout.addWidget(sec_ecl)

        # Astronomical Triangle & Dihedral Angles (Collapsible, default collapsed)
        sec_tri = CollapsibleSection("Segitiga Astronomis (Z–P–X) & Sudut Bidang", expanded=False)
        g_t = QGridLayout()
        sec_tri.body_layout.addLayout(g_t)
        self.lbl_zdist = self._mono_row(g_t, 0, "Jarak Zenit (z = 90°−h):")
        self.lbl_pdist = self._mono_row(g_t, 1, "Jarak Kutub (p = 90°−δ):")
        self.lbl_colat = self._mono_row(g_t, 2, "Kolintang (90°−φ):")
        self.lbl_para = self._mono_row(g_t, 3, "Sudut Paralaktik (q):")
        self.lbl_dih = self._mono_row(g_t, 4, "Sudut Hor–Eq / Eq–Ekl:")
        layout.addWidget(sec_tri)

        # Selected Object Ephemeris Metadata (Collapsible)
        sec_body = CollapsibleSection("Metadata Ephemeris Objek Terpilih", expanded=True)
        g_b = QGridLayout()
        sec_body.body_layout.addLayout(g_b)
        self.lbl_body_name = self._mono_row(g_b, 0, "Objek:")
        self.lbl_body_dist = self._mono_row(g_b, 1, "Jarak:")
        self.lbl_body_extra = self._mono_row(g_b, 2, "Fase / Elongasi:")
        self.lbl_body_src = self._mono_row(g_b, 3, "Sumber Ephemeris:")
        layout.addWidget(sec_body)

        # Synchronized Multi-Object 3-Frame Table + CSV Export (Section 11.3)
        sec_tbl = CollapsibleSection("Tabel Koordinat Semua Benda Langit (3 Kerangka)", expanded=True)
        btn_csv = QPushButton("Export Tabel ke CSV...")
        btn_csv.setObjectName("ViewportMiniBtn")
        btn_csv.clicked.connect(self._export_bodies_csv)
        sec_tbl.body_layout.addWidget(btn_csv)
        self.tbl_bodies = QTableWidget(0, 8)
        self.tbl_bodies.setHorizontalHeaderLabels(
            ["Objek", "Alt (h)", "Az (A)", "RA (α)", "Dec (δ)", "HA (H)", "Ecl λ", "Ecl β"]
        )
        self.tbl_bodies.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tbl_bodies.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl_bodies.setMinimumHeight(210)
        self.tbl_bodies.verticalHeader().setVisible(False)
        self.tbl_bodies.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tbl_bodies.cellClicked.connect(self._on_body_row_clicked)
        sec_tbl.body_layout.addWidget(self.tbl_bodies)
        layout.addWidget(sec_tbl)

        # Round-trip & Time validation (Collapsible, default collapsed)
        sec_qa = CollapsibleSection("Validasi Numerik & Waktu Astronomi", expanded=False)
        g_q = QGridLayout()
        sec_qa.body_layout.addLayout(g_q)
        self.lbl_jd = self._mono_row(g_q, 0, "Julian Date (JD):")
        self.lbl_gmst = self._mono_row(g_q, 1, "GMST / GAST:")
        self.lbl_rt = self._mono_row(g_q, 2, "Error Round-Trip:")
        self.lbl_orth = self._mono_row(g_q, 3, "Ortogonalitas Matriks:")
        self.lbl_warn = QLabel("")
        self.lbl_warn.setWordWrap(True)
        self.lbl_warn.setObjectName("MutedText")
        g_q.addWidget(self.lbl_warn, 4, 0, 1, 2)
        layout.addWidget(sec_qa)

        layout.addStretch(1)
        self.setWidget(container)

        state.calculation_updated.connect(self.refresh)
        state.fast_positions_updated.connect(self.refresh_selected_body_fast)
        state.objects_updated.connect(self.refresh)
        self.refresh()

    def refresh_selected_body_fast(self) -> None:
        """Update selected object Horizon/Equatorial/Ecliptic, JD/LST and 3-frame table during playback."""
        res = self.state.result
        if res.valid:
            self.lbl_lst.setText(self._fmt_hrs(res.time_state.active_lst_deg))
            self.lbl_jd.setText(f"{res.time_state.jd_utc:.6f}")
        if not self.state.target_enabled:
            sel = next((b for b in self.state.bodies if b.body_id == self.state.selected_object_id), None)
            if sel is not None:
                self.lbl_alt.setText(self._fmt_deg(sel.horizon.altitude_deg, True))
                self.lbl_az.setText(self._fmt_deg(sel.horizon.azimuth_deg, False))
                self.lbl_az_s.setText(self._fmt_deg(sel.horizon.azimuth_south_deg, False))
                self.lbl_ra.setText(self._fmt_hrs(sel.equatorial.ra_deg))
                self.lbl_dec.setText(self._fmt_deg(sel.equatorial.dec_deg, True))
                self.lbl_ha.setText(self._fmt_hrs(sel.equatorial.hour_angle_deg))
                self.lbl_lon.setText(self._fmt_deg(sel.ecliptic.lon_deg, False))
                self.lbl_lat.setText(self._fmt_deg(sel.ecliptic.lat_deg, True))
        self._refresh_bodies_table()

    def _refresh_bodies_table(self) -> None:
        bodies = self.state.bodies
        if self.tbl_bodies.rowCount() != len(bodies):
            self.tbl_bodies.setRowCount(len(bodies))
        for r, b in enumerate(bodies):
            vals = (
                b.name_id,
                f"{b.horizon.altitude_deg:+.2f}°",
                f"{b.horizon.azimuth_deg:.2f}°",
                f"{b.equatorial.ra_hours:.3f}h",
                f"{b.equatorial.dec_deg:+.2f}°",
                f"{b.equatorial.hour_angle_hours:.2f}h",
                f"{b.ecliptic.lon_deg:.2f}°",
                f"{b.ecliptic.lat_deg:+.2f}°",
            )
            for c, txt in enumerate(vals):
                item = self.tbl_bodies.item(r, c)
                if item is None:
                    self.tbl_bodies.setItem(r, c, QTableWidgetItem(txt))
                else:
                    item.setText(txt)

    def _on_body_row_clicked(self, row: int, _col: int) -> None:
        if 0 <= row < len(self.state.bodies):
            self.state.select_object(self.state.bodies[row].body_id)

    def _export_bodies_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Tabel Koordinat (CSV)", "QELHORA_Coordinates.csv", "CSV (*.csv)")
        if not path:
            return
        res = self.state.result
        t = self.state.time
        o = self.state.observer
        with open(path, "w", newline="", encoding="utf-8") as fp:
            w = csv.writer(fp)
            w.writerow(["# QELHORA Synchronized 3-Frame Ephemeris Table"])
            w.writerow(["# LocalTime", f"{t.year:04d}-{t.month:02d}-{t.day:02d} {t.hour:02d}:{t.minute:02d}:{t.second:05.2f} UTC{o.timezone_offset_hours:+g}"])
            w.writerow(["# UTC", res.time_state.utc_iso if res.valid else "", "JD_UTC", f"{res.time_state.jd_utc:.8f}" if res.valid else "", "LST_deg", f"{res.time_state.active_lst_deg:.6f}" if res.valid else ""])
            w.writerow(["# Observer", o.name, "Lat_deg", o.latitude_deg, "Lon_deg", o.longitude_deg, "Elev_m", o.elevation_m])
            w.writerow(["Body", "Alt_deg", "Az_deg", "RA_hours", "Dec_deg", "HA_hours", "EclLon_deg", "EclLat_deg", "Dist_AU", "EphemerisSource"])
            for b in self.state.bodies:
                w.writerow([
                    b.body_id, f"{b.horizon.altitude_deg:.6f}", f"{b.horizon.azimuth_deg:.6f}",
                    f"{b.equatorial.ra_hours:.6f}", f"{b.equatorial.dec_deg:.6f}", f"{b.equatorial.hour_angle_hours:.6f}",
                    f"{b.ecliptic.lon_deg:.6f}", f"{b.ecliptic.lat_deg:.6f}", f"{b.distance_au:.6f}", b.ephemeris_source,
                ])
        self.state.status_updated.emit(f"Tabel koordinat diekspor: {path}")

    @staticmethod
    def _mono_row(grid: QGridLayout, row: int, label: str) -> QLabel:
        l_key = QLabel(label)
        l_key.setObjectName("MutedText")
        l_val = QLabel("—")
        l_val.setObjectName("MonoValue")
        l_val.setTextInteractionFlags(l_val.textInteractionFlags() | l_val.textInteractionFlags())
        grid.addWidget(l_key, row, 0)
        grid.addWidget(l_val, row, 1)
        return l_val

    def _fmt_deg(self, deg: float, signed: bool = True) -> str:
        if self.state.angle_format == "dms":
            return format_dms(deg, sec_decimals=2)
        return f"{deg:+.6f}°" if signed else f"{deg:.6f}°"

    def _fmt_hrs(self, deg_val: float) -> str:
        if self.state.angle_format == "dms":
            return format_hms(deg_val, sec_decimals=2)
        return f"{deg_val / 15.0:.6f} h"

    def refresh(self) -> None:
        self.btn_dms.setChecked(self.state.angle_format == "dms")
        self.btn_deg.setChecked(self.state.angle_format == "deg")

        res = self.state.result
        if not res.valid:
            self.lbl_warn.setText("Error input: " + "; ".join(res.errors))
            return

        self.lbl_alt.setText(self._fmt_deg(res.horizon.altitude_deg, True))
        self.lbl_az.setText(self._fmt_deg(res.horizon.azimuth_deg, False))
        self.lbl_az_s.setText(self._fmt_deg(res.horizon.azimuth_south_deg, False))
        self.lbl_refr.setText(f"{res.horizon.refraction_arcmin:+.3f}'")

        self.lbl_ra.setText(self._fmt_hrs(res.equatorial.ra_deg))
        self.lbl_dec.setText(self._fmt_deg(res.equatorial.dec_deg, True))
        self.lbl_ha.setText(self._fmt_hrs(res.equatorial.hour_angle_deg))
        self.lbl_lst.setText(self._fmt_hrs(res.time_state.active_lst_deg))

        self.lbl_lon.setText(self._fmt_deg(res.ecliptic.lon_deg, False))
        self.lbl_lat.setText(self._fmt_deg(res.ecliptic.lat_deg, True))
        self.lbl_eps.setText(f"{res.ecliptic.obliquity_deg:.6f}°")

        tri = solve_astronomical_triangle(res.observer.latitude_deg, res.horizon, res.equatorial)
        dih = compute_plane_angles(res.m_eq_to_hor, res.m_ecl_to_hor)
        self.lbl_zdist.setText(f"{tri.zenith_distance_deg:.4f}°")
        self.lbl_pdist.setText(f"{tri.polar_distance_deg:.4f}° ({tri.elevated_pole})")
        self.lbl_colat.setText(f"{tri.co_latitude_deg:.4f}°")
        self.lbl_para.setText(f"{tri.parallactic_angle_deg:+.4f}°")
        self.lbl_dih.setText(
            f"{dih.horizon_vs_equator_deg:.2f}° / {dih.equator_vs_ecliptic_deg:.2f}°"
        )

        # Selected object ephemeris info
        sel = next((b for b in self.state.bodies if b.body_id == self.state.selected_object_id), None)
        if sel is not None:
            self.lbl_body_name.setText(f"{sel.name_id} ({sel.name_en})")
            self.lbl_body_dist.setText(f"{sel.distance_au:.5f} AU ({sel.distance_km:,.0f} km)")
            if sel.moon_phase is not None:
                mp = sel.moon_phase
                self.lbl_body_extra.setText(f"{mp.phase_name_id} — {mp.illuminated_fraction*100:.1f}%")
            elif sel.elongation_deg is not None:
                self.lbl_body_extra.setText(f"Elongasi: {sel.elongation_deg:.2f}°")
            else:
                self.lbl_body_extra.setText("Sumber Cahaya Utama")
            self.lbl_body_src.setText(sel.ephemeris_source)
        else:
            self.lbl_body_name.setText("Objek Target X (Manual)")
            self.lbl_body_dist.setText("Bola Satuan (R = 1)")
            self.lbl_body_extra.setText("—")
            self.lbl_body_src.setText(f"Mode {res.model_mode.upper()}")

        self.lbl_jd.setText(f"{res.time_state.jd_utc:.6f}")
        self.lbl_gmst.setText(f"{format_hms(res.time_state.gmst_deg)} / {format_hms(res.time_state.gast_deg)}")
        rt_ok = "LULUS" if res.round_trip_error_arcsec < 1e-4 else "PERIKSA"
        self.lbl_rt.setText(f"{res.round_trip_error_arcsec:.3e}\" ({rt_ok})")
        self.lbl_orth.setText(f"{res.matrix_orthogonality_error:.2e} (det = +1.0)")

        notes = list(res.warnings) + list(res.undefined_angles)
        self.lbl_warn.setText(" • ".join(notes) if notes else "Tidak ada peringatan singularitas.")
        self._refresh_bodies_table()
