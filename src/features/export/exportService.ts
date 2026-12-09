/**
 * Export Center Service:
 * - Scientific PDF Calculation Report (jsPDF, all 16 mandated sections, respects Level 1/2/3 depth)
 * - CSV Calculation Table Export
 * - JSON Structured Data Export
 * - Markdown Scientific Report Export
 * - PNG 3D Projections (Horizon / Equatorial / Ecliptic / Combined / Four-View, custom resolution & alpha)
 * - GLB 3D Model Export (via Three.js GLTFExporter)
 * - Project Persistence (`.kbsproj` save & open)
 */

import { jsPDF } from 'jspdf';
import { formatDms, formatHms } from '@/core/angles';
import { TransformationResult } from '@/core/transformations';
import { ProjectFileSchema, ViewportId } from '@/store/useAstroStore';
import {
  openTextFile,
  saveBinaryFile,
  saveTextFile,
} from '@/services/desktopBridge';
import { getViewportExportBridge } from '@/visualization/FourViewCanvas';

export const APP_VERSION = '1.0.0';

function sanitizeFileStamp(): string {
  return new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
}

export function buildMarkdownReport(
  result: TransformationResult,
  depthLevel: 1 | 2 | 3,
): string {
  const filteredSteps = result.trace.filter((s) => s.level <= depthLevel);
  const lines: string[] = [
    '# Laporan Perhitungan Transformasi Koordinat Bola Langit',
    '',
    `- **Aplikasi**: Koordinat Bola Langit v${APP_VERSION}`,
    `- **Waktu Ekspor**: ${new Date().toISOString()}`,
    `- **Mode Astronomi**: ${result.modelMode === 'basic' ? 'Basic / Educational' : 'Advanced / Astronomical'}`,
    `- **Jalur Transformasi**: ${result.sourceSystem.toUpperCase()} -> ${result.targetSystem.toUpperCase()}`,
    `- **Status**: ${result.status.toUpperCase()}`,
    '',
    '## 1. Parameter Pengamat & Waktu Observasi',
    '',
    `| Parameter | Nilai |`,
    `|---|---|`,
    `| Lokasi | ${result.observer.name} |`,
    `| Lintang (φ) | ${result.observer.latitudeDeg.toFixed(6)}° (${formatDms(result.observer.latitudeDeg, 2, true)}) |`,
    `| Bujur (λ_E) | ${result.observer.longitudeDeg.toFixed(6)}° (${formatDms(result.observer.longitudeDeg, 2, true)}) |`,
    `| Elevasi | ${result.observer.elevationM} m |`,
    `| Waktu UTC | ${result.timeState.utcIso} |`,
    `| Julian Date (JD) | ${result.timeState.jdUtc.toFixed(6)} |`,
    `| GMST | ${formatHms(result.timeState.gmstDeg, 2)} (${result.timeState.gmstDeg.toFixed(4)}°) |`,
    `| LST Aktif | ${formatHms(result.timeState.activeLstDeg, 2)} (${result.timeState.activeLstDeg.toFixed(4)}°) |`,
    `| Obliquity (ε) | ${result.timeState.obliquityDeg.toFixed(6)}° (${formatDms(result.timeState.obliquityDeg, 2)}) |`,
    '',
    '## 2. Hasil Koordinat Tersinkron (Tiga Sistem)',
    '',
    `| Sistem | Koordinat 1 | Koordinat 2 | Catatan |`,
    `|---|---|---|---|`,
    `| **Horizon (SKH)** | h = ${result.horizon.altitudeDeg.toFixed(5)}° (${formatDms(result.horizon.altitudeDeg, 2, true)}) | A = ${result.horizon.isAzimuthUndefined ? 'Tidak terdefinisi' : `${result.horizon.azimuthDeg.toFixed(5)}° (${formatDms(result.horizon.azimuthDeg, 2)})`} | As = ${result.horizon.azimuthSouthDeg.toFixed(3)}° |`,
    `| **Ekuatorial (SKE)** | α = ${result.equatorial.isRaUndefined ? 'Tidak terdefinisi' : `${formatHms(result.equatorial.raDeg, 2)} (${result.equatorial.raDeg.toFixed(5)}°)`} | δ = ${result.equatorial.decDeg.toFixed(5)}° (${formatDms(result.equatorial.decDeg, 2, true)}) | H = ${formatHms(result.equatorial.hourAngleDeg, 2)} |`,
    `| **Ekliptika (SKEk)** | λ = ${result.ecliptic.isLonUndefined ? 'Tidak terdefinisi' : `${result.ecliptic.lonDeg.toFixed(5)}° (${formatDms(result.ecliptic.lonDeg, 2)})`} | β = ${result.ecliptic.latDeg.toFixed(5)}° (${formatDms(result.ecliptic.latDeg, 2, true)}) | ${result.ecliptic.equinoxLabel} |`,
    '',
    `## 3. Langkah & Rumus Perhitungan (Kedalaman Level ${depthLevel})`,
    '',
  ];

  for (const step of filteredSteps) {
    lines.push(`### ${step.title}`);
    lines.push(`- **Operasi**: ${step.operation}`);
    lines.push(`- **Rumus (LaTeX)**: \`${step.equationLatex}\``);
    if (step.substitutionLatex) {
      lines.push(`- **Substitusi**: \`${step.substitutionLatex}\``);
    }
    lines.push(`- **Keluaran**: ${step.outputValue} (${step.unit})`);
    lines.push(`- **Penjelasan**: ${step.explanation}`);
    if (step.sourceReference) {
      lines.push(`- **Sumber**: ${step.sourceReference}`);
    }
    lines.push('');
  }

  lines.push('## 4. Matriks Transformasi & Validasi Numerik');
  lines.push('');
  lines.push('```text');
  for (const row of result.transformationMatrix) {
    lines.push(`[ ${row.map((v) => v.toFixed(8).padStart(12)).join('  ')} ]`);
  }
  lines.push('```');
  lines.push(`- **Galat Round-Trip**: ${result.validation.roundTripErrorArcsec.toExponential(3)} arcsec`);
  lines.push(`- **Galat Ortogonalitas Matriks ||M^T M - I||**: ${result.validation.matrixOrthogonalityError.toExponential(3)}`);
  lines.push('');
  lines.push('## 5. Asumsi & Referensi Algoritma');
  lines.push('');
  for (const a of result.assumptionsSummary) lines.push(`- ${a}`);
  lines.push('');
  for (const r of result.algorithmReferences) lines.push(`- ${r}`);

  return lines.join('\n');
}

