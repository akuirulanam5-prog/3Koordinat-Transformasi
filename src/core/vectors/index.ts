/**
 * 3D Euclidean & Spherical Unit-Vector operations.
 *
 * Single Source of Truth for mathematical vectors and their right-handed
 * mapping into Three.js Y-up space:
 *   toThreeCoords([x, y, z]) = [-y, z, x]  (orthogonal matrix, det = +1).
 *
 * References: Montenbruck §1.3; Green Ch. 1; COORDINATE_CONVENTIONS.md §3.
 */

import { clampUnit, normalizeRadians } from '../angles';

export type Vec3 = readonly [number, number, number];

export const SINGULARITY_EPS = 1e-12;

export function vec3(x: number, y: number, z: number): Vec3 {
  return [x, y, z] as const;
}

export function vecNorm(v: Vec3): number {
  return Math.hypot(v[0], v[1], v[2]);
}

export function vecNormalize(v: Vec3): Vec3 {
  const n = vecNorm(v);
  if (n < 1e-15) {
    throw new Error('Tidak dapat menormalisasi vektor nol.');
  }
  return [v[0] / n, v[1] / n, v[2] / n] as const;
}

export function vecDot(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

export function vecCross(a: Vec3, b: Vec3): Vec3 {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ] as const;
}

export function vecAdd(a: Vec3, b: Vec3): Vec3 {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]] as const;
}

export function vecSub(a: Vec3, b: Vec3): Vec3 {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]] as const;
}

export function vecScale(v: Vec3, s: number): Vec3 {
  return [v[0] * s, v[1] * s, v[2] * s] as const;
}

export function vecNeg(v: Vec3): Vec3 {
  return [-v[0], -v[1], -v[2]] as const;
}

/**
 * Numerically stable angular separation between two vectors (radians in [0, π]).
 * Uses atan2(||u × v||, u · v) to avoid precision loss near 0° and 180°.
 */
export function angularSeparationRad(u: Vec3, v: Vec3): number {
  const un = vecNormalize(u);
  const vn = vecNormalize(v);
  const crossNorm = vecNorm(vecCross(un, vn));
  const dot = vecDot(un, vn);
  return Math.atan2(crossNorm, dot);
}

/**
 * Acute dihedral angle between two planes defined by their normal vectors (radians in [0, π/2]).
 */
export function planeDihedralAngleRad(n1: Vec3, n2: Vec3): number {
  const u1 = vecNormalize(n1);
  const u2 = vecNormalize(n2);
  const crossNorm = vecNorm(vecCross(u1, u2));
  const absDot = Math.abs(vecDot(u1, u2));
  return Math.atan2(crossNorm, absDot);
}

/**
 * Convert standard spherical angles (lon, lat in radians) to a unit Cartesian vector:
 *   r = [cos(lat)cos(lon), cos(lat)sin(lon), sin(lat)]
 */
export function sphericalToCartesian(lonRad: number, latRad: number): Vec3 {
  const cosLat = Math.cos(latRad);
  return [
    cosLat * Math.cos(lonRad),
    cosLat * Math.sin(lonRad),
    Math.sin(latRad),
  ] as const;
}

export interface SphericalExtraction {
  lonRad: number;
  latRad: number;
  isLonUndefined: boolean;
  xyRadius: number;
}

/**
 * Extract spherical angles (lon in [0, 2π), lat in [-π/2, +π/2]) from a vector,
 * explicitly flagging polar singularities where sqrt(x² + y²) < SINGULARITY_EPS.
 */
export function cartesianToSpherical(v: Vec3): SphericalExtraction {
  const u = vecNormalize(v);
  const xyRadius = Math.hypot(u[0], u[1]);
  const latRad = Math.atan2(u[2], xyRadius);
  const isLonUndefined = xyRadius < SINGULARITY_EPS;
  const lonRad = isLonUndefined ? 0 : normalizeRadians(Math.atan2(u[1], u[0]));
  return { lonRad, latRad, isLonUndefined, xyRadius };
}

/**
 * Spherical linear interpolation (SLERP) between two unit vectors for great-circle arcs.
 */
export function slerpUnit(u: Vec3, v: Vec3, t: number): Vec3 {
  const un = vecNormalize(u);
  const vn = vecNormalize(v);
  const omega = angularSeparationRad(un, vn);
  if (omega < 1e-10) {
    return un;
  }
  if (Math.PI - omega < 1e-7) {
    // Antipodal fallback: pick an arbitrary orthogonal axis
    const fallback: Vec3 = Math.abs(un[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
    const perp = vecNormalize(vecCross(un, fallback));
    const angle = Math.PI * t;
    return vecAdd(vecScale(un, Math.cos(angle)), vecScale(perp, Math.sin(angle)));
  }
  const sinOmega = Math.sin(omega);
  const w1 = Math.sin((1 - t) * omega) / sinOmega;
  const w2 = Math.sin(t * omega) / sinOmega;
  return vecNormalize([
    w1 * un[0] + w2 * vn[0],
    w1 * un[1] + w2 * vn[1],
    w1 * un[2] + w2 * vn[2],
  ]);
}

/**
 * Canonical right-handed mapping from mathematical astronomical vector (x, y, z)
 * into Three.js Y-up coordinates (X, Y, Z):
 *   (x, y, z) -> (-y, z, -x)
 *
 * Matrix P_three = [[0, -1, 0], [0, 0, 1], [-1, 0, 0]] has det = +1 and P^T P = I
 * (proper rotation in SO(3), zero mirror reflection!).
 * - Horizon NWZ (+x=N, +y=W, +z=Zenith) -> Three (+X=E, +Y=Zenith, -Z=N, +Z=S)
 *   Looking down from Zenith: N is up, E is right, S is down, W is left (clockwise Azimuth!).
 * - Equatorial (+x=Υ, +y=RA6h, +z=NCP)  -> Three (-Z=Υ, -X=RA6h, +Y=NCP)
 *   Looking down from NCP: RA increases counter-clockwise (prograde!).
 * - Ecliptic (+x=Υ, +y=λ90°, +z=NEP)    -> Three (-Z=Υ, -X=λ90°, +Y=NEP)
 */
export function toThreeCoords(v: Vec3): Vec3 {
  return [-v[1], v[2], -v[0]] as const;
}

/** Exact inverse of toThreeCoords: (X, Y, Z) -> (-Z, -X, Y). */
export function fromThreeCoords(t: Vec3): Vec3 {
  return [-t[2], -t[0], t[1]] as const;
}

export function safeAsin(x: number): number {
  return Math.asin(clampUnit(x));
}
