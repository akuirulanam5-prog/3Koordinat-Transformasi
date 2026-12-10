"""Vector SVG Mathematical Formula Renderer (Matplotlib MathText -> SVG -> PySide6 QSvgWidget).

Features:
- 100% offline, zero external TeX or CDN dependency
- Validates every expression with MathTextParser BEFORE rendering (never emits raw LaTeX!)
- Renders crisp vector SVG bytes with LRU cache keyed by (expr, font_size, color, bg_color)
- Returns exact natural pixel dimensions so QSvgWidget scales cleanly at 100%/125%/150% Windows DPI.
"""

from __future__ import annotations

import io
import re
from functools import lru_cache
from typing import Tuple

from matplotlib.backends.backend_svg import FigureCanvasSVG
from matplotlib.figure import Figure

from kbs.core.formulas.formula_models import RenderedSvgFormula
from kbs.core.formulas.formula_validator import validate_mathtext_expression


def _extract_svg_size_px(svg_bytes: bytes) -> Tuple[int, int]:
    """Read width/height in pt/px from SVG header to preserve exact aspect ratio in QSvgWidget."""
    head = svg_bytes[:600].decode("utf-8", errors="ignore")
    mw = re.search(r'width="([0-9.]+)(pt|px)?"', head)
    mh = re.search(r'height="([0-9.]+)(pt|px)?"', head)
    scale = 1.3333  # 1 pt = 96/72 px
    w = int(round(float(mw.group(1)) * (scale if (mw.group(2) == "pt") else 1.0))) if mw else 220
    h = int(round(float(mh.group(1)) * (scale if (mh.group(2) == "pt") else 1.0))) if mh else 30
    return max(24, w), max(18, h)


@lru_cache(maxsize=256)
def render_mathtext_svg_bytes(
    raw_expr: str,
    font_size: int = 11,
    text_color: str = "#F8FAFC",
    bg_color: str = "none",
) -> RenderedSvgFormula:
    """Validate and render a single atomic mathematical expression into crisp vector SVG."""
    ok, wrapped, err = validate_mathtext_expression(raw_expr)
    if not ok:
        return RenderedSvgFormula(
            ok=False,
            svg_bytes=b"",
            width_px=0,
            height_px=0,
            source_latex=raw_expr,
            error_message=err,
        )

    fig = Figure(figsize=(0.1, 0.1), dpi=96)
    fig.patch.set_alpha(0.0 if bg_color == "none" else 1.0)
    if bg_color != "none":
        fig.patch.set_facecolor(bg_color)
    canvas = FigureCanvasSVG(fig)
    fig.text(
        0.0,
        0.0,
        wrapped,
        fontsize=font_size,
        color=text_color,
        va="bottom",
        ha="left",
        usetex=False,
        math_fontfamily="stix",
    )
    buf = io.BytesIO()
    try:
        canvas.draw()
        fig.savefig(
            buf,
            format="svg",
            transparent=(bg_color == "none"),
            bbox_inches="tight",
            pad_inches=0.05,
        )
        svg_data = buf.getvalue()
        w_px, h_px = _extract_svg_size_px(svg_data)
        return RenderedSvgFormula(
            ok=True,
            svg_bytes=svg_data,
            width_px=w_px,
            height_px=h_px,
            source_latex=wrapped,
            error_message="",
        )
    except Exception as exc:
        return RenderedSvgFormula(
            ok=False,
            svg_bytes=b"",
            width_px=0,
            height_px=0,
            source_latex=wrapped,
            error_message=f"SVG render error: {exc}",
        )


def render_formula_svg(
    raw_expr: str,
    font_size: int = 11,
    text_color: str = "#F8FAFC",
) -> RenderedSvgFormula:
    return render_mathtext_svg_bytes(raw_expr, font_size, text_color, "none")
