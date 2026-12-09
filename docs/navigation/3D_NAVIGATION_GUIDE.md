# 3D Navigation Guide — Koordinat Bola Langit v2.1.0

## 1. Komponen Navigasi 3D Interaktif

Setiap viewport bola langit (`Horizon`, `Equatorial`, `Ecliptic`, `Combined`) dilengkapi:

1. **Orientation Cube (Sudut Kanan Atas)**: `vtkAnnotatedCubeActor` + `vtkOrientationMarkerWidget` dengan label sumbu spesifik per sistem koordinat (`+X/-X/+Y/-Y/+Z/-Z` serta arah U/S/B/T/Zen/Nad, Υ/NCP/SCP, NEP/SEP) yang mengikuti rotasi kamera VTK secara real-time. Menu **Kubus** pada header viewport memungkinkan lompatan langsung ke 6 sisi kubus maupun 8 preset astronomis dengan animasi transisi kubik halus.
2. **Orientation Axis Widget (Sudut Kiri Bawah)**: Indikator 3 sumbu `X / Y / Z` dinamis (`plotter.add_axes`) yang selalu menyelaraskan diri dengan kamera aktual.
3. **Trackball Camera & Fixed Pivot**:
   - **Klik Kiri + Drag**: Rotasi trackball mengelilingi pusat bola `(0, 0, 0)`.
   - **Scroll**: Zoom in / Zoom out.
   - **Klik Tengah + Drag**: Pan.
   - **Double-Click**: Mengembalikan titik fokus (`focal_point`) ke pusat bola `(0, 0, 0)`.
4. **Rotation Stability Settings**: `Lock Roll` (default aktif menjaga `view_up = (0,0,1)`), `Free Rotation` (eksplorasi bebas), `3-Ring Rotation Gizmo` (X/Y/Z), dan `Camera Info HUD` (`Az`, `El`, `Roll`, `Dist`, `Proj`).
5. **Independent & Synchronized Camera**: Toggle `Sync Cam` dengan pilihan `Orient+Zoom` atau `Orient Saja` tanpa merusak skala/rasio aspek antar-viewport.
6. **Keyboard Shortcuts**: `Arrow` (rotasi 6°), `Shift+Arrow` (rotasi 20°), `+`/`-` (zoom), `Home`/`R` (reset orientation), `Space` (play/pause simulasi waktu).

## 2. Invariansi Astronomi

Pemutaran kamera hanya mengubah sudut pandang visual VTK dan **tidak pernah mengubah nilai koordinat astronomis** (diverifikasi melalui tes otomatis `test_n1_n2_n5_n6_gui_navigation_optional_target_and_4k_export`).
