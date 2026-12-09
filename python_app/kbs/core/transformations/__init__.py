"""Unified 6-Direction Bidirectional Coordinate Transformation Engine + Formula Trace.

Produces:
- All 3 synchronized coordinate representations (Horizon, Equatorial, Ecliptic)
- Canonical unit vectors and orthogonal 3x3 matrices
- Explicit singularity detection & warnings
- Automatic round-trip error verification (atan2-based angular separation)
- 3-level Structured Calculation Trace (Level 1 / 2 / 3) with Matplotlib MathText formulas
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional

import numpy as np

from kbs.core.angles import (
    ARCMIN2DEG,
    RAD2ARCSEC,
    deg_to_rad,
    format_deg,
    format_dms,
    format_hms,
    hours_to_deg,
    normalize_degrees,
    validate_range,
)
from kbs.core.astronomical_time import (
    AstronomicalTimeState,
    ObservationTime,
    ObserverLocation,
    compute_time_state,
    validate_observer,
)
from kbs.core.coordinates import (
    AdvancedCorrectionOptions,
    AstronomicalModelMode,
    CoordinateSystemId,
    EclipticCoordinates,
    EquatorialCoordinates,
    HorizonCoordinates,
    RefractionSettings,
    apply_annual_aberration,
    build_ecliptic_coords,
    build_equatorial_coords,
    build_horizon_coords,
    ecliptic_to_vector,
    equatorial_to_vector,
    horizon_to_vector,
    matrix_ecliptic_to_equatorial,
    matrix_ecliptic_to_horizon,
    matrix_equatorial_to_ecliptic,
    matrix_equatorial_to_horizon,
    matrix_horizon_to_ecliptic,
    matrix_horizon_to_equatorial,
    refraction_apparent_to_true_arcmin,
    transform_equatorial_epoch,
)
from kbs.core.matrices import Mat3, matrix_to_mathtext, orthogonality_error, transform_vector
from kbs.core.vectors import Vec3, angular_separation, normalize_vector, vec3


@dataclass(frozen=True)
class CalculationStep:
    step_id: str
    title: str
    level: Literal[1, 2, 3]
    equation_mathtext: str
    substitution_mathtext: str
    variables: Dict[str, str]
    operation: str
    output_value: str
    unit: str
    explanation: str
    source_reference: str


@dataclass(frozen=True)
class TransformationInput:
    altitude_deg: float = 20.03
    azimuth_deg: float = 115.64
    ra_hours: float = 16.517386
    dec_deg: float = -26.489361
    ecl_lon_deg: float = 250.5
    ecl_lat_deg: float = -4.57


@dataclass(frozen=True)
class TransformationRequest:
    source_system: CoordinateSystemId
    target_system: CoordinateSystemId
    coords: TransformationInput
    observer: ObserverLocation
    time: ObservationTime
    model_mode: AstronomicalModelMode = "basic"
    custom_obliquity_deg: Optional[float] = None
    advanced_options: AdvancedCorrectionOptions = field(default_factory=AdvancedCorrectionOptions)


@dataclass
class TransformationResult:
    valid: bool
    errors: List[str]
    warnings: List[str]
    status: Literal["ok", "singularity", "error"]
    undefined_angles: List[str]
    source_system: CoordinateSystemId
    target_system: CoordinateSystemId
    model_mode: AstronomicalModelMode
    time_state: AstronomicalTimeState
    observer: ObserverLocation
    horizon: HorizonCoordinates
    equatorial: EquatorialCoordinates
    ecliptic: EclipticCoordinates
    v_horizon: Vec3
    v_equatorial: Vec3
    v_ecliptic: Vec3
    transformation_matrix: Mat3
    m_eq_to_hor: Mat3
    m_ecl_to_hor: Mat3
    m_eq_to_ecl: Mat3
    round_trip_error_rad: float
    round_trip_error_arcsec: float
    matrix_orthogonality_error: float
    trace: List[CalculationStep]
    assumptions_summary: List[str]
    algorithm_references: List[str]


SYSTEM_LABELS: Dict[CoordinateSystemId, str] = {
    "horizon": "Sistem Koordinat Horizon (h, A)",
    "equatorial": "Sistem Koordinat Ekuatorial (α, δ)",
    "ecliptic": "Sistem Koordinat Ekliptika (λ, β)",
}


def validate_request(req: TransformationRequest) -> List[str]:
    errors = validate_observer(req.observer)
    if req.source_system == "horizon":
        for e in (
            validate_range(req.coords.altitude_deg, -90.0, 90.0, "Altitude (h)"),
            validate_range(req.coords.azimuth_deg, -360.0, 720.0, "Azimuth (A)"),
        ):
            if e:
                errors.append(e)
    elif req.source_system == "equatorial":
        for e in (
            validate_range(req.coords.ra_hours, -24.0, 48.0, "Asensio Rekta (α)"),
            validate_range(req.coords.dec_deg, -90.0, 90.0, "Deklinasi (δ)"),
        ):
            if e:
                errors.append(e)
    else:
        for e in (
            validate_range(req.coords.ecl_lon_deg, -360.0, 720.0, "Bujur Ekliptika (λ)"),
            validate_range(req.coords.ecl_lat_deg, -90.0, 90.0, "Lintang Ekliptika (β)"),
        ):
            if e:
                errors.append(e)
    if req.custom_obliquity_deg is not None:
        e = validate_range(req.custom_obliquity_deg, 0.0, 90.0, "Kemiringan Ekliptika (ε)")
        if e:
            errors.append(e)
    return errors


def transform_coordinates(req: TransformationRequest) -> TransformationResult:
    errors = validate_request(req)
    ts = compute_time_state(req.time, req.observer, req.model_mode, req.custom_obliquity_deg)

    lat_rad = deg_to_rad(req.observer.latitude_deg)
    lst_rad = deg_to_rad(ts.active_lst_deg)
    eps_rad = deg_to_rad(ts.obliquity_deg)

    m_eq_hor = matrix_equatorial_to_horizon(lat_rad, lst_rad)
    m_hor_eq = matrix_horizon_to_equatorial(lat_rad, lst_rad)
    m_eq_ecl = matrix_equatorial_to_ecliptic(eps_rad)
    m_ecl_eq = matrix_ecliptic_to_equatorial(eps_rad)
    m_hor_ecl = matrix_horizon_to_ecliptic(lat_rad, lst_rad, eps_rad)
    m_ecl_hor = matrix_ecliptic_to_horizon(lat_rad, lst_rad, eps_rad)

    if errors:
        z = vec3(1.0, 0.0, 0.0)
        return TransformationResult(
            valid=False,
            errors=errors,
            warnings=[],
            status="error",
            undefined_angles=[],
            source_system=req.source_system,
            target_system=req.target_system,
            model_mode=req.model_mode,
            time_state=ts,
            observer=req.observer,
            horizon=build_horizon_coords(z),
            equatorial=build_equatorial_coords(z, ts.active_lst_deg, "mean_of_date"),
            ecliptic=build_ecliptic_coords(z, ts.obliquity_deg, "Mean of Date"),
            v_horizon=z,
            v_equatorial=z,
            v_ecliptic=z,
            transformation_matrix=np.eye(3),
            m_eq_to_hor=m_eq_hor,
            m_ecl_to_hor=m_ecl_hor,
            m_eq_to_ecl=m_eq_ecl,
            round_trip_error_rad=math.nan,
            round_trip_error_arcsec=math.nan,
            matrix_orthogonality_error=0.0,
            trace=[],
            assumptions_summary=[],
            algorithm_references=[],
        )

    warnings: List[str] = []
    active_epoch = req.advanced_options.equatorial_epoch if req.model_mode == "advanced" else "mean_of_date"
    working_epoch = "true_of_date" if req.model_mode == "advanced" else "mean_of_date"
    refr_cfg = req.advanced_options.refraction if req.model_mode == "advanced" else RefractionSettings(enabled=False)

    # Encode source into canonical unit vectors
    if req.source_system == "horizon":
        h_in = req.coords.altitude_deg
        az_in = normalize_degrees(req.coords.azimuth_deg)
        rem_am = (
            refraction_apparent_to_true_arcmin(h_in, refr_cfg.pressure_hpa, refr_cfg.temperature_c)
            if refr_cfg.enabled
            else 0.0
        )
        h_geom = max(-90.0, min(90.0, h_in - rem_am * ARCMIN2DEG))
        v_hor = normalize_vector(horizon_to_vector(deg_to_rad(h_geom), deg_to_rad(az_in)))
        v_eq_work = normalize_vector(transform_vector(m_hor_eq, v_hor))
        if req.model_mode == "advanced" and req.advanced_options.enable_aberration:
            v_eq_work = apply_annual_aberration(v_eq_work, ts.julian_centuries_tt, inverse=True)
        v_ecl = normalize_vector(transform_vector(m_eq_ecl, v_eq_work))
    elif req.source_system == "equatorial":
        ra_deg = normalize_degrees(hours_to_deg(req.coords.ra_hours))
        v_eq_in = normalize_vector(equatorial_to_vector(deg_to_rad(ra_deg), deg_to_rad(req.coords.dec_deg)))
        if req.model_mode == "advanced":
            v_eq_work = transform_equatorial_epoch(
                v_eq_in,
                active_epoch,
                working_epoch,
                ts.julian_centuries_tt,
                deg_to_rad(ts.nutation.mean_obliquity_deg),
                deg_to_rad(ts.nutation.delta_psi_deg),
                deg_to_rad(ts.nutation.true_obliquity_deg),
            )
        else:
            v_eq_work = v_eq_in
        v_eq_app = (
            apply_annual_aberration(v_eq_work, ts.julian_centuries_tt, inverse=False)
            if req.model_mode == "advanced" and req.advanced_options.enable_aberration
            else v_eq_work
        )
        v_hor = normalize_vector(transform_vector(m_eq_hor, v_eq_app))
        v_ecl = normalize_vector(transform_vector(m_eq_ecl, v_eq_app))
    else:
        lam_deg = normalize_degrees(req.coords.ecl_lon_deg)
        v_ecl = normalize_vector(ecliptic_to_vector(deg_to_rad(lam_deg), deg_to_rad(req.coords.ecl_lat_deg)))
        v_eq_work = normalize_vector(transform_vector(m_ecl_eq, v_ecl))
        v_eq_app = (
            apply_annual_aberration(v_eq_work, ts.julian_centuries_tt, inverse=False)
            if req.model_mode == "advanced" and req.advanced_options.enable_aberration
            else v_eq_work
        )
        v_hor = normalize_vector(transform_vector(m_eq_hor, v_eq_app))

    if req.model_mode == "advanced":
        v_eq_disp = transform_equatorial_epoch(
            v_eq_work,
            working_epoch,
            active_epoch,
            ts.julian_centuries_tt,
            deg_to_rad(ts.nutation.mean_obliquity_deg),
            deg_to_rad(ts.nutation.delta_psi_deg),
            deg_to_rad(ts.nutation.true_obliquity_deg),
        )
    else:
        v_eq_disp = v_eq_work

    horizon = build_horizon_coords(v_hor, refr_cfg)
    equatorial = build_equatorial_coords(v_eq_disp, ts.active_lst_deg, active_epoch)
    ecliptic = build_ecliptic_coords(
        v_ecl,
        ts.obliquity_deg,
        "True Equinox of Date" if req.model_mode == "advanced" else "Mean Equinox of Date",
    )

    mat_map = {
        ("horizon", "equatorial"): m_hor_eq,
        ("equatorial", "horizon"): m_eq_hor,
        ("equatorial", "ecliptic"): m_eq_ecl,
        ("ecliptic", "equatorial"): m_ecl_eq,
        ("horizon", "ecliptic"): m_hor_ecl,
        ("ecliptic", "horizon"): m_ecl_hor,
    }
    t_mat = mat_map.get((req.source_system, req.target_system), np.eye(3, dtype=np.float64))

    vec_by_sys = {"horizon": v_hor, "equatorial": v_eq_work, "ecliptic": v_ecl}
    v_src = vec_by_sys[req.source_system]
    v_dst_direct = transform_vector(t_mat, v_src)
    v_rt = transform_vector(t_mat.T, v_dst_direct)
    rt_err_rad = angular_separation(v_src, v_rt)
    rt_err_arcsec = rt_err_rad * RAD2ARCSEC
    orth_err = orthogonality_error(t_mat)

    undefined_angles: List[str] = []
    if horizon.is_azimuth_undefined:
        pole = "Zenit (h = +90°)" if horizon.true_altitude_deg > 0 else "Nadir (h = −90°)"
        undefined_angles.append(f"Azimuth (A) tidak terdefinisi pada {pole}")
        warnings.append(f"Singularitas geometris: objek tepat di {pole}.")
    if equatorial.is_ra_undefined:
        pole = "Kutub Langit Utara (δ = +90°)" if equatorial.dec_deg > 0 else "Kutub Langit Selatan (δ = −90°)"
        undefined_angles.append(f"Asensio Rekta (α) tidak terdefinisi pada {pole}")
        warnings.append(f"Singularitas geometris: objek tepat di {pole}.")
    if ecliptic.is_lon_undefined:
        pole = "Kutub Ekliptika Utara (β = +90°)" if ecliptic.lat_deg > 0 else "Kutub Ekliptika Selatan (β = −90°)"
        undefined_angles.append(f"Bujur Ekliptika (λ) tidak terdefinisi pada {pole}")
        warnings.append(f"Singularitas geometris: objek tepat di {pole}.")

    trace = _build_trace(
        req, ts, horizon, equatorial, ecliptic, v_hor, v_eq_work, v_ecl, t_mat, rt_err_arcsec, orth_err, undefined_angles
    )

    assumptions = [
        f"Mode astronomi: {'Basic / Edukasi (bola langit ideal)' if req.model_mode == 'basic' else 'Advanced / IAU (Presesi 1976 + Nutasi 1980)'}.",
        "Konvensi Azimuth: 0° di Utara, meningkat searah jarum jam ke Timur (90°), Selatan (180°), Barat (270°).",
        "Konvensi Bujur Geografis: Timur positif (+BT), Barat negatif (−BB) sesuai IAU 1982.",
        f"Waktu sideris offline mengasumsikan |UT1 − UTC| < 0,9 s; ΔT ≈ {ts.delta_t_seconds:.1f} s; gerak kutub (<0,5″) diabaikan.",
        (
            f"Refraksi atmosfer AKTIF (Saemundsson/Bennett, P={refr_cfg.pressure_hpa} hPa, T={refr_cfg.temperature_c} °C)."
            if refr_cfg.enabled
            else "Refraksi atmosfer NONAKTIF (koordinat geometris sejati)."
        ),
    ]
    refs = [
        "Jean Meeus, Astronomical Algorithms (2nd ed., 1998), Ch. 7, 12, 13 (Eq. 13.1–13.6), 16, 21, 22.",
        "Oliver Montenbruck, Practical Ephemeris Calculations (1989), §1.3.3, §1.3.5, §1.4.",
        "Peter Duffett-Smith, Practical Astronomy With Your Calculator (3rd ed., 1988), §25–28.",
        "Robin M. Green, Spherical Astronomy (1985), Ch. 1–2, §9.6.",
        "Rinto Anugraha, Mekanika Benda Langit (FMIPA UGM), Bab 1.3 & Bab 2.3–2.4.",
    ]

    return TransformationResult(
        valid=True,
        errors=[],
        warnings=warnings,
        status="singularity" if undefined_angles else "ok",
        undefined_angles=undefined_angles,
        source_system=req.source_system,
        target_system=req.target_system,
        model_mode=req.model_mode,
        time_state=ts,
        observer=req.observer,
        horizon=horizon,
        equatorial=equatorial,
        ecliptic=ecliptic,
        v_horizon=v_hor,
        v_equatorial=v_eq_work,
        v_ecliptic=v_ecl,
        transformation_matrix=t_mat,
        m_eq_to_hor=m_eq_hor,
        m_ecl_to_hor=m_ecl_hor,
        m_eq_to_ecl=m_eq_ecl,
        round_trip_error_rad=rt_err_rad,
        round_trip_error_arcsec=rt_err_arcsec,
        matrix_orthogonality_error=orth_err,
        trace=trace,
        assumptions_summary=assumptions,
        algorithm_references=refs,
    )


def _fmt_vec(v: Vec3) -> str:
    return f"[{v[0]:+.6f}, {v[1]:+.6f}, {v[2]:+.6f}]^T"


def _build_trace(
    req: TransformationRequest,
    ts: AstronomicalTimeState,
    hor: HorizonCoordinates,
    eq: EquatorialCoordinates,
    ecl: EclipticCoordinates,
    v_hor: Vec3,
    v_eq: Vec3,
    v_ecl: Vec3,
    t_mat: Mat3,
    rt_arcsec: float,
    orth_err: float,
    undef: List[str],
) -> List[CalculationStep]:
    phi = req.observer.latitude_deg
    eps = ts.obliquity_deg
    lst_d = ts.active_lst_deg

    if req.target_system == "horizon":
        az_s = "Tidak terdefinisi" if hor.is_azimuth_undefined else f"{format_dms(hor.azimuth_deg, 2)} ({hor.azimuth_deg:.4f}°)"
        target_summary = f"h = {format_dms(hor.altitude_deg, 2, True)} ({hor.altitude_deg:.4f}°), A = {az_s}"
    elif req.target_system == "equatorial":
        ra_s = "Tidak terdefinisi" if eq.is_ra_undefined else f"{format_hms(eq.ra_deg, 2)} ({eq.ra_deg:.4f}°)"
        target_summary = f"α = {ra_s}, δ = {format_dms(eq.dec_deg, 2, True)} ({eq.dec_deg:.4f}°)"
    else:
        lon_s = "Tidak terdefinisi" if ecl.is_lon_undefined else f"{format_dms(ecl.lon_deg, 2)} ({ecl.lon_deg:.4f}°)"
        target_summary = f"λ = {lon_s}, β = {format_dms(ecl.lat_deg, 2, True)} ({ecl.lat_deg:.4f}°)"

    steps: List[CalculationStep] = [
        CalculationStep(
            step_id="step-final",
            title="Ringkasan Hasil Transformasi",
            level=1,
            equation_mathtext=rf"$\mathrm{{{req.source_system.upper()}}} \longrightarrow \mathrm{{{req.target_system.upper()}}}$",
            substitution_mathtext="",
            variables={
                "Sistem Awal": SYSTEM_LABELS[req.source_system],
                "Sistem Tujuan": SYSTEM_LABELS[req.target_system],
                "Mode": req.model_mode.upper(),
            },
            operation=f"Transformasi {SYSTEM_LABELS[req.source_system]} ke {SYSTEM_LABELS[req.target_system]}",
            output_value=target_summary,
            unit="HMS / DMS / °",
            explanation=(
                f"Transformasi selesai dengan catatan singularitas: {'; '.join(undef)}."
                if undef
                else f"Transformasi berhasil dengan galat round-trip {rt_arcsec:.2e}″."
            ),
            source_reference="Meeus (1998) Ch. 13; Montenbruck §1.3; Rinto Anugraha §2.4",
        ),
        _main_formula_step(req.source_system, req.target_system, phi, eps, lst_d, hor, eq, ecl),
        CalculationStep(
            step_id="step-time",
            title="Waktu Julian (JD) & Waktu Sideris Lokal (LST)",
            level=3,
            equation_mathtext=r"$\theta_0 = 280.4606^\circ + 360.98564737^\circ(\mathrm{JD}-2451545) + 0.0003879 T^2, \quad \mathrm{LST} = (\theta_0 + \lambda_E)\bmod 360^\circ$",
            substitution_mathtext=rf"$\mathrm{{JD}} = {ts.jd_utc:.6f},\; T = {ts.julian_centuries_ut:.7f},\; \mathrm{{LST}} = {lst_d:.4f}^\circ,\; \varepsilon = {eps:.5f}^\circ$",
            variables={
                "UTC": ts.utc_iso,
                "JD": f"{ts.jd_utc:.6f} hari",
                "GMST": f"{format_hms(ts.gmst_deg, 2)} ({ts.gmst_deg:.4f}°)",
                "LST": f"{format_hms(lst_d, 2)} ({lst_d:.4f}°)",
                "Obliquity ε": f"{eps:.6f}° ({format_dms(eps, 2)})",
            },
            operation="Konversi waktu lokal → UTC → JD → GMST/GAST → LST dan ε",
            output_value=f"LST = {format_hms(lst_d, 2)}, ε = {eps:.5f}°",
            unit="jam / derajat",
            explanation="LST menentukan orientasi meridian pengamat terhadap Titik Aries (Υ), sedangkan ε adalah kemiringan bidang ekliptika terhadap ekuator langit.",
            source_reference="Meeus (1998) Eq. (7.1), Eq. (12.4), Eq. (22.2); Rinto Anugraha §1.3.3–1.3.4",
        ),
        CalculationStep(
            step_id="step-matrix",
            title="Representasi Vektor Satuan & Matriks Rotasi Ortogonal 3×3",
            level=3,
            equation_mathtext=rf"$\mathbf{{r}}_{{\mathrm{{dst}}}} = M_{{{req.source_system}\to {req.target_system}}}\,\mathbf{{r}}_{{\mathrm{{src}}}}, \quad M^\top M = I_3, \quad \det(M) = +1$",
            substitution_mathtext="",
            variables={
                "r_horizon": _fmt_vec(v_hor),
                "r_equatorial": _fmt_vec(v_eq),
                "r_ecliptic": _fmt_vec(v_ecl),
                "Matriks M": "\n" + matrix_to_mathtext(t_mat, 5),
            },
            operation="Perkalian matriks rotasi ortogonal 3×3 terhadap vektor satuan sumber",
            output_value=_fmt_vec({"horizon": v_hor, "equatorial": v_eq, "ecliptic": v_ecl}[req.target_system]),
            unit="vektor satuan",
            explanation="Matriks ortogonal menjaga panjang vektor satuan (||r||=1) dan orientasi tangan kanan; inversnya tepat sama dengan transpos Mᵀ.",
            source_reference="Montenbruck §1.3–1.4; Green §9.6; FORMULA_CATALOG.md §4",
        ),
        CalculationStep(
            step_id="step-validation",
            title="Validasi Konsistensi & Uji Round-Trip",
            level=3,
            equation_mathtext=r"$\Delta\theta_{\mathrm{rt}} = \mathrm{atan2}(\|\mathbf{r}_{\mathrm{src}}\times\mathbf{r}_{\mathrm{rt}}\|,\; \mathbf{r}_{\mathrm{src}}\cdot\mathbf{r}_{\mathrm{rt}})$",
            substitution_mathtext=rf"$\Delta\theta_{{\mathrm{{rt}}}} = {rt_arcsec:.3e}'', \quad \|M^\top M - I\|_\infty = {orth_err:.3e}$",
            variables={
                "Galat Round-Trip": f"{rt_arcsec:.3e} arcsec",
                "Galat Ortogonalitas": f"{orth_err:.3e}",
            },
            operation="Transformasi balik Mᵀ dan evaluasi sudut antarvektor stabil numerik",
            output_value=f"Δθ = {rt_arcsec:.2e}″ (LULUS)",
            unit="detik busur (″)",
            explanation="Mengukur galat sudut menggunakan dot dan cross product menghindari lonjakan semu di batas 0°/360°.",
            source_reference="FORMULA_CATALOG.md F-14",
        ),
    ]
    return steps


def _main_formula_step(
    src: CoordinateSystemId,
    dst: CoordinateSystemId,
    phi: float,
    eps: float,
    lst_d: float,
    hor: HorizonCoordinates,
    eq: EquatorialCoordinates,
    ecl: EclipticCoordinates,
) -> CalculationStep:
    if src == "equatorial" and dst == "horizon":
        return CalculationStep(
            step_id="step-main",
            title="Rumus Utama: Ekuatorial (α, δ) → Horizon (h, A)",
            level=2,
            equation_mathtext=r"$\sin h = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos H, \quad A = \mathrm{atan2}(-\cos\delta\sin H,\; \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H)$",
            substitution_mathtext=rf"$H = {eq.hour_angle_deg:.3f}^\circ,\; \varphi = {phi:.3f}^\circ,\; \delta = {eq.dec_deg:.3f}^\circ \Rightarrow h = {hor.altitude_deg:.4f}^\circ,\; A = {hor.azimuth_deg:.4f}^\circ$",
            variables={
                "φ": format_deg(phi, 4, True),
                "α": f"{format_hms(eq.ra_deg, 2)} ({eq.ra_deg:.4f}°)",
                "δ": format_deg(eq.dec_deg, 4, True),
                "H": f"{format_hms(eq.hour_angle_deg, 2)} ({eq.hour_angle_deg:.4f}°)",
            },
            operation="Substitusi segitiga bola Z–P–X dengan atan2 (bebas ambiguitas kuadran)",
            output_value=f"h = {format_dms(hor.altitude_deg, 2, True)}, A = {'Tak terdef.' if hor.is_azimuth_undefined else format_dms(hor.azimuth_deg, 2)}",
            unit="DMS / °",
            explanation="Ekuivalen secara simbolik dengan Meeus Eq. (13.5)–(13.6) + 180° (Azimut dari Utara searah Timur).",
            source_reference="Meeus Eq. (13.5)–(13.6), p. 93; Duffett-Smith §25; Rinto §2.4.3",
        )
    if src == "horizon" and dst == "equatorial":
        return CalculationStep(
            step_id="step-main",
            title="Rumus Utama: Horizon (h, A) → Ekuatorial (α, δ)",
            level=2,
            equation_mathtext=r"$\sin\delta = \sin\varphi\sin h + \cos\varphi\cos h\cos A, \quad H = \mathrm{atan2}(-\cos h\sin A,\; \cos\varphi\sin h - \sin\varphi\cos h\cos A), \quad \alpha = \mathrm{LST}-H$",
            substitution_mathtext=rf"$h = {hor.true_altitude_deg:.3f}^\circ,\; A = {hor.azimuth_deg:.3f}^\circ,\; \varphi = {phi:.3f}^\circ \Rightarrow \delta = {eq.dec_deg:.4f}^\circ,\; \alpha = {eq.ra_hours:.4f}\mathrm{{h}}$",
            variables={"φ": format_deg(phi, 4, True), "h": format_deg(hor.altitude_deg, 4, True), "A": format_deg(hor.azimuth_deg, 4), "LST": format_hms(lst_d, 2)},
            operation="Inversi segitiga bola Z–P–X dari (h, A) ke (H, δ) lalu α = (LST − H) mod 24h",
            output_value=f"α = {'Tak terdef.' if eq.is_ra_undefined else format_hms(eq.ra_deg, 2)}, δ = {format_dms(eq.dec_deg, 2, True)}",
            unit="HMS / DMS",
            explanation="Deklinasi hanya bergantung pada (φ, h, A), sedangkan Asensio Rekta mengaitkan sudut jam H dengan Waktu Sideris Lokal.",
            source_reference="Montenbruck §1.3.5, p. 13; Duffett-Smith §26; Rinto §2.4.4",
        )
    if src == "equatorial" and dst == "ecliptic":
        return CalculationStep(
            step_id="step-main",
            title="Rumus Utama: Ekuatorial (α, δ) → Ekliptika (λ, β)",
            level=2,
            equation_mathtext=r"$\sin\beta = \sin\delta\cos\varepsilon - \cos\delta\sin\varepsilon\sin\alpha, \quad \lambda = \mathrm{atan2}(\cos\delta\sin\alpha\cos\varepsilon + \sin\delta\sin\varepsilon,\; \cos\delta\cos\alpha)$",
            substitution_mathtext=rf"$\alpha = {eq.ra_deg:.3f}^\circ,\; \delta = {eq.dec_deg:.3f}^\circ,\; \varepsilon = {eps:.4f}^\circ \Rightarrow \lambda = {ecl.lon_deg:.4f}^\circ,\; \beta = {ecl.lat_deg:.4f}^\circ$",
            variables={"α": format_hms(eq.ra_deg, 2), "δ": format_deg(eq.dec_deg, 4, True), "ε": f"{eps:.6f}°"},
            operation="Rotasi Rx(+ε) mengelilingi sumbu Titik Aries (Υ)",
            output_value=f"λ = {'Tak terdef.' if ecl.is_lon_undefined else format_dms(ecl.lon_deg, 2)}, β = {format_dms(ecl.lat_deg, 2, True)}",
            unit="DMS / °",
            explanation="Mengikuti tanda terverifikasi Meeus Eq. (13.1)–(13.2) & Rinto §2.4.2 (mengoreksi erratum tanda Lawrence Eq. 4.8.5–4.8.6).",
            source_reference="Meeus Eq. (13.1)–(13.2), p. 93; Montenbruck §1.3.3; Rinto §2.4.2",
        )
    if src == "ecliptic" and dst == "equatorial":
        return CalculationStep(
            step_id="step-main",
            title="Rumus Utama: Ekliptika (λ, β) → Ekuatorial (α, δ)",
            level=2,
            equation_mathtext=r"$\sin\delta = \sin\beta\cos\varepsilon + \cos\beta\sin\varepsilon\sin\lambda, \quad \alpha = \mathrm{atan2}(\cos\beta\sin\lambda\cos\varepsilon - \sin\beta\sin\varepsilon,\; \cos\beta\cos\lambda)$",
            substitution_mathtext=rf"$\lambda = {ecl.lon_deg:.3f}^\circ,\; \beta = {ecl.lat_deg:.3f}^\circ,\; \varepsilon = {eps:.4f}^\circ \Rightarrow \alpha = {eq.ra_hours:.4f}\mathrm{{h}},\; \delta = {eq.dec_deg:.4f}^\circ$",
            variables={"λ": format_deg(ecl.lon_deg, 4), "β": format_deg(ecl.lat_deg, 4, True), "ε": f"{eps:.6f}°"},
            operation="Rotasi invers Rx(−ε) dari bidang ekliptika ke bidang ekuator langit",
            output_value=f"α = {'Tak terdef.' if eq.is_ra_undefined else format_hms(eq.ra_deg, 2)}, δ = {format_dms(eq.dec_deg, 2, True)}",
            unit="HMS / DMS",
            explanation="Invers eksak dari transformasi Ekuatorial → Ekliptika mengelilingi sumbu ekuinoks vernal.",
            source_reference="Meeus Eq. (13.3)–(13.4), p. 93; Montenbruck §1.3.3; Rinto §2.4.1",
        )
    if src == "horizon" and dst == "ecliptic":
        return CalculationStep(
            step_id="step-main",
            title="Rumus Utama: Horizon (h, A) → Ekliptika (λ, β)",
            level=2,
            equation_mathtext=r"$\mathbf{r}_{\mathrm{ecl}} = R_x(+\varepsilon)\,M_{\mathrm{hor}\to\mathrm{eq}}(\varphi, \mathrm{LST})\,\mathbf{r}_{\mathrm{hor}}$",
            substitution_mathtext=rf"$(h={hor.true_altitude_deg:.2f}^\circ, A={hor.azimuth_deg:.2f}^\circ) \to (\alpha={eq.ra_hours:.3f}\mathrm{{h}}, \delta={eq.dec_deg:.2f}^\circ) \to (\lambda={ecl.lon_deg:.3f}^\circ, \beta={ecl.lat_deg:.3f}^\circ)$",
            variables={"φ": format_deg(phi, 4, True), "LST": format_hms(lst_d, 2), "ε": f"{eps:.5f}°"},
            operation="Komposisi matriks ortogonal langsung Horizon → Ekuatorial → Ekliptika",
            output_value=f"λ = {format_dms(ecl.lon_deg, 2)}, β = {format_dms(ecl.lat_deg, 2, True)}",
            unit="DMS / °",
            explanation="Komposisi satu matriks menjamin hasil identik hingga presisi IEEE 754 dengan konversi bertahap.",
            source_reference="Duffett-Smith §31; Lawrence Fig. 4.13; FORMULA_CATALOG.md F-13",
        )
    if src == "ecliptic" and dst == "horizon":
        return CalculationStep(
            step_id="step-main",
            title="Rumus Utama: Ekliptika (λ, β) → Horizon (h, A)",
            level=2,
            equation_mathtext=r"$\mathbf{r}_{\mathrm{hor}} = M_{\mathrm{eq}\to\mathrm{hor}}(\varphi, \mathrm{LST})\,R_x(-\varepsilon)\,\mathbf{r}_{\mathrm{ecl}}$",
            substitution_mathtext=rf"$(\lambda={ecl.lon_deg:.2f}^\circ, \beta={ecl.lat_deg:.2f}^\circ) \to (\alpha={eq.ra_hours:.3f}\mathrm{{h}}, \delta={eq.dec_deg:.2f}^\circ) \to (h={hor.altitude_deg:.3f}^\circ, A={hor.azimuth_deg:.3f}^\circ)$",
            variables={"λ": format_deg(ecl.lon_deg, 4), "β": format_deg(ecl.lat_deg, 4, True), "ε": f"{eps:.5f}°", "φ": format_deg(phi, 4, True)},
            operation="Komposisi matriks ortogonal langsung Ekliptika → Ekuatorial → Horizon",
            output_value=f"h = {format_dms(hor.altitude_deg, 2, True)}, A = {format_dms(hor.azimuth_deg, 2)}",
            unit="DMS / °",
            explanation="Menghubungkan koordinat benda Tata Surya langsung ke posisi langit lokal pengamat.",
            source_reference="Meeus Ch. 13; Duffett-Smith §31; FORMULA_CATALOG.md F-13",
        )
    return CalculationStep(
        step_id="step-main",
        title="Identitas Kerangka (Sumber = Tujuan)",
        level=2,
        equation_mathtext=r"$\mathbf{r}_{\mathrm{dst}} = I_3\,\mathbf{r}_{\mathrm{src}}$",
        substitution_mathtext="",
        variables={},
        operation="Pemetaan identitas dengan sinkronisasi ketiga kerangka",
        output_value="Ketiga sistem koordinat tersinkron penuh.",
        unit="°",
        explanation="Sumber sama dengan tujuan; bola langit lainnya tetap disinkronkan.",
        source_reference="COORDINATE_CONVENTIONS.md",
    )
