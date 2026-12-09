/**
 * Spherical Geometry & Geometric Measurement Laboratory Engine.
 *
 * Provides:
 * - Great-circle arc sampling (SLERP)
 * - Small-circle sampling around any unit axis
 * - Astronomical Triangle (Z–P–X) side & angle solver
 * - Full Geometric Measurement Lab calculations:
 *     1. Angular separation between two points
 *     2. Angle between two 3D vectors
 *     3. Dihedral angle between two fundamental planes (Horizon, Equator, Ecliptic)
 *     4. Great-circle arc distance (deg, rad, arcmin, arcsec)
 *     5. Small-circle radius & arc geometry
 *     6. Obliquity & altitude/coordinate differences
 *     7. Full vector components with Formula Trace
 */

import {
  RAD2ARCSEC,
  RAD2DEG,
  degToRad,
  formatDeg,
  formatDms,
  formatHms,
} from '../angles';
import {
  CoordinateSystemId,
  EclipticCoordinates,
  EquatorialCoordinates,
  HorizonCoordinates,
  buildEclipticCoords,
  buildEquatorialCoords,
  buildHorizonCoords,
} from '../coordinate-frames';
import { Mat3, mat3MulVec, mat3Transpose } from '../matrices';
import {
  Vec3,
  angularSeparationRad,
  planeDihedralAngleRad,
  slerpUnit,
  vecCross,
  vecDot,
  vecNorm,
  vecNormalize,
} from '../vectors';

export interface MeasurementPoint {
  id: string;
  label: string;
  vHor: Vec3; // Canonical Horizon NWZ unit vector
  vEq: Vec3;
  vEcl: Vec3;
  horizon: HorizonCoordinates;
  equatorial: EquatorialCoordinates;
  ecliptic: EclipticCoordinates;
}

export interface SphericalMeasurementRecord {
  id: string;
  timestampIso: string;
  pointA: MeasurementPoint;
  pointB: MeasurementPoint;
  angularSeparationRad: number;
  angularSeparationDeg: number;
  angularSeparationArcmin: number;
  angularSeparationArcsec: number;
  dotProduct: number;
  crossProductNorm: number;
  crossVectorHor: Vec3;
  deltaAltitudeDeg: number;
  deltaAzimuthDeg: number;
  deltaRaHours: number;
  deltaDecDeg: number;
  deltaEclLonDeg: number;
  deltaEclLatDeg: number;
  formulaLatex: string;
  substitutionLatex: string;
  explanation: string;
}

export interface PlaneAnglesSummary {
  horizonVsEquatorDeg: number;
  equatorVsEclipticDeg: number;
  horizonVsEclipticDeg: number;
  normalHorizonInHor: Vec3;
  normalEquatorInHor: Vec3;
  normalEclipticInHor: Vec3;
}

export interface AstronomicalTriangleInfo {
  /** Side Z–P (co-latitude): 90° - |φ| (to nearest elevated pole) */
  coLatitudeDeg: number;
  /** Side Z–X (zenith distance): 90° - h */
  zenithDistanceDeg: number;
  /** Side P–X (polar distance): 90° - δ (from NCP) or 90° + δ (from SCP) */
  polarDistanceDeg: number;
  /** Elevated pole ('NCP' if φ >= 0 else 'SCP') */
  elevatedPole: 'NCP' | 'SCP';
  /** Parallactic angle q at object X (degrees) */
  parallacticAngleDeg: number;
  /** Hour angle H (degrees) */
  hourAngleDeg: number;
  /** Azimuth A (degrees) */
  azimuthDeg: number;
}

/** Sample points along the shortest great-circle arc from u to v on a unit sphere. */
export function sampleGreatCircleArc(u: Vec3, v: Vec3, segments = 64): Vec3[] {
  const pts: Vec3[] = [];
  for (let i = 0; i <= segments; i++) {
    pts.push(slerpUnit(u, v, i / segments));
  }
  return pts;
}

