import React from 'react';
import { Eye, EyeOff, Orbit } from 'lucide-react';
import { CELESTIAL_BODY_CATALOG } from '@/core/ephemeris';
import { useAstroStore } from '@/store/useAstroStore';

export const AstronomicalObjectsPanel: React.FC = () => {
  const bodies = useAstroStore((s) => s.bodies);
  const visibleBodies = useAstroStore((s) => s.visibleBodies);
  const selectedObjectId = useAstroStore((s) => s.selectedObjectId);

  const toggleBodyVisibility = useAstroStore((s) => s.toggleBodyVisibility);
  const setBodyGroupVisibility = useAstroStore((s) => s.setBodyGroupVisibility);
  const setSelectedObjectId = useAstroStore((s) => s.setSelectedObjectId);
  const setRightTab = useAstroStore((s) => s.setRightTab);

  const planetsAllOn = CELESTIAL_BODY_CATALOG.filter(
    (b) => b.category === 'planet' || b.category === 'dwarf_planet',
  ).every((b) => visibleBodies[b.id]);

  return (
    <div className="panel-scroll">
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Orbit size={13} /> Objek Astronomis Tata Surya
          </span>
        </div>

        <div className="action-wrap-row">
          <button
            type="button"
            className={`btn-secondary-xs ${visibleBodies.Sun ? 'is-active' : ''}`}
            onClick={() => setBodyGroupVisibility('sun', !visibleBodies.Sun)}
          >
            Matahari
          </button>
          <button
            type="button"
            className={`btn-secondary-xs ${visibleBodies.Moon ? 'is-active' : ''}`}
            onClick={() => setBodyGroupVisibility('moon', !visibleBodies.Moon)}
          >
            Bulan
          </button>
          <button
            type="button"
            className={`btn-secondary-xs ${planetsAllOn ? 'is-active' : ''}`}
            onClick={() => setBodyGroupVisibility('planets', !planetsAllOn)}
          >
            Planet
          </button>
          <button
            type="button"
            className="btn-secondary-xs"
            onClick={() => setBodyGroupVisibility('all', true)}
          >
            <Eye size={12} /> Semua
          </button>
          <button
            type="button"
            className="btn-secondary-xs"
            onClick={() => setBodyGroupVisibility('all', false)}
          >
            <EyeOff size={12} /> Sembunyikan
          </button>
        </div>

        <p className="scientific-note" style={{ marginTop: 8 }}>
          Posisi dihitung real-time oleh <strong>Astronomy Engine</strong> (VSOP87 / ELP-MPP02 /
          paralaks toposentrik Bulan) dan diproyeksikan ke arah pandang sebenarnya pada bola langit
          satuan. Ukuran marker 3D diperbesar demi keterbacaan visual (bukan skala fisik).
        </p>
      </section>

      <section className="panel-section">
        <div className="body-list">
          {bodies.map((body) => {
            const isVis = Boolean(visibleBodies[body.id]);
            const isSel = selectedObjectId === body.id;
            const aboveHorizon = body.horizon.altitudeDeg >= 0;
            return (
              <div
                key={body.id}
                className={`body-row ${isSel ? 'selected' : ''}`}
              >
                <label className="body-check">
                  <input
                    type="checkbox"
                    checked={isVis}
                    onChange={() => toggleBodyVisibility(body.id)}
                  />
                  <span className="body-swatch" style={{ backgroundColor: body.colorHex }} />
                </label>

                <button
                  type="button"
                  className="body-info-btn"
                  onClick={() => {
                    setSelectedObjectId(body.id);
                    setRightTab('inspector');
                  }}
                >
                  <div className="body-name-line">
                    <span className="body-name">{body.nameId}</span>
                    {body.moonPhase && (
                      <span className="mini-tag">
                        {Math.round(body.moonPhase.illuminatedFraction * 100)}%
                      </span>
                    )}
                    <span className={`horizon-tag ${aboveHorizon ? 'up' : 'down'}`}>
                      {aboveHorizon ? 'Di atas ufuk' : 'Di bawah ufuk'}
                    </span>
                  </div>
                  <div className="body-coords-line mono">
                    h {body.horizon.altitudeDeg.toFixed(1)}° · A {body.horizon.azimuthDeg.toFixed(1)}° · λ{' '}
                    {body.ecliptic.lonDeg.toFixed(1)}°
                  </div>
                </button>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
};
