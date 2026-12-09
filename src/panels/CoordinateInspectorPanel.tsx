import React from 'react';
import { AlertTriangle, CheckCircle2, Compass, Crosshair } from 'lucide-react';
import { formatDeg, formatDms, formatHms, formatSignedHms } from '@/core/angles';
import { computeFundamentalPlaneAngles, solveAstronomicalTriangle } from '@/core/spherical-geometry';
import { useAstroStore } from '@/store/useAstroStore';
import { FRAME_COLORS } from '@/visualization/celestial-sphere/geometryPrimitives';

export const CoordinateInspectorPanel: React.FC = () => {
  const result = useAstroStore((s) => s.result);
  const bodies = useAstroStore((s) => s.bodies);
  const selectedObjectId = useAstroStore((s) => s.selectedObjectId);
  const angleFormat = useAstroStore((s) => s.angleFormat);
  const setSelectedObjectId = useAstroStore((s) => s.setSelectedObjectId);
  const adoptBodyCoordinatesAsTarget = useAstroStore((s) => s.adoptBodyCoordinatesAsTarget);

  const selectedBody =
    selectedObjectId !== 'target'
      ? bodies.find((b) => b.id === selectedObjectId) ?? null
      : null;

  const hor = selectedBody ? selectedBody.horizon : result.horizon;
  const eq = selectedBody ? selectedBody.equatorial : result.equatorial;
  const ecl = selectedBody ? selectedBody.ecliptic : result.ecliptic;

  const fmtAngle = (deg: number, signed = false) =>
    angleFormat === 'dms' ? formatDms(deg, 2, signed) : formatDeg(deg, 5, signed);

  const planes = computeFundamentalPlaneAngles(result.matricesToHorizon);
  const tri = solveAstronomicalTriangle(result.observer.latitudeDeg, hor, eq);

  return (
    <div className="panel-scroll">
      {/* Object Selector Header */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Crosshair size={13} /> Inspektor Koordinat Tersinkron
          </span>
          {selectedBody && (
            <button
              type="button"
              className="btn-ghost-xs"
              onClick={() => setSelectedObjectId('target')}
            >
              Kembali ke Target X
            </button>
          )}
        </div>

        <div className="inspector-subject-bar">
          <div>
            <div className="subject-name">
              {selectedBody ? `${selectedBody.nameId} (${selectedBody.nameEn})` : 'Objek Target Transformasi (X)'}
            </div>
            <div className="subject-meta">
              {selectedBody
                ? selectedBody.ephemerisModel
                : `Mode ${result.modelMode === 'basic' ? 'Basic / Edukasi' : 'Advanced / IAU'} · ${result.sourceSystem.toUpperCase()} → ${result.targetSystem.toUpperCase()}`}
            </div>
          </div>
          <span className={`status-pill ${result.status === 'singularity' ? 'warn' : 'ok'}`}>
            {result.status === 'singularity' ? (
              <>
                <AlertTriangle size={11} /> Singularitas
              </>
            ) : (
              <>
                <CheckCircle2 size={11} /> Valid
              </>
            )}
          </span>
        </div>

        {selectedBody && (
          <button
            type="button"
            className="btn-primary-sm"
            style={{ width: '100%', marginTop: 8 }}
            onClick={() => adoptBodyCoordinatesAsTarget(selectedBody.id)}
          >
            Muat Koordinat {selectedBody.nameId} ke Mesin Transformasi
          </button>
        )}

        {!selectedBody && result.warnings.length > 0 && (
          <div className="alert-warn" style={{ marginTop: 8 }}>
            {result.warnings.map((w, idx) => (
              <div key={idx}>{w}</div>
            ))}
          </div>
        )}
      </section>

      {/* 1. Horizon Coordinates */}
      <section className="panel-section">
        <div className="frame-bar">
          <span className="vp-dot" style={{ backgroundColor: FRAME_COLORS.horizonHex }} />
          <span className="frame-bar-title">Sistem Koordinat Horizon (SKH)</span>
        </div>
        <div className="kv-list">
          <div className="kv-row">
            <span>Altitude (h)</span>
            <strong className="mono">{fmtAngle(hor.altitudeDeg, true)}</strong>
          </div>
          <div className="kv-row">
            <span>Azimuth (A, dari Utara)</span>
            <strong className="mono">
              {hor.isAzimuthUndefined ? 'Tidak terdefinisi' : fmtAngle(hor.azimuthDeg)}
            </strong>
          </div>
          <div className="kv-row muted">
            <span>Azimuth Selatan (As, Meeus)</span>
            <span className="mono">
              {hor.isAzimuthUndefined ? '—' : `${hor.azimuthSouthDeg.toFixed(3)}°`}
            </span>
          </div>
          {hor.refractionArcmin > 0 && (
            <div className="kv-row muted">
              <span>Refraksi Atmosfer (+Δh)</span>
              <span className="mono">+{hor.refractionArcmin.toFixed(2)}′</span>
            </div>
          )}
        </div>
      </section>

      {/* 2. Equatorial Coordinates */}
      <section className="panel-section">
        <div className="frame-bar">
          <span className="vp-dot" style={{ backgroundColor: FRAME_COLORS.equatorialHex }} />
          <span className="frame-bar-title">Sistem Koordinat Ekuatorial (SKE)</span>
        </div>
        <div className="kv-list">
          <div className="kv-row">
            <span>Asensio Rekta (α)</span>
            <strong className="mono">
              {eq.isRaUndefined
                ? 'Tidak terdefinisi'
                : angleFormat === 'dms'
                  ? formatHms(eq.raDeg, 2)
                  : `${eq.raHours.toFixed(5)}h (${eq.raDeg.toFixed(4)}°)`}
            </strong>
          </div>
          <div className="kv-row">
            <span>Deklinasi (δ)</span>
            <strong className="mono">{fmtAngle(eq.decDeg, true)}</strong>
          </div>
          <div className="kv-row muted">
            <span>Hour Angle (H = LST − α)</span>
            <span className="mono">
              {eq.isRaUndefined ? '—' : `${formatSignedHms(eq.hourAngleSignedHours, 1)} (${eq.hourAngleDeg.toFixed(2)}°)`}
            </span>
          </div>
          <div className="kv-row muted">
            <span>Epoch / Frame</span>
            <span>{eq.epoch}</span>
          </div>
        </div>
      </section>

      {/* 3. Ecliptic Coordinates */}
      <section className="panel-section">
        <div className="frame-bar">
          <span className="vp-dot" style={{ backgroundColor: FRAME_COLORS.eclipticHex }} />
          <span className="frame-bar-title">Sistem Koordinat Ekliptika (SKEk)</span>
        </div>
        <div className="kv-list">
          <div className="kv-row">
            <span>Bujur Ekliptika (λ)</span>
            <strong className="mono">
              {ecl.isLonUndefined ? 'Tidak terdefinisi' : fmtAngle(ecl.lonDeg)}
            </strong>
          </div>
          <div className="kv-row">
            <span>Lintang Ekliptika (β)</span>
            <strong className="mono">{fmtAngle(ecl.latDeg, true)}</strong>
          </div>
          <div className="kv-row muted">
            <span>Obliquity (ε)</span>
            <span className="mono">{ecl.obliquityDeg.toFixed(5)}°</span>
          </div>
        </div>
      </section>

      {/* Extra Physical Metadata when an Astronomical Body is selected */}
      {selectedBody && (
        <section className="panel-section">
          <div className="section-header">
            <span className="section-title">Data Ephemeris & Fisik</span>
          </div>
          <div className="kv-list">
            <div className="kv-row">
              <span>Jarak Geosentrik</span>
              <strong className="mono">
                {selectedBody.distanceAu < 0.01
                  ? `${Math.round(selectedBody.distanceKm).toLocaleString('id-ID')} km`
                  : `${selectedBody.distanceAu.toFixed(5)} AU`}
              </strong>
            </div>
            {selectedBody.apparentMagnitude !== null && (
              <div className="kv-row">
                <span>Magnitudo Tampak</span>
                <strong className="mono">{selectedBody.apparentMagnitude.toFixed(2)} mag</strong>
              </div>
            )}
            {selectedBody.elongationDeg !== null && (
              <div className="kv-row">
                <span>Elongasi Matahari</span>
                <strong className="mono">{selectedBody.elongationDeg.toFixed(2)}°</strong>
              </div>
            )}
            {selectedBody.moonPhase && (
              <>
                <div className="kv-row">
                  <span>Fase Bulan</span>
                  <strong>{selectedBody.moonPhase.phaseNameId}</strong>
                </div>
                <div className="kv-row">
                  <span>Iluminasi / Sudut Fase</span>
                  <strong className="mono">
                    {(selectedBody.moonPhase.illuminatedFraction * 100).toFixed(1)}% ({selectedBody.moonPhase.phaseAngleDeg.toFixed(1)}°)
                  </strong>
                </div>
              </>
            )}
            <div className="kv-row muted">
              <span>Kerangka Asal</span>
              <span>{selectedBody.originFrame}</span>
            </div>
          </div>
        </section>
      )}

      {/* Spherical Triangle & Plane Dihedral Angles */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Compass size={13} /> Geometri Bola & Bidang
          </span>
        </div>
        <div className="kv-list">
          <div className="kv-row">
            <span>Segitiga Z–P–X: sisi Z–P (90°−|φ|)</span>
            <span className="mono">{tri.coLatitudeDeg.toFixed(3)}°</span>
          </div>
          <div className="kv-row">
            <span>Sisi Z–X (jarak zenit 90°−h)</span>
            <span className="mono">{tri.zenithDistanceDeg.toFixed(3)}°</span>
          </div>
          <div className="kv-row">
            <span>Sisi P–X (jarak kutub {tri.elevatedPole})</span>
            <span className="mono">{tri.polarDistanceDeg.toFixed(3)}°</span>
          </div>
          <div className="kv-row muted">
            <span>Sudut Horizon ↔ Ekuator</span>
            <span className="mono">{planes.horizonVsEquatorDeg.toFixed(3)}°</span>
          </div>
          <div className="kv-row muted">
            <span>Sudut Ekuator ↔ Ekliptika (ε)</span>
            <span className="mono">{planes.equatorVsEclipticDeg.toFixed(4)}°</span>
          </div>
          <div className="kv-row muted">
            <span>Sudut Horizon ↔ Ekliptika</span>
            <span className="mono">{planes.horizonVsEclipticDeg.toFixed(3)}°</span>
          </div>
          <div className="kv-row muted">
            <span>Galat Round-Trip</span>
            <span className="mono">{result.validation.roundTripErrorArcsec.toExponential(2)}″</span>
          </div>
        </div>
      </section>
    </div>
  );
};
