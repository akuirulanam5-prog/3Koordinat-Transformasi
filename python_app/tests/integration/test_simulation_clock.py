"""Master SimulationClock, midnight rollover and four-frame synchronization tests."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

os.environ["QT_API"] = "pyside6"

import numpy as np
import pytest

from kbs.core.time_engine import LIVE, SimulationClock

WIB = 7.0


class FakeMono:
    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t


def _clock(local: datetime, mono: FakeMono) -> SimulationClock:
    c = SimulationClock(local.replace(tzinfo=timezone(timedelta(hours=WIB))), WIB, monotonic=mono)
    return c


def test_naive_datetime_rejected():
    with pytest.raises(ValueError):
        SimulationClock(datetime(2026, 12, 12, 0, 0, 0), WIB)


def test_midnight_rollover_continues_and_does_not_reset(qtbot):
    mono = FakeMono()
    c = _clock(datetime(2026, 12, 12, 23, 59, 50), mono)
    rolled = []
    c.day_rolled_over.connect(lambda a, b: rolled.append((a, b)))
    c.set_speed(1.0)
    c.play()
    mono.t += 10.0
    c.tick()
    assert c.local.replace(tzinfo=None) == datetime(2026, 12, 13, 0, 0, 0)
    assert len(rolled) == 1 and str(rolled[0][1]) == "2026-12-13"
    mono.t += 6 * 3600.0 - 10.0 + 10.0  # -> 06:00:00 next day at 1x
    c.set_speed(3600.0)  # speed change must stay continuous
    mono.t += 18.0  # 18 s * 3600 = 5 h
    c.tick()
    assert c.local.date().isoformat() == "2026-12-13" or c.local.date().isoformat() == "2026-12-14"
    # keeps running, never goes backwards
    before = c.utc
    mono.t += 5.0
    c.tick()
    assert c.utc > before and c.is_running


def test_pause_resume_keeps_time_and_stop_does_not_rewind():
    mono = FakeMono()
    c = _clock(datetime(2026, 12, 12, 8, 0, 0), mono)
    c.set_speed(60.0)
    c.play()
    mono.t += 30.0
    c.pause()  # 30 s * 60 = 30 min
    t_paused = c.utc
    assert c.local.replace(tzinfo=None) == datetime(2026, 12, 12, 8, 30, 0)
    mono.t += 500.0  # time passes while paused
    c.tick()
    assert c.utc == t_paused
    c.play()
    mono.t += 60.0
    c.tick()
    assert c.local.replace(tzinfo=None) == datetime(2026, 12, 12, 9, 30, 0)
    c.stop()
    assert c.local.replace(tzinfo=None) == datetime(2026, 12, 12, 9, 30, 0)  # not reset to day start


@pytest.mark.parametrize(
    "start,expected",
    [
        (datetime(2026, 12, 31, 23, 59, 59), datetime(2027, 1, 1, 0, 0, 0)),  # year
        (datetime(2026, 11, 30, 23, 59, 59), datetime(2026, 12, 1, 0, 0, 0)),  # month
        (datetime(2028, 2, 28, 23, 59, 59), datetime(2028, 2, 29, 0, 0, 0)),  # leap year
        (datetime(2027, 2, 28, 23, 59, 59), datetime(2027, 3, 1, 0, 0, 0)),  # non-leap
    ],
)
def test_calendar_rollovers(start, expected):
    mono = FakeMono()
    c = _clock(start, mono)
    c.set_speed(1.0)
    c.play()
    mono.t += 1.0
    c.tick()
    assert c.local.replace(tzinfo=None) == expected


def test_timezone_change_keeps_absolute_instant():
    mono = FakeMono()
    c = _clock(datetime(2026, 12, 12, 12, 0, 0), mono)
    utc0 = c.utc
    c.set_timezone(9.0)
    assert c.utc == utc0 and c.local.hour == 14


def test_live_mode_follows_system_clock():
    fixed = [datetime(2026, 12, 12, 1, 2, 3, tzinfo=timezone.utc)]
    c = SimulationClock(fixed[0], WIB, utc_now=lambda: fixed[0])
    c.set_speed(LIVE)
    c.play()
    fixed[0] = datetime(2026, 12, 12, 1, 2, 9, tzinfo=timezone.utc)
    c.tick()
    assert c.utc == fixed[0]


def test_appstate_rollover_and_four_frame_consistency(qtbot):
    from kbs.core.astronomical_time import ObservationTime
    from kbs.state import AppState

    st = AppState()
    tz = st.observer.timezone_offset_hours
    st.set_time(ObservationTime(2026, 12, 12, 23, 59, 50.0, tz))
    st._schedule_daily_motion(synchronous=True)
    assert st.time.day == 12

    # Same-day fast path then cross midnight with the master clock
    mono = FakeMono()
    st.clock._mono = mono  # deterministic real-time source
    st.clock.set_local(datetime(2026, 12, 12, 23, 59, 50), tz, as_selected_date=False)
    st.clock.set_speed(1.0)
    st.clock.play()
    mono.t += 5.0
    st.clock.tick()
    assert st.apply_local_datetime(st.clock.local.replace(tzinfo=None)) is False
    mono.t += 6.0  # crosses 00:00:00
    st.clock.tick()
    rolled = st.apply_local_datetime(st.clock.local.replace(tzinfo=None))
    assert rolled is True
    assert (st.time.year, st.time.month, st.time.day) == (2026, 12, 13)
    assert st.time.hour == 0 and st.time.minute == 0

    # Next tick right after rollover (daily dataset stale) must still be exact and keep the new date
    mono.t += 60.0
    st.clock.tick()
    st.apply_local_datetime(st.clock.local.replace(tzinfo=None))
    assert (st.time.day, st.time.minute) == (13, 1)

    # One physical direction -> three frames must agree through the SAME rotation matrices
    st.refresh_result_only()
    res = st.result
    for b in st.bodies:
        v_hor_from_eq = res.m_eq_to_hor @ np.asarray(b.v_equatorial)
        sep = np.degrees(np.arccos(np.clip(np.dot(v_hor_from_eq, b.v_horizon), -1, 1)))
        assert sep < 0.05, f"{b.body_id}: horizon vs equatorial mismatch {sep:.4f} deg"
        v_ecl_from_eq = res.m_eq_to_ecl @ np.asarray(b.v_equatorial)
        sep2 = np.degrees(np.arccos(np.clip(np.dot(v_ecl_from_eq, b.v_ecliptic), -1, 1)))
        assert sep2 < 0.05, f"{b.body_id}: ecliptic vs equatorial mismatch {sep2:.4f} deg"


def test_equatorial_and_ecliptic_scenes_contain_dynamic_observer_overlay(qtbot):
    import pyvista as pv

    from kbs.state import AppState
    from kbs.visualization.scene_builder import populate_celestial_scene

    st = AppState()
    for vp in ("equatorial", "ecliptic"):
        pl = pv.Plotter(off_screen=True)
        populate_celestial_scene(pl, vp, st)
        names = set(pl.renderer.actors.keys())
        assert {"observer_meridian_overlay", "observer_horizon_overlay", "observer_lst_marker"} <= names, vp
        pl.close()
