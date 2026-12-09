/**
 * Astronomical Time Systems:
 * - Local Civil Time <-> UTC
 * - Julian Date (JD) & Julian Ephemeris Date (JDE / TT)
 * - Delta T estimation (Espenak & Meeus)
 * - Greenwich Mean Sidereal Time (GMST — Meeus Eq. 12.4 & Rinto §1.3.3)
 * - Nutation (Δψ, Δε) & Mean/True Obliquity (Meeus Ch. 22)
 * - Greenwich Apparent Sidereal Time (GAST)
 * - Local Sidereal Time (LST)
 *
 * References:
 * - Jean Meeus, Astronomical Algorithms (1998), Ch. 7, 12, 22
 * - Rinto Anugraha, Mekanika Benda Langit, Bab 1.1, 1.3.1, 1.3.3, 1.3.4
 * - J. L. Lawrence, Celestial Calculations (2019), Ch. 3
 */

import {
  ARCSEC2DEG,
  DEG2RAD,
  degToHours,
  normalizeDegrees,
  normalizeHours,
  validateRange,
} from '../angles';

export interface ObserverLocation {
  name: string;
  latitudeDeg: number; // +North, -South [-90, +90]
  longitudeDeg: number; // +East, -West [-180, +180] (IAU 1982)
  elevationM: number; // meters above mean sea level
  timezoneOffsetHours: number; // e.g., +7 for WIB
}

export interface ObservationTime {
  year: number;
  month: number; // 1..12
  day: number; // 1..31
  hour: number; // 0..23 (Local Civil Time)
  minute: number; // 0..59
  second: number; // 0..59.999
  timezoneOffsetHours: number; // UTC offset in hours
}

export interface NutationResult {
  deltaPsiArcsec: number;
  deltaEpsArcsec: number;
  deltaPsiDeg: number;
  deltaEpsDeg: number;
  meanObliquityDeg: number;
  trueObliquityDeg: number;
}

export interface AstronomicalTimeState {
  utcDate: Date;
  utcIso: string;
  jdUtc: number;
  deltaTSeconds: number;
  jdeTt: number;
  julianCenturiesUt: number;
  julianCenturiesTt: number;
  gmstDeg: number;
  gmstHours: number;
  gastDeg: number;
  gastHours: number;
  lmstDeg: number;
  lmstHours: number;
  lastDeg: number;
  lastHours: number;
  /** Active LST used by transformation engine (LMST in basic, LAST in advanced) */
  activeLstDeg: number;
  activeLstHours: number;
  nutation: NutationResult;
  obliquityDeg: number;
  siderealModelLabel: string;
}

export const J2000_JD = 2451545.0;
export const DAYS_PER_JULIAN_CENTURY = 36525.0;
export const OBLIQUITY_J2000_DEG = 23 + 26 / 60 + 21.448 / 3600; // 23.439291111...°

export function validateObserver(obs: ObserverLocation): string[] {
  const errors: string[] = [];
  const eLat = validateRange(obs.latitudeDeg, -90, 90, 'Lintang pengamat (φ)');
  const eLon = validateRange(obs.longitudeDeg, -180, 180, 'Bujur pengamat (λ)');
  const eElev = validateRange(obs.elevationM, -500, 10000, 'Elevasi pengamat');
  const eTz = validateRange(obs.timezoneOffsetHours, -12, 14, 'Zona waktu (UTC offset)');
  if (eLat) errors.push(eLat);
  if (eLon) errors.push(eLon);
  if (eElev) errors.push(eElev);
  if (eTz) errors.push(eTz);
  return errors;
}

/**
 * Convert Local Civil Time (ObservationTime) to exact UTC JS Date object.
 */
export function localTimeToUtcDate(t: ObservationTime): Date {
  const localMs = Date.UTC(
    t.year,
    t.month - 1,
    t.day,
    t.hour,
    t.minute,
    Math.floor(t.second),
    Math.round((t.second - Math.floor(t.second)) * 1000),
  );
  const utcMs = localMs - t.timezoneOffsetHours * 3600 * 1000;
  return new Date(utcMs);
}

/**
 * Compute Julian Date (JD) from Gregorian calendar UTC date components.
 * Reference: Meeus (1998) Ch. 7, Eq. (7.1), pp. 60–61; Rinto Anugraha §1.1.
 */
