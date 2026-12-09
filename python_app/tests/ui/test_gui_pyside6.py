"""Automated PySide6 + PyVistaQt GUI Tests using pytest-qt."""

from __future__ import annotations

import os

os.environ["QT_API"] = "pyside6"

from kbs.ui.main_window import MainWindow


def test_main_window_lifecycle_and_controls(qtbot):
    win = MainWindow()
    qtbot.addWidget(win)
    win.show()
    qtbot.wait(200)

    # Verify 4 PyVistaQt viewports are created and visible in default 4-View mode
    assert win.state.layout_mode == "four"
    assert len(win.four_view.cards) == 4
    for card in win.four_view.cards.values():
        assert card.isVisible()

    # Test swapping transformation systems
    orig_src = win.state.source_system
    orig_tgt = win.state.target_system
    win.state.swap_systems()
    qtbot.wait(50)
    assert win.state.source_system == orig_tgt
    assert win.state.target_system == orig_src
    assert win.state.result.valid
    assert win.state.result.round_trip_error_arcsec < 1e-6

    # Test Formula Inspector depth switching (Level 1 -> 2 -> 3)
    for lvl in (1, 2, 3):
        win.formula_panel._set_level(lvl)
        qtbot.wait(50)
        assert win.state.formula_level == lvl

    # Test Layer Manager toggling
    win.state.set_layer_value("horizonPlane", False)
    assert win.state.layers["horizonPlane"] is False
    win.state.restore_default_layers()
    assert win.state.layers["horizonPlane"] is True

    # Test Astronomical Objects toggling
    win.state.set_body_visible("Saturn", False)
    assert win.state.visible_bodies["Saturn"] is False
    win.state.set_body_group("all", True)
    assert win.state.visible_bodies["Pluto"] is True

    # Test Measurement Lab Sun <-> Moon separation
    win.state.measure_objects("Sun", "Moon")
    assert win.state.active_measurement is not None
    assert 0.0 <= win.state.active_measurement.separation_deg <= 180.0

    # Test Layout switching (4 -> 2 -> Focus -> 4)
    win.state.set_layout_mode("two")
    assert len(win.state.visible_viewports) == 2
    win.state.set_focused_viewport("combined")
    assert win.state.layout_mode == "focus"
    assert win.state.visible_viewports == ["combined"]
    win.state.set_focused_viewport(None)
    assert win.state.layout_mode == "four"

    # Test Orthographic / Perspective toggle & theme toggle
    win.btn_ortho.setChecked(True)
    assert win.state.camera_projection == "orthographic"
    win._toggle_theme()
    assert win.state.theme == "light"
    win._toggle_theme()
    assert win.state.theme == "dark"

    win.close()
