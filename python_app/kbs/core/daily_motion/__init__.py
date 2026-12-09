"""Daily Celestial Motion, Diurnal Tracks & Astronomical Events Engine.

Computes exact 24-hour diurnal tracks (default 5-minute sampling = 289 points/body)
for Sun, Moon, Mercury–Neptune, and Pluto using vectorized Skyfield + JPL DE421 SPK.

Includes:
- Horizon, Equatorial, and Ecliptic 3D unit-vector trajectories for all 4 viewports
- Hour markers (00..23) pinned to exact ephemeris coordinates
- Accurate numerical root-finding & quadratic peak refinement for:
  * Sun: Apparent/Geometric Sunrise & Sunset, Civil (-6°), Nautical (-12°), Astronomical (-18°) Dawn/Dusk, Upper & Lower Culmination
  * Moon & Planets: Rise, Set, Upper & Lower Culmination, plus explicit polar/never-rising status
- LRU cache keyed by (date, observer, timezone, refraction, interval)
- QRunnable background worker with generation token so GUI never blocks.
"""

from __future__ import annotations

import math
import time as _time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

import numpy as np
from numpy.typing import NDArray
from PySide6.QtCore import QObject, QRunnable, Signal

from kbs.core.angles import DEG2RAD, RAD2DEG, normalize_degrees
from kbs.core.astronomical_time import ObservationTime, ObserverLocation, compute_time_state
from kbs.core.coordinates import matrix_equatorial_to_ecliptic
from kbs.core.ephemeris import CELESTIAL_BODY_CATALOG, get_ephemeris_engine


@dataclass(frozen=True)
class DailyEvent:
    event_type: str  # sunrise, sunset, civil_dawn, civil_dusk, nautical_dawn, nautical_dusk, astro_dawn, astro_dusk, rise, set, upper_culmination, lower_culmination
    label: str
    local_hour: float  # 0.0 .. 24.0
    time_str: str  # HH:MM:SS
    altitude_deg: float
    azimuth_deg: float
    note: str = ""


@dataclass(frozen=True)
class DailyBodyTrack:
    body_id: str
    name_id: str
    color_hex: str
    local_hours: NDArray[np.float64]  # shape (N,)
    altitudes_deg: NDArray[np.float64]  # shape (N,)
    azimuths_deg: NDArray[np.float64]  # shape (N,)
    v_horizon: NDArray[np.float64]  # shape (N, 3)
    v_equatorial: NDArray[np.float64]  # shape (N, 3)
    v_ecliptic: NDArray[np.float64]  # shape (N, 3)
    hour_indices: Dict[int, int]  # hour 0..23 -> sample index
    events: List[DailyEvent]
    visibility_summary: str


@dataclass(frozen=True)
class DailyMotionDataset:
    date_label: str
    observer_name: str
    timezone_offset_hours: float
    interval_minutes: int
    refraction_enabled: bool
    sun_horizon_threshold_deg: float
    tracks: Dict[str, DailyBodyTrack]
    compute_ms: float
    ephemeris_source: str


def format_hour_hms(h: float) -> str:
    h_mod = h % 24.0
    total_sec = int(round(h_mod * 3600.0)) % 86400
    hh = total_sec // 3600
    mm = (total_sec % 3600) // 60
    ss = total_sec % 60
    return f"{hh:02d}:{mm:02d}:{ss:02d}"


def _refine_crossing(
    hours: NDArray[np.float64],
    alts: NDArray[np.float64],
    azs: NDArray[np.float64],
    idx: int,
    threshold: float,
) -> Tuple[float, float]:
    """Linearly interpolate exact crossing hour & unwrapped azimuth between idx and idx+1."""
    a0, a1 = float(alts[idx]) - threshold, float(alts[idx + 1]) - threshold
    denom = a1 - a0
    frac = 0.5 if abs(denom) < 1e-12 else max(0.0, min(1.0, -a0 / denom))
    h_cross = float(hours[idx] + frac * (hours[idx + 1] - hours[idx]))
    # Unwrapped azimuth interpolation
    az0, az1 = float(azs[idx]), float(azs[idx + 1])
    diff = ((az1 - az0 + 180.0) % 360.0) - 180.0
    az_cross = normalize_degrees(az0 + frac * diff)
    return h_cross, az_cross