export function calendarUtcToJulianDate(
  year: number,
  month: number,
  day: number,
  utHours = 0,
): number {
  let y = year;
  let m = month;
  if (m <= 2) {
    y -= 1;
    m += 12;
  }
  const d = day + utHours / 24;
  // Gregorian calendar reform cutoff: Oct 15, 1582
  const isGregorian =
    year > 1582 || (year === 1582 && (month > 10 || (month === 10 && day >= 15)));
  const A = Math.floor(y / 100);
  const B = isGregorian ? 2 - A + Math.floor(A / 4) : 0;

  return (
    Math.floor(365.25 * (y + 4716)) +
    Math.floor(30.6001 * (m + 1)) +
    d +
    B -
    1524.5
  );
}

/** Convert JS UTC Date to Julian Date. */
export function dateToJulianDate(utcDate: Date): number {
  const utHours =
    utcDate.getUTCHours() +
    utcDate.getUTCMinutes() / 60 +
    (utcDate.getUTCSeconds() + utcDate.getUTCMilliseconds() / 1000) / 3600;
  return calendarUtcToJulianDate(
    utcDate.getUTCFullYear(),
    utcDate.getUTCMonth() + 1,
    utcDate.getUTCDate(),
    utHours,
  );
}

export function julianCenturiesFromJ2000(jd: number): number {
  return (jd - J2000_JD) / DAYS_PER_JULIAN_CENTURY;
}

/**
 * Estimate ΔT = TT - UT1 (seconds) using NASA/Espenak & Meeus polynomial approximations.
 * Documented offline estimate (when IERS bulletins are unavailable).
 */
export function estimateDeltaTSeconds(yearDecimal: number): number {
  const y = yearDecimal;
  if (y >= 2005 && y < 2050) {
    const t = y - 2000;
    return 62.92 + 0.32217 * t + 0.005589 * t * t;
  }
  if (y >= 2050 && y <= 2150) {
    return -20 + 32 * Math.pow((y - 1820) / 100, 2) - 0.5628 * (2150 - y);
  }
  if (y >= 1986 && y < 2005) {
    const t = y - 2000;
    return (
      63.86 +
      0.3345 * t -
      0.060374 * t * t +
      0.0017275 * t ** 3 +
      0.000651814 * t ** 4 +
      0.00002373599 * t ** 5
    );
  }
  if (y >= 1961 && y < 1986) {
    const t = y - 1975;
    return 45.45 + 1.067 * t - (t * t) / 260 - (t ** 3) / 718;
  }
  if (y >= 1900 && y < 1961) {
    const t = (y - 1900) / 100;
    return -2.79 + 149.41 * t - 598.939 * t ** 2 + 619.66 * t ** 3 - 197.0 * t ** 4;
  }
  const u = (y - 1820) / 100;
  return -20 + 32 * u * u;
}

/**
 * Greenwich Mean Sidereal Time (GMST) in degrees [0, 360).
 * Reference: Meeus (1998) Ch. 12, Eq. (12.4), p. 88.
 */
export function greenwichMeanSiderealTimeDeg(jdUt: number): number {
  const T = julianCenturiesFromJ2000(jdUt);
  const theta0 =
    280.46061837 +
    360.98564736629 * (jdUt - J2000_JD) +
    0.000387933 * T * T -
    (T * T * T) / 38710000;
  return normalizeDegrees(theta0);
}

/**
 * Mean Obliquity of the Ecliptic (ε₀) in degrees.
 * Reference: Meeus (1998) Ch. 22, Eq. (22.2), p. 147; Lawrence Eq. (4.8.2), p. 93.
 */
export function meanObliquityDeg(T: number): number {
  const arcsec =
    23 * 3600 + 26 * 60 + 21.448 - 46.815 * T - 0.00059 * T * T + 0.001813 * T * T * T;
  return arcsec * ARCSEC2DEG;
}

/**
 * Nutation in longitude (Δψ) and obliquity (Δε) using Meeus Ch. 22 p. 144 short series
 * (accuracy ~0.5" in Δψ and ~0.1" in Δε).
 */
