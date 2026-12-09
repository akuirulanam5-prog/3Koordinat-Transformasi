"""Acceptance Tests for Koordinat Bola Langit v2.1.0 Five Priorities:
- N1: 3D Navigation Gizmo, Orientation Cube, Sync Camera, Lock Roll
- N2: High-Fidelity 4K UHD (3840x2160) Offscreen VTK Export (Zero Stretching)
- N3: 3-Mode Location System & 195-Country Offline World Capitals Database
- N4 & N5: Daily Celestial Motion (10 Bodies, Twilights, Culmination) & PyQtGraph Timeline
- N6: Optional Target Coordinates (Default Unchecked)
"""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ["QT_API"] = "pyside6"

from PIL import Image

from kbs.core.astronomical_time import ObservationTime, ObserverLocation
from kbs.core.daily_motion import compute_daily_motion
from kbs.core.location import (
    detect_automatic_location,
    entry_to_observer,
    load_world_capitals,
    search_capitals,
    timezone_offset_hours,
)
from kbs.features.export import build_scientific_footer, compose_four_view_png, compose_single_4k_png
from kbs.ui.main_window import MainWindow


def test_n3_offline_world_capitals_database():
    all_entries = load_world_capitals()
    sovereign = {e.iso3 for e in all_entries if e.category == "sovereign"}
    territories = [e for e in all_entries if e.category == "territory"]
    assert len(sovereign) == 195
    assert len(territories) >= 15

    # Verify key searches
    for q, exp_cap in (
        ("Indonesia", "Jakarta"),
        ("Japan", "Tokyo"),
        ("France", "Paris"),
        ("United Kingdom", "London"),
        ("Washington", "Washington, D.C."),
    ):
        hits = search_capitals(q)
        assert any(exp_cap in h.capital for h in hits), f"Missing {exp_cap} for query {q}"

    # Verify timezone offset resolution (Jakarta = +7, Tokyo = +9)
    assert math.isclose(timezone_offset_hours("Asia/Jakarta"), 7.0)
    assert math.isclose(timezone_offset_hours("Asia/Tokyo"), 9.0)

    # Verify offline fallback when network disabled
    fallback = detect_automatic_location(allow_network_fallback=False)
    assert fallback.source in ("Windows Location Service", "Manual Fallback")


def test_n4_daily_celestial_motion_and_events():
    jakarta = entry_to_observer(search_capitals("Jakarta")[0])
    t = ObservationTime(2026, 12, 9, 12, 0, 0.0, 7.0)
    ds = compute_daily_motion(t, jakarta, interval_minutes=5, refraction_enabled=True)
    assert len(ds.tracks) == 10
    assert ds.compute_ms < 5000.0

    sun = ds.tracks["Sun"]
    assert len(sun.local_hours) == 289
    by_type = {e.event_type: e for e in sun.events}
    for req_ev in ("astro_dawn", "nautical_dawn", "civil_dawn", "sunrise", "upper_culmination", "sunset", "civil_dusk", "nautical_dusk", "astro_dusk"):
        assert req_ev in by_type, f"Missing Sun event {req_ev}"

    # Chronological order check
    assert (
        by_type["astro_dawn"].local_hour
        < by_type["nautical_dawn"].local_hour
        < by_type["civil_dawn"].local_hour
        < by_type["sunrise"].local_hour
        < by_type["upper_culmination"].local_hour
        < by_type["sunset"].local_hour
        < by_type["civil_dusk"].local_hour
        < by_type["nautical_dusk"].local_hour
        < by_type["astro_dusk"].local_hour
    )


def test_n1_n2_n5_n6_gui_navigation_optional_target_and_4k_export(qtbot, tmp_path: Path):
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    qtbot.wait(250)

    # N6: Optional Target is unchecked by default, yet Sun/Moon/Planets & Daily Motion work!
    assert win.state.target_enabled is False
    assert not win.input_panel.target_body.isVisible()
    assert len(win.state.bodies) == 10
    assert win.state.daily_motion is not None

    # Enable Target Coordinates and verify panel activates
    win.state.set_target_enabled(True)
    qtbot.wait(50)
    assert win.state.target_enabled is True
    assert win.input_panel.target_body.isVisible()

    # N1: Verify Orientation Cube widgets exist & camera rotation does NOT alter astronomical coordinates
    ra_before = win.state.result.equatorial.ra_deg
    alt_before = win.state.result.horizon.altitude_deg
    win.four_view.nudge_active_cameras(d_az=15.0, d_el=10.0)
    qtbot.wait(50)
    assert math.isclose(win.state.result.equatorial.ra_deg, ra_before, abs_tol=1e-12)
    assert math.isclose(win.state.result.horizon.altitude_deg, alt_before, abs_tol=1e-12)

    # N5: Draggable timeline cursor updates local time & syncs 3D state
    win.state.set_local_hour(15.5)
    qtbot.wait(50)
    assert win.state.time.hour == 15 and win.state.time.minute == 30

    # N2: True 4K UHD (3840x2160) Offscreen VTK Export (Single + Four-View + Transparent)
    win.state.set_target_enabled(False)
    footer = build_scientific_footer(win.state, "Combined Celestial Sphere", (3840, 2160))
    assert "Target:" not in footer  # Target metadata omitted when target disabled (F6)

    arr_4k = win.four_view.capture_highres_viewport("combined", window_size=(3840, 2160 - 72), transparent=False)
    assert arr_4k.shape[1] == 3840 and arr_4k.shape[0] == 2088
    p_single = tmp_path / "KBS_Combined_4K.png"
    compose_single_4k_png(arr_4k, p_single, title="Combined Celestial Sphere", footer_text=footer, target_size=(3840, 2160))
    with Image.open(p_single) as im:
        assert im.size == (3840, 2160)

    # Transparent alpha channel check
    arr_alpha = win.four_view.capture_highres_viewport("horizon", window_size=(1280, 720), transparent=True)
    assert arr_alpha.shape[2] == 4

    win.close()
