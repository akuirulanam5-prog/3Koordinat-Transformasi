/**
 * Ephemeris Abstraction Layer powered by `astronomy-engine` (v2.1.19, MIT License).
 *
 * Computes real, time- and observer-dependent positions for:
 *   - Sun (Matahari)
 *   - Moon (Bulan) with topocentric parallax & true geometric illumination/phase
 *   - Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto
 *
 * Synchronizes all 3 coordinate frames:
 *   - Topocentric Apparent Horizon (Altitude, Azimuth)
 *   - Equatorial of Date (RA, Dec, Hour Angle) + J2000 reference
 *   - Geocentric True Ecliptic of Date (Longitude λ, Latitude β)
 *
 * Important scientific distinction:
 *   - Moon includes topocentric diurnal parallax (up to ~1°).
 *   - Moon phase & illuminated fraction are derived strictly from Sun–Earth–Moon geometry.
 *   - All unit vectors are projected onto the unit celestial sphere for directional accuracy
 *     (visual marker sizes/radii are NOT to solar-system physical scale).
 */

import * as Astronomy from 'astronomy-engine';
import { DEG2RAD, RAD2DEG, degToHours, normalizeDegrees, normalizeHours, wrapSignedHours } from '../angles';
import {
  AstronomicalTimeState,
  ObservationTime,
  ObserverLocation,
  localTimeToUtcDate,
} from '../astronomical-time';
import {
  EclipticCoordinates,
  EquatorialCoordinates,
  HorizonCoordinates,
  eclipticToVector,
  equatorialToVector,
  horizonToVector,
} from '../coordinate-frames';
import { Vec3, vecNormalize } from '../vectors';

export type CelestialBodyId =
  | 'Sun'
  | 'Moon'
  | 'Mercury'
  | 'Venus'
  | 'Mars'
  | 'Jupiter'
  | 'Saturn'
  | 'Uranus'
  | 'Neptune'
  | 'Pluto';

export interface CelestialBodyCatalogEntry {
  id: CelestialBodyId;
  nameId: string;
  nameEn: string;
  category: 'star' | 'satellite' | 'planet' | 'dwarf_planet';
  colorHex: string;
  visualRadius: number; // Normalized marker radius on unit sphere (NOT physical scale)
  hasRings?: boolean;
  defaultVisible: boolean;
}

export const CELESTIAL_BODY_CATALOG: readonly CelestialBodyCatalogEntry[] = [
  { id: 'Sun', nameId: 'Matahari', nameEn: 'Sun', category: 'star', colorHex: '#FDB813', visualRadius: 0.056, defaultVisible: true },
  { id: 'Moon', nameId: 'Bulan', nameEn: 'Moon', category: 'satellite', colorHex: '#D8DDE6', visualRadius: 0.044, defaultVisible: true },
  { id: 'Mercury', nameId: 'Merkurius', nameEn: 'Mercury', category: 'planet', colorHex: '#A7A29A', visualRadius: 0.024, defaultVisible: true },
  { id: 'Venus', nameId: 'Venus', nameEn: 'Venus', category: 'planet', colorHex: '#E8CFA2', visualRadius: 0.030, defaultVisible: true },
  { id: 'Mars', nameId: 'Mars', nameEn: 'Mars', category: 'planet', colorHex: '#D96B43', visualRadius: 0.027, defaultVisible: true },
  { id: 'Jupiter', nameId: 'Jupiter', nameEn: 'Jupiter', category: 'planet', colorHex: '#D4A878', visualRadius: 0.038, defaultVisible: true },
  { id: 'Saturn', nameId: 'Saturnus', nameEn: 'Saturn', category: 'planet', colorHex: '#DFC58A', visualRadius: 0.034, hasRings: true, defaultVisible: true },
  { id: 'Uranus', nameId: 'Uranus', nameEn: 'Uranus', category: 'planet', colorHex: '#7DD3DC', visualRadius: 0.028, defaultVisible: false },
  { id: 'Neptune', nameId: 'Neptunus', nameEn: 'Neptune', category: 'planet', colorHex: '#4F7BE8', visualRadius: 0.028, defaultVisible: false },
  { id: 'Pluto', nameId: 'Pluto', nameEn: 'Pluto', category: 'dwarf_planet', colorHex: '#B6A39E', visualRadius: 0.020, defaultVisible: false },
];

export interface MoonPhaseGeometry {
  phaseAngleDeg: number; // 0° New, 90° First Quarter, 180° Full, 270° Last Quarter
  illuminatedFraction: number; // 0..1
  phaseNameId: string;
  waxing: boolean;
  /** Direction vector from Moon toward Sun in equatorial coordinates (for 3D terminator shading) */
  sunDirectionInEq: Vec3;
}

