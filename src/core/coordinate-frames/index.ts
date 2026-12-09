/**
 * Celestial Coordinate Frames & Fundamental Orthogonal Transformations.
 *
 * Single Source of Truth for:
 * - Horizon (h, A) <-> Unit Vector (NWZ right-handed: +x=N, +y=W, +z=Z)
 * - Equatorial (α, δ) <-> Unit Vector (+x=Υ, +y=RA 6h, +z=NCP)
 * - Ecliptic (λ, β) <-> Unit Vector (+x=Υ, +y=λ 90°, +z=NEP)
 * - All 6 orthogonal 3x3 transformation matrices (det = +1)
 * - Advanced Astronomical Model corrections:
 *     - Precession (IAU 1976 / Lieske, Meeus Ch. 21)
 *     - Nutation (IAU 1980 short series, Montenbruck §1.4.2.2)
 *     - Annual Aberration (Meeus Ch. 23)
 *     - Atmospheric Refraction (Saemundsson & Bennett, Meeus Ch. 16 — default OFF)
 *
 * References: FORMULA_CATALOG.md, COORDINATE_CONVENTIONS.md.
 */

import {
  ARCSEC2RAD,
  ARCMIN2DEG,
  DEG2RAD,
  RAD2DEG,
  degToHours,
  normalizeDegrees,
  normalizeHours,
  normalizeRadians,
  wrapSignedDegrees,
  wrapSignedHours,
} from '../angles';
import {
  Mat3,
  mat3Mul,
  mat3MulVec,
  mat3Rx,
  mat3Ry,
  mat3Rz,
  mat3Transpose,
} from '../matrices';
import {
  SINGULARITY_EPS,
  Vec3,
  cartesianToSpherical,
  sphericalToCartesian,
  vecNormalize,
} from '../vectors';

export type CoordinateSystemId = 'horizon' | 'equatorial' | 'ecliptic';
export type AstronomicalModelMode = 'basic' | 'advanced';
export type EquatorialFrameEpoch = 'true_of_date' | 'mean_of_date' | 'j2000';

export interface RefractionSettings {
  enabled: boolean;
  pressureHpa: number; // default 1010 hPa
  temperatureC: number; // default 10 °C
}

export interface AdvancedCorrectionOptions {
  equatorialEpoch: EquatorialFrameEpoch;
  enableAberration: boolean;
  refraction: RefractionSettings;
}

export interface HorizonCoordinates {
  altitudeDeg: number; // h in [-90, +90]
  azimuthDeg: number; // A from North through East [0, 360)
  azimuthSouthDeg: number; // As from South through West (Meeus/Montenbruck reference)
  isAzimuthUndefined: boolean; // true at Zenith or Nadir
  trueAltitudeDeg: number; // geometric altitude without refraction
  refractionArcmin: number; // applied refraction (0 when disabled)
}

export interface EquatorialCoordinates {
  raDeg: number; // α in [0, 360)
  raHours: number; // α in [0, 24)
  decDeg: number; // δ in [-90, +90]
  hourAngleDeg: number; // H in [0, 360)
  hourAngleHours: number; // H in [0, 24)
  hourAngleSignedHours: number; // H in [-12, +12)
  isRaUndefined: boolean; // true at NCP / SCP
  epoch: EquatorialFrameEpoch;
}

export interface EclipticCoordinates {
  lonDeg: number; // λ in [0, 360)
  latDeg: number; // β in [-90, +90]
  isLonUndefined: boolean; // true at NEP / SEP
  obliquityDeg: number;
  equinoxLabel: string;
}

// ---------------------------------------------------------------------------
// Spherical <-> Cartesian Vector Encodings (Single Source of Truth)
// ---------------------------------------------------------------------------

/**
 * Horizon (h, A) -> Unit vector in right-handed NWZ frame (+x=N, +y=W, +z=Zenith).
 * Azimuth A is measured from North (0°) clockwise through East (90°), South (180°), West (270°).
 *   r_hor = [cos(h)cos(A), -cos(h)sin(A), sin(h)]
 */
export function horizonToVector(altitudeRad: number, azimuthRad: number): Vec3 {
  const cosH = Math.cos(altitudeRad);
  return [
    cosH * Math.cos(azimuthRad),
    -cosH * Math.sin(azimuthRad),
    Math.sin(altitudeRad),
  ] as const;
}

/**
 * Unit vector in NWZ frame -> Horizon (h, A) in radians, with zenith/nadir singularity check.
 */
