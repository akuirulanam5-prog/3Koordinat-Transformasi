"""3D Euclidean & Spherical Unit-Vector operations using NumPy.

All celestial coordinate frames use right-handed unit vectors in R^3:
  - Horizon NWZ:    +x = North, +y = West, +z = Zenith
  - Equatorial:     +x = Vernal Equinox (Υ), +y = RA 6h, +z = NCP
  - Ecliptic:       +x = Vernal Equinox (Υ), +y = λ 90°, +z = NEP

Because VTK/PyVista natively supports right-handed Z-up 3D space, vectors map
directly to 3D scene coordinates without mirror reflection.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Tuple

import numpy as np
from numpy.typing import NDArray

from kbs.core.angles import normalize_angle

Vec3 = NDArray[np.float64]
SINGULARITY_EPS: float = 1e-12


@dataclass(frozen=True)
class SphericalExtraction:
    lon_rad: float
    lat_rad: float
    is_lon_undefined: bool
    xy_radius: float


def vec3(x: float, y: float, z: float) -> Vec3:
    return np.array([float(x), float(y), float(z)], dtype=np.float64)


def normalize_vector(v: Vec3) -> Vec3:
    """Return unit-length copy of 3D vector `v`."""
    arr = np.asarray(v, dtype=np.float64).reshape(3)
    norm = float(np.linalg.norm(arr))
    if norm < 1e-15:
        raise ValueError("Tidak dapat menormalisasi vektor nol.")
    return arr / norm


def spherical_to_cartesian(lon_rad: float, lat_rad: float) -> Vec3:
    """Convert spherical angles (lon, lat in radians) to unit Cartesian vector."""
    cos_lat = math.cos(lat_rad)
    return vec3(
        cos_lat * math.cos(lon_rad),
        cos_lat * math.sin(lon_rad),
        math.sin(lat_rad),
    )


def cartesian_to_spherical(v: Vec3) -> SphericalExtraction:
    """Extract (lon in [0, 2π), lat in [-π/2, +π/2]) with explicit polar singularity detection."""
    u = normalize_vector(v)
    xy = math.hypot(float(u[0]), float(u[1]))
    lat_rad = math.atan2(float(u[2]), xy)
    is_undef = xy < SINGULARITY_EPS
    lon_rad = 0.0 if is_undef else normalize_angle(math.atan2(float(u[1]), float(u[0])))
    return SphericalExtraction(
        lon_rad=lon_rad,
        lat_rad=lat_rad,
        is_lon_undefined=is_undef,
        xy_radius=xy,
    )


def angular_separation(u: Vec3, v: Vec3) -> float:
    """Numerically stable angular separation between two vectors in radians [0, π].

    Uses atan2(||u × v||, u · v) to avoid precision loss near 0° and 180°.
    """
    un = normalize_vector(u)
    vn = normalize_vector(v)
    cross_norm = float(np.linalg.norm(np.cross(un, vn)))
    dot_val = float(np.dot(un, vn))
    return math.atan2(cross_norm, dot_val)


def plane_dihedral_angle(n1: Vec3, n2: Vec3) -> float:
    """Acute dihedral angle between two planes defined by normals n1, n2 (radians in [0, π/2])."""
    u1 = normalize_vector(n1)
    u2 = normalize_vector(n2)
    cross_norm = float(np.linalg.norm(np.cross(u1, u2)))
    abs_dot = abs(float(np.dot(u1, u2)))
    return math.atan2(cross_norm, abs_dot)


def slerp_unit(u: Vec3, v: Vec3, t: float) -> Vec3:
    """Spherical linear interpolation between unit vectors u and v for t in [0, 1]."""
    un = normalize_vector(u)
    vn = normalize_vector(v)
    omega = angular_separation(un, vn)
    if omega < 1e-10:
        return un.copy()
    if math.pi - omega < 1e-7:
        fallback = vec3(0.0, 0.0, 1.0) if abs(float(un[2])) < 0.9 else vec3(1.0, 0.0, 0.0)
        perp = normalize_vector(np.cross(un, fallback))
        ang = math.pi * t
        return normalize_vector(math.cos(ang) * un + math.sin(ang) * perp)
    sin_o = math.sin(omega)
    w1 = math.sin((1.0 - t) * omega) / sin_o
    w2 = math.sin(t * omega) / sin_o
    return normalize_vector(w1 * un + w2 * vn)


def vec_tuple(v: Vec3) -> Tuple[float, float, float]:
    return (float(v[0]), float(v[1]), float(v[2]))