def _refine_extremum(
    hours: NDArray[np.float64],
    alts: NDArray[np.float64],
    azs: NDArray[np.float64],
    idx: int,
) -> Tuple[float, float, float]:
    """Parabolic (3-point) numerical refinement around local maximum/minimum index."""
    n = len(hours)
    if 0 < idx < n - 1:
        y0, y1, y2 = float(alts[idx - 1]), float(alts[idx]), float(alts[idx + 1])
        denom = y0 - 2.0 * y1 + y2
        if abs(denom) > 1e-12:
            delta = 0.5 * (y0 - y2) / denom
            delta = max(-0.5, min(0.5, delta))
            dt = float(hours[idx + 1] - hours[idx])
            h_opt = float(hours[idx] + delta * dt)
            alt_opt = float(y1 - 0.25 * (y0 - y2) * delta)
            az_opt = float(azs[idx])
            return h_opt, alt_opt, az_opt
    return float(hours[idx]), float(alts[idx]), float(azs[idx])


def _detect_events(
    body_id: str,
    hours: NDArray[np.float64],
    alts: NDArray[np.float64],
    azs: NDArray[np.float64],
    refraction_enabled: bool,
) -> Tuple[List[DailyEvent], str]:
    events: List[DailyEvent] = []

    # Horizon rise/set threshold:
    # Sun apparent: -0.833° (solar semi-diameter 16' + horizon refraction 34'); geometric: 0.0°
    # Moon: -0.583° (lunar semi-diameter ~15.5' + refraction ~34' - note parallax already in topocentric alt!)
    # Planets: -0.567° (refraction ~34') if refraction enabled, else 0.0°
    if body_id == "Sun":
        rise_thresh = -0.833 if refraction_enabled else -0.266
        rise_lbl, set_lbl = "Sunrise", "Sunset"
    elif body_id == "Moon":
        rise_thresh = -0.583 if refraction_enabled else -0.258
        rise_lbl, set_lbl = "Moonrise", "Moonset"
    else:
        rise_thresh = -0.567 if refraction_enabled else 0.0
        rise_lbl, set_lbl = f"{body_id} Rise", f"{body_id} Set"

    # Rise & Set crossings
    for i in range(len(hours) - 1):
        y0, y1 = float(alts[i]) - rise_thresh, float(alts[i + 1]) - rise_thresh
        if y0 < 0.0 <= y1:
            hc, azc = _refine_crossing(hours, alts, azs, i, rise_thresh)
            events.append(DailyEvent("sunrise" if body_id == "Sun" else "rise", rise_lbl, hc, format_hour_hms(hc), rise_thresh, azc))
        elif y0 >= 0.0 > y1:
            hc, azc = _refine_crossing(hours, alts, azs, i, rise_thresh)
            events.append(DailyEvent("sunset" if body_id == "Sun" else "set", set_lbl, hc, format_hour_hms(hc), rise_thresh, azc))

    # Sun Twilights (Civil -6°, Nautical -12°, Astronomical -18°) + Golden Hour (+6°)
    if body_id == "Sun":
        twilights = (
            (6.0, "golden_morning", "Golden Hour Pagi", "golden_evening", "Golden Hour Sore"),
            (-6.0, "civil_dawn", "Civil Dawn", "civil_dusk", "Civil Dusk"),
            (-12.0, "nautical_dawn", "Nautical Dawn", "nautical_dusk", "Nautical Dusk"),
            (-18.0, "astro_dawn", "Astronomical Dawn", "astro_dusk", "Astronomical Dusk"),
        )
        for thresh, t_dawn, l_dawn, t_dusk, l_dusk in twilights:
            for i in range(len(hours) - 1):
                y0, y1 = float(alts[i]) - thresh, float(alts[i + 1]) - thresh
                if y0 < 0.0 <= y1:
                    hc, azc = _refine_crossing(hours, alts, azs, i, thresh)
                    events.append(DailyEvent(t_dawn, l_dawn, hc, format_hour_hms(hc), thresh, azc))
                elif y0 >= 0.0 > y1:
                    hc, azc = _refine_crossing(hours, alts, azs, i, thresh)
                    events.append(DailyEvent(t_dusk, l_dusk, hc, format_hour_hms(hc), thresh, azc))

    # Upper & Lower Culmination via parabolic refinement
    idx_max = int(np.argmax(alts))
    h_max, alt_max, az_max = _refine_extremum(hours, alts, azs, idx_max)
    events.append(
        DailyEvent(
            "upper_culmination",
            "Solar Noon / Kulminasi Atas" if body_id == "Sun" else "Kulminasi Atas",
            h_max,
            format_hour_hms(h_max),
            alt_max,
            az_max,
        )
    )

    idx_min = int(np.argmin(alts))
    h_min, alt_min, az_min = _refine_extremum(hours, alts, azs, idx_min)
    events.append(
        DailyEvent(
            "lower_culmination",
            "Kulminasi Bawah",
            h_min,
            format_hour_hms(h_min),
            alt_min,
            az_min,
        )
    )

    events.sort(key=lambda e: e.local_hour)

    # Visibility summary
    rises = [e for e in events if e.event_type in ("sunrise", "rise")]
    sets = [e for e in events if e.event_type in ("sunset", "set")]
    if not rises and not sets:
        if float(np.min(alts)) >= rise_thresh:
            summary = f"Selalu di atas horizon (Sirkumpolar) • Maks {alt_max:+.1f}° ({format_hour_hms(h_max)[:5]})"
        else:
            summary = f"Selalu di bawah horizon • Maks {alt_max:+.1f}° ({format_hour_hms(h_max)[:5]})"
    else:
        r_txt = rises[0].time_str[:5] if rises else "—"
        s_txt = sets[0].time_str[:5] if sets else "—"
        summary = f"Terbit {r_txt} • Kulminasi {format_hour_hms(h_max)[:5]} ({alt_max:+.1f}°) • Terbenam {s_txt}"

    return events, summary


