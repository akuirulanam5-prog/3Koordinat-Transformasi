# QELHORA — Formula Registry Specification & Correctness Summary

Seluruh 11 persamaan resmi terdaftar di `python_app/kbs/core/formulas/formula_registry.py` dan diverifikasi secara otomatis oleh `python_app/tools/validate_formula_registry.py` serta `python_app/tests/mathematics/test_formula_engine.py`:

| ID Formula | Nama | Referensi Utama | Status MathText & SVG |
|---|---|---|---|
| `EQ_TO_HOR` | Ekuatorial → Horizon (`h`, `A`) | Meeus (1998) Eq. 13.5–13.6; Rinto §2.4.3 | VALID (SVG OK) |
| `HOR_TO_EQ` | Horizon → Ekuatorial (`δ`, `H`, `α`) | Meeus (1998) Ch. 13; Duffett-Smith §26 | VALID (SVG OK) |
| `EQ_TO_ECL` | Ekuatorial → Ekliptika (`β`, `λ`) | Meeus (1998) Eq. 13.1–13.2; Green §2.3 | VALID (SVG OK) |
| `ECL_TO_EQ` | Ekliptika → Ekuatorial (`δ`, `α`) | Meeus (1998) Eq. 13.3–13.4; Montenbruck §1.3 | VALID (SVG OK) |
| `HOUR_ANGLE` | Sudut Jam Lokal (`H = LST - α`) | Meeus (1998) Ch. 13; Rinto §2.4 | VALID (SVG OK) |
| `GMST_LMST` | Waktu Sideris Greenwich & Lokal | Meeus (1998) Eq. 12.4 | VALID (SVG OK) |
| `OBLIQUITY_IAU` | Obliquitas Ekliptika (`ε₀`, Laskar/IAU) | Meeus (1998) Eq. 22.2 | VALID (SVG OK) |
| `ROT_EQ_TO_HOR` | Matriks Rotasi Ekuatorial → Horizon | Montenbruck §1.3; Single Source of Truth | VALID (SVG OK) |
| `ROT_EQ_TO_ECL` | Matriks Rotasi Ekuatorial → Ekliptika (`R_x(ε)`) | Meeus Ch. 13; Green §2.3 | VALID (SVG OK) |
| `ANGULAR_SEP` | Separasi Sudut Bola (`atan2(\|a×b\|, a·b)`) | Meeus Ch. 17 (numerically stable form) | VALID (SVG OK) |
| `SAEMUNDSSON_REFR` | Refraksi Atmosfer Sæmundsson | Meeus (1998) Eq. 16.4 | VALID (SVG OK) |

**Hasil Pengujian Regresi (`validate_formula_registry.py` + `pytest`):**
- Registry Formulas: **11 / 11 VALID** (0 error)
- Live 6-Way Transformation Trace Clauses: **77 / 77 VALID** (0 error)
- Unit & Integration Suite (`test_formula_engine.py` + `test_qelhora_lifecycle.py`): **8 / 8 PASSED**
