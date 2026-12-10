"""Observer Location Engine: Automatic Detection, Manual (Decimal/DMS), and Offline World Capitals Database."""

from __future__ import annotations

import json
import math
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple
from zoneinfo import ZoneInfo

from kbs.core.astronomical_time import ObserverLocation

LocationSourceType = Literal[
    "Windows Location Service",
    "IP-based Approximate Location",
    "Country Capital Database",
    "Manual Entry",
    "Manual Fallback",
]


@dataclass(frozen=True)
class CapitalEntry:
    country: str
    iso2: str
    iso3: str
    capital: str
    region: str
    latitude: float
    longitude: float
    elevation_m: float
    iana_timezone: str
    category: Literal["sovereign", "territory"]
    notes: str = ""
    source: str = "Natural Earth / GeoNames / UNGEGN"
    verified: bool = True


@dataclass(frozen=True)
class AutoLocationResult:
    success: bool
    source: LocationSourceType
    observer: Optional[ObserverLocation]
    country: str
    city: str
    iana_timezone: str
    accuracy_note: str
    message: str


def _resolve_location_db_path() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = Path(getattr(sys, "_MEIPASS")) / "assets" / "location_database" / "world_capitals.json"
        if p.exists():
            return p
    return Path(__file__).resolve().parents[3] / "assets" / "location_database" / "world_capitals.json"


_CACHED_CAPITALS: Optional[List[CapitalEntry]] = None
_CACHED_META: Dict[str, str] = {}


def load_world_capitals() -> List[CapitalEntry]:
    """Load offline world capitals & territories database."""
    global _CACHED_CAPITALS, _CACHED_META
    if _CACHED_CAPITALS is not None:
        return _CACHED_CAPITALS

    path = _resolve_location_db_path()
    raw = json.loads(path.read_text(encoding="utf-8"))
    _CACHED_META = dict(raw.get("metadata", {}))
    entries: List[CapitalEntry] = []
    for item in raw.get("entries", []):
        entries.append(
            CapitalEntry(
                country=str(item["country"]),
                iso2=str(item["iso2"]),
                iso3=str(item["iso3"]),
                capital=str(item["capital"]),
                region=str(item["region"]),
                latitude=float(item["latitude"]),
                longitude=float(item["longitude"]),
                elevation_m=float(item.get("elevation_m", 0.0)),
                iana_timezone=str(item["iana_timezone"]),
                category="territory" if item.get("category") == "territory" else "sovereign",
                notes=str(item.get("notes", "")),
                source=str(item.get("source", _CACHED_META.get("source", "GeoNames/Natural Earth"))),
                verified=bool(item.get("verified", True)),
            )
        )
    entries.sort(key=lambda e: (0 if e.category == "sovereign" else 1, e.country.lower()))
    _CACHED_CAPITALS = entries
    return entries


def get_database_metadata() -> Dict[str, str]:
    load_world_capitals()
    return dict(_CACHED_META)


def search_capitals(
    query: str = "",
    region: str = "All",
    category: str = "all",
) -> List[CapitalEntry]:
    """Fast case-insensitive search across country name, capital, and ISO codes."""
    q = query.strip().lower()
    out: List[CapitalEntry] = []
    for e in load_world_capitals():
        if region != "All" and e.region != region:
            continue
        if category != "all" and e.category != category:
            continue
        if q:
            hay = f"{e.country} {e.capital} {e.iso2} {e.iso3} {e.region}".lower()
            if q not in hay:
                continue
        out.append(e)
    return out


def get_regions() -> List[str]:
    regs = sorted({e.region for e in load_world_capitals()})
    return ["All"] + regs


def timezone_offset_hours(iana_tz: str, ref_dt: Optional[datetime] = None) -> float:
    """Resolve UTC offset in hours for an IANA timezone at `ref_dt` (defaults to current UTC)."""
    try:
        tz = ZoneInfo(iana_tz)
        dt = (ref_dt or datetime.now(timezone.utc)).astimezone(tz)
        off = dt.utcoffset()
        if off is not None:
            return round(off.total_seconds() / 3600.0, 2)
    except Exception:
        pass
    return 0.0


