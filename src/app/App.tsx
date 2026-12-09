import React, { useEffect } from 'react';
import {
  Box,
  Compass,
  Crosshair,
  Download,
  FolderOpen,
  Grid2x2,
  Layers,
  LayoutGrid,
  Link2,
  Moon,
  Orbit,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  RotateCcw,
  Ruler,
  Save,
  Sigma,
  Square,
  Sun,
} from 'lucide-react';
import { openProjectFromDisk, saveProjectToDisk } from '@/features/export/exportService';
import { AstronomicalObjectsPanel } from '@/panels/AstronomicalObjectsPanel';
import { CoordinateInspectorPanel } from '@/panels/CoordinateInspectorPanel';
import { ExportCenterModal } from '@/panels/ExportCenterModal';
import { FormulaInspectorPanel } from '@/panels/FormulaInspectorPanel';
import { InputObserverPanel } from '@/panels/InputObserverPanel';
import { LayerManagerPanel } from '@/panels/LayerManagerPanel';
import { LearningBar } from '@/panels/LearningBar';
import { MeasurementLabPanel } from '@/panels/MeasurementLabPanel';
import {
  LayoutMode,
  ViewportId,
  VisualQuality,
  WorkspaceId,
  useAstroStore,
} from '@/store/useAstroStore';
import { FourViewCanvas } from '@/visualization/FourViewCanvas';
import { FRAME_COLORS } from '@/visualization/celestial-sphere/geometryPrimitives';

