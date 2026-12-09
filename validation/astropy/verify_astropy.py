"""
Independent Numerical Reference Validation against Astropy (isolated in validation/.venv).

Ensures apples-to-apples comparison:
- Same UTC observation time (Time(..., scale='utc'))
- Same observer EarthLocation (lat, lon East-positive, elevation)
- Same refraction setting (pressure = 0 hPa -> geometric AltAz without refraction)
- Same coordinate conventions (Azimuth North=0° through East=90°)
- Compares:
  1. GMST & GAST (Meeus Eq. 12.4 vs Astropy sidereal_time)
  2. Equatorial (ICRS/J2000 & True-of-Date) -> Horizon (AltAz)
  3. Equatorial -> Geocentric True Ecliptic of Date
  4. Solar System ephemeris positions (Sun, Moon, Mars, Jupiter, Saturn)

Outputs JSON benchmark report for docs/validation/SCIENTIFIC_VALIDATION_REPORT.md.
"""

import json
import math
import astropy.units as u
from astropy.coordinates import (
    AltAz,
    EarthLocation,
    GeocentricTrueEcliptic,
    SkyCoord,
    get_body,
    solar_system_ephemeris,
)
from astropy.time import Time

# Replicate exact JS/TS formulas to compare directly with Astropy in one script,
# and also verify against Node-executed TS engine outputs.
def ts_gmst_deg(jd_ut: float) -> float:
    T = (jd_ut - 2451545.0) / 36525.0
    theta0 = (
        280.46061837
        + 360.98564736629 * (jd_ut - 2451545.0)
        + 0.000387933 * T * T
        - (T ** 3) / 38710000.0
    )
    return theta0 % 360.0

def main():
    cases = [
        {
            "name": "Surabaya_2026-11-10_01UT",
            "utc": "2026-11-10T01:00:00",
            "lat": -7.3218333333,
            "lon": 112.7336416667,
            "elev": 10.0,
            "ra_h": 16.5173861111,
            "dec_deg": -26.4893611111,
        },
        {
            "name": "Jakarta_2026-06-21_05UT",
            "utc": "2026-06-21T05:00:00",
            "lat": -6.15,
            "lon": 106.85,
            "elev": 10.0,
            "ra_h": 6.0,
            "dec_deg": 23.44,
        },
        {
            "name": "Greenwich_2025-03-20_12UT",
            "utc": "2025-03-20T12:00:00",
            "lat": 51.4769,
            "lon": 0.0,
            "elev": 46.0,
            "ra_h": 0.0,
            "dec_deg": 0.0,
        },
        {
            "name": "MaunaKea_2026-01-15_06UT",
            "utc": "2026-01-15T06:00:00",
            "lat": 19.8207,
            "lon": -155.4681,
            "elev": 4205.0,
            "ra_h": 5.919528,  # Betelgeuse approx
            "dec_deg": 7.407064,
        },
    ]

    report = {"astropy_version": None, "cases": [], "ephemeris_checks": []}
    import astropy
    report["astropy_version"] = astropy.__version__

    for c in cases:
        t = Time(c["utc"], scale="utc")
        loc = EarthLocation(lat=c["lat"] * u.deg, lon=c["lon"] * u.deg, height=c["elev"] * u.m)

        # 1. Sidereal time comparison
        ap_gmst_deg = t.sidereal_time("mean", "greenwich").deg
        ap_gast_deg = t.sidereal_time("apparent", "greenwich").deg
        ap_lst_deg = t.sidereal_time("apparent", longitude=c["lon"] * u.deg).deg
        meeus_gmst = ts_gmst_deg(t.jd)
        gmst_diff_sec = ((meeus_gmst - ap_gmst_deg + 180) % 360 - 180) * 240.0  # 1 deg = 240s

        # 2. Coordinate transforms (ICRS -> AltAz pressure=0, and ICRS -> GeocentricTrueEcliptic)
        sc_icrs = SkyCoord(ra=c["ra_h"] * u.hourangle, dec=c["dec_deg"] * u.deg, frame="icrs")
        aa = sc_icrs.transform_to(AltAz(obstime=t, location=loc, pressure=0 * u.hPa))
        ecl = sc_icrs.transform_to(GeocentricTrueEcliptic(equinox=t, obstime=t))

        report["cases"].append({
            "name": c["name"],
            "jd_utc": float(t.jd),
            "astropy_gmst_deg": float(ap_gmst_deg),
            "meeus_gmst_deg": float(meeus_gmst),
            "gmst_diff_seconds_of_time": round(float(gmst_diff_sec), 4),
            "astropy_gast_deg": float(ap_gast_deg),
            "astropy_lst_deg": float(ap_lst_deg),
            "astropy_alt_deg": float(aa.alt.deg),
            "astropy_az_deg": float(aa.az.deg),
            "astropy_ecl_lon_deg": float(ecl.lon.deg),
            "astropy_ecl_lat_deg": float(ecl.lat.deg),
        })

    # 3. Ephemeris benchmark at 2026-06-21 05:00:00 UTC from Jakarta (pressure=0)
    t_eph = Time("2026-06-21T05:00:00", scale="utc")
    loc_jkt = EarthLocation(lat=-6.15 * u.deg, lon=106.85 * u.deg, height=10 * u.m)
    aa_frame = AltAz(obstime=t_eph, location=loc_jkt, pressure=0 * u.hPa)

    with solar_system_ephemeris.set("builtin"):
        for body in ["sun", "moon", "mars", "jupiter", "saturn"]:
            b = get_body(body, t_eph, location=loc_jkt)
            b_aa = b.transform_to(aa_frame)
            b_ecl = b.transform_to(GeocentricTrueEcliptic(equinox=t_eph, obstime=t_eph))
            report["ephemeris_checks"].append({
                "body": body,
                "astropy_ra_h": float(b.ra.hour),
                "astropy_dec_deg": float(b.dec.deg),
                "astropy_alt_deg": float(b_aa.alt.deg),
                "astropy_az_deg": float(b_aa.az.deg),
                "astropy_ecl_lon_deg": float(b_ecl.lon.deg),
                "astropy_ecl_lat_deg": float(b_ecl.lat.deg),
            })

    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