export function buildCsvReport(result: TransformationResult): string {
  const rows: [string, string, string][] = [
    ['AppVersion', `Koordinat Bola Langit ${APP_VERSION}`, ''],
    ['ModelMode', result.modelMode, ''],
    ['SourceSystem', result.sourceSystem, ''],
    ['TargetSystem', result.targetSystem, ''],
    ['Status', result.status, ''],
    ['ObserverName', result.observer.name, ''],
    ['ObserverLatitudeDeg', result.observer.latitudeDeg.toFixed(6), 'deg'],
    ['ObserverLongitudeEastDeg', result.observer.longitudeDeg.toFixed(6), 'deg'],
    ['ObserverElevationM', String(result.observer.elevationM), 'm'],
    ['TimeUTC', result.timeState.utcIso, 'ISO8601'],
    ['JulianDateUTC', result.timeState.jdUtc.toFixed(6), 'days'],
    ['GMSTDeg', result.timeState.gmstDeg.toFixed(6), 'deg'],
    ['ActiveLSTDeg', result.timeState.activeLstDeg.toFixed(6), 'deg'],
    ['ObliquityDeg', result.timeState.obliquityDeg.toFixed(6), 'deg'],
    ['HorizonAltitudeDeg', result.horizon.altitudeDeg.toFixed(6), 'deg'],
    ['HorizonAzimuthNorthDeg', result.horizon.isAzimuthUndefined ? 'UNDEFINED' : result.horizon.azimuthDeg.toFixed(6), 'deg'],
    ['EquatorialRAHours', result.equatorial.isRaUndefined ? 'UNDEFINED' : result.equatorial.raHours.toFixed(6), 'hours'],
    ['EquatorialRADeg', result.equatorial.isRaUndefined ? 'UNDEFINED' : result.equatorial.raDeg.toFixed(6), 'deg'],
    ['EquatorialDecDeg', result.equatorial.decDeg.toFixed(6), 'deg'],
    ['EquatorialHourAngleHours', result.equatorial.isRaUndefined ? 'UNDEFINED' : result.equatorial.hourAngleHours.toFixed(6), 'hours'],
    ['EclipticLonDeg', result.ecliptic.isLonUndefined ? 'UNDEFINED' : result.ecliptic.lonDeg.toFixed(6), 'deg'],
    ['EclipticLatDeg', result.ecliptic.latDeg.toFixed(6), 'deg'],
    ['RoundTripErrorArcsec', result.validation.roundTripErrorArcsec.toExponential(4), 'arcsec'],
    ['MatrixOrthogonalityError', result.validation.matrixOrthogonalityError.toExponential(4), 'unitless'],
  ];

  const esc = (v: string) => `"${v.replace(/"/g, '""')}"`;
  return ['Parameter,Value,Unit', ...rows.map((r) => r.map(esc).join(','))].join('\n');
}

