"""Offline Astronomical Ephemeris Engine powered by Skyfield + JPL SPK (de421.bsp).

Computes synchronized topocentric apparent positions across all 3 coordinate frames
for Sun, Moon (with geometric phase angle, illuminated fraction & 3D terminator direction),
Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, and Pluto.

Offline policy:
- Loads local kernel from `python_app/assets/ephemeris/de421.bsp` (or PyInstaller `_MEIPASS`).
- Never silently downloads data at runtime during offline operation.
- If the JPL SPK kernel is absent, falls back cleanly to Astropy builtin ephemeris with
  an explicit provenance warning.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from kbs.core.angles import (
    DEG2RAD,
    RAD2DEG,
    deg_to_hours,
    normalize_degrees,
    normalize_hours,
    wrap_signed_hours,
)
from kbs.core.astronomical_time import AstronomicalTimeState, ObservationTime, ObserverLocation
from kbs.core.coordinates import (
    EclipticCoordinates,
    EquatorialCoordinates,
    HorizonCoordinates,
    equatorial_to_vector,
    horizon_to_vector,
    matrix_equatorial_to_ecliptic,
)
from kbs.core.matrices import transform_vector
from kbs.core.vectors import Vec3, normalize_vector, vec3

AU_KM: float = 149_597_870.7


@dataclass(frozen=True)
class BodyCatalogEntry:
    body_id: str
    skyfield_key: str
    name_id: str
    name_en: str
    category: str  # star | satellite | planet | dwarf_planet
    color_hex: str
    visual_radius: float
    has_rings: bool = False
    default_visible: bool = True


CELESTIAL_BODY_CATALOG: Tuple[BodyCatalogEntry, ...] = (
    BodyCatalogEntry("Sun", "sun", "Matahari", "Sun", "star", "#FDB813", 0.056, False, True),
    BodyCatalogEntry("Moon", "moon", "Bulan", "Moon", "satellite", "#D8DDE6", 0.044, False, True),
    BodyCatalogEntry("Mercury", "mercury", "Merkurius", "Mercury", "planet", "#A7A29A", 0.024, False, True),
    BodyCatalogEntry("Venus", "venus", "Venus", "Venus", "planet", "#E8CFA2", 0.030, False, True),
    BodyCatalogEntry("Mars", "mars", "Mars", "Mars", "planet", "#D96B43", 0.027, False, True),
    BodyCatalogEntry("Jupiter", "jupiter barycenter", "Jupiter", "Jupiter", "planet", "#D4A878", 0.038, False, True),
    BodyCatalogEntry("Saturn", "saturn barycenter", "Saturnus", "Saturn", "planet", "#DFC58A", 0.034, True, True),
    BodyCatalogEntry("Uranus", "uranus barycenter", "Uranus", "Uranus", "planet", "#7DD3DC", 0.028, False, False),
    BodyCatalogEntry("Neptune", "neptune barycenter", "Neptunus", "Neptune", "planet", "#4F7BE8", 0.028, False, False),
    BodyCatalogEntry("Pluto", "pluto barycenter", "Pluto", "Pluto", "dwarf_planet", "#B6A39E", 0.020, False, False),
)


@dataclass(frozen=True)
class MoonPhaseGeometry:
    phase_angle_deg: float  # 0=New, 90=First Quarter, 180=Full, 270=Last Quarter
    illuminated_fraction: float  # 0..1
    phase_name_id: str
    waxing: bool
    sun_direction_in_eq: Vec3  # Unit vector from Moon -> Sun in Equatorial frame


@dataclass(frozen=True)
class CelestialBodyEphemeris:
    body_id: str
    name_id: str
    name_en: str
    category: str
    color_hex: str
    visual_radius: float
    has_rings: bool
    horizon: HorizonCoordinates
    equatorial: EquatorialCoordinates
    equatorial_j2000_ra_hours: float
    equatorial_j2000_dec_deg: float
    ecliptic: EclipticCoordinates
    v_horizon: Vec3
    v_equatorial: Vec3
    v_ecliptic: Vec3
    distance_au: float
    distance_km: float
    elongation_deg: Optional[float]
    moon_phase: Optional[MoonPhaseGeometry]
    ephemeris_source: str
    origin_frame: str
    time_scale: str
    accuracy_note: str


def _resolve_ephemeris_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        p = Path(getattr(sys, "_MEIPASS")) / "assets" / "ephemeris"
        if p.exists():
            return p
    return Path(__file__).resolve().parents[3] / "assets" / "ephemeris"


def _classify_moon_phase_id(phase_deg: float) -> str:
    p = normalize_degrees(phase_deg)
    if p < 11.25 or p >= 348.75:
        return "Bulan Baru (New Moon)"
    if p < 78.75:
        return "Sabit Awal (Waxing Crescent)"
    if p < 101.25:
        return "Perbani Awal (First Quarter)"
    if p < 168.75:
        return "Cembung Awal (Waxing Gibbous)"
    if p < 191.25:
        return "Bulan Purnama (Full Moon)"
    if p < 258.75:
        return "Cembung Akhir (Waning Gibbous)"
    if p < 281.25:
        return "Perbani Akhir (Last Quarter)"
    return "Sabit Akhir (Waning Crescent)"


class EphemerisEngine:
    """Cached offline ephemeris engine backed by Skyfield + JPL DE421 SPK."""

    def __init__(self) -> None:
        self._ts = None
        self._eph = None
        self._kernel_name: str = ""
        self._loaded = False

    def _ensure_loaded(self) -> bool:
        if self._loaded:
            return self._eph is not None
        self._loaded = True
        eph_dir = _resolve_ephemeris_dir()
        for candidate in ("de440s.bsp", "de421.bsp"):
            spk_path = eph_dir / candidate
            if spk_path.exists():
                try:
                    from skyfield.api import Loader

                    loader = Loader(str(eph_dir), expire=False)
                    self._ts = loader.timescale(builtin=True)
                    self._eph = loader(candidate)
                    self._kernel_name = candidate
                    return True
                except Exception:
                    self._eph = None
        return False

    @property
    def kernel_name(self) -> str:
        self._ensure_loaded()
        return self._kernel_name or "Astropy Builtin Fallback"

    def compute_all(
        self,
        obs_time: ObservationTime,
        observer: ObserverLocation,
        time_state: AstronomicalTimeState,
        refraction_enabled: bool = False,
        pressure_hpa: float = 1010.0,
        temperature_c: float = 10.0,
    ) -> List[CelestialBodyEphemeris]:
        if self._ensure_loaded() and self._eph is not None and self._ts is not None:
            return self._compute_skyfield(
                observer, time_state, refraction_enabled, pressure_hpa, temperature_c
            )
        return self._compute_astropy_fallback(observer, time_state)

    def _compute_skyfield(
        self,
        observer: ObserverLocation,
        time_state: AstronomicalTimeState,
        refraction_enabled: bool,
        pressure_hpa: float,
        temperature_c: float,
    ) -> List[CelestialBodyEphemeris]:
        from skyfield import almanac
        from skyfield.api import wgs84

        utc = time_state.utc_dt
        t = self._ts.utc(
            utc.year,
            utc.month,
            utc.day,
            utc.hour,
            utc.minute,
            utc.second + utc.microsecond / 1_000_000.0,
        )
        earth = self._eph["earth"]
        topos = earth + wgs84.latlon(
            observer.latitude_deg,
            observer.longitude_deg,
            elevation_m=observer.elevation_m,
        )
        sun_app_geo = earth.at(t).observe(self._eph["sun"]).apparent()
        sun_xyz = sun_app_geo.position.au
        m_eq_ecl = matrix_equatorial_to_ecliptic(time_state.obliquity_deg * DEG2RAD)

        results: List[CelestialBodyEphemeris] = []
        for entry in CELESTIAL_BODY_CATALOG:
            target = self._eph[entry.skyfield_key]
            app = topos.at(t).observe(target).apparent()

            # True of Date equatorial (apparent) & J2000 reference
            ra_tod, dec_tod, dist = app.radec(epoch="date")
            ra_j2000, dec_j2000, _ = app.radec()

            # Topocentric Horizon (with or without atmospheric refraction)
            alt_geom, az_geom, _ = app.altaz(pressure_mbar=0.0)
            if refraction_enabled:
                alt_app, az_app, _ = app.altaz(
                    temperature_C=temperature_c, pressure_mbar=pressure_hpa
                )
            else:
                alt_app, az_app = alt_geom, az_geom

            ra_deg = normalize_degrees(ra_tod.hours * 15.0)
            dec_deg = float(dec_tod.degrees)
            ha_deg = normalize_degrees(time_state.active_lst_deg - ra_deg)
            ha_hrs = normalize_hours(deg_to_hours(ha_deg))

            v_eq = normalize_vector(equatorial_to_vector(ra_deg * DEG2RAD, dec_deg * DEG2RAD))
            v_ecl = normalize_vector(transform_vector(m_eq_ecl, v_eq))
            ecl_lon = normalize_degrees(math.atan2(float(v_ecl[1]), float(v_ecl[0])) * RAD2DEG)
            ecl_lat = math.asin(max(-1.0, min(1.0, float(v_ecl[2])))) * RAD2DEG

            alt_d = float(alt_app.degrees)
            az_d = normalize_degrees(float(az_app.degrees))
            v_hor = normalize_vector(horizon_to_vector(alt_d * DEG2RAD, az_d * DEG2RAD))

            # Elongation from Sun
            elong = None
            if entry.body_id != "Sun":
                elong = float(app.separation_from(topos.at(t).observe(self._eph["sun"]).apparent()).degrees)

            moon_phase: Optional[MoonPhaseGeometry] = None
            if entry.body_id == "Moon":
                phase_deg = float(almanac.moon_phase(self._eph, t).degrees)
                illum_frac = float(app.fraction_illuminated(self._eph["sun"]))
                moon_xyz = earth.at(t).observe(self._eph["moon"]).apparent().position.au
                sun_dir = normalize_vector(
                    vec3(
                        float(sun_xyz[0] - moon_xyz[0]),
                        float(sun_xyz[1] - moon_xyz[1]),
                        float(sun_xyz[2] - moon_xyz[2]),
                    )
                )
                moon_phase = MoonPhaseGeometry(
                    phase_angle_deg=phase_deg,
                    illuminated_fraction=illum_frac,
                    phase_name_id=_classify_moon_phase_id(phase_deg),
                    waxing=phase_deg < 180.0,
                    sun_direction_in_eq=sun_dir,
                )

            hor_coords = HorizonCoordinates(
                altitude_deg=alt_d,
                azimuth_deg=az_d,
                azimuth_south_deg=normalize_degrees(az_d + 180.0),
                is_azimuth_undefined=abs(alt_d) > 89.9999,
                true_altitude_deg=float(alt_geom.degrees),
                refraction_arcmin=(alt_d - float(alt_geom.degrees)) * 60.0,
            )
            eq_coords = EquatorialCoordinates(
                ra_deg=ra_deg,
                ra_hours=normalize_hours(float(ra_tod.hours)),
                dec_deg=dec_deg,
                hour_angle_deg=ha_deg,
                hour_angle_hours=ha_hrs,
                hour_angle_signed_hours=wrap_signed_hours(ha_hrs),
                is_ra_undefined=abs(dec_deg) > 89.9999,
                epoch="true_of_date",
            )
            ecl_coords = EclipticCoordinates(
                lon_deg=ecl_lon,
                lat_deg=ecl_lat,
                is_lon_undefined=abs(ecl_lat) > 89.9999,
                obliquity_deg=time_state.obliquity_deg,
                equinox_label="True Equinox of Date (Topocentric)",
            )

            dist_au = float(dist.au)
            results.append(
                CelestialBodyEphemeris(
                    body_id=entry.body_id,
                    name_id=entry.name_id,
                    name_en=entry.name_en,
                    category=entry.category,
                    color_hex=entry.color_hex,
                    visual_radius=entry.visual_radius,
                    has_rings=entry.has_rings,
                    horizon=hor_coords,
                    equatorial=eq_coords,
                    equatorial_j2000_ra_hours=normalize_hours(float(ra_j2000.hours)),
                    equatorial_j2000_dec_deg=float(dec_j2000.degrees),
                    ecliptic=ecl_coords,
                    v_horizon=v_hor,
                    v_equatorial=v_eq,
                    v_ecliptic=v_ecl,
                    distance_au=dist_au,
                    distance_km=dist_au * AU_KM,
                    elongation_deg=elong,
                    moon_phase=moon_phase,
                    ephemeris_source=f"Skyfield + JPL SPK ({self._kernel_name}, offline)",
                    origin_frame="Topocentric Apparent of Date (paralaks diurnal aktif)",
                    time_scale="UTC / TT (Skyfield builtin ΔT)",
                    accuracy_note="Sub-arcsecond (JPL DE421: 1900–2050 M)" if "421" in self._kernel_name else "Sub-arcsecond (JPL DE440s: 1849–2150 M)",
                )
            )
        return results

    def _compute_astropy_fallback(
        self, observer: ObserverLocation, time_state: AstronomicalTimeState
    ) -> List[CelestialBodyEphemeris]:
        """Fallback if SPK file is missing — uses Astropy builtin ephemeris with explicit warning."""
        import astropy.units as u
        from astropy.coordinates import AltAz, EarthLocation, get_body, solar_system_ephemeris
        from astropy.time import Time

        t = Time(time_state.utc_dt, scale="utc")
        loc = EarthLocation(
            lat=observer.latitude_deg * u.deg,
            lon=observer.longitude_deg * u.deg,
            height=observer.elevation_m * u.m,
        )
        aa_frame = AltAz(obstime=t, location=loc, pressure=0 * u.hPa)
        m_eq_ecl = matrix_equatorial_to_ecliptic(time_state.obliquity_deg * DEG2RAD)

        results: List[CelestialBodyEphemeris] = []
        with solar_system_ephemeris.set("builtin"):
            for entry in CELESTIAL_BODY_CATALOG:
                if entry.body_id == "Pluto":
                    continue
                b = get_body(entry.body_id.lower(), t, location=loc)
                aa = b.transform_to(aa_frame)
                ra_deg = normalize_degrees(float(b.ra.deg))
                dec_deg = float(b.dec.deg)
                ha_deg = normalize_degrees(time_state.active_lst_deg - ra_deg)
                ha_hrs = normalize_hours(deg_to_hours(ha_deg))
                v_eq = normalize_vector(equatorial_to_vector(ra_deg * DEG2RAD, dec_deg * DEG2RAD))
                v_ecl = normalize_vector(transform_vector(m_eq_ecl, v_eq))
                ecl_lon = normalize_degrees(math.atan2(float(v_ecl[1]), float(v_ecl[0])) * RAD2DEG)
                ecl_lat = math.asin(max(-1.0, min(1.0, float(v_ecl[2])))) * RAD2DEG
                alt_d = float(aa.alt.deg)
                az_d = normalize_degrees(float(aa.az.deg))
                v_hor = normalize_vector(horizon_to_vector(alt_d * DEG2RAD, az_d * DEG2RAD))
                dist_au = float(b.distance.to_value(u.au))

                results.append(
                    CelestialBodyEphemeris(
                        body_id=entry.body_id,
                        name_id=entry.name_id,
                        name_en=entry.name_en,
                        category=entry.category,
                        color_hex=entry.color_hex,
                        visual_radius=entry.visual_radius,
                        has_rings=entry.has_rings,
                        horizon=HorizonCoordinates(alt_d, az_d, normalize_degrees(az_d + 180.0), abs(alt_d) > 89.9999, alt_d, 0.0),
                        equatorial=EquatorialCoordinates(ra_deg, ra_deg / 15.0, dec_deg, ha_deg, ha_hrs, wrap_signed_hours(ha_hrs), abs(dec_deg) > 89.9999, "true_of_date"),
                        equatorial_j2000_ra_hours=ra_deg / 15.0,
                        equatorial_j2000_dec_deg=dec_deg,
                        ecliptic=EclipticCoordinates(ecl_lon, ecl_lat, abs(ecl_lat) > 89.9999, time_state.obliquity_deg, "Of Date"),
                        v_horizon=v_hor,
                        v_equatorial=v_eq,
                        v_ecliptic=v_ecl,
                        distance_au=dist_au,
                        distance_km=dist_au * AU_KM,
                        elongation_deg=None,
                        moon_phase=None,
                        ephemeris_source="Astropy Builtin Fallback (JPL SPK tidak ditemukan)",
                        origin_frame="Topocentric Apparent",
                        time_scale="UTC",
                        accuracy_note="Peringatan: Kernel JPL SPK lokal tidak ditemukan; memakai aproksimasi Astropy builtin (~1').",
                    )
                )
        return results


_GLOBAL_EPH: Optional[EphemerisEngine] = None


def get_ephemeris_engine() -> EphemerisEngine:
    global _GLOBAL_EPH
    if _GLOBAL_EPH is None:
        _GLOBAL_EPH = EphemerisEngine()
    return _GLOBAL_EPH
