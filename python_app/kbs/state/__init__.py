"""Centralized Qt Signal-based Application State for Koordinat Bola Langit v2.0.

Single Source of Truth:
  Input -> Math Engine (NumPy) -> Ephemeris (Skyfield/JPL) -> 4 PyVista Viewports -> Panels -> Export
"""

from __future__ import annotations

import json
from dataclasses import asdict, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Literal, Optional, Tuple

import numpy as np

from PySide6.QtCore import QObject, QThreadPool, Signal

from kbs import __app_name__, __version__
from kbs.core.astronomical_time import (
    ObservationTime,
    ObserverLocation,
    compute_time_state,
    local_time_to_utc,
)
from kbs.core.time_engine import SimulationClock
from kbs.core.coordinates import (
    AdvancedCorrectionOptions,
    AstronomicalModelMode,
    CoordinateSystemId,
    EquatorialFrameEpoch,
    RefractionSettings,
)
from kbs.core.daily_motion import DailyMotionDataset, DailyMotionWorker, compute_daily_motion
from kbs.core.ephemeris import (
    CELESTIAL_BODY_CATALOG,
    CelestialBodyEphemeris,
    get_ephemeris_engine,
)
from kbs.core.location import entry_to_observer, search_capitals
from kbs.core.spherical_geometry import (
    MeasurementPoint,
    SphericalMeasurementRecord,
    create_measurement_point,
    measure_spherical_separation,
)
from kbs.core.transformations import (
    TransformationInput,
    TransformationRequest,
    TransformationResult,
    transform_coordinates,
)
from kbs.core.vectors import Vec3

ViewportId = Literal["horizon", "equatorial", "ecliptic", "combined"]
LayoutMode = Literal["four", "three", "two", "single", "focus"]
WorkspaceId = Literal["transform", "explore", "daily_motion", "measurement", "learning"]
VisualQuality = Literal["low", "balanced", "high"]
CameraProjection = Literal["perspective", "orthographic"]

ALL_VIEWPORTS: Tuple[ViewportId, ...] = ("horizon", "equatorial", "ecliptic", "combined")

DEFAULT_LAYERS: Dict[str, bool] = {
    # Horizon
    "horizonPlane": True,
    "horizonCircle": True,
    "zenithNadir": True,
    "cardinalPoints": True,
    "observerMeridian": True,
    "verticalCircles": True,
    "altitudeCircles": True,
    "azimuthLines": True,
    "localCelestialPoles": True,
    # Equatorial
    "equatorPlane": True,
    "equatorCircle": True,
    "celestialPoles": True,
    "declinationCircles": True,
    "raLines": True,
    "hourCircles": True,
    "vernalEquinox": True,
    "equatorialAxes": True,
    # Ecliptic
    "eclipticPlane": True,
    "eclipticCircle": True,
    "eclipticPoles": True,
    "eclLongitudeCircles": True,
    "eclLatitudeCircles": True,
    "eclipticAxes": True,
    "obliquityArc": True,
    # Advanced Geometry
    "astronomicalTriangle": True,
    "transformationVector": True,
    "angularArcs": True,
    "angleLabels": True,
    "auxiliaryLines": True,
    "unitVectors": False,
    "greatCircles": False,
    "smallCircles": False,
    "normalVectors": False,
    "rotationAxes": False,
}

LOCATION_PRESETS: Tuple[ObserverLocation, ...] = (
    ObserverLocation("Surabaya (Kasus Perkuliahan)", -7.321833, 112.733642, 10.0, 7.0),
    ObserverLocation("Jakarta (Planetarium)", -6.1901, 106.8389, 12.0, 7.0),
    ObserverLocation("Observatorium Bosscha, Lembang", -6.8245, 107.6159, 1310.0, 7.0),
    ObserverLocation("Yogyakarta (FMIPA UGM)", -7.7672, 110.3786, 140.0, 7.0),
    ObserverLocation("Makassar (WITA)", -5.1477, 119.4327, 15.0, 8.0),
    ObserverLocation("Greenwich Observatory, UK", 51.4769, 0.0, 46.0, 0.0),
    ObserverLocation("Mauna Kea, Hawaii", 19.8207, -155.4681, 4205.0, -10.0),
)

