# Audit Skills Pengembangan — Aplikasi Koordinat Bola Langit

Dokumen ini mencatat seluruh *Agent Skills* lokal dan eksternal (GitHub) yang diaudit, dipilih, dan diterapkan selama pengembangan perangkat lunak desktop astronomi **Koordinat Bola Langit**, beserta tahap penggunaannya dan alasan pemilihan atau pengecualian.

---

## 1. Skills Lokal yang Sudah Tersedia di Workspace (`.agents/skills/`)

| Nama Skill | Lokasi | Status | Tahap Penggunaan | Alasan Pemilihan / Pengecualian |
|---|---|---|---|---|
| `literature-review` | `.agents/skills/literature-review/` | **Digunakan** | Phase 0 (Audit Referensi) | Memberikan metodologi audit sistematis, pencatatan jejak sumber (halaman/bab/persamaan), dan aturan integritas agar tidak mengarang sitasi atau meringkas dokumen tanpa membacanya langsung. |
| `design-slop-main` | `.agents/skills/design-slop-main/` | **Digunakan** | Phase 1, 5, 7 (UI/UX & QA Visual) | Mencegah pola UI generik (*AI slop*): melarang border tebal (`>=2px`) pada kontainer membulat, mencegah *card soup*, mengutamakan *hairline* `1px`, tipografi ilmiah, dan kontras nyata. |
| `ui-ux-pro-max-skill-main` | `.agents/skills/ui-ux-pro-max-skill-main/` | **Digunakan** | Phase 1, 3, 5 (UI/UX & Three.js) | Menyediakan panduan arsitektur antarmuka dan pedoman khusus stack `threejs` (sizing berbasis `clientWidth/clientHeight`, `SRGBColorSpace`, `ACESFilmicToneMapping`, `antialias` pada konstruktor). |
| `better-web-ui-main` | `.agents/skills/better-web-ui-main/` | **Digunakan** | Phase 1, 5 (Frontend Design) | Panduan *Refactoring UI* (hierarki skala abu-abu dahulu, skala token terkontrol, *progressive disclosure*, tanpa warna murni `#000`/`#fff`, aksesibilitas keyboard & kontras). |

### Skills Lokal Lain yang Disebut dalam Mandat tetapi Tidak Ditemukan di Direktori Lokal

Pada saat audit direktori kerja (`c:\Koordinat Bola Langit\.agents\skills`) dan direktori konfigurasi Antigravity (`C:\Users\user\.gemini\antigravity`), folder lokal berikut tidak ditemukan pada sistem berkas lokal:
- `academic-paraphrasing-editor`, `academic-plagiarism-reviewer`, `citation-verification`, `citecheck`, `docx-editor`, `historian`, `humanizer`, `matlak-fiqh-analysis`, `paper-corpus-rag`, `thesis-writing`, `unslop-academic-writing`, `write-critical-literature-review`.

Untuk kebutuhan dokumentasi ilmiah, `scientific-writing` ditambahkan langsung dari repositori resmi `K-Dense-AI/scientific-agent-skills` (lisensi MIT), dan audit referensi PDF dilakukan langsung terhadap keenam buku teks pada folder `Referensi/` menggunakan pembaca teks PDF (`pypdf`) di *isolated virtual environment* (`validation/.venv`).

---

## 2. Skills Tambahan dari GitHub yang Dipilih dan Dipasang di `.agents/skills/`

### A. Three.js Skills (`https://github.com/cesartevisual/threejs-skills` — Lisensi MIT)

| Skill | Tahap Penggunaan | Peran Spesifik |
|---|---|---|
| `threejs-web` | Phase 1, 3 | Integrasi WebGL/Three.js pada aplikasi web/desktop berbasis Vite + React + TypeScript. |
| `threejs-scene` | Phase 3, 5 | Arsitektur **single WebGLRenderer dengan multi-viewport scissor** untuk 4 bola langit, manajemen matriks, `ResizeObserver`, dan teardown bersih. |
| `threejs-geometry` | Phase 3, 4 | Konstruksi lingkaran besar (*great circles*), lingkaran kecil (*small circles*), busur sudut (*angular arcs*), vektor, bidang semi-transparan, dan bola 3D. |
| `threejs-animation` | Phase 5 | Animasi transformasi basis koordinat (*quaternion interpolation*) dan simulasi gerak semu harian secara halus dan terukur. |
| `threejs-interaction` | Phase 3, 5 | `OrbitControls` per viewport, sinkronisasi kamera opsional, raycasting pemilihan benda langit dan titik pengukuran geometris. |
| `threejs-assets` | Phase 4, 6 | Pengelolaan material prosedural benda langit dan ekspor scene 3D ke format `.glb`/`.gltf` melalui `GLTFExporter`. |
| `threejs-accessibility` | Phase 5, 7 | Dukungan kontrol kamera via keyboard, kontras label, dan penghormatan `prefers-reduced-motion`. |
| `threejs-performance` | Phase 3, 7 | Penggunaan ulang geometri/material, manajemen pembuangan (*disposal*), kontrol *pixel ratio*, dan mode kualitas Low/Balanced/High. |
| `threejs-debugging` | Phase 3, 7 | Verifikasi orientasi sumbu, *handedness*, *depth sorting* bidang transparan, dan diagnosa visual. |
| `threejs-testing` | Phase 7 | Pengujian konsistensi pemetaan vektor matematis ke posisi 3D dan uji stabilitas layout/viewport. |

