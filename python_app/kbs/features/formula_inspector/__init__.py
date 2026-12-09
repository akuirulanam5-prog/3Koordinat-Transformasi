"""Offline Mathematical Formula Renderer using Matplotlib MathText -> QPixmap.

Renders crisp LaTeX/MathText equations completely offline inside PySide6 Qt Widgets
with LRU caching and zero browser/internet dependency.
"""

from __future__ import annotations

import io
from functools import lru_cache

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PySide6.QtGui import QImage, QPixmap


@lru_cache(maxsize=128)
def render_mathtext_png_bytes(
    mathtext: str,
    text_color: str = "#E2E8F0",
    bg_color: str = "#0D1421",
    font_size: int = 10,
    dpi: int = 150,
) -> bytes:
    """Render a Matplotlib MathText string to tight PNG bytes completely offline."""
    fig = Figure(figsize=(5.5, 0.55), dpi=dpi)
    fig.patch.set_facecolor(bg_color)
    canvas = FigureCanvasAgg(fig)
    fig.text(
        0.02,
        0.5,
        mathtext,
        fontsize=font_size,
        color=text_color,
        va="center",
        ha="left",
        usetex=False,
    )
    buf = io.BytesIO()
    try:
        canvas.draw()
        fig.savefig(
            buf,
            format="png",
            dpi=dpi,
            facecolor=bg_color,
            bbox_inches="tight",
            pad_inches=0.06,
        )
    except Exception:
        # Plain text fallback if any unusual symbol fails MathText parsing
        fig.clear()
        fig.patch.set_facecolor(bg_color)
        clean = mathtext.replace("$", "")
        fig.text(0.02, 0.5, clean, fontsize=font_size - 1, color=text_color, va="center", ha="left")
        canvas.draw()
        fig.savefig(buf, format="png", dpi=dpi, facecolor=bg_color, bbox_inches="tight", pad_inches=0.06)
    return buf.getvalue()


def render_mathtext_pixmap(
    mathtext: str,
    text_color: str = "#E2E8F0",
    bg_color: str = "#0D1421",
    font_size: int = 10,
    dpi: int = 140,
) -> QPixmap:
    png_bytes = render_mathtext_png_bytes(mathtext, text_color, bg_color, font_size, dpi)
    img = QImage.fromData(png_bytes, "PNG")
    return QPixmap.fromImage(img)
