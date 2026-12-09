"""Interactive Daily Motion Chart (PyQtGraph) — 60 FPS Smooth Scrubbing & Clickable Astronomical Events."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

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
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from kbs.core.ephemeris import CELESTIAL_BODY_CATALOG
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
    """Bottom interactive PyQtGraph chart with instant 60 FPS 3D scrubbing & clickable events."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating_cursor = False
        self._event_hours: List[Tuple[str, float, float]] = []
        self.setObjectName("CardBox")

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 5, 6, 5)
        root.setSpacing(4)

        # --- Row 1: Timeline, Date & Playback Controls ---
        top = QHBoxLayout()
        top.setSpacing(4)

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
        for lbl, mins in (("1m", 1), ("5m", 5), ("10m", 10), ("30m", 30), ("1j", 60)):
            self.cmb_step.addItem(lbl, mins)
        self.cmb_step.setCurrentIndex(2)
        top.addWidget(self.cmb_step)

        self.cmb_speed = QComboBox()
        self.cmb_speed.setObjectName("ViewportMiniCombo")
        for lbl, mult in (("1×", 1.0), ("10×", 10.0), ("60×", 60.0), ("600×", 600.0), ("3600×", 3600.0)):
            self.cmb_speed.addItem(lbl, mult)
        self.cmb_speed.setCurrentIndex(3)
        top.addWidget(self.cmb_speed)

        top.addStretch(1)

        self.cmb_chart_mode = QComboBox()
        self.cmb_chart_mode.setObjectName("ViewportMiniCombo")
        self.cmb_chart_mode.addItem("Altitude", "altitude")
        self.cmb_chart_mode.addItem("Azimuth", "azimuth")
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

        # --- Row 2: PyQtGraph PlotWidget ---
        pg.setConfigOptions(antialias=True)
        self.plot = pg.PlotWidget()
        self.plot.setMinimumHeight(130)
        self.plot.setMaximumHeight(260)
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
        # Instant 60 FPS scrub while dragging; exact ephemeris commit on release!
        self.cursor_line.sigPositionChanged.connect(self._on_cursor_scrubbed)
        self.cursor_line.sigPositionChangeFinished.connect(self._on_cursor_finished)
        self.plot.addItem(self.cursor_line)
        root.addWidget(self.plot, 1)

        # --- Row 3: Scrollable Clickable Astronomical Event Chips (Sunrise, Twilights, Golden Hour, Culmination, Moonrise...) ---
        chip_scroll = QScrollArea()
        chip_scroll.setWidgetResizable(True)
        chip_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        chip_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        chip_scroll.setFixedHeight(40)
        self.chip_container = QWidget()
        self.chip_layout = QHBoxLayout(self.chip_container)
        self.chip_layout.setContentsMargins(2, 2, 2, 2)
        self.chip_layout.setSpacing(4)
        chip_scroll.setWidget(self.chip_container)
        root.addWidget(chip_scroll)

        # --- Row 4: Smooth Time Slider ---
        bot = QHBoxLayout()
        bot.setSpacing(8)
        self.sld_time = QSlider(Qt.Horizontal)
        self.sld_time.setRange(0, 1439)
        self.sld_time.setValue(720)
        self.sld_time.valueChanged.connect(self._on_slider_scrubbed)
        self.sld_time.sliderReleased.connect(self._on_slider_released)
        bot.addWidget(self.sld_time, 1)
        root.addLayout(bot)

        # 30 FPS smooth playback timer using fast scrub path!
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

    def _toggle_play(self, running: bool) -> None:
        self.btn_play.setText("⏸ Pause" if running else "▶ Play")
        if running:
            self._play_timer.start()
        else:
            self._play_timer.stop()
            # Commit exact ephemeris upon pause
            t = self.state.time
            self.state.set_local_hour(t.hour + t.minute / 60.0 + t.second / 3600.0)

    def _stop_play(self) -> None:
        self.btn_play.setChecked(False)
        self._play_timer.stop()

    def _play_tick(self) -> None:
        mult = float(self.cmb_speed.currentData() or 600.0)
        t = self.state.time
        cur_h = t.hour + t.minute / 60.0 + t.second / 3600.0
        nxt_h = (cur_h + (0.033 * mult) / 3600.0) % 24.0
        self.state.scrub_local_hour(nxt_h)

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

    def _on_slider_scrubbed(self, minutes_val: int) -> None:
        if self._updating_cursor:
            return
        self.state.scrub_local_hour(minutes_val / 60.0)

    def _on_slider_released(self) -> None:
        self.state.set_local_hour(self.sld_time.value() / 60.0)

    def jump_to_event(self, label: str, local_hour: float) -> None:
        """Jump immediately to a clicked astronomical event (Sunrise, Twilight, Culmination, Moonrise, etc.)."""
        self.state.set_local_hour(local_hour)
        self.state.status_updated.emit(f"Lompat ke peristiwa: {label}")

    def _on_scatter_clicked(self, _plot, points) -> None:
        if not points:
            return
        data = points[0].data()
        if isinstance(data, tuple) and len(data) == 2:
            label, hr = data
            self.jump_to_event(str(label), float(hr))

    def sync_cursor_from_state(self) -> None:
        t = self.state.time
        h = t.hour + t.minute / 60.0 + t.second / 3600.0
        self._updating_cursor = True
        try:
            self.cursor_line.setValue(h)
            self.sld_time.setValue(min(1439, max(0, int(round(h * 60.0)))))
            self.lbl_date_time.setText(
                f"{t.year:04d}-{t.month:02d}-{t.day:02d}  {t.hour:02d}:{t.minute:02d}:{int(t.second):02d}"
            )
        finally:
            self._updating_cursor = False

    def _rebuild_event_chips(self, events_list: List[Tuple[str, str, float, str]]) -> None:
        while self.chip_layout.count():
            item = self.chip_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        for short_name, time_hm, hr, col in events_list:
            btn = QPushButton(f"{short_name} {time_hm}")
            btn.setObjectName("ViewportMiniBtn")
            btn.setToolTip(f"Klik untuk melompat langsung ke {short_name} ({time_hm})")
            btn.setStyleSheet(
                f"QPushButton {{ border: 1px solid {col}; color: #F1F5F9; padding: 2px 7px; font-size: 7.8pt; background-color: #131D2E; }}"
                f"QPushButton:hover {{ background-color: {col}; color: #0B111C; font-weight: 600; }}"
            )
            btn.clicked.connect(lambda _c=False, lb=f"{short_name} ({time_hm})", h_val=hr: self.jump_to_event(lb, h_val))
            self.chip_layout.addWidget(btn)
        self.chip_layout.addStretch(1)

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
            self.plot.setYRange(-90, 90, padding=0.02)
            self.plot.setXRange(0, 24, padding=0.01)
            self.plot.setLabel("left", "Alt (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            bands = (
                (6.0, 90.0, (37, 99, 235, 22)),
                (0.0, 6.0, (251, 191, 36, 28)),     # Golden Hour (+0°..+6°)
                (-6.0, 0.0, (245, 158, 11, 34)),    # Civil Twilight
                (-12.0, -6.0, (59, 130, 246, 28)),  # Nautical Twilight
                (-18.0, -12.0, (30, 58, 138, 36)),  # Astronomical Twilight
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
            self.plot.setLabel("left", "Az (°)")
            self.plot.setLabel("bottom", "Waktu Lokal (Jam)")
            self.plot.getAxis("left").setTicks([[(0, "0° U"), (90, "90° T"), (180, "180° S"), (270, "270° B"), (360, "360° U")]])
            for yv in (90.0, 180.0, 270.0):
                self.plot.addItem(pg.InfiniteLine(pos=yv, angle=0, movable=False, pen=pg.mkPen("#475569", width=0.9, style=Qt.DashLine)))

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
                            txt = pg.TextItem(f"{short_lbl} {ev.time_str[:5]}", color="#F8FAFC" if is_dark else "#0F172A", anchor=(0.5, 1.3))
                            txt.setPos(ev.local_hour, ev.altitude_deg)
                            self.plot.addItem(txt)
            else:
                az = tr.azimuths_deg.copy()
                hrs = tr.local_hours.copy()
                jumps = np.where(np.abs(np.diff(az)) > 180.0)[0]
                if len(jumps) > 0:
                    az = np.insert(az, jumps + 1, np.nan)
                    hrs = np.insert(hrs, jumps + 1, np.nan)
                self.plot.plot(hrs, az, pen=pen, name=tr.name_id)

        # Also add Moon rise/culmination/set chips when Moon is available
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
        self._rebuild_event_chips(chip_entries)
        self.sync_cursor_from_state()
