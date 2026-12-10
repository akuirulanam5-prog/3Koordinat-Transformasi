"""LaTeX -> Matplotlib MathText Normalizer & Strict Delimiter Policy (Section E2).

Guarantees:
- Never splits inside parentheses/braces or inside atan2(y, x) arguments.
- Strips stray/unbalanced $ delimiters and wraps each atomic expression in exactly ONE $...$ pair.
- Translates unsupported LaTeX macros (e.g. \\operatorname, \\text, \\pmod, \\implies) into
  verified Matplotlib 3.10 MathText equivalents without dropping mathematical symbols.
"""

from __future__ import annotations

import re
from typing import List


_REPLACEMENTS = (
    (r"\operatorname{atan2}", r"\mathrm{atan2}"),
    (r"\operatorname{mod}", r"\mathrm{mod}"),
    (r"\operatorname{sign}", r"\mathrm{sign}"),
    (r"\operatorname{round}", r"\mathrm{round}"),
    (r"\implies", r"\Rightarrow"),
    (r"\iff", r"\Leftrightarrow"),
    (r"\longrightarrow", r"\rightarrow"),
    (r"\bmod", r"\,\mathrm{mod}\,"),
    (r"\,", r"\ "),
    (r"\;", r"\ "),
    (r"\:", r"\ "),
    (r"\!", ""),
    (r"\left(", "("),
    (r"\right)", ")"),
    (r"\left[", "["),
    (r"\right]", "]"),
    (r"\left\|", r"\|"),
    (r"\right\|", r"\|"),
    ("°", r"^\circ"),
    ("−", "-"),
    ("×", r"\times "),
    ("·", r"\cdot "),
    ("→", r"\rightarrow "),
    ("⇒", r"\Rightarrow "),
    ("≈", r"\approx "),
    ("≤", r"\leq "),
    ("≥", r"\geq "),
    ("±", r"\pm "),
)


def strip_outer_dollars(expr: str) -> str:
    """Remove any outer or stray $ delimiters so normalization always starts from clean inner math."""
    s = expr.strip()
    if s.startswith("$$") and s.endswith("$$") and len(s) >= 4:
        s = s[2:-2].strip()
    elif s.startswith("$") and s.endswith("$") and len(s) >= 2:
        s = s[1:-1].strip()
    # Remove any accidental stray $ remaining inside an already-math expression
    s = s.replace("$", "")
    return s.strip()


def normalize_to_mathtext(expr: str) -> str:
    """Normalize a single mathematical expression into Matplotlib 3.10 MathText-compatible inner syntax."""
    s = strip_outer_dollars(expr)
    if not s:
        return ""

    # Replace \text{...} with \mathrm{...}
    s = re.sub(r"\\text\{([^}]*)\}", lambda m: r"\mathrm{" + m.group(1) + "}", s)
    # Replace \hat{\mathbf{u}} -> \hat{u} for crisp MathText
    s = re.sub(r"\\hat\{\\mathbf\{([^}]*)\}\}", lambda m: r"\hat{" + m.group(1) + "}", s)
    # Replace \pmod{X} -> (\mathrm{mod}\ X)
    s = re.sub(r"\\pmod\{([^}]*)\}", lambda m: r"(\mathrm{mod}\ " + m.group(1) + ")", s)

    for src, dst in _REPLACEMENTS:
        s = s.replace(src, dst)

    # Collapse excessive spaces
    s = re.sub(r"\s{2,}", " ", s).strip()
    # Remove trailing stray comma at end of equation (e.g. "$H = 277.143^\circ,$" -> "H = 277.143^\circ")
    if s.endswith(","):
        s = s[:-1].strip()
    return s


def wrap_mathtext_delimiter(inner_expr: str) -> str:
    """Wrap normalized inner math expression in exactly ONE pair of $...$ delimiters."""
    clean = normalize_to_mathtext(inner_expr)
    if not clean:
        return ""
    return f"${clean}$"


def split_top_level_clauses(expr: str) -> List[str]:
    """Split an expression ONLY at top-level (depth == 0) explicit `\\quad` or `\\qquad` separators.

    NEVER splits inside (), {}, [] or at commas inside functions like atan2(y, x)!
    """
    s = strip_outer_dollars(expr)
    if not s:
        return []
    # Tokenize by \qquad or \quad only when bracket depth == 0
    parts: List[str] = []
    buf: List[str] = []
    depth_paren = 0
    depth_brace = 0
    depth_brack = 0
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "(":
            depth_paren += 1
        elif ch == ")":
            depth_paren = max(0, depth_paren - 1)
        elif ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace = max(0, depth_brace - 1)
        elif ch == "[":
            depth_brack += 1
        elif ch == "]":
            depth_brack = max(0, depth_brack - 1)

        if depth_paren == 0 and depth_brace == 0 and depth_brack == 0:
            if s.startswith(r"\qquad", i):
                seg = "".join(buf).strip().rstrip(",").strip()
                if seg:
                    parts.append(seg)
                buf = []
                i += 6
                continue
            if s.startswith(r"\quad", i):
                seg = "".join(buf).strip().rstrip(",").strip()
                if seg:
                    parts.append(seg)
                buf = []
                i += 5
                continue
        buf.append(ch)
        i += 1

    tail = "".join(buf).strip().rstrip(",").strip()
    if tail:
        parts.append(tail)
    return parts