export const App: React.FC = () => {
  const workspace = useAstroStore((s) => s.workspace);
  const layoutMode = useAstroStore((s) => s.layoutMode);
  const visibleViewports = useAstroStore((s) => s.visibleViewports);
  const syncCameras = useAstroStore((s) => s.syncCameras);
  const cameraProjection = useAstroStore((s) => s.cameraProjection);
  const quality = useAstroStore((s) => s.quality);
  const theme = useAstroStore((s) => s.theme);
  const leftSidebarOpen = useAstroStore((s) => s.leftSidebarOpen);
  const rightSidebarOpen = useAstroStore((s) => s.rightSidebarOpen);
  const rightTab = useAstroStore((s) => s.rightTab);
  const result = useAstroStore((s) => s.result);
  const statusMessage = useAstroStore((s) => s.statusMessage);
  const timeSimPlaying = useAstroStore((s) => s.timeSimPlaying);
  const timeSimMinutesPerSec = useAstroStore((s) => s.timeSimMinutesPerSec);

  const setWorkspace = useAstroStore((s) => s.setWorkspace);
  const setLayoutMode = useAstroStore((s) => s.setLayoutMode);
  const toggleViewportInLayout = useAstroStore((s) => s.toggleViewportInLayout);
  const setSyncCameras = useAstroStore((s) => s.setSyncCameras);
  const setCameraProjection = useAstroStore((s) => s.setCameraProjection);
  const setQuality = useAstroStore((s) => s.setQuality);
  const requestCameraPreset = useAstroStore((s) => s.requestCameraPreset);
  const setTheme = useAstroStore((s) => s.setTheme);
  const setLeftSidebarOpen = useAstroStore((s) => s.setLeftSidebarOpen);
  const setRightSidebarOpen = useAstroStore((s) => s.setRightSidebarOpen);
  const setRightTab = useAstroStore((s) => s.setRightTab);
  const setExportModalOpen = useAstroStore((s) => s.setExportModalOpen);
  const stepTimeMinutes = useAstroStore((s) => s.stepTimeMinutes);
  const serializeProject = useAstroStore((s) => s.serializeProject);
  const loadProject = useAstroStore((s) => s.loadProject);
  const setStatusMessage = useAstroStore((s) => s.setStatusMessage);

  // Diurnal time simulation loop (10 Hz updates when playing)
  useEffect(() => {
    if (!timeSimPlaying) return;
    const timer = window.setInterval(() => {
      stepTimeMinutes(timeSimMinutesPerSec / 10);
    }, 100);
    return () => window.clearInterval(timer);
  }, [timeSimPlaying, timeSimMinutesPerSec, stepTimeMinutes]);

  // Sync theme attribute on mount
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const handleQuickSaveProject = async () => {
    try {
      const res = await saveProjectToDisk(serializeProject());
      if (res.saved) setStatusMessage(`Proyek disimpan: ${res.pathOrName}`);
    } catch (err) {
      setStatusMessage(`Gagal menyimpan proyek: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const handleQuickOpenProject = async () => {
    try {
      const proj = await openProjectFromDisk();
      if (proj) loadProject(proj);
    } catch (err) {
      setStatusMessage(`Gagal membuka proyek: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  return (
    <div className="app-shell">
      {/* TOP NAVIGATION BAR */}
      <header className="top-nav">
        <div className="nav-group nav-brand">
          <svg
            width="22"
            height="22"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden="true"
            className="brand-svg"
          >
            <circle cx="12" cy="12" r="9.5" stroke={FRAME_COLORS.horizonHex} strokeWidth="1.4" />
            <ellipse
              cx="12"
              cy="12"
              rx="9.5"
              ry="3.6"
              stroke={FRAME_COLORS.equatorialHex}
              strokeWidth="1.3"
              transform="rotate(-18 12 12)"
            />
            <ellipse
              cx="12"
              cy="12"
              rx="9.5"
              ry="4.2"
              stroke={FRAME_COLORS.eclipticHex}
              strokeWidth="1.3"
              transform="rotate(23.4 12 12)"
            />
            <circle cx="16.2" cy="8.2" r="2" fill="#FBBF24" />
          </svg>
          <div className="brand-text">
            <span className="brand-title">Koordinat Bola Langit</span>
            <span className="brand-sub">3D Spherical Astronomy Lab</span>
          </div>
        </div>

        {/* Workspaces */}
        <nav className="nav-group workspace-tabs" aria-label="Workspace">
          {(
            [
              ['transform', 'Transform'],
              ['explore', 'Explore'],
              ['measurement', 'Measurement'],
              ['learning', 'Learning'],
            ] as [WorkspaceId, string][]
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              className={`ws-tab ${workspace === id ? 'active' : ''}`}
              onClick={() => setWorkspace(id)}
            >
              {label}
            </button>
          ))}
        </nav>

        {/* Layout & Camera Controls */}
        <div className="nav-group nav-controls">
          <div className="toolbar-cluster" role="group" aria-label="Tata letak viewport">
            {(
              [
                ['four', '4-View', <Grid2x2 size={13} key="4" />],
                ['three', '3-View', <LayoutGrid size={13} key="3" />],
                ['two', '2-View', <Box size={13} key="2" />],
                ['single', '1-View', <Square size={13} key="1" />],
              ] as [LayoutMode, string, React.ReactNode][]
            ).map(([mode, title, icon]) => (
              <button
                key={mode}
                type="button"
                className={`tb-btn ${layoutMode === mode ? 'active' : ''}`}
                title={`Mode ${title}`}
                onClick={() => setLayoutMode(mode)}
              >
                {icon}
                <span className="tb-label">{title}</span>
              </button>
            ))}
          </div>

          {/* Individual sphere picker chips */}
          <div className="toolbar-cluster sphere-chips" role="group" aria-label="Pilih bola aktif">
            {(
              [
                ['horizon', 'SKH', FRAME_COLORS.horizonHex],
                ['equatorial', 'SKE', FRAME_COLORS.equatorialHex],
                ['ecliptic', 'SKEk', FRAME_COLORS.eclipticHex],
                ['combined', 'Gab.', '#CBD5E1'],
              ] as [ViewportId, string, string][]
            ).map(([vpId, lbl, col]) => {
              const active = visibleViewports.includes(vpId);
              return (
                <button
                  key={vpId}
                  type="button"
                  className={`sphere-chip ${active ? 'active' : ''}`}
                  onClick={() => toggleViewportInLayout(vpId)}
                  title={`Tampilkan/sembunyikan ${vpId}`}
                >
                  <span className="vp-dot-xs" style={{ backgroundColor: col }} />
                  {lbl}
                </button>
              );
            })}
          </div>

          <div className="toolbar-cluster">
            <button
              type="button"
              className={`tb-btn ${syncCameras ? 'active' : ''}`}
              title="Sinkronkan rotasi kamera di semua viewport"
              onClick={() => setSyncCameras(!syncCameras)}
            >
              <Link2 size={13} />
              <span className="tb-label">Sync</span>
            </button>
            <button
              type="button"
              className="tb-btn"
              title="Beralih proyeksi Perspektif / Ortografik"
              onClick={() =>
                setCameraProjection(cameraProjection === 'perspective' ? 'orthographic' : 'perspective')
              }
            >
              <Compass size={13} />
              <span className="tb-label">{cameraProjection === 'perspective' ? 'Persp' : 'Ortho'}</span>
            </button>
            <button
              type="button"
              className="tb-btn"
              title="Reset seluruh kamera"
              onClick={() => requestCameraPreset('all', 'default')}
            >
              <RotateCcw size={13} />
            </button>
            <select
              className="nav-quality-select"
              aria-label="Kualitas grafis"
              title="Pengaturan kualitas rendering (tidak memengaruhi akurasi matematis)"
              value={quality}
              onChange={(e) => setQuality(e.target.value as VisualQuality)}
            >
              <option value="low">Low</option>
              <option value="balanced">Balanced</option>
              <option value="high">High</option>
            </select>
          </div>
        </div>

        {/* Right File, Export, Theme & Sidebar Toggles */}
        <div className="nav-group nav-actions">
          <button
            type="button"
            className="tb-btn"
            title="Simpan sesi proyek (.kbsproj)"
            onClick={handleQuickSaveProject}
          >
            <Save size={13} />
          </button>
          <button
            type="button"
            className="tb-btn"
            title="Buka sesi proyek (.kbsproj)"
            onClick={handleQuickOpenProject}
          >
            <FolderOpen size={13} />
          </button>
          <button
            type="button"
            className="btn-primary-xs"
            onClick={() => setExportModalOpen(true)}
          >
            <Download size={13} /> Ekspor
          </button>
          <button
            type="button"
            className="tb-btn"
            title={theme === 'dark' ? 'Beralih ke Mode Terang' : 'Beralih ke Mode Gelap'}
            onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          >
            {theme === 'dark' ? <Sun size={13} /> : <Moon size={13} />}
          </button>
          <button
            type="button"
            className="tb-btn"
            title={leftSidebarOpen ? 'Sembunyikan panel input' : 'Tampilkan panel input'}
            onClick={() => setLeftSidebarOpen(!leftSidebarOpen)}
          >
            {leftSidebarOpen ? <PanelLeftClose size={14} /> : <PanelLeftOpen size={14} />}
          </button>
          <button
            type="button"
            className="tb-btn"
            title={rightSidebarOpen ? 'Sembunyikan panel inspektor' : 'Tampilkan panel inspektor'}
            onClick={() => setRightSidebarOpen(!rightSidebarOpen)}
          >
            {rightSidebarOpen ? <PanelRightClose size={14} /> : <PanelRightOpen size={14} />}
          </button>
        </div>
      </header>

      {/* MAIN WORKSPACE BODY */}
      <main className="workspace-main">
        {leftSidebarOpen && (
          <aside className="sidebar sidebar-left" aria-label="Panel Input dan Pengamat">
            <InputObserverPanel />
          </aside>
        )}

        <section className="center-stage">
          <LearningBar />
          <FourViewCanvas />
        </section>

        {rightSidebarOpen && (
          <aside className="sidebar sidebar-right" aria-label="Panel Inspektor, Layer, Objek, Rumus dan Ukur">
            <div className="right-tab-bar" role="tablist">
              {(
                [
                  ['inspector', 'Koordinat', <Crosshair size={13} key="i" />],
                  ['layers', 'Layer', <Layers size={13} key="l" />],
                  ['objects', 'Objek', <Orbit size={13} key="o" />],
                  ['formula', 'Rumus', <Sigma size={13} key="f" />],
                  ['measurement', 'Ukur', <Ruler size={13} key="m" />],
                ] as [typeof rightTab, string, React.ReactNode][]
              ).map(([tabId, label, icon]) => (
                <button
                  key={tabId}
                  type="button"
                  role="tab"
                  aria-selected={rightTab === tabId}
                  className={`right-tab-btn ${rightTab === tabId ? 'active' : ''}`}
                  onClick={() => setRightTab(tabId)}
                >
                  {icon}
                  <span>{label}</span>
                </button>
              ))}
            </div>

            <div className="right-tab-content">
              {rightTab === 'inspector' && <CoordinateInspectorPanel />}
              {rightTab === 'layers' && <LayerManagerPanel />}
              {rightTab === 'objects' && <AstronomicalObjectsPanel />}
              {rightTab === 'formula' && <FormulaInspectorPanel />}
              {rightTab === 'measurement' && <MeasurementLabPanel />}
            </div>
          </aside>
        )}
      </main>

      {/* SCIENTIFIC STATUS BAR */}
      <footer className="status-bar">
        <div className="status-left">
          <span className={`status-dot ${result.valid ? 'ok' : 'err'}`} />
          <span className="status-msg">{statusMessage}</span>
        </div>
        <div className="status-right mono">
          <span>Mode: {result.modelMode === 'basic' ? 'Basic' : 'Advanced'}</span>
          <span>JD {result.timeState.jdUtc.toFixed(4)}</span>
          <span>RT Δθ {result.validation.roundTripErrorArcsec.toExponential(1)}″</span>
          <span>Offline Ready</span>
        </div>
      </footer>

      <ExportCenterModal />
    </div>
  );
};
