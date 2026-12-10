# QELHORA — Formula Renderer Architecture

## Pipeline Terpusat (Single Source of Truth)
```text
FORMULA_REGISTRY (kbs/core/formulas/formula_registry.py)
        │
        ▼
Structured FormulaRecord (kbs/core/formulas/formula_models.py)
        │
        ▼
LaTeX Normalization & Depth-Aware Splitting (formula_normalizer.py)
        │
        ▼
MathTextParser("path") Validation (formula_validator.py)
        │
        ▼
Cached Offline Vector SVG Rendering (formula_renderer.py, STIX font)
        │
        ▼
PySide6 QSvgWidget (kbs/ui/widgets/formula_widget.py)
        │
        ▼
FormulaPanel (L1/L2/L3) & MeasurementPanel
```

## Modul Inti
- `python_app/kbs/core/formulas/formula_models.py`: Dataclass `FormulaRecord`, `FormulaVariable`, `FormulaValidationResult`, `RenderedFormulaSVG`.
- `python_app/kbs/core/formulas/formula_normalizer.py`: Konversi `\operatorname`, `\text`, `\pmod`, simbol Unicode, dan pemisahan klausa *depth-aware* yang menjaga integritas `atan2(y, x)` dan matriks.
- `python_app/kbs/core/formulas/formula_validator.py`: Validasi keseimbangan delimiter (`$`, `{}`, `()`) dan validasi sintaks aktual melalui `matplotlib.mathtext.MathTextParser("path")`.
- `python_app/kbs/core/formulas/formula_registry.py`: 11 persamaan resmi astronomi bola dengan referensi buku (Meeus, Montenbruck, Duffett-Smith, Green, Rinto Anugraha, Lawrence).
- `python_app/kbs/core/formulas/formula_renderer.py`: Renderer SVG vektor offline dengan cache `lru_cache` agar perubahan waktu/slider tetap responsif.
- `python_app/kbs/ui/widgets/formula_widget.py`: Widget `FormulaWidget` menggunakan `QSvgWidget`, *horizontal scroll* hanya saat lebar melampaui panel, dan *honest error notice* + tombol *Copy LaTeX* apabila validasi gagal.
