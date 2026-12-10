"""Formula Syntax & MathText Parser Validator (Section D2 & K)."""

from __future__ import annotations

from typing import List, Tuple

from matplotlib.mathtext import MathTextParser

from kbs.core.formulas.formula_models import FormulaEntry, FormulaValidationResult
from kbs.core.formulas.formula_normalizer import normalize_to_mathtext, wrap_mathtext_delimiter

_PARSER = MathTextParser("path")


def check_balanced_delimiters(expr: str) -> List[str]:
    """Verify balanced parentheses (), braces {}, and brackets [] outside escaped commands."""
    errors: List[str] = []
    pairs = {")": "(", "}": "{", "]": "["}
    stack: List[str] = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch in "({[":
            stack.append(ch)
        elif ch in ")}]":
            if not stack or stack[-1] != pairs[ch]:
                errors.append(f"Unbalanced closing delimiter '{ch}' in: {expr}")
                return errors
            stack.pop()
        i += 1
    if stack:
        errors.append(f"Unclosed delimiter(s) {stack} in: {expr}")
    return errors


def validate_mathtext_expression(raw_expr: str) -> Tuple[bool, str, str]:
    """Validate a single atomic expression against Matplotlib's real MathTextParser.

    Returns (is_valid, wrapped_mathtext, error_message).
    """
    inner = normalize_to_mathtext(raw_expr)
    if not inner:
        return False, "", "Empty mathematical expression"

    bal_errs = check_balanced_delimiters(inner)
    if bal_errs:
        return False, f"${inner}$", "; ".join(bal_errs)

    wrapped = wrap_mathtext_delimiter(inner)
    if wrapped.count("$") != 2:
        return False, wrapped, f"Invalid $ delimiter count ({wrapped.count('$')})"

    try:
        _PARSER.parse(wrapped, dpi=150)
        return True, wrapped, ""
    except Exception as exc:
        return False, wrapped, f"MathTextParser error: {exc}"


def validate_formula_entry(entry: FormulaEntry) -> FormulaValidationResult:
    errors: List[str] = []
    norm_lines: List[str] = []

    if not entry.formula_id:
        errors.append("Missing formula_id")
    if not entry.source_reference:
        errors.append(f"{entry.formula_id}: missing source_reference")
    if not entry.variable_definitions:
        errors.append(f"{entry.formula_id}: missing variable_definitions")
    if not entry.mathtext_lines:
        errors.append(f"{entry.formula_id}: empty mathtext_lines")

    for idx, line in enumerate(entry.mathtext_lines):
        ok, wrapped, err = validate_mathtext_expression(line)
        norm_lines.append(wrapped)
        if not ok:
            errors.append(f"{entry.formula_id} line {idx + 1}: {err}")

    return FormulaValidationResult(
        formula_id=entry.formula_id,
        valid=len(errors) == 0,
        errors=errors,
        normalized_lines=norm_lines,
    )


def validate_all_registry_formulas(registry: dict[str, FormulaEntry]) -> List[FormulaValidationResult]:
    return [validate_formula_entry(e) for e in registry.values()]
