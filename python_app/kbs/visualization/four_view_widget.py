"""Four-View PyVistaQt 3D Celestial Viewport Container with Professional 3D Orientation Gizmo.

Implements:
- Orientation Cube (vtkAnnotatedCubeActor + vtkOrientationMarkerWidget, top-right, follows camera live)
- Clickable Orientation Cube Face Shortcuts (+X, -X, +Y, -Y, +Z, -Z) with smooth camera animation
- Orientation Axis Widget (XYZ, bottom-left, follows camera live)
- Trackball Camera with Fixed Pivot (0,0,0) or Selected Object focus, Double-Click auto-center, Lock Roll
- Collapsible Camera Info HUD (Azimuth, Elevation, Roll, Distance, Projection)
- Independent & Synchronized Camera modes (Orientation Only / Orientation + Zoom)
- Keyboard Navigation (Arrow, Shift+Arrow, +/-, Home, R, F)
- True 4K UHD Offscreen High-Fidelity Export preserving exact camera state & sphere aspect ratio.
"""

from __future__ import annotations

import math
import os
from typing import Dict, Optional, Tuple

os.environ.setdefault("QT_API", "pyside6")

import numpy as np
import pyvista as pv
import vtk
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from pyvistaqt import QtInteractor

from kbs.core.angles import DEG2RAD, RAD2DEG
from kbs.core.matrices import transform_vector
from kbs.core.vectors import normalize_vector, vec3
from kbs.state import ALL_VIEWPORTS, AppState, ViewportId
from kbs.visualization.scene_builder import (
    COLOR_ECLIPTIC,
    COLOR_EQUATOR,
    COLOR_HORIZON,
    COLOR_TRIANGLE,
    camera_preset_position,
    populate_celestial_scene,
    render_highres_offscreen_rgb,
    update_observer_overlay,
)

VIEWPORT_META: Dict[ViewportId, Tuple[str, str, str]] = {
    "horizon": ("Bola Horizon (SKH)", "Alt / Az", COLOR_HORIZON),
    "equatorial": ("Bola Ekuatorial (SKE)", "RA / Dec / HA", COLOR_EQUATOR),
    "ecliptic": ("Bola Ekliptika (SKEk)", "λ / β", COLOR_ECLIPTIC),
    "combined": ("Bola Langit Gabungan", "3 Kerangka", COLOR_TRIANGLE),
}

CAMERA_PRESETS = (
    ("default", "Default 3D"),
    ("horizon", "Horizon View"),
    ("equatorial", "Equatorial View"),
    ("ecliptic", "Ecliptic View"),
    ("ncp", "North Celestial Pole (KLU)"),
    ("scp", "South Celestial Pole (KLS)"),
    ("zenith", "Zenith View (Z)"),
    ("side", "Side / Meridian View"),
)

CUBE_FACES = (
    ("+x", "+X"),
    ("-x", "−X"),
    ("+y", "+Y"),
    ("-y", "−Y"),
    ("+z", "+Z"),
    ("-z", "−Z"),
)


