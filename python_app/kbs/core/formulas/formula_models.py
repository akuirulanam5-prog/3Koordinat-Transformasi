"""Structured Data Models for QELHORA Formula Registry & SVG Renderer (Section E1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class FormulaEntry:
    formula_id: str
    formula_name: str
    category: str
    equation_number: str
    latex_source: str
    mathtext_lines: Tuple[str, ...]  # Each element is ONE complete atomic equation (no outer $...$)
    symbolic_expression: str
    plain_text_description: str
    variable_definitions: Dict[str, str]
    units: str
    source_reference: str
    transformation_direction: str = ""
    notation_convention: str = "Azimuth 0° North -> East; East-positive longitude; internal radians"


@dataclass(frozen=True)
class FormulaValidationResult:
    formula_id: str
    valid: bool
    errors: List[str] = field(default_factory=list)
    normalized_lines: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RenderedSvgFormula:
    ok: bool
    svg_bytes: bytes
    width_px: int
    height_px: int
    source_latex: str
    error_message: str = ""
