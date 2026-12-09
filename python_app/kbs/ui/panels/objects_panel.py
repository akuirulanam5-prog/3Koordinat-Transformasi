"""Astronomical Objects & Daily Trajectories Panel — Sun, Moon (Phase), Mercury through Pluto."""

from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from kbs.core.ephemeris import CELESTIAL_BODY_CATALOG
from kbs.state import AppState


class ObjectsPanel(QWidget):
    """Controls 3D visibility, 24h diurnal trajectories, and inspection for all 10 Solar System bodies."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating = False
        self._checks: Dict[str, QCheckBox] = {}
        self._track_checks: Dict[str, QCheckBox] = {}
        self._info_labels: Dict[str, QLabel] = {}
        self._event_labels: Dict[str, QLabel] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Quick Object Toggles
        r1 = QHBoxLayout()
        btn_all = QPushButton("Semua Objek"); btn_all.clicked.connect(lambda: self.state.set_body_group("all", True))
        btn_hide = QPushButton("Sembunyi Objek"); btn_hide.clicked.connect(lambda: self.state.set_body_group("all", False))
        r1.addWidget(btn_all); r1.addWidget(btn_hide)
        root.addLayout(r1)

        # Quick Daily Trajectory Toggles (H1)
        r2 = QHBoxLayout()
        btn_tall = QPushButton("Semua Lintasan"); btn_tall.clicked.connect(lambda: self.state.set_daily_track_group("all", True))
        btn_thide = QPushButton("Matikan Lintasan"); btn_thide.clicked.connect(lambda: self.state.set_daily_track_group("all", False))
        r2.addWidget(btn_tall); r2.addWidget(btn_thide)
        root.addLayout(r2)

        self.lbl_source = QLabel("Ephemeris: —")
        self.lbl_source.setObjectName("MutedText")
        self.lbl_source.setWordWrap(True)
        root.addWidget(self.lbl_source)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        vl = QVBoxLayout(inner)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(5)

        for entry in CELESTIAL_BODY_CATALOG:
            card = QFrame()
            card.setObjectName("CardBox")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(6, 5, 6, 5)
            cl.setSpacing(2)

            top = QHBoxLayout()
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {entry.color_hex}; font-size: 12px; background: transparent;")
            top.addWidget(dot)

            chk = QCheckBox(f"{entry.name_id}")
            chk.toggled.connect(lambda v, bid=entry.body_id: self._on_toggle(bid, v))
            self._checks[entry.body_id] = chk
            top.addWidget(chk, 1)

            chk_tr = QCheckBox("Lintasan 24j")
            chk_tr.toggled.connect(lambda v, bid=entry.body_id: self._on_track_toggle(bid, v))
            self._track_checks[entry.body_id] = chk_tr
            top.addWidget(chk_tr)

            btn_use = QPushButton("Inspeksi")
            btn_use.setObjectName("ViewportMiniBtn")
            btn_use.clicked.connect(lambda _c=False, bid=entry.body_id: self.state.select_object(bid))
            top.addWidget(btn_use)
            cl.addLayout(top)

            info = QLabel("h = — | A = —")
            info.setObjectName("MutedText")
            self._info_labels[entry.body_id] = info
            cl.addWidget(info)

            ev_lbl = QLabel("")
            ev_lbl.setObjectName("MutedText")
            ev_lbl.setStyleSheet("font-size: 7.8pt; color: #93C5FD; background: transparent;")
            self._event_labels[entry.body_id] = ev_lbl
            cl.addWidget(ev_lbl)

            vl.addWidget(card)

        vl.addStretch(1)
        scroll.setWidget(inner)
        root.addWidget(scroll, 1)

        state.calculation_updated.connect(self.refresh)
        state.fast_positions_updated.connect(self.refresh)
        state.objects_updated.connect(self.refresh)
        state.daily_motion_updated.connect(self.refresh)
        self.refresh()

    def _on_toggle(self, body_id: str, visible: bool) -> None:
        if not self._updating:
            self.state.set_body_visible(body_id, visible)

    def _on_track_toggle(self, body_id: str, visible: bool) -> None:
        if not self._updating:
            self.state.set_daily_track_body(body_id, visible)

    def refresh(self) -> None:
        self._updating = True
        try:
            for bid, chk in self._checks.items():
                chk.setChecked(bool(self.state.visible_bodies.get(bid, False)))
            for bid, chk in self._track_checks.items():
                chk.setChecked(bool(self.state.daily_track_bodies.get(bid, False)))

            if self.state.bodies:
                self.lbl_source.setText(f"Sumber: {self.state.bodies[0].ephemeris_source}")
            for b in self.state.bodies:
                lbl = self._info_labels.get(b.body_id)
                if lbl is not None:
                    extra = ""
                    if b.moon_phase is not None:
                        extra = f" • {b.moon_phase.phase_name_id} ({b.moon_phase.illuminated_fraction*100:.0f}%)"
                    elif b.elongation_deg is not None:
                        extra = f" • Elong {b.elongation_deg:.1f}°"
                    lbl.setText(
                        f"h={b.horizon.altitude_deg:+.2f}° | A={b.horizon.azimuth_deg:.2f}° | {b.distance_au:.3f} AU{extra}"
                    )
            if self.state.daily_motion is not None:
                for bid, tr in self.state.daily_motion.tracks.items():
                    ev_lbl = self._event_labels.get(bid)
                    if ev_lbl is not None:
                        ev_lbl.setText(tr.visibility_summary)
        finally:
            self._updating = False