def entry_to_observer(entry: CapitalEntry, ref_dt: Optional[datetime] = None) -> ObserverLocation:
    tz_off = timezone_offset_hours(entry.iana_timezone, ref_dt)
    return ObserverLocation(
        name=f"{entry.capital}, {entry.country}",
        latitude_deg=entry.latitude,
        longitude_deg=entry.longitude,
        elevation_m=entry.elevation_m,
        timezone_offset_hours=tz_off,
    )


def _try_windows_location_service(timeout_sec: float = 8.0) -> Optional[Tuple[float, float, float, float]]:
    """Attempt Windows Location Service with cold-start polling so 1st click succeeds immediately."""
    if sys.platform != "win32":
        return None
    ps = (
        "Add-Type -AssemblyName System.Device; "
        "$w = New-Object System.Device.Location.GeoCoordinateWatcher([System.Device.Location.GeoPositionAccuracy]::Default); "
        "$w.Start($false); "
        "for ($i = 0; $i -lt 24; $i++) { "
        "  $c = $w.Position.Location; "
        "  if (-not $c.IsUnknown) { break }; "
        "  Start-Sleep -Milliseconds 250 "
        "}; "
        "$c = $w.Position.Location; "
        "if (-not $c.IsUnknown) { "
        "  $alt = if ([double]::IsNaN($c.Altitude)) { 0 } else { $c.Altitude }; "
        "  $acc = if ([double]::IsNaN($c.HorizontalAccuracy)) { 0 } else { $c.HorizontalAccuracy }; "
        "  Write-Output \"$($c.Latitude)|$($c.Longitude)|$alt|$acc\" "
        "}; "
        "$w.Stop()"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            creationflags=0x08000000,  # CREATE_NO_WINDOW
        )
        line = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else ""
        parts = line.split("|")
        if len(parts) == 4:
            lat, lon, alt, acc = (float(x.replace(",", ".")) for x in parts)
            if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                return lat, lon, alt, acc
    except Exception:
        return None
    return None


def _try_ip_geolocation(timeout_sec: float = 4.0) -> Optional[Dict[str, object]]:
    """Fallback approximate geolocation via HTTPS ipwho.is / ip-api.com (explicitly labeled approximate)."""
    endpoints = (
        "https://ipwho.is/",
        "http://ip-api.com/json/?fields=status,country,city,lat,lon,timezone,offset",
    )
    for url in endpoints:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "KoordinatBolaLangit/2.1"})
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if "latitude" in data and data.get("success", True):
                return {
                    "lat": float(data["latitude"]),
                    "lon": float(data["longitude"]),
                    "country": str(data.get("country", "")),
                    "city": str(data.get("city", "")),
                    "tz": str((data.get("timezone") or {}).get("id", "UTC")),
                }
            if data.get("status") == "success" and "lat" in data:
                return {
                    "lat": float(data["lat"]),
                    "lon": float(data["lon"]),
                    "country": str(data.get("country", "")),
                    "city": str(data.get("city", "")),
                    "tz": str(data.get("timezone", "UTC")),
                }
        except Exception:
            continue
    return None


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def reverse_geocode_location(lat: float, lon: float, allow_network: bool = True) -> Tuple[str, str, str]:
    """Resolve human-readable (place_name, city, country) from exact (latitude, longitude).

    1. Tries OpenStreetMap Nominatim reverse geocoding (when online & allowed) to get exact City/Regency, State, Country.
    2. Falls back cleanly to nearest city in offline World Capitals database via Haversine distance.
    """
    if allow_network:
        url = (
            f"https://nominatim.openstreetmap.org/reverse?format=jsonv2"
            f"&lat={lat:.6f}&lon={lon:.6f}&zoom=10&addressdetails=1&accept-language=id,en"
        )
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "QELHORA-Astronomy/2.2.1 (https://github.com/akuirulanam5-prog/Koordinat)"},
            )
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            addr = data.get("address") or {}
            city = (
                addr.get("city")
                or addr.get("town")
                or addr.get("county")
                or addr.get("municipality")
                or addr.get("village")
                or addr.get("state_district")
                or addr.get("state")
                or ""
            )
            state = addr.get("state") or ""
            country = addr.get("country") or ""
            parts = [p for p in (city, state if state and state != city else "", country) if p]
            if parts:
                return ", ".join(parts), city or state, country
        except Exception:
            pass

    # Offline Haversine fallback to nearest world capital
    best_e: Optional[CapitalEntry] = None
    best_d = 1e9
    for e in load_world_capitals():
        d = _haversine_km(lat, lon, e.latitude, e.longitude)
        if d < best_d:
            best_d = d
            best_e = e
    if best_e is not None:
        if best_d < 35.0:
            return f"{best_e.capital}, {best_e.country}", best_e.capital, best_e.country
        return f"Dekat {best_e.capital}, {best_e.country} (~{best_d:.0f} km)", best_e.capital, best_e.country
    return f"Koordinat ({lat:+.4f}°, {lon:+.4f}°)", "", ""


