"""Native Python Export Center:
- Scientific PDF Calculation Reports via ReportLab (Level 1 / 2 / 3, 13+ sections)
- CSV, JSON, TXT, and Markdown reports
- 3D Projection PNG (individual & Four-View 2x2 composite with Pillow)
- 3D Scene Mesh Export via PyVista/VTK (.vtp / .vtk / .obj)
"""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Literal, Optional, Tuple

from PIL import Image, ImageDraw
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from kbs import __app_name__, __edition__, __version__
from kbs.core.angles import format_dms, format_hms
from kbs.core.matrices import matrix_to_mathtext
from kbs.core.transformations import TransformationResult


def build_csv_string(res: TransformationResult) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Parameter", "Value", "Unit"])
    rows = [
        ("App", f"{__app_name__} v{__version__}", ""),
        ("ModelMode", res.model_mode, ""),
        ("SourceSystem", res.source_system, ""),
        ("TargetSystem", res.target_system, ""),
        ("Status", res.status, ""),
        ("ObserverName", res.observer.name, ""),
        ("ObserverLatitudeDeg", f"{res.observer.latitude_deg:.6f}", "deg"),
        ("ObserverLongitudeEastDeg", f"{res.observer.longitude_deg:.6f}", "deg"),
        ("ObserverElevationM", f"{res.observer.elevation_m:.1f}", "m"),
        ("TimeUTC", res.time_state.utc_iso, "ISO8601"),
        ("JulianDateUTC", f"{res.time_state.jd_utc:.6f}", "days"),
        ("GMSTDeg", f"{res.time_state.gmst_deg:.6f}", "deg"),
        ("ActiveLSTDeg", f"{res.time_state.active_lst_deg:.6f}", "deg"),
        ("ObliquityDeg", f"{res.time_state.obliquity_deg:.6f}", "deg"),
        ("HorizonAltitudeDeg", f"{res.horizon.altitude_deg:.6f}", "deg"),
        ("HorizonAzimuthNorthDeg", "UNDEFINED" if res.horizon.is_azimuth_undefined else f"{res.horizon.azimuth_deg:.6f}", "deg"),
        ("EquatorialRAHours", "UNDEFINED" if res.equatorial.is_ra_undefined else f"{res.equatorial.ra_hours:.6f}", "hours"),
        ("EquatorialDecDeg", f"{res.equatorial.dec_deg:.6f}", "deg"),
        ("EclipticLonDeg", "UNDEFINED" if res.ecliptic.is_lon_undefined else f"{res.ecliptic.lon_deg:.6f}", "deg"),
        ("EclipticLatDeg", f"{res.ecliptic.lat_deg:.6f}", "deg"),
        ("RoundTripErrorArcsec", f"{res.round_trip_error_arcsec:.4e}", "arcsec"),
        ("MatrixOrthogonalityError", f"{res.matrix_orthogonality_error:.4e}", "unitless"),
    ]
    w.writerows(rows)
    return buf.getvalue()


