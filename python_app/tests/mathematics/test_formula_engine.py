"""Unit & Regression Tests for QELHORA Formula Registry, Normalizer, Validator & SVG Renderer."""

from __future__ import annotations

import os

os.environ["QT_API"] = "pyside6"

from kbs.core.astronomical_time import ObservationTime, ObserverLocation
from kbs.core.formulas import (
    FORMULA_REGISTRY,
    render_formula_svg,
    validate_all_registry_formulas,
    validate_mathtext_expression,
)
from kbs.core.formulas.formula_normalizer import split_top_level_clauses
from kbs.core.transformations import TransformationInput, TransformationRequest, transform_coordinates
from kbs.ui.widgets.formula_widget import FormulaWidget


def test_all_registry_formulas_validate_and_render_svg():
    results = validate_all_registry_formulas(FORMULA_REGISTRY)
    assert len(results) >= 11
    for r in results:
        assert r.valid, f"{r.formula_id} failed: {r.errors}"

    for entry in FORMULA_REGISTRY.values():
        for ln in entry.mathtext_lines:
            rf = render_formula_svg(ln)
            assert rf.ok, f"SVG failed for {entry.formula_id}: {rf.error_message}"
            assert b"<svg" in rf.svg_bytes
            assert rf.width_px > 20 and rf.height_px > 12


def test_user_screenshot_regression_atan2_intact_and_no_raw_dollars():
    """Regression for user screenshot: atan2(y, x) must NEVER be split across boxes,
    and substitutions like H = 341.746°, phi = -6.209°, delta = -16.716° must render cleanly without raw $.
    """
    eq_block = (
        r"$\sin h = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos H, \quad "
        r"A = \mathrm{atan2}(-\cos\delta\sin H,\; \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H)$"
    )
    clauses = split_top_level_clauses(eq_block)
    assert len(clauses) == 2
    assert clauses[0].startswith(r"\sin h")
    assert r"\mathrm{atan2}(-\cos\delta\sin H" in clauses[1]
    assert clauses[1].endswith(")")

    for c in clauses:
        ok, wrapped, err = validate_mathtext_expression(c)
        assert ok, err
        assert wrapped.count("$") == 2
        rf = render_formula_svg(c)
        assert rf.ok and b"<svg" in rf.svg_bytes

    sub_block = r"$H = 341.746^\circ,\; \varphi = -6.209^\circ,\; \delta = -16.716^\circ \Rightarrow h = 9.4869^\circ,\; A = 115.7912^\circ$"
    for c in split_top_level_clauses(sub_block):
        ok, _, err = validate_mathtext_expression(c)
        assert ok, err
        assert render_formula_svg(c).ok


def test_all_six_transformation_traces_pass_mathtext_and_svg(qtbot):
    obs = ObserverLocation("Semarang", -7.0004, 110.3612, 10.0, 7.0)
    t = ObservationTime(2026, 12, 9, 12, 0, 0.0, 7.0)
    coords = TransformationInput(35.0, 120.0, 6.7525, -16.716111, 105.0, -39.5)

    for src, tgt in (
        ("equatorial", "horizon"),
        ("horizon", "equatorial"),
        ("equatorial", "ecliptic"),
        ("ecliptic", "equatorial"),
        ("horizon", "ecliptic"),
        ("ecliptic", "horizon"),
    ):
        res = transform_coordinates(TransformationRequest(src, tgt, coords, obs, t))
        assert res.valid
        for step in res.trace:
            if step.equation_mathtext:
                fw = FormulaWidget(step.equation_mathtext)
                qtbot.addWidget(fw)
            if step.substitution_mathtext:
                fw2 = FormulaWidget(step.substitution_mathtext)
                qtbot.addWidget(fw2)
