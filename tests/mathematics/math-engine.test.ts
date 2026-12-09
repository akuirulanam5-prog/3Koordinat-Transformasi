import { describe, expect, it } from 'vitest';
import {
  degToDms,
  degToHms,
  dmsToDeg,
  hmsToDeg,
  normalizeDegrees,
  normalizeHours,
  RAD2ARCSEC,
  RAD2DEG,
} from '@/core/angles';
import {
  calendarUtcToJulianDate,
  computeAstronomicalTimeState,
  greenwichMeanSiderealTimeDeg,
  localSiderealTimeDeg,
  meanObliquityDeg,
} from '@/core/astronomical-time';
import {
  matrixEclipticToEquatorial,
  matrixEclipticToHorizon,
  matrixEquatorialToEcliptic,
  matrixEquatorialToHorizon,
  matrixHorizonToEcliptic,
  matrixHorizonToEquatorial,
  precessionMatrixJ2000ToDate,
  refractionApparentToTrueArcmin,
  refractionTrueToApparentArcmin,
} from '@/core/coordinate-frames';
import { computeAllCelestialBodies } from '@/core/ephemeris';
import { mat3Det, mat3Inverse, mat3Mul, mat3OrthogonalityError, mat3Transpose } from '@/core/matrices';
import {
  computeFundamentalPlaneAngles,
  createMeasurementPointFromHorizonVec,
  measureSphericalSeparation,
  solveAstronomicalTriangle,
} from '@/core/spherical-geometry';
import { transformCoordinates, TransformationRequest } from '@/core/transformations';
import { angularSeparationRad, fromThreeCoords, toThreeCoords, vecNorm, vecNormalize } from '@/core/vectors';

const SURABAYA_OBSERVER = {
  name: 'Surabaya (Ref. Perkuliahan)',
  latitudeDeg: -7.3218333333,
  longitudeDeg: 112.7336416667,
  elevationM: 10,
  timezoneOffsetHours: 7,
};

const JAKARTA_OBSERVER = {
  name: 'Jakarta',
  latitudeDeg: -6.15,
  longitudeDeg: 106.85,
  elevationM: 10,
  timezoneOffsetHours: 7,
};

const DEFAULT_ADV = {
  equatorialEpoch: 'true_of_date' as const,
  enableAberration: false,
  refraction: { enabled: false, pressureHpa: 1010, temperatureC: 10 },
};

describe('1. Angles & Sexagesimal Conversions', () => {
  it('normalizes degrees and hours across wrap boundaries cleanly', () => {
    expect(normalizeDegrees(-10)).toBeCloseTo(350, 12);
    expect(normalizeDegrees(360)).toBe(0);
    expect(normalizeDegrees(725.5)).toBeCloseTo(5.5, 12);
    expect(normalizeHours(-1.5)).toBeCloseTo(22.5, 12);
    expect(normalizeHours(24)).toBe(0);
  });

  it('round-trips DMS and HMS conversions', () => {
    const sampleDeg = -23.4392911;
    const dms = degToDms(sampleDeg, 3);
    expect(dmsToDeg(dms)).toBeCloseTo(sampleDeg, 5);

    const sampleRaDeg = 247.760791667;
    const hms = degToHms(sampleRaDeg, 3);
    expect(hmsToDeg(hms)).toBeCloseTo(sampleRaDeg, 5);
  });
});

