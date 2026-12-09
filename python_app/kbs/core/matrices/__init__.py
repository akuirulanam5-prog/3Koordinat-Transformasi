"""3x3 Orthogonal Rotation Matrix algebra (SO(3), det = +1) using NumPy.

Passive frame rotation sign convention matching Meeus, Montenbruck §1.4.1.5, and Green §9.6.
"""

from __future__ import annotations

import math
from typing import Literal

import numpy as np
from numpy.typing import NDArray

from kbs.core.vectors import Vec3

Mat3 = NDArray[np.float64]


def rotation_matrix(axis: Literal["x", "y", "z"], theta_rad: float) -> Mat3:
    """Construct 3x3 passive rotation matrix Rx(θ), Ry(θ), or Rz(θ) with det = +1."""
    c = math.cos(theta_rad)
    s = math.sin(theta_rad)
    ax = axis.lower()
    if ax == "x":
        return np.array(
            [[1.0, 0.0, 0.0], [0.0, c, s], [0.0, -s, c]],
            dtype=np.float64,
        )
    if ax == "y":
        return np.array(
            [[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]],
            dtype=np.float64,
        )
    if ax == "z":
        return np.array(
            [[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )
    raise ValueError(f"Sumbu rotasi tidak dikenal: {axis!r}. Gunakan 'x', 'y', atau 'z'.")


def transform_vector(matrix: Mat3, vector: Vec3) -> Vec3:
    """Multiply 3x3 transformation matrix with 3D vector."""
    return np.asarray(matrix, dtype=np.float64) @ np.asarray(vector, dtype=np.float64).reshape(3)


def matrix_determinant(matrix: Mat3) -> float:
    return float(np.linalg.det(matrix))


def matrix_inverse(matrix: Mat3) -> Mat3:
    det = matrix_determinant(matrix)
    if abs(det) < 1e-14:
        raise ValueError("Matriks singular: determinan mendekati nol.")
    return np.linalg.inv(matrix)


def orthogonality_error(matrix: Mat3) -> float:
    """Return max-norm error ||M^T M - I_3||_inf."""
    m = np.asarray(matrix, dtype=np.float64)
    return float(np.max(np.abs(m.T @ m - np.eye(3))))


def matrix_to_mathtext(matrix: Mat3, decimals: int = 5) -> str:
    """Format 3x3 matrix cleanly as text block."""
    lines = []
    for row in matrix:
        lines.append("[ " + "  ".join(f"{float(v):+{decimals + 4}.{decimals}f}" for v in row) + " ]")
    return "\n".join(lines)
