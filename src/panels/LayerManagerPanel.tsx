import React from 'react';
import { CheckSquare, Layers, RotateCcw, Save, Square, Upload } from 'lucide-react';
import {
  LayerKey,
  ViewportId,
  resolveEffectiveLayers,
  useAstroStore,
} from '@/store/useAstroStore';
import { FRAME_COLORS } from '@/visualization/celestial-sphere/geometryPrimitives';

interface LayerCategory {
  id: string;
  title: string;
  color: string;
  items: { key: LayerKey; label: string }[];
}

const LAYER_CATEGORIES: readonly LayerCategory[] = [
  {
    id: 'horizon',
    title: 'Horizon Layers (SKH)',
    color: FRAME_COLORS.horizonHex,
    items: [
      { key: 'horizonPlane', label: 'Bidang Horizon (Horizon plane)' },
      { key: 'horizonCircle', label: 'Lingkaran Horizon' },
      { key: 'zenithNadir', label: 'Titik Zenit & Nadir' },
      { key: 'cardinalPoints', label: 'Arah Mata Angin (U, T, S, B)' },
      { key: 'observerMeridian', label: 'Meridian Pengamat' },
      { key: 'verticalCircles', label: 'Lingkaran Vertikal' },
      { key: 'altitudeCircles', label: 'Lingkaran Ketinggian (Almukantarat)' },
      { key: 'azimuthLines', label: 'Busur Azimut' },
      { key: 'localCelestialPoles', label: 'Kutub Langit Lokal (KLU/KLS)' },
    ],
  },
  {
    id: 'equatorial',
    title: 'Equatorial Layers (SKE)',
    color: FRAME_COLORS.equatorialHex,
    items: [
      { key: 'equatorPlane', label: 'Bidang Ekuator Langit' },
      { key: 'equatorCircle', label: 'Lingkaran Ekuator Langit' },
      { key: 'celestialPoles', label: 'Kutub Langit Utara & Selatan' },
      { key: 'declinationCircles', label: 'Lingkaran Deklinasi' },
      { key: 'raLines', label: 'Busur Asensio Rekta (RA)' },
      { key: 'hourCircles', label: 'Lingkaran Jam (Hour circles)' },
      { key: 'vernalEquinox', label: 'Titik Ekuinoks Vernal (Υ)' },
      { key: 'equatorialAxes', label: 'Sumbu Koordinat Ekuatorial' },
    ],
  },
  {
    id: 'ecliptic',
    title: 'Ecliptic Layers (SKEk)',
    color: FRAME_COLORS.eclipticHex,
    items: [
      { key: 'eclipticPlane', label: 'Bidang Ekliptika' },
      { key: 'eclipticCircle', label: 'Lingkaran Ekliptika' },
      { key: 'eclipticPoles', label: 'Kutub Ekliptika (KEU/KES)' },
      { key: 'eclLongitudeCircles', label: 'Meridian Bujur Ekliptika' },
      { key: 'eclLatitudeCircles', label: 'Lingkaran Lintang Ekliptika' },
      { key: 'eclipticAxes', label: 'Sumbu Koordinat Ekliptika' },
      { key: 'obliquityArc', label: 'Busur Kemiringan Ekliptika (ε)' },
    ],
  },
  {
    id: 'advanced',
    title: 'Geometri Lanjutan & Vektor',
    color: FRAME_COLORS.triangleHex,
    items: [
      { key: 'astronomicalTriangle', label: 'Segitiga Bola Astronomis (Z–P–X)' },
      { key: 'transformationVector', label: 'Vektor Objek Target (r)' },
      { key: 'angularArcs', label: 'Busur Sudut Koordinat' },
      { key: 'angleLabels', label: 'Label Sudut & Titik 3D' },
      { key: 'auxiliaryLines', label: 'Lintasan Harian (Diurnal circle)' },
      { key: 'unitVectors', label: 'Vektor Satuan Basis Sumbu' },
      { key: 'greatCircles', label: 'Lingkaran Besar Vertikal Objek' },
      { key: 'smallCircles', label: 'Lingkaran Kecil Ketinggian Objek' },
      { key: 'normalVectors', label: 'Vektor Normal Bidang' },
      { key: 'rotationAxes', label: 'Sumbu Rotasi Transformasi' },
      { key: 'tangentVectors', label: 'Vektor Singgung Gerak Harian' },
    ],
  },
];

