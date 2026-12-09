"""Spherical Geometry & Geometric Measurement Laboratory Engine (NumPy)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Tuple

import numpy as np
from numpy.typing import NDArray

from kbs.core.angles import RAD2ARCSEC, RAD2DEG, deg_to_rad, format_dms
from kbs.core.coordinates import (
    EclipticCoordinates,
    EquatorialCoordinates,
    HorizonCoordinates,
    build_ecliptic_coords,
    build_equatorial_coords,
    build_horizon_coords,
)
from kbs.core.matrices import Mat3, transform_vector
from kbs.core.vectors import (
    Vec3,
    angular_separation,
    normalize_vector,
    plane_dihedral_angle,
    slerp_unit,
    vec3,
)


@dataclass(frozen=True)
class MeasurementPoint:
    point_id: str
    label: str
    v_horizon: Vec3
    v_equatorial: Vec3
    v_ecliptic: Vec3
    horizon: HorizonCoordinates
    equatorial: EquatorialCoordinates
    ecliptic: EclipticCoordinates


@dataclass(frozen=True)
class SphericalMeasurementRecord:
    record_id: str
    timestamp_iso: str
    point_a: MeasurementPoint
    point_b: MeasurementPoint
    separation_rad: float
    separation_deg: float
    separation_arcmin: float
    separation_arcsec: float
    dot_product: float
    cross_norm: float
    delta_alt_deg: float
    delta_az_deg: float
    delta_ra_hours: float
    delta_dec_deg: float
    delta_ecl_lon_deg: float
    delta_ecl_lat_deg: float
    formula_mathtext: str
    substitution_mathtext: str


@dataclass(frozen=True)
class PlaneAnglesSummary:
    horizon_vs_equator_deg: float
    equator_vs_ecliptic_deg: float
    horizon_vs_ecliptic_deg: float


@dataclass(frozen=True)
class AstronomicalTriangleInfo:
    co_latitude_deg: float
    zenith_distance_deg: float
    polar_distance_deg: float
    elevated_pole: str
    parallactic_angle_deg: float


def sample_great_circle_arc(u: Vec3, v: Vec3, segments: int = 64) -> NDArray[np.float64]:
    """Sample points (N, 3) along shortest great-circle arc from u to v on unit sphere."""
    pts = [slerp_unit(u, v, i / segments) for i in range(segments + 1)]
    return np.vstack(pts)


def sample_great_circle(axis: Vec3, segments: int = 96) -> NDArray[np.float64]:
    """Sample a full great circle perpendicular to unit `axis`."""
    return sample_small_circle(axis, 0.0, segments)


def sample_small_circle(axis: Vec3, lat_rad: float, segments: int = 96) -> NDArray[np.float64]:
    """Sample a full small circle (or great circle when lat_rad == 0) around unit `axis`."""
    n = normalize_vector(axis)
    ref = vec3(0.0, 0.0, 1.0) if abs(float(n[2])) < 0.9 else vec3(1.0, 0.0, 0.0)
    u = normalize_vector(np.cross(ref, n))
    v = np.cross(n, u)
    c_lat = math.cos(lat_rad)
    s_lat = math.sin(lat_rad)
    thetas = np.linspace(0.0, 2.0 * math.pi, segments + 1)
    cos_t = np.cos(thetas)[:, None]
    sin_t = np.sin(thetas)[:, None]
    return c_lat * (cos_t * u[None, :] + sin_t * v[None, :]) + s_lat * n[None, :]


def create_measurement_point(
    point_id: str,
    label: str,
    v_hor: Vec3,
    m_eq_to_hor: Mat3,
    m_ecl_to_hor: Mat3,
    lst_deg: float,
    obliquity_deg: float,
) -> MeasurementPoint:
    vh = normalize_vector(v_hor)
    veq = normalize_vector(transform_vector(m_eq_to_hor.T, vh))
    vecl = normalize_vector(transform_vector(m_ecl_to_hor.T, vh))
    return MeasurementPoint(
        point_id=point_id,
        label=label,
        v_horizon=vh,
        v_equatorial=veq,
        v_ecliptic=vecl,
        horizon=build_horizon_coords(vh),
        equatorial=build_equatorial_coords(veq, lst_deg, "mean_of_date"),
        ecliptic=build_ecliptic_coords(vecl, obliquity_deg, "Of Date"),
    )


def _wrap_diff(a: float, b: float, period: float) -> float:
    d = math.fmod(b - a, period)
    if d > period / 2.0:
        d -= period
    if d < -period / 2.0:
        d += period
    return d


def measure_spherical_separation(
    pt_a: MeasurementPoint, pt_b: MeasurementPoint, record_id: str = ""
) -> SphericalMeasurementRecord:
    u = normalize_vector(pt_a.v_horizon)
    v = normalize_vector(pt_b.v_horizon)
    dot_val = float(np.dot(u, v))
    cross_norm = float(np.linalg.norm(np.cross(u, v)))
    sep_rad = angular_separation(u, v)
    sep_deg = sep_rad * RAD2DEG
    return SphericalMeasurementRecord(
        record_id=record_id or f"meas-{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        timestamp_iso=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        point_a=pt_a,
        point_b=pt_b,
        separation_rad=sep_rad,
        separation_deg=sep_deg,
        separation_arcmin=sep_deg * 60.0,
        separation_arcsec=sep_rad * RAD2ARCSEC,
        dot_product=dot_val,
        cross_norm=cross_norm,
        delta_alt_deg=pt_b.horizon.true_altitude_deg - pt_a.horizon.true_altitude_deg,
        delta_az_deg=_wrap_diff(pt_a.horizon.azimuth_deg, pt_b.horizon.azimuth_deg, 360.0),
        delta_ra_hours=_wrap_diff(pt_a.equatorial.ra_hours, pt_b.equatorial.ra_hours, 24.0),
        delta_dec_deg=pt_b.equatorial.dec_deg - pt_a.equatorial.dec_deg,
        delta_ecl_lon_deg=_wrap_diff(pt_a.ecliptic.lon_deg, pt_b.ecliptic.lon_deg, 360.0),
        delta_ecl_lat_deg=pt_b.ecliptic.lat_deg - pt_a.ecliptic.lat_deg,
        formula_mathtext=r"$\theta = \mathrm{atan2}(\|\hat{\mathbf{u}}\times\hat{\mathbf{v}}\|,\; \hat{\mathbf{u}}\cdot\hat{\mathbf{v}})$",
        substitution_mathtext=rf"$\hat{{\mathbf{{u}}}}\cdot\hat{{\mathbf{{v}}}}={dot_val:.5f},\; \|\hat{{\mathbf{{u}}}}\times\hat{{\mathbf{{v}}}}\|={cross_norm:.5f} \Rightarrow \theta = {sep_deg:.4f}^\circ\; ({format_dms(sep_deg, 1)})$",
    )


def compute_plane_angles(m_eq_to_hor: Mat3, m_ecl_to_hor: Mat3) -> PlaneAnglesSummary:
    n_hor = vec3(0.0, 0.0, 1.0)
    n_eq = normalize_vector(transform_vector(m_eq_to_hor, n_hor))
    n_ecl = normalize_vector(transform_vector(m_ecl_to_hor, n_hor))
    return PlaneAnglesSummary(
        horizon_vs_equator_deg=plane_dihedral_angle(n_hor, n_eq) * RAD2DEG,
        equator_vs_ecliptic_deg=plane_dihedral_angle(n_eq, n_ecl) * RAD2DEG,
        horizon_vs_ecliptic_deg=plane_dihedral_angle(n_hor, n_ecl) * RAD2DEG,
    )


def solve_astronomical_triangle(
    latitude_deg: float, hor: HorizonCoordinates, eq: EquatorialCoordinates
) -> AstronomicalTriangleInfo:
    elev_pole = "NCP" if latitude_deg >= 0 else "SCP"
    co_lat = 90.0 - abs(latitude_deg)
    z_dist = 90.0 - hor.true_altitude_deg
    p_dist = (90.0 - eq.dec_deg) if elev_pole == "NCP" else (90.0 + eq.dec_deg)
    phi = deg_to_rad(latitude_deg)
    dec = deg_to_rad(eq.dec_deg)
    ha = deg_to_rad(eq.hour_angle_deg)
    q = math.atan2(math.sin(ha), math.tan(phi) * math.cos(dec) - math.sin(dec) * math.cos(ha))
    return AstronomicalTriangleInfo(
        co_latitude_deg=co_lat,
        zenith_distance_deg=z_dist,
        polar_distance_deg=p_dist,
        elevated_pole=elev_pole,
        parallactic_angle_deg=q * RAD2DEG,
    )


def compute_small_circle_geometry(lat_deg: float, delta_lon_deg: float) -> Tuple[float, float, float]:
    r = math.cos(deg_to_rad(lat_deg))
    arc_deg = abs(delta_lon_deg) * r
    return r, arc_deg, deg_to_rad(arc_deg)
