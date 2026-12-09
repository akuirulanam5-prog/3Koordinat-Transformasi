/**
 * 3x3 Orthogonal Rotation Matrix algebra for celestial coordinate frames.
 *
 * Sign convention (passive coordinate frame rotation, matching Meeus / Montenbruck / IAU):
 *   Rx(θ) rotates coordinate axes around +X by +θ, so a fixed vector transforms by:
 *     [ 1,     0,      0    ]
 *     [ 0,  cos θ,  sin θ   ]
 *     [ 0, -sin θ,  cos θ   ]
 *   Ry(θ):
 *     [ cos θ, 0, -sin θ ]
 *     [   0,   1,    0   ]
 *     [ sin θ, 0,  cos θ ]
 *   Rz(θ):
 *     [  cos θ, sin θ, 0 ]
 *     [ -sin θ, cos θ, 0 ]
 *     [    0,     0,   1 ]
 *
 * Reference: Montenbruck §1.4.1.5; Green §9.6.
 */

import type { Vec3 } from '../vectors';

export type Mat3 = readonly [Vec3, Vec3, Vec3];

export function mat3Identity(): Mat3 {
  return [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ];
}

export function mat3Rx(theta: number): Mat3 {
  const c = Math.cos(theta);
  const s = Math.sin(theta);
  return [
    [1, 0, 0],
    [0, c, s],
    [0, -s, c],
  ];
}

export function mat3Ry(theta: number): Mat3 {
  const c = Math.cos(theta);
  const s = Math.sin(theta);
  return [
    [c, 0, -s],
    [0, 1, 0],
    [s, 0, c],
  ];
}

export function mat3Rz(theta: number): Mat3 {
  const c = Math.cos(theta);
  const s = Math.sin(theta);
  return [
    [c, s, 0],
    [-s, c, 0],
    [0, 0, 1],
  ];
}

export function mat3Transpose(m: Mat3): Mat3 {
  return [
    [m[0][0], m[1][0], m[2][0]],
    [m[0][1], m[1][1], m[2][1]],
    [m[0][2], m[1][2], m[2][2]],
  ];
}

export function mat3Mul(a: Mat3, b: Mat3): Mat3 {
  const r = (i: number, j: number): number =>
    a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j];
  return [
    [r(0, 0), r(0, 1), r(0, 2)],
    [r(1, 0), r(1, 1), r(1, 2)],
    [r(2, 0), r(2, 1), r(2, 2)],
  ];
}

export function mat3MulVec(m: Mat3, v: Vec3): Vec3 {
  return [
    m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
    m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
    m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2],
  ] as const;
}

export function mat3Det(m: Mat3): number {
  return (
    m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) -
    m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) +
    m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
  );
}

/** General 3x3 matrix inverse (throws if singular). */
export function mat3Inverse(m: Mat3): Mat3 {
  const det = mat3Det(m);
  if (Math.abs(det) < 1e-14) {
    throw new Error('Matriks singular: determinan mendekati nol.');
  }
  const invDet = 1 / det;
  return [
    [
      (m[1][1] * m[2][2] - m[1][2] * m[2][1]) * invDet,
      (m[0][2] * m[2][1] - m[0][1] * m[2][2]) * invDet,
      (m[0][1] * m[1][2] - m[0][2] * m[1][1]) * invDet,
    ],
    [
      (m[1][2] * m[2][0] - m[1][0] * m[2][2]) * invDet,
      (m[0][0] * m[2][2] - m[0][2] * m[2][0]) * invDet,
      (m[0][2] * m[1][0] - m[0][0] * m[1][2]) * invDet,
    ],
    [
      (m[1][0] * m[2][1] - m[1][1] * m[2][0]) * invDet,
      (m[0][1] * m[2][0] - m[0][0] * m[2][1]) * invDet,
      (m[0][0] * m[1][1] - m[0][1] * m[1][0]) * invDet,
    ],
  ];
}

/** Max absolute entry error of M^T * M - I. */
export function mat3OrthogonalityError(m: Mat3): number {
  const prod = mat3Mul(mat3Transpose(m), m);
  let maxErr = 0;
  for (let i = 0; i < 3; i++) {
    for (let j = 0; j < 3; j++) {
      const target = i === j ? 1 : 0;
      maxErr = Math.max(maxErr, Math.abs(prod[i][j] - target));
    }
  }
  return maxErr;
}

export function mat3ToLatex(m: Mat3, decimals = 6): string {
  const rowStr = (row: Vec3) => row.map((v) => v.toFixed(decimals)).join(' & ');
  return `\\begin{bmatrix} ${rowStr(m[0])} \\\\ ${rowStr(m[1])} \\\\ ${rowStr(m[2])} \\end{bmatrix}`;
}