export function buildPdfReportBytes(
  result: TransformationResult,
  depthLevel: 1 | 2 | 3,
): Uint8Array {
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
  const margin = 15;
  const pageW = doc.internal.pageSize.getWidth();
  const maxW = pageW - margin * 2;
  let y = 16;

  const ensureSpace = (neededMm: number) => {
    if (y + neededMm > 282) {
      doc.addPage();
      y = 16;
    }
  };

  const sectionHeading = (title: string) => {
    ensureSpace(12);
    y += 3;
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(11);
    doc.setTextColor(15, 35, 66);
    doc.text(title, margin, y);
    y += 1.5;
    doc.setDrawColor(74, 158, 255);
    doc.setLineWidth(0.35);
    doc.line(margin, y, pageW - margin, y);
    y += 5;
  };

  const addBodyLine = (label: string, value: string) => {
    ensureSpace(6);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(8.8);
    doc.setTextColor(30, 41, 59);
    doc.text(`${label}:`, margin, y);
    doc.setFont('helvetica', 'normal');
    doc.setTextColor(51, 65, 85);
    const wrapped = doc.splitTextToSize(value, maxW - 44);
    doc.text(wrapped, margin + 44, y);
    y += Math.max(4.8, wrapped.length * 4.2);
  };

  // Header Banner
  doc.setFillColor(12, 18, 30);
  doc.rect(0, 0, pageW, 24, 'F');
  doc.setTextColor(241, 245, 249);
  doc.setFont('helvetica', 'bold');
  doc.setFontSize(14);
  doc.text('KOORDINAT BOLA LANGIT — LAPORAN PERHITUNGAN ASTRONOMI', margin, 11);
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(8.5);
  doc.setTextColor(148, 163, 184);
  doc.text(
    `Versi ${APP_VERSION} · Mode: ${result.modelMode.toUpperCase()} · Kedalaman Laporan: Level ${depthLevel} · Diekspor: ${new Date().toISOString()}`,
    margin,
    17.5,
  );
  y = 31;

  // 1. Metadata & Observer
  sectionHeading('1. Identitas Perhitungan, Waktu & Lokasi Pengamat');
  addBodyLine('Jalur Transformasi', `${result.sourceSystem.toUpperCase()} -> ${result.targetSystem.toUpperCase()} (Status: ${result.status.toUpperCase()})`);
  addBodyLine('Lokasi Pengamat', `${result.observer.name} (Elevasi ${result.observer.elevationM} m)`);
  addBodyLine('Lintang / Bujur', `phi = ${result.observer.latitudeDeg.toFixed(6)} deg (${formatDms(result.observer.latitudeDeg, 2, true)}), lambda_E = ${result.observer.longitudeDeg.toFixed(6)} deg`);
  addBodyLine('Waktu UTC & JD', `${result.timeState.utcIso}  |  JD = ${result.timeState.jdUtc.toFixed(6)}  |  JDE = ${result.timeState.jdeTt.toFixed(6)}`);
  addBodyLine('Waktu Sideris', `GMST = ${formatHms(result.timeState.gmstDeg, 2)}  |  LST Aktif = ${formatHms(result.timeState.activeLstDeg, 2)} (${result.timeState.activeLstDeg.toFixed(4)} deg)`);
  addBodyLine('Obliquity (eps)', `${result.timeState.obliquityDeg.toFixed(6)} deg (${formatDms(result.timeState.obliquityDeg, 2)})`);

  // 2. Synchronized 3-Frame Results
  sectionHeading('2. Hasil Koordinat Tersinkron pada Tiga Sistem');
  addBodyLine(
    'Horizon (SKH)',
    `Altitude h = ${result.horizon.altitudeDeg.toFixed(5)} deg (${formatDms(result.horizon.altitudeDeg, 2, true)}) | Azimuth A = ${
      result.horizon.isAzimuthUndefined ? 'TIDAK TERDEFINISI' : `${result.horizon.azimuthDeg.toFixed(5)} deg (${formatDms(result.horizon.azimuthDeg, 2)})`
    }`,
  );
  addBodyLine(
    'Ekuatorial (SKE)',
    `RA alpha = ${
      result.equatorial.isRaUndefined ? 'TIDAK TERDEFINISI' : `${formatHms(result.equatorial.raDeg, 2)} (${result.equatorial.raDeg.toFixed(5)} deg)`
    } | Dec delta = ${result.equatorial.decDeg.toFixed(5)} deg (${formatDms(result.equatorial.decDeg, 2, true)}) | HA = ${formatHms(result.equatorial.hourAngleDeg, 2)}`,
  );
  addBodyLine(
    'Ekliptika (SKEk)',
    `Lon lambda = ${
      result.ecliptic.isLonUndefined ? 'TIDAK TERDEFINISI' : `${result.ecliptic.lonDeg.toFixed(5)} deg (${formatDms(result.ecliptic.lonDeg, 2)})`
    } | Lat beta = ${result.ecliptic.latDeg.toFixed(5)} deg (${formatDms(result.ecliptic.latDeg, 2, true)})`,
  );

  // 3. Calculation Steps
  sectionHeading(`3. Rumus, Substitusi & Langkah Perhitungan (Level ${depthLevel})`);
  const steps = result.trace.filter((s) => s.level <= depthLevel);
  for (const step of steps) {
    ensureSpace(20);
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(9.2);
    doc.setTextColor(15, 23, 42);
    doc.text(`[L${step.level}] ${step.title}`, margin, y);
    y += 4.4;

    doc.setFont('courier', 'normal');
    doc.setFontSize(7.8);
    doc.setTextColor(30, 58, 138);
    const eqLines = doc.splitTextToSize(`Rumus: ${step.equationLatex}`, maxW - 4);
    doc.text(eqLines, margin + 2, y);
    y += eqLines.length * 3.6 + 1;

    if (step.substitutionLatex && depthLevel >= 2) {
      doc.setTextColor(15, 118, 110);
      const subLines = doc.splitTextToSize(`Substitusi: ${step.substitutionLatex}`, maxW - 4);
      doc.text(subLines, margin + 2, y);
      y += subLines.length * 3.6 + 1;
    }

    doc.setFont('helvetica', 'normal');
    doc.setFontSize(8.3);
    doc.setTextColor(51, 65, 85);
    const outLines = doc.splitTextToSize(`Hasil: ${step.outputValue} (${step.unit}) — ${step.explanation}`, maxW - 4);
    doc.text(outLines, margin + 2, y);
    y += outLines.length * 3.9 + 2;
  }

  // 4. Matrix & Validation
  sectionHeading('4. Matriks Rotasi, Vektor Satuan & Validasi Numerik');
  doc.setFont('courier', 'normal');
  doc.setFontSize(8.2);
  doc.setTextColor(15, 23, 42);
  for (const row of result.transformationMatrix) {
    ensureSpace(5);
    doc.text(`[ ${row.map((v) => v.toFixed(7).padStart(11)).join('  ')} ]`, margin + 4, y);
    y += 4.2;
  }
  y += 2;
  addBodyLine('Vektor Horizon', `[${result.vectors.horizon.map((v) => v.toFixed(6)).join(', ')}]`);
  addBodyLine('Vektor Ekuatorial', `[${result.vectors.equatorial.map((v) => v.toFixed(6)).join(', ')}]`);
  addBodyLine('Vektor Ekliptika', `[${result.vectors.ecliptic.map((v) => v.toFixed(6)).join(', ')}]`);
  addBodyLine(
    'Validasi Numerik',
    `Round-trip error = ${result.validation.roundTripErrorArcsec.toExponential(3)} arcsec | Ortogonalitas ||M^T M - I|| = ${result.validation.matrixOrthogonalityError.toExponential(3)}`,
  );

  // 5. Assumptions & References
  sectionHeading('5. Asumsi Ilmiah & Referensi Algoritma');
  doc.setFont('helvetica', 'normal');
  doc.setFontSize(8.2);
  doc.setTextColor(51, 65, 85);
  for (const item of [...result.assumptionsSummary, ...result.algorithmReferences]) {
    ensureSpace(6);
    const wrapped = doc.splitTextToSize(`• ${item}`, maxW);
    doc.text(wrapped, margin, y);
    y += wrapped.length * 3.8 + 0.8;
  }

  const ab = doc.output('arraybuffer');
  return new Uint8Array(ab);
}