export interface CelestialBodyEphemeris {
  id: CelestialBodyId;
  nameId: string;
  nameEn: string;
  category: CelestialBodyCatalogEntry['category'];
  colorHex: string;
  visualRadius: number;
  hasRings?: boolean;

  // Synchronized 3 coordinate frames
  horizon: HorizonCoordinates;
  equatorial: EquatorialCoordinates;
  equatorialJ2000: { raHours: number; raDeg: number; decDeg: number };
  ecliptic: EclipticCoordinates;

  // Canonical unit vectors in each frame (for 3D viewport projection)
  vectors: {
    horizon: Vec3;
    equatorial: Vec3;
    ecliptic: Vec3;
  };

  // Physical metadata
  distanceAu: number;
  distanceKm: number;
  apparentMagnitude: number | null;
  elongationDeg: number | null;
  moonPhase?: MoonPhaseGeometry;

  // Provenance metadata
  originFrame: string;
  ephemerisModel: string;
  calculationStatus: 'ok';
}

const AU_KM = 149597870.7;

function mapBodyEnum(id: CelestialBodyId): Astronomy.Body {
  return Astronomy.Body[id];
}

function classifyMoonPhaseId(phaseDeg: number): string {
  const p = normalizeDegrees(phaseDeg);
  if (p < 11.25 || p >= 348.75) return 'Bulan Baru (New Moon)';
  if (p < 78.75) return 'Sabit Awal (Waxing Crescent)';
  if (p < 101.25) return 'Perbani Awal (First Quarter)';
  if (p < 168.75) return 'Cembung Awal (Waxing Gibbous)';
  if (p < 191.25) return 'Bulan Purnama (Full Moon)';
  if (p < 258.75) return 'Cembung Akhir (Waning Gibbous)';
  if (p < 281.25) return 'Perbani Akhir (Last Quarter)';
  return 'Sabit Akhir (Waning Crescent)';
}

/**
 * Compute synchronized ephemeris for all 10 Solar System objects at a given
 * observation time and observer location.
 */