export function vectorToHorizon(v: Vec3): {
  altitudeRad: number;
  azimuthRad: number;
  isAzimuthUndefined: boolean;
} {
  const u = vecNormalize(v);
  const xy = Math.hypot(u[0], u[1]);
  const altitudeRad = Math.atan2(u[2], xy);
  const isAzimuthUndefined = xy < SINGULARITY_EPS;
  // Since x = cos(h)cos(A) and y = -cos(h)sin(A), sin(A) ~ -y, cos(A) ~ x
  const azimuthRad = isAzimuthUndefined ? 0 : normalizeRadians(Math.atan2(-u[1], u[0]));
  return { altitudeRad, azimuthRad, isAzimuthUndefined };
}

/**
 * Equatorial (α, δ) -> Unit vector (+x=Υ, +y=RA 6h, +z=NCP).
 */
export function equatorialToVector(raRad: number, decRad: number): Vec3 {
  return sphericalToCartesian(raRad, decRad);
}

/**
 * Unit vector -> Equatorial (α, δ) in radians, with NCP/SCP singularity check.
 */
export function vectorToEquatorial(v: Vec3): {
  raRad: number;
  decRad: number;
  isRaUndefined: boolean;
} {
  const { lonRad, latRad, isLonUndefined } = cartesianToSpherical(v);
  return { raRad: lonRad, decRad: latRad, isRaUndefined: isLonUndefined };
}

/**
 * Ecliptic (λ, β) -> Unit vector (+x=Υ, +y=λ 90°, +z=NEP).
 */
export function eclipticToVector(lonRad: number, latRad: number): Vec3 {
  return sphericalToCartesian(lonRad, latRad);
}

/**
 * Unit vector -> Ecliptic (λ, β) in radians, with NEP/SEP singularity check.
 */
export function vectorToEcliptic(v: Vec3): {
  lonRad: number;
  latRad: number;
  isLonUndefined: boolean;
} {
  const { lonRad, latRad, isLonUndefined } = cartesianToSpherical(v);
  return { lonRad, latRad, isLonUndefined };
}

// ---------------------------------------------------------------------------
// 6 Fundamental Orthogonal Transformation Matrices (det = +1)
// ---------------------------------------------------------------------------

/** Equatorial -> Ecliptic: Rx(+ε). Reference: Meeus Eq. (13.1)-(13.2), Montenbruck §1.3.3. */
export function matrixEquatorialToEcliptic(obliquityRad: number): Mat3 {
  return mat3Rx(obliquityRad);
}

/** Ecliptic -> Equatorial: Rx(-ε) = Rx(+ε)^T. Reference: Meeus Eq. (13.3)-(13.4). */
export function matrixEclipticToEquatorial(obliquityRad: number): Mat3 {
  return mat3Rx(-obliquityRad);
}

/**
 * Equatorial (RA, Dec) -> Horizon (NWZ: +x=N, +y=W, +z=Z).
 * Derived cleanly from:
 *   r_hor_x (North) = -sin(φ)cos(δ)cos(H) + cos(φ)sin(δ)
 *   r_hor_y (West)  = +cos(δ)sin(H)
 *   r_hor_z (Zenith)=  cos(φ)cos(δ)cos(H) + sin(φ)sin(δ)
 * with H = θ - α (θ = LST).
 *
 * Orthogonal matrix with det = +1. Verified symbolically with SymPy.
 */
export function matrixEquatorialToHorizon(latRad: number, lstRad: number): Mat3 {
  const sp = Math.sin(latRad);
  const cp = Math.cos(latRad);
  const st = Math.sin(lstRad);
  const ct = Math.cos(lstRad);
  return [
    [-sp * ct, -sp * st, cp],
    [st, -ct, 0],
    [cp * ct, cp * st, sp],
  ];
}

/** Horizon (NWZ) -> Equatorial (RA, Dec): M_eq_to_hor^T. */
export function matrixHorizonToEquatorial(latRad: number, lstRad: number): Mat3 {
  return mat3Transpose(matrixEquatorialToHorizon(latRad, lstRad));
}

/** Horizon -> Ecliptic: Rx(+ε) * M_hor_to_eq. */
export function matrixHorizonToEcliptic(
  latRad: number,
  lstRad: number,
  obliquityRad: number,
): Mat3 {
  return mat3Mul(
    matrixEquatorialToEcliptic(obliquityRad),
    matrixHorizonToEquatorial(latRad, lstRad),
  );
}

/** Ecliptic -> Horizon: M_eq_to_hor * Rx(-ε) = M_hor_to_ecl^T. */
export function matrixEclipticToHorizon(
  latRad: number,
  lstRad: number,
  obliquityRad: number,
): Mat3 {
  return mat3Mul(
    matrixEquatorialToHorizon(latRad, lstRad),
    matrixEclipticToEquatorial(obliquityRad),
  );
}

