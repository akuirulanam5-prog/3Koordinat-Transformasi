"""Hierarchical 3D Layer Manager Panel — Global & Per-Viewport Control."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from kbs.state import AppState, DEFAULT_LAYERS

LAYER_GROUPS: Tuple[Tuple[str, Tuple[Tuple[str, str], ...]], ...] = (
    (
        "Sistem Koordinat Horizon",
        (
            ("horizonPlane", "Bidang Horizon"),
            ("horizonCircle", "Lingkaran Horizon"),
            ("zenithNadir", "Zenit & Nadir"),
            ("cardinalPoints", "Arah Mata Angin (U/T/S/B)"),
            ("observerMeridian", "Meridian Pengamat"),
            ("verticalCircles", "Lingkaran Vertikal Objek"),
            ("altitudeCircles", "Lingkaran Ketinggian (Almukantar)"),
            ("azimuthLines", "Garis Azimuth"),
            ("localCelestialPoles", "Kutub Langit Lokal (KLU/KLS)"),
        ),
    ),
    (
        "Sistem Koordinat Ekuatorial",
        (
            ("equatorPlane", "Bidang Ekuator Langit"),
            ("equatorCircle", "Lingkaran Ekuator Langit"),
            ("celestialPoles", "Kutub Langit Utara & Selatan"),
            ("declinationCircles", "Lingkaran Deklinasi"),
            ("raLines", "Garis Asensio Rekta (RA)"),
            ("hourCircles", "Lingkaran Jam Objek"),
            ("vernalEquinox", "Titik Vernal Equinox (Υ)"),
            ("equatorialAxes", "Sumbu Ekuatorial"),
        ),
    ),
    (
        "Sistem Koordinat Ekliptika",
        (
            ("eclipticPlane", "Bidang Ekliptika"),
            ("eclipticCircle", "Lingkaran Ekliptika"),
            ("eclipticPoles", "Kutub Ekliptika (KEU/KES)"),
            ("eclLongitudeCircles", "Lingkaran Bujur Ekliptika (λ)"),
            ("eclLatitudeCircles", "Lingkaran Lintang Ekliptika (β)"),
            ("eclipticAxes", "Sumbu Ekliptika"),
            ("obliquityArc", "Busur Kemiringan Ekliptika (ε)"),
        ),
    ),
    (
        "Geometri & Analisis Lanjutan",
        (
            ("astronomicalTriangle", "Segitiga Astronomis (Z–P–X)"),
            ("transformationVector", "Vektor Objek Target (X)"),
            ("angularArcs", "Busur Sudut (h, A, δ, β)"),
            ("angleLabels", "Label Teks & Sudut 3D"),
            ("auxiliaryLines", "Garis Bantu Proyeksi"),
            ("unitVectors", "Vektor Basis Satuan (x, y, z)"),
            ("greatCircles", "Lingkaran Besar Tambahan"),
            ("smallCircles", "Lingkaran Kecil Diurnal"),
            ("normalVectors", "Vektor Normal Bidang"),
        ),
    ),
)


class LayerPanel(QWidget):
    """Hierarchical QTreeWidget Layer Manager wired directly to VTK scene visibility."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating = False
        self._items_by_key: Dict[str, QTreeWidgetItem] = {}
        self._group_items: List[Tuple[QTreeWidgetItem, List[str]]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Scope selector (Global vs per-viewport)
        row_scope = QHBoxLayout()
        row_scope.addWidget(QLabel("Cakupan:"))
        self.cmb_scope = QComboBox()
        self.cmb_scope.addItem("Global (Semua Viewport)", "global")
        self.cmb_scope.addItem("Khusus Bola Horizon", "horizon")
        self.cmb_scope.addItem("Khusus Bola Ekuatorial", "equatorial")
        self.cmb_scope.addItem("Khusus Bola Ekliptika", "ecliptic")
        self.cmb_scope.addItem("Khusus Bola Gabungan", "combined")
        self.cmb_scope.currentIndexChanged.connect(self._on_scope_changed)
        row_scope.addWidget(self.cmb_scope, 1)
        root.addLayout(row_scope)

        # Quick action buttons
        row_act = QHBoxLayout()
        btn_all = QPushButton("Pilih Semua")
        btn_all.clicked.connect(lambda: self.state.set_many_layers(list(DEFAULT_LAYERS.keys()), True))
        btn_none = QPushButton("Kosongkan")
        btn_none.clicked.connect(lambda: self.state.set_many_layers(list(DEFAULT_LAYERS.keys()), False))
        btn_def = QPushButton("Default")
        btn_def.clicked.connect(self.state.restore_default_layers)
        row_act.addWidget(btn_all)
        row_act.addWidget(btn_none)
        row_act.addWidget(btn_def)
        root.addLayout(row_act)

        # Hierarchical Tree
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(16)
        for group_title, entries in LAYER_GROUPS:
            parent_item = QTreeWidgetItem([group_title])
            parent_item.setFlags(parent_item.flags() | Qt.ItemIsUserCheckable)
            keys: List[str] = []
            for key, label in entries:
                child = QTreeWidgetItem([label])
                child.setFlags(child.flags() | Qt.ItemIsUserCheckable)
                child.setData(0, Qt.UserRole, key)
                parent_item.addChild(child)
                self._items_by_key[key] = child
                keys.append(key)
            self.tree.addTopLevelItem(parent_item)
            parent_item.setExpanded(True)
            self._group_items.append((parent_item, keys))

        self.tree.itemChanged.connect(self._on_item_changed)
        root.addWidget(self.tree, 1)

        state.layers_updated.connect(self.sync_from_state)
        self.sync_from_state()

    def _on_scope_changed(self) -> None:
        self.state.layer_scope = str(self.cmb_scope.currentData() or "global")
        self.sync_from_state()

    def _on_item_changed(self, item: QTreeWidgetItem, _col: int) -> None:
        if self._updating:
            return
        key = item.data(0, Qt.UserRole)
        checked = item.checkState(0) == Qt.Checked
        if key:
            self.state.set_layer_value(str(key), checked)
        else:
            # Category toggle
            for grp_item, keys in self._group_items:
                if grp_item is item:
                    self.state.set_many_layers(keys, checked)
                    break

    def sync_from_state(self) -> None:
        self._updating = True
        try:
            if self.state.layer_scope == "global":
                effective = self.state.layers
            else:
                effective = self.state.effective_layers(self.state.layer_scope)  # type: ignore[arg-type]

            for key, item in self._items_by_key.items():
                val = bool(effective.get(key, False))
                item.setCheckState(0, Qt.Checked if val else Qt.Unchecked)

            for grp_item, keys in self._group_items:
                vals = [bool(effective.get(k, False)) for k in keys]
                if all(vals):
                    grp_item.setCheckState(0, Qt.Checked)
                elif any(vals):
                    grp_item.setCheckState(0, Qt.PartiallyChecked)
                else:
                    grp_item.setCheckState(0, Qt.Unchecked)
        finally:
            self._updating = False
