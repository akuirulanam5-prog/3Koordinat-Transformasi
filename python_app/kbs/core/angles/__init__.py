"""Precision-safe angle utilities, sexagesimal formatting, and validation.

Internal angular unit across the mathematical engine: radians.
References: Meeus (1998) Ch. 1; Rinto Anugraha §1.3; Lawrence Ch. 2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

DEG2RAD: float = math.pi / 180.0
RAD2DEG: float = 180.0 / math.pi
HRS2DEG: float = 15.0
DEG2HRS: float = 1.0 / 15.0
HRS2RAD: float = 15.0 * math.pi / 180.0
RAD2HRS: float = 180.0 / (15.0 * math.pi)
ARCSEC2DEG: float = 1.0 / 3600.0
ARCMIN2DEG: float = 1.0 / 60.0
ARCSEC2RAD: float = DEG2RAD / 3600.0
RAD2ARCSEC: float = RAD2DEG * 3600.0
TWO_PI: float = 2.0 * math.pi


@dataclass(frozen=True)
class DmsAngle:
    sign: int  # +1 or -1
    degrees: int
    minutes: int
    seconds: float


@dataclass(frozen=True)
class HmsAngle:
    hours: int
    minutes: int
    seconds: float


def is_finite(value: float) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(float(value))


def deg_to_rad(deg: float) -> float:
    return float(deg) * DEG2RAD


def rad_to_deg(rad: float) -> float:
    return float(rad) * RAD2DEG


def hours_to_rad(hours: float) -> float:
    return float(hours) * HRS2RAD


def rad_to_hours(rad: float) -> float:
    return float(rad) * RAD2HRS


def hours_to_deg(hours: float) -> float:
    return float(hours) * HRS2DEG


def deg_to_hours(deg: float) -> float:
    return float(deg) * DEG2HRS


def normalize_angle(rad: float) -> float:
    """Normalize angle in radians to [0, 2π)."""
    m = math.fmod(rad, TWO_PI)
    if m < 0.0:
        m += TWO_PI
    return 0.0 if m >= TWO_PI or m == 0.0 else m


def normalize_degrees(deg: float) -> float:
    """Normalize angle in degrees to [0, 360)."""
    m = math.fmod(deg, 360.0)
    if m < 0.0:
        m += 360.0
    return 0.0 if m >= 360.0 or m == 0.0 else m


def normalize_hours(hours: float) -> float:
    """Normalize angle in hours to [0, 24)."""
    m = math.fmod(hours, 24.0)
    if m < 0.0:
        m += 24.0
    return 0.0 if m >= 24.0 or m == 0.0 else m


def wrap_signed_degrees(deg: float) -> float:
    """Wrap angle in degrees to [-180, +180)."""
    n = normalize_degrees(deg + 180.0) - 180.0
    return 180.0 if n == -180.0 else n


def wrap_signed_hours(hours: float) -> float:
    """Wrap hour angle in hours to [-12, +12)."""
    n = normalize_hours(hours + 12.0) - 12.0
    return 12.0 if n == -12.0 else n


def clamp_unit(val: float) -> float:
    if val > 1.0:
        return 1.0
    if val < -1.0:
        return -1.0
    return float(val)


def deg_to_dms(deg: float, sec_decimals: int = 2) -> DmsAngle:
    sign = -1 if deg < 0 else 1
    abs_deg = abs(float(deg))
    factor = 10 ** sec_decimals
    total_sec = round(abs_deg * 3600.0 * factor) / factor
    d = int(total_sec // 3600)
    rem = total_sec - d * 3600
    m = int(rem // 60)
    s = max(0.0, rem - m * 60)
    return DmsAngle(sign=sign, degrees=d, minutes=m, seconds=s)


def dms_to_deg(dms: DmsAngle) -> float:
    return dms.sign * (abs(dms.degrees) + abs(dms.minutes) / 60.0 + abs(dms.seconds) / 3600.0)


def deg_to_hms(deg: float, sec_decimals: int = 2) -> HmsAngle:
    hrs = normalize_hours(deg_to_hours(deg))
    factor = 10 ** sec_decimals
    total_sec = round(hrs * 3600.0 * factor) / factor
    if total_sec >= 86400.0:
        total_sec -= 86400.0
    h = int(total_sec // 3600)
    rem = total_sec - h * 3600
    m = int(rem // 60)
    s = max(0.0, rem - m * 60)
    return HmsAngle(hours=h, minutes=m, seconds=s)


def hms_to_deg(hms: HmsAngle) -> float:
    return normalize_degrees((hms.hours + hms.minutes / 60.0 + hms.seconds / 3600.0) * 15.0)


def format_dms(deg: float, sec_decimals: int = 2, show_plus: bool = False) -> str:
    if not is_finite(deg):
        return "Tidak valid"
    dms = deg_to_dms(deg, sec_decimals)
    prefix = "−" if dms.sign < 0 else ("+" if show_plus else "")
    width = 3 + sec_decimals if sec_decimals > 0 else 2
    return f"{prefix}{dms.degrees}° {dms.minutes:02d}′ {dms.seconds:0{width}.{sec_decimals}f}″"


def format_hms(deg: float, sec_decimals: int = 2) -> str:
    if not is_finite(deg):
        return "Tidak valid"
    hms = deg_to_hms(deg, sec_decimals)
    width = 3 + sec_decimals if sec_decimals > 0 else 2
    return f"{hms.hours:02d}h {hms.minutes:02d}m {hms.seconds:0{width}.{sec_decimals}f}s"


def format_signed_hms(hours: float, sec_decimals: int = 1) -> str:
    if not is_finite(hours):
        return "Tidak valid"
    sign = "−" if hours < 0 else "+"
    hms = deg_to_hms(abs(hours) * 15.0, sec_decimals)
    width = 3 + sec_decimals if sec_decimals > 0 else 2
    return f"{sign}{hms.hours:02d}h {hms.minutes:02d}m {hms.seconds:0{width}.{sec_decimals}f}s"


def format_deg(deg: float, decimals: int = 4, show_plus: bool = False) -> str:
    if not is_finite(deg):
        return "Tidak valid"
    prefix = "+" if show_plus and deg > 0 else ""
    return f"{prefix}{deg:.{decimals}f}°"


def validate_range(value: float, vmin: float, vmax: float, field_name: str) -> Optional[str]:
    if not is_finite(value):
        return f"{field_name} harus berupa bilangan real valid (bukan NaN/Infinity)."
    if value < vmin or value > vmax:
        return f"{field_name} ({value}) berada di luar rentang [{vmin}, {vmax}]."
    return None