describe('2. Vectors, Matrices & Three.js Axis Mapping', () => {
  it('preserves right-handedness and exact orthogonality for all 6 matrices', () => {
    const lat = -0.12779;
    const lst = 2.05123;
    const eps = 0.40909;

    const mats = [
      matrixEquatorialToHorizon(lat, lst),
      matrixHorizonToEquatorial(lat, lst),
      matrixEquatorialToEcliptic(eps),
      matrixEclipticToEquatorial(eps),
      matrixHorizonToEcliptic(lat, lst, eps),
      matrixEclipticToHorizon(lat, lst, eps),
      precessionMatrixJ2000ToDate(0.26),
    ];

    for (const m of mats) {
      expect(mat3Det(m)).toBeCloseTo(1.0, 13);
      expect(mat3OrthogonalityError(m)).toBeLessThan(1e-14);
      const inv = mat3Inverse(m);
      const tr = mat3Transpose(m);
      for (let i = 0; i < 3; i++) {
        for (let j = 0; j < 3; j++) {
          expect(inv[i][j]).toBeCloseTo(tr[i][j], 13);
        }
      }
    }
  });

  it('satisfies exact composition M_hor->ecl = M_eq->ecl * M_hor->eq', () => {
    const lat = 0.65;
    const lst = 4.12;
    const eps = 0.4091;
    const direct = matrixHorizonToEcliptic(lat, lst, eps);
    const chained = mat3Mul(matrixEquatorialToEcliptic(eps), matrixHorizonToEquatorial(lat, lst));
    for (let i = 0; i < 3; i++) {
      for (let j = 0; j < 3; j++) {
        expect(direct[i][j]).toBeCloseTo(chained[i][j], 15);
      }
    }
  });

  it('maps math vectors to Three.js Y-up space cleanly and invertibly', () => {
    // Zenith (0,0,1) -> (0,1,0); North (1,0,0) -> (0,0,-1); East (0,-1,0) -> (1,0,0)
    expect(toThreeCoords([0, 0, 1])).toEqual([-0, 1, -0]);
    expect(toThreeCoords([1, 0, 0])).toEqual([-0, 0, -1]);
    expect(toThreeCoords([0, -1, 0])).toEqual([1, 0, -0]);

    const v = vecNormalize([0.42, -0.71, 0.56]);
    const back = fromThreeCoords(toThreeCoords(v));
    expect(angularSeparationRad(v, back)).toBeLessThan(1e-15);
  });

  it('computes angular separation accurately even at tiny angles', () => {
    const u = vecNormalize([1, 0, 0]);
    const eps = 1e-7; // ~0.02 arcsec
    const v = vecNormalize([Math.cos(eps), Math.sin(eps), 0]);
    expect(angularSeparationRad(u, v)).toBeCloseTo(eps, 13);
  });
});

describe('3. Textbook Worked Examples (Rinto Anugraha & Meeus & Duffett-Smith)', () => {
  it('reproduces Rinto Anugraha §1.3.3–1.3.4 (17 Aug 1945 10:00 WIB Jakarta)', () => {
    const jd0 = calendarUtcToJulianDate(1945, 8, 17, 0);
    expect(jd0).toBeCloseTo(2431684.5, 10);

    const jd3 = calendarUtcToJulianDate(1945, 8, 17, 3);
    const gmstHours = greenwichMeanSiderealTimeDeg(jd3) / 15;
    // Rinto p. 22: GST = 0h 40m 32.216s = 0.6756156 h
    expect(gmstHours).toBeCloseTo(0.675628, 4);

    const lstHours = localSiderealTimeDeg(gmstHours * 15, 106.85) / 15;
    // Rinto p. 24: LST = 7h 47m 56.261s = 7.79896 h
    expect(lstHours).toBeCloseTo(7.79896, 4);
  });

  it('reproduces Rinto Anugraha §2.4.1 (Ecliptic -> Equatorial Moon 25 Apr 2009)', () => {
    const res = transformCoordinates({
      sourceSystem: 'ecliptic',
      targetSystem: 'equatorial',
      input: {
        eclLonDeg: 39 + 27 / 60 + 54 / 3600,
        eclLatDeg: 4 + 59 / 60 + 18 / 3600,
      },
      observer: JAKARTA_OBSERVER,
      time: { year: 2009, month: 4, day: 25, hour: 17, minute: 48, second: 8, timezoneOffsetHours: 7 },
      modelMode: 'basic',
      customObliquityDeg: 23.439607,
      advancedOptions: DEFAULT_ADV,
    });
    expect(res.valid).toBe(true);
    // Rinto p. 58: Alpha = 35.389914° (2h 21m 34s), Delta = 19.369136° (19° 22' 9")
    expect(res.equatorial.raDeg).toBeCloseTo(35.389914, 3);
    expect(res.equatorial.decDeg).toBeCloseTo(19.369136, 3);
    // Rinto §2.4.3 p. 61: Horizon at Jakarta h = 0.7046°, A = 289.5679°
    expect(res.horizon.altitudeDeg).toBeCloseTo(0.7046, 2);
    expect(res.horizon.azimuthDeg).toBeCloseTo(289.5679, 2);
  });

  it('reproduces Rinto Anugraha §2.4.2 (Equatorial -> Ecliptic Sun 25 Apr 2009)', () => {
    const res = transformCoordinates({
      sourceSystem: 'equatorial',
      targetSystem: 'ecliptic',
      input: {
        raHours: 2 + 12 / 60 + 17.5 / 3600,
        decDeg: 13 + 18 / 60 + 40.3 / 3600,
      },
      observer: JAKARTA_OBSERVER,
      time: { year: 2009, month: 4, day: 25, hour: 17, minute: 48, second: 8, timezoneOffsetHours: 7 },
      modelMode: 'basic',
      customObliquityDeg: 23.439607,
      advancedOptions: DEFAULT_ADV,
    });
    expect(res.valid).toBe(true);
    // Rinto p. 59: Lambda = 35.366773°, Beta ≈ 0.000013°
    expect(res.ecliptic.lonDeg).toBeCloseTo(35.366773, 3);
    expect(Math.abs(res.ecliptic.latDeg)).toBeLessThan(0.001);
  });

  it('reproduces J2000 mean obliquity (Meeus Eq. 22.2)', () => {
    expect(meanObliquityDeg(0)).toBeCloseTo(23.439291111, 7);
  });
});

