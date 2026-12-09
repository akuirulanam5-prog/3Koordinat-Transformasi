import React from 'react';
import { Compass, GraduationCap, Play, RefreshCw } from 'lucide-react';
import { computeFundamentalPlaneAngles } from '@/core/spherical-geometry';
import { useAstroStore } from '@/store/useAstroStore';

export const LearningBar: React.FC = () => {
  const workspace = useAstroStore((s) => s.workspace);
  const sourceSystem = useAstroStore((s) => s.sourceSystem);
  const targetSystem = useAstroStore((s) => s.targetSystem);
  const result = useAstroStore((s) => s.result);
  const observer = useAstroStore((s) => s.observer);
  const triggerTransformAnimation = useAstroStore((s) => s.triggerTransformAnimation);
  const setObserver = useAstroStore((s) => s.setObserver);
  const setTimeSimPlaying = useAstroStore((s) => s.setTimeSimPlaying);
  const timeSimPlaying = useAstroStore((s) => s.timeSimPlaying);

  if (workspace !== 'learning') return null;

  const planes = computeFundamentalPlaneAngles(result.matricesToHorizon);

  return (
    <div className="learning-bar">
      <div className="learning-bar-section">
        <span className="learning-badge">
          <GraduationCap size={13} /> Mode Pembelajaran Interaktif
        </span>
        <button
          type="button"
          className="btn-primary-xs"
          onClick={() => triggerTransformAnimation(sourceSystem, targetSystem)}
        >
          <RefreshCw size={12} /> Animasi Transformasi Basis ({sourceSystem.toUpperCase()} → {targetSystem.toUpperCase()})
        </button>
        <button
          type="button"
          className={`btn-secondary-xs ${timeSimPlaying ? 'is-active' : ''}`}
          onClick={() => setTimeSimPlaying(!timeSimPlaying)}
        >
          <Play size={12} /> {timeSimPlaying ? 'Hentikan Gerak Harian' : 'Simulasi Gerak Semu Harian'}
        </button>
      </div>

      <div className="learning-bar-section">
        <span className="learning-label">Uji Lintang Cepat:</span>
        {[
          ['Ekuator 0°', 0],
          ['Surabaya −7.3°', -7.32],
          ['Lintang 45°N', 45],
          ['Kutub Utara 89°', 89],
        ].map(([lbl, lat]) => (
          <button
            key={String(lbl)}
            type="button"
            className={`btn-ghost-xs ${Math.abs(observer.latitudeDeg - Number(lat)) < 0.5 ? 'is-active' : ''}`}
            onClick={() => setObserver({ latitudeDeg: Number(lat), name: String(lbl) })}
          >
            {lbl}
          </button>
        ))}
        <span className="learning-planes mono">
          <Compass size={12} /> Hor↔Equ {planes.horizonVsEquatorDeg.toFixed(1)}° · Equ↔Ecl{' '}
          {planes.equatorVsEclipticDeg.toFixed(2)}° · Hor↔Ecl {planes.horizonVsEclipticDeg.toFixed(1)}°
        </span>
      </div>
    </div>
  );
};
