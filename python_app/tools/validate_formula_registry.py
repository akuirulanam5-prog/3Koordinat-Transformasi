"""CLI Formula Registry & Calculation Trace Validator (Section K)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kbs.core.astronomical_time import ObservationTime, ObserverLocation
from kbs.core.formulas import (
    FORMULA_REGISTRY,
    render_formula_svg,
    validate_all_registry_formulas,
    validate_mathtext_expression,
)
from kbs.core.formulas.formula_normalizer import split_top_level_clauses
from kbs.core.transformations import TransformationInput, TransformationRequest, transform_coordinates


def main() -> int:
    results = validate_all_registry_formulas(FORMULA_REGISTRY)
    failed = [r for r in results if not r.valid]
    print(f"=== QELHORA Formula Registry Validation: {len(results) - len(failed)}/{len(results)} VALID ===")
    for r in failed:
        print(f"  [FAIL] {r.formula_id}: {r.errors}")

    # Validate SVG generation for every registry formula line
    svg_failures = 0
    for entry in FORMULA_REGISTRY.values():
        for ln in entry.mathtext_lines:
            rf = render_formula_svg(ln)
            if not rf.ok or not rf.svg_bytes.startswith(b"<?xml"):
                svg_failures += 1
                print(f"  [SVG FAIL] {entry.formula_id}: {rf.error_message}")

    # Validate all 6 transformation directions' live CalculationTrace formulas & substitutions
    trace_checks = 0
    trace_failures = 0
    obs = ObserverLocation("Semarang", -7.0004, 110.3612, 10.0, 7.0)
    t = ObservationTime(2026, 12, 9, 12, 0, 0.0, 7.0)
    coords = TransformationInput(altitude_deg=35.0, azimuth_deg=120.0, ra_hours=6.7525, dec_deg=-16.716111, ecl_lon_deg=105.0, ecl_lat_deg=-39.5)
    for src, tgt in (
        ("equatorial", "horizon"),
        ("horizon", "equatorial"),
        ("equatorial", "ecliptic"),
        ("ecliptic", "equatorial"),
        ("horizon", "ecliptic"),
        ("ecliptic", "horizon"),
    ):
        res = transform_coordinates(TransformationRequest(src, tgt, coords, obs, t))
        for step in res.trace:
            for blob in (step.equation_mathtext, step.substitution_mathtext):
                if not blob:
                    continue
                for clause in split_top_level_clauses(blob):
                    trace_checks += 1
                    ok, _, err = validate_mathtext_expression(clause)
                    if not ok:
                        trace_failures += 1
                        print(f"  [TRACE FAIL] {src}->{tgt} {step.step_id}: {clause} -> {err}")

    print(f"=== SVG Renders Checked: OK ({svg_failures} failures) ===")
    print(f"=== Live 6-Way Trace Clauses Checked: {trace_checks - trace_failures}/{trace_checks} VALID ===")
    return 0 if (not failed and svg_failures == 0 and trace_failures == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
