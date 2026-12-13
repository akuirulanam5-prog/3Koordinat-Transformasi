"""PyVista / VTK 3D Celestial Sphere Geometry Builder.

Renders mathematically exact right-handed Z-up celestial spheres directly into VTK:
- Horizon Sphere:    +x = North, +y = West, +z = Zenith
- Equatorial Sphere: +x = Vernal Equinox (Υ), +y = RA 6h, +z = NCP
- Ecliptic Sphere:   +x = Vernal Equinox (Υ), +y = λ 90°, +z = NEP
- Combined Sphere:   All three frames superimposed in the user-chosen orientation
                     (Horizon, Equatorial, or Ecliptic) using exact orthogonal matrices.

Every Layer Manager toggle controls real VTK geometry.
No emojis are used; all objects are real 3D meshes, curves, arrows, and clean text labels.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import numpy as np
import pyvista as pv

from kbs.core.angles import DEG2RAD
from kbs.core.coordinates import CoordinateSystemId
from kbs.core.ephemeris import CelestialBodyEphemeris
from kbs.core.matrices import Mat3, transform_vector
from kbs.core.spherical_geometry import (
    sample_great_circle,
    sample_great_circle_arc,
    sample_small_circle,
)
from kbs.core.transformations import TransformationResult
from kbs.core.vectors import Vec3, normalize_vector, vec3
from kbs.state import AppState, ViewportId

# Visual color palette (consistent across dark & light scientific themes)
COLOR_HORIZON = "#4A9EFF"
COLOR_EQUATOR = "#2DD4BF"
COLOR_ECLIPTIC = "#F59E0B"
COLOR_TRIANGLE = "#A78BFA"
COLOR_TARGET = "#FF5A79"
COLOR_MEASURE = "#F43F5E"
COLOR_AUX = "#94A3B8"
COLOR_MERIDIAN = "#60A5FA"
COLOR_EARTH = "#2E6DA4"


def _quality_samples(quality: str) -> Tuple[int, int]:
    """Return (curve_segments, sphere_resolution) for the active quality level."""
    if quality == "low":
        return 48, 18
    if quality == "high":
        return 128, 36
    return 84, 24


def _polyline(points: np.ndarray, closed: bool = False) -> pv.PolyData:
    pts = np.asarray(points, dtype=np.float64)
    if closed and len(pts) > 2:
        pts = np.vstack([pts, pts[0:1]])
    return pv.lines_from_points(pts, close=False)


def _disc_mesh(normal: Vec3, radius: float = 0.996, resolution: int = 72) -> pv.PolyData:
    """Create a thin translucent reference plane disc perpendicular to `normal`."""
    n = normalize_vector(normal)
    disc = pv.Disc(center=(0.0, 0.0, 0.0), inner=0.0, outer=radius, normal=tuple(n), r_res=1, c_res=resolution)
    return disc


def _to_view_frame(
    v: Vec3,
    source_frame: CoordinateSystemId,
    view_frame: CoordinateSystemId,
    res: TransformationResult,
) -> Vec3:
    """Transform a unit vector from `source_frame` into `view_frame` using exact orthogonal matrices."""
    if source_frame == view_frame:
        return v
    if source_frame == "horizon":
        if view_frame == "equatorial":
            return transform_vector(res.m_eq_to_hor.T, v)
        return transform_vector(res.m_ecl_to_hor.T, v)
    if source_frame == "equatorial":
        if view_frame == "horizon":
            return transform_vector(res.m_eq_to_hor, v)
        return transform_vector(res.m_eq_to_ecl, v)
    # source_frame == "ecliptic"
    if view_frame == "horizon":
        return transform_vector(res.m_ecl_to_hor, v)
    return transform_vector(res.m_eq_to_ecl.T, v)


def _body_vec_in_frame(body: CelestialBodyEphemeris, view_frame: CoordinateSystemId) -> Vec3:
    if view_frame == "horizon":
        return body.v_horizon
    if view_frame == "equatorial":
        return body.v_equatorial
    return body.v_ecliptic


def _target_vec_in_frame(res: TransformationResult, view_frame: CoordinateSystemId) -> Vec3:
    if view_frame == "horizon":
        return res.v_horizon
    if view_frame == "equatorial":
        return res.v_equatorial
    return res.v_ecliptic


def _add_arrow(
    plotter: pv.Plotter,
    direction: Vec3,
    color: str,
    length: float = 1.0,
    tip_radius: float = 0.032,
    shaft_radius: float = 0.011,
    opacity: float = 0.95,
    name: Optional[str] = None,
) -> None:
    d = normalize_vector(direction)
    arrow = pv.Arrow(
        start=(0.0, 0.0, 0.0),
        direction=tuple(d),
        tip_length=0.14,
        tip_radius=tip_radius,
        shaft_radius=shaft_radius,
        scale=length,
    )
    plotter.add_mesh(arrow, color=color, opacity=opacity, smooth_shading=True, name=name)


def _add_moon_with_phase(
    plotter: pv.Plotter,
    pos: Vec3,
    radius: float,
    sun_dir_in_view: Vec3,
    sphere_res: int,
    name: str,
) -> None:
    """Render 3D Moon sphere with real geometric illumination & terminator shading."""
    moon = pv.Sphere(
        radius=radius,
        center=tuple(pos),
        theta_resolution=sphere_res,
        phi_resolution=sphere_res,
    )
    # Compute surface normals from center -> vertex and dot with Sun direction
    normals = moon.points - np.asarray(pos, dtype=np.float64)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    norms = np.where(norms < 1e-12, 1.0, norms)
    normals = normals / norms
    sdir = normalize_vector(sun_dir_in_view)
    ndotl = np.clip(normals @ sdir, -1.0, 1.0)
    # Smooth terminator transition: dark side #232A38, lit side #ECEFF4
    lit_factor = np.clip((ndotl + 0.08) / 0.22, 0.0, 1.0)
    rgb = np.zeros((len(lit_factor), 3), dtype=np.uint8)
    rgb[:, 0] = np.clip(35 + lit_factor * (236 - 35), 0, 255).astype(np.uint8)
    rgb[:, 1] = np.clip(42 + lit_factor * (239 - 42), 0, 255).astype(np.uint8)
    rgb[:, 2] = np.clip(56 + lit_factor * (244 - 56), 0, 255).astype(np.uint8)
    moon.point_data["moon_rgb"] = rgb
    plotter.add_mesh(
        moon,
        scalars="moon_rgb",
        rgb=True,
        ambient=0.85,
        diffuse=0.25,
        specular=0.05,
        smooth_shading=True,
        name=name,
    )



def update_observer_overlay(plotter: pv.Plotter, viewport_id: ViewportId, state: AppState) -> bool:
    """Update the observer overlay (horizon, meridian, zenith, LST marker, hour angle) IN PLACE.

    Uses the SAME master-clock time (state.time) and the same matrix builders as the transformation
    engine, so every viewport shows one consistent instant. Cost is well under 1 ms.
    Returns True when something was updated (caller should render).
    """
    from types import SimpleNamespace

    from kbs.core.astronomical_time import compute_time_state
    from kbs.core.coordinates import matrix_equatorial_to_horizon

    ov = getattr(plotter, "_kbs_observer_overlay", None)
    res0 = state.result
    if not ov or not res0.valid:
        return False

    ts = compute_time_state(state.time, state.observer, state.model_mode, state.custom_obliquity_deg)
    lat = math.radians(state.observer.latitude_deg)
    lst_rad = math.radians(ts.active_lst_deg)
    m_eq_hor = matrix_equatorial_to_horizon(lat, lst_rad)
    m_ecl_hor = m_eq_hor @ res0.m_eq_to_ecl.T
    rl = SimpleNamespace(m_eq_to_hor=m_eq_hor, m_ecl_to_hor=m_ecl_hor, m_eq_to_ecl=res0.m_eq_to_ecl)
    view_frame: CoordinateSystemId = viewport_id  # type: ignore[assignment]
    segs = int(ov["segs"])  # type: ignore[arg-type]

    def conv(v: Vec3, src: CoordinateSystemId) -> Vec3:
        return _to_view_frame(v, src, view_frame, rl)  # type: ignore[arg-type]

    def set_pts(poly: pv.PolyData, pts: np.ndarray, closed: bool = True) -> None:
        new_poly = _polyline(pts, closed=closed)
        poly.points[:] = new_poly.points
        poly.Modified()

    v_zen = conv(vec3(0.0, 0.0, 1.0), "horizon")
    v_west = conv(vec3(0.0, 1.0, 0.0), "horizon")
    if "horizon" in ov:
        set_pts(ov["horizon"], sample_great_circle(v_zen, segs))  # type: ignore[arg-type]
    set_pts(ov["meridian"], sample_great_circle(v_west, segs))  # type: ignore[arg-type]
    ov["zenith_actor"].SetPosition(*[float(x) for x in v_zen])  # type: ignore[attr-defined]
    v_lst = conv(vec3(math.cos(lst_rad), math.sin(lst_rad), 0.0), "equatorial")
    ov["lst_actor"].SetPosition(*[float(x) for x in v_lst])  # type: ignore[attr-defined]

    lst_h = ts.active_lst_deg / 15.0
    txt = f"LST {int(lst_h):02d}h{int((lst_h % 1) * 60):02d}m{int(((lst_h * 60) % 1) * 60):02d}s"
    sel = next((b for b in state.bodies if b.body_id == state.selected_object_id), None)
    if sel is not None:
        ve = np.asarray(sel.v_equatorial, dtype=np.float64)
        ra_sel = math.atan2(float(ve[1]), float(ve[0]))
        v_foot = conv(vec3(math.cos(ra_sel), math.sin(ra_sel), 0.0), "equatorial")
        n_ncp = conv(vec3(0.0, 0.0, 1.0), "equatorial")
        n_hc = np.cross(n_ncp, conv(ve, "equatorial"))
        if float(np.linalg.norm(n_hc)) > 1e-6:
            set_pts(ov["hour_circle"], sample_great_circle(n_hc, segs))  # type: ignore[arg-type]
        if float(np.linalg.norm(v_foot - v_lst)) > 1e-6:
            arc = sample_great_circle_arc(v_lst, v_foot, int(ov["arc_n"]))  # type: ignore[arg-type]
            set_pts(ov["ha_arc"], arc, closed=False)  # type: ignore[arg-type]
        ha_deg = ((math.degrees(lst_rad) - math.degrees(ra_sel) + 180.0) % 360.0) - 180.0
        txt += f" | HA({sel.body_id}) {ha_deg:+.2f}\u00b0"
    txt_act = ov["text"]
    if hasattr(txt_act, "SetText"):
        txt_act.SetText(1, txt)  # vtkCornerAnnotation LowerRight = 1
    elif hasattr(txt_act, "SetInput"):
        txt_act.SetInput(txt)  # type: ignore[attr-defined]
    return True


def populate_celestial_scene(
    plotter: pv.Plotter,
    viewport_id: ViewportId,
    state: AppState,
) -> pv.MultiBlock:
    """Clear and rebuild all VTK actors in `plotter` for `viewport_id`.

    Returns a `pv.MultiBlock` of exported primary meshes for 3D scene export (.vtp/.vtk/.obj).
    """
    plotter.clear_actors()

    res = state.result
    if not res.valid:
        return pv.MultiBlock()

    is_dark = state.theme == "dark"
    bg_color = "#0B111C" if is_dark else "#F4F7FB"
    label_color = "#E6EDF7" if is_dark else "#0F172A"
    shell_color = "#334155" if is_dark else "#94A3B8"
    plotter.set_background(bg_color)

    view_frame: CoordinateSystemId = (
        state.combined_orientation if viewport_id == "combined" else viewport_id
    )
    layers = state.effective_layers(viewport_id)
    segs, sres = _quality_samples(state.quality)
    show_labels = layers.get("angleLabels", True)

    export_blocks = pv.MultiBlock()
    label_points: List[List[float]] = []
    label_texts: List[str] = []

    def add_label(pt: Vec3, text: str, scale: float = 1.09) -> None:
        if show_labels:
            p = np.asarray(pt, dtype=np.float64) * scale
            label_points.append([float(p[0]), float(p[1]), float(p[2])])
            label_texts.append(text)

    # 1. Translucent Celestial Sphere Shell + Origin Earth
    shell = pv.Sphere(radius=1.0, theta_resolution=sres, phi_resolution=sres)
    plotter.add_mesh(
        shell,
        color=shell_color,
        opacity=0.06 if is_dark else 0.08,
        smooth_shading=True,
        pickable=True,
        name="celestial_sphere_shell",
    )
    export_blocks["celestial_sphere"] = shell

    earth = pv.Sphere(radius=0.055, theta_resolution=max(16, sres // 2), phi_resolution=max(16, sres // 2))
    plotter.add_mesh(earth, color=COLOR_EARTH, smooth_shading=True, specular=0.2, name="earth_origin")
    export_blocks["earth_origin"] = earth

    # Key poles & reference directions in view_frame
    v_zenith = _to_view_frame(vec3(0.0, 0.0, 1.0), "horizon", view_frame, res)
    v_nadir = -v_zenith
    v_north = _to_view_frame(vec3(1.0, 0.0, 0.0), "horizon", view_frame, res)
    v_south = -v_north
    v_west = _to_view_frame(vec3(0.0, 1.0, 0.0), "horizon", view_frame, res)
    v_east = -v_west

    v_ncp = _to_view_frame(vec3(0.0, 0.0, 1.0), "equatorial", view_frame, res)
    v_scp = -v_ncp
    v_vernal = _to_view_frame(vec3(1.0, 0.0, 0.0), "equatorial", view_frame, res)
    v_ra6 = _to_view_frame(vec3(0.0, 1.0, 0.0), "equatorial", view_frame, res)

    v_nep = _to_view_frame(vec3(0.0, 0.0, 1.0), "ecliptic", view_frame, res)
    v_sep = -v_nep
    v_ecl90 = _to_view_frame(vec3(0.0, 1.0, 0.0), "ecliptic", view_frame, res)

    v_target = _target_vec_in_frame(res, view_frame)

    show_horizon = viewport_id in ("horizon", "combined")
    show_equatorial = viewport_id in ("equatorial", "combined")
    show_ecliptic = viewport_id in ("ecliptic", "combined")

    # =========================================================================
    # 2. HORIZON SYSTEM GEOMETRY
    # =========================================================================
    if show_horizon:
        if layers.get("horizonPlane", True):
            disc = _disc_mesh(v_zenith, 0.996, segs)
            plotter.add_mesh(disc, color=COLOR_HORIZON, opacity=0.11, pickable=False, name="horizon_plane")
            export_blocks["horizon_plane"] = disc

        if layers.get("horizonCircle", True):
            gc = _polyline(sample_great_circle(v_zenith, segs), closed=True)
            plotter.add_mesh(gc, color=COLOR_HORIZON, line_width=2.6, name="horizon_circle")
            export_blocks["horizon_circle"] = gc

        if layers.get("zenithNadir", True):
            axis = _polyline(np.vstack([v_nadir * 1.05, v_zenith * 1.05]))
            plotter.add_mesh(axis, color=COLOR_HORIZON, line_width=1.6, opacity=0.8, name="zenith_nadir_axis")
            for tag, pt in (("Z (Zenit)", v_zenith), ("Na (Nadir)", v_nadir)):
                plotter.add_mesh(pv.Sphere(radius=0.018, center=tuple(pt)), color=COLOR_HORIZON, name=f"pt_{tag}")
                add_label(pt, tag, 1.11)

        if layers.get("cardinalPoints", True):
            for tag, pt in (("U (N)", v_north), ("T (E)", v_east), ("S", v_south), ("B (W)", v_west)):
                plotter.add_mesh(pv.Sphere(radius=0.015, center=tuple(pt)), color="#93C5FD", name=f"card_{tag}")
                add_label(pt, tag, 1.10)

        if layers.get("observerMeridian", True):
            mer = _polyline(sample_great_circle(v_west, segs), closed=True)
            plotter.add_mesh(mer, color=COLOR_MERIDIAN, line_width=1.8, opacity=0.75, name="observer_meridian")

        if layers.get("altitudeCircles", True):
            alt_list = (15.0, 30.0, 45.0, 60.0, 75.0) if viewport_id == "horizon" else (30.0, 60.0)
            for alt_deg in alt_list:
                sc = _polyline(sample_small_circle(v_zenith, alt_deg * DEG2RAD, segs), closed=True)
                op = 0.34 if int(alt_deg) % 30 == 0 else 0.18
                plotter.add_mesh(sc, color=COLOR_HORIZON, line_width=1.0, opacity=op, name=f"alt_circle_{int(alt_deg)}")

        if layers.get("azimuthLines", True):
            az_list = (30.0, 60.0, 90.0, 120.0, 150.0) if viewport_id == "horizon" else (45.0, 90.0, 135.0)
            for az_deg in az_list:
                az_rad = az_deg * DEG2RAD
                n_loc = vec3(-math.sin(az_rad), -math.cos(az_rad), 0.0)
                n_view = _to_view_frame(n_loc, "horizon", view_frame, res)
                vc = _polyline(sample_great_circle(n_view, segs), closed=True)
                op = 0.28 if int(az_deg) == 90 else 0.18
                plotter.add_mesh(vc, color=COLOR_HORIZON, line_width=0.9, opacity=op, name=f"az_line_{int(az_deg)}")

        if layers.get("verticalCircles", True) and state.target_enabled:
            # Vertical circle through target X and Zenith
            n_vc = np.cross(v_zenith, v_target)
            if float(np.linalg.norm(n_vc)) > 1e-6:
                vc_t = _polyline(sample_great_circle(n_vc, segs), closed=True)
                plotter.add_mesh(vc_t, color="#38BDF8", line_width=1.8, opacity=0.75, name="target_vertical_circle")

        if layers.get("localCelestialPoles", True) and viewport_id == "horizon":
            axis_p = _polyline(np.vstack([v_scp * 1.04, v_ncp * 1.04]))
            plotter.add_mesh(axis_p, color=COLOR_EQUATOR, line_width=1.4, opacity=0.65, name="local_pole_axis")
            plotter.add_mesh(pv.Sphere(radius=0.017, center=tuple(v_ncp)), color=COLOR_EQUATOR, name="local_ncp")
            plotter.add_mesh(pv.Sphere(radius=0.017, center=tuple(v_scp)), color=COLOR_EQUATOR, name="local_scp")
            add_label(v_ncp, "KLU (NCP)", 1.11)
            add_label(v_scp, "KLS (SCP)", 1.11)

    # =========================================================================
    # 2b. OBSERVER OVERLAY inside the Equatorial / Ecliptic spheres (time-dependent!)
    #     The RA/Dec and lambda/beta grids are fixed in their own frames; what moves with the master
    #     clock is the OBSERVER: horizon circle, local meridian, zenith and the LST marker (+ hour angle
    #     of the selected body). Meshes are registered in plotter._kbs_observer_overlay so they can be
    #     updated IN PLACE every tick (a full scene rebuild costs seconds and must not run during Play).
    # =========================================================================
    plotter._kbs_observer_overlay = None  # type: ignore[attr-defined]
    if viewport_id in ("equatorial", "ecliptic") and layers.get("observerMeridian", True):
        ov: Dict[str, object] = {"segs": segs}
        ohz = _polyline(sample_great_circle(v_zenith, segs), closed=True)
        if layers.get("horizonCircle", True):
            plotter.add_mesh(ohz, color=COLOR_HORIZON, line_width=2.0, opacity=0.8, name="observer_horizon_overlay")
            export_blocks["observer_horizon_overlay"] = ohz
            ov["horizon"] = ohz
        omer = _polyline(sample_great_circle(v_west, segs), closed=True)
        plotter.add_mesh(omer, color=COLOR_MERIDIAN, line_width=2.0, opacity=0.85, name="observer_meridian_overlay")
        export_blocks["observer_meridian_overlay"] = omer
        ov["meridian"] = omer
        ov["zenith_actor"] = plotter.add_mesh(
            pv.Sphere(radius=0.016, center=(0.0, 0.0, 0.0)), color=COLOR_HORIZON, name="observer_zenith_pt"
        )
        ov["zenith_actor"].SetPosition(*[float(x) for x in v_zenith])  # type: ignore[attr-defined]

        lst_rad0 = math.radians(float(res.time_state.active_lst_deg))
        v_lst0 = _to_view_frame(vec3(math.cos(lst_rad0), math.sin(lst_rad0), 0.0), "equatorial", view_frame, res)
        ov["lst_actor"] = plotter.add_mesh(
            pv.Sphere(radius=0.020, center=(0.0, 0.0, 0.0)), color="#FACC15", name="observer_lst_marker"
        )
        ov["lst_actor"].SetPosition(*[float(x) for x in v_lst0])  # type: ignore[attr-defined]

        # Hour circle + hour-angle arc of the selected body (updated in place too)
        hc0 = _polyline(sample_great_circle(v_ncp, segs), closed=True)
        plotter.add_mesh(hc0, color="#FACC15", line_width=1.2, opacity=0.55, name="selected_hour_circle")
        ov["hour_circle"] = hc0
        arc_n = max(16, segs // 3)
        ha0 = _polyline(sample_great_circle_arc(v_lst0, _to_view_frame(vec3(1.0, 0.0, 0.0), "equatorial", view_frame, res), arc_n))
        plotter.add_mesh(ha0, color="#FACC15", line_width=3.0, name="hour_angle_arc")
        ov["ha_arc"] = ha0
        ov["arc_n"] = arc_n
        ov["text"] = plotter.add_text("", position="lower_right", font_size=8, color="#FACC15", name="observer_overlay_text")
        plotter._kbs_observer_overlay = ov  # type: ignore[attr-defined]
        update_observer_overlay(plotter, viewport_id, state)

    # =========================================================================
    # 3. EQUATORIAL SYSTEM GEOMETRY
    # =========================================================================
    if show_equatorial:
        if layers.get("equatorPlane", True):
            disc = _disc_mesh(v_ncp, 0.994, segs)
            plotter.add_mesh(disc, color=COLOR_EQUATOR, opacity=0.10, pickable=False, name="equator_plane")
            export_blocks["equator_plane"] = disc

        if layers.get("equatorCircle", True):
            gc = _polyline(sample_great_circle(v_ncp, segs), closed=True)
            plotter.add_mesh(gc, color=COLOR_EQUATOR, line_width=2.6, name="equator_circle")
            export_blocks["equator_circle"] = gc

        if layers.get("celestialPoles", True):
            axis = _polyline(np.vstack([v_scp * 1.06, v_ncp * 1.06]))
            plotter.add_mesh(axis, color=COLOR_EQUATOR, line_width=1.7, opacity=0.85, name="celestial_pole_axis")
            plotter.add_mesh(pv.Sphere(radius=0.019, center=tuple(v_ncp)), color=COLOR_EQUATOR, name="pt_ncp")
            plotter.add_mesh(pv.Sphere(radius=0.019, center=tuple(v_scp)), color=COLOR_EQUATOR, name="pt_scp")
            add_label(v_ncp, "KLU (NCP)", 1.12)
            add_label(v_scp, "KLS (SCP)", 1.12)

        if layers.get("vernalEquinox", True):
            plotter.add_mesh(pv.Sphere(radius=0.020, center=tuple(v_vernal)), color="#FDE047", name="pt_vernal_equinox")
            add_label(v_vernal, "Υ (Aries)", 1.12)

        if layers.get("equatorialAxes", True):
            _add_arrow(plotter, v_vernal, COLOR_EQUATOR, length=1.02, tip_radius=0.024, shaft_radius=0.008, opacity=0.75, name="eq_axis_x")
            _add_arrow(plotter, v_ra6, COLOR_EQUATOR, length=0.95, tip_radius=0.020, shaft_radius=0.007, opacity=0.55, name="eq_axis_y")

        if layers.get("declinationCircles", True):
            dec_list = (-75.0, -60.0, -45.0, -30.0, -15.0, 15.0, 30.0, 45.0, 60.0, 75.0) if viewport_id == "equatorial" else (-30.0, 30.0, 60.0)
            for dec_deg in dec_list:
                sc = _polyline(sample_small_circle(v_ncp, dec_deg * DEG2RAD, segs), closed=True)
                op = 0.30 if int(abs(dec_deg)) % 30 == 0 else 0.16
                plotter.add_mesh(sc, color=COLOR_EQUATOR, line_width=1.0, opacity=op, name=f"dec_circle_{int(dec_deg)}")

        if layers.get("raLines", True):
            # 2-hour RA meridian intervals (every 30 deg = 6 great circles covering 0h..22h)
            ra_list = (0.0, 30.0, 60.0, 90.0, 120.0, 150.0) if viewport_id == "equatorial" else (0.0, 45.0, 90.0, 135.0)
            for ra_deg in ra_list:
                n_loc = vec3(-math.sin(ra_deg * DEG2RAD), math.cos(ra_deg * DEG2RAD), 0.0)
                n_view = _to_view_frame(n_loc, "equatorial", view_frame, res)
                rc = _polyline(sample_great_circle(n_view, segs), closed=True)
                op = 0.28 if int(ra_deg) % 90 == 0 else 0.17
                plotter.add_mesh(rc, color=COLOR_EQUATOR, line_width=0.9, opacity=op, name=f"ra_line_{int(ra_deg)}")
            if viewport_id == "equatorial":
                for hr_lbl in (0, 4, 8, 12, 16, 20):
                    ang = hr_lbl * 15.0 * DEG2RAD
                    pt_eq = _to_view_frame(vec3(math.cos(ang), math.sin(ang), 0.0), "equatorial", view_frame, res)
                    add_label(pt_eq, f"{hr_lbl}h", 1.07)

        if layers.get("hourCircles", True) and state.target_enabled:
            n_hc = np.cross(v_ncp, v_target)
            if float(np.linalg.norm(n_hc)) > 1e-6:
                hc = _polyline(sample_great_circle(n_hc, segs), closed=True)
                plotter.add_mesh(hc, color="#5EEAD4", line_width=1.8, opacity=0.75, name="target_hour_circle")

    # =========================================================================
    # 4. ECLIPTIC SYSTEM GEOMETRY
    # =========================================================================
    if show_ecliptic:
        if layers.get("eclipticPlane", True):
            disc = _disc_mesh(v_nep, 0.992, segs)
            plotter.add_mesh(disc, color=COLOR_ECLIPTIC, opacity=0.10, pickable=False, name="ecliptic_plane")
            export_blocks["ecliptic_plane"] = disc

        if layers.get("eclipticCircle", True):
            gc = _polyline(sample_great_circle(v_nep, segs), closed=True)
            plotter.add_mesh(gc, color=COLOR_ECLIPTIC, line_width=2.6, name="ecliptic_circle")
            export_blocks["ecliptic_circle"] = gc

        if layers.get("eclipticPoles", True):
            axis = _polyline(np.vstack([v_sep * 1.05, v_nep * 1.05]))
            plotter.add_mesh(axis, color=COLOR_ECLIPTIC, line_width=1.6, opacity=0.82, name="ecliptic_pole_axis")
            plotter.add_mesh(pv.Sphere(radius=0.018, center=tuple(v_nep)), color=COLOR_ECLIPTIC, name="pt_nep")
            plotter.add_mesh(pv.Sphere(radius=0.018, center=tuple(v_sep)), color=COLOR_ECLIPTIC, name="pt_sep")
            add_label(v_nep, "KEU (NEP)", 1.12)
            add_label(v_sep, "KES (SEP)", 1.12)

        if layers.get("eclipticAxes", True):
            _add_arrow(plotter, v_vernal, COLOR_ECLIPTIC, length=1.02, tip_radius=0.024, shaft_radius=0.008, opacity=0.75, name="ecl_axis_x")
            _add_arrow(plotter, v_ecl90, COLOR_ECLIPTIC, length=0.95, tip_radius=0.020, shaft_radius=0.007, opacity=0.55, name="ecl_axis_y")

        if layers.get("eclLatitudeCircles", True):
            lat_list = (-75.0, -60.0, -45.0, -30.0, -15.0, 15.0, 30.0, 45.0, 60.0, 75.0) if viewport_id == "ecliptic" else (-30.0, 30.0)
            for lat_deg in lat_list:
                sc = _polyline(sample_small_circle(v_nep, lat_deg * DEG2RAD, segs), closed=True)
                op = 0.30 if int(abs(lat_deg)) % 30 == 0 else 0.16
                plotter.add_mesh(sc, color=COLOR_ECLIPTIC, line_width=1.0, opacity=op, name=f"ecl_lat_{int(lat_deg)}")

        if layers.get("eclLongitudeCircles", True):
            lon_list = (0.0, 30.0, 60.0, 90.0, 120.0, 150.0) if viewport_id == "ecliptic" else (0.0, 45.0, 90.0, 135.0)
            for lon_deg in lon_list:
                n_loc = vec3(-math.sin(lon_deg * DEG2RAD), math.cos(lon_deg * DEG2RAD), 0.0)
                n_view = _to_view_frame(n_loc, "ecliptic", view_frame, res)
                lc = _polyline(sample_great_circle(n_view, segs), closed=True)
                op = 0.28 if int(lon_deg) % 90 == 0 else 0.17
                plotter.add_mesh(lc, color=COLOR_ECLIPTIC, line_width=0.9, opacity=op, name=f"ecl_lon_{int(lon_deg)}")
            if viewport_id == "ecliptic":
                for ldeg, tag in ((0, "0° Υ"), (90, "90° Sol+"), (180, "180° ♎"), (270, "270° Sol−")):
                    ang = ldeg * DEG2RAD
                    pt_ec = _to_view_frame(vec3(math.cos(ang), math.sin(ang), 0.0), "ecliptic", view_frame, res)
                    plotter.add_mesh(pv.Sphere(radius=0.015, center=tuple(pt_ec)), color="#FBBF24", name=f"ecl_card_{ldeg}")
                    add_label(pt_ec, tag, 1.09)

        if layers.get("obliquityArc", True):
            arc_pts = sample_great_circle_arc(v_ncp, v_nep, max(16, segs // 3)) * 0.62
            plotter.add_mesh(_polyline(arc_pts), color="#FBBF24", line_width=2.5, name="obliquity_arc")
            mid_ob = arc_pts[len(arc_pts) // 2]
            add_label(mid_ob, f"ε={res.time_state.obliquity_deg:.2f}°", 1.12)

    # =========================================================================
    # 5. OPTIONAL TARGET & ADVANCED GEOMETRY (Astronomical Triangle Z-P-X, Vectors, Arcs)
    # =========================================================================
    if state.target_enabled:
        if layers.get("astronomicalTriangle", True) and viewport_id in ("horizon", "equatorial", "combined"):
            arc_zp = sample_great_circle_arc(v_zenith, v_ncp, max(24, segs // 2))
            arc_px = sample_great_circle_arc(v_ncp, v_target, max(24, segs // 2))
            arc_zx = sample_great_circle_arc(v_zenith, v_target, max(24, segs // 2))
            plotter.add_mesh(_polyline(arc_zp), color=COLOR_TRIANGLE, line_width=3.0, name="tri_zp")
            plotter.add_mesh(_polyline(arc_px), color=COLOR_TRIANGLE, line_width=3.0, name="tri_px")
            plotter.add_mesh(_polyline(arc_zx), color=COLOR_TRIANGLE, line_width=3.0, name="tri_zx")

        if layers.get("transformationVector", True):
            t_col = state.target_color or COLOR_TARGET
            _add_arrow(plotter, v_target, t_col, length=0.99, tip_radius=0.032, shaft_radius=0.012, name="target_vector")
            plotter.add_mesh(pv.Sphere(radius=0.030, center=tuple(v_target)), color=t_col, smooth_shading=True, name="target_marker")
            add_label(v_target, state.target_label or "X (Target)", 1.11)

        if layers.get("angularArcs", True):
            if show_horizon:
                proj = v_target - float(np.dot(v_target, v_zenith)) * v_zenith
                if float(np.linalg.norm(proj)) > 1e-4:
                    proj = normalize_vector(proj)
                    alt_arc = sample_great_circle_arc(proj, v_target, max(16, segs // 3)) * 1.003
                    plotter.add_mesh(_polyline(alt_arc), color="#38BDF8", line_width=2.6, name="arc_altitude")
                    az_arc = sample_great_circle_arc(v_north, proj, max(16, segs // 3)) * 1.003
                    plotter.add_mesh(_polyline(az_arc), color="#60A5FA", line_width=2.2, name="arc_azimuth")

            if show_equatorial and viewport_id == "equatorial":
                proj_eq = v_target - float(np.dot(v_target, v_ncp)) * v_ncp
                if float(np.linalg.norm(proj_eq)) > 1e-4:
                    proj_eq = normalize_vector(proj_eq)
                    dec_arc = sample_great_circle_arc(proj_eq, v_target, max(16, segs // 3)) * 1.003
                    plotter.add_mesh(_polyline(dec_arc), color="#2DD4BF", line_width=2.6, name="arc_declination")

            if show_ecliptic and viewport_id == "ecliptic":
                proj_ec = v_target - float(np.dot(v_target, v_nep)) * v_nep
                if float(np.linalg.norm(proj_ec)) > 1e-4:
                    proj_ec = normalize_vector(proj_ec)
                    lat_arc = sample_great_circle_arc(proj_ec, v_target, max(16, segs // 3)) * 1.003
                    plotter.add_mesh(_polyline(lat_arc), color="#F59E0B", line_width=2.6, name="arc_ecl_lat")

        if layers.get("auxiliaryLines", True):
            base_n = v_zenith if view_frame == "horizon" else (v_ncp if view_frame == "equatorial" else v_nep)
            proj_b = v_target - float(np.dot(v_target, base_n)) * base_n
            drop = _polyline(np.vstack([proj_b, v_target]))
            plotter.add_mesh(drop, color=COLOR_AUX, line_width=1.2, opacity=0.6, name="aux_drop_line")

        if layers.get("smallCircles", False):
            diurnal = _polyline(sample_small_circle(v_ncp, res.equatorial.dec_deg * DEG2RAD, segs), closed=True)
            plotter.add_mesh(diurnal, color="#C084FC", line_width=1.5, opacity=0.65, name="diurnal_small_circle")

        if layers.get("greatCircles", False):
            n_gx = np.cross(v_vernal, v_target)
            if float(np.linalg.norm(n_gx)) > 1e-6:
                plotter.add_mesh(_polyline(sample_great_circle(n_gx, segs), closed=True), color="#F472B6", line_width=1.3, opacity=0.55, name="gc_vernal_target")

    # 3-Ring Interactive Rotation Gizmo (Priority 1 E1.5)
    if state.show_rotation_gizmo:
        for axis_v, col, tag in (
            (vec3(1.0, 0.0, 0.0), "#EF4444", "gizmo_ring_x"),
            (vec3(0.0, 1.0, 0.0), "#22C55E", "gizmo_ring_y"),
            (vec3(0.0, 0.0, 1.0), "#3B82F6", "gizmo_ring_z"),
        ):
            ring = _polyline(sample_great_circle(axis_v, segs) * 1.06, closed=True)
            plotter.add_mesh(ring, color=col, line_width=1.8, opacity=0.55, pickable=False, name=tag)

    # =========================================================================
    # 5B. DAILY CELESTIAL MOTION — DIURNAL TRACKS & HOUR MARKERS (Priority 4 H1–H6)
    # =========================================================================
    if state.show_daily_tracks and state.daily_motion is not None:
        ds = state.daily_motion
        hour_step = 1 if state.hour_label_mode == "all" else (2 if state.hour_label_mode == "2h" else (3 if state.hour_label_mode == "3h" else 0))
        first_labeled_done = False
        for bid, enabled in state.daily_track_bodies.items():
            if not enabled or bid not in ds.tracks:
                continue
            tr = ds.tracks[bid]
            pts = tr.v_horizon if view_frame == "horizon" else (tr.v_equatorial if view_frame == "equatorial" else tr.v_ecliptic)
            pts = pts * 1.004
            alts = tr.altitudes_deg

            # Split into contiguous Above-Horizon (solid) and Below-Horizon (dashed) segments
            above_mask = alts >= 0.0
            if state.track_display_mode in ("complete", "above"):
                seg_start = None
                seg_idx = 0
                for i in range(len(pts)):
                    if above_mask[i] and seg_start is None:
                        seg_start = i
                    elif not above_mask[i] and seg_start is not None:
                        if i - seg_start >= 2:
                            plotter.add_mesh(_polyline(pts[seg_start:i]), color=tr.color_hex, line_width=2.8 if bid in ("Sun", "Moon") else 1.8, opacity=0.92, name=f"trk_up_{bid}_{seg_idx}")
                            seg_idx += 1
                        seg_start = None
                if seg_start is not None and len(pts) - seg_start >= 2:
                    plotter.add_mesh(_polyline(pts[seg_start:]), color=tr.color_hex, line_width=2.8 if bid in ("Sun", "Moon") else 1.8, opacity=0.92, name=f"trk_up_{bid}_{seg_idx}")

            if state.track_display_mode in ("complete", "below"):
                # Dashed representation below horizon (every alternate short segment)
                below_pts = []
                for i in range(0, len(pts) - 2, 3):
                    if not above_mask[i] and not above_mask[i + 1]:
                        below_pts.append(pts[i:i + 2])
                if below_pts:
                    dashed = pv.MultiBlock([_polyline(s) for s in below_pts]).combine()
                    plotter.add_mesh(dashed, color="#64748B" if bid != "Sun" else "#3B82F6", line_width=1.6, opacity=0.42, name=f"trk_dn_{bid}")

            # Hour markers & labels on ALL active diurnal bodies (Sun, Moon, and every enabled planet!)
            if hour_step > 0:
                h_coords = []
                for h in range(0, 24, hour_step):
                    idx_h = tr.hour_indices.get(h)
                    if idx_h is not None and idx_h < len(pts):
                        if state.track_display_mode == "above" and not above_mask[idx_h]:
                            continue
                        if state.track_display_mode == "below" and above_mask[idx_h]:
                            continue
                        p_h = pts[idx_h]
                        h_coords.append(p_h)
                        add_label(p_h, str(h), 1.055)
                if h_coords:
                    plotter.add_points(np.asarray(h_coords), color=tr.color_hex, point_size=5.0, render_points_as_spheres=True, name=f"trk_hrs_{bid}")

            # Event markers (Rise / Set / Upper Culmination) on Sun/Moon
            if bid in ("Sun", "Moon"):
                for ev in tr.events:
                    if ev.event_type in ("sunrise", "sunset", "rise", "set", "upper_culmination"):
                        idx_e = int(np.argmin(np.abs(tr.local_hours - ev.local_hour)))
                        pe = pts[idx_e]
                        ev_col = "#22C55E" if ev.event_type in ("sunrise", "rise") else ("#F97316" if ev.event_type in ("sunset", "set") else "#FACC15")
                        plotter.add_mesh(pv.Sphere(radius=0.017, center=tuple(pe)), color=ev_col, name=f"ev_{bid}_{ev.event_type}")

    if layers.get("unitVectors", False):
        _add_arrow(plotter, vec3(1.0, 0.0, 0.0), "#EF4444", length=0.45, tip_radius=0.02, shaft_radius=0.008, name="unit_x")
        _add_arrow(plotter, vec3(0.0, 1.0, 0.0), "#22C55E", length=0.45, tip_radius=0.02, shaft_radius=0.008, name="unit_y")
        _add_arrow(plotter, vec3(0.0, 0.0, 1.0), "#3B82F6", length=0.45, tip_radius=0.02, shaft_radius=0.008, name="unit_z")

    if layers.get("normalVectors", False):
        _add_arrow(plotter, v_zenith, COLOR_HORIZON, length=0.55, tip_radius=0.022, shaft_radius=0.008, name="norm_hor")
        _add_arrow(plotter, v_ncp, COLOR_EQUATOR, length=0.55, tip_radius=0.022, shaft_radius=0.008, name="norm_eq")
        _add_arrow(plotter, v_nep, COLOR_ECLIPTIC, length=0.55, tip_radius=0.022, shaft_radius=0.008, name="norm_ecl")

    # =========================================================================
    # 6. ASTRONOMICAL OBJECTS (Clean 3D Meshes Positioned via Actor Transform for 60 FPS Scrubbing)
    # =========================================================================
    dynamic_actors: Dict[str, List[object]] = {}
    body_label_points: List[List[float]] = []
    body_label_texts: List[str] = []
    body_label_ids: List[str] = []
    for body in state.bodies:
        if not state.visible_bodies.get(body.body_id, False):
            continue
        pos = _body_vec_in_frame(body, view_frame) * 0.995
        rad = body.visual_radius
        actors_for_body: List[object] = []

        if body.body_id == "Moon" and body.moon_phase is not None:
            sun_dir_view = _to_view_frame(body.moon_phase.sun_direction_in_eq, "equatorial", view_frame, res)
            # Build centered at origin and move via actor.SetPosition for instant 60 FPS updates
            moon = pv.Sphere(radius=rad, center=(0.0, 0.0, 0.0), theta_resolution=max(16, sres // 2), phi_resolution=max(16, sres // 2))
            normals = moon.points
            norms = np.linalg.norm(normals, axis=1, keepdims=True)
            normals = normals / np.where(norms < 1e-12, 1.0, norms)
            ndotl = np.clip(normals @ normalize_vector(sun_dir_view), -1.0, 1.0)
            lit_factor = np.clip((ndotl + 0.08) / 0.22, 0.0, 1.0)
            rgb = np.zeros((len(lit_factor), 3), dtype=np.uint8)
            rgb[:, 0] = np.clip(35 + lit_factor * (236 - 35), 0, 255).astype(np.uint8)
            rgb[:, 1] = np.clip(42 + lit_factor * (239 - 42), 0, 255).astype(np.uint8)
            rgb[:, 2] = np.clip(56 + lit_factor * (244 - 56), 0, 255).astype(np.uint8)
            moon.point_data["moon_rgb"] = rgb
            act = plotter.add_mesh(moon, scalars="moon_rgb", rgb=True, ambient=0.85, diffuse=0.25, specular=0.05, smooth_shading=True, name="body_Moon")
            act.SetPosition(float(pos[0]), float(pos[1]), float(pos[2]))
            actors_for_body.append(act)
        elif body.body_id == "Sun":
            # Clean, solid golden-yellow Sun sphere — NO halo or wireframe wrapper!
            sun_mesh = pv.Sphere(radius=rad, center=(0.0, 0.0, 0.0), theta_resolution=max(18, sres // 2), phi_resolution=max(18, sres // 2))
            act = plotter.add_mesh(sun_mesh, color=body.color_hex, ambient=0.95, diffuse=0.25, smooth_shading=True, name="body_Sun")
            act.SetPosition(float(pos[0]), float(pos[1]), float(pos[2]))
            actors_for_body.append(act)
        else:
            b_mesh = pv.Sphere(radius=rad, center=(0.0, 0.0, 0.0), theta_resolution=max(14, sres // 2), phi_resolution=max(14, sres // 2))
            act = plotter.add_mesh(b_mesh, color=body.color_hex, smooth_shading=True, specular=0.25, name=f"body_{body.body_id}")
            act.SetPosition(float(pos[0]), float(pos[1]), float(pos[2]))
            actors_for_body.append(act)
            if body.has_rings:
                ring = pv.Disc(center=(0.0, 0.0, 0.0), inner=rad * 1.35, outer=rad * 2.15, normal=(0.35, 0.25, 0.90), r_res=1, c_res=32)
                ract = plotter.add_mesh(ring, color="#E5D3A3", opacity=0.72, pickable=False, name="body_Saturn_ring")
                ract.SetPosition(float(pos[0]), float(pos[1]), float(pos[2]))
                actors_for_body.append(ract)

        dynamic_actors[body.body_id] = actors_for_body
        if show_labels:
            lp = np.asarray(pos, dtype=np.float64) * 1.08
            body_label_points.append([float(lp[0]), float(lp[1]), float(lp[2])])
            body_label_texts.append(body.name_id)
            body_label_ids.append(body.body_id)

    plotter._kbs_dynamic_actors = dynamic_actors  # type: ignore[attr-defined]
    if body_label_points and show_labels:
        body_label_poly = pv.PolyData(np.asarray(body_label_points, dtype=np.float64))
        plotter.add_point_labels(
            body_label_poly,
            body_label_texts,
            font_size=10,
            text_color=label_color,
            point_size=0,
            shape=None,
            always_visible=False,
            shadow=False,
            name="body_labels",
        )
        plotter._kbs_body_label_poly = body_label_poly  # type: ignore[attr-defined]
        plotter._kbs_body_label_ids = body_label_ids  # type: ignore[attr-defined]
    else:
        plotter._kbs_body_label_poly = None  # type: ignore[attr-defined]
        plotter._kbs_body_label_ids = []  # type: ignore[attr-defined]

    # =========================================================================
    # 7. MEASUREMENT LAB OVERLAY
    # =========================================================================
    if state.pending_point_a is not None:
        pa = _to_view_frame(state.pending_point_a.v_horizon, "horizon", view_frame, res)
        plotter.add_mesh(pv.Sphere(radius=0.028, center=tuple(pa)), color=COLOR_MEASURE, name="meas_pt_a")
        add_label(pa, "A", 1.10)

    if state.active_measurement is not None:
        m = state.active_measurement
        pa = _to_view_frame(m.point_a.v_horizon, "horizon", view_frame, res)
        pb = _to_view_frame(m.point_b.v_horizon, "horizon", view_frame, res)
        arc_ab = sample_great_circle_arc(pa, pb, max(24, segs // 2)) * 1.008
        plotter.add_mesh(_polyline(arc_ab), color=COLOR_MEASURE, line_width=3.6, name="meas_arc_ab")
        plotter.add_mesh(pv.Sphere(radius=0.026, center=tuple(pa)), color=COLOR_MEASURE, name="meas_a")
        plotter.add_mesh(pv.Sphere(radius=0.026, center=tuple(pb)), color=COLOR_MEASURE, name="meas_b")
        mid_ab = arc_ab[len(arc_ab) // 2]
        add_label(mid_ab, f"θ={m.separation_deg:.2f}°", 1.10)

    # =========================================================================
    # 8. POINT LABELS (BATCHED FOR FAST VTK RENDERING)
    # =========================================================================
    if label_points and show_labels:
        plotter.add_point_labels(
            np.asarray(label_points, dtype=np.float64),
            label_texts,
            font_size=10,
            text_color=label_color,
            point_size=0,
            shape=None,
            always_visible=False,
            shadow=False,
            name="scene_labels",
        )

    return export_blocks


def camera_preset_position(
    preset: str,
    viewport_id: ViewportId,
    state: AppState,
    distance: float = 4.05,
) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
    """Return (position, focal_point, view_up) for a camera preset in right-handed Z-up VTK space."""
    view_frame: CoordinateSystemId = (
        state.combined_orientation if viewport_id == "combined" else viewport_id
    )
    res = state.result
    origin = (0.0, 0.0, 0.0)

    if preset == "zenith":
        z = _to_view_frame(vec3(0.0, 0.0, 1.0), "horizon", view_frame, res)
        up = _to_view_frame(vec3(1.0, 0.0, 0.0), "horizon", view_frame, res)
        return tuple(z * distance), origin, tuple(up)
    if preset == "ncp":
        p = _to_view_frame(vec3(0.0, 0.0, 1.0), "equatorial", view_frame, res)
        up = _to_view_frame(vec3(1.0, 0.0, 0.0), "equatorial", view_frame, res)
        return tuple(p * distance), origin, tuple(up)
    if preset == "scp":
        p = _to_view_frame(vec3(0.0, 0.0, -1.0), "equatorial", view_frame, res)
        up = _to_view_frame(vec3(1.0, 0.0, 0.0), "equatorial", view_frame, res)
        return tuple(p * distance), origin, tuple(up)
    if preset == "horizon":
        return (distance * 0.72, -distance * 0.62, distance * 0.34), origin, (0.0, 0.0, 1.0)
    if preset == "equatorial":
        return (distance * 0.66, distance * 0.64, distance * 0.42), origin, (0.0, 0.0, 1.0)
    if preset == "ecliptic":
        return (distance * 0.62, -distance * 0.56, distance * 0.55), origin, (0.0, 0.0, 1.0)
    if preset == "side":
        return (0.0, -distance, 0.08), origin, (0.0, 0.0, 1.0)
    if preset == "+x":
        return (distance, 0.0, 0.0), origin, (0.0, 0.0, 1.0)
    if preset == "-x":
        return (-distance, 0.0, 0.0), origin, (0.0, 0.0, 1.0)
    if preset == "+y":
        return (0.0, distance, 0.0), origin, (0.0, 0.0, 1.0)
    if preset == "-y":
        return (0.0, -distance, 0.0), origin, (0.0, 0.0, 1.0)
    if preset == "+z":
        return (0.0, -0.001, distance), origin, (1.0, 0.0, 0.0)
    if preset == "-z":
        return (0.0, -0.001, -distance), origin, (1.0, 0.0, 0.0)
    # default
    return (distance * 0.68, -distance * 0.60, distance * 0.46), origin, (0.0, 0.0, 1.0)


def render_highres_offscreen_rgb(
    viewport_id: ViewportId,
    state: AppState,
    camera_snapshot: Dict[str, object],
    window_size: Tuple[int, int] = (3840, 2160),
    transparent: bool = False,
) -> np.ndarray:
    """High-Fidelity True-Resolution Offscreen VTK Renderer (F1–F5).

    Renders the EXACT same scene geometry (`populate_celestial_scene`) and EXACT camera state
    directly at `window_size` (e.g. 3840x2160 4K UHD) with equal XYZ scaling and zero image stretching.
    """
    off = pv.Plotter(off_screen=True, window_size=window_size)
    try:
        try:
            off.enable_anti_aliasing("fxaa")
        except Exception:
            pass
        populate_celestial_scene(off, viewport_id, state)
        # Apply exact preserved camera state
        cam = off.camera
        cam.position = camera_snapshot["position"]
        cam.focal_point = camera_snapshot["focal_point"]
        cam.up = camera_snapshot["view_up"]
        if camera_snapshot.get("parallel_projection", False):
            cam.parallel_projection = True
            cam.parallel_scale = float(camera_snapshot.get("parallel_scale", 1.32))
        else:
            cam.parallel_projection = False
            cam.view_angle = float(camera_snapshot.get("view_angle", 30.0))
        off.reset_camera_clipping_range()
        off.render()
        img = off.screenshot(return_img=True, transparent_background=transparent)
        return np.asarray(img)
    finally:
        off.close()

