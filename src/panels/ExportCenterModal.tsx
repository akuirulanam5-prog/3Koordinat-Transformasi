import React, { useState } from 'react';
import {
  Box,
  Download,
  FileCode2,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  Image as ImageIcon,
  Save,
  X,
} from 'lucide-react';
import {
  exportCalculationCsv,
  exportCalculationJson,
  exportCalculationMarkdown,
  exportCalculationPdf,
  exportViewportGlb,
  exportViewportPng,
  openProjectFromDisk,
  saveProjectToDisk,
} from '@/features/export/exportService';
import { ViewportId, useAstroStore } from '@/store/useAstroStore';

const RESOLUTIONS: { label: string; w: number; h: number }[] = [
  { label: 'HD (1280 × 720)', w: 1280, h: 720 },
  { label: 'Full HD (1920 × 1080)', w: 1920, h: 1080 },
  { label: 'QHD (2560 × 1440)', w: 2560, h: 1440 },
];

export const ExportCenterModal: React.FC = () => {
  const open = useAstroStore((s) => s.exportModalOpen);
  const result = useAstroStore((s) => s.result);
  const formulaLevel = useAstroStore((s) => s.formulaLevel);
  const setExportModalOpen = useAstroStore((s) => s.setExportModalOpen);
  const setStatusMessage = useAstroStore((s) => s.setStatusMessage);
  const serializeProject = useAstroStore((s) => s.serializeProject);
  const loadProject = useAstroStore((s) => s.loadProject);

  const [reportLevel, setReportLevel] = useState<1 | 2 | 3>(formulaLevel);
  const [pngTarget, setPngTarget] = useState<ViewportId | 'four_view'>('four_view');
  const [resIdx, setResIdx] = useState<number>(1);
  const [transparentBg, setTransparentBg] = useState<boolean>(false);
  const [glbTarget, setGlbTarget] = useState<ViewportId>('combined');
  const [busy, setBusy] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  if (!open) return null;

  const runAction = async (label: string, fn: () => Promise<{ saved: boolean; pathOrName: string }>) => {
    setBusy(label);
    setFeedback(null);
    try {
      const res = await fn();
      if (res.saved) {
        const msg = `${label} berhasil disimpan: ${res.pathOrName}`;
        setFeedback(msg);
        setStatusMessage(msg);
      } else {
        setFeedback('Penyimpanan dibatalkan.');
      }
    } catch (err) {
      setFeedback(`Gagal: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setBusy(null);
    }
  };

  const handleOpenProject = async () => {
    setBusy('Membuka proyek...');
    try {
      const proj = await openProjectFromDisk();
      if (proj) {
        loadProject(proj);
        setFeedback('Proyek .kbsproj berhasil dimuat.');
      }
    } catch (err) {
      setFeedback(`Gagal memuat proyek: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setBusy(null);
    }
  };

  const selRes = RESOLUTIONS[resIdx];

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Export Center — Laporan, Proyeksi 3D & Proyek"
      onClick={() => setExportModalOpen(false)}
    >
      <div className="modal-sheet" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2 className="modal-title">Export Center & Reproduksibilitas</h2>
            <p className="modal-subtitle">
              Ekspor laporan ilmiah, gambar proyeksi 3D sesuai keadaan viewport aktif, model GLB, dan berkas sesi proyek.
            </p>
          </div>
          <button
            type="button"
            className="vp-icon-btn"
            aria-label="Tutup dialog ekspor"
            onClick={() => setExportModalOpen(false)}
          >
            <X size={16} />
          </button>
        </div>

        <div className="modal-body">
          {/* 1. Calculation Report */}
          <div className="export-group">
            <div className="export-group-title">
              <FileText size={15} /> 1. Laporan Perhitungan Astronomi
            </div>
            <div className="segmented-control" style={{ marginBottom: 10 }}>
              <button
                type="button"
                className={reportLevel === 1 ? 'active' : ''}
                onClick={() => setReportLevel(1)}
              >
                Singkat (Level 1)
              </button>
              <button
                type="button"
                className={reportLevel === 2 ? 'active' : ''}
                onClick={() => setReportLevel(2)}
              >
                Rumus Utama (Level 2)
              </button>
              <button
                type="button"
                className={reportLevel === 3 ? 'active' : ''}
                onClick={() => setReportLevel(3)}
              >
                Lengkap (Level 3)
              </button>
            </div>
            <div className="export-btn-grid">
              <button
                type="button"
                className="btn-primary-sm"
                disabled={Boolean(busy)}
                onClick={() => runAction('Laporan PDF', () => exportCalculationPdf(result, reportLevel))}
              >
                <Download size={13} /> Unduh PDF Ilmiah
              </button>
              <button
                type="button"
                className="btn-secondary-sm"
                disabled={Boolean(busy)}
                onClick={() => runAction('Tabel CSV', () => exportCalculationCsv(result))}
              >
                <FileSpreadsheet size={13} /> Ekspor CSV
              </button>
              <button
                type="button"
                className="btn-secondary-sm"
                disabled={Boolean(busy)}
                onClick={() => runAction('Data JSON', () => exportCalculationJson(result, reportLevel))}
              >
                <FileCode2 size={13} /> Ekspor JSON
              </button>
              <button
                type="button"
                className="btn-secondary-sm"
                disabled={Boolean(busy)}
                onClick={() => runAction('Laporan Markdown', () => exportCalculationMarkdown(result, reportLevel))}
              >
                <FileText size={13} /> Ekspor Markdown
              </button>
            </div>
          </div>

          {/* 2. PNG 3D Projections */}
          <div className="export-group">
            <div className="export-group-title">
              <ImageIcon size={15} /> 2. Proyeksi Gambar Bola Langit 3D (PNG)
            </div>
            <div className="field-grid-2" style={{ marginBottom: 8 }}>
              <label className="field-label">
                Target Viewport
                <select
                  className="field-select"
                  value={pngTarget}
                  onChange={(e) => setPngTarget(e.target.value as ViewportId | 'four_view')}
                >
                  <option value="four_view">Four-View Layout (2 × 2 Lengkap)</option>
                  <option value="horizon">Horizon Sphere (Individual)</option>
                  <option value="equatorial">Equatorial Sphere (Individual)</option>
                  <option value="ecliptic">Ecliptic Sphere (Individual)</option>
                  <option value="combined">Combined Sphere (Gabungan)</option>
                </select>
              </label>
              <label className="field-label">
                Resolusi Ekspor
                <select
                  className="field-select"
                  value={resIdx}
                  onChange={(e) => setResIdx(Number(e.target.value))}
                >
                  {RESOLUTIONS.map((r, i) => (
                    <option key={r.label} value={i}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="export-inline-bottom">
              <label className="check-row">
                <input
                  type="checkbox"
                  checked={transparentBg}
                  onChange={(e) => setTransparentBg(e.target.checked)}
                />
                <span>Latar belakang transparan (Alpha PNG)</span>
              </label>
              <button
                type="button"
                className="btn-primary-sm"
                disabled={Boolean(busy)}
                onClick={() =>
                  runAction(`Proyeksi PNG (${pngTarget})`, () =>
                    exportViewportPng(pngTarget, selRes.w, selRes.h, transparentBg),
                  )
                }
              >
                <ImageIcon size={13} /> Ekspor PNG
              </button>
            </div>
          </div>

          {/* 3. GLB 3D Scene Model */}
          <div className="export-group">
            <div className="export-group-title">
              <Box size={15} /> 3. Model 3D Interaktif (GLB / glTF)
            </div>
            <div className="export-inline-bottom">
              <select
                className="field-select"
                style={{ maxWidth: 260 }}
                value={glbTarget}
                onChange={(e) => setGlbTarget(e.target.value as ViewportId)}
              >
                <option value="combined">Combined Celestial Sphere (.glb)</option>
                <option value="horizon">Horizon Sphere (.glb)</option>
                <option value="equatorial">Equatorial Sphere (.glb)</option>
                <option value="ecliptic">Ecliptic Sphere (.glb)</option>
              </select>
              <button
                type="button"
                className="btn-secondary-sm"
                disabled={Boolean(busy)}
                onClick={() => runAction(`Model 3D GLB (${glbTarget})`, () => exportViewportGlb(glbTarget))}
              >
                <Box size={13} /> Ekspor GLB
              </button>
            </div>
          </div>

          {/* 4. Project Persistence (.kbsproj) */}
          <div className="export-group">
            <div className="export-group-title">
              <Save size={15} /> 4. Reproduksibilitas Sesi Proyek (.kbsproj)
            </div>
            <div className="export-btn-grid">
              <button
                type="button"
                className="btn-secondary-sm"
                disabled={Boolean(busy)}
                onClick={() => runAction('Proyek .kbsproj', () => saveProjectToDisk(serializeProject()))}
              >
                <Save size={13} /> Simpan Proyek (.kbsproj)
              </button>
              <button
                type="button"
                className="btn-secondary-sm"
                disabled={Boolean(busy)}
                onClick={handleOpenProject}
              >
                <FolderOpen size={13} /> Buka Proyek (.kbsproj)
              </button>
            </div>
          </div>

          {(busy || feedback) && (
            <div className="export-feedback mono">
              {busy ? `Memproses ${busy}...` : feedback}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
