"""Reusable SVG Mathematical Formula Widget powered by PySide6 QSvgRenderer (Section F).

Renders validated Matplotlib MathText equations as sharp vector SVG inside QELHORA:
- Preserves exact aspect ratio across 100%/125%/150% Windows DPI scaling
- Never displays raw LaTeX '$' delimiters on normal formulas
- Never splits inside parentheses or atan2(y, x) arguments
- Provides clean fallback notice + Copy LaTeX button on any genuine syntax error.
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from kbs.core.formulas.formula_normalizer import split_top_level_clauses
from kbs.core.formulas.formula_renderer import render_formula_svg


class _SvgEquationLine(QWidget):
    """Paints a single validated vector SVG equation at native aspect ratio without clipping."""

    def __init__(
        self,
        svg_bytes: bytes,
        width_px: int,
        height_px: int,
        align_center: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._renderer = QSvgRenderer(QByteArray(svg_bytes), self)
        self._nat_w = max(24, int(width_px))
        self._nat_h = max(20, int(height_px))
        self._align_center = align_center
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setFixedHeight(self._nat_h + 6)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def sizeHint(self) -> QSize:
        return QSize(self._nat_w + 4, self._nat_h + 6)

    def minimumSizeHint(self) -> QSize:
        return QSize(min(120, self._nat_w), self._nat_h + 6)

    def paintEvent(self, _event) -> None:
        if not self._renderer.isValid():
            return
        avail_w = max(1.0, float(self.width()) - 4.0)
        avail_h = max(1.0, float(self.height()) - 4.0)
        # Keep natural size when it fits; shrink proportionally ONLY if wider than panel
        scale = min(1.0, avail_w / float(self._nat_w), avail_h / float(self._nat_h))
        draw_w = float(self._nat_w) * scale
        draw_h = float(self._nat_h) * scale
        x = (float(self.width()) - draw_w) * 0.5 if self._align_center else 2.0
        y = (float(self.height()) - draw_h) * 0.5

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        self._renderer.render(painter, QRectF(x, y, draw_w, draw_h))
        painter.end()


class FormulaWidget(QFrame):
    """Displays one or more atomic mathematical equations rendered as crisp vector SVG."""

    def __init__(
        self,
        equations: Sequence[str] | str,
        font_size: int = 12,
        text_color: str = "#F8FAFC",
        bg_color: str = "#0D1522",
        align_center: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("FormulaSvgBox")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet(
            f"QFrame#FormulaSvgBox {{ background-color: {bg_color}; border: 1px solid #223047; border-radius: 6px; }}"
        )

        # Normalize input into atomic lines WITHOUT ever splitting inside parentheses!
        lines: List[str] = []
        if isinstance(equations, str):
            for raw_ln in equations.splitlines():
                lines.extend(split_top_level_clauses(raw_ln))
        else:
            for item in equations:
                for raw_ln in str(item).splitlines():
                    lines.extend(split_top_level_clauses(raw_ln))

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 8, 10, 8)
        outer.setSpacing(6)

        total_h = 18  # top+bottom margins + border
        for expr in lines:
            rendered = render_formula_svg(expr, font_size=font_size, text_color=text_color)
            if rendered.ok and rendered.svg_bytes:
                line_w = _SvgEquationLine(
                    rendered.svg_bytes,
                    rendered.width_px,
                    rendered.height_px,
                    align_center=align_center,
                    parent=self,
                )
                outer.addWidget(line_w)
                total_h += line_w.height() + 6
            else:
                # Honest rendering failure card (never silently displays raw LaTeX as if normal)
                err_row = QHBoxLayout()
                lbl_err = QLabel(f"Formula render error: {rendered.error_message}")
                lbl_err.setStyleSheet("color: #F87171; font-size: 8.5pt; border: none; background: transparent;")
                lbl_err.setWordWrap(True)
                btn_cp = QPushButton("Copy LaTeX")
                btn_cp.setObjectName("ViewportMiniBtn")
                btn_cp.clicked.connect(lambda _c=False, tx=expr: QApplication.clipboard().setText(tx))
                err_row.addWidget(lbl_err, 1)
                err_row.addWidget(btn_cp)
                outer.addLayout(err_row)
                total_h += 34

        self.setFixedHeight(max(38, total_h))
