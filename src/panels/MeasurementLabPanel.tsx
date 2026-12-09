import React, { useState } from 'react';
import { Bookmark, Crosshair, Ruler, Trash2, X } from 'lucide-react';
import { MathTex } from '@/components/MathTex';
import { formatDms } from '@/core/angles';
import { CELESTIAL_BODY_CATALOG, CelestialBodyId } from '@/core/ephemeris';
import {
  computeFundamentalPlaneAngles,
  computeSmallCircleGeometry,
} from '@/core/spherical-geometry';
import { useAstroStore } from '@/store/useAstroStore';

export const MeasurementLabPanel: React.FC = () => {
  const result = useAstroStore((s) => s.result);
  const measurementPickingActive = useAstroStore((s) => s.measurementPickingActive);
  const pendingPointA = useAstroStore((s) => s.pendingPointA);
  const activeMeasurement = useAstroStore((s) => s.activeMeasurement);
  const savedMeasurements = useAstroStore((s) => s.savedMeasurements);

  const setMeasurementPickingActive = useAstroStore((s) => s.setMeasurementPickingActive);
  const measureBetweenObjects = useAstroStore((s) => s.measureBetweenObjects);
  const saveActiveMeasurement = useAstroStore((s) => s.saveActiveMeasurement);
  const clearActiveMeasurement = useAstroStore((s) => s.clearActiveMeasurement);
  const deleteSavedMeasurement = useAstroStore((s) => s.deleteSavedMeasurement);

  const [objA, setObjA] = useState<CelestialBodyId | 'target'>('Sun');
  const [objB, setObjB] = useState<CelestialBodyId | 'target'>('Moon');
  const [smallCircleLat, setSmallCircleLat] = useState<number>(30);
  const [smallCircleDeltaLon, setSmallCircleDeltaLon] = useState<number>(45);

  const planes = computeFundamentalPlaneAngles(result.matricesToHorizon);
  const scGeom = computeSmallCircleGeometry(smallCircleLat, smallCircleDeltaLon);

  return (
    <div className="panel-scroll">
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Ruler size={13} /> Laboratorium Pengukuran Bola
          </span>
        </div>

        <button
          type="button"
          className={`btn-primary-sm ${measurementPickingActive ? 'is-danger' : ''}`}
          style={{ width: '100%' }}
          onClick={() => setMeasurementPickingActive(!measurementPickingActive)}
        >
          <Crosshair size={13} />
          {measurementPickingActive
            ? pendingPointA
              ? 'Menunggu Klik Titik B (Batal)'
              : 'Menunggu Klik Titik A pada Bola 3D (Batal)'
            : 'Pilih 2 Titik Langsung di Bola 3D'}
        </button>

        <div className="recessed-well" style={{ marginTop: 10 }}>
          <div className="well-label" style={{ marginBottom: 6 }}>
            Ukur Separasi Antar Objek Astronomis
          </div>
          <div className="field-grid-2">
            <select
              className="field-select"
              value={objA}
              onChange={(e) => setObjA(e.target.value as CelestialBodyId | 'target')}
            >
              <option value="target">Objek Target X</option>
              {CELESTIAL_BODY_CATALOG.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.nameId}
                </option>
              ))}
            </select>
            <select
              className="field-select"
              value={objB}
              onChange={(e) => setObjB(e.target.value as CelestialBodyId | 'target')}
            >
              <option value="target">Objek Target X</option>
              {CELESTIAL_BODY_CATALOG.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.nameId}
                </option>
              ))}
            </select>
          </div>
          <button
            type="button"
            className="btn-secondary-sm"
            style={{ width: '100%', marginTop: 8 }}
            onClick={() => measureBetweenObjects(objA, objB)}
          >
            Hitung Separasi Sudut & Tampilkan Busur 3D
          </button>
        </div>
      </section>

      {activeMeasurement && (
        <section className="panel-section">
          <div className="section-header">
            <span className="section-title">
              Hasil: {activeMeasurement.pointA.label} ↔ {activeMeasurement.pointB.label}
            </span>
            <div className="inline-actions">
              <button
                type="button"
                className="btn-ghost-xs"
                title="Simpan pengukuran"
                onClick={saveActiveMeasurement}
              >
                <Bookmark size={12} /> Simpan
              </button>
              <button
                type="button"
                className="btn-ghost-xs"
                title="Hapus busur aktif"
                onClick={clearActiveMeasurement}
              >
                <X size={12} />
              </button>
            </div>
          </div>

          <div className="kv-list">
            <div className="kv-row">
              <span>Separasi Sudut (θ)</span>
              <strong className="mono">
                {activeMeasurement.angularSeparationDeg.toFixed(4)}° ({formatDms(activeMeasurement.angularSeparationDeg, 2)})
              </strong>
            </div>
            <div className="kv-row">
              <span>Radian / Menit Busur</span>
              <span className="mono">
                {activeMeasurement.angularSeparationRad.toFixed(6)} rad · {activeMeasurement.angularSeparationArcmin.toFixed(2)}′
              </span>
            </div>
            <div className="kv-row">
              <span>Dot Product (u · v)</span>
              <span className="mono">{activeMeasurement.dotProduct.toFixed(6)}</span>
            </div>
            <div className="kv-row">
              <span>Cross Norm (||u × v||)</span>
              <span className="mono">{activeMeasurement.crossProductNorm.toFixed(6)}</span>
            </div>
            <div className="kv-row muted">
              <span>ΔAltitude / ΔAzimuth</span>
              <span className="mono">
                {activeMeasurement.deltaAltitudeDeg.toFixed(2)}° / {activeMeasurement.deltaAzimuthDeg.toFixed(2)}°
              </span>
            </div>
            <div className="kv-row muted">
              <span>ΔRA / ΔDec</span>
              <span className="mono">
                {activeMeasurement.deltaRaHours.toFixed(3)}h / {activeMeasurement.deltaDecDeg.toFixed(2)}°
              </span>
            </div>
            <div className="kv-row muted">
              <span>ΔBujur / ΔLintang Ekliptika</span>
              <span className="mono">
                {activeMeasurement.deltaEclLonDeg.toFixed(2)}° / {activeMeasurement.deltaEclLatDeg.toFixed(2)}°
              </span>
            </div>
          </div>

          <div className="formula-box" style={{ marginTop: 8 }}>
            <MathTex latex={activeMeasurement.formulaLatex} displayMode />
          </div>
          <div className="substitution-box">
            <MathTex latex={activeMeasurement.substitutionLatex} displayMode />
          </div>
        </section>
      )}

      {/* Plane Dihedral Angles & Small-Circle Geometry */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">Sudut Antara Bidang Fundamental</span>
        </div>
        <div className="kv-list">
          <div className="kv-row">
            <span>Bidang Horizon ↔ Ekuator Langit</span>
            <strong className="mono">{planes.horizonVsEquatorDeg.toFixed(4)}°</strong>
          </div>
          <div className="kv-row">
            <span>Bidang Ekuator ↔ Ekliptika (ε)</span>
            <strong className="mono">{planes.equatorVsEclipticDeg.toFixed(5)}°</strong>
          </div>
          <div className="kv-row">
            <span>Bidang Horizon ↔ Ekliptika (sesaat)</span>
            <strong className="mono">{planes.horizonVsEclipticDeg.toFixed(4)}°</strong>
          </div>
        </div>
      </section>

      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">Geometri Lingkaran Kecil (Small Circle)</span>
        </div>
        <div className="field-grid-2">
          <label className="field-label">
            Lintang / Deklinasi (°)
            <input
              type="number"
              min={-90}
              max={90}
              className="field-input mono"
              value={smallCircleLat}
              onChange={(e) => setSmallCircleLat(Number(e.target.value))}
            />
          </label>
          <label className="field-label">
            Selisih Bujur Δλ (°)
            <input
              type="number"
              min={0}
              max={360}
              className="field-input mono"
              value={smallCircleDeltaLon}
              onChange={(e) => setSmallCircleDeltaLon(Number(e.target.value))}
            />
          </label>
        </div>
        <div className="kv-list" style={{ marginTop: 6 }}>
          <div className="kv-row">
            <span>Radius lingkaran (cos δ)</span>
            <span className="mono">{scGeom.radiusOnUnitSphere.toFixed(6)} R</span>
          </div>
          <div className="kv-row">
            <span>Panjang busur (Δλ·cos δ)</span>
            <strong className="mono">
              {scGeom.arcLengthDeg.toFixed(4)}° ({scGeom.arcLengthRad.toFixed(5)} rad)
            </strong>
          </div>
        </div>
      </section>

      {savedMeasurements.length > 0 && (
        <section className="panel-section">
          <div className="section-header">
            <span className="section-title">Riwayat Pengukuran ({savedMeasurements.length})</span>
          </div>
          <div className="saved-meas-list">
            {savedMeasurements.map((m) => (
              <div key={m.id} className="saved-meas-item">
                <div>
                  <div className="saved-meas-title">
                    {m.pointA.label} ↔ {m.pointB.label}
                  </div>
                  <div className="saved-meas-val mono">
                    θ = {m.angularSeparationDeg.toFixed(4)}° ({formatDms(m.angularSeparationDeg, 1)})
                  </div>
                </div>
                <button
                  type="button"
                  className="btn-ghost-xs"
                  onClick={() => deleteSavedMeasurement(m.id)}
                  title="Hapus"
                >
                  <Trash2 size={12} />
                </button>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
};