export const LayerManagerPanel: React.FC = () => {
  const layers = useAstroStore((s) => s.layers);
  const activeLayerScope = useAstroStore((s) => s.activeLayerScope);
  const perViewportLayers = useAstroStore((s) => s.perViewportLayers);
  const savedLayerConfig = useAstroStore((s) => s.savedLayerConfig);

  const setActiveLayerScope = useAstroStore((s) => s.setActiveLayerScope);
  const toggleLayer = useAstroStore((s) => s.toggleLayer);
  const setCategoryLayers = useAstroStore((s) => s.setCategoryLayers);
  const setAllLayers = useAstroStore((s) => s.setAllLayers);
  const restoreDefaultLayers = useAstroStore((s) => s.restoreDefaultLayers);
  const saveLayerConfiguration = useAstroStore((s) => s.saveLayerConfiguration);
  const loadLayerConfiguration = useAstroStore((s) => s.loadLayerConfiguration);

  const effective =
    activeLayerScope === 'global'
      ? layers
      : resolveEffectiveLayers(layers, perViewportLayers, activeLayerScope);

  return (
    <div className="panel-scroll">
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Layers size={13} /> Layer Manager
          </span>
        </div>

        <label className="field-label">
          Cakupan Visibilitas Layer
          <select
            className="field-select"
            value={activeLayerScope}
            onChange={(e) => setActiveLayerScope(e.target.value as 'global' | ViewportId)}
          >
            <option value="global">Global (Semua 4 Viewport)</option>
            <option value="horizon">Khusus Horizon Sphere</option>
            <option value="equatorial">Khusus Equatorial Sphere</option>
            <option value="ecliptic">Khusus Ecliptic Sphere</option>
            <option value="combined">Khusus Combined Sphere</option>
          </select>
        </label>

        <div className="action-wrap-row" style={{ marginTop: 8 }}>
          <button type="button" className="btn-secondary-xs" onClick={() => setAllLayers(true)}>
            <CheckSquare size={12} /> Semua
          </button>
          <button type="button" className="btn-secondary-xs" onClick={() => setAllLayers(false)}>
            <Square size={12} /> Kosongkan
          </button>
          <button type="button" className="btn-secondary-xs" onClick={restoreDefaultLayers}>
            <RotateCcw size={12} /> Default
          </button>
          <button type="button" className="btn-secondary-xs" onClick={saveLayerConfiguration}>
            <Save size={12} /> Simpan
          </button>
          {savedLayerConfig && (
            <button type="button" className="btn-secondary-xs" onClick={loadLayerConfiguration}>
              <Upload size={12} /> Muat
            </button>
          )}
        </div>
      </section>

      {LAYER_CATEGORIES.map((cat) => {
        const keys = cat.items.map((i) => i.key);
        const allOn = keys.every((k) => effective[k]);
        return (
          <section key={cat.id} className="panel-section">
            <div className="section-header">
              <div className="frame-bar" style={{ marginBottom: 0 }}>
                <span className="vp-dot" style={{ backgroundColor: cat.color }} />
                <span className="frame-bar-title">{cat.title}</span>
              </div>
              <button
                type="button"
                className="btn-ghost-xs"
                onClick={() => setCategoryLayers(keys, !allOn)}
              >
                {allOn ? 'Matikan' : 'Aktifkan'}
              </button>
            </div>

            <div className="layer-checklist">
              {cat.items.map((item) => (
                <label key={item.key} className="check-row">
                  <input
                    type="checkbox"
                    checked={Boolean(effective[item.key])}
                    onChange={() => toggleLayer(item.key)}
                  />
                  <span>{item.label}</span>
                </label>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
};
