"""Formula Inspector Panel — 3-Level Offline Matplotlib MathText Explanation."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from kbs.features.formula_inspector import render_mathtext_pixmap
from kbs.state import AppState


class FormulaPanel(QWidget):
    """Renders structured calculation traces at Level 1 (Final), Level 2 (Main Formula), or Level 3 (Detailed)."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Level Selector Bar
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

        # Copy bar
        bar2 = QHBoxLayout()
        self.btn_copy_tex = QPushButton("Salin Rumus (LaTeX)")
        self.btn_copy_tex.clicked.connect(self._copy_latex)
        self.btn_copy_txt = QPushButton("Salin Ringkasan")
        self.btn_copy_txt.clicked.connect(self._copy_summary)
        bar2.addWidget(self.btn_copy_tex)
        bar2.addWidget(self.btn_copy_txt)
        bar2.addStretch(1)
        root.addLayout(bar2)

        # Scrollable step container
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.content = QWidget()
        self.steps_layout = QVBoxLayout(self.content)
        self.steps_layout.setContentsMargins(0, 0, 0, 8)
        self.steps_layout.setSpacing(8)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)

        state.calculation_updated.connect(self.refresh)
        state.formula_level_updated.connect(self.refresh)
        state.theme_updated.connect(lambda _t: self.refresh())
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

    def refresh(self) -> None:
        lvl = self.state.formula_level
        self.btn_l1.setChecked(lvl == 1)
        self.btn_l2.setChecked(lvl == 2)
        self.btn_l3.setChecked(lvl == 3)

        # Clear previous step widgets
        while self.steps_layout.count():
            item = self.steps_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        res = self.state.result
        if not res.valid:
            lbl = QLabel("Input tidak valid — perbaiki parameter di panel kiri.")
            self.steps_layout.addWidget(lbl)
            self.steps_layout.addStretch(1)
            return

        is_dark = self.state.theme == "dark"
        text_color = "#F1F5F9" if is_dark else "#0F172A"
        bg_color = "#141E30" if is_dark else "#FFFFFF"

        steps = list(res.trace)
        if lvl == 1:
            steps = [steps[0], steps[-1]] if len(steps) >= 2 else steps
        elif lvl == 2:
            steps = [s for s in steps if s.level <= 2]

        for idx, step in enumerate(steps, 1):
            card = QFrame()
            card.setObjectName("CardBox")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(8, 7, 8, 7)
            cl.setSpacing(4)

            title = QLabel(f"<b>{idx}. {step.title}</b>")
            title.setWordWrap(True)
            cl.addWidget(title)

            if step.source_reference:
                ref = QLabel(f"Referensi: {step.source_reference}")
                ref.setObjectName("MutedText")
                ref.setWordWrap(True)
                cl.addWidget(ref)

            if lvl >= 2 and step.equation_mathtext:
                pm = render_mathtext_pixmap(
                    step.equation_mathtext,
                    font_size=10,
                    dpi=135,
                    text_color=text_color,
                    bg_color=bg_color,
                )
                if not pm.isNull():
                    if pm.width() > 315:
                        pm = pm.scaledToWidth(315, Qt.SmoothTransformation)
                    lbl_eq = QLabel()
                    lbl_eq.setPixmap(pm)
                    lbl_eq.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    cl.addWidget(lbl_eq)

            if lvl == 3 and step.substitution_mathtext:
                pm_sub = render_mathtext_pixmap(
                    step.substitution_mathtext,
                    font_size=9,
                    dpi=130,
                    text_color="#93C5FD" if is_dark else "#1D4ED8",
                    bg_color=bg_color,
                )
                if not pm_sub.isNull():
                    if pm_sub.width() > 315:
                        pm_sub = pm_sub.scaledToWidth(315, Qt.SmoothTransformation)
                    lbl_sub = QLabel()
                    lbl_sub.setPixmap(pm_sub)
                    lbl_sub.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    cl.addWidget(lbl_sub)

            if step.output_value:
                lbl_res = QLabel(f"{step.output_value}  ({step.unit})" if step.unit else step.output_value)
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
