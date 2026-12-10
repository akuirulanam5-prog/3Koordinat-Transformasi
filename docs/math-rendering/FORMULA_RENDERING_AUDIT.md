# QELHORA — Formula Rendering Audit

## 1. Ringkasan Audit
Audit menyeluruh dilakukan terhadap seluruh jalur tampilan rumus pada QELHORA (`formula_panel.py`, `measurement_panel.py`, `transformations.py`, `astronomical_time.py`, `daily_motion.py`, `pdf_export.py`).

## 2. Akar Penyebab Bug pada Screenshot Pengguna
1. **Persamaan `atan2` terpecah menjadi dua kotak (`$A = \mathrm{atan2}(-\cos\delta\sin H,$` dan `cos φ sin δ - sin φ cos δ cos H)`)**:
   - Penyebab: Kode lama di `formula_panel.py` memanggil `txt.replace("; ", "\n")`, yang secara membabi buta memotong spasi tipis LaTeX `\; ` di dalam argumen `atan2(y,\; x)` menjadi dua baris terpisah.
   - Solusi: `kbs.core.formulas.formula_normalizer.split_top_level_clauses()` kini memisahkan klausa hanya pada kedalaman kurung `() / {} / [] = 0`, sehingga ekspresi fungsi tunggal seperti `atan2(y, x)` tidak pernah terpotong.
2. **Karakter mentah `$H = 341.746^\circ,$`, `$\varphi = -6.209^\circ,$`, `$\delta = -16.716^\circ,$`**:
   - Penyebab: Delimiter `$` tersebar dan tersisa koma menggantung saat dibagi baris, menyebabkan parser MathText gagal dan jatuh kembali ke `QLabel` teks mentah.
   - Solusi: Kebijakan delimiter tunggal (*Single Delimiter Policy*) di `formula_normalizer.py` menormalisasi seluruh ekspresi menjadi bentuk atomik tanpa `$` ganda, lalu memvalidasinya lewat `MathTextParser("path")` sebelum dirender ke SVG.
3. **Ketidakkonsistenan tampilan rumus utama, substitusi numerik, dan hasil**:
   - Solusi: Seluruh persamaan (baik di `FormulaPanel` L1/L2/L3 maupun `MeasurementPanel`) kini menggunakan satu widget terpusat `FormulaWidget` berbasis `PySide6.QtSvgWidgets.QSvgWidget` dengan font matematika STIX offline.