describe('4. All 6 Transformation Paths & Round-Trip Consistency', () => {
  const baseReq: Omit<TransformationRequest, 'sourceSystem' | 'targetSystem' | 'input'> = {
    observer: SURABAYA_OBSERVER,
    time: { year: 2026, month: 11, day: 10, hour: 8, minute: 0, second: 0, timezoneOffsetHours: 7 },
    modelMode: 'basic',
    advancedOptions: DEFAULT_ADV,
  };

  it('achieves sub-microarcsecond round-trip for Horizon -> Equatorial -> Horizon', () => {
    const fwd = transformCoordinates({
      ...baseReq,
      sourceSystem: 'horizon',
      targetSystem: 'equatorial',
      input: { altitudeDeg: 34.25, azimuthDeg: 115.6 },
    });
    const rev = transformCoordinates({
      ...baseReq,
      sourceSystem: 'equatorial',
      targetSystem: 'horizon',
      input: { raHours: fwd.equatorial.raHours, decDeg: fwd.equatorial.decDeg },
    });
    const sepArcsec = angularSeparationRad(fwd.vectors.horizon, rev.vectors.horizon) * RAD2ARCSEC;
    expect(sepArcsec).toBeLessThan(1e-9);
    expect(fwd.validation.roundTripErrorArcsec).toBeLessThan(1e-9);
    expect(rev.horizon.altitudeDeg).toBeCloseTo(34.25, 10);
    expect(rev.horizon.azimuthDeg).toBeCloseTo(115.6, 10);
  });

  it('achieves sub-microarcsecond round-trip for Equatorial -> Ecliptic -> Equatorial', () => {
    const fwd = transformCoordinates({
      ...baseReq,
      sourceSystem: 'equatorial',
      targetSystem: 'ecliptic',
      input: { raHours: 16.517386, decDeg: -26.489361 },
    });
    const rev = transformCoordinates({
      ...baseReq,
      sourceSystem: 'ecliptic',
      targetSystem: 'equatorial',
      input: { eclLonDeg: fwd.ecliptic.lonDeg, eclLatDeg: fwd.ecliptic.latDeg },
    });
    const sepArcsec = angularSeparationRad(fwd.vectors.equatorial, rev.vectors.equatorial) * RAD2ARCSEC;
    expect(sepArcsec).toBeLessThan(1e-9);
    expect(rev.equatorial.raHours).toBeCloseTo(16.517386, 10);
    expect(rev.equatorial.decDeg).toBeCloseTo(-26.489361, 10);
  });

  it('achieves sub-microarcsecond round-trip for Ecliptic -> Horizon -> Ecliptic across 0°/360° wrap', () => {
    const fwd = transformCoordinates({
      ...baseReq,
      sourceSystem: 'ecliptic',
      targetSystem: 'horizon',
      input: { eclLonDeg: 359.995, eclLatDeg: -4.25 },
    });
    const rev = transformCoordinates({
      ...baseReq,
      sourceSystem: 'horizon',
      targetSystem: 'ecliptic',
      input: { altitudeDeg: fwd.horizon.altitudeDeg, azimuthDeg: fwd.horizon.azimuthDeg },
    });
    const sepArcsec = angularSeparationRad(fwd.vectors.ecliptic, rev.vectors.ecliptic) * RAD2ARCSEC;
    expect(sepArcsec).toBeLessThan(1e-9);
    expect(rev.ecliptic.lonDeg).toBeCloseTo(359.995, 10);
    expect(rev.ecliptic.latDeg).toBeCloseTo(-4.25, 10);
  });

  it('generates non-empty structured Formula Trace across levels 1, 2, 3', () => {
    const res = transformCoordinates({
      ...baseReq,
      sourceSystem: 'equatorial',
      targetSystem: 'horizon',
      input: { raHours: 16.517386, decDeg: -26.489361 },
    });
    expect(res.trace.some((s) => s.level === 1)).toBe(true);
    expect(res.trace.some((s) => s.level === 2)).toBe(true);
    expect(res.trace.some((s) => s.level === 3)).toBe(true);
  });
});

