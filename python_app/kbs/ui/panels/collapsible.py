"""Reusable Collapsible Accordion Section Widget for Clean Scientific Sidebars."""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QFrame, QPushButton, QVBoxLayout, QWidget


class CollapsibleSection(QFrame):
    """Expandable / collapsible card with crisp arrow header."""

    def __init__(
        self,
        title: str,
        expanded: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._title = title
        self.setObjectName("CardBox")

        root = QVBoxLayout(self)
        root.setContentsMargins(6, 5, 6, 6)
        root.setSpacing(6)

        self.btn_header = QPushButton()
        self.btn_header.setCheckable(True)
        self.btn_header.setChecked(expanded)
        self.btn_header.setStyleSheet(
            "QPushButton { text-align: left; font-weight: 600; color: #93C5FD; "
            "background-color: #162236; border: 1px solid #24344D; border-radius: 4px; padding: 5px 8px; }"
            "QPushButton:hover { border-color: #4A9EFF; }"
        )
        self.btn_header.toggled.connect(self._on_toggled)
        root.addWidget(self.btn_header)

        self.body = QWidget(self)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(2, 2, 2, 2)
        self.body_layout.setSpacing(5)
        root.addWidget(self.body)

        self._on_toggled(expanded)

    def _on_toggled(self, checked: bool) -> None:
        arrow = "▾" if checked else "▸"
        self.btn_header.setText(f"{arrow}  {self._title}")
        self.body.setVisible(checked)

    def set_expanded(self, expanded: bool) -> None:
        self.btn_header.setChecked(expanded)
