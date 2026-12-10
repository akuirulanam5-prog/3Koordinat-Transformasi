"""Single Source of Truth — Official QELHORA Mathematical Formula Registry (Section E).

Every astronomical formula used in QELHORA is registered here with:
- Unique formula_id, equation number, and textbook reference
- Verified LaTeX source & atomic MathText-compatible equation lines (never broken across arguments!)
- Symbolic SymPy representation & variable definitions
"""

from __future__ import annotations

from typing import Dict, List, Optional

from kbs.core.formulas.formula_models import FormulaEntry

FORMULA_REGISTRY: Dict[str, FormulaEntry] = {
    "EQ_TO_HOR": FormulaEntry(
        formula_id="EQ_TO_HOR",
        formula_name="Transformasi Ekuatorial ke Horizon",
        category="Coordinate Transformation",
        equation_number="F-01 / Meeus Eq. (13.5)–(13.6)",
        latex_source=(
            r"\sin h = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos H" "\n"
            r"A = \mathrm{atan2}(-\cos\delta\sin H,\ \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H) \bmod 360^\circ"
        ),
        mathtext_lines=(
            r"\sin h = \sin\varphi\sin\delta + \cos\varphi\cos\delta\cos H",
            r"A = \mathrm{atan2}(-\cos\delta\sin H,\ \cos\varphi\sin\delta - \sin\varphi\cos\delta\cos H)",
            r"A_{\mathrm{deg}} = (A \cdot 180^\circ / \pi)\ \mathrm{mod}\ 360^\circ",
        ),
        symbolic_expression="sin(h) = sin(phi)*sin(dec) + cos(phi)*cos(dec)*cos(H)",
        plain_text_description="Mengubah Asensio Rekta dan Deklinasi menjadi Altitude dan Azimuth Utara-ke-Timur.",
        variable_definitions={
            "h": "Altitude / tinggi benda langit (°)",
            "A": "Azimuth dari Utara searah Timur (0°–360°)",
            "varphi": "Lintang geografis pengamat (+Utara, −Selatan)",
            "delta": "Deklinasi benda langit (°)",
            "H": "Sudut jam lokal (LST − α)",
        },
        units="derajat (°)",
        source_reference="Meeus (1998) Eq. (13.5)–(13.6), p. 93; Duffett-Smith §25; Rinto Anugraha §2.4.3",
        transformation_direction="equatorial -> horizon",
    ),
    "HOR_TO_EQ": FormulaEntry(
        formula_id="HOR_TO_EQ",
        formula_name="Transformasi Horizon ke Ekuatorial",
        category="Coordinate Transformation",
        equation_number="F-02 / Duffett-Smith §26",
        latex_source=(
            r"\sin\delta = \sin\varphi\sin h + \cos\varphi\cos h\cos A" "\n"
            r"H = \mathrm{atan2}(-\cos h\sin A,\ \cos\varphi\sin h - \sin\varphi\cos h\cos A)" "\n"
            r"\alpha = (\theta_{\mathrm{LST}} - H) \bmod 360^\circ"
        ),
        mathtext_lines=(
            r"\sin\delta = \sin\varphi\sin h + \cos\varphi\cos h\cos A",
            r"H = \mathrm{atan2}(-\cos h\sin A,\ \cos\varphi\sin h - \sin\varphi\cos h\cos A)",
            r"\alpha = (\theta_{\mathrm{LST}} - H)\ \mathrm{mod}\ 360^\circ",
        ),
        symbolic_expression="sin(dec) = sin(phi)*sin(h) + cos(phi)*cos(h)*cos(A)",
        plain_text_description="Mengubah Altitude dan Azimuth menjadi Asensio Rekta dan Deklinasi.",
        variable_definitions={
            "alpha": "Asensio Rekta (jam / derajat)",
            "delta": "Deklinasi (°)",
            "h": "Altitude (°)",
            "A": "Azimuth dari Utara ke Timur (°)",
            "theta_LST": "Waktu Sideris Lokal (°)",
        },
        units="jam (h) & derajat (°)",
        source_reference="Meeus (1998) Ch. 13; Duffett-Smith (1988) §26; Rinto Anugraha §2.4.4",
        transformation_direction="horizon -> equatorial",
    ),
    "EQ_TO_ECL": FormulaEntry(
        formula_id="EQ_TO_ECL",
        formula_name="Transformasi Ekuatorial ke Ekliptika",
        category="Coordinate Transformation",
        equation_number="F-03 / Meeus Eq. (13.1)–(13.2)",
        latex_source=(
            r"\sin\beta = \sin\delta\cos\varepsilon - \cos\delta\sin\varepsilon\sin\alpha" "\n"
            r"\lambda = \mathrm{atan2}(\sin\alpha\cos\varepsilon + \tan\delta\sin\varepsilon,\ \cos\alpha)"
        ),
        mathtext_lines=(
            r"\sin\beta = \sin\delta\cos\varepsilon - \cos\delta\sin\varepsilon\sin\alpha",
            r"\lambda = \mathrm{atan2}(\sin\alpha\cos\varepsilon + \tan\delta\sin\varepsilon,\ \cos\alpha)",
        ),
        symbolic_expression="sin(beta) = sin(dec)*cos(eps) - cos(dec)*sin(eps)*sin(ra)",
        plain_text_description="Rotasi terhadap sumbu Vernal Equinox sebesar kemiringan ekliptika ε.",
        variable_definitions={
            "lambda": "Bujur ekliptika (0°–360°)",
            "beta": "Lintang ekliptika (−90° hingga +90°)",
            "varepsilon": "Kemiringan ekliptika (obliquity)",
        },
        units="derajat (°)",
        source_reference="Meeus (1998) Eq. (13.1)–(13.2), p. 93; Rinto §2.4.2 (mengoreksi erratum Lawrence p. 94)",
        transformation_direction="equatorial -> ecliptic",
    ),
    "ECL_TO_EQ": FormulaEntry(
        formula_id="ECL_TO_EQ",
        formula_name="Transformasi Ekliptika ke Ekuatorial",
        category="Coordinate Transformation",
        equation_number="F-04 / Meeus Eq. (13.3)–(13.4)",
        latex_source=(
            r"\sin\delta = \sin\beta\cos\varepsilon + \cos\beta\sin\varepsilon\sin\lambda" "\n"
            r"\alpha = \mathrm{atan2}(\sin\lambda\cos\varepsilon - \tan\beta\sin\varepsilon,\ \cos\lambda)"
        ),
        mathtext_lines=(
            r"\sin\delta = \sin\beta\cos\varepsilon + \cos\beta\sin\varepsilon\sin\lambda",
            r"\alpha = \mathrm{atan2}(\sin\lambda\cos\varepsilon - \tan\beta\sin\varepsilon,\ \cos\lambda)",
        ),
        symbolic_expression="sin(dec) = sin(beta)*cos(eps) + cos(beta)*sin(eps)*sin(lam)",
        plain_text_description="Invers rotasi ekliptika menuju ekuator langit.",
        variable_definitions={
            "alpha": "Asensio Rekta",
            "delta": "Deklinasi",
            "lambda": "Bujur ekliptika",
            "beta": "Lintang ekliptika",
            "varepsilon": "Obliquitas ekliptika",
        },
        units="jam (h) & derajat (°)",
        source_reference="Meeus (1998) Eq. (13.3)–(13.4), p. 93; Rinto Anugraha §2.4.1",
        transformation_direction="ecliptic -> equatorial",
    ),
    "HOR_TO_ECL": FormulaEntry(
        formula_id="HOR_TO_ECL",
        formula_name="Transformasi Horizon ke Ekliptika (Komposisi Matriks)",
        category="Coordinate Transformation",
        equation_number="F-05 / Montenbruck §1.3",
        latex_source=r"\mathbf{r}_{\mathrm{ecl}} = \mathbf{R}_x(+\varepsilon)\,\mathbf{M}_{\mathrm{hor}\to\mathrm{eq}}\,\mathbf{r}_{\mathrm{hor}}",
        mathtext_lines=(
            r"\mathbf{r}_{\mathrm{ecl}} = \mathbf{R}_x(+\varepsilon)\ \mathbf{M}_{\mathrm{hor}\rightarrow\mathrm{eq}}\ \mathbf{r}_{\mathrm{hor}}",
        ),
        symbolic_expression="r_ecl = Rx(eps) * M_hor_to_eq * r_hor",
        plain_text_description="Komposisi matriks ortogonal tunggal dari Horizon melalui Ekuatorial menuju Ekliptika.",
        variable_definitions={
            "r_hor": "Vektor satuan pada kerangka Horizon (NWZ)",
            "r_ecl": "Vektor satuan pada kerangka Ekliptika",
            "R_x": "Matriks rotasi sumbu X sebesar +ε",
        },
        units="unit vector",
        source_reference="Montenbruck (1989) §1.3; Green (1985) Ch. 2",
        transformation_direction="horizon -> ecliptic",
    ),
    "ECL_TO_HOR": FormulaEntry(
        formula_id="ECL_TO_HOR",
        formula_name="Transformasi Ekliptika ke Horizon (Komposisi Matriks)",
        category="Coordinate Transformation",
        equation_number="F-06 / Montenbruck §1.3",
        latex_source=r"\mathbf{r}_{\mathrm{hor}} = \mathbf{M}_{\mathrm{eq}\to\mathrm{hor}}\,\mathbf{R}_x(-\varepsilon)\,\mathbf{r}_{\mathrm{ecl}}",
        mathtext_lines=(
            r"\mathbf{r}_{\mathrm{hor}} = \mathbf{M}_{\mathrm{eq}\rightarrow\mathrm{hor}}\ \mathbf{R}_x(-\varepsilon)\ \mathbf{r}_{\mathrm{ecl}}",
        ),
        symbolic_expression="r_hor = M_eq_to_hor * Rx(-eps) * r_ecl",
        plain_text_description="Komposisi matriks ortogonal tunggal dari Ekliptika melalui Ekuatorial menuju Horizon.",
        variable_definitions={
            "r_ecl": "Vektor satuan pada kerangka Ekliptika",
            "r_hor": "Vektor satuan pada kerangka Horizon (NWZ)",
        },
        units="unit vector",
        source_reference="Montenbruck (1989) §1.3; Green (1985) Ch. 2",
        transformation_direction="ecliptic -> horizon",
    ),
    "SIDEREAL_TIME": FormulaEntry(
        formula_id="SIDEREAL_TIME",
        formula_name="Waktu Sideris Greenwich (GMST) & Lokal (LST)",
        category="Astronomical Time",
        equation_number="F-07 / Meeus Eq. (12.4)",
        latex_source=(
            r"\theta_0 = 280.46061837^\circ + 360.98564736629^\circ(\mathrm{JD} - 2451545.0) + 0.000387933 T^2 - \frac{T^3}{38710000}" "\n"
            r"\theta_{\mathrm{LST}} = (\theta_0 + \lambda_{\mathrm{E}}) \bmod 360^\circ"
        ),
        mathtext_lines=(
            r"\theta_0 = 280.4606^\circ + 360.985647^\circ(\mathrm{JD} - 2451545) + 0.000388 T^2",
            r"\theta_{\mathrm{LST}} = (\theta_0 + \lambda_{\mathrm{E}})\ \mathrm{mod}\ 360^\circ",
        ),
        symbolic_expression="theta_LST = (theta_0 + lon_E) mod 360",
        plain_text_description="Menghitung orientasi meridian pengamat terhadap titik Vernal Equinox (Υ).",
        variable_definitions={
            "theta_0": "Greenwich Mean Sidereal Time (°)",
            "JD": "Julian Date (UT)",
            "T": "Abad Julian sejak J2000.0",
            "lambda_E": "Bujur geografis pengamat positif Timur (°)",
        },
        units="derajat (°) / jam (h)",
        source_reference="Meeus (1998) Eq. (12.4), p. 88; Rinto Anugraha §1.3.3",
    ),
    "OBLIQUITY": FormulaEntry(
        formula_id="OBLIQUITY",
        formula_name="Kemiringan Ekliptika Rata-rata & Sejati",
        category="Astronomical Time",
        equation_number="F-08 / Meeus Eq. (22.2)",
        latex_source=r"\varepsilon_0 = 23^\circ 26' 21.448'' - 46.8150'' T - 0.00059'' T^2 + 0.001813'' T^3",
        mathtext_lines=(
            r"\varepsilon_0 = 23^\circ 26' 21.448'' - 46.815'' T - 0.00059'' T^2 + 0.001813'' T^3",
            r"\varepsilon = \varepsilon_0 + \Delta\varepsilon",
        ),
        symbolic_expression="eps = eps_0 + delta_eps",
        plain_text_description="Menghitung sudut kemiringan bidang ekliptika terhadap ekuator langit.",
        variable_definitions={
            "varepsilon_0": "Mean obliquity of the ecliptic (IAU 1976)",
            "Delta_varepsilon": "Nutasi dalam obliquitas",
        },
        units="derajat (°)",
        source_reference="Meeus (1998) Eq. (22.2), p. 147",
    ),
    "UNIT_VECTOR_SPHERICAL": FormulaEntry(
        formula_id="UNIT_VECTOR_SPHERICAL",
        formula_name="Representasi Vektor Satuan Bola & Transformasi Matriks",
        category="Vector & Matrix Operations",
        equation_number="F-09 / Montenbruck §1.3",
        latex_source=r"\mathbf{r}_{\mathrm{target}} = \mathbf{M}\,\mathbf{r}_{\mathrm{source}},\quad \|\mathbf{r}\| = 1",
        mathtext_lines=(
            r"\mathbf{r}_{\mathrm{target}} = \mathbf{M}\ \mathbf{r}_{\mathrm{source}}",
            r"\mathbf{M}^T \mathbf{M} = \mathbf{I},\ \det(\mathbf{M}) = +1",
        ),
        symbolic_expression="r_target = M * r_source",
        plain_text_description="Transformasi ortogonal menjaga panjang vektor satuan dan arah tangan kanan.",
        variable_definitions={
            "M": "Matriks rotasi ortogonal 3×3",
            "r_source": "Vektor satuan bola asal",
            "r_target": "Vektor satuan bola tujuan",
        },
        units="unitless",
        source_reference="Montenbruck (1989) §1.3–1.4; Green (1985) §9.6",
    ),
    "ANGULAR_SEPARATION": FormulaEntry(
        formula_id="ANGULAR_SEPARATION",
        formula_name="Separasi Sudut & Validasi Round-Trip Stabil Numerik",
        category="Spherical Geometry",
        equation_number="F-10 / Meeus Ch. 17",
        latex_source=r"\theta = \mathrm{atan2}\left(\|\hat{u} \times \hat{v}\|,\ \hat{u} \cdot \hat{v}\right)",
        mathtext_lines=(
            r"\theta = \mathrm{atan2}(\|\hat{u} \times \hat{v}\|,\ \hat{u} \cdot \hat{v})",
        ),
        symbolic_expression="theta = atan2(norm(cross(u, v)), dot(u, v))",
        plain_text_description="Menghitung jarak sudut lingkaran besar secara stabil numerik bahkan untuk sudut sangat kecil.",
        variable_definitions={
            "theta": "Separasi sudut (rad / derajat / detik busur)",
            "u": "Vektor satuan objek pertama",
            "v": "Vektor satuan objek kedua",
        },
        units="derajat (°) / detik busur (″)",
        source_reference="Meeus (1998) Ch. 17; FORMULA_CATALOG.md F-14",
    ),
    "DAILY_EVENTS_HORIZON": FormulaEntry(
        formula_id="DAILY_EVENTS_HORIZON",
        formula_name="Kriteria Terbit, Terbenam & Twilight (Daily Motion)",
        category="Daily Motion",
        equation_number="F-11 / Meeus Ch. 15",
        latex_source=(
            r"\cos H_0 = \frac{\sin h_0 - \sin\varphi\sin\delta}{\cos\varphi\cos\delta}" "\n"
            r"h_0 \in \{-0.833^\circ\ (\mathrm{Sunrise}),\ -6^\circ\ (\mathrm{Civil}),\ -12^\circ\ (\mathrm{Nautical}),\ -18^\circ\ (\mathrm{Astro})\}"
        ),
        mathtext_lines=(
            r"\cos H_0 = \frac{\sin h_0 - \sin\varphi\sin\delta}{\cos\varphi\cos\delta}",
            r"h_0 = -0.833^\circ\ (\mathrm{Sunrise}),\ -6^\circ\ (\mathrm{Civil}),\ -12^\circ\ (\mathrm{Naut}),\ -18^\circ\ (\mathrm{Astro})",
        ),
        symbolic_expression="cos(H0) = (sin(h0) - sin(phi)*sin(dec)) / (cos(phi)*cos(dec))",
        plain_text_description="Menentukan sudut jam peristiwa terbit, terbenam, dan fajar/senja astronomis.",
        variable_definitions={
            "H_0": "Setengah busur siang / sudut jam saat melintasi h₀",
            "h_0": "Ambang ketinggian horizon / twilight (°)",
        },
        units="derajat (°)",
        source_reference="Meeus (1998) Ch. 15, p. 101; Explanatory Supplement to the Astronomical Almanac",
    ),
}


def get_formula(formula_id: str) -> Optional[FormulaEntry]:
    return FORMULA_REGISTRY.get(formula_id)


def list_formulas() -> List[FormulaEntry]:
    return list(FORMULA_REGISTRY.values())
