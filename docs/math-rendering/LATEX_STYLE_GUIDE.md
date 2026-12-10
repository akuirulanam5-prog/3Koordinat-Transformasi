# QELHORA — LaTeX & MathText Style Guide

1. **Kebijakan Delimiter**: Simpan sumber LaTeX di registry **tanpa** pembungkus `$...$` luar. `formula_normalizer.py` bertanggung jawab membungkus tepat satu pasang `$...$` untuk Matplotlib MathText.
2. **Operator Tegak**: Gunakan `\sin`, `\cos`, `\tan`, `\arcsin`, `\arccos`, `\mathrm{atan2}`, `\mathrm{mod}` agar operator fungsi tercetak tegak sementara variabel tercetak miring.
3. **Simbol Yunani & Derajat**: Gunakan `\alpha`, `\delta`, `\varphi`, `\lambda`, `\beta`, `\varepsilon`, dan `^\circ` secara konsisten.
4. **Keutuhan Fungsi**: Jangan pernah memecah argumen `atan2(y, x)` ke dua baris atau dua kartu terpisah. Gunakan pemisah klausa *top-level* (`;`) hanya di antara dua persamaan terpisah.
5. **Kompatibilitas Subset MathText (Offline)**: Hindari macro non-MathText (`\operatorname`, `\text`, `\pmod`, `\begin{align}`), atau biarkan `formula_normalizer.py` mengonversinya secara deterministik ke padanan MathText (`\mathrm{...}`, `\mathrm{mod}`).
