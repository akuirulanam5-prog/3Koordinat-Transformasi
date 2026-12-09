"""Interactive Daily Motion Chart (PyQtGraph) — Altitude vs Time, Azimuth vs Time & Draggable Timeline."""

from __future__ import annotations

from typing import List, Optional

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from kbs.core.daily_motion import DailyEvent, format_hour_hms
from kbs.core.ephemeris import CELESTIAL_BODY_CATALOG
from kbs.state import AppState


class DailyMotionChartPanel(QFrame):
    """Bottom interactive PyQtGraph chart synchronized bidirectionally with AppState & 4 VTK viewports."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating_cursor = False
        self.setObjectName("CardBox")

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 5, 6, 5)
        root.setSpacing(4)

        # --- Row 1: Timeline, Date & Playback Controls ---
        top = QHBoxLayout()
        top.setSpacing(5)

        self.btn_prev_day = QPushButton("◀ Hari")
        self.btn_prev_day.setObjectName("ViewportMiniBtn")
        self.btn_prev_day.clicked.connect(lambda: self.state.step_days(-1))
        top.addWidget(self.btn_prev_day)

        self.lbl_date_time = QLabel("2026-12-09  12:00:00")
        self.lbl_date_time.setObjectName("MonoValue")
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
        for lbl, mins in (("1 mnt", 1), ("5 mnt", 5), ("10 mnt", 10), ("30 mnt", 30), ("1 jam", 60)):
            self.cmb_step.addItem(lbl, mins)
        self.cmb_step.setCurrentIndex(2)  # 10 min
        top.addWidget(self.cmb_step)

        self.cmb_speed = QComboBox()
        self.cmb_speed.setObjectName("ViewportMiniCombo")
        for lbl, mult in (("1× (Real)", 1.0), ("10×", 10.0), ("60×", 60.0), ("600×", 600.0), ("3600×", 3600.0)):
            self.cmb_speed.addItem(lbl, mult)
        self.cmb_speed.setCurrentIndex(3)  # 600x
        top.addWidget(self.cmb_speed)

        top.addStretch(1)

        self.cmb_chart_mode = QComboBox()
        self.cmb_chart_mode.setObjectName("ViewportMiniCombo")
        self.cmb_chart_mode.addItem("Grafik: Altitude vs Waktu", "altitude")
        self.cmb_chart_mode.addItem("Grafik: Azimuth vs Waktu", "azimuth")
        self.cmb_chart_mode.currentIndexChanged.connect(self.refresh_chart)
        top.addWidget(self.cmb_chart_mode)

        self.cmb_focus_body = QComboBox()
        self.cmb_focus_body.setObjectName("ViewportMiniCombo")
        self.cmb_focus_body.addItem("Kurva: Semua Aktif", "active")
        for b in CELESTIAL_BODY_CATALOG:
            self.cmb_focus_body.addItem(f"Khusus: {b.name_id}", b.body_id)
        self.cmb_focus_body.currentIndexChanged.connect(self.refresh_chart)
        top.addWidget(self.cmb_focus_body)

        self.chk_tracks_3d = QCheckBox("Lintasan 3D")
        self.chk_tracks_3d.setChecked(self.state.show_daily_tracks)
        self.chk_tracks_3d.toggled.connect(self.state.set_show_daily_tracks)
        top.addWidget(self.chk_tracks_3d)

        self.cmb_hour_lbl = QComboBox()
        self.cmb_hour_lbl.setObjectName("ViewportMiniCombo")
        self.cmb_hour_lbl.addItem("Jam 3D: Tiap 2j", "2h")
        self.cmb_hour_lbl.addItem("Jam 3D: Semua", "all")
        self.cmb_hour_lbl.addItem("Jam 3D: Tiap 3j", "3h")
        self.cmb_hour_lbl.addItem("Jam 3D: Sembunyi", "none")
        self.cmb_hour_lbl.currentIndexChanged.connect(
            lambda: self.state.set_hour_label_mode(self.cmb_hour_lbl.currentData())
        )
        top.addWidget(self.cmb_hour_lbl)

        self.cmb_track_vis = QComboBox()
        self.cmb_track_vis.setObjectName("ViewportMiniCombo")
        self.cmb_track_vis.addItem("Lintasan: Penuh", "complete")
        self.cmb_track_vis.addItem("Di Atas Horizon", "above")
        self.cmb_track_vis.addItem("Di Bawah Horizon", "below")
        self.cmb_track_vis.currentIndexChanged.connect(
            lambda: self.state.set_track_display_mode(self.cmb_track_vis.currentData())
        )
        top.addWidget(self.cmb_track_vis)

        root.addLayout(top)

        # --- Row 2: PyQtGraph PlotWidget ---
        pg.setConfigOptions(antialias=True)
        self.plot = pg.PlotWidget()
        self.plot.setMinimumHeight(145)
        self.plot.setMaximumHeight(280)
        self.plot.showGrid(x=True, y=True, alpha=0.18)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.setMenuEnabled(False)
        self.plot.getAxis("bottom").setTicks([[(h, f"{h:02d}:00") for h in range(0, 25, 3)]])

        # Draggable vertical time cursor
        self.cursor_line = pg.InfiniteLine(
            pos=12.0,
            angle=90,
            movable=True,
            bounds=(0.0, 23.999),
            pen=pg.mkPen("#F8FAFC", width=2.0),
            hoverPen=pg.mkPen("#38BDF8", width=2.6),
        )
        self.cursor_line.sigPositionChanged.connect(self._on_cursor_dragged)
        self.plot.addItem(self.cursor_line)
        root.addWidget(self.plot, 1)

        # --- Row 3: Time Slider + Event Summary Strip ---
        bot = QHBoxLayout()
        bot.setSpacing(8)
        self.sld_time = QSlider(Qt.Horizontal)
        self.sld_time.setRange(0, 1439)
        self.sld_time.setValue(720)
        self.sld_time.setMaximumWidth(260)
        self.sld_time.valueChanged.connect(self._on_slider_changed)
        bot.addWidget(self.sld_time)

        self.lbl_events = QLabel("Peristiwa Hari Ini: —")
        self.lbl_events.setObjectName("MutedText")
        self.lbl_events.setWordWrap(False)
        bot.addWidget(self.lbl_events, 1)
        root.addLayout(bot)

        # Playback timer (100 ms tick)
        self._play_timer = QTimer(self)
        self._play_timer.setInterval(100)
        self._play_timer.timeout.connect(self._play_tick)

        state.daily_motion_updated.connect(self.refresh_chart)
        state.calculation_updated.connect(self.sync_cursor_from_state)
        state.theme_updated.connect(lambda _t: self.refresh_chart())
        self.refresh_chart()

    def toggle_play_shortcut(self) -> None:
        self.btn_play.setChecked(not self.btn_play.isChecked())

    def _toggle_play(self, running: bool) -> None:
        self.btn_play.setText("⏸ Pause" if running else "▶ Play")
        if running:
            self._play_timer.start()
        else:
            self._play_timer.stop()

    def _stop_play(self) -> None:
        self.btn_play.setChecked(False)
        self._play_timer.stop()

    def _play_tick(self) -> None:
        mult = float(self.cmb_speed.currentData() or 600.0)
        # 0.1s real * mult = delta seconds in simulation
        delta_min = (0.1 * mult) / 60.0
        self.state.step_time_minutes(delta_min)

    def _step_time(self, sign: int) -> None:
        mins = float(self.cmb_step.currentData() or 10)
        self.state.step_time_minutes(sign * mins)

    def _on_cursor_dragged(self) -> None:
        if self._updating_cursor:
            return
        h = float(self.cursor_line.value())
        self.state.set_local_hour(h)

    def _on_slider_changed(self, minutes_val: int) -> None:
        if self._updating_cursor:
            return
        self.state.set_local_hour(minutes_val / 60.0)

    def sync_cursor_from_state(self) -> None:
        t = self.state.time
        h = t.hour + t.minute / 60.0 + t.second / 3600.0
        self._updating_cursor = True
        try:
            self.cursor_line.setValue(h)
            self.sld_time.setValue(min(1439, max(0, int(round(h * 60.0)))))
            self.lbl_date_time.setText(
                f"{t.year:04d}-{t.month:02d}-{t.day:02d}  {t.hour:02d}:{t.minute:02d}:{int(t.second):02d} (UTC{t.timezone_offset_hours:+g})"
            )
        finally:
            self._updating_cursor = False

    def refresh_chart(self) -> None:
        is_dark = self.state.theme == "dark"
        self.plot.setBackground("#0D1522" if is_dark else "#FFFFFF")
        self.plot.clear()
        self.plot.addItem(self.cursor_line)

        ds = self.state.daily_motion
        if ds is None or not ds.tracks:
            self.lbl_events.setText("Menghitung lintasan diurnal 24 jam...")
            return

        mode = str(self.cmb_chart_mode.currentData() or "altitude")
        focus = str(self.cmb_focus_body.currentData() or "active")

        if mode == "altitude":
            self.plot.setYRange(-90, 90, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Altitude (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")

            # Twilight & Day/Night horizontal shading bands
            bands = (
                (0.0, 90.0, (37, 99, 235, 22)),     # Day
                (-6.0, 0.0, (245, 158, 11, 32)),    # Civil Twilight
                (-12.0, -6.0, (59, 130, 246, 26)),  # Nautical Twilight
                (-18.0, -12.0, (30, 58, 138, 34)),  # Astronomical Twilight
                (-90.0, -18.0, (15, 23, 42, 48)),   # Night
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
        else:
            self.plot.setYRange(0, 360, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Azimuth (° dari U)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks([[(0, "0° U"), (90, "90° T"), (180, "180° S"), (270, "270° B"), (360, "360° U")]])
            for yv in (90.0, 180.0, 270.0):
                self.plot.addItem(pg.InfiniteLine(pos=yv, angle=0, movable=False, pen=pg.mkPen("#475569", width=0.9, style=Qt.DashLine)))

        # Choose bodies to plot
        if focus != "active" and focus in ds.tracks:
            body_ids = [focus]
        else:
            body_ids = [bid for bid, on in self.state.daily_track_bodies.items() if on and bid in ds.tracks]
            if not body_ids:
                body_ids = ["Sun"]

        event_notes: List[str] = []
        for bid in body_ids:
            tr = ds.tracks[bid]
            pen = pg.mkPen(tr.color_hex, width=2.4 if bid in ("Sun", "Moon") else 1.7)
            if mode == "altitude":
                self.plot.plot(tr.local_hours, tr.altitudes_deg, pen=pen, name=tr.name_id)
                # Annotate key events (Sunrise, Sunset, Culmination)
                if bid == body_ids[0]:
                    for ev in tr.events:
                        if ev.event_type in ("sunrise", "sunset", "rise", "set", "upper_culmination"):
                            spot = pg.ScatterPlotItem([ev.local_hour], [ev.altitude_deg], size=7, brush=pg.mkBrush(tr.color_hex), pen=pg.mkPen("#FFFFFF", width=1))
                            self.plot.addItem(spot)
                            short_lbl = f"{ev.label.split()[0]} {ev.time_str[:5]}"
                            txt = pg.TextItem(short_lbl, color="#F8FAFC" if is_dark else "#0F172A", anchor=(0.5, 1.25))
                            txt.setPos(ev.local_hour, ev.altitude_deg)
                            self.plot.addItem(txt)
            else:
                # Wrap-around safe Azimuth curve: insert NaN whenever |ΔAz| > 180°
                az = tr.azimuths_deg.copy()
                hrs = tr.local_hours.copy()
                jumps = np.where(np.abs(np.diff(az)) > 180.0)[0]
                if len(jumps) > 0:
                    az = np.insert(az, jumps + 1, np.nan)
                    hrs = np.insert(hrs, jumps + 1, np.nan)
                self.plot.plot(hrs, az, pen=pen, name=tr.name_id)

            event_notes.append(f"{tr.name_id}: {tr.visibility_summary}")

        # Add twilight summary if Sun is plotted
        if "Sun" in ds.tracks and "Sun" in body_ids:
            sun_ev = ds.tracks["Sun"].events
            cd = next((e.time_str[:5] for e in sun_ev if e.event_type == "civil_dawn"), "—")
            ck = next((e.time_str[:5] for e in sun_ev if e.event_type == "civil_dusk"), "—")
            ad = next((e.time_str[:5] for e in sun_ev if e.event_type == "astro_dawn"), "—")
            ak = next((e.time_str[:5] for e in sun_ev if e.event_type == "astro_dusk"), "—")
            event_notes.append(f"Twilight: Civil {cd}/{ck} • Astro {ad}/{ak}")

        self.lbl_events.setText("  |  ".join(event_notes[:3]))
        self.sync_cursor_from_state()
