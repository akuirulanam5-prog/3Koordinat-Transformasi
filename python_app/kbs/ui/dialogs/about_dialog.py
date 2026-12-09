"""Professional Native PySide6 About QELHORA Dialog (Section H)."""

from __future__ import annotations

import platform
from typing import Callable, Optional

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from kbs.app_meta import (
    BRAND_EXPLANATION,
    BUILD_DATE,
    BUILD_NUMBER,
    DESCRIPTION,
    GITHUB_REPO_URL,
    PRODUCT_NAME,
    PUBLISHER,
    RELEASE_CHANNEL,
    TAGLINE,
    VERSION,
    resolve_asset_path,
)
from kbs.services.diagnostics import collect_diagnostics


class AboutQelhoraDialog(QDialog):
    """Displays official QELHORA logo, tagline, scientific stack versions, and support actions."""

    def __init__(
        self,
        on_check_updates: Optional[Callable[[], None]] = None,
        on_open_manual: Optional[Callable[[], None]] = None,
        on_open_licenses: Optional[Callable[[], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About {PRODUCT_NAME}")
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(18, 16, 18, 14)

        # Header with official logo
        hdr = QHBoxLayout()
        hdr.setSpacing(16)
        lbl_logo = QLabel()
        logo_path = resolve_asset_path("icons", "qelhora_icon_256.png") or resolve_asset_path("icons", "qelhora_logo.png")
        if logo_path is not None and logo_path.exists():
            pm = QPixmap(str(logo_path)).scaled(96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            lbl_logo.setPixmap(pm)
        lbl_logo.setFixedSize(100, 100)
        lbl_logo.setAlignment(Qt.AlignCenter)
        hdr.addWidget(lbl_logo)

        title_col = QVBoxLayout()
        title_col.setSpacing(3)
        lbl_name = QLabel(f"<span style='font-size:18pt; font-weight:700; letter-spacing:1px;'>{PRODUCT_NAME}</span>")
        lbl_tag = QLabel(f"<b>{TAGLINE}</b>")
        lbl_tag.setStyleSheet("color: #38BDF8; font-size: 9.5pt;")
        lbl_desc = QLabel(DESCRIPTION)
        lbl_desc.setObjectName("MutedText")
        lbl_brand = QLabel(BRAND_EXPLANATION)
        lbl_brand.setWordWrap(True)
        lbl_brand.setObjectName("MutedText")
        for w in (lbl_name, lbl_tag, lbl_desc, lbl_brand):
            title_col.addWidget(w)
        hdr.addLayout(title_col, 1)
        root.addLayout(hdr)

        # Metadata Box
        card = QFrame()
        card.setObjectName("CardBox")
        fl = QFormLayout(card)
        fl.setSpacing(4)
        diag = collect_diagnostics(include_logs=False)
        rt = diag["runtime"]
        ad = diag["astronomicalData"]

        rows = (
            ("Product Version:", f"{VERSION} (Build {BUILD_NUMBER}, {BUILD_DATE})"),
            ("Release Channel:", RELEASE_CHANNEL),
            ("Platform:", f"{platform.system()} {platform.release()} ({rt['architecture']})"),
            ("Python / Qt:", f"Python {rt['python']}  •  PySide6 {rt['PySide6']}"),
            ("3D Engine:", f"PyVista {rt['PyVista']}  •  VTK {rt['VTK']}  •  PyQtGraph {rt['PyQtGraph']}"),
            ("Scientific Stack:", f"NumPy {rt['NumPy']}  •  SciPy {rt['SciPy']}  •  Skyfield {rt['Skyfield']}  •  Astropy {rt['Astropy']}"),
            ("Ephemeris Source:", f"Skyfield + JPL SPK ({ad['ephemerisKernel']}, offline)"),
            ("Repository:", f"<a style='color:#60A5FA;' href='{GITHUB_REPO_URL}'>{GITHUB_REPO_URL}</a>"),
            ("Copyright:", f"© 2026 {PUBLISHER}. Open-source scientific components credited in Third-Party Licenses."),
        )
        for k, v in rows:
            lk = QLabel(k); lk.setObjectName("MutedText")
            lv = QLabel(v); lv.setWordWrap(True); lv.setOpenExternalLinks(True)
            fl.addRow(lk, lv)
        root.addWidget(card)

        # Action Buttons
        btn_row = QHBoxLayout()
        btn_gh = QPushButton("Visit GitHub")
        btn_gh.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(GITHUB_REPO_URL)))
        btn_row.addWidget(btn_gh)

        if on_open_licenses:
            btn_lic = QPushButton("View Licenses")
            btn_lic.clicked.connect(on_open_licenses)
            btn_row.addWidget(btn_lic)

        if on_open_manual:
            btn_man = QPushButton("User Manual")
            btn_man.clicked.connect(on_open_manual)
            btn_row.addWidget(btn_man)

        if on_check_updates:
            btn_upd = QPushButton("Check for Updates")
            btn_upd.setObjectName("PrimaryBtn")
            btn_upd.clicked.connect(on_check_updates)
            btn_row.addWidget(btn_upd)

        btn_row.addStretch(1)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)
        root.addLayout(btn_row)
