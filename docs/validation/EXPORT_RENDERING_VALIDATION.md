# Export Rendering Validation Report — 4K UHD (v2.1.0)

| Kriteria (N2) | Metode Uji | Hasil Terukur | Status |
|---|---|---|---|
| Dimensi PNG Four-View 2×2 | `KBS_FourView_4K_3840x2160.png` (`PIL.Image.size`) | `3840 × 2160 px` (rasio 16:9 tepat, 849 KB) | **PASS** |
| Dimensi PNG Combined Sphere | `KBS_Combined_4K_3840x2160.png` (`PIL.Image.size`) | `3840 × 2160 px` (rasio 16:9 tepat, 763 KB) | **PASS** |
| Proporsi Bola (Zero Ellipse) | Pemeriksaan visual & equal XYZ VTK offscreen render | Bola 100% bulat sempurna tanpa stretching/upscaling | **PASS** |
| Kesesuaian Kamera Viewport | Salinan `position`, `focal_point`, `up`, `parallel_scale` | Identik dengan viewport aktif | **PASS** |
| Alpha Channel Transparan | `capture_highres_viewport(..., transparent=True)` | Shape `(H, W, 4)` RGBA valid | **PASS** |
| Metadata Footer Ilmiah | `build_scientific_footer()` | Mencantumkan lokasi, tanggal, objek, `3840 × 2160 px`; menyembunyikan target saat target nonaktif | **PASS** |