EDUCATIONAL_PRESETS: Tuple[Dict[str, Any], ...] = (
    {
        "id": "surabaya",
        "label": "Kasus Perkuliahan Surabaya (SKE → SKH)",
        "source": "equatorial",
        "target": "horizon",
        "coords": TransformationInput(ra_hours=16.517386, dec_deg=-26.489361),
        "observer": LOCATION_PRESETS[0],
        "time": ObservationTime(2026, 11, 10, 8, 0, 0.0, 7.0),
        "obliquity": None,
    },
    {
        "id": "rinto_moon",
        "label": "Rinto Anugraha §2.4.1 — Bulan 25 Apr 2009 (Ekliptika → Ekuatorial)",
        "source": "ecliptic",
        "target": "equatorial",
        "coords": TransformationInput(
            ecl_lon_deg=39.0 + 27.0 / 60.0 + 54.0 / 3600.0,
            ecl_lat_deg=4.0 + 59.0 / 60.0 + 18.0 / 3600.0,
        ),
        "observer": ObserverLocation("Jakarta (Rinto §2.4.3)", -6.15, 106.85, 10.0, 7.0),
        "time": ObservationTime(2009, 4, 25, 17, 48, 8.0, 7.0),
        "obliquity": 23.439607,
    },
    {
        "id": "solstice",
        "label": "Solstis Juni — Matahari (Ekliptika → Horizon)",
        "source": "ecliptic",
        "target": "horizon",
        "coords": TransformationInput(ecl_lon_deg=90.0, ecl_lat_deg=0.0),
        "observer": LOCATION_PRESETS[2],
        "time": ObservationTime(2026, 6, 21, 12, 0, 0.0, 7.0),
        "obliquity": None,
    },
    {
        "id": "sirius",
        "label": "Bintang Sirius — Bosscha (Ekuatorial → Horizon)",
        "source": "equatorial",
        "target": "horizon",
        "coords": TransformationInput(
            ra_hours=6.0 + 45.0 / 60.0 + 9.0 / 3600.0,
            dec_deg=-(16.0 + 42.0 / 60.0 + 58.0 / 3600.0),
        ),
        "observer": LOCATION_PRESETS[2],
        "time": ObservationTime(2026, 2, 15, 21, 0, 0.0, 7.0),
        "obliquity": None,
    },
    {
        "id": "zenith",
        "label": "Uji Singularitas Zenit (Horizon → Ekuatorial)",
        "source": "horizon",
        "target": "equatorial",
        "coords": TransformationInput(altitude_deg=90.0, azimuth_deg=0.0),
        "observer": LOCATION_PRESETS[0],
        "time": ObservationTime(2026, 11, 10, 8, 0, 0.0, 7.0),
        "obliquity": None,
    },
)


