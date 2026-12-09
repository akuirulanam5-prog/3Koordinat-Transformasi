/**
 * Precision-safe angle utilities, unit conversions, sexagesimal formatting,
 * and strict numerical validation.
 *
 * Internal angular unit across the entire mathematical engine: radians.
 * Reference: Meeus (1998) Ch. 1; Rinto Anugraha §1.3; Lawrence Ch. 2.
 */

export const DEG2RAD = Math.PI / 180;
export const RAD2DEG = 180 / Math.PI;
export const HRS2DEG = 15;
export const DEG2HRS = 1 / 15;
export const HRS2RAD = (15 * Math.PI) / 180;
export const RAD2HRS = 180 / (15 * Math.PI);
export const ARCSEC2DEG = 1 / 3600;
export const ARCMIN2DEG = 1 / 60;
export const ARCSEC2RAD = DEG2RAD / 3600;
export const RAD2ARCSEC = RAD2DEG * 3600;

export const TWO_PI = 2 * Math.PI;
export const HALF_PI = Math.PI / 2;

export interface DmsAngle {
  sign: 1 | -1;
  degrees: number;
  minutes: number;
  seconds: number;
}

export interface HmsAngle {
  hours: number;
  minutes: number;
  seconds: number;
}

export function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

export function degToRad(deg: number): number {
  return deg * DEG2RAD;
}

export function radToDeg(rad: number): number {
  return rad * RAD2DEG;
}

export function hoursToRad(hours: number): number {
  return hours * HRS2RAD;
}

export function radToHours(rad: number): number {
  return rad * RAD2HRS;
}

export function hoursToDeg(hours: number): number {
  return hours * HRS2DEG;
}

export function degToHours(deg: number): number {
  return deg * DEG2HRS;
}

/** Normalize angle in radians to [0, 2π). */
export function normalizeRadians(rad: number): number {
  const m = rad % TWO_PI;
  return m < 0 ? m + TWO_PI : m === 0 ? 0 : m;
}

/** Normalize angle in degrees to [0, 360). */
export function normalizeDegrees(deg: number): number {
  const m = deg % 360;
  const res = m < 0 ? m + 360 : m === 0 ? 0 : m;
  return res >= 360 ? 0 : res;
}

/** Normalize hours to [0, 24). */
export function normalizeHours(hours: number): number {
  const m = hours % 24;
  const res = m < 0 ? m + 24 : m === 0 ? 0 : m;
  return res >= 24 ? 0 : res;
}

/** Wrap angle in degrees to [-180, +180). */
export function wrapSignedDegrees(deg: number): number {
  const n = normalizeDegrees(deg + 180) - 180;
  return n === -180 ? 180 : n;
}

/** Wrap hour angle in hours to [-12, +12). */
export function wrapSignedHours(hours: number): number {
  const n = normalizeHours(hours + 12) - 12;
  return n === -12 ? 12 : n;
}

/** Clamp value safely to [-1, +1] for inverse trig functions (asin/acos). */
export function clampUnit(v: number): number {
  if (v > 1) return 1;
  if (v < -1) return -1;
  return v;
}

/** Convert decimal degrees to DMS structure with carry-safe rounding. */
export function degToDms(deg: number, secDecimals = 2): DmsAngle {
  const sign: 1 | -1 = deg < 0 ? -1 : 1;
  const absDeg = Math.abs(deg);
  const factor = Math.pow(10, secDecimals);
  const totalSecRounded = Math.round(absDeg * 3600 * factor) / factor;

  const degrees = Math.floor(totalSecRounded / 3600);
  const remAfterDeg = totalSecRounded - degrees * 3600;
  const minutes = Math.floor(remAfterDeg / 60);
  const seconds = Math.max(0, remAfterDeg - minutes * 60);

  return { sign, degrees, minutes, seconds };
}

