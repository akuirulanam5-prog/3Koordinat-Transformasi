"""Formula Inspector Panel — Clean Multi-Line Offline Matplotlib MathText + Lazy Rendering."""

from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from kbs.features.formula_inspector import render_mathtext_pixmap
from kbs.state import AppState


def _split_clean_equations(raw: str) -> List[str]:
    """Split long multi-clause MathText equations into clean, readable individual lines."""
    if not raw:
        return []
    txt = raw.strip()
    # Strip outer $...$ if present so we can split cleanly and re-wrap each line safely
    if txt.startswith("$") and txt.endswith("$") and txt.count("$") == 2:
        txt = txt[1:-1].strip()

    # Split on explicit separators (\quad, \; , semicolon, or comma between equations)
    chunks: List[str] = []
    for sep in (r"\quad", r"\qquad", "; "):
        if sep in txt:
            txt = txt.replace(sep, "\n")
    for line in txt.splitlines():
        s = line.strip().strip(",").strip()
        if not s:
            continue
        # Ensure balanced $...$ for Matplotlib MathText parser
        if "$" not in s:
            s = f"${s}$"
        chunks.append(s)
    return chunks if chunks else [raw]


class FormulaPanel(QWidget):
    """Renders structured calculation traces cleanly at Level 1, 2, or 3 with lazy rendering."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._dirty = True

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("Kedalaman:"))
        self.btn_l1 = QPushButton("L1 Ringkas")
        self.btn_l2 = QPushButton("L2 Rumus")
        self.btn_l3 = QPushButton("L3 Rinci")
        for lvl, btn in ((1, self.btn_l1), (2, self.btn_l2), (3, self.btn_l3)):
            btn.setCheckable(True)
            btn.clicked.connect(lambda _c=False, lv=lvl: self._set_level(lv))
            bar.addWidget(btn)
        root.addLayout(bar)

        bar2 = QHBoxLayout()
        self.btn_copy_tex = QPushButton("Salin Rumus (LaTeX)")
        self.btn_copy_tex.clicked.connect(self._copy_latex)
        self.btn_copy_txt = QPushButton("Salin Ringkasan")
        self.btn_copy_txt.clicked.connect(self._copy_summary)
        bar2.addWidget(self.btn_copy_tex)
        bar2.addWidget(self.btn_copy_txt)
        bar2.addStretch(1)
        root.addLayout(bar2)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.content = QWidget()
        self.steps_layout = QVBoxLayout(self.content)
        self.steps_layout.setContentsMargins(2, 2, 4, 10)
        self.steps_layout.setSpacing(8)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)

        state.calculation_updated.connect(self._mark_dirty_and_refresh)
        state.formula_level_updated.connect(self._mark_dirty_and_refresh)
        state.theme_updated.connect(lambda _t: self._mark_dirty_and_refresh())

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._dirty:
            self.refresh()

    def _mark_dirty_and_refresh(self) -> None:
        self._dirty = True
        if self.isVisible():
            self.refresh()

    def _set_level(self, lvl: int) -> None:
        self.state.formula_level = lvl  # type: ignore[assignment]
        self.state.formula_level_updated.emit()

    def _copy_latex(self) -> None:
        res = self.state.result
        if not res.valid:
            return
        lines = [f"% {s.title}\n{s.equation_mathtext}" for s in res.trace if s.equation_mathtext]
        QApplication.clipboard().setText("\n\n".join(lines))
        self.state.status_updated.emit("Rumus LaTeX/MathText disalin ke clipboard.")

    def _copy_summary(self) -> None:
        res = self.state.result
        if not res.valid:
            return
        lines = [f"{s.title}: {s.output_value} ({s.unit})" for s in res.trace]
        QApplication.clipboard().setText("\n".join(lines))
        self.state.status_updated.emit("Ringkasan perhitungan disalin ke clipboard.")

    def _add_equation_block(self, raw_tex: str, text_color: str, bg_color: str, font_size: int) -> QWidget:
        box = QFrame()
        box.setStyleSheet(
            f"QFrame {{ background-color: {bg_color}; border: 1px solid #223047; border-radius: 4px; padding: 4px 6px; }}"
        )
        vl = QVBoxLayout(box)
        vl.setContentsMargins(4, 4, 4, 4)
        vl.setSpacing(4)
        max_w = max(290, self.scroll.viewport().width() - 36)
        for line_tex in _split_clean_equations(raw_tex):
            pm = render_mathtext_pixmap(
                line_tex,
                font_size=font_size,
                dpi=145,
                text_color=text_color,
                bg_color=bg_color,
            )
            if not pm.isNull():
                if pm.width() > max_w:
                    pm = pm.scaledToWidth(max_w, Qt.SmoothTransformation)
                lbl = QLabel()
                lbl.setPixmap(pm)
                lbl.setMinimumHeight(pm.height() + 4)
                lbl.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
                lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                vl.addWidget(lbl)
        box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        return box

    def refresh(self) -> None:
        self._dirty = False
        lvl = self.state.formula_level
        self.btn_l1.setChecked(lvl == 1)
        self.btn_l2.setChecked(lvl == 2)
        self.btn_l3.setChecked(lvl == 3)

        while self.steps_layout.count():
            item = self.steps_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        res = self.state.result
        if not res.valid:
            self.steps_layout.addWidget(QLabel("Input tidak valid — perbaiki parameter di panel kiri."))
            self.steps_layout.addStretch(1)
            return

        is_dark = self.state.theme == "dark"
        text_color = "#F8FAFC" if is_dark else "#0F172A"
        sub_color = "#7DD3FC" if is_dark else "#1D4ED8"
        eq_bg = "#0D1522" if is_dark else "#F8FAFC"

        steps = list(res.trace)
        if lvl == 1:
            steps = [steps[0], steps[-1]] if len(steps) >= 2 else steps
        elif lvl == 2:
            steps = [s for s in steps if s.level <= 2]

        for idx, step in enumerate(steps, 1):
            card = QFrame()
            card.setObjectName("CardBox")
            card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 9, 10, 9)
            cl.setSpacing(6)

            title = QLabel(f"<span style='color:#93C5FD; font-weight:700;'>{idx}. {step.title}</span>")
            title.setWordWrap(True)
            cl.addWidget(title)

            if step.source_reference:
                ref = QLabel(f"Sumber: {step.source_reference}")
                ref.setObjectName("MutedText")
                ref.setWordWrap(True)
                cl.addWidget(ref)

            if lvl >= 2 and step.equation_mathtext:
                cl.addWidget(self._add_equation_block(step.equation_mathtext, text_color, eq_bg, font_size=11))

            if lvl == 3 and step.substitution_mathtext:
                cl.addWidget(self._add_equation_block(step.substitution_mathtext, sub_color, eq_bg, font_size=10))

            if step.output_value:
                lbl_res = QLabel(f"Hasil:  {step.output_value}" + (f"  ({step.unit})" if step.unit else ""))
                lbl_res.setObjectName("MonoValue")
                lbl_res.setWordWrap(True)
                cl.addWidget(lbl_res)

            if lvl == 3 and step.explanation:
                lbl_exp = QLabel(step.explanation)
                lbl_exp.setObjectName("MutedText")
                lbl_exp.setWordWrap(True)
                cl.addWidget(lbl_exp)

            self.steps_layout.addWidget(card)

        self.steps_layout.addStretch(1)