// ---------------------------------------------------------------------------
// Advanced Astronomical Model: Precession, Nutation, Aberration, Refraction
// ---------------------------------------------------------------------------

/**
 * Equatorial Precession Matrix from J2000.0 to Mean of Date (IAU 1976 / Lieske).
 * Reference: Meeus (1998) Ch. 21 Eq. (21.2)-(21.4); Montenbruck §1.4.1.5; Green §9.6.
 */
export function precessionMatrixJ2000ToDate(T: number): Mat3 {
  const zeta = (2306.2181 * T + 0.30188 * T * T + 0.017998 * T * T * T) * ARCSEC2RAD;
  const z = (2306.2181 * T + 1.09468 * T * T + 0.018203 * T * T * T) * ARCSEC2RAD;
  const theta = (2004.3109 * T - 0.42665 * T * T - 0.041833 * T * T * T) * ARCSEC2RAD;
  // P = Rz(-z) * Ry(+theta) * Rz(-zeta)
  return mat3Mul(mat3Rz(-z), mat3Mul(mat3Ry(theta), mat3Rz(-zeta)));
}

/**
 * Nutation Matrix from Mean of Date to True of Date.
 * Reference: Montenbruck §1.4.2.2, p. 22; Green §9.8.
 */
export function nutationMatrix(
  meanObliquityRad: number,
  deltaPsiRad: number,
  trueObliquityRad: number,
): Mat3 {
  return mat3Mul(
    mat3Rx(-trueObliquityRad),
    mat3Mul(mat3Rz(-deltaPsiRad), mat3Rx(meanObliquityRad)),
  );
}

/**
 * Annual stellar aberration correction applied to an equatorial unit vector (True of Date).
 * κ = 20.49552" (IAU constant of aberration). Reference: Meeus Ch. 23, p. 151.
 */
export function applyAnnualAberration(vEq: Vec3, T: number, inverse = false): Vec3 {
  const kappa = 20.49552 * ARCSEC2RAD;
  // Mean solar longitude (sufficient for ~0.3" annual aberration accuracy)
  const Lsun = normalizeDegrees(280.46646 + 36000.76983 * T) * DEG2RAD;
  const eps = (23.439291 - 0.013004 * T) * DEG2RAD;
  // Earth's orbital velocity vector v_earth/c = d(-r_sun)/dt:
  //   r_earth = [-cos(L), -sin(L)cos(eps), -sin(L)sin(eps)]
  //   => v_earth/c = kappa * [+sin(L), -cos(L)cos(eps), -cos(L)sin(eps)]
  const sign = inverse ? -1 : 1;
  const vx = sign * kappa * Math.sin(Lsun);
  const vy = sign * kappa * -Math.cos(Lsun) * Math.cos(eps);
  const vz = sign * kappa * -Math.cos(Lsun) * Math.sin(eps);
  return vecNormalize([vEq[0] + vx, vEq[1] + vy, vEq[2] + vz]);
}

/**
 * Atmospheric refraction correction from True (geometric) altitude to Apparent altitude.
 * Saemundsson formula (Meeus Ch. 16, Eq. 16.4, p. 106), scaled by pressure & temperature.
 * Returns refraction Δh in arcminutes (always >= 0). Smoothly tapered below -1° to prevent tangent pole.
 */
export function refractionTrueToApparentArcmin(
  trueAltDeg: number,
  pressureHpa = 1010,
  tempC = 10,
): number {
  if (trueAltDeg < -1.5) return 0;
  const clampedH = Math.max(trueAltDeg, -1.0);
  const argDeg = clampedH + 10.3 / (clampedH + 5.11);
  const rBase = 1.02 / Math.tan(argDeg * DEG2RAD);
  const metFactor = (pressureHpa / 1010) * (283 / (273 + tempC));
  const r = Math.max(0, rBase * metFactor);
  // Smooth taper between -1.0° and -1.5°
  if (trueAltDeg < -1.0) {
    const t = (trueAltDeg + 1.5) / 0.5;
    return r * t;
  }
  return r;
}

/**
 * Atmospheric refraction correction from Apparent altitude to True (geometric) altitude.
 * Bennett formula (Meeus Ch. 16, Eq. 16.3, p. 106). Returns Δh in arcminutes to subtract.
 */
export function refractionApparentToTrueArcmin(
  apparentAltDeg: number,
  pressureHpa = 1010,
  tempC = 10,
): number {
  if (apparentAltDeg < -1.5) return 0;
  const clampedH = Math.max(apparentAltDeg, -1.0);
  const argDeg = clampedH + 7.31 / (clampedH + 4.4);
  const rBase = 1.0 / Math.tan(argDeg * DEG2RAD);
  const metFactor = (pressureHpa / 1010) * (283 / (273 + tempC));
  const r = Math.max(0, rBase * metFactor);
  if (apparentAltDeg < -1.0) {
    const t = (apparentAltDeg + 1.5) / 0.5;
    return r * t;
  }
  return r;
}

