"""Unit & Scientific Accuracy Tests for Koordinat Bola Langit Core Math & Ephemeris Engine."""

from __future__ import annotations

import math

import numpy as np
import pytest

from kbs.core.angles import (
    DEG2RAD,
    RAD2DEG,
    DmsAngle,
    dms_to_deg,
    format_dms,
    format_hms,
    normalize_degrees,
    wrap_signed_degrees,
)
from kbs.core.astronomical_time import ObservationTime, ObserverLocation, compute_time_state
from kbs.core.coordinates import (
    matrix_ecliptic_to_equatorial,
    matrix_equatorial_to_ecliptic,
    matrix_equatorial_to_horizon,
    matrix_horizon_to_equatorial,
    refraction_apparent_to_true_arcmin,
    refraction_true_to_apparent_arcmin,
)
from kbs.core.ephemeris import get_ephemeris_engine
from kbs.core.matrices import matrix_determinant, orthogonality_error
from kbs.core.spherical_geometry import sample_great_circle, sample_small_circle
from kbs.core.transformations import TransformationInput, TransformationRequest, transform_coordinates
from kbs.core.vectors import angular_separation, vec3


def test_angle_conversions_and_formatting():
    assert math.isclose(dms_to_deg(DmsAngle(-1, 26, 29, 21.7)), -26.489361111, abs_tol=1e-6)
    assert math.isclose(normalize_degrees(-45.0), 315.0)
    assert math.isclose(wrap_signed_degrees(270.0), -90.0)
    assert "°" in format_dms(-26.489361)
    assert "h" in format_hms(16.517386 * 15.0)


def test_matrix_orthogonality_and_determinant():
    lat = -7.321833 * DEG2RAD
    lst = 187.5 * DEG2RAD
    eps = 23.439291 * DEG2RAD

    m_eh = matrix_equatorial_to_horizon(lat, lst)
    m_he = matrix_horizon_to_equatorial(lat, lst)
    m_ee = matrix_equatorial_to_ecliptic(eps)
    m_ec = matrix_ecliptic_to_equatorial(eps)

    for m in (m_eh, m_he, m_ee, m_ec):
        assert math.isclose(matrix_determinant(m), 1.0, abs_tol=1e-12)
        assert orthogonality_error(m) < 1e-12

    assert np.max(np.abs(m_eh @ m_he - np.eye(3))) < 1e-12
    assert np.max(np.abs(m_ee @ m_ec - np.eye(3))) < 1e-12


@pytest.mark.parametrize(
    "source,target",
    [
        ("horizon", "equatorial"),
        ("equatorial", "horizon"),
        ("equatorial", "ecliptic"),
        ("ecliptic", "equatorial"),
        ("horizon", "ecliptic"),
        ("ecliptic", "horizon"),
    ],
)
def test_all_six_bidirectional_transformations_round_trip(source, target):
    req = TransformationRequest(
        source_system=source,
        target_system=target,
        coords=TransformationInput(
            altitude_deg=35.25,
            azimuth_deg=128.4,
            ra_hours=16.517386,
            dec_deg=-26.489361,
            ecl_lon_deg=249.5,
            ecl_lat_deg=-4.25,
        ),
        observer=ObserverLocation("Surabaya", -7.321833, 112.733642, 10.0, 7.0),
        time=ObservationTime(2026, 11, 10, 8, 0, 0.0, 7.0),
        model_mode="basic",
    )
    res = transform_coordinates(req)
    assert res.valid, res.errors
    assert res.round_trip_error_arcsec < 1e-8
    assert res.matrix_orthogonality_error < 1e-12
    assert len(res.trace) >= 3


