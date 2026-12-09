import { describe, expect, it } from 'vitest';
import {
  buildCsvReport,
  buildMarkdownReport,
  buildPdfReportBytes,
} from '@/features/export/exportService';
import { transformCoordinates } from '@/core/transformations';
import { useAstroStore } from '@/store/useAstroStore';

describe('Export Center & Project Reproducibility Tests', () => {
  const sampleResult = transformCoordinates({
    sourceSystem: 'equatorial',
    targetSystem: 'horizon',
    input: { raHours: 16.517386, decDeg: -26.489361 },
    observer: {
      name: 'Surabaya',
      latitudeDeg: -7.321833,
      longitudeDeg: 112.733642,
      elevationM: 10,
      timezoneOffsetHours: 7,
    },
    time: { year: 2026, month: 11, day: 10, hour: 8, minute: 0, second: 0, timezoneOffsetHours: 7 },
    modelMode: 'basic',
    advancedOptions: {
      equatorialEpoch: 'true_of_date',
      enableAberration: false,
      refraction: { enabled: false, pressureHpa: 1010, temperatureC: 10 },
    },
  });

  it('generates valid PDF binary bytes for Levels 1, 2, and 3', () => {
    for (const lvl of [1, 2, 3] as const) {
      const bytes = buildPdfReportBytes(sampleResult, lvl);
      expect(bytes.byteLength).toBeGreaterThan(2000);
      const header = new TextDecoder().decode(bytes.slice(0, 5));
      expect(header).toBe('%PDF-');
    }
    const len1 = buildPdfReportBytes(sampleResult, 1).byteLength;
    const len3 = buildPdfReportBytes(sampleResult, 3).byteLength;
    expect(len3).toBeGreaterThan(len1);
  });

  it('generates structured CSV and Markdown calculation reports', () => {
    const csv = buildCsvReport(sampleResult);
    expect(csv).toContain('HorizonAltitudeDeg');
    expect(csv).toContain('RoundTripErrorArcsec');

    const md = buildMarkdownReport(sampleResult, 3);
    expect(md).toContain('# Laporan Perhitungan Transformasi Koordinat Bola Langit');
    expect(md).toContain('Matriks Transformasi');
  });

  it('serializes and restores .kbsproj session state cleanly', () => {
    const store = useAstroStore.getState();
    store.setLayoutMode('two');
    store.setFormulaLevel(3);
    store.setModelMode('advanced');
    const saved = useAstroStore.getState().serializeProject();

    store.resetDefaults();
    store.setLayoutMode('four');
    store.setFormulaLevel(1);
    expect(useAstroStore.getState().layoutMode).toBe('four');

    store.loadProject(saved);
    expect(useAstroStore.getState().layoutMode).toBe('two');
    expect(useAstroStore.getState().formulaLevel).toBe(3);
    expect(useAstroStore.getState().modelMode).toBe('advanced');
    // Restore clean default state
    store.resetDefaults();
    store.setLayoutMode('four');
    store.setFormulaLevel(2);
  });
});
