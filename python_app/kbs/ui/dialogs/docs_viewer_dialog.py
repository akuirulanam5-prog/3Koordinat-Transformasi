"""Offline Markdown Documentation, What's New & Keyboard Shortcuts Viewer Dialog."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import QDialog, QPushButton, QTextBrowser, QVBoxLayout, QWidget

from kbs.app_meta import PRODUCT_NAME, resolve_docs_dir


class DocsViewerDialog(QDialog):
    """Displays offline Markdown documentation (Changelog, User Manual, Licenses, Shortcuts)."""

    def __init__(
        self,
        title: str,
        markdown_content: str,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{PRODUCT_NAME} — {title}")
        self.setMinimumSize(640, 500)

        root = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setMarkdown(markdown_content)
        root.addWidget(browser, 1)

        btn = QPushButton("Close")
        btn.clicked.connect(self.accept)
        root.addWidget(btn)


def open_local_doc(title: str, rel_filename: str, fallback_md: str, parent: Optional[QWidget] = None) -> None:
    p: Path = resolve_docs_dir() / rel_filename
    if p.exists():
        content = p.read_text(encoding="utf-8", errors="replace")
    else:
        content = fallback_md
    dlg = DocsViewerDialog(title, content, parent)
    dlg.exec()