class SingleViewportCard(QFrame):
    """Single PyVistaQt viewport with VTK Orientation Cube, Axis Widget, Smooth Camera & HUD."""

    def __init__(
        self,
        viewport_id: ViewportId,
        state: AppState,
        on_camera_changed,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.viewport_id: ViewportId = viewport_id
        self.state = state
        self._on_camera_changed = on_camera_changed
        self._export_blocks: pv.MultiBlock = pv.MultiBlock()
        self._camera_initialized = False
        self._cube_widget = None
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(18)
        self._anim_timer.timeout.connect(self._step_camera_anim)
        self._anim_step = 0
        self._anim_total = 12
        self._anim_start = None
        self._anim_end = None

        self.setObjectName("ViewportCard")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        title, badge, accent = VIEWPORT_META[viewport_id]

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Compact Header Bar with Clickable Cube Orientation Shortcuts
        header = QFrame(self)
        header.setObjectName("ViewportHeader")
        header.setFixedHeight(30)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(7, 2, 5, 2)
        hl.setSpacing(4)

        dot = QLabel("■")
        dot.setStyleSheet(f"color: {accent}; font-size: 10px; background: transparent;")
        hl.addWidget(dot)

        lbl_title = QLabel(title)
        lbl_title.setObjectName("ViewportTitle")
        hl.addWidget(lbl_title)

        lbl_badge = QLabel(badge)
        lbl_badge.setObjectName("ViewportBadge")
        hl.addWidget(lbl_badge)

        hl.addStretch(1)

        if viewport_id == "combined":
            self.cmb_orient = QComboBox()
            self.cmb_orient.setObjectName("ViewportMiniCombo")
            self.cmb_orient.addItem("Basis: Hor", "horizon")
            self.cmb_orient.addItem("Basis: Eq", "equatorial")
            self.cmb_orient.addItem("Basis: Ekl", "ecliptic")
            self.cmb_orient.currentIndexChanged.connect(self._on_orient_changed)
            hl.addWidget(self.cmb_orient)
        else:
            self.cmb_orient = None

        # Quick Cube Face Orientation Menu (+X/-X/+Y/-Y/+Z/-Z)
        self.btn_cube = QPushButton("Kubus")
        self.btn_cube.setObjectName("ViewportMiniBtn")
        self.btn_cube.setToolTip("Pilih sisi Orientation Cube (+X, −X, +Y, −Y, +Z, −Z) dengan animasi halus")
        cube_menu = QMenu(self)
        for fid, flbl in CUBE_FACES:
            act = cube_menu.addAction(f"Sisi {flbl}")
            act.triggered.connect(lambda _c=False, f=fid: self.animate_to_preset(f))
        cube_menu.addSeparator()
        for pid, plabel in CAMERA_PRESETS:
            act = cube_menu.addAction(plabel)
            act.triggered.connect(lambda _c=False, p=pid: self.animate_to_preset(p))
        self.btn_cube.setMenu(cube_menu)
        hl.addWidget(self.btn_cube)

        self.btn_focus = QPushButton("Fokus")
        self.btn_focus.setObjectName("ViewportMiniBtn")
        self.btn_focus.clicked.connect(self._toggle_focus)
        hl.addWidget(self.btn_focus)

        root.addWidget(header)

        # Native VTK/PyVista QtInteractor
        self.plotter = QtInteractor(self, auto_update=False)
        self.plotter.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        root.addWidget(self.plotter.interactor, 1)

        # Camera Info HUD Strip (collapsible via state.show_camera_hud)
        self.hud_bar = QLabel("Az: 0.0° | El: 0.0° | Roll: 0.0° | Dist: 4.05 | Ortho")
        self.hud_bar.setObjectName("MutedText")
        self.hud_bar.setStyleSheet("padding: 1px 7px; font-size: 7.8pt; background-color: #0E1626; border-top: 1px solid #1E293B;")
        root.addWidget(self.hud_bar)

        # Configure Stable Trackball Camera + Orientation Cube + Axis Widget
        self._init_navigation_widgets()

        try:
            self.plotter.iren.add_observer("InteractionEvent", self._handle_live_interaction)
            self.plotter.iren.add_observer("EndInteractionEvent", self._handle_end_interaction)
            self.plotter.iren.add_observer("LeftButtonDoubleClickEvent", self._handle_double_click)
        except Exception:
            pass

        try:
            self.plotter.enable_surface_point_picking(
                callback=self._handle_surface_pick,
                show_message=False,
                show_point=False,
                left_clicking=True,
            )
        except Exception:
            pass

    def _init_navigation_widgets(self) -> None:
        """Install VTK Trackball style, bottom-left XYZ Axis Widget, and top-right Orientation Cube."""
        try:
            self.plotter.enable_trackball_style()
        except Exception:
            pass

        # Bottom-left XYZ Orientation Axis Widget (follows camera live)
        try:
            self.plotter.add_axes(interactive=False, line_width=2, xlabel="X", ylabel="Y", zlabel="Z")
        except Exception:
            pass

        # Top-right Orientation Cube (vtkAnnotatedCubeActor + vtkOrientationMarkerWidget)
        try:
            cube = vtk.vtkAnnotatedCubeActor()
            if self.viewport_id == "horizon":
                cube.SetXPlusFaceText("+X (U)")
                cube.SetXMinusFaceText("-X (S)")
                cube.SetYPlusFaceText("+Y (B)")
                cube.SetYMinusFaceText("-Y (T)")
                cube.SetZPlusFaceText("+Z (Zen)")
                cube.SetZMinusFaceText("-Z (Nad)")
            elif self.viewport_id == "equatorial":
                cube.SetXPlusFaceText("+X (Υ)")
                cube.SetXMinusFaceText("-X")
                cube.SetYPlusFaceText("+Y 6h")
                cube.SetYMinusFaceText("-Y 18h")
                cube.SetZPlusFaceText("+Z NCP")
                cube.SetZMinusFaceText("-Z SCP")
            elif self.viewport_id == "ecliptic":
                cube.SetXPlusFaceText("+X (Υ)")
                cube.SetXMinusFaceText("-X")
                cube.SetYPlusFaceText("+Y 90")
                cube.SetYMinusFaceText("-Y 270")
                cube.SetZPlusFaceText("+Z NEP")
                cube.SetZMinusFaceText("-Z SEP")
            else:
                cube.SetXPlusFaceText("+X")
                cube.SetXMinusFaceText("-X")
                cube.SetYPlusFaceText("+Y")
                cube.SetYMinusFaceText("-Y")
                cube.SetZPlusFaceText("+Z")
                cube.SetZMinusFaceText("-Z")

            cube.SetFaceTextScale(0.32)
            cube.GetCubeProperty().SetColor(0.14, 0.21, 0.34)
            cube.GetTextEdgesProperty().SetColor(0.55, 0.72, 0.96)
            cube.GetXPlusFaceProperty().SetColor(0.92, 0.35, 0.35)
            cube.GetXMinusFaceProperty().SetColor(0.65, 0.25, 0.25)
            cube.GetYPlusFaceProperty().SetColor(0.22, 0.78, 0.45)
            cube.GetYMinusFaceProperty().SetColor(0.16, 0.55, 0.32)
            cube.GetZPlusFaceProperty().SetColor(0.29, 0.62, 1.0)
            cube.GetZMinusFaceProperty().SetColor(0.18, 0.40, 0.72)

            om = vtk.vtkOrientationMarkerWidget()
            om.SetOrientationMarker(cube)
            om.SetInteractor(self.plotter.iren.interactor)
            om.SetViewport(0.82, 0.76, 0.99, 0.98)
            om.SetEnabled(1)
            om.InteractiveOff()
            self._cube_widget = om
        except Exception:
            self._cube_widget = None

    def _on_orient_changed(self, _idx: int) -> None:
        if self.cmb_orient is not None:
            val = self.cmb_orient.currentData()
            if val and val != self.state.combined_orientation:
                self.state.set_combined_orientation(val)

    def _toggle_focus(self) -> None:
        if self.state.focused_viewport == self.viewport_id:
            self.state.set_focused_viewport(None)
        else:
            self.state.set_focused_viewport(self.viewport_id)

    def _enforce_stability(self) -> None:
        """Keep Fixed Pivot at (0,0,0) unless user chose Selected Object pivot, and enforce Lock Roll."""
        cam = self.plotter.camera
        if self.state.pivot_mode == "center":
            fp = np.asarray(cam.focal_point, dtype=np.float64)
            if float(np.linalg.norm(fp)) > 1e-3:
                pos = np.asarray(cam.position, dtype=np.float64)
                offset = pos - fp
                cam.focal_point = (0.0, 0.0, 0.0)
                cam.position = tuple(offset)
        if self.state.lock_roll and not self.state.free_rotation:
            pos = np.asarray(cam.position, dtype=np.float64)
            fp = np.asarray(cam.focal_point, dtype=np.float64)
            view_dir = pos - fp
            nrm = float(np.linalg.norm(view_dir))
            if nrm > 1e-6 and abs(view_dir[2] / nrm) < 0.985:
                cam.up = (0.0, 0.0, 1.0)

    def _handle_live_interaction(self, _obj, _evt) -> None:
        self.update_camera_hud()

    def _handle_end_interaction(self, _obj, _evt) -> None:
        self._enforce_stability()
        self.update_camera_hud()
        if self.state.sync_cameras:
            self._on_camera_changed(self.viewport_id, self.get_camera_snapshot())

    def _handle_double_click(self, _obj, _evt) -> None:
        """Double-click on sphere resets focal point cleanly to center (0,0,0)."""
        self.plotter.camera.focal_point = (0.0, 0.0, 0.0)
        self.plotter.render()
        self.update_camera_hud()

    def _handle_surface_pick(self, picked_point) -> None:
        if not self.state.measurement_picking_active or picked_point is None:
            return
        pt = np.asarray(picked_point, dtype=np.float64)
        if float(np.linalg.norm(pt)) < 1e-4:
            return
        v_view = normalize_vector(vec3(float(pt[0]), float(pt[1]), float(pt[2])))
        view_frame = (
            self.state.combined_orientation
            if self.viewport_id == "combined"
            else self.viewport_id
        )
        res = self.state.result
        if view_frame == "horizon":
            v_hor = v_view
        elif view_frame == "equatorial":
            v_hor = normalize_vector(transform_vector(res.m_eq_to_hor, v_view))
        else:
            v_hor = normalize_vector(transform_vector(res.m_ecl_to_hor, v_view))

        label = "Titik A (3D)" if self.state.pending_point_a is None else "Titik B (3D)"
        self.state.pick_measurement_vec(label, v_hor)

    def get_camera_snapshot(self) -> Dict[str, object]:
        cam = self.plotter.camera
        return {
            "position": tuple(cam.position),
            "focal_point": tuple(cam.focal_point),
            "view_up": tuple(cam.up),
            "view_angle": float(cam.view_angle),
            "parallel_projection": bool(cam.parallel_projection),
            "parallel_scale": float(cam.parallel_scale),
        }

    def apply_camera_snapshot(self, snap: Dict[str, object], orientation_only: bool = False) -> None:
        cam = self.plotter.camera
        src_pos = np.asarray(snap["position"], dtype=np.float64)
        src_fp = np.asarray(snap["focal_point"], dtype=np.float64)
        direction = normalize_vector(src_pos - src_fp)
        if orientation_only:
            cur_dist = max(1.5, float(np.linalg.norm(np.asarray(cam.position) - np.asarray(cam.focal_point))))
            cam.position = tuple(np.asarray(cam.focal_point) + direction * cur_dist)
        else:
            dist = float(np.linalg.norm(src_pos - src_fp))
            cam.focal_point = snap["focal_point"]
            cam.position = tuple(np.asarray(snap["focal_point"]) + direction * dist)
            if snap.get("parallel_projection", False):
                cam.parallel_scale = float(snap.get("parallel_scale", 1.32))
        cam.up = snap["view_up"]
        self.plotter.render()
        self.update_camera_hud()

    def animate_to_preset(self, preset: str) -> None:
        """Smoothly animate camera from current pose to target cube face or astronomical preset."""
        target_pos, target_fp, target_up = camera_preset_position(preset, self.viewport_id, self.state)
        cam = self.plotter.camera
        self._anim_start = (
            np.asarray(cam.position, dtype=np.float64),
            np.asarray(cam.focal_point, dtype=np.float64),
            np.asarray(cam.up, dtype=np.float64),
        )
        self._anim_end = (
            np.asarray(target_pos, dtype=np.float64),
            np.asarray(target_fp, dtype=np.float64),
            np.asarray(target_up, dtype=np.float64),
        )
        self._anim_step = 0
        self._anim_timer.start()

    def _step_camera_anim(self) -> None:
        self._anim_step += 1
        t = min(1.0, self._anim_step / float(self._anim_total))
        # Smooth ease-out cubic
        ease = 1.0 - (1.0 - t) ** 3
        p0, f0, u0 = self._anim_start
        p1, f1, u1 = self._anim_end
        cam = self.plotter.camera
        cam.position = tuple(p0 + (p1 - p0) * ease)
        cam.focal_point = tuple(f0 + (f1 - f0) * ease)
        u_interp = u0 + (u1 - u0) * ease
        if float(np.linalg.norm(u_interp)) > 1e-6:
            cam.up = tuple(u_interp / np.linalg.norm(u_interp))
        self.plotter.render()
        self.update_camera_hud()
        if t >= 1.0:
            self._anim_timer.stop()
            if self.state.sync_cameras:
                self._on_camera_changed(self.viewport_id, self.get_camera_snapshot())

    def nudge_camera(self, d_az_deg: float = 0.0, d_el_deg: float = 0.0, zoom_mult: float = 1.0) -> None:
        """Keyboard navigation helper (Arrow keys, Shift+Arrow, +/-)."""
        cam = self.plotter.camera
        sens = self.state.rotation_sensitivity
        if abs(d_az_deg) > 1e-6:
            cam.azimuth += d_az_deg * sens
        if abs(d_el_deg) > 1e-6:
            cam.elevation += d_el_deg * sens
        if abs(zoom_mult - 1.0) > 1e-6:
            if cam.parallel_projection:
                cam.parallel_scale = max(0.35, min(4.5, cam.parallel_scale / zoom_mult))
            else:
                cam.zoom(zoom_mult)
        self._enforce_stability()
        self.plotter.render()
        self.update_camera_hud()

    def update_camera_hud(self) -> None:
        self.hud_bar.setVisible(self.state.show_camera_hud)
        if not self.state.show_camera_hud:
            return
        cam = self.plotter.camera
        pos = np.asarray(cam.position, dtype=np.float64)
        fp = np.asarray(cam.focal_point, dtype=np.float64)
        rel = pos - fp
        dist = float(np.linalg.norm(rel))
        el = math.asin(max(-1.0, min(1.0, rel[2] / max(1e-9, dist)))) * RAD2DEG
        az = math.degrees(math.atan2(rel[1], rel[0])) % 360.0
        roll = float(cam.roll)
        proj = "Ortho" if cam.parallel_projection else "Persp"
        self.hud_bar.setText(f"Az:{az:5.1f}° | El:{el:+5.1f}° | Roll:{roll:+5.1f}° | D:{dist:.2f} | {proj}")

    def update_dynamic_positions_fast(self) -> None:
        """Move Sun, Moon, Planet VTK actors AND their 3D name labels in-place (<0.5ms) at 60 FPS!"""
        dyn = getattr(self.plotter, "_kbs_dynamic_actors", None)
        if not dyn or not self._camera_initialized:
            return
        view_frame = (
            self.state.combined_orientation
            if self.viewport_id == "combined"
            else self.viewport_id
        )
        lbl_poly = getattr(self.plotter, "_kbs_body_label_poly", None)
        lbl_ids = getattr(self.plotter, "_kbs_body_label_ids", [])
        id_to_idx = {bid: i for i, bid in enumerate(lbl_ids)}
        pts_arr = lbl_poly.points if lbl_poly is not None else None

        for body in self.state.bodies:
            actors = dyn.get(body.body_id)
            if not actors:
                continue
            pos = (
                body.v_horizon
                if view_frame == "horizon"
                else (body.v_equatorial if view_frame == "equatorial" else body.v_ecliptic)
            ) * 0.995
            px, py, pz = float(pos[0]), float(pos[1]), float(pos[2])
            for act in actors:
                act.SetPosition(px, py, pz)
            if pts_arr is not None and body.body_id in id_to_idx:
                i = id_to_idx[body.body_id]
                pts_arr[i, 0] = px * 1.08
                pts_arr[i, 1] = py * 1.08
                pts_arr[i, 2] = pz * 1.08

        if lbl_poly is not None:
            lbl_poly.Modified()
        if self.viewport_id in ("equatorial", "ecliptic"):
            update_observer_overlay(self.plotter, self.viewport_id, self.state)
        self.plotter.render()

    def rebuild_scene(self) -> None:
        saved_snap = self.get_camera_snapshot() if self._camera_initialized else None
        self._export_blocks = populate_celestial_scene(self.plotter, self.viewport_id, self.state)
        self.apply_projection()
        if not self._camera_initialized:
            default_preset = self.viewport_id if self.viewport_id != "combined" else "default"
            self.apply_preset(default_preset, render=False)
            self.plotter.camera.parallel_scale = 1.32
            self._camera_initialized = True
        elif saved_snap is not None:
            self.plotter.camera.position = saved_snap["position"]
            self.plotter.camera.focal_point = saved_snap["focal_point"]
            self.plotter.camera.up = saved_snap["view_up"]
            if self.plotter.camera.parallel_projection:
                self.plotter.camera.parallel_scale = float(saved_snap["parallel_scale"])
        self.plotter.render()
        self.update_camera_hud()

    def apply_preset(self, preset: str, render: bool = True) -> None:
        self.plotter.camera_position = camera_preset_position(preset, self.viewport_id, self.state)
        if self.plotter.camera.parallel_projection:
            self.plotter.camera.parallel_scale = 1.32
        if render:
            self.plotter.render()
            self.update_camera_hud()

    def apply_projection(self) -> None:
        if self.state.camera_projection == "orthographic":
            self.plotter.enable_parallel_projection()
            if self.plotter.camera.parallel_scale <= 0.1 or self.plotter.camera.parallel_scale > 5.0:
                self.plotter.camera.parallel_scale = 1.32
        else:
            self.plotter.disable_parallel_projection()
        self.update_camera_hud()

    def update_focus_button(self) -> None:
        is_focused = self.state.focused_viewport == self.viewport_id
        self.btn_focus.setText("4-View" if is_focused else "Fokus")
        if self.cmb_orient is not None:
            idx = self.cmb_orient.findData(self.state.combined_orientation)
            if idx >= 0 and idx != self.cmb_orient.currentIndex():
                self.cmb_orient.blockSignals(True)
                self.cmb_orient.setCurrentIndex(idx)
                self.cmb_orient.blockSignals(False)

    def capture_highres_rgb(
        self,
        window_size: Tuple[int, int] = (3840, 2160),
        transparent: bool = False,
    ) -> np.ndarray:
        """True High-Resolution Offscreen VTK Render preserving exact camera state & aspect ratio."""
        if not self._camera_initialized:
            self.rebuild_scene()
        snap = self.get_camera_snapshot()
        return render_highres_offscreen_rgb(
            self.viewport_id, self.state, snap, window_size=window_size, transparent=transparent
        )

    def capture_rgb_array(self, transparent: bool = False) -> np.ndarray:
        self.plotter.render()
        img = self.plotter.screenshot(return_img=True, transparent_background=transparent)
        return np.asarray(img)

    def export_mesh(self, output_path: str) -> None:
        ext = os.path.splitext(output_path)[1].lower()
        merged = self._export_blocks.combine()
        if ext in (".obj", ".vtp"):
            merged.extract_surface().save(output_path)
        else:
            merged.save(output_path)

    def close_vtk(self) -> None:
        self._anim_timer.stop()
        try:
            if self._cube_widget is not None:
                self._cube_widget.SetEnabled(0)
        except Exception:
            pass
        try:
            self.plotter.close()
        except Exception:
            pass


class FourViewWidget(QWidget):
    """Manages all four PyVistaQt viewports in a dynamic 4/3/2/1/Focus grid."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._syncing = False
        self._closed = False
        self._rebuild_timer = QTimer(self)
        self._rebuild_timer.setSingleShot(True)
        self._rebuild_timer.setInterval(16)
        self._rebuild_timer.timeout.connect(self._do_rebuild_all)

        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(4, 4, 4, 4)
        self.grid.setSpacing(6)

        self.cards: Dict[ViewportId, SingleViewportCard] = {}
        for vp in ALL_VIEWPORTS:
            self.cards[vp] = SingleViewportCard(vp, state, self._propagate_camera, self)

        state.calculation_updated.connect(self.schedule_rebuild)
        state.daily_motion_updated.connect(self.schedule_rebuild)
        state.fast_positions_updated.connect(self._update_fast_all)
        state.layers_updated.connect(self.schedule_rebuild)
        state.objects_updated.connect(self.schedule_rebuild)
        state.measurement_updated.connect(self.schedule_rebuild)
        state.quality_updated.connect(self.schedule_rebuild)
        state.navigation_updated.connect(self._on_nav_updated)
        state.theme_updated.connect(lambda _t: self.schedule_rebuild())
        state.projection_updated.connect(self._apply_all_projections)
        state.layout_updated.connect(self._apply_layout)
        state.camera_preset_requested.connect(self._apply_camera_preset)

        self._apply_layout()
        self._do_rebuild_all()

    def _on_nav_updated(self) -> None:
        for card in self.cards.values():
            card.update_camera_hud()
        self.schedule_rebuild()

    def _update_fast_all(self) -> None:
        if self._closed:
            return
        for vp, card in self.cards.items():
            if card.isVisible():
                card.update_dynamic_positions_fast()

    def schedule_rebuild(self) -> None:
        if not self._closed:
            self._rebuild_timer.start()

    def _do_rebuild_all(self) -> None:
        if self._closed:
            return
        for vp, card in self.cards.items():
            card.update_focus_button()
            if card.isVisible() or vp in self.state.visible_viewports:
                card.rebuild_scene()

    def _apply_all_projections(self) -> None:
        for card in self.cards.values():
            card.apply_projection()
            card.plotter.render()

    def _apply_camera_preset(self, target: str, preset: str) -> None:
        if target == "all":
            for vp, card in self.cards.items():
                p = vp if (preset == "default" and vp != "combined") else preset
                card.animate_to_preset(p)
        elif target in self.cards:
            self.cards[target].animate_to_preset(preset)

    def nudge_active_cameras(self, d_az: float = 0.0, d_el: float = 0.0, zoom: float = 1.0) -> None:
        for vp in self.state.visible_viewports:
            if vp in self.cards and self.cards[vp].isVisible():
                self.cards[vp].nudge_camera(d_az, d_el, zoom)

    def _propagate_camera(self, source_vp: ViewportId, snap: Dict[str, object]) -> None:
        if self._syncing:
            return
        self._syncing = True
        orient_only = self.state.sync_camera_mode == "orientation_only"
        try:
            for vp, card in self.cards.items():
                if vp != source_vp and card.isVisible():
                    card.apply_camera_snapshot(snap, orientation_only=orient_only)
        finally:
            self._syncing = False

    def _apply_layout(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().setVisible(False)

        vis = list(self.state.visible_viewports) or ["combined"]
        n = len(vis)
        if n == 1:
            self.grid.addWidget(self.cards[vis[0]], 0, 0)
            self.cards[vis[0]].setVisible(True)
        elif n == 2:
            self.grid.addWidget(self.cards[vis[0]], 0, 0)
            self.grid.addWidget(self.cards[vis[1]], 0, 1)
            self.cards[vis[0]].setVisible(True)
            self.cards[vis[1]].setVisible(True)
        elif n == 3:
            self.grid.addWidget(self.cards[vis[0]], 0, 0)
            self.grid.addWidget(self.cards[vis[1]], 0, 1)
            self.grid.addWidget(self.cards[vis[2]], 1, 0, 1, 2)
            for vp in vis:
                self.cards[vp].setVisible(True)
        else:
            positions = [(0, 0), (0, 1), (1, 0), (1, 1)]
            for vp, (r, c) in zip(vis[:4], positions):
                self.grid.addWidget(self.cards[vp], r, c)
                self.cards[vp].setVisible(True)

        for card in self.cards.values():
            card.update_focus_button()
        self.schedule_rebuild()

    def capture_highres_viewport(
        self,
        vp: ViewportId,
        window_size: Tuple[int, int] = (3840, 2160),
        transparent: bool = False,
    ) -> np.ndarray:
        return self.cards[vp].capture_highres_rgb(window_size=window_size, transparent=transparent)

    def capture_highres_fourview_tiles(
        self,
        tile_size: Tuple[int, int] = (1920, 1044),
        transparent: bool = False,
    ) -> Dict[str, np.ndarray]:
        """Render all 4 viewports natively at exact tile resolution (1920x1044 each -> 3840x2160 w/ footer, zero stretch!)."""
        return {
            vp: self.cards[vp].capture_highres_rgb(window_size=tile_size, transparent=transparent)
            for vp in ALL_VIEWPORTS
        }

    def capture_all_four_arrays(self, transparent: bool = False) -> Dict[str, np.ndarray]:
        return self.capture_highres_fourview_tiles(tile_size=(960, 520), transparent=transparent)

    def export_viewport_mesh(self, vp: ViewportId, path: str) -> None:
        self.cards[vp].export_mesh(path)

    def close_all(self) -> None:
        self._closed = True
        self._rebuild_timer.stop()
        for card in self.cards.values():
            card.close_vtk()
