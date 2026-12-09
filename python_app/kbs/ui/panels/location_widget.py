"""3-Mode Observer Location Selector Widget:
1. Automatic Location (Windows Location Service -> IP Approximate Fallback with user consent)
2. Manual Location (Decimal Degrees <-> DMS live conversion + Elevation + Timezone)
3. Country Capital Database (Offline 195 sovereign states + territories, instant search & region filter)
"""

from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from kbs.core.angles import DmsAngle, deg_to_dms, dms_to_deg
from kbs.core.astronomical_time import ObserverLocation
from kbs.core.location import (
    CapitalEntry,
    detect_automatic_location,
    entry_to_observer,
    get_regions,
    search_capitals,
)
from kbs.state import AppState


class LocationSelectorWidget(QWidget):
    """Replaces old hardcoded location presets with 3 clean scientific location modes."""

    def __init__(self, state: AppState, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.state = state
        self._updating = False
        self._filtered_entries: List[CapitalEntry] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        # Active Location Summary Strip
        self.lbl_active = QLabel("—")
        self.lbl_active.setObjectName("MonoValue")
        self.lbl_active.setWordWrap(True)
        root.addWidget(self.lbl_active)

        self.lbl_source = QLabel("Sumber: —")
        self.lbl_source.setObjectName("MutedText")
        self.lbl_source.setWordWrap(True)
        root.addWidget(self.lbl_source)

        # 3-Mode Tabs
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_database_tab(), "Ibu Kota Dunia")
        self.tabs.addTab(self._build_manual_tab(), "Manual")
        self.tabs.addTab(self._build_auto_tab(), "Otomatis")
        root.addWidget(self.tabs)

        # Interactive Latitude Experiment Slider
        row_sld = QHBoxLayout()
        row_sld.addWidget(QLabel("Geser φ:"))
        self.sld_lat = QSlider(Qt.Horizontal)
        self.sld_lat.setRange(-90, 90)
        self.sld_lat.setToolTip("Eksperimen interaktif lintang pengamat (-90° hingga +90°)")
        self.sld_lat.valueChanged.connect(self._on_lat_slider)
        row_sld.addWidget(self.sld_lat, 1)
        root.addLayout(row_sld)

        state.calculation_updated.connect(self.sync_from_state)
        self._refresh_db_list()
        self.sync_from_state()

    # --- Tab 1: Country Capital Database ---
    def _build_database_tab(self) -> QWidget:
        w = QWidget()
        vl = QVBoxLayout(w)
        vl.setContentsMargins(4, 6, 4, 4)
        vl.setSpacing(5)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("Cari negara / ibu kota (mis. Indonesia, Tokyo, London)...")
        self.txt_search.textChanged.connect(self._refresh_db_list)
        vl.addWidget(self.txt_search)

        row_f = QHBoxLayout()
        self.cmb_region = QComboBox()
        for r in get_regions():
            self.cmb_region.addItem(r, r)
        self.cmb_region.currentIndexChanged.connect(self._refresh_db_list)

        self.cmb_cat = QComboBox()
        self.cmb_cat.addItem("Negara Berdaulat", "sovereign")
        self.cmb_cat.addItem("Teritori / Wilayah", "territory")
        self.cmb_cat.addItem("Semua (213)", "all")
        self.cmb_cat.currentIndexChanged.connect(self._refresh_db_list)
        row_f.addWidget(self.cmb_region)
        row_f.addWidget(self.cmb_cat)
        vl.addLayout(row_f)

        self.lst_capitals = QListWidget()
        self.lst_capitals.setMaximumHeight(125)
        self.lst_capitals.currentRowChanged.connect(self._on_db_preview)
        self.lst_capitals.itemDoubleClicked.connect(lambda _it: self._apply_db_selected())
        vl.addWidget(self.lst_capitals)

        self.lbl_db_preview = QLabel("Pilih negara/ibu kota untuk melihat koordinat.")
        self.lbl_db_preview.setObjectName("MutedText")
        self.lbl_db_preview.setWordWrap(True)
        vl.addWidget(self.lbl_db_preview)

        self.btn_apply_db = QPushButton("Terapkan Lokasi (Apply Location)")
        self.btn_apply_db.setObjectName("PrimaryBtn")
        self.btn_apply_db.clicked.connect(self._apply_db_selected)
        vl.addWidget(self.btn_apply_db)
        return w

    # --- Tab 2: Manual Location (Decimal & DMS) ---
    def _build_manual_tab(self) -> QWidget:
        w = QWidget()
        fl = QFormLayout(w)
        fl.setContentsMargins(4, 6, 4, 4)
        fl.setSpacing(5)

        self.txt_name = QLineEdit()
        self.txt_name.setPlaceholderText("Nama lokasi, Negara")
        fl.addRow("Nama:", self.txt_name)

        self.cmb_fmt = QComboBox()
        self.cmb_fmt.addItem("Derajat Desimal (°)", "dec")
        self.cmb_fmt.addItem("DMS (° ′ ″)", "dms")
        self.cmb_fmt.currentIndexChanged.connect(self._toggle_manual_fmt)
        fl.addRow("Format:", self.cmb_fmt)

        # Decimal inputs
        self.spn_lat = QDoubleSpinBox()
        self.spn_lat.setRange(-90.0, 90.0)
        self.spn_lat.setDecimals(6)
        self.spn_lat.setSuffix("°")
        self.spn_lon = QDoubleSpinBox()
        self.spn_lon.setRange(-180.0, 180.0)
        self.spn_lon.setDecimals(6)
        self.spn_lon.setSuffix("°")
        fl.addRow("Lintang φ:", self.spn_lat)
        fl.addRow("Bujur λ (+T):", self.spn_lon)

        # DMS inputs
        self.dms_lat_box = QWidget()
        hl_la = QHBoxLayout(self.dms_lat_box)
        hl_la.setContentsMargins(0, 0, 0, 0)
        hl_la.setSpacing(3)
        self.cmb_ns = QComboBox(); self.cmb_ns.addItems(["U (+)", "S (−)"])
        self.spn_la_d = QSpinBox(); self.spn_la_d.setRange(0, 90)
        self.spn_la_m = QSpinBox(); self.spn_la_m.setRange(0, 59)
        self.spn_la_s = QDoubleSpinBox(); self.spn_la_s.setRange(0.0, 59.99); self.spn_la_s.setDecimals(1)
        for x in (self.cmb_ns, self.spn_la_d, self.spn_la_m, self.spn_la_s):
            hl_la.addWidget(x)
        fl.addRow("φ (DMS):", self.dms_lat_box)

        self.dms_lon_box = QWidget()
        hl_lo = QHBoxLayout(self.dms_lon_box)
        hl_lo.setContentsMargins(0, 0, 0, 0)
        hl_lo.setSpacing(3)
        self.cmb_ew = QComboBox(); self.cmb_ew.addItems(["T (+)", "B (−)"])
        self.spn_lo_d = QSpinBox(); self.spn_lo_d.setRange(0, 180)
        self.spn_lo_m = QSpinBox(); self.spn_lo_m.setRange(0, 59)
        self.spn_lo_s = QDoubleSpinBox(); self.spn_lo_s.setRange(0.0, 59.99); self.spn_lo_s.setDecimals(1)
        for x in (self.cmb_ew, self.spn_lo_d, self.spn_lo_m, self.spn_lo_s):
            hl_lo.addWidget(x)
        fl.addRow("λ (DMS):", self.dms_lon_box)

        self.dms_lat_box.setVisible(False)
        self.dms_lon_box.setVisible(False)

        self.spn_elev = QDoubleSpinBox()
        self.spn_elev.setRange(-500.0, 9000.0)
        self.spn_elev.setSuffix(" m")
        fl.addRow("Elevasi:", self.spn_elev)

        self.spn_tz = QDoubleSpinBox()
        self.spn_tz.setRange(-12.0, 14.0)
        self.spn_tz.setSingleStep(0.5)
        self.spn_tz.setPrefix("UTC ")
        fl.addRow("Zona Waktu:", self.spn_tz)

        btn_apply_man = QPushButton("Terapkan Lokasi Manual")
        btn_apply_man.setObjectName("PrimaryBtn")
        btn_apply_man.clicked.connect(self._apply_manual)
        fl.addRow(btn_apply_man)
        return w

    # --- Tab 3: Automatic Location ---
    def _build_auto_tab(self) -> QWidget:
        w = QWidget()
        vl = QVBoxLayout(w)
        vl.setContentsMargins(4, 6, 4, 4)
        vl.setSpacing(6)

        info = QLabel(
            "Mendeteksi lokasi pengamat melalui Windows Location Service (jika diizinkan) "
            "atau perkiraan berbasis IP sebagai cadangan. Tidak mengumpulkan lokasi secara diam-diam."
        )
        info.setObjectName("MutedText")
        info.setWordWrap(True)
        vl.addWidget(info)

        self.btn_detect = QPushButton("Detect My Location")
        self.btn_detect.setObjectName("PrimaryBtn")
        self.btn_detect.clicked.connect(self._on_detect_location)
        vl.addWidget(self.btn_detect)

        self.lbl_auto_status = QLabel("Status: Belum dijalankan.")
        self.lbl_auto_status.setObjectName("MutedText")
        self.lbl_auto_status.setWordWrap(True)
        vl.addWidget(self.lbl_auto_status)
        vl.addStretch(1)
        return w

    def _refresh_db_list(self) -> None:
        q = self.txt_search.text()
        reg = str(self.cmb_region.currentData() or "All")
        cat = str(self.cmb_cat.currentData() or "sovereign")
        self._filtered_entries = search_capitals(q, reg, cat)
        self.lst_capitals.clear()
        for e in self._filtered_entries[:120]:
            self.lst_capitals.addItem(QListWidgetItem(f"{e.country} — {e.capital} ({e.iso2})"))
        if self._filtered_entries:
            self.lst_capitals.setCurrentRow(0)

    def _on_db_preview(self, row: int) -> None:
        if 0 <= row < len(self._filtered_entries):
            e = self._filtered_entries[row]
            note = f" • {e.notes}" if e.notes else ""
            self.lbl_db_preview.setText(
                f"{e.capital}, {e.country} | φ={e.latitude:+.4f}°, λ={e.longitude:+.4f}°, "
                f"elev={e.elevation_m:.0f}m | TZ: {e.iana_timezone}{note}"
            )

    def _apply_db_selected(self) -> None:
        row = self.lst_capitals.currentRow()
        if 0 <= row < len(self._filtered_entries):
            e = self._filtered_entries[row]
            obs = entry_to_observer(e)
            self.state.set_observer_with_meta(
                obs,
                source="Country Capital Database",
                iana_tz=e.iana_timezone,
                accuracy_note=f"Ibu kota ({e.source})",
            )

    def _toggle_manual_fmt(self) -> None:
        is_dms = self.cmb_fmt.currentData() == "dms"
        self.spn_lat.setVisible(not is_dms)
        self.spn_lon.setVisible(not is_dms)
        self.dms_lat_box.setVisible(is_dms)
        self.dms_lon_box.setVisible(is_dms)
        if is_dms:
            self._fill_dms_from_decimal(self.spn_lat.value(), self.spn_lon.value())

    def _fill_dms_from_decimal(self, lat: float, lon: float) -> None:
        dla = deg_to_dms(lat, 1)
        self.cmb_ns.setCurrentIndex(0 if dla.sign >= 0 else 1)
        self.spn_la_d.setValue(dla.degrees)
        self.spn_la_m.setValue(dla.minutes)
        self.spn_la_s.setValue(dla.seconds)

        dlo = deg_to_dms(lon, 1)
        self.cmb_ew.setCurrentIndex(0 if dlo.sign >= 0 else 1)
        self.spn_lo_d.setValue(dlo.degrees)
        self.spn_lo_m.setValue(dlo.minutes)
        self.spn_lo_s.setValue(dlo.seconds)

    def _apply_manual(self) -> None:
        if self.cmb_fmt.currentData() == "dms":
            lat = dms_to_deg(DmsAngle(1 if self.cmb_ns.currentIndex() == 0 else -1, self.spn_la_d.value(), self.spn_la_m.value(), self.spn_la_s.value()))
            lon = dms_to_deg(DmsAngle(1 if self.cmb_ew.currentIndex() == 0 else -1, self.spn_lo_d.value(), self.spn_lo_m.value(), self.spn_lo_s.value()))
            lat = max(-90.0, min(90.0, lat))
            lon = max(-180.0, min(180.0, lon))
        else:
            lat = self.spn_lat.value()
            lon = self.spn_lon.value()
        name = self.txt_name.text().strip() or f"Manual ({lat:+.3f}°, {lon:+.3f}°)"
        obs = ObserverLocation(name, lat, lon, self.spn_elev.value(), self.spn_tz.value())
        self.state.set_observer_with_meta(obs, source="Manual Entry", iana_tz="", accuracy_note="Koordinat manual pengguna")

    def _on_detect_location(self) -> None:
        ans = QMessageBox.question(
            self,
            "Izin Deteksi Lokasi",
            "Izinkan Koordinat Bola Langit mendeteksi lokasi Anda via Windows Location Service "
            "(atau perkiraan IP jika layanan OS tidak aktif)?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            self.lbl_auto_status.setText("Dibatalkan oleh pengguna.")
            return
        self.lbl_auto_status.setText("Mendeteksi lokasi...")
        res = detect_automatic_location(allow_network_fallback=True)
        self.lbl_auto_status.setText(f"{res.source}: {res.message} ({res.accuracy_note})")
        if res.success and res.observer is not None:
            self.state.set_observer_with_meta(res.observer, res.source, res.iana_timezone, res.accuracy_note)

    def _on_lat_slider(self, val: int) -> None:
        if self._updating:
            return
        o = self.state.observer
        self.state.set_observer_with_meta(
            ObserverLocation(o.name, float(val), o.longitude_deg, o.elevation_m, o.timezone_offset_hours),
            source="Manual Entry (Slider φ)",
            iana_tz=self.state.location_iana_tz,
        )

    def sync_from_state(self) -> None:
        self._updating = True
        try:
            o = self.state.observer
            self.lbl_active.setText(
                f"{o.name}\nφ = {o.latitude_deg:+.4f}° | λ = {o.longitude_deg:+.4f}° | {o.elevation_m:.0f}m | UTC{o.timezone_offset_hours:+g}"
            )
            src_note = f"Sumber: {self.state.location_source}"
            if self.state.location_iana_tz:
                src_note += f" ({self.state.location_iana_tz})"
            self.lbl_source.setText(src_note)

            self.txt_name.setText(o.name)
            self.spn_lat.setValue(o.latitude_deg)
            self.spn_lon.setValue(o.longitude_deg)
            self.spn_elev.setValue(o.elevation_m)
            self.spn_tz.setValue(o.timezone_offset_hours)
            self.sld_lat.setValue(int(round(o.latitude_deg)))
            self._fill_dms_from_decimal(o.latitude_deg, o.longitude_deg)
        finally:
            self._updating = False
