"""Celestial Coordinate Frames, 6 Orthogonal Transformation Matrices & Advanced Corrections.

Single Source of Truth matching docs/scientific-reference-audit/FORMULA_CATALOG.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal, Optional, Tuple

import numpy as np

from kbs.core.angles import (
    ARCMIN2DEG,
    ARCSEC2RAD,
    DEG2RAD,
    RAD2DEG,
    deg_to_hours,
    deg_to_rad,
    hours_to_deg,
    normalize_angle,
    normalize_degrees,
    normalize_hours,
    wrap_signed_hours,
)
from kbs.core.matrices import Mat3, rotation_matrix, transform_vector
from kbs.core.vectors import (
    SINGULARITY_EPS,
    Vec3,
    cartesian_to_spherical,
    normalize_vector,
    spherical_to_cartesian,
    vec3,
)

CoordinateSystemId = Literal["horizon", "equatorial", "ecliptic"]
AstronomicalModelMode = Literal["basic", "advanced"]
EquatorialFrameEpoch = Literal["true_of_date", "mean_of_date", "j2000"]


@dataclass(frozen=True)
class RefractionSettings:
    enabled: bool = False
    pressure_hpa: float = 1010.0
    temperature_c: float = 10.0


@dataclass(frozen=True)
class AdvancedCorrectionOptions:
    equatorial_epoch: EquatorialFrameEpoch = "true_of_date"
    enable_aberration: bool = False
    refraction: RefractionSettings = field(default_factory=RefractionSettings)


@dataclass(frozen=True)
class HorizonCoordinates:
    altitude_deg: float
    azimuth_deg: float  # North = 0°, East = 90°
    azimuth_south_deg: float  # South = 0°, West = 90° (Meeus/Montenbruck reference)
    is_azimuth_undefined: bool
    true_altitude_deg: float
    refraction_arcmin: float


@dataclass(frozen=True)
class EquatorialCoordinates:
    ra_deg: float
    ra_hours: float
    dec_deg: float
    hour_angle_deg: float
    hour_angle_hours: float
    hour_angle_signed_hours: float
    is_ra_undefined: bool
    epoch: EquatorialFrameEpoch


@dataclass(frozen=True)
class EclipticCoordinates:
    lon_deg: float
    lat_deg: float
    is_lon_undefined: bool
    obliquity_deg: float
    equinox_label: str


# ---------------------------------------------------------------------------
# Vector Encodings (Right-Handed)
# ---------------------------------------------------------------------------


def horizon_to_vector(altitude_rad: float, azimuth_rad: float) -> Vec3:
    """Horizon (h, A from North through East) -> NWZ unit vector (+x=N, +y=W, +z=Zenith)."""
    ch = math.cos(altitude_rad)
    return vec3(ch * math.cos(azimuth_rad), -ch * math.sin(azimuth_rad), math.sin(altitude_rad))


def vector_to_horizon(v: Vec3) -> Tuple[float, float, bool]:
    """NWZ unit vector -> (altitude_rad, azimuth_rad, is_azimuth_undefined)."""
    u = normalize_vector(v)
    xy = math.hypot(float(u[0]), float(u[1]))
    alt = math.atan2(float(u[2]), xy)
    is_undef = xy < SINGULARITY_EPS
    az = 0.0 if is_undef else normalize_angle(math.atan2(-float(u[1]), float(u[0])))
    return alt, az, is_undef


def equatorial_to_vector(ra_rad: float, dec_rad: float) -> Vec3:
    return spherical_to_cartesian(ra_rad, dec_rad)


def vector_to_equatorial(v: Vec3) -> Tuple[float, float, bool]:
    ext = cartesian_to_spherical(v)
    return ext.lon_rad, ext.lat_rad, ext.is_lon_undefined


def ecliptic_to_vector(lon_rad: float, lat_rad: float) -> Vec3:
    return spherical_to_cartesian(lon_rad, lat_rad)


def vector_to_ecliptic(v: Vec3) -> Tuple[float, float, bool]:
    ext = cartesian_to_spherical(v)
    return ext.lon_rad, ext.lat_rad, ext.is_lon_undefined


# ---------------------------------------------------------------------------
# 6 Fundamental Orthogonal Matrices (det = +1)
# ---------------------------------------------------------------------------


def matrix_equatorial_to_ecliptic(obliquity_rad: float) -> Mat3:
    return rotation_matrix("x", obliquity_rad)


def matrix_ecliptic_to_equatorial(obliquity_rad: float) -> Mat3:
    return rotation_matrix("x", -obliquity_rad)


def matrix_equatorial_to_horizon(lat_rad: float, lst_rad: float) -> Mat3:
    """Orthogonal matrix (det = +1) from Equatorial (RA, Dec) to Horizon (NWZ)."""
    sp, cp = math.sin(lat_rad), math.cos(lat_rad)
    st, ct = math.sin(lst_rad), math.cos(lst_rad)
    return np.array(
        [
            [-sp * ct, -sp * st, cp],
            [st, -ct, 0.0],
            [cp * ct, cp * st, sp],
        ],
        dtype=np.float64,
    )


def matrix_horizon_to_equatorial(lat_rad: float, lst_rad: float) -> Mat3:
    return matrix_equatorial_to_horizon(lat_rad, lst_rad).T.copy()


def matrix_horizon_to_ecliptic(lat_rad: float, lst_rad: float, obliquity_rad: float) -> Mat3:
    return matrix_equatorial_to_ecliptic(obliquity_rad) @ matrix_horizon_to_equatorial(lat_rad, lst_rad)


def matrix_ecliptic_to_horizon(lat_rad: float, lst_rad: float, obliquity_rad: float) -> Mat3:
    return matrix_equatorial_to_horizon(lat_rad, lst_rad) @ matrix_ecliptic_to_equatorial(obliquity_rad)


# ---------------------------------------------------------------------------
# Direct 6-Direction Conversion Functions (Master Prompt §11)
# ---------------------------------------------------------------------------


def equatorial_to_horizon(
    ra_hours: float, dec_deg: float, lat_deg: float, lst_deg: float
) -> HorizonCoordinates:
    v_eq = equatorial_to_vector(deg_to_rad(hours_to_deg(ra_hours)), deg_to_rad(dec_deg))
    v_hor = transform_vector(matrix_equatorial_to_horizon(deg_to_rad(lat_deg), deg_to_rad(lst_deg)), v_eq)
    return build_horizon_coords(v_hor)


def horizon_to_equatorial(
    alt_deg: float, az_deg: float, lat_deg: float, lst_deg: float
) -> EquatorialCoordinates:
    v_hor = horizon_to_vector(deg_to_rad(alt_deg), deg_to_rad(az_deg))
    v_eq = transform_vector(matrix_horizon_to_equatorial(deg_to_rad(lat_deg), deg_to_rad(lst_deg)), v_hor)
    return build_equatorial_coords(v_eq, lst_deg, "mean_of_date")


def equatorial_to_ecliptic(
    ra_hours: float, dec_deg: float, obliquity_deg: float
) -> EclipticCoordinates:
    v_eq = equatorial_to_vector(deg_to_rad(hours_to_deg(ra_hours)), deg_to_rad(dec_deg))
    v_ecl = transform_vector(matrix_equatorial_to_ecliptic(deg_to_rad(obliquity_deg)), v_eq)
    return build_ecliptic_coords(v_ecl, obliquity_deg, "Mean Equinox of Date")


def ecliptic_to_equatorial(
    lon_deg: float, lat_deg: float, obliquity_deg: float, lst_deg: float = 0.0
) -> EquatorialCoordinates:
    v_ecl = ecliptic_to_vector(deg_to_rad(lon_deg), deg_to_rad(lat_deg))
    v_eq = transform_vector(matrix_ecliptic_to_equatorial(deg_to_rad(obliquity_deg)), v_ecl)
    return build_equatorial_coords(v_eq, lst_deg, "mean_of_date")


def horizon_to_ecliptic(
    alt_deg: float, az_deg: float, lat_deg: float, lst_deg: float, obliquity_deg: float
) -> EclipticCoordinates:
    v_hor = horizon_to_vector(deg_to_rad(alt_deg), deg_to_rad(az_deg))
    m = matrix_horizon_to_ecliptic(deg_to_rad(lat_deg), deg_to_rad(lst_deg), deg_to_rad(obliquity_deg))
    return build_ecliptic_coords(transform_vector(m, v_hor), obliquity_deg, "Mean Equinox of Date")


def ecliptic_to_horizon(
    lon_deg: float, lat_ecl_deg: float, obs_lat_deg: float, lst_deg: float, obliquity_deg: float
) -> HorizonCoordinates:
    v_ecl = ecliptic_to_vector(deg_to_rad(lon_deg), deg_to_rad(lat_ecl_deg))
    m = matrix_ecliptic_to_horizon(deg_to_rad(obs_lat_deg), deg_to_rad(lst_deg), deg_to_rad(obliquity_deg))
    return build_horizon_coords(transform_vector(m, v_ecl))


# ---------------------------------------------------------------------------
# Advanced Corrections: Precession, Nutation, Aberration, Refraction
# ---------------------------------------------------------------------------


def precession_matrix_j2000_to_date(t_centuries: float) -> Mat3:
    """IAU 1976 / Lieske precession matrix J2000.0 -> Mean of Date (Meeus Ch. 21)."""
    t = t_centuries
    zeta = (2306.2181 * t + 0.30188 * t**2 + 0.017998 * t**3) * ARCSEC2RAD
    z = (2306.2181 * t + 1.09468 * t**2 + 0.018203 * t**3) * ARCSEC2RAD
    theta = (2004.3109 * t - 0.42665 * t**2 - 0.041833 * t**3) * ARCSEC2RAD
    return rotation_matrix("z", -z) @ rotation_matrix("y", theta) @ rotation_matrix("z", -zeta)


def nutation_matrix(mean_obliq_rad: float, delta_psi_rad: float, true_obliq_rad: float) -> Mat3:
    """Nutation matrix Mean of Date -> True of Date (Montenbruck §1.4.2.2)."""
    return (
        rotation_matrix("x", -true_obliq_rad)
        @ rotation_matrix("z", -delta_psi_rad)
        @ rotation_matrix("x", mean_obliq_rad)
    )


def apply_annual_aberration(v_eq: Vec3, t_centuries: float, inverse: bool = False) -> Vec3:
    """Annual stellar aberration (κ = 20.49552", Meeus Ch. 23, Astropy-verified sign)."""
    kappa = 20.49552 * ARCSEC2RAD
    l_sun = normalize_degrees(280.46646 + 36000.76983 * t_centuries) * DEG2RAD
    eps = (23.439291 - 0.013004 * t_centuries) * DEG2RAD
    sign = -1.0 if inverse else 1.0
    dv = vec3(
        sign * kappa * math.sin(l_sun),
        sign * kappa * -math.cos(l_sun) * math.cos(eps),
        sign * kappa * -math.cos(l_sun) * math.sin(eps),
    )
    return normalize_vector(v_eq + dv)


def refraction_true_to_apparent_arcmin(
    true_alt_deg: float, pressure_hpa: float = 1010.0, temp_c: float = 10.0
) -> float:
    """Saemundsson atmospheric refraction (arcmin) — Meeus Ch. 16 Eq. (16.4)."""
    if true_alt_deg < -1.5:
        return 0.0
    h = max(true_alt_deg, -1.0)
    arg_deg = h + 10.3 / (h + 5.11)
    r = max(0.0, (1.02 / math.tan(arg_deg * DEG2RAD)) * (pressure_hpa / 1010.0) * (283.0 / (273.0 + temp_c)))
    if true_alt_deg < -1.0:
        r *= (true_alt_deg + 1.5) / 0.5
    return r


def refraction_apparent_to_true_arcmin(
    apparent_alt_deg: float, pressure_hpa: float = 1010.0, temp_c: float = 10.0
) -> float:
    """Bennett inverse atmospheric refraction (arcmin) — Meeus Ch. 16 Eq. (16.3)."""
    if apparent_alt_deg < -1.5:
        return 0.0
    h = max(apparent_alt_deg, -1.0)
    arg_deg = h + 7.31 / (h + 4.4)
    r = max(0.0, (1.0 / math.tan(arg_deg * DEG2RAD)) * (pressure_hpa / 1010.0) * (283.0 / (273.0 + temp_c)))
    if apparent_alt_deg < -1.0:
        r *= (apparent_alt_deg + 1.5) / 0.5
    return r


def transform_equatorial_epoch(
    v_eq: Vec3,
    from_epoch: EquatorialFrameEpoch,
    to_epoch: EquatorialFrameEpoch,
    t_centuries: float,
    mean_obliq_rad: float,
    delta_psi_rad: float,
    true_obliq_rad: float,
) -> Vec3:
    if from_epoch == to_epoch:
        return normalize_vector(v_eq)
    p_mat = precession_matrix_j2000_to_date(t_centuries)
    n_mat = nutation_matrix(mean_obliq_rad, delta_psi_rad, true_obliq_rad)

    v_mod = v_eq
    if from_epoch == "j2000":
        v_mod = transform_vector(p_mat, v_eq)
    elif from_epoch == "true_of_date":
        v_mod = transform_vector(n_mat.T, v_eq)

    if to_epoch == "mean_of_date":
        return normalize_vector(v_mod)
    if to_epoch == "j2000":
        return normalize_vector(transform_vector(p_mat.T, v_mod))
    return normalize_vector(transform_vector(n_mat, v_mod))


# ---------------------------------------------------------------------------
# Coordinate Builders
# ---------------------------------------------------------------------------


def build_horizon_coords(
    v_hor_geom: Vec3, refraction: Optional[RefractionSettings] = None
) -> HorizonCoordinates:
    alt_rad, az_rad, is_undef = vector_to_horizon(v_hor_geom)
    true_alt = alt_rad * RAD2DEG
    refr_am = (
        refraction_true_to_apparent_arcmin(true_alt, refraction.pressure_hpa, refraction.temperature_c)
        if refraction and refraction.enabled
        else 0.0
    )
    app_alt = max(-90.0, min(90.0, true_alt + refr_am * ARCMIN2DEG))
    az_deg = 0.0 if is_undef else normalize_degrees(az_rad * RAD2DEG)
    az_south = 0.0 if is_undef else normalize_degrees(az_deg + 180.0)
    return HorizonCoordinates(
        altitude_deg=app_alt,
        azimuth_deg=az_deg,
        azimuth_south_deg=az_south,
        is_azimuth_undefined=is_undef,
        true_altitude_deg=true_alt,
        refraction_arcmin=refr_am,
    )


def build_equatorial_coords(
    v_eq: Vec3, lst_deg_val: float, epoch: EquatorialFrameEpoch
) -> EquatorialCoordinates:
    ra_rad, dec_rad, is_undef = vector_to_equatorial(v_eq)
    ra_deg = 0.0 if is_undef else normalize_degrees(ra_rad * RAD2DEG)
    ra_hrs = 0.0 if is_undef else normalize_hours(deg_to_hours(ra_deg))
    dec_deg = dec_rad * RAD2DEG
    ha_deg = 0.0 if is_undef else normalize_degrees(lst_deg_val - ra_deg)
    ha_hrs = 0.0 if is_undef else normalize_hours(deg_to_hours(ha_deg))
    ha_signed = 0.0 if is_undef else wrap_signed_hours(ha_hrs)
    return EquatorialCoordinates(
        ra_deg=ra_deg,
        ra_hours=ra_hrs,
        dec_deg=dec_deg,
        hour_angle_deg=ha_deg,
        hour_angle_hours=ha_hrs,
        hour_angle_signed_hours=ha_signed,
        is_ra_undefined=is_undef,
        epoch=epoch,
    )


def build_ecliptic_coords(
    v_ecl: Vec3, obliquity_deg: float, equinox_label: str
) -> EclipticCoordinates:
    lon_rad, lat_rad, is_undef = vector_to_ecliptic(v_ecl)
    return EclipticCoordinates(
        lon_deg=0.0 if is_undef else normalize_degrees(lon_rad * RAD2DEG),
        lat_deg=lat_rad * RAD2DEG,
        is_lon_undefined=is_undef,
        obliquity_deg=obliquity_deg,
        equinox_label=equinox_label,
    )
