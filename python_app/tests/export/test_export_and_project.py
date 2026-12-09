"""Export Engine (PDF, CSV, JSON, Markdown, Four-View PNG) & .kbsproj Round-Trip Tests."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from kbs.features.export import (
    compose_four_view_png,
    export_csv,
    export_json,
    export_markdown,
    export_pdf_report,
)
from kbs.state import AppState


def test_export_all_formats_and_project_round_trip(tmp_path: Path):
    state = AppState()
    state.apply_preset("rinto_moon")
    state.measure_objects("Sun", "Moon")

    # 1. CSV, JSON, Markdown
    p_csv = tmp_path / "out.csv"
    p_json = tmp_path / "out.json"
    p_md = tmp_path / "out.md"
    export_csv(state, p_csv)
    export_json(state, p_json)
    export_markdown(state, p_md)

    assert p_csv.exists() and p_csv.stat().st_size > 100
    assert p_json.exists()
    data = json.loads(p_json.read_text(encoding="utf-8"))
    assert data["app"] == "QELHORA"
    assert "horizon" in data
    assert p_md.exists() and "QELHORA" in p_md.read_text(encoding="utf-8")

    # 2. Four-View 2x2 PNG composite
    dummy = np.full((240, 320, 3), 24, dtype=np.uint8)
    p_png = tmp_path / "fourview.png"
    compose_four_view_png(
        {"horizon": dummy, "equatorial": dummy, "ecliptic": dummy, "combined": dummy},
        str(p_png),
        target_size=(1280, 720),
    )
    assert p_png.exists()
    with Image.open(p_png) as im:
        assert im.size == (1280, 720)

    # 3. ReportLab PDF Level 1, 2, 3
    for lvl in (1, 2, 3):
        p_pdf = tmp_path / f"report_l{lvl}.pdf"
        export_pdf_report(state, p_pdf, level=lvl, four_view_png=p_png if lvl == 3 else None)
        assert p_pdf.exists() and p_pdf.stat().st_size > 1500
        assert p_pdf.read_bytes()[:4] == b"%PDF"

    # 4. .kbsproj Save & Load Round-Trip
    p_proj = tmp_path / "session.kbsproj"
    state.save_project_file(str(p_proj))
    state2 = AppState()
    state2.load_project_file(str(p_proj))
    assert state2.source_system == state.source_system
    assert state2.target_system == state.target_system
    assert abs(state2.result.equatorial.ra_deg - state.result.equatorial.ra_deg) < 1e-6