describe('5. Singularities & Invalid Input Handling', () => {
  const baseReq = {
    observer: SURABAYA_OBSERVER,
    time: { year: 2026, month: 6, day: 21, hour: 12, minute: 0, second: 0, timezoneOffsetHours: 7 },
    modelMode: 'basic' as const,
    advancedOptions: DEFAULT_ADV,
  };

  it('flags Zenith (h = +90°) and Nadir (h = -90°) singularities explicitly', () => {
    const zenith = transformCoordinates({
      ...baseReq,
      sourceSystem: 'horizon',
      targetSystem: 'equatorial',
      input: { altitudeDeg: 90, azimuthDeg: 45 },
    });
    expect(zenith.valid).toBe(true);
    expect(zenith.status).toBe('singularity');
    expect(zenith.horizon.isAzimuthUndefined).toBe(true);
    // At Zenith, Declination MUST equal observer latitude!
    expect(zenith.equatorial.decDeg).toBeCloseTo(SURABAYA_OBSERVER.latitudeDeg, 9);

    const nadir = transformCoordinates({
      ...baseReq,
      sourceSystem: 'horizon',
      targetSystem: 'equatorial',
      input: { altitudeDeg: -90, azimuthDeg: 180 },
    });
    expect(nadir.horizon.isAzimuthUndefined).toBe(true);
    expect(nadir.equatorial.decDeg).toBeCloseTo(-SURABAYA_OBSERVER.latitudeDeg, 9);
  });

  it('flags NCP (δ = +90°) and NEP (β = +90°) singularities explicitly', () => {
    const ncp = transformCoordinates({
      ...baseReq,
      sourceSystem: 'equatorial',
      targetSystem: 'horizon',
      input: { raHours: 0, decDeg: 90 },
    });
    expect(ncp.equatorial.isRaUndefined).toBe(true);
    // Altitude of NCP equals observer latitude φ!
    expect(ncp.horizon.altitudeDeg).toBeCloseTo(SURABAYA_OBSERVER.latitudeDeg, 9);

    const nep = transformCoordinates({
      ...baseReq,
      sourceSystem: 'ecliptic',
      targetSystem: 'equatorial',
      input: { eclLonDeg: 0, eclLatDeg: 90 },
    });
    expect(nep.ecliptic.isLonUndefined).toBe(true);
    expect(nep.equatorial.decDeg).toBeCloseTo(90 - nep.timeState.obliquityDeg, 7);
  });

  it('rejects NaN, Infinity, and out-of-range inputs', () => {
    const bad = transformCoordinates({
      ...baseReq,
      sourceSystem: 'horizon',
      targetSystem: 'equatorial',
      input: { altitudeDeg: 95, azimuthDeg: Number.NaN },
    });
    expect(bad.valid).toBe(false);
    expect(bad.status).toBe('error');
    expect(bad.errors.length).toBeGreaterThanOrEqual(2);
  });
});

