"""Interactive Daily Motion Panel (Side-by-Side Layout):
- Left Half (~56%): PyQtGraph Altitude/Azimuth Chart with generous top headroom & draggable vertical cursor (no bottom slider!)
- Right Half (~44%): Clean 2-column grid of clickable astronomical event buttons (Astro/Nautical/Civil Dawn & Dusk, Sunrise, Golden Hour, Culmination, Sunset, Moonrise/Moonset).
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from kbs.core.ephemeris import CELESTIAL_BODY_CATALOG
from kbs.core.time_engine import LIVE
from kbs.state import AppState

EVENT_STYLES: Dict[str, Tuple[str, str]] = {
    "astro_dawn": ("Astro Dawn", "#6366F1"),
    "nautical_dawn": ("Naut. Dawn", "#3B82F6"),
    "civil_dawn": ("Civil Dawn", "#F59E0B"),
    "sunrise": ("Sunrise", "#F97316"),
    "golden_morning": ("Golden Pagi", "#FBBF24"),
    "upper_culmination": ("Kulminasi", "#FDE047"),
    "golden_evening": ("Golden Sore", "#FBBF24"),
    "sunset": ("Sunset", "#FB7185"),
    "civil_dusk": ("Civil Dusk", "#F59E0B"),
    "nautical_dusk": ("Naut. Dusk", "#3B82F6"),
    "astro_dusk": ("Astro Dusk", "#6366F1"),
    "lower_culmination": ("Midnight", "#94A3B8"),
    "rise": ("Moonrise", "#CBD5E1"),
    "set": ("Moonset", "#94A3B8"),
}


class DailyMotionChartPanel(QFrame):
    """Side-by-side interactive PyQtGraph chart (left) + organized clickable events grid (right)."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating_cursor = False
        self.setObjectName("CardBox")

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 5, 6, 5)
        root.setSpacing(5)

        # --- Top Control Bar ---
        top = QHBoxLayout()
        top.setSpacing(4)

        self.btn_prev_day = QPushButton("◀ Hari")
        self.btn_prev_day.setObjectName("ViewportMiniBtn")
        self.btn_prev_day.clicked.connect(lambda: self.state.step_days(-1))
        top.addWidget(self.btn_prev_day)

        self.lbl_date_time = QLabel("2026-12-09  12:00:00")
        self.lbl_date_time.setObjectName("MonoValue")
        self.lbl_date_time.setMinimumWidth(142)
        top.addWidget(self.lbl_date_time)

        self.btn_next_day = QPushButton("Hari ▶")
        self.btn_next_day.setObjectName("ViewportMiniBtn")
        self.btn_next_day.clicked.connect(lambda: self.state.step_days(1))
        top.addWidget(self.btn_next_day)

        self.btn_step_back = QPushButton("−Step")
        self.btn_step_back.setObjectName("ViewportMiniBtn")
        self.btn_step_back.clicked.connect(lambda: self._step_time(-1))
        top.addWidget(self.btn_step_back)

        self.btn_play = QPushButton("▶ Play")
        self.btn_play.setObjectName("PrimaryBtn")
        self.btn_play.setCheckable(True)
        self.btn_play.toggled.connect(self._toggle_play)
        top.addWidget(self.btn_play)

        self.btn_stop = QPushButton("■ Stop")
        self.btn_stop.setObjectName("ViewportMiniBtn")
        self.btn_stop.clicked.connect(self._stop_play)
        top.addWidget(self.btn_stop)

        self.btn_step_fwd = QPushButton("+Step")
        self.btn_step_fwd.setObjectName("ViewportMiniBtn")
        self.btn_step_fwd.clicked.connect(lambda: self._step_time(1))
        top.addWidget(self.btn_step_fwd)

        self.cmb_step = QComboBox()
        self.cmb_step.setObjectName("ViewportMiniCombo")
        for lbl, mins in (
            ("1 dtk", 1.0 / 60.0),
            ("10 dtk", 10.0 / 60.0),
            ("1m", 1.0),
            ("5m", 5.0),
            ("10m", 10.0),
            ("30m", 30.0),
            ("1j", 60.0),
            ("1 hari", 1440.0),
        ):
            self.cmb_step.addItem(lbl, mins)
        self.cmb_step.setCurrentIndex(4)  # 10m default
        self.cmb_step.setToolTip("Langkah tombol -Step / +Step (mulai 1 detik hingga 1 jam)")
        top.addWidget(self.cmb_step)

        self.cmb_speed = QComboBox()
        self.cmb_speed.setObjectName("ViewportMiniCombo")
        for lbl, mult in (
            ("Real-Time (Live)", "realtime_live"),
            ("1× (Real-Time)", 1.0),
            ("10×", 10.0),
            ("60×", 60.0),
            ("600×", 600.0),
            ("3600×", 3600.0),
            ("10000×", 10000.0),
        ):
            self.cmb_speed.addItem(lbl, mult)
        self.cmb_speed.setCurrentIndex(0)  # Real-Time (Live) ready at top!
        self.cmb_speed.setToolTip(
            "Real-Time (Live): sinkron langsung dengan jam sekarang.\n"
            "1× (Real-Time): berjalan 1 detik per detik dari waktu terpilih.\n"
            "10×..3600×: percepatan simulasi gerak harian."
        )
        self.cmb_speed.currentIndexChanged.connect(self._on_speed_changed)
        top.addWidget(self.cmb_speed)

        top.addStretch(1)

        self.cmb_chart_mode = QComboBox()
        self.cmb_chart_mode.setObjectName("ViewportMiniCombo")
        self.cmb_chart_mode.addItem("Altitude (°)", "altitude")
        self.cmb_chart_mode.addItem("Azimuth (°)", "azimuth")
        self.cmb_chart_mode.addItem("Hour Angle (°)", "hour_angle")
        self.cmb_chart_mode.addItem("Airmass (X)", "airmass")
        self.cmb_chart_mode.addItem("RA α (jam)", "ra")
        self.cmb_chart_mode.addItem("Dec δ (°)", "dec")
        self.cmb_chart_mode.addItem("Ecl Lon λ (°)", "ecl_lon")
        self.cmb_chart_mode.addItem("Ecl Lat β (°)", "ecl_lat")
        self.cmb_chart_mode.currentIndexChanged.connect(self.refresh_chart)
        top.addWidget(self.cmb_chart_mode)

        self.cmb_focus_body = QComboBox()
        self.cmb_focus_body.setObjectName("ViewportMiniCombo")
        self.cmb_focus_body.addItem("Semua Aktif", "active")
        for b in CELESTIAL_BODY_CATALOG:
            self.cmb_focus_body.addItem(b.name_id, b.body_id)
        self.cmb_focus_body.currentIndexChanged.connect(self.refresh_chart)
        top.addWidget(self.cmb_focus_body)

        self.chk_tracks_3d = QCheckBox("Orbit 3D")
        self.chk_tracks_3d.setChecked(self.state.show_daily_tracks)
        self.chk_tracks_3d.toggled.connect(self.state.set_show_daily_tracks)
        top.addWidget(self.chk_tracks_3d)

        self.cmb_hour_lbl = QComboBox()
        self.cmb_hour_lbl.setObjectName("ViewportMiniCombo")
        self.cmb_hour_lbl.addItem("Jam: 0–23", "all")
        self.cmb_hour_lbl.addItem("Jam: Tiap 2j", "2h")
        self.cmb_hour_lbl.addItem("Jam: Tiap 3j", "3h")
        self.cmb_hour_lbl.addItem("Jam: Off", "none")
        self.cmb_hour_lbl.currentIndexChanged.connect(
            lambda: self.state.set_hour_label_mode(self.cmb_hour_lbl.currentData())
        )
        top.addWidget(self.cmb_hour_lbl)

        self.cmb_track_vis = QComboBox()
        self.cmb_track_vis.setObjectName("ViewportMiniCombo")
        self.cmb_track_vis.addItem("Penuh", "complete")
        self.cmb_track_vis.addItem("Atas Hor", "above")
        self.cmb_track_vis.addItem("Bawah Hor", "below")
        self.cmb_track_vis.currentIndexChanged.connect(
            lambda: self.state.set_track_display_mode(self.cmb_track_vis.currentData())
        )
        top.addWidget(self.cmb_track_vis)

        root.addLayout(top)

        # --- Main Side-by-Side Body: LEFT = PyQtGraph Chart | RIGHT = Clickable Astronomical Events Grid ---
        body_row = QHBoxLayout()
        body_row.setSpacing(8)

        pg.setConfigOptions(antialias=True)
        self.plot = pg.PlotWidget()
        self.plot.setMinimumHeight(155)
        self.plot.showGrid(x=True, y=True, alpha=0.18)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setMenuEnabled(False)
        self.plot.getAxis("bottom").setTicks([[(h, f"{h:02d}:00") for h in range(0, 25, 3)]])

        self.cursor_line = pg.InfiniteLine(
            pos=12.0,
            angle=90,
            movable=True,
            bounds=(0.0, 23.999),
            pen=pg.mkPen("#F8FAFC", width=2.2),
            hoverPen=pg.mkPen("#38BDF8", width=2.8),
        )
        self.cursor_line.sigPositionChanged.connect(self._on_cursor_scrubbed)
        self.cursor_line.sigPositionChangeFinished.connect(self._on_cursor_finished)
        self.plot.addItem(self.cursor_line)
        body_row.addWidget(self.plot, 56)

        # Right side: Clean Scrollable Grid of Clickable Events (Dawn, Sunrise, Golden Hour, Culmination, Sunset, Dusk, Moon)
        right_frame = QFrame()
        right_frame.setStyleSheet("QFrame { background-color: #0E1626; border: 1px solid #1F2D42; border-radius: 5px; }")
        rf_vl = QVBoxLayout(right_frame)
        rf_vl.setContentsMargins(6, 5, 6, 5)
        rf_vl.setSpacing(4)

        lbl_ev_hdr = QLabel("<b>Peristiwa Astronomis Hari Ini (Klik untuk Lompat)</b>")
        lbl_ev_hdr.setStyleSheet("color: #93C5FD; font-size: 8.5pt; border: none;")
        rf_vl.addWidget(lbl_ev_hdr)

        ev_scroll = QScrollArea()
        ev_scroll.setWidgetResizable(True)
        ev_scroll.setFrameShape(QFrame.NoFrame)
        ev_scroll.setStyleSheet("background: transparent; border: none;")
        self.ev_container = QWidget()
        self.ev_grid = QGridLayout(self.ev_container)
        self.ev_grid.setContentsMargins(0, 0, 2, 0)
        self.ev_grid.setSpacing(4)
        ev_scroll.setWidget(self.ev_container)
        rf_vl.addWidget(ev_scroll, 1)

        body_row.addWidget(right_frame, 44)
        root.addLayout(body_row, 1)

        # Playback is driven by the ONE master clock (state.clock): UTC-aware, continuous, date-preserving.
        self._last_full_refresh_mono: float = 0.0
        self._play_timer = QTimer(self)
        self._play_timer.setInterval(33)
        self._play_timer.timeout.connect(self._play_tick)

        state.daily_motion_updated.connect(self.refresh_chart)
        state.calculation_updated.connect(self.sync_cursor_from_state)
        state.fast_positions_updated.connect(self.sync_cursor_from_state)
        state.theme_updated.connect(lambda _t: self.refresh_chart())
        self.refresh_chart()

    def toggle_play_shortcut(self) -> None:
        self.btn_play.setChecked(not self.btn_play.isChecked())

    def _speed_value(self):
        mode = self.cmb_speed.currentData()
        return LIVE if mode == "realtime_live" else float(mode or 600.0)

    def _on_speed_changed(self) -> None:
        # Clock re-anchors on speed change so simulated time stays continuous.
        self.state.clock.set_speed(self._speed_value())
        if self._play_timer.isActive():
            self._configure_timer_for_speed()

    def _configure_timer_for_speed(self) -> None:
        sp = self._speed_value()
        if sp == LIVE:
            self._play_timer.setInterval(250)
        elif float(sp) <= 1.0:
            self._play_timer.setInterval(100)
        else:
            self._play_timer.setInterval(33)  # ~30 FPS

    def _push_clock_to_state(self) -> None:
        """Apply the master-clock instant to AppState (shared by all viewports, graphs, tables).

        Same-day ticks use the fast <2 ms in-place VTK update (bodies, labels, Equatorial/Ecliptic
        observer meridian/horizon/LST/HA overlays). Midnight rollover triggers a full date recompute.
        """
        local_naive = self.state.clock.local.replace(tzinfo=None)
        self.state.apply_local_datetime(local_naive)

    def _toggle_play(self, running: bool) -> None:
        self.btn_play.setText("⏸ Pause" if running else "▶ Play")
        clock = self.state.clock
        if running:
            t = self.state.time
            sec = int(t.second)
            clock.set_local(
                datetime(t.year, t.month, t.day, t.hour, t.minute, sec, int(round((t.second - sec) * 1e6))),
                self.state.observer.timezone_offset_hours,
                as_selected_date=False,
            )
            clock.set_speed(self._speed_value())
            clock.play()
            self._configure_timer_for_speed()
            self._play_timer.start()
        else:
            self._play_timer.stop()
            clock.pause()  # keeps the CURRENT instant (never rewinds to start of day)
            self._push_clock_to_state()
            self.state.refresh_result_only()

    def _stop_play(self) -> None:
        self._play_timer.stop()
        self.state.clock.stop()
        if self.btn_play.isChecked():
            self.btn_play.setChecked(False)

    def _play_tick(self) -> None:
        self.state.clock.tick()
        self._push_clock_to_state()

    def _step_time(self, sign: int) -> None:
        mins = float(self.cmb_step.currentData() or 10)
        self.state.step_time_minutes(sign * mins)

    def _on_cursor_scrubbed(self) -> None:
        if self._updating_cursor:
            return
        self.state.scrub_local_hour(float(self.cursor_line.value()))

    def _on_cursor_finished(self) -> None:
        if self._updating_cursor:
            return
        self.state.set_local_hour(float(self.cursor_line.value()))

    def jump_to_event(self, label: str, local_hour: float) -> None:
        self.state.set_local_hour(local_hour)
        self.state.status_updated.emit(f"Lompat ke peristiwa: {label}")

    def _on_scatter_clicked(self, _plot, points) -> None:
        if not points:
            return
        data = points[0].data()
        if isinstance(data, tuple) and len(data) == 2:
            self.jump_to_event(str(data[0]), float(data[1]))

    def sync_cursor_from_state(self) -> None:
        t = self.state.time
        h = t.hour + t.minute / 60.0 + t.second / 3600.0
        self._updating_cursor = True
        try:
            self.cursor_line.setValue(h)
            self.lbl_date_time.setText(
                f"{t.year:04d}-{t.month:02d}-{t.day:02d}  {t.hour:02d}:{t.minute:02d}:{int(t.second):02d}"
            )
        finally:
            self._updating_cursor = False

    def _rebuild_event_grid(self, events_list: List[Tuple[str, str, float, str]]) -> None:
        while self.ev_grid.count():
            item = self.ev_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        cols = 3
        for idx, (short_name, time_hm, hr, col) in enumerate(events_list):
            btn = QPushButton(f"{short_name}\n{time_hm}")
            btn.setToolTip(f"Klik untuk melompat tepat ke {short_name} ({time_hm})")
            btn.setStyleSheet(
                f"QPushButton {{ border: 1px solid {col}; color: #F1F5F9; padding: 3px 5px; "
                f"font-size: 7.8pt; background-color: #131D2E; border-radius: 4px; }}"
                f"QPushButton:hover {{ background-color: {col}; color: #0B111C; font-weight: 700; }}"
            )
            btn.clicked.connect(lambda _c=False, lb=f"{short_name} ({time_hm})", h_val=hr: self.jump_to_event(lb, h_val))
            self.ev_grid.addWidget(btn, idx // cols, idx % cols)

    def refresh_chart(self) -> None:
        is_dark = self.state.theme == "dark"
        self.plot.setBackground("#0D1522" if is_dark else "#FFFFFF")
        self.plot.clear()
        self.plot.addItem(self.cursor_line)

        ds = self.state.daily_motion
        if ds is None or not ds.tracks:
            return

        mode = str(self.cmb_chart_mode.currentData() or "altitude")
        focus = str(self.cmb_focus_body.currentData() or "active")

        if mode == "altitude":
            # Generous top padding (+108°) so peak & Culmination label NEVER get clipped at top!
            self.plot.setYRange(-92, 108, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Alt (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            bands = (
                (6.0, 90.0, (37, 99, 235, 22)),
                (0.0, 6.0, (251, 191, 36, 28)),
                (-6.0, 0.0, (245, 158, 11, 34)),
                (-12.0, -6.0, (59, 130, 246, 28)),
                (-18.0, -12.0, (30, 58, 138, 36)),
                (-90.0, -18.0, (15, 23, 42, 48)),
            )
            for lo, hi, rgba in bands:
                reg = pg.LinearRegionItem([lo, hi], orientation="horizontal", movable=False, brush=pg.mkBrush(*rgba), pen=pg.mkPen(None))
                reg.setZValue(-10)
                self.plot.addItem(reg)
            for yv, col, style in (
                (0.0, "#60A5FA", Qt.SolidLine),
                (-6.0, "#F59E0B", Qt.DashLine),
                (-12.0, "#3B82F6", Qt.DotLine),
                (-18.0, "#6366F1", Qt.DotLine),
            ):
                self.plot.addItem(pg.InfiniteLine(pos=yv, angle=0, movable=False, pen=pg.mkPen(col, width=1.0, style=style)))
        elif mode == "azimuth":
            self.plot.setYRange(-10, 375, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Az (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks([[(0, "0° U"), (90, "90° T"), (180, "180° S"), (270, "270° B"), (360, "360° U")]])
            for yv in (90.0, 180.0, 270.0):
                self.plot.addItem(pg.InfiniteLine(pos=yv, angle=0, movable=False, pen=pg.mkPen("#475569", width=0.9, style=Qt.DashLine)))
        elif mode == "hour_angle":
            self.plot.setYRange(-190, 190, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "HA (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks(None)
            self.plot.addItem(pg.InfiniteLine(pos=0.0, angle=0, movable=False, pen=pg.mkPen("#FACC15", width=1.0, style=Qt.DashLine)))
        elif mode == "airmass":
            self.plot.setYRange(0.9, 10.5, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Airmass X")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks(None)
            self.plot.addItem(pg.InfiniteLine(pos=1.0, angle=0, movable=False, pen=pg.mkPen("#38BDF8", width=0.9, style=Qt.DashLine)))
        elif mode == "ra":
            self.plot.setYRange(-0.5, 24.5, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "RA α (jam)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks(None)
        elif mode == "dec":
            self.plot.setYRange(-92, 92, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Dec δ (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks(None)
            self.plot.addItem(pg.InfiniteLine(pos=0.0, angle=0, movable=False, pen=pg.mkPen("#2DD4BF", width=0.9, style=Qt.DashLine)))
        elif mode == "ecl_lon":
            self.plot.setYRange(-10, 370, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Ecl λ (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks(None)
        else:
            self.plot.setYRange(-92, 92, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Ecl β (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks(None)
            self.plot.addItem(pg.InfiniteLine(pos=0.0, angle=0, movable=False, pen=pg.mkPen("#F59E0B", width=0.9, style=Qt.DashLine)))

        if focus != "active" and focus in ds.tracks:
            body_ids = [focus]
        else:
            body_ids = [bid for bid, on in self.state.daily_track_bodies.items() if on and bid in ds.tracks] or ["Sun"]

        clickable_spots = []
        chip_entries: List[Tuple[str, str, float, str]] = []

        for bid in body_ids:
            tr = ds.tracks[bid]
            pen = pg.mkPen(tr.color_hex, width=2.4 if bid in ("Sun", "Moon") else 1.7)
            if mode == "altitude":
                self.plot.plot(tr.local_hours, tr.altitudes_deg, pen=pen, name=tr.name_id)
                if bid == "Sun" or bid == body_ids[0]:
                    for ev in tr.events:
                        short_lbl, ev_col = EVENT_STYLES.get(ev.event_type, (ev.label.split()[0], tr.color_hex))
                        chip_entries.append((short_lbl, ev.time_str[:5], ev.local_hour, ev_col))
                        clickable_spots.append({
                            "pos": (ev.local_hour, ev.altitude_deg),
                            "size": 10 if ev.event_type in ("sunrise", "sunset", "upper_culmination") else 8,
                            "brush": pg.mkBrush(ev_col),
                            "pen": pg.mkPen("#FFFFFF", width=1.2),
                            "data": (f"{short_lbl} ({ev.time_str[:5]})", ev.local_hour),
                        })
                        if ev.event_type in ("sunrise", "sunset", "upper_culmination"):
                            txt = pg.TextItem(f"{short_lbl} {ev.time_str[:5]}", color="#F8FAFC" if is_dark else "#0F172A", anchor=(0.5, 1.2))
                            txt.setPos(ev.local_hour, ev.altitude_deg)
                            self.plot.addItem(txt)
            elif mode == "azimuth":
                az = tr.azimuths_deg.copy()
                hrs = tr.local_hours.copy()
                jumps = np.where(np.abs(np.diff(az)) > 180.0)[0]
                if len(jumps) > 0:
                    az = np.insert(az, jumps + 1, np.nan)
                    hrs = np.insert(hrs, jumps + 1, np.nan)
                self.plot.plot(hrs, az, pen=pen, name=tr.name_id)
            elif mode == "hour_angle":
                # Signed Hour Angle in [-180, +180] deg derived from sidereal rotation & RA
                ve = tr.v_equatorial
                ra_deg = (np.degrees(np.arctan2(ve[:, 1], ve[:, 0])) % 360.0)
                t0 = self.state.result.time_state if self.state.result.valid else None
                h0 = self.state.time.hour + self.state.time.minute / 60.0 + self.state.time.second / 3600.0
                lst0 = t0.active_lst_deg if t0 is not None else 0.0
                lst_arr = (lst0 + (tr.local_hours - h0) * 15.0410686) % 360.0
                ha = ((lst_arr - ra_deg + 180.0) % 360.0) - 180.0
                hrs = tr.local_hours.copy()
                jumps = np.where(np.abs(np.diff(ha)) > 180.0)[0]
                if len(jumps) > 0:
                    ha = np.insert(ha, jumps + 1, np.nan)
                    hrs = np.insert(hrs, jumps + 1, np.nan)
                self.plot.plot(hrs, ha, pen=pen, name=tr.name_id)
            elif mode == "airmass":
                # Kasten & Young (1989) airmass above horizon (h > 1 deg)
                alt = tr.altitudes_deg
                z_deg = 90.0 - alt
                with np.errstate(invalid="ignore", divide="ignore"):
                    am = 1.0 / (np.cos(np.radians(z_deg)) + 0.50572 * np.power(np.maximum(0.1, 96.07995 - z_deg), -1.6364))
                am = np.where((alt > 1.0) & (am <= 10.0), am, np.nan)
                self.plot.plot(tr.local_hours, am, pen=pen, name=tr.name_id)
            elif mode == "ra":
                ve = tr.v_equatorial
                ra_h = (np.degrees(np.arctan2(ve[:, 1], ve[:, 0])) % 360.0) / 15.0
                self.plot.plot(tr.local_hours, ra_h, pen=pen, name=tr.name_id)
            elif mode == "dec":
                ve = tr.v_equatorial
                dec_d = np.degrees(np.arcsin(np.clip(ve[:, 2], -1.0, 1.0)))
                self.plot.plot(tr.local_hours, dec_d, pen=pen, name=tr.name_id)
            elif mode == "ecl_lon":
                vc = tr.v_ecliptic
                lon_d = np.degrees(np.arctan2(vc[:, 1], vc[:, 0])) % 360.0
                self.plot.plot(tr.local_hours, lon_d, pen=pen, name=tr.name_id)
            else:
                vc = tr.v_ecliptic
                lat_d = np.degrees(np.arcsin(np.clip(vc[:, 2], -1.0, 1.0)))
                self.plot.plot(tr.local_hours, lat_d, pen=pen, name=tr.name_id)

        if "Moon" in ds.tracks and "Sun" in body_ids:
            for ev in ds.tracks["Moon"].events:
                if ev.event_type in ("rise", "set", "upper_culmination"):
                    lbl_m = "Moonrise" if ev.event_type == "rise" else ("Moonset" if ev.event_type == "set" else "Moon Kulm.")
                    chip_entries.append((lbl_m, ev.time_str[:5], ev.local_hour, "#CBD5E1"))

        if clickable_spots:
            scatter = pg.ScatterPlotItem(spots=clickable_spots, hoverable=True, hoverSize=13)
            scatter.sigClicked.connect(self._on_scatter_clicked)
            self.plot.addItem(scatter)

        chip_entries.sort(key=lambda x: x[2])
        self._rebuild_event_grid(chip_entries)
        self.sync_cursor_from_state()
