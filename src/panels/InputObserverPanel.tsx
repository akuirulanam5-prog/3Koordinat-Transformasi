import React from 'react';
import {
  ArrowLeftRight,
  Clock,
  Copy,
  Globe2,
  Pause,
  Play,
  RotateCcw,
  SlidersHorizontal,
} from 'lucide-react';
import { formatDms, formatHms } from '@/core/angles';
import { CoordinateSystemId, EquatorialFrameEpoch } from '@/core/coordinate-frames';
import {
  EDUCATIONAL_PRESETS,
  LOCATION_PRESETS,
  useAstroStore,
} from '@/store/useAstroStore';

export const InputObserverPanel: React.FC = () => {
  const sourceSystem = useAstroStore((s) => s.sourceSystem);
  const targetSystem = useAstroStore((s) => s.targetSystem);
  const input = useAstroStore((s) => s.input);
  const observer = useAstroStore((s) => s.observer);
  const time = useAstroStore((s) => s.time);
  const modelMode = useAstroStore((s) => s.modelMode);
  const customObliquityDeg = useAstroStore((s) => s.customObliquityDeg);
  const advancedOptions = useAstroStore((s) => s.advancedOptions);
  const angleFormat = useAstroStore((s) => s.angleFormat);
  const result = useAstroStore((s) => s.result);
  const timeSimPlaying = useAstroStore((s) => s.timeSimPlaying);
  const timeSimMinutesPerSec = useAstroStore((s) => s.timeSimMinutesPerSec);

  const setSourceSystem = useAstroStore((s) => s.setSourceSystem);
  const setTargetSystem = useAstroStore((s) => s.setTargetSystem);
  const swapSystems = useAstroStore((s) => s.swapSystems);
  const setInput = useAstroStore((s) => s.setInput);
  const setObserver = useAstroStore((s) => s.setObserver);
  const applyLocationPreset = useAstroStore((s) => s.applyLocationPreset);
  const setTime = useAstroStore((s) => s.setTime);
  const setTimeNow = useAstroStore((s) => s.setTimeNow);
  const stepTimeMinutes = useAstroStore((s) => s.stepTimeMinutes);
  const setModelMode = useAstroStore((s) => s.setModelMode);
  const setCustomObliquityDeg = useAstroStore((s) => s.setCustomObliquityDeg);
  const setAdvancedOptions = useAstroStore((s) => s.setAdvancedOptions);
  const setRefraction = useAstroStore((s) => s.setRefraction);
  const setAngleFormat = useAstroStore((s) => s.setAngleFormat);
  const applyEducationalPreset = useAstroStore((s) => s.applyEducationalPreset);
  const resetDefaults = useAstroStore((s) => s.resetDefaults);
  const setTimeSimPlaying = useAstroStore((s) => s.setTimeSimPlaying);
  const setTimeSimSpeed = useAstroStore((s) => s.setTimeSimSpeed);
  const setStatusMessage = useAstroStore((s) => s.setStatusMessage);

  const copyResultText = async () => {
    const txt = [
      `Koordinat Bola Langit (${sourceSystem.toUpperCase()} -> ${targetSystem.toUpperCase()})`,
      `Horizon: h = ${formatDms(result.horizon.altitudeDeg, 2, true)} (${result.horizon.altitudeDeg.toFixed(4)}°), A = ${
        result.horizon.isAzimuthUndefined ? 'Tidak terdefinisi' : `${formatDms(result.horizon.azimuthDeg, 2)} (${result.horizon.azimuthDeg.toFixed(4)}°)`
      }`,
      `Ekuatorial: α = ${
        result.equatorial.isRaUndefined ? 'Tidak terdefinisi' : `${formatHms(result.equatorial.raDeg, 2)} (${result.equatorial.raDeg.toFixed(4)}°)`
      }, δ = ${formatDms(result.equatorial.decDeg, 2, true)} (${result.equatorial.decDeg.toFixed(4)}°)`,
      `Ekliptika: λ = ${
        result.ecliptic.isLonUndefined ? 'Tidak terdefinisi' : `${formatDms(result.ecliptic.lonDeg, 2)} (${result.ecliptic.lonDeg.toFixed(4)}°)`
      }, β = ${formatDms(result.ecliptic.latDeg, 2, true)} (${result.ecliptic.latDeg.toFixed(4)}°)`,
    ].join('\n');
    try {
      await navigator.clipboard.writeText(txt);
      setStatusMessage('Hasil koordinat 3 sistem disalin ke clipboard.');
    } catch {
      setStatusMessage('Gagal menyalin otomatis; gunakan menu Ekspor.');
    }
  };

  const dateValue = `${String(time.year).padStart(4, '0')}-${String(time.month).padStart(2, '0')}-${String(time.day).padStart(2, '0')}`;
  const timeValue = `${String(time.hour).padStart(2, '0')}:${String(time.minute).padStart(2, '0')}:${String(Math.floor(time.second)).padStart(2, '0')}`;

  return (
    <div className="panel-scroll">
      {/* Section 1: Transformation Controller */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">Transformasi Koordinat</span>
          <div className="inline-actions">
            <button
              type="button"
              className="btn-ghost-xs"
              title="Salin hasil transformasi"
              onClick={copyResultText}
            >
              <Copy size={12} />
            </button>
            <button
              type="button"
              className="btn-ghost-xs"
              title="Reset ke nilai default"
              onClick={resetDefaults}
            >
              <RotateCcw size={12} />
            </button>
          </div>
        </div>

        <label className="field-label">
          Contoh Kasus Pembelajaran
          <select
            className="field-select"
            defaultValue=""
            onChange={(e) => {
              if (e.target.value) applyEducationalPreset(e.target.value);
            }}
          >
            <option value="">Pilih contoh terverifikasi...</option>
            {EDUCATIONAL_PRESETS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </label>

        <div className="transform-pair-row">
          <label className="field-label" style={{ flex: 1 }}>
            Sistem Awal
            <select
              className="field-select"
              value={sourceSystem}
              onChange={(e) => setSourceSystem(e.target.value as CoordinateSystemId)}
            >
              <option value="horizon">Horizon (h, A)</option>
              <option value="equatorial">Ekuatorial (α, δ)</option>
              <option value="ecliptic">Ekliptika (λ, β)</option>
            </select>
          </label>
          <button
            type="button"
            className="btn-swap"
            title="Tukar & balikkan arah transformasi (Swap / Reverse)"
            onClick={swapSystems}
          >
            <ArrowLeftRight size={14} />
          </button>
          <label className="field-label" style={{ flex: 1 }}>
            Sistem Tujuan
            <select
              className="field-select"
              value={targetSystem}
              onChange={(e) => setTargetSystem(e.target.value as CoordinateSystemId)}
            >
              <option value="horizon">Horizon (h, A)</option>
              <option value="equatorial">Ekuatorial (α, δ)</option>
              <option value="ecliptic">Ekliptika (λ, β)</option>
            </select>
          </label>
        </div>

        {/* Dynamic Inputs matching Source System */}
        <div className="recessed-well">
          <div className="well-top-row">
            <span className="well-label">
              Input {sourceSystem === 'horizon' ? 'Horizon (SKH)' : sourceSystem === 'equatorial' ? 'Ekuatorial (SKE)' : 'Ekliptika (SKEk)'}
            </span>
            <div className="segmented-mini">
              <button
                type="button"
                className={angleFormat === 'dms' ? 'active' : ''}
                onClick={() => setAngleFormat('dms')}
              >
                DMS/HMS
              </button>
              <button
                type="button"
                className={angleFormat === 'deg' ? 'active' : ''}
                onClick={() => setAngleFormat('deg')}
              >
                Desimal
              </button>
            </div>
          </div>

          {sourceSystem === 'horizon' && (
            <div className="field-grid-2">
              <label className="field-label">
                Altitude h (°) [−90..90]
                <input
                  type="number"
                  step="0.01"
                  min={-90}
                  max={90}
                  className="field-input mono"
                  value={input.altitudeDeg ?? 0}
                  onChange={(e) => setInput({ altitudeDeg: Number(e.target.value) })}
                />
                <span className="field-hint mono">{formatDms(input.altitudeDeg ?? 0, 1, true)}</span>
              </label>
              <label className="field-label">
                Azimuth A (°) [0..360]
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  max={360}
                  className="field-input mono"
                  value={input.azimuthDeg ?? 0}
                  onChange={(e) => setInput({ azimuthDeg: Number(e.target.value) })}
                />
                <span className="field-hint mono">{formatDms(input.azimuthDeg ?? 0, 1)}</span>
              </label>
            </div>
          )}

          {sourceSystem === 'equatorial' && (
            <div className="field-grid-2">
              <label className="field-label">
                RA α (jam) [0..24]
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  max={24}
                  className="field-input mono"
                  value={input.raHours ?? 0}
                  onChange={(e) => setInput({ raHours: Number(e.target.value) })}
                />
                <span className="field-hint mono">{formatHms((input.raHours ?? 0) * 15, 1)}</span>
              </label>
              <label className="field-label">
                Deklinasi δ (°) [−90..90]
                <input
                  type="number"
                  step="0.01"
                  min={-90}
                  max={90}
                  className="field-input mono"
                  value={input.decDeg ?? 0}
                  onChange={(e) => setInput({ decDeg: Number(e.target.value) })}
                />
                <span className="field-hint mono">{formatDms(input.decDeg ?? 0, 1, true)}</span>
              </label>
            </div>
          )}

          {sourceSystem === 'ecliptic' && (
            <div className="field-grid-2">
              <label className="field-label">
                Bujur λ (°) [0..360]
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  max={360}
                  className="field-input mono"
                  value={input.eclLonDeg ?? 0}
                  onChange={(e) => setInput({ eclLonDeg: Number(e.target.value) })}
                />
                <span className="field-hint mono">{formatDms(input.eclLonDeg ?? 0, 1)}</span>
              </label>
              <label className="field-label">
                Lintang β (°) [−90..90]
                <input
                  type="number"
                  step="0.01"
                  min={-90}
                  max={90}
                  className="field-input mono"
                  value={input.eclLatDeg ?? 0}
                  onChange={(e) => setInput({ eclLatDeg: Number(e.target.value) })}
                />
                <span className="field-hint mono">{formatDms(input.eclLatDeg ?? 0, 1, true)}</span>
              </label>
            </div>
          )}
        </div>

        {!result.valid && (
          <div className="alert-error" role="alert">
            {result.errors.map((err, i) => (
              <div key={i}>{err}</div>
            ))}
          </div>
        )}
      </section>

      {/* Section 2: Observer Parameters */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Globe2 size={13} /> Lokasi Pengamat
          </span>
        </div>

        <label className="field-label">
          Preset Lokasi
          <select
            className="field-select"
            value={LOCATION_PRESETS.find((p) => p.observer.name === observer.name)?.id ?? ''}
            onChange={(e) => {
              if (e.target.value) applyLocationPreset(e.target.value);
            }}
          >
            <option value="">Kustom ({observer.name})</option>
            {LOCATION_PRESETS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.observer.name}
              </option>
            ))}
          </select>
        </label>

        <div className="field-grid-2">
          <label className="field-label">
            Lintang φ (°) [+LU/−LS]
            <input
              type="number"
              step="0.01"
              min={-90}
              max={90}
              className="field-input mono"
              value={observer.latitudeDeg}
              onChange={(e) => setObserver({ latitudeDeg: Number(e.target.value), name: 'Lokasi Kustom' })}
            />
          </label>
          <label className="field-label">
            Bujur λ (°) [+BT/−BB]
            <input
              type="number"
              step="0.01"
              min={-180}
              max={180}
              className="field-input mono"
              value={observer.longitudeDeg}
              onChange={(e) => setObserver({ longitudeDeg: Number(e.target.value), name: 'Lokasi Kustom' })}
            />
          </label>
        </div>

        {/* Interactive Latitude Experiment Slider */}
        <label className="field-label">
          Eksperimen Lintang Pengamat: <span className="mono">{observer.latitudeDeg.toFixed(2)}°</span>
          <input
            type="range"
            min={-89.5}
            max={89.5}
            step={0.5}
            className="range-slider"
            value={observer.latitudeDeg}
            onChange={(e) => setObserver({ latitudeDeg: Number(e.target.value) })}
          />
        </label>

        <div className="field-grid-2">
          <label className="field-label">
            Elevasi (m)
            <input
              type="number"
              step="10"
              min={-500}
              max={9000}
              className="field-input mono"
              value={observer.elevationM}
              onChange={(e) => setObserver({ elevationM: Number(e.target.value) })}
            />
          </label>
          <label className="field-label">
            Zona Waktu (UTC±)
            <input
              type="number"
              step="0.5"
              min={-12}
              max={14}
              className="field-input mono"
              value={observer.timezoneOffsetHours}
              onChange={(e) => setObserver({ timezoneOffsetHours: Number(e.target.value) })}
            />
          </label>
        </div>
      </section>

      {/* Section 3: Observation Time & Diurnal Simulation */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <Clock size={13} /> Waktu Observasi
          </span>
          <button type="button" className="btn-ghost-xs" onClick={setTimeNow}>
            Sekarang
          </button>
        </div>

        <div className="field-grid-2">
          <label className="field-label">
            Tanggal Lokal
            <input
              type="date"
              className="field-input mono"
              value={dateValue}
              onChange={(e) => {
                const [y, m, d] = e.target.value.split('-').map(Number);
                if (y && m && d) setTime({ year: y, month: m, day: d });
              }}
            />
          </label>
          <label className="field-label">
            Jam Lokal (HH:MM:SS)
            <input
              type="time"
              step="1"
              className="field-input mono"
              value={timeValue}
              onChange={(e) => {
                const parts = e.target.value.split(':').map(Number);
                if (parts.length >= 2) {
                  setTime({ hour: parts[0], minute: parts[1], second: parts[2] ?? 0 });
                }
              }}
            />
          </label>
        </div>

        {/* Time simulation strip */}
        <div className="time-sim-bar">
          <button
            type="button"
            className={`btn-secondary-sm ${timeSimPlaying ? 'is-active' : ''}`}
            onClick={() => setTimeSimPlaying(!timeSimPlaying)}
          >
            {timeSimPlaying ? <Pause size={12} /> : <Play size={12} />}
            {timeSimPlaying ? 'Jeda' : 'Simulasi'}
          </button>
          <button type="button" className="btn-ghost-xs" onClick={() => stepTimeMinutes(-60)}>
            −1j
          </button>
          <button type="button" className="btn-ghost-xs" onClick={() => stepTimeMinutes(15)}>
            +15m
          </button>
          <button type="button" className="btn-ghost-xs" onClick={() => stepTimeMinutes(60)}>
            +1j
          </button>
          <select
            className="field-select-mini"
            aria-label="Kecepatan simulasi waktu"
            value={timeSimMinutesPerSec}
            onChange={(e) => setTimeSimSpeed(Number(e.target.value))}
          >
            <option value={5}>5 mnt/dtk</option>
            <option value={15}>15 mnt/dtk</option>
            <option value={60}>1 jam/dtk</option>
            <option value={360}>6 jam/dtk</option>
          </select>
        </div>

        <div className="kv-compact">
          <div>
            <span>UTC</span>
            <strong className="mono">{result.timeState.utcIso.replace('T', ' ').slice(0, 19)}</strong>
          </div>
          <div>
            <span>Julian Date</span>
            <strong className="mono">{result.timeState.jdUtc.toFixed(5)}</strong>
          </div>
          <div>
            <span>GMST</span>
            <strong className="mono">{formatHms(result.timeState.gmstDeg, 1)}</strong>
          </div>
          <div>
            <span>LST Lokal</span>
            <strong className="mono">{formatHms(result.timeState.activeLstDeg, 1)}</strong>
          </div>
        </div>
      </section>

      {/* Section 4: Astronomical Model Mode */}
      <section className="panel-section">
        <div className="section-header">
          <span className="section-title">
            <SlidersHorizontal size={13} /> Model Astronomi
          </span>
        </div>

        <div className="segmented-control">
          <button
            type="button"
            className={modelMode === 'basic' ? 'active' : ''}
            onClick={() => setModelMode('basic')}
          >
            Basic / Edukasi
          </button>
          <button
            type="button"
            className={modelMode === 'advanced' ? 'active' : ''}
            onClick={() => setModelMode('advanced')}
          >
            Advanced / IAU
          </button>
        </div>

        <label className="field-label" style={{ marginTop: 8 }}>
          Obliquity ε (°) — kosongkan untuk otomatis ({result.timeState.obliquityDeg.toFixed(5)}°)
          <input
            type="number"
            step="0.0001"
            min={0}
            max={90}
            placeholder={result.timeState.obliquityDeg.toFixed(6)}
            className="field-input mono"
            value={customObliquityDeg ?? ''}
            onChange={(e) => {
              const raw = e.target.value.trim();
              setCustomObliquityDeg(raw === '' ? null : Number(raw));
            }}
          />
        </label>

        {modelMode === 'advanced' && (
          <div className="recessed-well" style={{ marginTop: 8 }}>
            <label className="field-label">
              Kerangka Ekuatorial Input
              <select
                className="field-select"
                value={advancedOptions.equatorialEpoch}
                onChange={(e) =>
                  setAdvancedOptions({ equatorialEpoch: e.target.value as EquatorialFrameEpoch })
                }
              >
                <option value="true_of_date">True Equator & Equinox of Date (TOD)</option>
                <option value="mean_of_date">Mean Equator & Equinox of Date (MOD)</option>
                <option value="j2000">J2000.0 / ICRS (Presesi + Nutasi)</option>
              </select>
            </label>

            <label className="check-row">
              <input
                type="checkbox"
                checked={advancedOptions.enableAberration}
                onChange={(e) => setAdvancedOptions({ enableAberration: e.target.checked })}
              />
              <span>Aberasi Tahunan (κ = 20,4955″)</span>
            </label>

            <label className="check-row">
              <input
                type="checkbox"
                checked={advancedOptions.refraction.enabled}
                onChange={(e) => setRefraction({ enabled: e.target.checked })}
              />
              <span>Refraksi Atmosfer (Saemundsson/Bennett)</span>
            </label>

            {advancedOptions.refraction.enabled && (
              <div className="field-grid-2" style={{ marginTop: 6 }}>
                <label className="field-label">
                  Tekanan (hPa)
                  <input
                    type="number"
                    className="field-input mono"
                    value={advancedOptions.refraction.pressureHpa}
                    onChange={(e) => setRefraction({ pressureHpa: Number(e.target.value) })}
                  />
                </label>
                <label className="field-label">
                  Suhu (°C)
                  <input
                    type="number"
                    className="field-input mono"
                    value={advancedOptions.refraction.temperatureC}
                    onChange={(e) => setRefraction({ temperatureC: Number(e.target.value) })}
                  />
                </label>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
};