def test_rinto_anugraha_textbook_example_2_4_1():
    """Rinto Anugraha §2.4.1 / Meeus Eq. 13.3–13.4: Moon 25 April 2009 Ecliptic -> Equatorial.
    Exact analytical Meeus Eq. 13.3–13.4 for λ=39°27'54", β=+4°59'18", ε=23.439607°:
      α = atan2(sin λ cos ε − tan β sin ε, cos λ) = 35.389914° (2h 21m 33.58s)
      δ = arcsin(sin β cos ε + cos β sin ε sin λ) = +19.369134° (+19° 22' 08.9")
    """
    lam = dms_to_deg(DmsAngle(1, 39, 27, 54.0))
    bet = dms_to_deg(DmsAngle(1, 4, 59, 18.0))
    eps = 23.439607
    req = TransformationRequest(
        source_system="ecliptic",
        target_system="equatorial",
        coords=TransformationInput(ecl_lon_deg=lam, ecl_lat_deg=bet),
        observer=ObserverLocation("Jakarta", -6.15, 106.85, 10.0, 7.0),
        time=ObservationTime(2009, 4, 25, 17, 48, 8.0, 7.0),
        model_mode="basic",
        custom_obliquity_deg=eps,
    )
    res = transform_coordinates(req)
    assert res.valid
    expected_ra_deg = normalize_degrees(
        math.atan2(
            math.sin(lam * DEG2RAD) * math.cos(eps * DEG2RAD)
            - math.tan(bet * DEG2RAD) * math.sin(eps * DEG2RAD),
            math.cos(lam * DEG2RAD),
        )
        * RAD2DEG
    )
    expected_dec_deg = (
        math.asin(
            math.sin(bet * DEG2RAD) * math.cos(eps * DEG2RAD)
            + math.cos(bet * DEG2RAD) * math.sin(eps * DEG2RAD) * math.sin(lam * DEG2RAD)
        )
        * RAD2DEG
    )
    assert abs(res.equatorial.ra_deg - expected_ra_deg) < 1e-9
    assert abs(res.equatorial.dec_deg - expected_dec_deg) < 1e-9


def test_singularity_zenith_and_poles():
    req = TransformationRequest(
        source_system="horizon",
        target_system="equatorial",
        coords=TransformationInput(altitude_deg=90.0, azimuth_deg=0.0),
        observer=ObserverLocation("Surabaya", -7.321833, 112.733642, 10.0, 7.0),
        time=ObservationTime(2026, 11, 10, 8, 0, 0.0, 7.0),
    )
    res = transform_coordinates(req)
    assert res.valid
    assert res.horizon.is_azimuth_undefined
    assert math.isclose(res.equatorial.dec_deg, -7.321833, abs_tol=1e-6)
    assert res.status == "singularity"


def test_refraction_round_trip():
    for h_true in (5.0, 15.0, 45.0, 80.0):
        r_fwd = refraction_true_to_apparent_arcmin(h_true, 1010.0, 10.0)
        h_app = h_true + r_fwd / 60.0
        r_inv = refraction_apparent_to_true_arcmin(h_app, 1010.0, 10.0)
        h_rec = h_app - r_inv / 60.0
        assert abs(h_rec - h_true) * 60.0 < 0.15


def test_spherical_geometry_and_measurement():
    gc = sample_great_circle(vec3(0.0, 0.0, 1.0), 64)
    assert gc.shape == (65, 3)
    assert np.allclose(np.linalg.norm(gc, axis=1), 1.0, atol=1e-12)

    sc = sample_small_circle(vec3(0.0, 0.0, 1.0), 30.0 * DEG2RAD, 48)
    assert np.allclose(sc[:, 2], 0.5, atol=1e-12)

    sep = angular_separation(vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0)) * RAD2DEG
    assert math.isclose(sep, 90.0, abs_tol=1e-12)


def test_skyfield_offline_ephemeris_all_ten_bodies():
    obs = ObserverLocation("Surabaya", -7.321833, 112.733642, 10.0, 7.0)
    t = ObservationTime(2026, 11, 10, 8, 0, 0.0, 7.0)
    ts = compute_time_state(t, obs, "advanced")
    eng = get_ephemeris_engine()
    bodies = eng.compute_all(t, obs, ts)
    assert len(bodies) == 10
    assert "de421.bsp" in bodies[0].ephemeris_source or "de440s.bsp" in bodies[0].ephemeris_source
    moon = next(b for b in bodies if b.body_id == "Moon")
    assert moon.moon_phase is not None
    assert 0.0 <= moon.moon_phase.illuminated_fraction <= 1.0
    assert 350_000.0 <= moon.distance_km <= 410_000.0
