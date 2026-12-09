import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { computeAstronomicalTimeState } from '@/core/astronomical-time';
import { computeAllCelestialBodies } from '@/core/ephemeris';
import { transformCoordinates } from '@/core/transformations';
import { angularSeparationRad } from '@/core/vectors';
import { DEG2RAD, RAD2ARCSEC } from '@/core/angles';
import { eclipticToVector, horizonToVector } from '@/core/coordinate-frames';

interface AstropyBenchmark {
  astropy_version: string;
  cases: {
    name: string;
    jd_utc: number;
    astropy_gmst_deg: number;
    meeus_gmst_deg: number;
    gmst_diff_seconds_of_time: number;
    astropy_gast_deg: number;
    astropy_lst_deg: number;
    astropy_alt_deg: number;
    astropy_az_deg: number;
    astropy_ecl_lon_deg: number;
    astropy_ecl_lat_deg: number;
  }[];
  ephemeris_checks: {
    body: string;
    astropy_ra_h: number;
    astropy_dec_deg: number;
    astropy_alt_deg: number;
    astropy_az_deg: number;
    astropy_ecl_lon_deg: number;
    astropy_ecl_lat_deg: number;
  }[];
}

const benchPath = path.resolve(process.cwd(), 'validation/astropy/astropy_reference.json');
const benchmark: AstropyBenchmark = JSON.parse(readFileSync(benchPath, 'utf-8'));

const CASE_INPUTS = [
  {
    name: 'Surabaya_2026-11-10_01UT',
    time: { year: 2026, month: 11, day: 10, hour: 1, minute: 0, second: 0, timezoneOffsetHours: 0 },
    observer: { name: 'Surabaya', latitudeDeg: -7.3218333333, longitudeDeg: 112.7336416667, elevationM: 10, timezoneOffsetHours: 0 },
    raHours: 16.5173861111,
    decDeg: -26.4893611111,
  },
  {
    name: 'Jakarta_2026-06-21_05UT',
    time: { year: 2026, month: 6, day: 21, hour: 5, minute: 0, second: 0, timezoneOffsetHours: 0 },
    observer: { name: 'Jakarta', latitudeDeg: -6.15, longitudeDeg: 106.85, elevationM: 10, timezoneOffsetHours: 0 },
    raHours: 6.0,
    decDeg: 23.44,
  },
  {
    name: 'Greenwich_2025-03-20_12UT',
    time: { year: 2025, month: 3, day: 20, hour: 12, minute: 0, second: 0, timezoneOffsetHours: 0 },
    observer: { name: 'Greenwich', latitudeDeg: 51.4769, longitudeDeg: 0.0, elevationM: 46, timezoneOffsetHours: 0 },
    raHours: 0.0,
    decDeg: 0.0,
  },
  {
    name: 'MaunaKea_2026-01-15_06UT',
    time: { year: 2026, month: 1, day: 15, hour: 6, minute: 0, second: 0, timezoneOffsetHours: 0 },
    observer: { name: 'MaunaKea', latitudeDeg: 19.8207, longitudeDeg: -155.4681, elevationM: 4205, timezoneOffsetHours: 0 },
    raHours: 5.919528,
    decDeg: 7.407064,
  },
];

describe('Independent Cross-Validation vs Astropy 6.1.7', () => {
  it('matches Astropy ICRS -> AltAz (pressure=0) & GeocentricTrueEcliptic within documented offline IAU 1976/1980 tolerances', () => {
    for (const c of CASE_INPUTS) {
      const ref = benchmark.cases.find((x) => x.name === c.name)!;
      const res = transformCoordinates({
        sourceSystem: 'equatorial',
        targetSystem: 'horizon',
        input: { raHours: c.raHours, decDeg: c.decDeg },
        observer: c.observer,
        time: c.time,
        modelMode: 'advanced',
        advancedOptions: {
          equatorialEpoch: 'j2000',
          enableAberration: true,
          refraction: { enabled: false, pressureHpa: 1010, temperatureC: 10 },
        },
      });

      expect(res.valid).toBe(true);
      expect(res.timeState.jdUtc).toBeCloseTo(ref.jd_utc, 8);

      // Horizon angular separation vs Astropy (accounts for UT1-UTC offline approximation <0.9s + polar motion)
      const vOurHor = horizonToVector(res.horizon.altitudeDeg * DEG2RAD, res.horizon.azimuthDeg * DEG2RAD);
      const vRefHor = horizonToVector(ref.astropy_alt_deg * DEG2RAD, ref.astropy_az_deg * DEG2RAD);
      const horSepArcsec = angularSeparationRad(vOurHor, vRefHor) * RAD2ARCSEC;
      // Documented offline bound: <= 20 arcsec (typically 1-5 arcsec)
      expect(horSepArcsec).toBeLessThan(20);

      // Ecliptic of date angular separation vs Astropy GeocentricTrueEcliptic
      const vOurEcl = eclipticToVector(res.ecliptic.lonDeg * DEG2RAD, res.ecliptic.latDeg * DEG2RAD);
      const vRefEcl = eclipticToVector(ref.astropy_ecl_lon_deg * DEG2RAD, ref.astropy_ecl_lat_deg * DEG2RAD);
      const eclSepArcsec = angularSeparationRad(vOurEcl, vRefEcl) * RAD2ARCSEC;
      // Documented bound: <= 5 arcsec (IAU 1976/1980 short series vs IAU 2006/2000A)
      expect(eclSepArcsec).toBeLessThan(5);
    }
  });

  it('matches Astropy Solar System ephemeris (Sun, Moon, Mars, Jupiter, Saturn) within ephemeris tolerances', () => {
    const obsTime = { year: 2026, month: 6, day: 21, hour: 5, minute: 0, second: 0, timezoneOffsetHours: 0 };
    const observer = { name: 'Jakarta', latitudeDeg: -6.15, longitudeDeg: 106.85, elevationM: 10, timezoneOffsetHours: 0 };
    const ts = computeAstronomicalTimeState(obsTime, observer, 'advanced');
    const bodies = computeAllCelestialBodies(obsTime, observer, ts, false);

    const mapName: Record<string, string> = {
      sun: 'Sun',
      moon: 'Moon',
      mars: 'Mars',
      jupiter: 'Jupiter',
      saturn: 'Saturn',
    };

    for (const ref of benchmark.ephemeris_checks) {
      const b = bodies.find((x) => x.id === mapName[ref.body])!;
      const vOurHor = horizonToVector(b.horizon.altitudeDeg * DEG2RAD, b.horizon.azimuthDeg * DEG2RAD);
      const vRefHor = horizonToVector(ref.astropy_alt_deg * DEG2RAD, ref.astropy_az_deg * DEG2RAD);
      const sepArcsec = angularSeparationRad(vOurHor, vRefHor) * RAD2ARCSEC;
      // Astronomy Engine (VSOP87/ELP-MPP02) vs Astropy builtin ERFA ephemeris: well within 60 arcsec
      expect(sepArcsec).toBeLessThan(60);
    }
  });
});
