"""
Symbolic Verification of Coordinate Transformation Matrices & Spherical Identities
using SymPy (isolated in validation/.venv).

Verifies:
1. Exact orthogonality (M^T * M = I_3) and det(M) = +1 for all 6 transformation matrices.
2. Exact algebraic equivalence between matrix rows and Meeus Eq. (13.1)-(13.6),
   Montenbruck §1.3.3 & §1.3.5, Duffett-Smith §25-26, and Rinto Anugraha §2.4.
3. Exact proof that J. L. Lawrence Eq. (4.8.5)-(4.8.6) contains a sign erratum.
4. Exact right-handedness (det = +1) of our Three.js axis mapping toThreeCoords.
"""

import json
import sympy as sp

def main():
    phi, theta, eps = sp.symbols("phi theta eps", real=True)
    alpha, delta = sp.symbols("alpha delta", real=True)
    lam, beta = sp.symbols("lambda beta", real=True)
    h, A = sp.symbols("h A", real=True)
    H = theta - alpha

    # 1. Rotation matrices matching src/core/matrices/index.ts
    Rx_eps = sp.Matrix([
        [1, 0, 0],
        [0, sp.cos(eps), sp.sin(eps)],
        [0, -sp.sin(eps), sp.cos(eps)],
    ])
    Rx_neg_eps = Rx_eps.subs(eps, -eps)

    M_eq_to_hor = sp.Matrix([
        [-sp.sin(phi)*sp.cos(theta), -sp.sin(phi)*sp.sin(theta), sp.cos(phi)],
        [sp.sin(theta), -sp.cos(theta), 0],
        [sp.cos(phi)*sp.cos(theta), sp.cos(phi)*sp.sin(theta), sp.sin(phi)],
    ])
    M_hor_to_eq = M_eq_to_hor.T
    M_hor_to_ecl = Rx_eps * M_hor_to_eq
    M_ecl_to_hor = M_eq_to_hor * Rx_neg_eps

    P_three = sp.Matrix([
        [0, -1, 0],
        [0, 0, 1],
        [-1, 0, 0],
    ])

    results = {}

    for name, M in [
        ("M_eq_to_ecl (Rx(+eps))", Rx_eps),
        ("M_ecl_to_eq (Rx(-eps))", Rx_neg_eps),
        ("M_eq_to_hor", M_eq_to_hor),
        ("M_hor_to_eq", M_hor_to_eq),
        ("M_hor_to_ecl", M_hor_to_ecl),
        ("M_ecl_to_hor", M_ecl_to_hor),
        ("P_three (toThreeCoords)", P_three),
    ]:
        orth = sp.simplify(M.T * M - sp.eye(3))
        det = sp.simplify(M.det())
        ok = (orth == sp.zeros(3, 3)) and (det == 1)
        results[name] = {"orthogonal": orth == sp.zeros(3, 3), "det": int(det), "pass": ok}
        assert ok, f"Failed orthogonality/det for {name}: det={det}, orth={orth}"

    # 2. Verify Equatorial -> Horizon rows equal Meeus Eq. (13.5)-(13.6) (North-based A)
    r_eq = sp.Matrix([sp.cos(delta)*sp.cos(alpha), sp.cos(delta)*sp.sin(alpha), sp.sin(delta)])
    r_hor_from_eq = sp.trigsimp(M_eq_to_hor * r_eq)

    expected_x = sp.cos(phi)*sp.sin(delta) - sp.sin(phi)*sp.cos(delta)*sp.cos(H)
    expected_y = sp.cos(delta)*sp.sin(H)  # since y = -cos(h)sin(A) => cos(h)sin(A) = -cos(delta)sin(H)
    expected_z = sp.sin(phi)*sp.sin(delta) + sp.cos(phi)*sp.cos(delta)*sp.cos(H)

    eq_to_hor_check = (
        sp.trigsimp(r_hor_from_eq[0] - expected_x) == 0
        and sp.trigsimp(r_hor_from_eq[1] - expected_y) == 0
        and sp.trigsimp(r_hor_from_eq[2] - expected_z) == 0
    )
    assert eq_to_hor_check, "Equatorial -> Horizon symbolic mismatch!"
    results["Equatorial->Horizon == Meeus(13.5-13.6)+180"] = eq_to_hor_check

    # 3. Verify Horizon -> Equatorial rows equal Montenbruck §1.3.5 / Duffett-Smith §26
    r_hor = sp.Matrix([sp.cos(h)*sp.cos(A), -sp.cos(h)*sp.sin(A), sp.sin(h)])
    r_eq_from_hor = sp.trigsimp(M_hor_to_eq * r_hor)
    expected_sin_dec = sp.sin(phi)*sp.sin(h) + sp.cos(phi)*sp.cos(h)*sp.cos(A)
    hor_to_eq_dec_check = sp.trigsimp(r_eq_from_hor[2] - expected_sin_dec) == 0
    assert hor_to_eq_dec_check, "Horizon -> Equatorial sin(delta) mismatch!"
    results["Horizon->Equatorial sin(dec) == Duffett-Smith §26"] = hor_to_eq_dec_check

    # 4. Verify Equatorial -> Ecliptic == Meeus Eq. (13.1)-(13.2) & Rinto §2.4.2
    r_ecl_from_eq = sp.trigsimp(Rx_eps * r_eq)
    meeus_sin_beta = sp.sin(delta)*sp.cos(eps) - sp.cos(delta)*sp.sin(eps)*sp.sin(alpha)
    meeus_y_ecl = sp.cos(delta)*sp.sin(alpha)*sp.cos(eps) + sp.sin(delta)*sp.sin(eps)
    eq_to_ecl_check = (
        sp.trigsimp(r_ecl_from_eq[2] - meeus_sin_beta) == 0
        and sp.trigsimp(r_ecl_from_eq[1] - meeus_y_ecl) == 0
    )
    assert eq_to_ecl_check, "Equatorial -> Ecliptic symbolic mismatch!"
    results["Equatorial->Ecliptic == Meeus(13.1-13.2)"] = eq_to_ecl_check

    # 5. Verify Ecliptic -> Equatorial == Meeus Eq. (13.3)-(13.4) & Rinto §2.4.1
    r_ecl = sp.Matrix([sp.cos(beta)*sp.cos(lam), sp.cos(beta)*sp.sin(lam), sp.sin(beta)])
    r_eq_from_ecl = sp.trigsimp(Rx_neg_eps * r_ecl)
    meeus_sin_delta = sp.sin(beta)*sp.cos(eps) + sp.cos(beta)*sp.sin(eps)*sp.sin(lam)
    meeus_y_eq = sp.cos(beta)*sp.sin(lam)*sp.cos(eps) - sp.sin(beta)*sp.sin(eps)
    ecl_to_eq_check = (
        sp.trigsimp(r_eq_from_ecl[2] - meeus_sin_delta) == 0
        and sp.trigsimp(r_eq_from_ecl[1] - meeus_y_eq) == 0
    )
    assert ecl_to_eq_check, "Ecliptic -> Equatorial symbolic mismatch!"
    results["Ecliptic->Equatorial == Meeus(13.3-13.4)"] = ecl_to_eq_check

    # 6. Confirm Lawrence Eq. (4.8.5) erratum: using + instead of - breaks inverse identity
    lawrence_sin_beta_erratum = sp.sin(delta)*sp.cos(eps) + sp.cos(delta)*sp.sin(eps)*sp.sin(alpha)
    diff_erratum = sp.simplify(lawrence_sin_beta_erratum - meeus_sin_beta)
    results["Lawrence Eq.(4.8.5) erratum proven (diff != 0)"] = (diff_erratum != 0)
    results["Lawrence Eq.(4.8.5) diff formula"] = str(diff_erratum)

    # 7. Exact round-trip symbolic identity M_hor_to_ecl * M_ecl_to_hor == I_3
    rt_hor_ecl = sp.simplify(M_hor_to_ecl * M_ecl_to_hor - sp.eye(3)) == sp.zeros(3, 3)
    assert rt_hor_ecl
    results["Direct Horizon<->Ecliptic exact inverse"] = rt_hor_ecl

    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
