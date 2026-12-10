# Mathematical Skills & Rendering Audit — QELHORA (v2.2.1)

## 1. Skills Audited
1. **SymPy Skill** (`.agents/skills/sympy/SKILL.md` / K-Dense-AI `scientific-agent-skills`): Verified compatible with Python 3.10.11 & `SymPy 1.14.0` installed in `.venv-kbs310`. Used for symbolic matrix orthogonality, determinant `+1`, and trigonometric identity verification.
2. **Matplotlib MathText** (`matplotlib 3.10.9`, Python 3.10 compatible — intentionally NOT upgraded to 3.11+): Verified `matplotlib.mathtext.MathTextParser("path")` + `FigureCanvasSVG` with offline `stix` mathematical font family. Zero external TeX distribution or CDN required.
3. **Math Typesetting Guide** (`wentorai/research-plugins` — LaTeX typesetting standards): Applied strict conventions — italic math variables, upright operators (`\sin`, `\cos`, `\mathrm{atan2}`), Greek letters (`\varphi`, `\delta`, `\alpha`, `\lambda`, `\beta`, `\varepsilon`), balanced delimiters, and never breaking equations inside function arguments.

## 2. Root-Cause Audit of Previous Formula Rendering Bugs
- **Bug 1 (Split `atan2` into two boxes)**: Legacy `FormulaPanel` called `txt.replace("; ", "\n")`, which accidentally split `\; ` inside `\mathrm{atan2}(-\cos\delta\sin H,\; \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H)` into two unbalanced halves.
- **Bug 2 (Raw `$H = 277.143^\circ,$` text)**: Unbalanced parentheses and stray trailing commas caused `MathTextParser` to fail and trigger the raw-text fallback.

## 3. New Architecture (Single Source of Truth)
`FORMULA_REGISTRY` (`kbs/core/formulas/formula_registry.py`) → `formula_normalizer.py` (depth-aware `split_top_level_clauses`, never splits inside `()/{}/[]`) → `formula_validator.py` (`MathTextParser("path")`) → `formula_renderer.py` (cached offline vector SVG) → `FormulaWidget` (`PySide6.QtSvgWidgets.QSvgWidget`).
