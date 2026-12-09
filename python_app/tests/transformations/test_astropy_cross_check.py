"""Independent Cross-Check Validation against Astropy 6.1.7 & SymPy 1.14.0."""

from __future__ import annotations

import astropy.units as u
import pytest
import sympy as sp
from astropy.coordinates import AltAz, EarthLocation, GeocentricTrueEcliptic, SkyCoord, get_body
from astropy.time import Time

from kbs.core.angles import DEG2RAD, RAD2DEG
from kbs.core.astronomical_time import ObservationTime, ObserverLocation, compute_time_state
from kbs.core.coordinates import AdvancedCorrectionOptions, RefractionSettings
from kbs.core.ephemeris import get_ephemeris_engine
from kbs.core.transformations import TransformationInput, TransformationRequest, transform_coordinates
from kbs.core.vectors import angular_separation, spherical_to_cartesian


def test_sympy_symbolic_orthogonality_and_inverse():
    phi, theta, eps = sp.symbols("phi theta eps", real=True)
    r_eq_ecl = sp.Matrix(
        [
            [1, 0, 0],
            [0, sp.cos(eps), sp.sin(eps)],
            [0, -sp.sin(eps), sp.cos(eps)],
        ]
    )
    assert sp.simplify(r_eq_ecl.det()) == 1
    assert sp.simplify(r_eq_ecl * r_eq_ecl.T) == sp.eye(3)

    m_eh = sp.Matrix(
        [
            [-sp.sin(phi) * sp.cos(theta), -sp.sin(phi) * sp.sin(theta), sp.cos(phi)],
            [sp.sin(theta), -sp.cos(theta), 0],
            [sp.cos(phi) * sp.cos(theta), sp.cos(phi) * sp.sin(theta), sp.sin(phi)],
        ]
    )
    assert sp.simplify(m_eh.det()) == 1
    assert sp.simplify(m_eh * m_eh.T) == sp.eye(3)


@pytest.mark.parametrize(
    "name,lat,lon,tz,ra_h,dec_d",
    [
        ("Surabaya", -7.321833, 112.733642, 7.0, 16.517386, -26.489361),
        ("Greenwich", 51.4769, 0.0, 0.0, 5.5, 22.0),
        ("Mauna Kea", 19.8207, -155.4681, -10.0, 20.6905, 45.2803),
    ],
)
def test_live_astropy_advanced_coordinate_cross_check(name, lat, lon, tz, ra_h, dec_d):
    obs = ObserverLocation(name, lat, lon, 10.0, tz)
    obs_time = ObservationTime(2026, 11, 10, 8, 0, 0.0, tz)
    req = TransformationRequest(
        source_system="equatorial",
        target_system="horizon",
        coords=TransformationInput(ra_hours=ra_h, dec_deg=dec_d),
        observer=obs,
        time=obs_time,
        model_mode="advanced",
        advanced_options=AdvancedCorrectionOptions(
            equatorial_epoch="j2000",
            enable_aberration=True,
            refraction=RefractionSettings(enabled=False),
        ),
    )
    res = transform_coordinates(req)
    assert res.valid

    t_ap = Time(res.time_state.utc_dt, scale="utc")
    loc_ap = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=10.0 * u.m)
    sc = SkyCoord(ra=ra_h * u.hourangle, dec=dec_d * u.deg, frame="icrs")
    aa = sc.transform_to(AltAz(obstime=t_ap, location=loc_ap, pressure=0 * u.hPa))
    ecl = sc.transform_to(GeocentricTrueEcliptic(obstime=t_ap, equinox=t_ap))

    v_our_hor = spherical_to_cartesian(res.horizon.altitude_deg * DEG2RAD, -res.horizon.azimuth_deg * DEG2RAD)
    v_ap_hor = spherical_to_cartesian(float(aa.alt.deg) * DEG2RAD, -float(aa.az.deg) * DEG2RAD)
    hor_diff_arcsec = angular_separation(v_our_hor, v_ap_hor) * RAD2DEG * 3600.0
    assert hor_diff_arcsec < 20.0, f"{name} Horizon diff = {hor_diff_arcsec:.2f} arcsec"

    v_our_ecl = spherical_to_cartesian(res.ecliptic.lat_deg * DEG2RAD, res.ecliptic.lon_deg * DEG2RAD)
    v_ap_ecl = spherical_to_cartesian(float(ecl.lat.deg) * DEG2RAD, float(ecl.lon.deg) * DEG2RAD)
    ecl_diff_arcsec = angular_separation(v_our_ecl, v_ap_ecl) * RAD2DEG * 3600.0
    assert ecl_diff_arcsec < 25.0, f"{name} Ecliptic diff = {ecl_diff_arcsec:.2f} arcsec"


def test_skyfield_vs_astropy_sun_and_moon_cross_check():
    obs = ObserverLocation("Surabaya", -7.321833, 112.733642, 10.0, 7.0)
    obs_time = ObservationTime(2026, 11, 10, 8, 0, 0.0, 7.0)
    ts = compute_time_state(obs_time, obs, "advanced")
    bodies = {b.body_id: b for b in get_ephemeris_engine().compute_all(obs_time, obs, ts)}

    t_ap = Time(ts.utc_dt, scale="utc")
    loc_ap = EarthLocation(lat=obs.latitude_deg * u.deg, lon=obs.longitude_deg * u.deg, height=obs.elevation_m * u.m)
    aa_frame = AltAz(obstime=t_ap, location=loc_ap, pressure=0 * u.hPa)

    for bid in ("Sun", "Moon"):
        ap_b = get_body(bid.lower(), t_ap, location=loc_ap).transform_to(aa_frame)
        our_b = bodies[bid]
        assert abs(our_b.horizon.altitude_deg - float(ap_b.alt.deg)) < 0.05