describe('6. Advanced Model & Geometric Measurement Lab & Ephemeris', () => {
  it('computes realistic atmospheric refraction (~34 arcmin at horizon)', () => {
    const rHorizon = refractionTrueToApparentArcmin(0, 1010, 10);
    expect(rHorizon).toBeGreaterThan(28);
    expect(rHorizon).toBeLessThan(36);
    const rZenith = refractionTrueToApparentArcmin(89.9, 1010, 10);
    expect(rZenith).toBeLessThan(0.05);
    const rInv = refractionApparentToTrueArcmin(30, 1010, 10);
    expect(rInv).toBeCloseTo(1.68, 1);
  });

  it('computes plane dihedral angles and spherical triangle Z-P-X', () => {
    const res = transformCoordinates({
      sourceSystem: 'equatorial',
      targetSystem: 'horizon',
      input: { raHours: 6, decDeg: 20 },
      observer: SURABAYA_OBSERVER,
      time: { year: 2026, month: 3, day: 20, hour: 18, minute: 0, second: 0, timezoneOffsetHours: 7 },
      modelMode: 'basic',
      advancedOptions: DEFAULT_ADV,
    });
    const planes = computeFundamentalPlaneAngles(res.matricesToHorizon);
    expect(planes.horizonVsEquatorDeg).toBeCloseTo(90 - Math.abs(SURABAYA_OBSERVER.latitudeDeg), 7);
    expect(planes.equatorVsEclipticDeg).toBeCloseTo(res.timeState.obliquityDeg, 7);

    const tri = solveAstronomicalTriangle(SURABAYA_OBSERVER.latitudeDeg, res.horizon, res.equatorial);
    expect(tri.elevatedPole).toBe('SCP');
    expect(tri.coLatitudeDeg).toBeCloseTo(90 - Math.abs(SURABAYA_OBSERVER.latitudeDeg), 7);

    const ptA = createMeasurementPointFromHorizonVec(
      'A',
      'Zenit',
      [0, 0, 1],
      res.matricesToHorizon,
      res.timeState.activeLstDeg,
      res.timeState.obliquityDeg,
    );
    const ptB = createMeasurementPointFromHorizonVec(
      'B',
      'Utara',
      [1, 0, 0],
      res.matricesToHorizon,
      res.timeState.activeLstDeg,
      res.timeState.obliquityDeg,
    );
    const meas = measureSphericalSeparation(ptA, ptB);
    expect(meas.angularSeparationDeg).toBeCloseTo(90, 9);
  });

  it('computes synchronized ephemeris for Sun, Moon (with phase), and planets', () => {
    const obsTime = { year: 2026, month: 6, day: 21, hour: 12, minute: 0, second: 0, timezoneOffsetHours: 7 };
    const ts = computeAstronomicalTimeState(obsTime, JAKARTA_OBSERVER, 'advanced');
    const bodies = computeAllCelestialBodies(obsTime, JAKARTA_OBSERVER, ts, false);

    expect(bodies.length).toBe(10);
    const sun = bodies.find((b) => b.id === 'Sun')!;
    const moon = bodies.find((b) => b.id === 'Moon')!;

    // June solstice: Sun declination should be near +23.44° and ecliptic longitude near 90°!
    expect(sun.equatorial.decDeg).toBeGreaterThan(23.3);
    expect(sun.equatorial.decDeg).toBeLessThan(23.5);
    expect(sun.ecliptic.lonDeg).toBeGreaterThan(89);
    expect(sun.ecliptic.lonDeg).toBeLessThan(91);
    expect(vecNorm(sun.vectors.horizon)).toBeCloseTo(1, 12);

    // Moon must have valid illumination fraction [0, 1] and realistic Earth-Moon distance (~356k - 407k km)
    expect(moon.moonPhase).toBeDefined();
    expect(moon.moonPhase!.illuminatedFraction).toBeGreaterThanOrEqual(0);
    expect(moon.moonPhase!.illuminatedFraction).toBeLessThanOrEqual(1);
    expect(moon.distanceKm).toBeGreaterThan(350000);
    expect(moon.distanceKm).toBeLessThan(415000);

    // Verify all 10 bodies have unit vectors
    for (const b of bodies) {
      expect(vecNorm(b.vectors.horizon)).toBeCloseTo(1, 12);
      expect(vecNorm(b.vectors.equatorial)).toBeCloseTo(1, 12);
      expect(vecNorm(b.vectors.ecliptic)).toBeCloseTo(1, 12);
      expect(Math.abs(b.horizon.altitudeDeg) * RAD2DEG).toBeGreaterThanOrEqual(0);
    }
  });
});