export function computeNutation(T: number): NutationResult {
  const omega = normalizeDegrees(125.04452 - 1934.136261 * T) * DEG2RAD;
  const Lsun = normalizeDegrees(280.4665 + 36000.7698 * T) * DEG2RAD;
  const Lmoon = normalizeDegrees(218.3165 + 481267.8813 * T) * DEG2RAD;

  const deltaPsiArcsec =
    -17.2 * Math.sin(omega) -
    1.32 * Math.sin(2 * Lsun) -
    0.23 * Math.sin(2 * Lmoon) +
    0.21 * Math.sin(2 * omega);

  const deltaEpsArcsec =
    9.2 * Math.cos(omega) +
    0.57 * Math.cos(2 * Lsun) +
    0.1 * Math.cos(2 * Lmoon) -
    0.09 * Math.cos(2 * omega);

  const eps0 = meanObliquityDeg(T);
  const deltaPsiDeg = deltaPsiArcsec * ARCSEC2DEG;
  const deltaEpsDeg = deltaEpsArcsec * ARCSEC2DEG;

  return {
    deltaPsiArcsec,
    deltaEpsArcsec,
    deltaPsiDeg,
    deltaEpsDeg,
    meanObliquityDeg: eps0,
    trueObliquityDeg: eps0 + deltaEpsDeg,
  };
}

/**
 * Greenwich Apparent Sidereal Time (GAST) = GMST + Δψ cos(ε_true) [degrees].
 * Reference: Meeus (1998) Ch. 12, p. 88.
 */
export function greenwichApparentSiderealTimeDeg(
  gmstDeg: number,
  nutation: NutationResult,
): number {
  const eqEquinoxesDeg = nutation.deltaPsiDeg * Math.cos(nutation.trueObliquityDeg * DEG2RAD);
  return normalizeDegrees(gmstDeg + eqEquinoxesDeg);
}

/**
 * Local Sidereal Time (LST) in degrees [0, 360) for East-positive geographic longitude.
 * Reference: Rinto Anugraha §1.3.4 p. 23; Lawrence §3.12 p. 49.
 */
export function localSiderealTimeDeg(gstDeg: number, longitudeEastDeg: number): number {
  return normalizeDegrees(gstDeg + longitudeEastDeg);
}

/**
 * Compute full astronomical time state from ObservationTime, ObserverLocation, and model mode.
 */
export function computeAstronomicalTimeState(
  obsTime: ObservationTime,
  observer: ObserverLocation,
  modelMode: 'basic' | 'advanced',
  customObliquityDeg?: number | null,
): AstronomicalTimeState {
  const utcDate = localTimeToUtcDate(obsTime);
  const jdUtc = dateToJulianDate(utcDate);
  const yearDecimal =
    utcDate.getUTCFullYear() + (utcDate.getUTCMonth() + (utcDate.getUTCDate() - 1) / 30.4375) / 12;
  const deltaTSeconds = estimateDeltaTSeconds(yearDecimal);
  const jdeTt = jdUtc + deltaTSeconds / 86400;

  const julianCenturiesUt = julianCenturiesFromJ2000(jdUtc);
  const julianCenturiesTt = julianCenturiesFromJ2000(jdeTt);

  const gmstDeg = greenwichMeanSiderealTimeDeg(jdUtc);
  const gmstHours = normalizeHours(degToHours(gmstDeg));
  const nutation = computeNutation(julianCenturiesTt);
  const gastDeg = greenwichApparentSiderealTimeDeg(gmstDeg, nutation);
  const gastHours = normalizeHours(degToHours(gastDeg));

  const lmstDeg = localSiderealTimeDeg(gmstDeg, observer.longitudeDeg);
  const lmstHours = normalizeHours(degToHours(lmstDeg));
  const lastDeg = localSiderealTimeDeg(gastDeg, observer.longitudeDeg);
  const lastHours = normalizeHours(degToHours(lastDeg));

  const activeLstDeg = modelMode === 'advanced' ? lastDeg : lmstDeg;
  const activeLstHours = modelMode === 'advanced' ? lastHours : lmstHours;

  const obliquityDeg =
    customObliquityDeg !== undefined && customObliquityDeg !== null && Number.isFinite(customObliquityDeg)
      ? customObliquityDeg
      : modelMode === 'advanced'
        ? nutation.trueObliquityDeg
        : nutation.meanObliquityDeg;

  const siderealModelLabel =
    modelMode === 'advanced'
      ? 'GAST / LAST (Meeus Eq. 12.4 + Equation of Equinoxes, UT1≈UTC)'
      : 'GMST / LMST (Meeus Eq. 12.4 / Rinto §1.3.3, UT1≈UTC)';

  return {
    utcDate,
    utcIso: utcDate.toISOString(),
    jdUtc,
    deltaTSeconds,
    jdeTt,
    julianCenturiesUt,
    julianCenturiesTt,
    gmstDeg,
    gmstHours,
    gastDeg,
    gastHours,
    lmstDeg,
    lmstHours,
    lastDeg,
    lastHours,
    activeLstDeg,
    activeLstHours,
    nutation,
    obliquityDeg,
    siderealModelLabel,
  };
}