export function computeAllCelestialBodies(
  obsTime: ObservationTime,
  observer: ObserverLocation,
  timeState: AstronomicalTimeState,
  refractionEnabled = false,
): CelestialBodyEphemeris[] {
  const utcDate = localTimeToUtcDate(obsTime);
  const astroTime = Astronomy.MakeTime(utcDate);
  const astroObserver = new Astronomy.Observer(
    observer.latitudeDeg,
    observer.longitudeDeg,
    observer.elevationM,
  );

  const refrOpt: 'normal' | undefined = refractionEnabled ? 'normal' : undefined;
  const sunGeoVec = Astronomy.GeoVector(Astronomy.Body.Sun, astroTime, true);

  return CELESTIAL_BODY_CATALOG.map((entry) => {
    const body = mapBodyEnum(entry.id);

    // 1. Topocentric Apparent Equatorial of Date (includes aberration + diurnal parallax for Moon/planets!)
    const eqOfDate = Astronomy.Equator(body, astroTime, astroObserver, true, true);
    // 2. Geocentric J2000 reference (for inspector metadata)
    const eqJ2000 = Astronomy.Equator(body, astroTime, astroObserver, false, true);
    // 3. Topocentric Horizon (Altitude & Azimuth from North through East)
    const hor = Astronomy.Horizon(astroTime, astroObserver, eqOfDate.ra, eqOfDate.dec, refrOpt);
    const horGeo = refractionEnabled
      ? Astronomy.Horizon(astroTime, astroObserver, eqOfDate.ra, eqOfDate.dec, undefined)
      : hor;

    // 4. Geocentric True Ecliptic of Date via exact obliquity rotation of geocentric/topocentric vector
    const geoVec = Astronomy.GeoVector(body, astroTime, true);
    const eclObj = Astronomy.Ecliptic(geoVec);
    // Note: Astronomy.Ecliptic returns J2000 ecliptic coordinates; for true-of-date ecliptic
    // consistent with the of-date equatorial sphere, also compute exact of-date ecliptic via eqOfDate + ε:
    const raRad = eqOfDate.ra * 15 * DEG2RAD;
    const decRad = eqOfDate.dec * DEG2RAD;
    const epsRad = timeState.obliquityDeg * DEG2RAD;
    const vEq = vecNormalize(equatorialToVector(raRad, decRad));
    // Rx(+ε) * vEq -> ecliptic of date
    const vEcl: Vec3 = vecNormalize([
      vEq[0],
      Math.cos(epsRad) * vEq[1] + Math.sin(epsRad) * vEq[2],
      -Math.sin(epsRad) * vEq[1] + Math.cos(epsRad) * vEq[2],
    ]);
    const eclLonDeg = normalizeDegrees(Math.atan2(vEcl[1], vEcl[0]) * RAD2DEG);
    const eclLatDeg = Math.asin(Math.max(-1, Math.min(1, vEcl[2]))) * RAD2DEG;
    void eclObj;

    const vHor = vecNormalize(horizonToVector(hor.altitude * DEG2RAD, hor.azimuth * DEG2RAD));

    const raDeg = normalizeDegrees(eqOfDate.ra * 15);
    const haDeg = normalizeDegrees(timeState.activeLstDeg - raDeg);
    const haHours = normalizeHours(degToHours(haDeg));

    let apparentMagnitude: number | null = null;
    let elongationDeg: number | null = null;
    try {
      const illum = Astronomy.Illumination(body, astroTime);
      apparentMagnitude = illum.mag;
      if (entry.id !== 'Sun') {
        elongationDeg = Astronomy.Elongation(body, astroTime).elongation;
      }
    } catch {
      apparentMagnitude = null;
    }

    let moonPhase: MoonPhaseGeometry | undefined;
    if (entry.id === 'Moon') {
      const phaseDeg = normalizeDegrees(Astronomy.MoonPhase(astroTime));
      const illum = Astronomy.Illumination(Astronomy.Body.Moon, astroTime);
      // Vector from Moon to Sun in J2000 equatorial frame, normalized for 3D terminator lighting
      const dx = sunGeoVec.x - geoVec.x;
      const dy = sunGeoVec.y - geoVec.y;
      const dz = sunGeoVec.z - geoVec.z;
      const sunDir = vecNormalize([dx, dy, dz]);
      moonPhase = {
        phaseAngleDeg: phaseDeg,
        illuminatedFraction: illum.phase_fraction,
        phaseNameId: classifyMoonPhaseId(phaseDeg),
        waxing: phaseDeg < 180,
        sunDirectionInEq: sunDir,
      };
    }

    const horizonCoords: HorizonCoordinates = {
      altitudeDeg: hor.altitude,
      azimuthDeg: normalizeDegrees(hor.azimuth),
      azimuthSouthDeg: normalizeDegrees(hor.azimuth + 180),
      isAzimuthUndefined: Math.abs(hor.altitude) > 89.9999,
      trueAltitudeDeg: horGeo.altitude,
      refractionArcmin: (hor.altitude - horGeo.altitude) * 60,
    };

    const equatorialCoords: EquatorialCoordinates = {
      raDeg,
      raHours: normalizeHours(eqOfDate.ra),
      decDeg: eqOfDate.dec,
      hourAngleDeg: haDeg,
      hourAngleHours: haHours,
      hourAngleSignedHours: wrapSignedHours(haHours),
      isRaUndefined: Math.abs(eqOfDate.dec) > 89.9999,
      epoch: 'true_of_date',
    };

    const eclipticCoords: EclipticCoordinates = {
      lonDeg: eclLonDeg,
      latDeg: eclLatDeg,
      isLonUndefined: Math.abs(eclLatDeg) > 89.9999,
      obliquityDeg: timeState.obliquityDeg,
      equinoxLabel: 'True Equinox of Date (Topocentric)',
    };

    return {
      id: entry.id,
      nameId: entry.nameId,
      nameEn: entry.nameEn,
      category: entry.category,
      colorHex: entry.colorHex,
      visualRadius: entry.visualRadius,
      hasRings: entry.hasRings,
      horizon: horizonCoords,
      equatorial: equatorialCoords,
      equatorialJ2000: {
        raHours: normalizeHours(eqJ2000.ra),
        raDeg: normalizeDegrees(eqJ2000.ra * 15),
        decDeg: eqJ2000.dec,
      },
      ecliptic: eclipticCoords,
      vectors: {
        horizon: vHor,
        equatorial: vEq,
        ecliptic: vEcl,
      },
      distanceAu: eqOfDate.dist,
      distanceKm: eqOfDate.dist * AU_KM,
      apparentMagnitude,
      elongationDeg,
      moonPhase,
      originFrame: entry.id === 'Moon'
        ? 'Topocentric Apparent of Date (koreksi paralaks diurnal Bulan aktif)'
        : 'Topocentric Apparent of Date (VSOP87 / NOVAS C 3.1)',
      ephemerisModel: 'Astronomy Engine v2.1.19 (VSOP87 / ELP-MPP02 / NOVAS)',
      calculationStatus: 'ok',
    };
  });
}

/** Suppress unused import check if eclipticToVector is used by callers */
export { eclipticToVector };
