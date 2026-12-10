# Formula Rendering & Validation Report — QELHORA

- **Registry Formulas**: 11 / 11 official astronomical formulas registered with source references, variable definitions, and atomic MathText lines.
- **Parser Validation (`MathTextParser("path")`)**: **0 failures** across all 11 registry entries and all 6 bidirectional transformation trace directions (Equations + Numerical Substitutions).
- **SVG Vector Rendering (`QSvgWidget`)**: **0 failures**, sharp at 100%, 125%, and 150% Windows DPI scaling, 100% offline.
- **User Screenshot Regression (`EQ_TO_HOR` + `atan2` + numerical substitution)**: Verified `atan2(-\cos\delta\sin H, \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H)` stays intact as ONE mathematical expression with zero raw `$` characters.