class AppState(QObject):
    """Reactive application state driving all Qt panels and all 4 PyVista viewports."""

    calculation_updated = Signal()
    layers_updated = Signal()
    objects_updated = Signal()
    layout_updated = Signal()
    camera_preset_requested = Signal(str, str)  # (target_vp_or_all, preset_name)
    projection_updated = Signal()
    quality_updated = Signal()
    measurement_updated = Signal()
    formula_level_updated = Signal()
    theme_updated = Signal(str)
    workspace_updated = Signal(str)
    status_updated = Signal(str)
    daily_motion_updated = Signal()
    fast_positions_updated = Signal()
    navigation_updated = Signal()
    target_updated = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.source_system: CoordinateSystemId = "equatorial"
        self.target_system: CoordinateSystemId = "horizon"
        self.coords: TransformationInput = TransformationInput()

        # Priority 5: Optional Target Coordinates (default unchecked!)
        self.target_enabled: bool = False
        self.target_label: str = "X (Target)"
        self.target_color: str = "#FF5A79"

        # Priority 3: Observer Location from Country Capital Database (Jakarta, Indonesia default)
        default_cap = search_capitals("Jakarta")
        if default_cap:
            self.observer: ObserverLocation = entry_to_observer(default_cap[0])
            self.location_source: str = "Country Capital Database"
            self.location_iana_tz: str = default_cap[0].iana_timezone
            self.location_accuracy_note: str = "Database Ibu Kota Dunia (Natural Earth / GeoNames)"
        else:
            self.observer = LOCATION_PRESETS[0]
            self.location_source = "Manual Entry"
            self.location_iana_tz = "Asia/Jakarta"
            self.location_accuracy_note = ""

        self.time: ObservationTime = ObservationTime(2026, 12, 9, 12, 0, 0.0, self.observer.timezone_offset_hours)
        # Single master simulation clock (UTC-aware). AppState.time stays the engine-facing local representation.
        self.clock = SimulationClock(local_time_to_utc(self.time), self.observer.timezone_offset_hours, parent=self)
        self._daily_ready_sig: Optional[Tuple] = None
        self.model_mode: AstronomicalModelMode = "basic"
        self.custom_obliquity_deg: Optional[float] = None
        self.advanced_options: AdvancedCorrectionOptions = AdvancedCorrectionOptions()
        self.angle_format: Literal["dms", "deg"] = "dms"

        # Visualization & layout
        self.layout_mode: LayoutMode = "four"
        self.visible_viewports: List[ViewportId] = ["horizon", "equatorial", "ecliptic", "combined"]
        self.focused_viewport: Optional[ViewportId] = None
        self.combined_orientation: CoordinateSystemId = "horizon"
        self.sync_cameras: bool = False
        self.sync_camera_mode: Literal["orientation_zoom", "orientation_only"] = "orientation_zoom"
        self.camera_projection: CameraProjection = "orthographic"
        self.quality: VisualQuality = "balanced"
        self.theme: Literal["dark", "light"] = "dark"
        self.workspace: WorkspaceId = "explore"

        # Priority 1: 3D Navigation & Rotation Stability Settings
        self.lock_roll: bool = True
        self.free_rotation: bool = False
        self.show_rotation_gizmo: bool = False
        self.show_camera_hud: bool = True
        self.rotation_sensitivity: float = 1.0
        self.zoom_sensitivity: float = 1.0
        self.pan_sensitivity: float = 1.0
        self.pivot_mode: Literal["center", "selected"] = "center"

        # Layers (global + per-viewport overrides)
        self.layers: Dict[str, bool] = dict(DEFAULT_LAYERS)
        self.layer_scope: str = "global"
        self.per_viewport_layers: Dict[str, Dict[str, bool]] = {vp: {} for vp in ALL_VIEWPORTS}
        self.saved_layer_config: Optional[Dict[str, bool]] = None

        # Astronomical objects
        self.visible_bodies: Dict[str, bool] = {b.body_id: b.default_visible for b in CELESTIAL_BODY_CATALOG}
        self.selected_object_id: str = "Sun"

        # Priority 4: Daily Celestial Motion & Diurnal Tracks
        self.show_daily_tracks: bool = True
        self.daily_track_bodies: Dict[str, bool] = {
            b.body_id: (b.body_id in ("Sun", "Moon")) for b in CELESTIAL_BODY_CATALOG
        }
        self.track_display_mode: Literal["complete", "above", "below"] = "complete"
        self.hour_label_mode: Literal["all", "2h", "3h", "none"] = "all"
        self.daily_interval_minutes: int = 5
        self.daily_motion: Optional[DailyMotionDataset] = None
        self._daily_token: int = 0
        self._daily_key: Optional[Tuple] = None
        self._thread_pool = QThreadPool.globalInstance()

        # Formula inspector & measurement lab
        self.formula_level: Literal[1, 2, 3] = 2
        self.measurement_picking_active: bool = False
        self.pending_point_a: Optional[MeasurementPoint] = None
        self.active_measurement: Optional[SphericalMeasurementRecord] = None
        self.saved_measurements: List[SphericalMeasurementRecord] = []

        # Computed outputs
        self.result: TransformationResult
        self.bodies: List[CelestialBodyEphemeris] = []
        self._recompute(emit=False, sync_daily=True)

    def effective_layers(self, viewport_id: ViewportId) -> Dict[str, bool]:
        merged = dict(self.layers)
        merged.update(self.per_viewport_layers.get(viewport_id, {}))
        return merged

    def _daily_cache_signature(self) -> Tuple:
        refr = self.model_mode == "advanced" and self.advanced_options.refraction.enabled
        return (
            self.time.year,
            self.time.month,
            self.time.day,
            round(self.observer.latitude_deg, 5),
            round(self.observer.longitude_deg, 5),
            round(self.observer.elevation_m, 1),
            round(self.observer.timezone_offset_hours, 2),
            self.daily_interval_minutes,
            refr,
        )

    def _schedule_daily_motion(self, synchronous: bool = False) -> None:
        sig = self._daily_cache_signature()
        if sig == self._daily_key and self.daily_motion is not None:
            return
        self._daily_key = sig
        refr = self.model_mode == "advanced" and self.advanced_options.refraction.enabled
        if synchronous:
            self.daily_motion = compute_daily_motion(
                self.time,
                self.observer,
                self.daily_interval_minutes,
                refr,
                self.advanced_options.refraction.pressure_hpa,
                self.advanced_options.refraction.temperature_c,
            )
            self._daily_ready_sig = sig
            return

        self._daily_token += 1
        token = self._daily_token
        worker = DailyMotionWorker(
            token,
            self.time,
            self.observer,
            self.daily_interval_minutes,
            refr,
            self.advanced_options.refraction.pressure_hpa,
            self.advanced_options.refraction.temperature_c,
        )
        worker.signals.finished.connect(self._on_daily_worker_done)
        self._thread_pool.start(worker)

    def _on_daily_worker_done(self, token: int, dataset: DailyMotionDataset) -> None:
        if token != self._daily_token:
            return
        self.daily_motion = dataset
        self._daily_ready_sig = self._daily_key
        self.daily_motion_updated.emit()

    def _recompute(self, emit: bool = True, sync_daily: bool = False) -> None:
        req = TransformationRequest(
            source_system=self.source_system,
            target_system=self.target_system,
            coords=self.coords,
            observer=self.observer,
            time=self.time,
            model_mode=self.model_mode,
            custom_obliquity_deg=self.custom_obliquity_deg,
            advanced_options=self.advanced_options,
        )
        self.result = transform_coordinates(req)
        if self.result.valid:
            refr = self.model_mode == "advanced" and self.advanced_options.refraction.enabled
            self.bodies = get_ephemeris_engine().compute_all(
                self.time,
                self.observer,
                self.result.time_state,
                refraction_enabled=refr,
                pressure_hpa=self.advanced_options.refraction.pressure_hpa,
                temperature_c=self.advanced_options.refraction.temperature_c,
            )
            self._schedule_daily_motion(synchronous=sync_daily)
        if emit:
            self.calculation_updated.emit()

    def set_target_enabled(self, enabled: bool) -> None:
        self.target_enabled = bool(enabled)
        if not enabled and self.selected_object_id == "target":
            self.selected_object_id = "Sun"
        elif enabled:
            self.selected_object_id = "target"
        self.target_updated.emit()
        self.calculation_updated.emit()

    def apply_local_datetime(self, local_dt: datetime) -> bool:
        """Apply a master-clock instant (naive local wall time). Returns True if the local DATE changed.

        Same date -> fast interpolated path. New date (midnight rollover) -> full exact recompute so
        events, daily tracks, graph, JD/LST and all viewports move to the new day while Play continues.
        """
        t = self.time
        if (local_dt.year, local_dt.month, local_dt.day) == (t.year, t.month, t.day):
            self.scrub_local_hour(local_dt.hour + local_dt.minute / 60.0 + (local_dt.second + local_dt.microsecond / 1e6) / 3600.0)
            return False
        self.time = ObservationTime(
            local_dt.year,
            local_dt.month,
            local_dt.day,
            local_dt.hour,
            local_dt.minute,
            float(local_dt.second),
            self.observer.timezone_offset_hours,
        )
        self._recompute()
        return True

    def refresh_result_only(self) -> None:
        """Recompute frame matrices/time state/readouts for the current time WITHOUT re-running ephemeris.

        Keeps JD/LST, coordinate readouts and frame-dependent geometry (horizon, meridian, RA grid...)
        in lock-step with the master clock during fast playback.
        """
        req = TransformationRequest(
            source_system=self.source_system,
            target_system=self.target_system,
            coords=self.coords,
            observer=self.observer,
            time=self.time,
            model_mode=self.model_mode,
            custom_obliquity_deg=self.custom_obliquity_deg,
            advanced_options=self.advanced_options,
        )
        self.result = transform_coordinates(req)
        self.calculation_updated.emit()

    def scrub_local_hour(self, hour_float: float) -> None:
        """Ultra-fast (<0.2ms) interpolated update during timeline dragging / playback for 60 FPS smooth 3D motion."""
        h_clamped = max(0.0, min(23.9997, float(hour_float)))
        total_sec = int(round(h_clamped * 3600.0))
        hh = min(23, total_sec // 3600)
        mm = (total_sec % 3600) // 60
        ss = float(total_sec % 60)
        self.time = ObservationTime(
            self.time.year,
            self.time.month,
            self.time.day,
            hh,
            mm,
            ss,
            self.observer.timezone_offset_hours,
        )
        ds = self.daily_motion
        stale = self._daily_ready_sig != self._daily_cache_signature()
        if ds is None or not ds.tracks or not self.bodies or stale:
            # Daily dataset belongs to another date (e.g. just after midnight rollover): use exact ephemeris.
            self._recompute()
            return

        ts_fast = compute_time_state(self.time, self.observer, self.model_mode, self.custom_obliquity_deg)
        if self.result.valid:
            self.result = replace(self.result, time_state=ts_fast)

        updated_bodies = []
        for b in self.bodies:
            tr = ds.tracks.get(b.body_id)
            if tr is None:
                updated_bodies.append(b)
                continue
            hrs = tr.local_hours
            idx = int(np.searchsorted(hrs, h_clamped))
            if idx <= 0:
                i0, i1, alpha = 0, 0, 0.0
            elif idx >= len(hrs):
                i0, i1, alpha = len(hrs) - 1, len(hrs) - 1, 0.0
            else:
                i0, i1 = idx - 1, idx
                denom = float(hrs[i1] - hrs[i0])
                alpha = 0.0 if denom < 1e-12 else (h_clamped - float(hrs[i0])) / denom

            def _lerp_unit(arr):
                v = arr[i0] * (1.0 - alpha) + arr[i1] * alpha
                n = float(np.linalg.norm(v))
                return v / n if n > 1e-12 else v

            vh = _lerp_unit(tr.v_horizon)
            veq = _lerp_unit(tr.v_equatorial)
            vecl = _lerp_unit(tr.v_ecliptic)
            alt_d = float(tr.altitudes_deg[i0] * (1.0 - alpha) + tr.altitudes_deg[i1] * alpha)
            az0, az1 = float(tr.azimuths_deg[i0]), float(tr.azimuths_deg[i1])
            daz = ((az1 - az0 + 180.0) % 360.0) - 180.0
            az_d = (az0 + alpha * daz) % 360.0
            new_hor = replace(b.horizon, altitude_deg=alt_d, azimuth_deg=az_d, azimuth_south_deg=(az_d + 180.0) % 360.0)
            ha_deg = (ts_fast.active_lst_deg - b.equatorial.ra_deg) % 360.0
            new_eq = replace(b.equatorial, hour_angle_deg=ha_deg, hour_angle_hours=ha_deg / 15.0)
            updated_bodies.append(
                replace(b, horizon=new_hor, equatorial=new_eq, v_horizon=vh, v_equatorial=veq, v_ecliptic=vecl)
            )

        self.bodies = updated_bodies
        self.fast_positions_updated.emit()

    def set_local_hour(self, hour_float: float) -> None:
        """Exact ephemeris update at local hour [0, 24) on current date."""
        h_clamped = max(0.0, min(23.9997, float(hour_float)))
        total_sec = int(round(h_clamped * 3600.0))
        hh = min(23, total_sec // 3600)
        mm = (total_sec % 3600) // 60
        ss = float(total_sec % 60)
        self.time = ObservationTime(
            self.time.year,
            self.time.month,
            self.time.day,
            hh,
            mm,
            ss,
            self.observer.timezone_offset_hours,
        )
        self._recompute()

    def step_days(self, delta_days: int) -> None:
        base = datetime(self.time.year, self.time.month, self.time.day, self.time.hour, self.time.minute, int(self.time.second), tzinfo=timezone.utc)
        nxt = base + timedelta(days=delta_days)
        self.time = ObservationTime(
            nxt.year, nxt.month, nxt.day, nxt.hour, nxt.minute, float(nxt.second), self.observer.timezone_offset_hours
        )
        self._recompute()

    def set_observer_with_meta(
        self,
        observer: ObserverLocation,
        source: str,
        iana_tz: str = "",
        accuracy_note: str = "",
    ) -> None:
        self.location_source = source
        self.location_iana_tz = iana_tz
        self.location_accuracy_note = accuracy_note
        self.set_observer(observer)
        self.status_updated.emit(f"Lokasi diperbarui: {observer.name} ({source}).")

    def set_daily_track_body(self, body_id: str, visible: bool) -> None:
        self.daily_track_bodies[body_id] = bool(visible)
        self.daily_motion_updated.emit()

    def set_daily_track_group(self, group: str, visible: bool) -> None:
        for b in CELESTIAL_BODY_CATALOG:
            if group == "all":
                self.daily_track_bodies[b.body_id] = visible
            elif group == "sun" and b.body_id == "Sun":
                self.daily_track_bodies[b.body_id] = visible
            elif group == "moon" and b.body_id == "Moon":
                self.daily_track_bodies[b.body_id] = visible
            elif group == "planets" and b.category in ("planet", "dwarf_planet"):
                self.daily_track_bodies[b.body_id] = visible
        self.daily_motion_updated.emit()

    def set_track_display_mode(self, mode: Literal["complete", "above", "below"]) -> None:
        self.track_display_mode = mode
        self.daily_motion_updated.emit()

    def set_hour_label_mode(self, mode: Literal["all", "2h", "3h", "none"]) -> None:
        self.hour_label_mode = mode
        self.daily_motion_updated.emit()

    def set_show_daily_tracks(self, show: bool) -> None:
        self.show_daily_tracks = bool(show)
        self.daily_motion_updated.emit()

    # --- Input & Transformation Mutators ---

    def set_systems(self, source: CoordinateSystemId, target: CoordinateSystemId) -> None:
        if source != self.source_system and self.result.valid:
            self.coords = TransformationInput(
                altitude_deg=round(self.result.horizon.altitude_deg, 6),
                azimuth_deg=round(self.result.horizon.azimuth_deg, 6),
                ra_hours=round(self.result.equatorial.ra_hours, 6),
                dec_deg=round(self.result.equatorial.dec_deg, 6),
                ecl_lon_deg=round(self.result.ecliptic.lon_deg, 6),
                ecl_lat_deg=round(self.result.ecliptic.lat_deg, 6),
            )
        self.source_system = source
        self.target_system = target
        self._recompute()

    def swap_systems(self) -> None:
        self.set_systems(self.target_system, self.source_system)
        self.status_updated.emit(f"Arah transformasi ditukar: {self.source_system.upper()} → {self.target_system.upper()}.")

    def set_coords(self, coords: TransformationInput) -> None:
        self.coords = coords
        self.selected_object_id = "target"
        self._recompute()

    def set_observer(self, observer: ObserverLocation) -> None:
        self.observer = observer
        self.time = ObservationTime(
            self.time.year,
            self.time.month,
            self.time.day,
            self.time.hour,
            self.time.minute,
            self.time.second,
            observer.timezone_offset_hours,
        )
        self._recompute()

    def set_time(self, obs_time: ObservationTime) -> None:
        self.time = obs_time
        self._recompute()

    def step_time_minutes(self, delta_minutes: float) -> None:
        base = datetime(
            self.time.year,
            self.time.month,
            self.time.day,
            self.time.hour,
            self.time.minute,
            int(self.time.second),
            tzinfo=timezone.utc,
        )
        nxt = base + timedelta(minutes=delta_minutes)
        self.time = ObservationTime(
            nxt.year, nxt.month, nxt.day, nxt.hour, nxt.minute, float(nxt.second), self.time.timezone_offset_hours
        )
        self._recompute()

    def set_time_now(self) -> None:
        now = datetime.now(timezone.utc) + timedelta(hours=self.observer.timezone_offset_hours)
        self.time = ObservationTime(
            now.year, now.month, now.day, now.hour, now.minute, float(now.second), self.observer.timezone_offset_hours
        )
        self._recompute()
        self.status_updated.emit("Waktu disinkronkan ke waktu saat ini.")

    def set_model_mode(self, mode: AstronomicalModelMode) -> None:
        self.model_mode = mode
        self._recompute()
        self.status_updated.emit(
            "Mode Advanced / IAU aktif (Presesi/Nutasi, GAST, opsi Refraksi)."
            if mode == "advanced"
            else "Mode Basic / Edukasi aktif (bola langit ideal)."
        )

    def set_custom_obliquity(self, val: Optional[float]) -> None:
        self.custom_obliquity_deg = val
        self._recompute()

    def set_advanced_options(self, opts: AdvancedCorrectionOptions) -> None:
        self.advanced_options = opts
        self._recompute()

    def set_angle_format(self, fmt: Literal["dms", "deg"]) -> None:
        self.angle_format = fmt
        self.calculation_updated.emit()

    def apply_preset(self, preset_id: str) -> None:
        for p in EDUCATIONAL_PRESETS:
            if p["id"] == preset_id:
                self.source_system = p["source"]
                self.target_system = p["target"]
                self.coords = p["coords"]
                self.observer = p["observer"]
                self.time = p["time"]
                self.custom_obliquity_deg = p["obliquity"]
                self.selected_object_id = "target"
                self._recompute()
                self.status_updated.emit(f"Memuat contoh: {p['label']}")
                return

    def reset_defaults(self) -> None:
        self.model_mode = "basic"
        self.advanced_options = AdvancedCorrectionOptions()
        self.apply_preset("surabaya")
        self.status_updated.emit("Parameter dikembalikan ke nilai default.")

    def adopt_body_as_target(self, body_id: str) -> None:
        for b in self.bodies:
            if b.body_id == body_id:
                self.source_system = "equatorial"
                self.target_system = "horizon"
                self.coords = TransformationInput(
                    altitude_deg=round(b.horizon.altitude_deg, 6),
                    azimuth_deg=round(b.horizon.azimuth_deg, 6),
                    ra_hours=round(b.equatorial.ra_hours, 6),
                    dec_deg=round(b.equatorial.dec_deg, 6),
                    ecl_lon_deg=round(b.ecliptic.lon_deg, 6),
                    ecl_lat_deg=round(b.ecliptic.lat_deg, 6),
                )
                self.selected_object_id = body_id
                self._recompute()
                self.status_updated.emit(f"Koordinat {b.name_id} dimuat ke mesin transformasi.")
                return

    # --- Layout, Camera, Layers & Objects ---

    def set_layout_mode(self, mode: LayoutMode) -> None:
        self.layout_mode = mode
        if mode == "four":
            self.focused_viewport = None
            self.visible_viewports = ["horizon", "equatorial", "ecliptic", "combined"]
        elif mode == "three":
            self.focused_viewport = None
            self.visible_viewports = ["horizon", "equatorial", "ecliptic"]
        elif mode == "two":
            self.focused_viewport = None
            self.visible_viewports = self.visible_viewports[:2] if len(self.visible_viewports) >= 2 else ["horizon", "equatorial"]
        elif mode == "single":
            pick = self.focused_viewport or (self.visible_viewports[0] if self.visible_viewports else "combined")
            self.focused_viewport = None
            self.visible_viewports = [pick]
        else:
            pick = self.focused_viewport or (self.visible_viewports[0] if self.visible_viewports else "combined")
            self.focused_viewport = pick
            self.visible_viewports = [pick]
        self.layout_updated.emit()

    def toggle_viewport(self, vp: ViewportId) -> None:
        if vp in self.visible_viewports:
            if len(self.visible_viewports) > 1:
                self.visible_viewports.remove(vp)
        else:
            self.visible_viewports.append(vp)
        n = len(self.visible_viewports)
        self.layout_mode = "four" if n == 4 else ("three" if n == 3 else ("two" if n == 2 else "single"))
        self.focused_viewport = None
        self.layout_updated.emit()

    def set_focused_viewport(self, vp: Optional[ViewportId]) -> None:
        if vp is None:
            self.set_layout_mode("four")
        else:
            self.focused_viewport = vp
            self.layout_mode = "focus"
            self.visible_viewports = [vp]
            self.layout_updated.emit()

    def set_combined_orientation(self, frame: CoordinateSystemId) -> None:
        self.combined_orientation = frame
        self.calculation_updated.emit()

    def set_layer_value(self, key: str, value: bool) -> None:
        if self.layer_scope == "global":
            self.layers[key] = value
        else:
            self.per_viewport_layers.setdefault(self.layer_scope, {})[key] = value
        self.layers_updated.emit()

    def set_many_layers(self, keys: List[str], value: bool) -> None:
        if self.layer_scope == "global":
            for k in keys:
                self.layers[k] = value
            if len(keys) == len(DEFAULT_LAYERS):
                self.per_viewport_layers = {vp: {} for vp in ALL_VIEWPORTS}
        else:
            d = self.per_viewport_layers.setdefault(self.layer_scope, {})
            for k in keys:
                d[k] = value
        self.layers_updated.emit()

    def restore_default_layers(self) -> None:
        self.layers = dict(DEFAULT_LAYERS)
        self.per_viewport_layers = {vp: {} for vp in ALL_VIEWPORTS}
        self.layers_updated.emit()
        self.status_updated.emit("Konfigurasi layer dikembalikan ke default.")

    def set_body_visible(self, body_id: str, visible: bool) -> None:
        self.visible_bodies[body_id] = visible
        self.objects_updated.emit()

    def set_body_group(self, group: str, visible: bool) -> None:
        for b in CELESTIAL_BODY_CATALOG:
            if group == "all":
                self.visible_bodies[b.body_id] = visible
            elif group == "sun" and b.body_id == "Sun":
                self.visible_bodies[b.body_id] = visible
            elif group == "moon" and b.body_id == "Moon":
                self.visible_bodies[b.body_id] = visible
            elif group == "planets" and b.category in ("planet", "dwarf_planet"):
                self.visible_bodies[b.body_id] = visible
        self.objects_updated.emit()

    def select_object(self, obj_id: str) -> None:
        self.selected_object_id = obj_id
        self.objects_updated.emit()

    # --- Measurement Lab ---

    def pick_measurement_vec(self, label: str, v_hor: Vec3) -> None:
        pt = create_measurement_point(
            f"pt-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
            label,
            v_hor,
            self.result.m_eq_to_hor,
            self.result.m_ecl_to_hor,
            self.result.time_state.active_lst_deg,
            self.result.time_state.obliquity_deg,
        )
        if self.pending_point_a is None:
            self.pending_point_a = pt
            self.status_updated.emit(f"Titik A dipilih ({label}). Klik titik kedua pada bola 3D.")
        else:
            self.active_measurement = measure_spherical_separation(self.pending_point_a, pt)
            self.pending_point_a = None
            self.measurement_picking_active = False
            self.status_updated.emit(
                f"Separasi sudut: θ = {self.active_measurement.separation_deg:.4f}°."
            )
        self.measurement_updated.emit()

    def measure_objects(self, id_a: str, id_b: str) -> None:
        def _resolve(oid: str) -> Optional[MeasurementPoint]:
            if oid == "target":
                return create_measurement_point(
                    "target", "Objek Target X", self.result.v_horizon,
                    self.result.m_eq_to_hor, self.result.m_ecl_to_hor,
                    self.result.time_state.active_lst_deg, self.result.time_state.obliquity_deg,
                )
            for b in self.bodies:
                if b.body_id == oid:
                    return create_measurement_point(
                        b.body_id, b.name_id, b.v_horizon,
                        self.result.m_eq_to_hor, self.result.m_ecl_to_hor,
                        self.result.time_state.active_lst_deg, self.result.time_state.obliquity_deg,
                    )
            return None

        pa, pb = _resolve(id_a), _resolve(id_b)
        if pa and pb:
            self.active_measurement = measure_spherical_separation(pa, pb)
            self.pending_point_a = None
            self.measurement_updated.emit()
            self.status_updated.emit(
                f"Separasi {pa.label} ↔ {pb.label} = {self.active_measurement.separation_deg:.4f}°."
            )

    def save_active_measurement(self) -> None:
        if self.active_measurement:
            self.saved_measurements.insert(0, self.active_measurement)
            self.measurement_updated.emit()
            self.status_updated.emit("Pengukuran disimpan ke riwayat sesi.")

    def clear_active_measurement(self) -> None:
        self.active_measurement = None
        self.pending_point_a = None
        self.measurement_updated.emit()

    # --- Project Persistence (.kbsproj) ---

    def serialize_project(self) -> Dict[str, Any]:
        return {
            "schemaVersion": "2.0",
            "app": __app_name__,
            "version": __version__,
            "savedAtIso": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sourceSystem": self.source_system,
            "targetSystem": self.target_system,
            "coords": asdict(self.coords),
            "observer": asdict(self.observer),
            "time": asdict(self.time),
            "modelMode": self.model_mode,
            "customObliquityDeg": self.custom_obliquity_deg,
            "advancedOptions": {
                "equatorial_epoch": self.advanced_options.equatorial_epoch,
                "enable_aberration": self.advanced_options.enable_aberration,
                "refraction": asdict(self.advanced_options.refraction),
            },
            "layers": self.layers,
            "perViewportLayers": self.per_viewport_layers,
            "visibleBodies": self.visible_bodies,
            "layoutMode": self.layout_mode,
            "visibleViewports": self.visible_viewports,
            "combinedOrientation": self.combined_orientation,
            "syncCameras": self.sync_cameras,
            "cameraProjection": self.camera_projection,
            "formulaLevel": self.formula_level,
            "angleFormat": self.angle_format,
        }

    def load_project_dict(self, data: Dict[str, Any]) -> None:
        if data.get("app") not in (__app_name__, "Koordinat Bola Langit") or "sourceSystem" not in data:
            raise ValueError("Format berkas proyek .kbsproj tidak valid.")
        self.source_system = data["sourceSystem"]
        self.target_system = data["targetSystem"]
        self.coords = TransformationInput(**data["coords"])
        self.observer = ObserverLocation(**data["observer"])
        self.time = ObservationTime(**data["time"])
        self.model_mode = data.get("modelMode", "basic")
        self.custom_obliquity_deg = data.get("customObliquityDeg")
        adv = data.get("advancedOptions", {})
        refr = adv.get("refraction", {})
        self.advanced_options = AdvancedCorrectionOptions(
            equatorial_epoch=adv.get("equatorial_epoch", "true_of_date"),
            enable_aberration=bool(adv.get("enable_aberration", False)),
            refraction=RefractionSettings(
                enabled=bool(refr.get("enabled", False)),
                pressure_hpa=float(refr.get("pressure_hpa", 1010.0)),
                temperature_c=float(refr.get("temperature_c", 10.0)),
            ),
        )
        self.layers = {**DEFAULT_LAYERS, **data.get("layers", {})}
        self.per_viewport_layers = data.get("perViewportLayers", {vp: {} for vp in ALL_VIEWPORTS})
        self.visible_bodies = {**self.visible_bodies, **data.get("visibleBodies", {})}
        self.layout_mode = data.get("layoutMode", "four")
        self.visible_viewports = list(data.get("visibleViewports", list(ALL_VIEWPORTS)))
        self.combined_orientation = data.get("combinedOrientation", "horizon")
        self.sync_cameras = bool(data.get("syncCameras", False))
        self.camera_projection = data.get("cameraProjection", "perspective")
        self.formula_level = data.get("formulaLevel", 2)
        self.angle_format = data.get("angleFormat", "dms")
        self._recompute()
        self.layers_updated.emit()
        self.objects_updated.emit()
        self.layout_updated.emit()
        self.formula_level_updated.emit()
        self.status_updated.emit(f"Proyek dimuat ({data.get('savedAtIso', '')}).")

    def save_project_file(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(self.serialize_project(), fp, indent=2, ensure_ascii=False)

    def load_project_file(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        self.load_project_dict(data)
