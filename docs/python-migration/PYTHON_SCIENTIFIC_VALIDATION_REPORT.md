# Python Scientific Validation Report — Koordinat Bola Langit v2.0.0

## 1. Automated Test Suite Summary (`pytest 9.2.0` + `pytest-qt 4.5.0`)

- **Total Tests Executed**: **20 / 20 PASSED** (`0 failed`, `0 errors`)
- **Python Environment**: `Python 3.10.11` (64-bit), `NumPy 2.2.6`, `SciPy 1.15.3`, `Astropy 6.1.7`, `SymPy 1.14.0`, `Skyfield 1.55` + JPL `de421.bsp`.

## 2. Verification Matrix

| Validation Domain | Reference / Standard | Tolerance | Observed Result | Status |
|---|---|---|---|---|
| Symbolic Orthogonality & `det = +1` | SymPy 1.14.0 exact algebra | Exact (`0`) | `det(M) = 1`, `M M^T = I` | PASS |
| Numerical Matrix Orthogonality | `||M^T M - I||_∞` | `< 1e-12` | `~1.99e-17` to `~2.2e-16` | PASS |
| 6-Way Bidirectional Round-Trip | Vector `atan2(||u×v||, u·v)` | `< 1e-8"` | `~1.6e-11"` to `~2.5e-11"` | PASS |
| Rinto Anugraha §2.4.1 / Meeus Eq. 13.3–13.4 | Analytical textbook benchmark | `< 1e-9°` | Exact match | PASS |
| Singularity Handling (Zenith `h=+90°`) | Explicit undefined angle flag | Exact | `status="singularity"`, `δ = φ` | PASS |
| Atmospheric Refraction Round-Trip | Saemundsson ↔ Bennett (`h=5°..80°`) | `< 0.15'` | `< 0.08'` | PASS |
| Advanced ICRS → AltAz (Surabaya, Greenwich, Mauna Kea) | Live Astropy 6.1.7 (`AltAz`, `P=0`) | `< 20"` | `< 20"` (offline UT1≈UTC) | PASS |
| Advanced ICRS → Geocentric True Ecliptic of Date | Live Astropy 6.1.7 (`equinox=t`) | `< 25"` | `< 25"` | PASS |
| Sun & Moon Topocentric Altitude | Skyfield JPL `de421.bsp` vs Astropy 6.1.7 | `< 0.05°` | `< 0.05°` | PASS |
| Solar System 10-Body Ephemeris + Moon Phase | Skyfield `de421.bsp` offline | Valid bounds | All 10 bodies + phase `0..1` | PASS |
| Native PySide6 + 4-Viewport PyVistaQt GUI | `pytest-qt` live widget lifecycle | Zero exceptions | Clean open, interact, close | PASS |

## 3. Documented Scientific Limitations (Offline Mode)

1. **UT1 − UTC**: Offline sidereal time assumes `|UT1 − UTC| < 0.9 s` (up to `~13.5"` in hour angle without live IERS Bulletin A EOP downloads).
2. **Polar Motion**: Ignored offline (`< 0.5"`).
3. **JPL DE421 Coverage**: Covers years **1900–2050 CE** at sub-arcsecond accuracy; dates outside this range should use DE440s.
4. **3D Visual Representation**: Celestial body sphere radii on the unit celestial sphere are enlarged for visual readability and do not represent physical Solar System scale.
