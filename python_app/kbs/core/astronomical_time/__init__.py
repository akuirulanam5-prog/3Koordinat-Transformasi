"""Astronomical Time Systems: UTC, JD, JDE, ΔT, GMST, GAST, LMST, LAST, Obliquity, Nutation.

References:
- Jean Meeus, Astronomical Algorithms (1998), Ch. 7, 12, 22
- Rinto Anugraha, Mekanika Benda Langit, Bab 1.1 & 1.3
- J. L. Lawrence, Celestial Calculations (2019), Ch. 3
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List, Literal, Optional

from kbs.core.angles import (
    ARCSEC2DEG,
    DEG2RAD,
    deg_to_hours,
    normalize_degrees,
    normalize_hours,
    validate_range,
)

J2000_JD: float = 2451545.0
DAYS_PER_JULIAN_CENTURY: float = 36525.0
OBLIQUITY_J2000_DEG: float = 23.0 + 26.0 / 60.0 + 21.448 / 3600.0


@dataclass(frozen=True)
class ObserverLocation:
    name: str
    latitude_deg: float  # +North, -South [-90, +90]
    longitude_deg: float  # +East, -West [-180, +180] (IAU 1982)
    elevation_m: float = 10.0
    timezone_offset_hours: float = 7.0


@dataclass(frozen=True)
class ObservationTime:
    year: int
    month: int
    day: int
    hour: int
    minute: int
    second: float
    timezone_offset_hours: float = 7.0


@dataclass(frozen=True)
class NutationResult:
    delta_psi_arcsec: float
    delta_eps_arcsec: float
    delta_psi_deg: float
    delta_eps_deg: float
    mean_obliquity_deg: float
    true_obliquity_deg: float


@dataclass(frozen=True)
class AstronomicalTimeState:
    utc_dt: datetime
    utc_iso: str
    jd_utc: float
    delta_t_seconds: float
    jde_tt: float
    julian_centuries_ut: float
    julian_centuries_tt: float
    gmst_deg: float
    gmst_hours: float
    gast_deg: float
    gast_hours: float
    lmst_deg: float
    lmst_hours: float
    last_deg: float
    last_hours: float
    active_lst_deg: float
    active_lst_hours: float
    nutation: NutationResult
    obliquity_deg: float
    sidereal_model_label: str


def validate_observer(obs: ObserverLocation) -> List[str]:
    errors: List[str] = []
    for msg in (
        validate_range(obs.latitude_deg, -90.0, 90.0, "Lintang pengamat (φ)"),
        validate_range(obs.longitude_deg, -180.0, 180.0, "Bujur pengamat (λ)"),
        validate_range(obs.elevation_m, -500.0, 10000.0, "Elevasi pengamat"),
        validate_range(obs.timezone_offset_hours, -12.0, 14.0, "Zona waktu (UTC±)"),
    ):
        if msg:
            errors.append(msg)
    return errors


def local_time_to_utc(obs_time: ObservationTime) -> datetime:
    sec_int = int(math.floor(obs_time.second))
    micro = int(round((obs_time.second - sec_int) * 1_000_000))
    local_dt = datetime(
        obs_time.year,
        obs_time.month,
        obs_time.day,
        obs_time.hour,
        obs_time.minute,
        sec_int,
        micro,
        tzinfo=timezone.utc,
    )
    return local_dt - timedelta(hours=obs_time.timezone_offset_hours)


def calendar_utc_to_jd(year: int, month: int, day: int, ut_hours: float = 0.0) -> float:
    """Compute Julian Date (JD) from Gregorian/Julian calendar date (Meeus Eq. 7.1)."""
    y, m = year, month
    if m <= 2:
        y -= 1
        m += 12
    d = float(day) + float(ut_hours) / 24.0
    is_gregorian = year > 1582 or (year == 1582 and (month > 10 or (month == 10 and day >= 15)))
    a = y // 100
    b = (2 - a + a // 4) if is_gregorian else 0
    return math.floor(365.25 * (y + 4716)) + math.floor(30.6001 * (m + 1)) + d + b - 1524.5


def datetime_to_jd(utc_dt: datetime) -> float:
    ut_hours = (
        utc_dt.hour
        + utc_dt.minute / 60.0
        + (utc_dt.second + utc_dt.microsecond / 1_000_000.0) / 3600.0
    )
    return calendar_utc_to_jd(utc_dt.year, utc_dt.month, utc_dt.day, ut_hours)


def julian_centuries_j2000(jd: float) -> float:
    return (jd - J2000_JD) / DAYS_PER_JULIAN_CENTURY


def estimate_delta_t_seconds(year_decimal: float) -> float:
    """Offline Espenak & Meeus polynomial approximation for ΔT = TT - UT1 (seconds)."""
    y = year_decimal
    if 2005.0 <= y < 2050.0:
        t = y - 2000.0
        return 62.92 + 0.32217 * t + 0.005589 * t * t
    if 2050.0 <= y <= 2150.0:
        return -20.0 + 32.0 * ((y - 1820.0) / 100.0) ** 2 - 0.5628 * (2150.0 - y)
    if 1986.0 <= y < 2005.0:
        t = y - 2000.0
        return (
            63.86
            + 0.3345 * t
            - 0.060374 * t * t
            + 0.0017275 * t**3
            + 0.000651814 * t**4
            + 0.00002373599 * t**5
        )
    if 1961.0 <= y < 1986.0:
        t = y - 1975.0
        return 45.45 + 1.067 * t - (t * t) / 260.0 - (t**3) / 718.0
    if 1900.0 <= y < 1961.0:
        t = (y - 1900.0) / 100.0
        return -2.79 + 149.41 * t - 598.939 * t**2 + 619.66 * t**3 - 197.0 * t**4
    u = (y - 1820.0) / 100.0
    return -20.0 + 32.0 * u * u


def gmst_deg(jd_ut: float) -> float:
    """Greenwich Mean Sidereal Time in degrees [0, 360) — Meeus (1998) Eq. (12.4)."""
    t = julian_centuries_j2000(jd_ut)
    theta0 = (
        280.46061837
        + 360.98564736629 * (jd_ut - J2000_JD)
        + 0.000387933 * t * t
        - (t**3) / 38710000.0
    )
    return normalize_degrees(theta0)


def mean_obliquity_deg(t_centuries: float) -> float:
    """Mean obliquity of the ecliptic ε₀ (degrees) — Meeus (1998) Eq. (22.2) / IAU 1976."""
    arcsec = (
        23 * 3600
        + 26 * 60
        + 21.448
        - 46.815 * t_centuries
        - 0.00059 * t_centuries**2
        + 0.001813 * t_centuries**3
    )
    return arcsec * ARCSEC2DEG


def compute_nutation(t_centuries: float) -> NutationResult:
    """Nutation in longitude (Δψ) & obliquity (Δε) — Meeus Ch. 22 short series (~0.5")."""
    omega = normalize_degrees(125.04452 - 1934.136261 * t_centuries) * DEG2RAD
    l_sun = normalize_degrees(280.4665 + 36000.7698 * t_centuries) * DEG2RAD
    l_moon = normalize_degrees(218.3165 + 481267.8813 * t_centuries) * DEG2RAD

    dpsi_arcsec = (
        -17.20 * math.sin(omega)
        - 1.32 * math.sin(2.0 * l_sun)
        - 0.23 * math.sin(2.0 * l_moon)
        + 0.21 * math.sin(2.0 * omega)
    )
    deps_arcsec = (
        9.20 * math.cos(omega)
        + 0.57 * math.cos(2.0 * l_sun)
        + 0.10 * math.cos(2.0 * l_moon)
        - 0.09 * math.cos(2.0 * omega)
    )
    eps0 = mean_obliquity_deg(t_centuries)
    dpsi_deg = dpsi_arcsec * ARCSEC2DEG
    deps_deg = deps_arcsec * ARCSEC2DEG
    return NutationResult(
        delta_psi_arcsec=dpsi_arcsec,
        delta_eps_arcsec=deps_arcsec,
        delta_psi_deg=dpsi_deg,
        delta_eps_deg=deps_deg,
        mean_obliquity_deg=eps0,
        true_obliquity_deg=eps0 + deps_deg,
    )


def gast_deg(gmst_degrees: float, nutation: NutationResult) -> float:
    """Greenwich Apparent Sidereal Time = GMST + Δψ cos(ε_true) [degrees]."""
    eq_eq = nutation.delta_psi_deg * math.cos(nutation.true_obliquity_deg * DEG2RAD)
    return normalize_degrees(gmst_degrees + eq_eq)


def lst_deg(gst_degrees: float, longitude_east_deg: float) -> float:
    """Local Sidereal Time [0, 360) for East-positive geographic longitude."""
    return normalize_degrees(gst_degrees + longitude_east_deg)


def compute_time_state(
    obs_time: ObservationTime,
    observer: ObserverLocation,
    model_mode: Literal["basic", "advanced"] = "basic",
    custom_obliquity_deg: Optional[float] = None,
) -> AstronomicalTimeState:
    utc_dt = local_time_to_utc(obs_time)
    jd_utc = datetime_to_jd(utc_dt)
    year_dec = utc_dt.year + (utc_dt.month - 1 + (utc_dt.day - 1) / 30.4375) / 12.0
    dt_sec = estimate_delta_t_seconds(year_dec)
    jde_tt = jd_utc + dt_sec / 86400.0

    t_ut = julian_centuries_j2000(jd_utc)
    t_tt = julian_centuries_j2000(jde_tt)

    gmst_d = gmst_deg(jd_utc)
    gmst_h = normalize_hours(deg_to_hours(gmst_d))
    nut = compute_nutation(t_tt)
    gast_d = gast_deg(gmst_d, nut)
    gast_h = normalize_hours(deg_to_hours(gast_d))

    lmst_d = lst_deg(gmst_d, observer.longitude_deg)
    lmst_h = normalize_hours(deg_to_hours(lmst_d))
    last_d = lst_deg(gast_d, observer.longitude_deg)
    last_h = normalize_hours(deg_to_hours(last_d))

    active_lst_d = last_d if model_mode == "advanced" else lmst_d
    active_lst_h = last_h if model_mode == "advanced" else lmst_h

    if custom_obliquity_deg is not None and math.isfinite(custom_obliquity_deg):
        eps_deg = float(custom_obliquity_deg)
    else:
        eps_deg = nut.true_obliquity_deg if model_mode == "advanced" else nut.mean_obliquity_deg

    label = (
        "GAST / LAST (Meeus Eq. 12.4 + Equation of Equinoxes, UT1≈UTC)"
        if model_mode == "advanced"
        else "GMST / LMST (Meeus Eq. 12.4 / Rinto §1.3.3, UT1≈UTC)"
    )

    return AstronomicalTimeState(
        utc_dt=utc_dt,
        utc_iso=utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        jd_utc=jd_utc,
        delta_t_seconds=dt_sec,
        jde_tt=jde_tt,
        julian_centuries_ut=t_ut,
        julian_centuries_tt=t_tt,
        gmst_deg=gmst_d,
        gmst_hours=gmst_h,
        gast_deg=gast_d,
        gast_hours=gast_h,
        lmst_deg=lmst_d,
        lmst_hours=lmst_h,
        last_deg=last_d,
        last_hours=last_h,
        active_lst_deg=active_lst_d,
        active_lst_hours=active_lst_h,
        nutation=nut,
        obliquity_deg=eps_deg,
        sidereal_model_label=label,
    )