def detect_automatic_location(allow_network_fallback: bool = True) -> AutoLocationResult:
    """Detect observer location with reverse geocoding so place name matches exact (lat, lon):
    1. Windows Location Service (if OS permission granted) + Reverse Geocoding
    2. IP-based Approximate Location (if network available & allowed) + Reverse Geocoding
    3. Manual Fallback (graceful offline message)
    """
    win_loc = _try_windows_location_service()
    if win_loc is not None:
        lat, lon, alt, acc = win_loc
        place_name, city, country = reverse_geocode_location(lat, lon, allow_network=allow_network_fallback)
        local_tz = datetime.now().astimezone().utcoffset()
        tz_off = round(local_tz.total_seconds() / 3600.0, 2) if local_tz else 0.0
        obs = ObserverLocation(
            name=place_name,
            latitude_deg=round(lat, 6),
            longitude_deg=round(lon, 6),
            elevation_m=round(alt, 1),
            timezone_offset_hours=tz_off,
        )
        return AutoLocationResult(
            success=True,
            source="Windows Location Service",
            observer=obs,
            country=country,
            city=city or place_name,
            iana_timezone="Local OS",
            accuracy_note=f"Akurasi horizontal OS: ±{acc:.0f} m" if acc > 0 else "Windows Location Service",
            message=f"Lokasi terdeteksi: {place_name}.",
        )

    if allow_network_fallback:
        ip_loc = _try_ip_geolocation()
        if ip_loc is not None:
            lat = round(float(ip_loc["lat"]), 6)
            lon = round(float(ip_loc["lon"]), 6)
            iana_tz = str(ip_loc["tz"])
            tz_off = timezone_offset_hours(iana_tz)
            place_name, rev_city, rev_country = reverse_geocode_location(lat, lon, allow_network=True)
            city = rev_city or str(ip_loc["city"]) or "Unknown City"
            country = rev_country or str(ip_loc["country"]) or "Unknown Country"
            final_name = place_name if place_name else f"{city}, {country}"
            obs = ObserverLocation(
                name=f"{final_name} (IP Approx.)",
                latitude_deg=lat,
                longitude_deg=lon,
                elevation_m=10.0,
                timezone_offset_hours=tz_off,
            )
            return AutoLocationResult(
                success=True,
                source="IP-based Approximate Location",
                observer=obs,
                country=country,
                city=city,
                iana_timezone=iana_tz,
                accuracy_note="Perkiraan tingkat kota berbasis alamat IP (±5–50 km, bukan GPS presisi).",
                message=f"Lokasi perkiraan terdeteksi via IP: {final_name}.",
            )

    return AutoLocationResult(
        success=False,
        source="Manual Fallback",
        observer=None,
        country="",
        city="",
        iana_timezone="",
        accuracy_note="Tidak tersedia",
        message="Deteksi otomatis gagal (izin lokasi Windows nonaktif / offline). Silakan pilih dari Database Ibu Kota atau masukkan koordinat manual.",
    )