/** Convert DMS structure to signed decimal degrees. */
export function dmsToDeg(dms: DmsAngle): number {
  return dms.sign * (Math.abs(dms.degrees) + Math.abs(dms.minutes) / 60 + Math.abs(dms.seconds) / 3600);
}

/** Convert degrees [0, 360) to HMS structure with carry-safe rounding. */
export function degToHms(deg: number, secDecimals = 2): HmsAngle {
  const hrs = normalizeHours(degToHours(deg));
  const factor = Math.pow(10, secDecimals);
  let totalSecRounded = Math.round(hrs * 3600 * factor) / factor;
  if (totalSecRounded >= 86400) totalSecRounded -= 86400;

  const hours = Math.floor(totalSecRounded / 3600);
  const remAfterHrs = totalSecRounded - hours * 3600;
  const minutes = Math.floor(remAfterHrs / 60);
  const seconds = Math.max(0, remAfterHrs - minutes * 60);

  return { hours, minutes, seconds };
}

/** Convert HMS structure to degrees [0, 360). */
export function hmsToDeg(hms: HmsAngle): number {
  const hrs = hms.hours + hms.minutes / 60 + hms.seconds / 3600;
  return normalizeDegrees(hrs * 15);
}

/** Format decimal degrees as ±DD° MM' SS.ss". */
export function formatDms(deg: number, secDecimals = 2, showPlus = false): string {
  if (!Number.isFinite(deg)) return 'Tidak valid';
  const { sign, degrees, minutes, seconds } = degToDms(deg, secDecimals);
  const prefix = sign < 0 ? '−' : showPlus ? '+' : '';
  const mStr = String(minutes).padStart(2, '0');
  const sFixed = seconds.toFixed(secDecimals).padStart(secDecimals > 0 ? 3 + secDecimals : 2, '0');
  return `${prefix}${degrees}° ${mStr}′ ${sFixed}″`;
}

/** Format degrees as HHh MMm SS.ss s (Right Ascension / LST). */
export function formatHms(deg: number, secDecimals = 2): string {
  if (!Number.isFinite(deg)) return 'Tidak valid';
  const { hours, minutes, seconds } = degToHms(deg, secDecimals);
  const hStr = String(hours).padStart(2, '0');
  const mStr = String(minutes).padStart(2, '0');
  const sFixed = seconds.toFixed(secDecimals).padStart(secDecimals > 0 ? 3 + secDecimals : 2, '0');
  return `${hStr}h ${mStr}m ${sFixed}s`;
}

/** Format signed hour angle in hours [-12h, +12h] or [0h, 24h]. */
export function formatSignedHms(hours: number, secDecimals = 1): string {
  if (!Number.isFinite(hours)) return 'Tidak valid';
  const sign = hours < 0 ? '−' : '+';
  const absH = Math.abs(hours);
  const { hours: hh, minutes: mm, seconds: ss } = degToHms(absH * 15, secDecimals);
  const hStr = String(hh).padStart(2, '0');
  const mStr = String(mm).padStart(2, '0');
  const sFixed = ss.toFixed(secDecimals).padStart(secDecimals > 0 ? 3 + secDecimals : 2, '0');
  return `${sign}${hStr}h ${mStr}m ${sFixed}s`;
}

export function formatDeg(deg: number, decimals = 4, showPlus = false): string {
  if (!Number.isFinite(deg)) return 'Tidak valid';
  const prefix = showPlus && deg > 0 ? '+' : '';
  return `${prefix}${deg.toFixed(decimals)}°`;
}

export function validateRange(
  value: number,
  min: number,
  max: number,
  fieldName: string,
): string | null {
  if (!isFiniteNumber(value)) {
    return `${fieldName} harus berupa bilangan real yang valid (bukan NaN atau tak hingga).`;
  }
  if (value < min || value > max) {
    return `${fieldName} (${value}) berada di luar rentang valid [${min}, ${max}].`;
  }
  return null;
}
