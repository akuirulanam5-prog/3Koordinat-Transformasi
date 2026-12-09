"""High-Fidelity 4K UHD Export Center & Project Persistence Dialog (Priority 2 F1–F8)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

from PIL import Image
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from kbs.features.export import (
    build_scientific_footer,
    compose_four_view_png,
    compose_single_4k_png,
    export_csv,
    export_json,
    export_markdown,
    export_pdf_report,
)
from kbs.state import AppState, ViewportId
from kbs.visualization.four_view_widget import FourViewWidget

PROJ_NAMES = {
    "fourview": ("FourView", "Four-View 2×2 Celestial Spheres"),
    "horizon": ("Horizon", "Horizon Sphere (SKH)"),
    "equatorial": ("Equatorial", "Equatorial Sphere (SKE)"),
    "ecliptic": ("Ecliptic", "Ecliptic Sphere (SKEk)"),
    "combined": ("Combined", "Combined Celestial Sphere (Horizon + Equatorial + Ecliptic)"),
}


class ExportDialog(QDialog):
    """Unified High-Fidelity 4K UHD Export Center (3840x2160 native offscreen VTK)."""

    def __init__(
        self,
        state: AppState,
        four_view: FourViewWidget,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.state = state
        self.four_view = four_view
        self.setWindowTitle("High-Fidelity Export Center (4K UHD) — Koordinat Bola Langit")
        self.setMinimumWidth(520)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        # 1. High-Fidelity 4K UHD PNG & 3D Mesh
        grp_img = QGroupBox("Ekspor Visualisasi 3D — 4K UHD (3840 × 2160, 16:9 Native VTK Offscreen)")
        fi = QFormLayout(grp_img)

        self.cmb_vp = QComboBox()
        self.cmb_vp.addItem("Four View 2×2 (Semua Bola — 3840 × 2160)", "fourview")
        self.cmb_vp.addItem("Horizon Sphere (SKH — 3840 × 2160)", "horizon")
        self.cmb_vp.addItem("Equatorial Sphere (SKE — 3840 × 2160)", "equatorial")
        self.cmb_vp.addItem("Ecliptic Sphere (SKEk — 3840 × 2160)", "ecliptic")
        self.cmb_vp.addItem("Combined Celestial Sphere (3840 × 2160)", "combined")
        fi.addRow("Jenis Proyeksi:", self.cmb_vp)

        self.chk_footer = QCheckBox("Sertakan footer metadata ilmiah")
        self.chk_footer.setChecked(True)
        fi.addRow(self.chk_footer)

        self.chk_trans = QCheckBox("Latar belakang transparan (Alpha PNG)")
        fi.addRow(self.chk_trans)

        row_im = QHBoxLayout()
        btn_png = QPushButton("Render & Simpan PNG 4K (3840×2160)")
        btn_png.setObjectName("PrimaryBtn")
        btn_png.clicked.connect(self._export_png_4k)
        btn_mesh = QPushButton("Ekspor 3D Mesh (.vtp / .obj)")
        btn_mesh.clicked.connect(self._export_mesh)
        row_im.addWidget(btn_png)
        row_im.addWidget(btn_mesh)
        fi.addRow(row_im)
        root.addWidget(grp_img)

        # 2. PDF Scientific Report
        grp_pdf = QGroupBox("Laporan Ilmiah PDF (ReportLab)")
        fp = QFormLayout(grp_pdf)
        self.cmb_pdf_lvl = QComboBox()
        self.cmb_pdf_lvl.addItem("Level 1 — Ringkas (Hasil Akhir)", 1)
        self.cmb_pdf_lvl.addItem("Level 2 — Standar (Rumus Utama & Matriks)", 2)
        self.cmb_pdf_lvl.addItem("Level 3 — Lengkap (Jejak Perhitungan & Validasi)", 3)
        self.cmb_pdf_lvl.setCurrentIndex(2)
        fp.addRow("Kedalaman Laporan:", self.cmb_pdf_lvl)

        self.chk_pdf_img = QCheckBox("Sertakan render 4-View 3D beresolusi tinggi")
        self.chk_pdf_img.setChecked(True)
        fp.addRow(self.chk_pdf_img)

        btn_pdf = QPushButton("Ekspor Laporan PDF (.pdf)")
        btn_pdf.clicked.connect(self._export_pdf)
        fp.addRow(btn_pdf)
        root.addWidget(grp_pdf)

        # 3. Structured Scientific Data & Project
        grp_data = QGroupBox("Data Ilmiah & Sesi Proyek (.kbsproj)")
        vd = QVBoxLayout(grp_data)
        row_d1 = QHBoxLayout()
        b_csv = QPushButton("CSV"); b_csv.clicked.connect(self._export_csv)
        b_json = QPushButton("JSON"); b_json.clicked.connect(self._export_json)
        b_md = QPushButton("Markdown / TXT"); b_md.clicked.connect(self._export_md)
        for b in (b_csv, b_json, b_md):
            row_d1.addWidget(b)
        vd.addLayout(row_d1)

        row_d2 = QHBoxLayout()
        b_save_proj = QPushButton("Simpan Proyek (.kbsproj)"); b_save_proj.clicked.connect(self._save_project)
        b_open_proj = QPushButton("Buka Proyek (.kbsproj)"); b_open_proj.clicked.connect(self._open_project)
        row_d2.addWidget(b_save_proj); row_d2.addWidget(b_open_proj)
        vd.addLayout(row_d2)
        root.addWidget(grp_data)

        self.lbl_status = QLabel("Siap mengekspor di resolusi native 4K UHD (3840 × 2160 px).")
        self.lbl_status.setObjectName("MutedText")
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)

        btn_close = QPushButton("Tutup")
        btn_close.clicked.connect(self.accept)
        root.addWidget(btn_close)

    def _export_png_4k(self) -> None:
        vp = str(self.cmb_vp.currentData() or "fourview")
        tag, proj_label = PROJ_NAMES[vp]
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"KBS_{tag}_{ts}.png"
        path, _ = QFileDialog.getSaveFileName(self, "Simpan PNG 4K UHD", default_name, "PNG Images (*.png)")
        if not path:
            return
        try:
            self.lbl_status.setText("Merender offscreen VTK 4K UHD (3840 × 2160)...")
            self.repaint()
            inc_foot = self.chk_footer.isChecked()
            trans = self.chk_trans.isChecked()
            footer = build_scientific_footer(self.state, proj_label, (3840, 2160)) if inc_foot else ""
            footer_h = 72 if inc_foot else 0
            if vp == "fourview":
                tile_h = (2160 - footer_h) // 2
                tiles = self.four_view.capture_highres_fourview_tiles(tile_size=(1920, tile_h), transparent=trans)
                compose_four_view_png(
                    tiles,
                    path,
                    target_size=(3840, 2160),
                    footer_text=footer,
                    is_dark=self.state.theme == "dark",
                    transparent=trans,
                    include_footer=inc_foot,
                )
            else:
                arr = self.four_view.capture_highres_viewport(
                    vp,  # type: ignore[arg-type]
                    window_size=(3840, 2160 - footer_h),
                    transparent=trans,
                )
                compose_single_4k_png(
                    arr,
                    path,
                    title=proj_label,
                    footer_text=footer,
                    target_size=(3840, 2160),
                    is_dark=self.state.theme == "dark",
                    transparent=trans,
                    include_footer=inc_foot,
                )
            # Verify saved file opens cleanly with exact 3840x2160 dimensions (F7/F8)
            with Image.open(path) as check:
                w, h = check.size
            size_kb = Path(path).stat().st_size / 1024.0
            msg = f"Berhasil: {Path(path).name} ({w}×{h} px, {size_kb:.1f} KB)"
            self.lbl_status.setText(msg)
            self.state.status_updated.emit(msg)
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Ekspor PNG 4K", str(exc))

    def _export_pdf(self) -> None:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path, _ = QFileDialog.getSaveFileName(self, "Simpan Laporan PDF", f"KBS_Report_{ts}.pdf", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            tmp_png: Optional[str] = None
            if self.chk_pdf_img.isChecked():
                tmp_png = str(Path(path).with_suffix(".tmp_fourview.png"))
                tiles = self.four_view.capture_highres_fourview_tiles(tile_size=(960, 520), transparent=False)
                compose_four_view_png(tiles, tmp_png, target_size=(1920, 1080), is_dark=self.state.theme == "dark", include_footer=False)
            export_pdf_report(
                self.state,
                path,
                level=int(self.cmb_pdf_lvl.currentData() or 3),
                four_view_png=tmp_png,
            )
            if tmp_png and Path(tmp_png).exists():
                Path(tmp_png).unlink(missing_ok=True)
            self.lbl_status.setText(f"PDF tersimpan: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Ekspor PDF", str(exc))

    def _export_mesh(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Ekspor 3D Mesh", "KBS_CelestialSphere.vtp", "VTK PolyData (*.vtp);;Wavefront OBJ (*.obj);;VTK Legacy (*.vtk)")
        if path:
            vp_raw = str(self.cmb_vp.currentData())
            vp: ViewportId = "combined" if vp_raw == "fourview" else vp_raw  # type: ignore[assignment]
            self.four_view.export_viewport_mesh(vp, path)
            self.lbl_status.setText(f"Mesh 3D tersimpan: {path}")

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Simpan CSV", "KBS_Coordinates.csv", "CSV (*.csv)")
        if path:
            export_csv(self.state, path)
            self.lbl_status.setText(f"CSV tersimpan: {path}")

    def _export_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Simpan JSON", "KBS_Coordinates.json", "JSON (*.json)")
        if path:
            export_json(self.state, path)
            self.lbl_status.setText(f"JSON tersimpan: {path}")

    def _export_md(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Simpan Markdown / TXT", "KBS_Report.md", "Markdown (*.md);;Text (*.txt)")
        if path:
            export_markdown(self.state, path)
            self.lbl_status.setText(f"Markdown tersimpan: {path}")

    def _save_project(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Simpan Sesi Proyek", "KBS_Session.kbsproj", "KBS Project (*.kbsproj)")
        if path:
            self.state.save_project_file(path)
            self.lbl_status.setText(f"Proyek disimpan: {path}")

    def _open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Buka Sesi Proyek", "", "KBS Project (*.kbsproj)")
        if path:
            try:
                self.state.load_project_file(path)
                self.lbl_status.setText(f"Proyek dibuka: {path}")
            except Exception as exc:
                QMessageBox.critical(self, "Gagal Membuka Proyek", str(exc))