# LRU Cache for computed daily datasets
_DAILY_CACHE: Dict[Tuple, DailyMotionDataset] = {}


def compute_daily_motion(
    obs_time: ObservationTime,
    observer: ObserverLocation,
    interval_minutes: int = 5,
    refraction_enabled: bool = False,
    pressure_hpa: float = 1010.0,
    temperature_c: float = 10.0,
) -> DailyMotionDataset:
    """Compute vectorized 24-hour diurnal tracks & events for all 10 Solar System bodies."""
    cache_key = (
        obs_time.year,
        obs_time.month,
        obs_time.day,
        round(observer.latitude_deg, 5),
        round(observer.longitude_deg, 5),
        round(observer.elevation_m, 1),
        round(observer.timezone_offset_hours, 2),
        int(interval_minutes),
        bool(refraction_enabled),
    )
    if cache_key in _DAILY_CACHE:
        return _DAILY_CACHE[cache_key]

    t0 = _time.perf_counter()
    step = max(1, int(interval_minutes))
    minutes = np.arange(0, 24 * 60 + 1, step, dtype=np.float64)
    local_hours = minutes / 60.0

    # Local midnight -> UTC array
    local_mid = datetime(obs_time.year, obs_time.month, obs_time.day, 0, 0, 0, tzinfo=timezone.utc)
    utc_mid = local_mid - timedelta(hours=observer.timezone_offset_hours)

    eng = get_ephemeris_engine()
    has_skyfield = eng._ensure_loaded() and eng._eph is not None and eng._ts is not None

    # Obliquity at local noon for equatorial -> ecliptic projection
    noon_obs = ObservationTime(obs_time.year, obs_time.month, obs_time.day, 12, 0, 0.0, observer.timezone_offset_hours)
    ts_noon = compute_time_state(noon_obs, observer, "advanced")
    m_eq_ecl = matrix_equatorial_to_ecliptic(ts_noon.obliquity_deg * DEG2RAD)

    hour_indices: Dict[int, int] = {}
    for h in range(24):
        idx = int(np.argmin(np.abs(local_hours - float(h))))
        hour_indices[h] = idx

    tracks: Dict[str, DailyBodyTrack] = {}

    if has_skyfield:
        from skyfield.api import wgs84

        # Vectorized Skyfield Time array across all 289 timestamps!
        sec_arr = utc_mid.second + minutes * 60.0
        t_arr = eng._ts.utc(utc_mid.year, utc_mid.month, utc_mid.day, utc_mid.hour, utc_mid.minute, sec_arr)
        earth = eng._eph["earth"]
        topos = earth + wgs84.latlon(observer.latitude_deg, observer.longitude_deg, elevation_m=observer.elevation_m)
        obs_at = topos.at(t_arr)

        for entry in CELESTIAL_BODY_CATALOG:
            app = obs_at.observe(eng._eph[entry.skyfield_key]).apparent()
            if refraction_enabled:
                alt_a, az_a, _ = app.altaz(temperature_C=temperature_c, pressure_mbar=pressure_hpa)
            else:
                alt_a, az_a, _ = app.altaz(pressure_mbar=0.0)
            ra_a, dec_a, _ = app.radec(epoch="date")

            alts = np.asarray(alt_a.degrees, dtype=np.float64)
            azs = np.mod(np.asarray(az_a.degrees, dtype=np.float64), 360.0)
            ras_rad = np.asarray(ra_a.hours, dtype=np.float64) * 15.0 * DEG2RAD
            decs_rad = np.asarray(dec_a.degrees, dtype=np.float64) * DEG2RAD

            # Vectorized unit vectors in Horizon (NWZ: +x=N, +y=W, +z=Z), Equatorial, Ecliptic
            h_rad = alts * DEG2RAD
            a_rad = azs * DEG2RAD
            v_hor = np.column_stack([
                np.cos(h_rad) * np.cos(a_rad),
                -np.cos(h_rad) * np.sin(a_rad),
                np.sin(h_rad),
            ])
            v_eq = np.column_stack([
                np.cos(decs_rad) * np.cos(ras_rad),
                np.cos(decs_rad) * np.sin(ras_rad),
                np.sin(decs_rad),
            ])
            v_ecl = (m_eq_ecl @ v_eq.T).T

            evts, summary = _detect_events(entry.body_id, local_hours, alts, azs, refraction_enabled)
            tracks[entry.body_id] = DailyBodyTrack(
                body_id=entry.body_id,
                name_id=entry.name_id,
                color_hex=entry.color_hex,
                local_hours=local_hours,
                altitudes_deg=alts,
                azimuths_deg=azs,
                v_horizon=v_hor,
                v_equatorial=v_eq,
                v_ecliptic=v_ecl,
                hour_indices=hour_indices,
                events=evts,
                visibility_summary=summary,
            )
        eph_source = f"Skyfield + JPL SPK ({eng._kernel_name}, offline)"
    else:
        eph_source = "Unavailable"

    elapsed_ms = (_time.perf_counter() - t0) * 1000.0
    ds = DailyMotionDataset(
        date_label=f"{obs_time.year:04d}-{obs_time.month:02d}-{obs_time.day:02d}",
        observer_name=observer.name,
        timezone_offset_hours=observer.timezone_offset_hours,
        interval_minutes=step,
        refraction_enabled=refraction_enabled,
        sun_horizon_threshold_deg=-0.833 if refraction_enabled else -0.266,
        tracks=tracks,
        compute_ms=elapsed_ms,
        ephemeris_source=eph_source,
    )
    if len(_DAILY_CACHE) > 24:
        _DAILY_CACHE.clear()
    _DAILY_CACHE[cache_key] = ds
    return ds


class DailyMotionWorkerSignals(QObject):
    finished = Signal(int, object)  # (generation_token, DailyMotionDataset)
    failed = Signal(int, str)


class DailyMotionWorker(QRunnable):
    """Non-blocking QThreadPool worker for 24-hour diurnal ephemeris computation."""

    def __init__(
        self,
        token: int,
        obs_time: ObservationTime,
        observer: ObserverLocation,
        interval_minutes: int,
        refraction_enabled: bool,
        pressure_hpa: float,
        temperature_c: float,
    ) -> None:
        super().__init__()
        self.token = token
        self.obs_time = obs_time
        self.observer = observer
        self.interval_minutes = interval_minutes
        self.refraction_enabled = refraction_enabled
        self.pressure_hpa = pressure_hpa
        self.temperature_c = temperature_c
        self.signals = DailyMotionWorkerSignals()

    def run(self) -> None:
        try:
            ds = compute_daily_motion(
                self.obs_time,
                self.observer,
                self.interval_minutes,
                self.refraction_enabled,
                self.pressure_hpa,
                self.temperature_c,
            )
            self.signals.finished.emit(self.token, ds)
        except Exception as exc:
            self.signals.failed.emit(self.token, str(exc))