def build_json_string(res: TransformationResult, depth_level: int = 2) -> str:
    payload = {
        "app": __app_name__,
        "version": __version__,
        "edition": __edition__,
        "exportedAtIso": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "formulaDepthLevel": depth_level,
        "modelMode": res.model_mode,
        "sourceSystem": res.source_system,
        "targetSystem": res.target_system,
        "status": res.status,
        "observer": {
            "name": res.observer.name,
            "latitudeDeg": res.observer.latitude_deg,
            "longitudeEastDeg": res.observer.longitude_deg,
            "elevationM": res.observer.elevation_m,
        },
        "time": {
            "utcIso": res.time_state.utc_iso,
            "jdUtc": res.time_state.jd_utc,
            "jdeTt": res.time_state.jde_tt,
            "gmstDeg": res.time_state.gmst_deg,
            "activeLstDeg": res.time_state.active_lst_deg,
            "obliquityDeg": res.time_state.obliquity_deg,
        },
        "horizon": {
            "altitudeDeg": res.horizon.altitude_deg,
            "azimuthNorthDeg": None if res.horizon.is_azimuth_undefined else res.horizon.azimuth_deg,
            "azimuthSouthDeg": None if res.horizon.is_azimuth_undefined else res.horizon.azimuth_south_deg,
        },
        "equatorial": {
            "raHours": None if res.equatorial.is_ra_undefined else res.equatorial.ra_hours,
            "decDeg": res.equatorial.dec_deg,
            "hourAngleHours": None if res.equatorial.is_ra_undefined else res.equatorial.hour_angle_hours,
            "epoch": res.equatorial.epoch,
        },
        "ecliptic": {
            "lonDeg": None if res.ecliptic.is_lon_undefined else res.ecliptic.lon_deg,
            "latDeg": res.ecliptic.lat_deg,
        },
        "vectors": {
            "horizon": res.v_horizon.tolist(),
            "equatorial": res.v_equatorial.tolist(),
            "ecliptic": res.v_ecliptic.tolist(),
        },
        "transformationMatrix": res.transformation_matrix.tolist(),
        "validation": {
            "roundTripErrorArcsec": res.round_trip_error_arcsec,
            "matrixOrthogonalityError": res.matrix_orthogonality_error,
        },
        "steps": [
            {
                "id": s.step_id,
                "level": s.level,
                "title": s.title,
                "equation": s.equation_mathtext,
                "substitution": s.substitution_mathtext,
                "output": s.output_value,
                "unit": s.unit,
                "explanation": s.explanation,
                "source": s.source_reference,
            }
            for s in res.trace
            if s.level <= depth_level
        ],
        "assumptions": res.assumptions_summary,
        "references": res.algorithm_references,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def build_markdown_string(res: TransformationResult, depth_level: int = 2) -> str:
    lines = [
        f"# Laporan Perhitungan — {__app_name__} v{__version__}",
        "",
        f"- **Edisi**: {__edition__}",
        f"- **Mode Astronomi**: {res.model_mode.upper()}",
        f"- **Transformasi**: {res.source_system.upper()} -> {res.target_system.upper()} (Status: {res.status.upper()})",
        f"- **Lokasi Pengamat**: {res.observer.name} (φ={res.observer.latitude_deg:.6f}°, λ={res.observer.longitude_deg:.6f}°, h={res.observer.elevation_m} m)",
        f"- **Waktu UTC / JD**: {res.time_state.utc_iso} | JD {res.time_state.jd_utc:.6f} | LST {format_hms(res.time_state.active_lst_deg, 2)} | ε {res.time_state.obliquity_deg:.6f}°",
        "",
        "## Hasil Koordinat Tersinkron",
        f"- **Horizon (SKH)**: h = {format_dms(res.horizon.altitude_deg, 2, True)} ({res.horizon.altitude_deg:.5f}°), A = {'Tak terdefinisi' if res.horizon.is_azimuth_undefined else format_dms(res.horizon.azimuth_deg, 2)}",
        f"- **Ekuatorial (SKE)**: α = {'Tak terdefinisi' if res.equatorial.is_ra_undefined else format_hms(res.equatorial.ra_deg, 2)}, δ = {format_dms(res.equatorial.dec_deg, 2, True)} ({res.equatorial.dec_deg:.5f}°)",
        f"- **Ekliptika (SKEk)**: λ = {'Tak terdefinisi' if res.ecliptic.is_lon_undefined else format_dms(res.ecliptic.lon_deg, 2)}, β = {format_dms(res.ecliptic.lat_deg, 2, True)} ({res.ecliptic.lat_deg:.5f}°)",
        "",
        f"## Langkah & Rumus Perhitungan (Level {depth_level})",
    ]
    for s in res.trace:
        if s.level > depth_level:
            continue
        lines.append(f"### [L{s.level}] {s.title}")
        lines.append(f"- Rumus: `{s.equation_mathtext}`")
        if s.substitution_mathtext:
            lines.append(f"- Substitusi: `{s.substitution_mathtext}`")
        lines.append(f"- Keluaran: **{s.output_value}** ({s.unit})")
        lines.append(f"- Penjelasan: {s.explanation}")
        lines.append(f"- Sumber: {s.source_reference}")
        lines.append("")

    lines.extend([
        "## Matriks Transformasi & Validasi",
        "```text",
        matrix_to_mathtext(res.transformation_matrix, 7),
        "```",
        f"- Galat Round-Trip: `{res.round_trip_error_arcsec:.3e} arcsec`",
        f"- Galat Ortogonalitas: `{res.matrix_orthogonality_error:.3e}`",
        "",
        "## Asumsi & Referensi",
    ])
    for a in res.assumptions_summary:
        lines.append(f"- {a}")
    for r in res.algorithm_references:
        lines.append(f"- {r}")
    return "\n".join(lines)


def generate_pdf_report(res: TransformationResult, output_path: str, depth_level: int = 2) -> Path:
    """Generate publication-grade scientific PDF calculation report using ReportLab."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"{__app_name__} — Laporan Perhitungan Astronomi",
        author=__app_name__,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "KbsTitle", parent=styles["Heading1"], fontSize=14, textColor=colors.HexColor("#0F172A"), spaceAfter=3
    )
    sub_style = ParagraphStyle(
        "KbsSub", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#475569"), spaceAfter=8
    )
    sec_style = ParagraphStyle(
        "KbsSec", parent=styles["Heading2"], fontSize=10.5, textColor=colors.HexColor("#1E3A8A"), spaceBefore=8, spaceAfter=4
    )
    body_style = ParagraphStyle(
        "KbsBody", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=colors.HexColor("#1E293B")
    )
    mono_style = ParagraphStyle(
        "KbsMono", parent=styles["Code"], fontName="Courier", fontSize=7.8, leading=10.2, textColor=colors.HexColor("#0F172A")
    )

    story = [
        Paragraph(f"{__app_name__} — Laporan Perhitungan Astronomi", title_style),
        Paragraph(
            f"Versi {__version__} ({__edition__}) · Mode: {res.model_mode.upper()} · Kedalaman: Level {depth_level} · "
            f"Diekspor: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            sub_style,
        ),
    ]

    # 1. Observer & Time
    story.append(Paragraph("1. Parameter Pengamat & Waktu Observasi", sec_style))
    meta_rows = [
        ["Jalur Transformasi", f"{res.source_system.upper()} -> {res.target_system.upper()} (Status: {res.status.upper()})"],
        ["Lokasi Pengamat", f"{res.observer.name} (Elevasi {res.observer.elevation_m:.1f} m)"],
        ["Lintang / Bujur", f"phi = {res.observer.latitude_deg:.6f} deg | lambda_E = {res.observer.longitude_deg:.6f} deg"],
        ["Waktu UTC / JD", f"{res.time_state.utc_iso} | JD = {res.time_state.jd_utc:.6f} | JDE = {res.time_state.jde_tt:.6f}"],
        ["GMST / LST Aktif", f"GMST = {format_hms(res.time_state.gmst_deg, 2)} | LST = {format_hms(res.time_state.active_lst_deg, 2)}"],
        ["Obliquity (eps)", f"{res.time_state.obliquity_deg:.6f} deg ({format_dms(res.time_state.obliquity_deg, 2)})"],
    ]
    t_meta = Table(meta_rows, colWidths=[42 * mm, 134 * mm])
    t_meta.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_meta)

    # 2. Synchronized Coordinates
    story.append(Paragraph("2. Hasil Koordinat Tersinkron (Tiga Sistem)", sec_style))
    coord_rows = [
        ["Sistem", "Koordinat 1", "Koordinat 2", "Keterangan"],
        [
            "Horizon (SKH)",
            f"h = {res.horizon.altitude_deg:.5f} deg",
            "TIDAK TERDEFINISI" if res.horizon.is_azimuth_undefined else f"A = {res.horizon.azimuth_deg:.5f} deg",
            f"As = {res.horizon.azimuth_south_deg:.3f} deg",
        ],
        [
            "Ekuatorial (SKE)",
            "TIDAK TERDEFINISI" if res.equatorial.is_ra_undefined else f"RA = {format_hms(res.equatorial.ra_deg, 2)}",
            f"Dec = {res.equatorial.dec_deg:.5f} deg",
            f"HA = {format_hms(res.equatorial.hour_angle_deg, 1)}",
        ],
        [
            "Ekliptika (SKEk)",
            "TIDAK TERDEFINISI" if res.ecliptic.is_lon_undefined else f"Lon = {res.ecliptic.lon_deg:.5f} deg",
            f"Lat = {res.ecliptic.lat_deg:.5f} deg",
            res.ecliptic.equinox_label,
        ],
    ]
    t_coord = Table(coord_rows, colWidths=[34 * mm, 48 * mm, 48 * mm, 46 * mm])
    t_coord.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.0),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t_coord)

    # 3. Formula Trace Steps
    story.append(Paragraph(f"3. Rumus, Substitusi & Langkah Perhitungan (Level {depth_level})", sec_style))
    for s in res.trace:
        if s.level > depth_level:
            continue
        story.append(Paragraph(f"<b>[L{s.level}] {s.title}</b>", body_style))
        story.append(Paragraph(f"Rumus: {s.equation_mathtext.replace('$', '')}", mono_style))
        if s.substitution_mathtext and depth_level >= 2:
            story.append(Paragraph(f"Substitusi: {s.substitution_mathtext.replace('$', '')}", mono_style))
        story.append(Paragraph(f"Hasil: <b>{s.output_value}</b> ({s.unit}) — {s.explanation}", body_style))
        story.append(Paragraph(f"<i>Sumber: {s.source_reference}</i>", sub_style))

    # 4. Matrix & Validation
    story.append(Paragraph("4. Matriks Rotasi & Validasi Numerik", sec_style))
    mat_txt = matrix_to_mathtext(res.transformation_matrix, 7).replace("\n", "<br/>")
    story.append(Paragraph(mat_txt, mono_style))
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            f"Galat Round-Trip: <b>{res.round_trip_error_arcsec:.3e} arcsec</b> | "
            f"Ortogonalitas ||M^T M - I||: <b>{res.matrix_orthogonality_error:.3e}</b>",
            body_style,
        )
    )

    # 5. Assumptions & References
    story.append(Paragraph("5. Asumsi Ilmiah & Referensi Algoritma", sec_style))
    for item in res.assumptions_summary + res.algorithm_references:
        story.append(Paragraph(f"• {item}", body_style))

    doc.build(story)
    return out


def build_scientific_footer(state, projection_label: str, size: Tuple[int, int] = (3840, 2160)) -> str:
    """Build clean scientific metadata footer (F6). Omits target metadata when target_enabled is False."""
    t = state.time
    o = state.observer
    obs_date = f"{t.year:04d}-{t.month:02d}-{t.day:02d} {t.hour:02d}:{t.minute:02d} UTC{t.timezone_offset_hours:+g}"
    vis_objs = [b.name_id for b in state.bodies if state.visible_bodies.get(b.body_id, False)]
    obj_str = ", ".join(vis_objs[:6]) + ("..." if len(vis_objs) > 6 else "") if vis_objs else "None"
    parts = [
        f"{__app_name__} v{__version__} — {projection_label}",
        f"Observer: {o.name} ({o.latitude_deg:+.3f}°, {o.longitude_deg:+.3f}°)",
        obs_date,
        f"Mode: {state.model_mode.upper()}",
        f"Objects: {obj_str}",
    ]
    if state.target_enabled and state.result.valid:
        parts.append(f"Target: h={state.result.horizon.altitude_deg:+.2f}°, A={state.result.horizon.azimuth_deg:.2f}°")
    parts.append(f"{size[0]} × {size[1]} px")
    parts.append(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    return "  |  ".join(parts)


def compose_single_4k_png(
    arr_or_img,
    output_path: str | Path,
    title: str = "",
    footer_text: str = "",
    target_size: Tuple[int, int] = (3840, 2160),
    is_dark: bool = True,
    transparent: bool = False,
    include_footer: bool = True,
) -> Path:
    """Place a true-resolution offscreen VTK render pixel-exact (no stretching!) onto a 4K canvas."""
    from PIL import ImageFont

    w, h = target_size
    footer_h = 72 if (include_footer and footer_text) else 0
    bg = (11, 17, 28, 0 if transparent else 255) if is_dark else (244, 247, 251, 0 if transparent else 255)
    canvas = Image.new("RGBA", (w, h), bg)
    pil_im = (arr_or_img if isinstance(arr_or_img, Image.Image) else Image.fromarray(arr_or_img)).convert("RGBA")

    # Pixel-exact placement if already matching; otherwise aspect-ratio-preserving fit (NEVER stretch!)
    avail_h = h - footer_h
    if pil_im.size != (w, avail_h):
        scale = min(w / pil_im.width, avail_h / pil_im.height)
        nw, nh = int(round(pil_im.width * scale)), int(round(pil_im.height * scale))
        pil_im = pil_im.resize((nw, nh), Image.Resampling.LANCZOS)
        ox, oy = (w - nw) // 2, (avail_h - nh) // 2
    else:
        ox, oy = 0, 0
    canvas.paste(pil_im, (ox, oy), pil_im)

    draw = ImageDraw.Draw(canvas)
    try:
        font_title = ImageFont.truetype("segoeui.ttf", 36)
        font_foot = ImageFont.truetype("segoeui.ttf", 24)
    except Exception:
        font_title = ImageFont.load_default()
        font_foot = ImageFont.load_default()

    if title:
        tcol = (241, 245, 249, 240) if is_dark else (15, 23, 42, 240)
        draw.text((36, 24), title, fill=tcol, font=font_title)

    if include_footer and footer_text:
        bar_bg = (15, 23, 38, 235) if is_dark else (226, 232, 240, 235)
        draw.rectangle([(0, h - footer_h), (w, h)], fill=bar_bg)
        draw.line([(0, h - footer_h), (w, h - footer_h)], fill=(74, 158, 255, 160), width=2)
        fcol = (226, 232, 240, 245) if is_dark else (15, 23, 42, 245)
        draw.text((36, h - footer_h + 22), footer_text, fill=fcol, font=font_foot)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out), format="PNG")
    return out


def compose_four_view_png(
    images: Dict[str, Image.Image],
    output_path: str,
    target_size: Tuple[int, int] = (3840, 2160),
    footer_text: str = "",
    is_dark: bool = True,
    transparent: bool = False,
    include_footer: bool = True,
) -> Path:
    """Compose 4 true-resolution PyVista viewport images into a crisp 2x2 4K UHD PNG with zero stretching."""
    from PIL import ImageFont

    w, h = target_size
    footer_h = 72 if (include_footer and footer_text and h >= 1440) else (32 if (include_footer and footer_text) else 0)
    avail_h = h - footer_h
    hw, hh = w // 2, avail_h // 2
    bg = (11, 17, 28, 0 if transparent else 255) if is_dark else (241, 245, 249, 0 if transparent else 255)
    canvas = Image.new("RGBA", (w, h), bg)
    draw = ImageDraw.Draw(canvas)

    try:
        font_title = ImageFont.truetype("segoeui.ttf", 30 if w >= 3000 else 18)
        font_foot = ImageFont.truetype("segoeui.ttf", 24 if w >= 3000 else 13)
    except Exception:
        font_title = ImageFont.load_default()
        font_foot = ImageFont.load_default()

    order = [
        ("horizon", "Horizon Sphere (SKH)", (0, 0), (74, 158, 255, 255)),
        ("equatorial", "Equatorial Sphere (SKE)", (hw, 0), (45, 212, 191, 255)),
        ("ecliptic", "Ecliptic Sphere (SKEk)", (0, hh), (245, 158, 11, 255)),
        ("combined", "Combined Celestial Sphere", (hw, hh), (226, 232, 240, 255) if is_dark else (15, 23, 42, 255)),
    ]
    for key, title, (ox, oy), col in order:
        im = images.get(key)
        if im is not None:
            pil_im = (im if isinstance(im, Image.Image) else Image.fromarray(im)).convert("RGBA")
            if pil_im.size != (hw, hh):
                # Aspect-ratio-preserving fit (NEVER distort sphere into ellipse!)
                scale = min(hw / pil_im.width, hh / pil_im.height)
                nw, nh = int(round(pil_im.width * scale)), int(round(pil_im.height * scale))
                pil_im = pil_im.resize((nw, nh), Image.Resampling.LANCZOS)
                px, py = ox + (hw - nw) // 2, oy + (hh - nh) // 2
            else:
                px, py = ox, oy
            canvas.paste(pil_im, (px, py), pil_im)
        draw.text((ox + 28, oy + 18), title, fill=col, font=font_title)

    div_col = (148, 163, 184, 120) if is_dark else (15, 23, 42, 90)
    draw.line([(hw, 0), (hw, avail_h)], fill=div_col, width=2)
    draw.line([(0, hh), (w, hh)], fill=div_col, width=2)

    if include_footer and footer_text:
        bar_bg = (15, 23, 38, 235) if is_dark else (226, 232, 240, 235)
        draw.rectangle([(0, h - footer_h), (w, h)], fill=bar_bg)
        draw.line([(0, h - footer_h), (w, h - footer_h)], fill=(74, 158, 255, 160), width=2)
        foot_col = (226, 232, 240, 245) if is_dark else (15, 23, 42, 245)
        draw.text((28, h - footer_h + (22 if footer_h >= 60 else 8)), footer_text, fill=foot_col, font=font_foot)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(str(out), format="PNG")
    return out


def save_single_viewport_png(
    arr_or_img,
    output_path: str | Path,
    size: Tuple[int, int] = (1920, 1080),
) -> Path:
    pil_im = arr_or_img if isinstance(arr_or_img, Image.Image) else Image.fromarray(arr_or_img)
    resized = pil_im.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    resized.save(str(out), format="PNG")
    return out


def export_csv(state, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_csv_string(state.result), encoding="utf-8")
    return out


def export_json(state, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_json_string(state.result, depth_level=state.formula_level), encoding="utf-8")
    return out


def export_markdown(state, output_path: str | Path) -> Path:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_markdown_string(state.result, depth_level=state.formula_level), encoding="utf-8")
    return out


def export_pdf_report(
    state,
    output_path: str | Path,
    level: int = 3,
    four_view_png: Optional[str | Path] = None,
) -> Path:
    """Wrapper around generate_pdf_report with optional 4-View 3D image attachment."""
    out = generate_pdf_report(state.result, str(output_path), depth_level=level)  # type: ignore[arg-type]
    if four_view_png and Path(four_view_png).exists():
        # Rebuild with embedded 4-View figure at the top
        res = state.result
        doc = SimpleDocTemplate(
            str(out),
            pagesize=A4,
            leftMargin=16 * mm,
            rightMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title=f"{__app_name__} — Laporan Perhitungan Ilmiah",
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("KbsTitle2", parent=styles["Heading1"], fontSize=15, textColor=colors.HexColor("#0F172A"), spaceAfter=4)
        sub_style = ParagraphStyle("KbsSub2", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#475569"), spaceAfter=6)
        sec_style = ParagraphStyle("KbsSec2", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#1D4ED8"), spaceBefore=7, spaceAfter=4)
        body_style = ParagraphStyle("KbsBody2", parent=styles["Normal"], fontSize=8.4, leading=11.5, textColor=colors.HexColor("#1E293B"))
        mono_style = ParagraphStyle("KbsMono2", parent=styles["Code"], fontName="Courier", fontSize=7.5, leading=10.0)

        story = [
            Paragraph(f"{__app_name__} v{__version__} — Laporan Ilmiah (Level {level})", title_style),
            Paragraph(f"Edisi: {__edition__} | UTC: {res.time_state.utc_iso} | JD: {res.time_state.jd_utc:.6f}", sub_style),
            RLImage(str(four_view_png), width=176 * mm, height=99 * mm),
            Spacer(1, 3 * mm),
            Paragraph("1. Koordinat Tersinkron (Tiga Sistem)", sec_style),
            Paragraph(
                f"<b>Horizon:</b> h = {res.horizon.altitude_deg:.5f}°, A = {res.horizon.azimuth_deg:.5f}° | "
                f"<b>Ekuatorial:</b> α = {format_hms(res.equatorial.ra_deg, 2)}, δ = {res.equatorial.dec_deg:.5f}° | "
                f"<b>Ekliptika:</b> λ = {res.ecliptic.lon_deg:.5f}°, β = {res.ecliptic.lat_deg:.5f}°",
                body_style,
            ),
            Paragraph(f"2. Jejak Perhitungan (Level {level})", sec_style),
        ]
        for s in res.trace:
            if s.level <= level:
                story.append(Paragraph(f"<b>[L{s.level}] {s.title}</b>: {s.output_value} ({s.unit})", body_style))
                story.append(Paragraph(s.equation_mathtext.replace("$", ""), mono_style))
        story.append(Paragraph("3. Validasi Numerik", sec_style))
        story.append(
            Paragraph(
                f"Round-trip error: <b>{res.round_trip_error_arcsec:.3e}\"</b> | "
                f"Ortogonalitas: <b>{res.matrix_orthogonality_error:.3e}</b>",
                body_style,
            )
        )
        doc.build(story)
    return out
