# QELHORA — Continuous Simulation Clock & Time Continuity Specification

- **Module**: `python_app/kbs/core/time_engine/simulation_clock.py` (`SimulationClock`, `LIVE`)
- **Authoritative Instant**: Single timezone-aware UTC `datetime` (naive datetimes rejected with `ValueError`).
- **Drift-Free Formula**: $t_{\mathrm{sim}} = t_{\mathrm{anchor}} + (t_{\mathrm{mono}} - t_{\mathrm{mono,anchor}}) \times S$. Changing speed, pausing, or resuming re-anchors cleanly without drift or jumping back.
- **Signals**: `time_changed`, `date_changed`, `day_rolled_over`, `playback_started`, `playback_paused`, `playback_stopped`, `speed_changed`, `simulation_range_changed`.
- **Midnight Rollover**: Crossing `23:59:59 → 00:00:00` local time increments the calendar date (verified across month, year, and leap-year boundaries), triggers full ephemeris/event/track recomputation for the new date, and keeps `Play` active continuously.
- **Four-Frame Consistency**: Verified in `tests/integration/test_simulation_clock.py` — for every Solar System body, `M_eq_to_hor @ v_equatorial` matches `v_horizon` and `M_eq_to_ecl @ v_equatorial` matches `v_ecliptic` to `< 0.05°`.