/** Sample a full small circle (or great circle if latRad === 0) around a given unit axis. */
export function sampleSmallCircle(axis: Vec3, latRad: number, segments = 96): Vec3[] {
  const n = vecNormalize(axis);
  const ref: Vec3 = Math.abs(n[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
  const u = vecNormalize(vecCross(ref, n));
  const v = vecCross(n, u);
  const cosLat = Math.cos(latRad);
  const sinLat = Math.sin(latRad);

  const pts: Vec3[] = [];
  for (let i = 0; i <= segments; i++) {
    const theta = (2 * Math.PI * i) / segments;
    const c = Math.cos(theta);
    const s = Math.sin(theta);
    pts.push([
      cosLat * (c * u[0] + s * v[0]) + sinLat * n[0],
      cosLat * (c * u[1] + s * v[1]) + sinLat * n[1],
      cosLat * (c * u[2] + s * v[2]) + sinLat * n[2],
    ]);
  }
  return pts;
}

/** Build a MeasurementPoint from a Horizon NWZ unit vector and current frame matrices. */
export function createMeasurementPointFromHorizonVec(
  id: string,
  label: string,
  vHor: Vec3,
  matricesToHorizon: {
    equatorialToHorizon: Mat3;
    eclipticToHorizon: Mat3;
  },
  lstDeg: number,
  obliquityDeg: number,
): MeasurementPoint {
  const vh = vecNormalize(vHor);
  const vEq = vecNormalize(mat3MulVec(mat3Transpose(matricesToHorizon.equatorialToHorizon), vh));
  const vEcl = vecNormalize(mat3MulVec(mat3Transpose(matricesToHorizon.eclipticToHorizon), vh));
  return {
    id,
    label,
    vHor: vh,
    vEq,
    vEcl,
    horizon: buildHorizonCoords(vh),
    equatorial: buildEquatorialCoords(vEq, lstDeg, 'mean_of_date'),
    ecliptic: buildEclipticCoords(vEcl, obliquityDeg, 'Of Date'),
  };
}

/** Compute comprehensive spherical geometric measurement between two points on the celestial sphere. */
export function measureSphericalSeparation(
  pointA: MeasurementPoint,
  pointB: MeasurementPoint,
  id = `meas-${Date.now()}`,
): SphericalMeasurementRecord {
  const u = vecNormalize(pointA.vHor);
  const v = vecNormalize(pointB.vHor);
  const dot = vecDot(u, v);
  const cross = vecCross(u, v);
  const crossNorm = vecNorm(cross);
  const sepRad = angularSeparationRad(u, v);
  const sepDeg = sepRad * RAD2DEG;
  const sepArcmin = sepDeg * 60;
  const sepArcsec = sepRad * RAD2ARCSEC;

  // Minimal signed angular differences across wrap boundaries
  const wrapDiff = (a: number, b: number, period: number) => {
    let d = (b - a) % period;
    if (d > period / 2) d -= period;
    if (d < -period / 2) d += period;
    return d;
  };

  const deltaAltitudeDeg = pointB.horizon.trueAltitudeDeg - pointA.horizon.trueAltitudeDeg;
  const deltaAzimuthDeg = wrapDiff(pointA.horizon.azimuthDeg, pointB.horizon.azimuthDeg, 360);
  const deltaRaHours = wrapDiff(pointA.equatorial.raHours, pointB.equatorial.raHours, 24);
  const deltaDecDeg = pointB.equatorial.decDeg - pointA.equatorial.decDeg;
  const deltaEclLonDeg = wrapDiff(pointA.ecliptic.lonDeg, pointB.ecliptic.lonDeg, 360);
  const deltaEclLatDeg = pointB.ecliptic.latDeg - pointA.ecliptic.latDeg;

  const formulaLatex =
    '\\theta = \\operatorname{atan2}(\\|\\hat{\\mathbf{u}} \\times \\hat{\\mathbf{v}}\\|,\\; \\hat{\\mathbf{u}} \\cdot \\hat{\\mathbf{v}}), \\quad \\cos\\theta = \\sin\\delta_1\\sin\\delta_2 + \\cos\\delta_1\\cos\\delta_2\\cos(\\alpha_1 - \\alpha_2)';
  const substitutionLatex = `\\hat{\\mathbf{u}} \\cdot \\hat{\\mathbf{v}} = ${dot.toFixed(6)}, \\quad \\|\\hat{\\mathbf{u}} \\times \\hat{\\mathbf{v}}\\| = ${crossNorm.toFixed(6)} \\implies \\theta = ${sepDeg.toFixed(4)}^\\circ = ${formatDms(sepDeg, 2)}`;

  const explanation =
    `Jarak busur lingkaran besar (great-circle separation) antara ${pointA.label} ` +
    `(α=${formatHms(pointA.equatorial.raDeg, 1)}, δ=${formatDeg(pointA.equatorial.decDeg, 2, true)}) dan ` +
    `${pointB.label} (α=${formatHms(pointB.equatorial.raDeg, 1)}, δ=${formatDeg(pointB.equatorial.decDeg, 2, true)}) ` +
    `adalah ${sepDeg.toFixed(4)}° (${sepArcmin.toFixed(2)}′), dihitung secara stabil memakai dot & cross product vektor satuan 3D.`;

  return {
    id,
    timestampIso: new Date().toISOString(),
    pointA,
    pointB,
    angularSeparationRad: sepRad,
    angularSeparationDeg: sepDeg,
    angularSeparationArcmin: sepArcmin,
    angularSeparationArcsec: sepArcsec,
    dotProduct: dot,
    crossProductNorm: crossNorm,
    crossVectorHor: cross,
    deltaAltitudeDeg,
    deltaAzimuthDeg,
    deltaRaHours,
    deltaDecDeg,
    deltaEclLonDeg,
    deltaEclLatDeg,
    formulaLatex,
    substitutionLatex,
    explanation,
  };
}

/** Compute instantaneous dihedral angles between Horizon, Celestial Equator, and Ecliptic planes. */
export function computeFundamentalPlaneAngles(matricesToHorizon: {
  equatorialToHorizon: Mat3;
  eclipticToHorizon: Mat3;
}): PlaneAnglesSummary {
  const nHor: Vec3 = [0, 0, 1];
  const nEq: Vec3 = vecNormalize(mat3MulVec(matricesToHorizon.equatorialToHorizon, [0, 0, 1]));
  const nEcl: Vec3 = vecNormalize(mat3MulVec(matricesToHorizon.eclipticToHorizon, [0, 0, 1]));

  return {
    horizonVsEquatorDeg: planeDihedralAngleRad(nHor, nEq) * RAD2DEG,
    equatorVsEclipticDeg: planeDihedralAngleRad(nEq, nEcl) * RAD2DEG,
    horizonVsEclipticDeg: planeDihedralAngleRad(nHor, nEcl) * RAD2DEG,
    normalHorizonInHor: nHor,
    normalEquatorInHor: nEq,
    normalEclipticInHor: nEcl,
  };
}

/**
 * Solve sides & angles of the classic Astronomical Spherical Triangle Z–P–X
 * (Zenith – Elevated Celestial Pole – Celestial Object).
 */
export function solveAstronomicalTriangle(
  latitudeDeg: number,
  horizon: HorizonCoordinates,
  equatorial: EquatorialCoordinates,
): AstronomicalTriangleInfo {
  const elevatedPole: 'NCP' | 'SCP' = latitudeDeg >= 0 ? 'NCP' : 'SCP';
  const coLatitudeDeg = 90 - Math.abs(latitudeDeg);
  const zenithDistanceDeg = 90 - horizon.trueAltitudeDeg;
  const polarDistanceDeg =
    elevatedPole === 'NCP' ? 90 - equatorial.decDeg : 90 + equatorial.decDeg;

  const phi = degToRad(latitudeDeg);
  const dec = degToRad(equatorial.decDeg);
  const H = degToRad(equatorial.hourAngleDeg);
  // Parallactic angle q: Meeus Ch. 14 Eq. (14.1)
  const qRad = Math.atan2(
    Math.sin(H),
    Math.tan(phi) * Math.cos(dec) - Math.sin(dec) * Math.cos(H),
  );

  return {
    coLatitudeDeg,
    zenithDistanceDeg,
    polarDistanceDeg,
    elevatedPole,
    parallacticAngleDeg: qRad * RAD2DEG,
    hourAngleDeg: equatorial.hourAngleDeg,
    azimuthDeg: horizon.azimuthDeg,
  };
}

/** Compute small-circle circumference ratio & arc length for a given latitude/altitude. */
export function computeSmallCircleGeometry(
  latDeg: number,
  deltaLonDeg: number,
): { radiusOnUnitSphere: number; arcLengthDeg: number; arcLengthRad: number } {
  const r = Math.cos(degToRad(latDeg));
  const arcDeg = Math.abs(deltaLonDeg) * r;
  return {
    radiusOnUnitSphere: r,
    arcLengthDeg: arcDeg,
    arcLengthRad: degToRad(arcDeg),
  };
}

export function getVectorForSystem(
  pt: { vHor: Vec3; vEq: Vec3; vEcl: Vec3 },
  sys: CoordinateSystemId,
): Vec3 {
  if (sys === 'horizon') return pt.vHor;
  if (sys === 'equatorial') return pt.vEq;
  return pt.vEcl;
}