export async function exportCalculationPdf(result: TransformationResult, depthLevel: 1 | 2 | 3) {
  const bytes = buildPdfReportBytes(result, depthLevel);
  return saveBinaryFile(
    `koordinat-bola-langit-laporan-L${depthLevel}-${sanitizeFileStamp()}.pdf`,
    bytes,
    'application/pdf',
    { name: 'PDF Document', extensions: ['pdf'] },
  );
}

export async function exportCalculationCsv(result: TransformationResult) {
  const csv = buildCsvReport(result);
  return saveTextFile(
    `koordinat-bola-langit-${sanitizeFileStamp()}.csv`,
    csv,
    'text/csv;charset=utf-8',
    { name: 'CSV Table', extensions: ['csv'] },
  );
}

export async function exportCalculationJson(result: TransformationResult, depthLevel: 1 | 2 | 3) {
  const payload = {
    app: 'Koordinat Bola Langit',
    version: APP_VERSION,
    exportedAtIso: new Date().toISOString(),
    formulaDepthLevel: depthLevel,
    ...result,
    trace: result.trace.filter((s) => s.level <= depthLevel),
  };
  return saveTextFile(
    `koordinat-bola-langit-${sanitizeFileStamp()}.json`,
    JSON.stringify(payload, null, 2),
    'application/json;charset=utf-8',
    { name: 'JSON Data', extensions: ['json'] },
  );
}