/**
 * Build full HorizonCoordinates object from geometric unit vector in NWZ frame.
 */
export function buildHorizonCoords(
  vHorGeometric: Vec3,
  refraction?: RefractionSettings,
): HorizonCoordinates {
  const { altitudeRad, azimuthRad, isAzimuthUndefined } = vectorToHorizon(vHorGeometric);
  const trueAltDeg = altitudeRad * RAD2DEG;
  const refrArcmin =
    refraction && refraction.enabled
      ? refractionTrueToApparentArcmin(
          trueAltDeg,
          refraction.pressureHpa,
          refraction.temperatureC,
        )
      : 0;
  const appAltDeg = Math.min(90, Math.max(-90, trueAltDeg + refrArcmin * ARCMIN2DEG));
  const azDeg = isAzimuthUndefined ? 0 : normalizeDegrees(azimuthRad * RAD2DEG);
  const azSouthDeg = isAzimuthUndefined ? 0 : normalizeDegrees(azDeg + 180);

  return {
    altitudeDeg: appAltDeg,
    azimuthDeg: azDeg,
    azimuthSouthDeg: azSouthDeg,
    isAzimuthUndefined,
    trueAltitudeDeg: trueAltDeg,
    refractionArcmin: refrArcmin,
  };
}

/**
 * Build full EquatorialCoordinates object from unit vector in active equatorial frame.
 */
export function buildEquatorialCoords(
  vEq: Vec3,
  lstDeg: number,
  epoch: EquatorialFrameEpoch,
): EquatorialCoordinates {
  const { raRad, decRad, isRaUndefined } = vectorToEquatorial(vEq);
  const raDeg = isRaUndefined ? 0 : normalizeDegrees(raRad * RAD2DEG);
  const raHours = isRaUndefined ? 0 : normalizeHours(degToHours(raDeg));
  const decDeg = decRad * RAD2DEG;
  const haDeg = isRaUndefined ? 0 : normalizeDegrees(lstDeg - raDeg);
  const haHours = isRaUndefined ? 0 : normalizeHours(degToHours(haDeg));
  const haSignedHours = isRaUndefined ? 0 : wrapSignedHours(haHours);

  return {
    raDeg,
    raHours,
    decDeg,
    hourAngleDeg: haDeg,
    hourAngleHours: haHours,
    hourAngleSignedHours: haSignedHours,
    isRaUndefined,
    epoch,
  };
}

/**
 * Build full EclipticCoordinates object from unit vector in ecliptic frame.
 */
export function buildEclipticCoords(
  vEcl: Vec3,
  obliquityDeg: number,
  equinoxLabel: string,
): EclipticCoordinates {
  const { lonRad, latRad, isLonUndefined } = vectorToEcliptic(vEcl);
  return {
    lonDeg: isLonUndefined ? 0 : normalizeDegrees(lonRad * RAD2DEG),
    latDeg: latRad * RAD2DEG,
    isLonUndefined,
    obliquityDeg,
    equinoxLabel,
  };
}

/** Convenience helper to transform an equatorial vector between epoch frames (Advanced mode). */
export function transformEquatorialEpoch(
  vEq: Vec3,
  fromEpoch: EquatorialFrameEpoch,
  toEpoch: EquatorialFrameEpoch,
  T: number,
  meanObliquityRad: number,
  deltaPsiRad: number,
  trueObliquityRad: number,
): Vec3 {
  if (fromEpoch === toEpoch) return vEq;
  const P = precessionMatrixJ2000ToDate(T);
  const N = nutationMatrix(meanObliquityRad, deltaPsiRad, trueObliquityRad);

  // Convert fromEpoch -> mean_of_date
  let vMod = vEq;
  if (fromEpoch === 'j2000') {
    vMod = mat3MulVec(P, vEq);
  } else if (fromEpoch === 'true_of_date') {
    vMod = mat3MulVec(mat3Transpose(N), vEq);
  }

  // Convert mean_of_date -> toEpoch
  if (toEpoch === 'mean_of_date') return vecNormalize(vMod);
  if (toEpoch === 'j2000') return vecNormalize(mat3MulVec(mat3Transpose(P), vMod));
  return vecNormalize(mat3MulVec(N, vMod));
}

export function formatHourAngleDegSigned(haDeg: number): number {
  return wrapSignedDegrees(haDeg);
}
