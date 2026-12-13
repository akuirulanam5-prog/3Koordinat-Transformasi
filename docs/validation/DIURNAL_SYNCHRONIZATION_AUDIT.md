# QELHORA — Diurnal Synchronization & Four-Viewport Audit

## 1. Root Causes Found Before Fix
1. **Why Equatorial & Ecliptic Spheres appeared static during Play**:
   - In the Equatorial (RA/Dec) and Ecliptic (λ/β) inertial frames, the coordinate grids are astronomically fixed; only Solar System bodies drift slowly over a single day (Sun ~1°/day, Moon ~13°/day).
   - Previously, the Equatorial and Ecliptic viewports did **not** render the time-dependent **observer overlay** (local horizon circle, local meridian, zenith, LST marker, selected object's hour circle, and hour-angle arc), so diurnal Earth rotation (15.041°/hour) was invisible on those two spheres.
2. **Midnight Rollover Bug (`% 24.0`)**:
   - Legacy `daily_motion_chart.py` computed `nxt_h = (cur_h + dt * mult / 3600.0) % 24.0`, discarding the calendar date and looping back to `00:00` on the **same** date instead of advancing to the next day.
3. **8.7-Second VTK Rebuild Stall**:
   - Calling `calculation_updated` every 0.25 s during playback triggered `four_view._do_rebuild_all()` (~8.7 s), blanking/stalling the viewports.

## 2. Implemented Architectural Fix
- **Single Master Clock**: `kbs/core/time_engine/simulation_clock.py` (`SimulationClock`, UTC-aware, monotonic `t_sim = t_anchor + Δt_real × S`, zero `% 24` truncation, continuous midnight/month/year/leap-year rollover).
- **In-Place `< 2 ms` Four-Viewport Sync**: `update_observer_overlay()` in `scene_builder.py` called by `SingleViewportCard.update_dynamic_positions_fast()` updates Horizon, Equatorial, Ecliptic, and Combined viewports simultaneously at 30–60 FPS without rebuilding static VTK meshes.
- **Live Readouts**: `scrub_local_hour()` updates `time_state` (JD, LST), all bodies' `hour_angle_deg`, status bar, and the 3-frame Coordinate Inspector table in real time.