export async function exportCalculationMarkdown(result: TransformationResult, depthLevel: 1 | 2 | 3) {
  const md = buildMarkdownReport(result, depthLevel);
  return saveTextFile(
    `koordinat-bola-langit-laporan-${sanitizeFileStamp()}.md`,
    md,
    'text/markdown;charset=utf-8',
    { name: 'Markdown Report', extensions: ['md', 'txt'] },
  );
}

export async function exportViewportPng(
  target: ViewportId | 'four_view',
  width: number,
  height: number,
  transparentBg: boolean,
) {
  const bridge = getViewportExportBridge();
  if (!bridge) throw new Error('Viewport 3D belum terinisialisasi.');
  const dataUrl = bridge.capturePngDataUrl(target, width, height, transparentBg);
  if (!dataUrl) throw new Error('Gagal merender proyeksi PNG.');
  const base64 = dataUrl.split(',')[1];
  const binStr = atob(base64);
  const bytes = new Uint8Array(binStr.length);
  for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
  return saveBinaryFile(
    `bola-langit-${target}-${width}x${height}-${sanitizeFileStamp()}.png`,
    bytes,
    'image/png',
    { name: 'PNG Image', extensions: ['png'] },
  );
}

export async function exportViewportGlb(target: ViewportId) {
  const bridge = getViewportExportBridge();
  if (!bridge) throw new Error('Viewport 3D belum terinisialisasi.');
  const bytes = await bridge.exportGlbBuffer(target);
  return saveBinaryFile(
    `bola-langit-${target}-${sanitizeFileStamp()}.glb`,
    bytes,
    'model/gltf-binary',
    { name: 'GLB 3D Model', extensions: ['glb'] },
  );
}

export async function saveProjectToDisk(project: ProjectFileSchema) {
  return saveTextFile(
    `sesi-bola-langit-${sanitizeFileStamp()}.kbsproj`,
    JSON.stringify(project, null, 2),
    'application/json;charset=utf-8',
    { name: 'Koordinat Bola Langit Project', extensions: ['kbsproj', 'json'] },
  );
}

export async function openProjectFromDisk(): Promise<ProjectFileSchema | null> {
  const res = await openTextFile({
    name: 'Koordinat Bola Langit Project',
    extensions: ['kbsproj', 'json'],
  });
  if (!res.loaded || !res.content) return null;
  const parsed = JSON.parse(res.content) as ProjectFileSchema;
  if (parsed.app !== 'Koordinat Bola Langit' || !parsed.sourceSystem || !parsed.observer) {
    throw new Error('Format berkas proyek .kbsproj tidak valid.');
  }
  return parsed;
}