*Skills Three.js yang sengaja tidak dipasang*: `threejs-audio`, `threejs-physics`, `threejs-xr`, `threejs-webgpu`, `threejs-r3f`, `threejs-product-viewer`, `threejs-particles`, `threejs-postprocessing`, `threejs-shaders`, `threejs-lighting`, `threejs-materials`, `threejs-spatial-data`, `threejs-html`, `threejs-deployment` (tidak diperlukan atau berlebihan untuk simulasi bola langit ilmiah yang ringan).

### B. Tauri Skills (`https://github.com/full-stack-skills/tauri-skills` — Lisensi Apache 2.0)

| Skill | Tahap Penggunaan | Peran Spesifik |
|---|---|---|
| `tauri-app-planning` | Phase 1 | Perencanaan arsitektur desktop Tauri 2 (pemisahan frontend React/TS dan backend Rust). |
| `tauri-app-creator` | Phase 1 | Pembuatan konfigurasi proyek desktop Windows yang valid. |
| `tauri-scaffold` | Phase 1 | Struktur `src-tauri/` (Cargo.toml, `tauri.conf.json`, `capabilities/`, `src/lib.rs`, `src/main.rs`). |
| `tauri-config` | Phase 1, 8 | Metadata aplikasi, judul jendela, dimensi optimal (termasuk 1366×768), dan konfigurasi bundler Windows (`.exe` NSIS / `.msi`). |
| `tauri-window` | Phase 1, 8 | Manajemen jendela desktop, fullscreen, dan perilaku UI native. |
| `tauri-ipc` | Phase 1, 6 | Perintah IPC aman antara frontend TypeScript dan backend Rust (simpan/buka proyek `.kbsproj`, ekspor berkas, informasi lingkungan). |
| `tauri-app-file-system` | Phase 6 | Penulisan berkas laporan (PDF/CSV/JSON/MD), proyeksi PNG, model GLB, dan penyimpanan sesi proyek secara lokal. |
| `tauri-app-dialog` | Phase 6 | Dialog native Save/Open Windows dengan fallback browser bila dijalankan dalam mode web dev. |
| `tauri-app-logging` | Phase 1, 7 | Pencatatan log operasional dan pelaporan galat terstruktur. |
| `tauri-security` | Phase 1, 7 | Prinsip *least privilege* pada `capabilities/default.json` dan pembatasan izin Tauri v2. |
| `tauri-build` | Phase 8 | Verifikasi prasyarat build Windows (WebView2, Rust, MSVC Build Tools) dan proses bundling. |

*Skills Tauri yang sengaja tidak dipasang*: `tauri-mobile`, `tauri-app-nfc`, `tauri-app-biometric`, `tauri-app-barcode-scanner`, `tauri-app-haptics`, `tauri-app-geolocation`, `tauri-app-autostart`, `tauri-app-websocket`, `tauri-app-sidecar-nodejs`, `tauri-app-sql`, dll. (tidak relevan dengan aplikasi desktop astronomi offline).

### C. Scientific Agent Skills (`https://github.com/K-Dense-AI/scientific-agent-skills` — Lisensi MIT)

| Skill | Tahap Penggunaan | Peran Spesifik |
|---|---|---|
| `astropy` | Phase 2, 7 | Pembanding numerik independen (`SkyCoord`, `AltAz`, `GeocentricTrueEcliptic`, `EarthLocation`, `Time`) di *isolated venv* `validation/.venv`. |
| `sympy` | Phase 2, 7 | Verifikasi aljabar simbolik ortogonalitas matriks rotasi ($R^\top R = I$, $\det R = +1$) dan kesetaraan persamaan trigonometri bola dengan bentuk vektor. |
| `scientific-visualization` | Phase 3, 6 | Prinsip kejelasan visualisasi ilmiah: skema warna terkontrol dan ramah buta warna, tipografi label, serta tata letak laporan ilmiah. |
| `scientific-writing` | Phase 0, 7, 8 | Penulisan dokumen audit referensi, spesifikasi matematis, laporan validasi ilmiah, dan manual pengguna. |

---

## 3. Catatan Kepatuhan Pengelolaan Skills

1. Seluruh skill terpilih telah diperiksa isi `SKILL.md` dan berkas lisensinya sebelum dipakai.
2. Semua skill proyek disimpan rapi di `.agents/skills/` tanpa mengubah konfigurasi global Antigravity.
3. Tidak ada duplikasi skill yang sudah ada.
4. Environment Python global pengguna (`C:\Users\user\AppData\Local\Programs\Python\Python310`) tidak diubah; seluruh paket validasi (`pypdf`, `sympy`, `astropy`) dipasang di *virtual environment* terisolasi `validation/.venv` dan bukan merupakan dependensi runtime aplikasi.
