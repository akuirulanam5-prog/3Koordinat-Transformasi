/**
 * Centralized Application State Store (Zustand) for Koordinat Bola Langit.
 *
 * Single Source of Truth connecting:
 *   Input -> Mathematical Engine -> Ephemeris -> 4-View 3D Visualization -> Formula Inspector -> Export
 *
 * Guarantees:
 * - Astronomical computation runs ONCE per parameter change and is shared across all 4 viewports.
 * - Rotating 3D cameras NEVER mutates astronomical coordinates.
 * - Full state serialization / deserialization for `.kbsproj` reproducibility.
 */

import { create } from 'zustand';
import {
  ObservationTime,
  ObserverLocation,
} from '@/core/astronomical-time';
import {
  AdvancedCorrectionOptions,
  AstronomicalModelMode,
  CoordinateSystemId,
} from '@/core/coordinate-frames';
import {
  CELESTIAL_BODY_CATALOG,
  CelestialBodyEphemeris,
  CelestialBodyId,
  computeAllCelestialBodies,
} from '@/core/ephemeris';
import {
  MeasurementPoint,
  SphericalMeasurementRecord,
  createMeasurementPointFromHorizonVec,
  measureSphericalSeparation,
} from '@/core/spherical-geometry';
import {
  TransformationInputValues,
  TransformationRequest,
  TransformationResult,
  transformCoordinates,
} from '@/core/transformations';
import { Vec3 } from '@/core/vectors';

export type ViewportId = 'horizon' | 'equatorial' | 'ecliptic' | 'combined';
export type LayoutMode = 'four' | 'three' | 'two' | 'single' | 'focus';
export type WorkspaceId = 'transform' | 'explore' | 'measurement' | 'learning';
export type AngleDisplayFormat = 'dms' | 'deg';
export type VisualQuality = 'low' | 'balanced' | 'high';
export type CameraProjection = 'perspective' | 'orthographic';
export type CameraPresetId =
  | 'default'
  | 'equatorial'
  | 'horizon'
  | 'ecliptic'
  | 'ncp'
  | 'scp'
  | 'zenith'
  | 'side';

export type LayerKey =
  // Horizon
  | 'horizonPlane'
  | 'horizonCircle'
  | 'zenithNadir'
  | 'cardinalPoints'
  | 'verticalCircles'
  | 'altitudeCircles'
  | 'azimuthLines'
  | 'observerMeridian'
  | 'localCelestialPoles'
  // Equatorial
  | 'equatorPlane'
  | 'equatorCircle'
  | 'celestialPoles'
  | 'declinationCircles'
  | 'raLines'
  | 'hourCircles'
  | 'vernalEquinox'
  | 'equatorialAxes'
  // Ecliptic
  | 'eclipticPlane'
  | 'eclipticCircle'
  | 'eclipticPoles'
  | 'eclLongitudeCircles'
  | 'eclLatitudeCircles'
  | 'eclipticAxes'
  | 'obliquityArc'
  // Advanced Geometry
  | 'unitVectors'
  | 'transformationVector'
  | 'greatCircles'
  | 'smallCircles'
  | 'angularArcs'
  | 'angleLabels'
  | 'normalVectors'
  | 'rotationAxes'
  | 'auxiliaryLines'
  | 'tangentVectors'
  | 'astronomicalTriangle';

export type LayerVisibilityMap = Record<LayerKey, boolean>;

export const DEFAULT_LAYERS: LayerVisibilityMap = {
  // Horizon
  horizonPlane: true,
  horizonCircle: true,
  zenithNadir: true,
  cardinalPoints: true,
  verticalCircles: true,
  altitudeCircles: true,
  azimuthLines: true,
  observerMeridian: true,
  localCelestialPoles: true,
  // Equatorial
  equatorPlane: true,
  equatorCircle: true,
  celestialPoles: true,
  declinationCircles: true,
  raLines: true,
  hourCircles: true,
  vernalEquinox: true,
  equatorialAxes: true,
  // Ecliptic
  eclipticPlane: true,
  eclipticCircle: true,
  eclipticPoles: true,
  eclLongitudeCircles: true,
  eclLatitudeCircles: true,
  eclipticAxes: true,
  obliquityArc: true,
  // Advanced Geometry
  unitVectors: true,
  transformationVector: true,
  greatCircles: true,
  smallCircles: false,
  angularArcs: true,
  angleLabels: true,
  normalVectors: false,
  rotationAxes: false,
  auxiliaryLines: true,
  tangentVectors: false,
  astronomicalTriangle: true,
};

export interface LocationPreset {
  id: string;
  observer: ObserverLocation;
}

export const LOCATION_PRESETS: readonly LocationPreset[] = [
  {
    id: 'surabaya',
    observer: {
      name: 'Surabaya (Kasus Perkuliahan)',
      latitudeDeg: -7.321833,
      longitudeDeg: 112.733642,
      elevationM: 10,
      timezoneOffsetHours: 7,
    },
  },
  {
    id: 'jakarta',
    observer: {
      name: 'Jakarta (Planetarium)',
      latitudeDeg: -6.1901,
      longitudeDeg: 106.8389,
      elevationM: 12,
      timezoneOffsetHours: 7,
    },
  },
  {
    id: 'bosscha',
    observer: {
      name: 'Observatorium Bosscha, Lembang',
      latitudeDeg: -6.8245,
      longitudeDeg: 107.6159,
      elevationM: 1310,
      timezoneOffsetHours: 7,
    },
  },
  {
    id: 'yogyakarta',
    observer: {
      name: 'Yogyakarta (FMIPA UGM)',
      latitudeDeg: -7.7672,
      longitudeDeg: 110.3786,
      elevationM: 140,
      timezoneOffsetHours: 7,
    },
  },
  {
    id: 'makassar',
    observer: {
      name: 'Makassar (WITA)',
      latitudeDeg: -5.1477,
      longitudeDeg: 119.4327,
      elevationM: 15,
      timezoneOffsetHours: 8,
    },
  },
  {
    id: 'greenwich',
    observer: {
      name: 'Greenwich Observatory, UK',
      latitudeDeg: 51.4769,
      longitudeDeg: 0.0,
      elevationM: 46,
      timezoneOffsetHours: 0,
    },
  },
  {
    id: 'maunakea',
    observer: {
      name: 'Mauna Kea, Hawaii',
      latitudeDeg: 19.8207,
      longitudeDeg: -155.4681,
      elevationM: 4205,
      timezoneOffsetHours: -10,
    },
  },
];

export interface AstronomicalCasePreset {
  id: string;
  label: string;
  description: string;
  sourceSystem: CoordinateSystemId;
  targetSystem: CoordinateSystemId;
  input: TransformationInputValues;
  observer: ObserverLocation;
  time: ObservationTime;
  modelMode?: AstronomicalModelMode;
  customObliquityDeg?: number | null;
}

export const EDUCATIONAL_PRESETS: readonly AstronomicalCasePreset[] = [
  {
    id: 'surabaya-ske-skh',
    label: 'Kasus Perkuliahan Surabaya (SKE → SKH)',
    description: 'RA 16h 31m 02.6s, Dec −26° 29′ 21.7″ dari Surabaya, 10 Nov 2026 08:00 WIB.',
    sourceSystem: 'equatorial',
    targetSystem: 'horizon',
    input: { raHours: 16.517386, decDeg: -26.489361 },
    observer: LOCATION_PRESETS[0].observer,
    time: { year: 2026, month: 11, day: 10, hour: 8, minute: 0, second: 0, timezoneOffsetHours: 7 },
  },
  {
    id: 'rinto-moon-2009',
    label: 'Rinto Anugraha §2.4.1 — Bulan 25 Apr 2009 (Ekliptika → Ekuatorial)',
    description: 'Contoh buku teks Mekanika Benda Langit hal. 58 (λ=39°27′54″, β=+4°59′18″, Jakarta).',
    sourceSystem: 'ecliptic',
    targetSystem: 'equatorial',
    input: { eclLonDeg: 39 + 27 / 60 + 54 / 3600, eclLatDeg: 4 + 59 / 60 + 18 / 3600 },
    observer: { name: 'Jakarta (Rinto §2.4.3)', latitudeDeg: -6.15, longitudeDeg: 106.85, elevationM: 10, timezoneOffsetHours: 7 },
    time: { year: 2009, month: 4, day: 25, hour: 17, minute: 48, second: 8, timezoneOffsetHours: 7 },
    customObliquityDeg: 23.439607,
  },
  {
    id: 'solstice-june',
    label: 'Solstis Juni — Matahari (Ekliptika → Horizon)',
    description: 'λ = 90°, β = 0° pada 21 Juni 2026 12:00 WIB dari Observatorium Bosscha.',
    sourceSystem: 'ecliptic',
    targetSystem: 'horizon',
    input: { eclLonDeg: 90, eclLatDeg: 0 },
    observer: LOCATION_PRESETS[2].observer,
    time: { year: 2026, month: 6, day: 21, hour: 12, minute: 0, second: 0, timezoneOffsetHours: 7 },
  },
  {
    id: 'sirius-bosscha',
    label: 'Bintang Sirius — Bosscha (Ekuatorial → Horizon)',
    description: 'α = 6h 45m 09s, δ = −16° 42′ 58″ malam cerah di Lembang.',
    sourceSystem: 'equatorial',
    targetSystem: 'horizon',
    input: { raHours: 6 + 45 / 60 + 9 / 3600, decDeg: -(16 + 42 / 60 + 58 / 3600) },
    observer: LOCATION_PRESETS[2].observer,
    time: { year: 2026, month: 2, day: 15, hour: 21, minute: 0, second: 0, timezoneOffsetHours: 7 },
  },
  {
    id: 'zenith-singularity',
    label: 'Uji Singularitas Zenit (Horizon → Ekuatorial)',
    description: 'Objek tepat di Zenit (h = +90°): Azimuth tak terdefinisi, δ = φ.',
    sourceSystem: 'horizon',
    targetSystem: 'equatorial',
    input: { altitudeDeg: 90, azimuthDeg: 0 },
    observer: LOCATION_PRESETS[0].observer,
    time: { year: 2026, month: 11, day: 10, hour: 8, minute: 0, second: 0, timezoneOffsetHours: 7 },
  },
];

export interface SavedLayerPreset {
  name: string;
  layers: LayerVisibilityMap;
}

export interface ProjectFileSchema {
  schemaVersion: '1.0';
  app: 'Koordinat Bola Langit';
  savedAtIso: string;
  sourceSystem: CoordinateSystemId;
  targetSystem: CoordinateSystemId;
  input: TransformationInputValues;
  observer: ObserverLocation;
  time: ObservationTime;
  modelMode: AstronomicalModelMode;
  customObliquityDeg: number | null;
  advancedOptions: AdvancedCorrectionOptions;
  layers: LayerVisibilityMap;
  perViewportLayers: Record<ViewportId, Partial<LayerVisibilityMap>>;
  visibleBodies: Record<CelestialBodyId, boolean>;
  layoutMode: LayoutMode;
  visibleViewports: ViewportId[];
  combinedOrientation: CoordinateSystemId;
  syncCameras: boolean;
  cameraProjection: CameraProjection;
  formulaLevel: 1 | 2 | 3;
  angleFormat: AngleDisplayFormat;
  savedMeasurements: SphericalMeasurementRecord[];
}

interface AstroStoreState {
  // Core astronomical inputs
  sourceSystem: CoordinateSystemId;
  targetSystem: CoordinateSystemId;
  input: TransformationInputValues;
  observer: ObserverLocation;
  time: ObservationTime;
  modelMode: AstronomicalModelMode;
  customObliquityDeg: number | null;
  advancedOptions: AdvancedCorrectionOptions;
  angleFormat: AngleDisplayFormat;

  // Computed outputs (single source of truth)
  result: TransformationResult;
  bodies: CelestialBodyEphemeris[];

  // Visualization & layout
  layoutMode: LayoutMode;
  visibleViewports: ViewportId[];
  focusedViewport: ViewportId | null;
  combinedOrientation: CoordinateSystemId;
  syncCameras: boolean;
  cameraProjection: CameraProjection;
  quality: VisualQuality;
  cameraPresetRequest: { target: ViewportId | 'all'; preset: CameraPresetId; nonce: number } | null;

  // Transformation basis animation
  transformAnim: {
    active: boolean;
    fromFrame: CoordinateSystemId;
    toFrame: CoordinateSystemId;
    progress: number;
  };

  // Time simulation
  timeSimPlaying: boolean;
  timeSimMinutesPerSec: number;

  // Layer manager (global + per-viewport overrides)
  layers: LayerVisibilityMap;
  activeLayerScope: 'global' | ViewportId;
  perViewportLayers: Record<ViewportId, Partial<LayerVisibilityMap>>;
  savedLayerConfig: LayerVisibilityMap | null;

  // Astronomical objects visibility & selection
  visibleBodies: Record<CelestialBodyId, boolean>;
  selectedObjectId: CelestialBodyId | 'target';

  // Formula inspector
  formulaLevel: 1 | 2 | 3;

  // Geometric measurement laboratory
  measurementPickingActive: boolean;
  pendingPointA: MeasurementPoint | null;
  activeMeasurement: SphericalMeasurementRecord | null;
  savedMeasurements: SphericalMeasurementRecord[];

  // UI workspace & chrome
  workspace: WorkspaceId;
  theme: 'dark' | 'light';
  leftSidebarOpen: boolean;
  rightSidebarOpen: boolean;
  rightTab: 'inspector' | 'layers' | 'objects' | 'formula' | 'measurement';
  exportModalOpen: boolean;
  statusMessage: string;

  // Actions
  setSourceSystem: (sys: CoordinateSystemId) => void;
  setTargetSystem: (sys: CoordinateSystemId) => void;
  swapSystems: () => void;
  reverseTransform: () => void;
  setInput: (partial: Partial<TransformationInputValues>) => void;
  setObserver: (partial: Partial<ObserverLocation>) => void;
  applyLocationPreset: (presetId: string) => void;
  setTime: (partial: Partial<ObservationTime>) => void;
  setTimeNow: () => void;
  stepTimeMinutes: (deltaMinutes: number) => void;
  setModelMode: (mode: AstronomicalModelMode) => void;
  setCustomObliquityDeg: (val: number | null) => void;
  setAdvancedOptions: (partial: Partial<AdvancedCorrectionOptions>) => void;
  setRefraction: (partial: Partial<AdvancedCorrectionOptions['refraction']>) => void;
  setAngleFormat: (fmt: AngleDisplayFormat) => void;
  applyEducationalPreset: (presetId: string) => void;
  resetDefaults: () => void;
  adoptBodyCoordinatesAsTarget: (bodyId: CelestialBodyId) => void;

  // Layout & camera actions
  setLayoutMode: (mode: LayoutMode) => void;
  toggleViewportInLayout: (vp: ViewportId) => void;
  setFocusedViewport: (vp: ViewportId | null) => void;
  setCombinedOrientation: (frame: CoordinateSystemId) => void;
  setSyncCameras: (sync: boolean) => void;
  setCameraProjection: (proj: CameraProjection) => void;
  setQuality: (q: VisualQuality) => void;
  requestCameraPreset: (target: ViewportId | 'all', preset: CameraPresetId) => void;
  triggerTransformAnimation: (fromFrame: CoordinateSystemId, toFrame: CoordinateSystemId) => void;
  setTransformAnimProgress: (progress: number, active?: boolean) => void;
  setTimeSimPlaying: (playing: boolean) => void;
  setTimeSimSpeed: (minutesPerSec: number) => void;

  // Layer manager actions
  setActiveLayerScope: (scope: 'global' | ViewportId) => void;
  toggleLayer: (key: LayerKey) => void;
  setCategoryLayers: (keys: LayerKey[], enabled: boolean) => void;
  setAllLayers: (enabled: boolean) => void;
  restoreDefaultLayers: () => void;
  saveLayerConfiguration: () => void;
  loadLayerConfiguration: () => void;

  // Astronomical objects actions
  toggleBodyVisibility: (id: CelestialBodyId) => void;
  setBodyGroupVisibility: (group: 'sun' | 'moon' | 'planets' | 'all', visible: boolean) => void;
  setSelectedObjectId: (id: CelestialBodyId | 'target') => void;

  // Formula & Measurement actions
  setFormulaLevel: (lvl: 1 | 2 | 3) => void;
  setMeasurementPickingActive: (active: boolean) => void;
  pickMeasurementPointFromHorizonVec: (label: string, vHor: Vec3) => void;
  measureBetweenObjects: (idA: CelestialBodyId | 'target', idB: CelestialBodyId | 'target') => void;
  saveActiveMeasurement: () => void;
  clearActiveMeasurement: () => void;
  deleteSavedMeasurement: (id: string) => void;

  // UI actions
  setWorkspace: (ws: WorkspaceId) => void;
  setTheme: (theme: 'dark' | 'light') => void;
  setLeftSidebarOpen: (open: boolean) => void;
  setRightSidebarOpen: (open: boolean) => void;
  setRightTab: (tab: AstroStoreState['rightTab']) => void;
  setExportModalOpen: (open: boolean) => void;
  setStatusMessage: (msg: string) => void;

  // Project persistence
  serializeProject: () => ProjectFileSchema;
  loadProject: (data: ProjectFileSchema) => void;
}

const INITIAL_OBSERVER: ObserverLocation = { ...LOCATION_PRESETS[0].observer };
const INITIAL_TIME: ObservationTime = {
  year: 2026,
  month: 11,
  day: 10,
  hour: 8,
  minute: 0,
  second: 0,
  timezoneOffsetHours: 7,
};
const INITIAL_INPUT: TransformationInputValues = {
  raHours: 16.517386,
  decDeg: -26.489361,
  altitudeDeg: 20.03,
  azimuthDeg: 115.64,
  eclLonDeg: 250.5,
  eclLatDeg: -4.57,
};
const INITIAL_ADVANCED: AdvancedCorrectionOptions = {
  equatorialEpoch: 'true_of_date',
  enableAberration: false,
  refraction: { enabled: false, pressureHpa: 1010, temperatureC: 10 },
};

const INITIAL_VISIBLE_BODIES: Record<CelestialBodyId, boolean> = Object.fromEntries(
  CELESTIAL_BODY_CATALOG.map((b) => [b.id, b.defaultVisible]),
) as Record<CelestialBodyId, boolean>;

function computeOutputs(params: {
  sourceSystem: CoordinateSystemId;
  targetSystem: CoordinateSystemId;
  input: TransformationInputValues;
  observer: ObserverLocation;
  time: ObservationTime;
  modelMode: AstronomicalModelMode;
  customObliquityDeg: number | null;
  advancedOptions: AdvancedCorrectionOptions;
}): { result: TransformationResult; bodies: CelestialBodyEphemeris[] } {
  const req: TransformationRequest = {
    sourceSystem: params.sourceSystem,
    targetSystem: params.targetSystem,
    input: params.input,
    observer: params.observer,
    time: params.time,
    modelMode: params.modelMode,
    customObliquityDeg: params.customObliquityDeg,
    advancedOptions: params.advancedOptions,
  };
  const result = transformCoordinates(req);
  const refrOn = params.modelMode === 'advanced' && params.advancedOptions.refraction.enabled;
  const bodies = result.valid
    ? computeAllCelestialBodies(params.time, params.observer, result.timeState, refrOn)
    : [];
  return { result, bodies };
}

const initialComputed = computeOutputs({
  sourceSystem: 'equatorial',
  targetSystem: 'horizon',
  input: INITIAL_INPUT,
  observer: INITIAL_OBSERVER,
  time: INITIAL_TIME,
  modelMode: 'basic',
  customObliquityDeg: null,
  advancedOptions: INITIAL_ADVANCED,
});

export function resolveEffectiveLayers(
  globalLayers: LayerVisibilityMap,
  perViewport: Record<ViewportId, Partial<LayerVisibilityMap>>,
  vp: ViewportId,
): LayerVisibilityMap {
  return { ...globalLayers, ...perViewport[vp] };
}

export const useAstroStore = create<AstroStoreState>((set, get) => {
  const recompute = (overrides: Partial<AstroStoreState>) => {
    const s = { ...get(), ...overrides };
    const { result, bodies } = computeOutputs({
      sourceSystem: s.sourceSystem,
      targetSystem: s.targetSystem,
      input: s.input,
      observer: s.observer,
      time: s.time,
      modelMode: s.modelMode,
      customObliquityDeg: s.customObliquityDeg,
      advancedOptions: s.advancedOptions,
    });
    return { ...overrides, result, bodies };
  };

  return {
    sourceSystem: 'equatorial',
    targetSystem: 'horizon',
    input: INITIAL_INPUT,
    observer: INITIAL_OBSERVER,
    time: INITIAL_TIME,
    modelMode: 'basic',
    customObliquityDeg: null,
    advancedOptions: INITIAL_ADVANCED,
    angleFormat: 'dms',

    result: initialComputed.result,
    bodies: initialComputed.bodies,

    layoutMode: 'four',
    visibleViewports: ['horizon', 'equatorial', 'ecliptic', 'combined'],
    focusedViewport: null,
    combinedOrientation: 'horizon',
    syncCameras: false,
    cameraProjection: 'perspective',
    quality: 'balanced',
    cameraPresetRequest: null,

    transformAnim: {
      active: false,
      fromFrame: 'equatorial',
      toFrame: 'horizon',
      progress: 1,
    },

    timeSimPlaying: false,
    timeSimMinutesPerSec: 15,

    layers: { ...DEFAULT_LAYERS },
    activeLayerScope: 'global',
    perViewportLayers: { horizon: {}, equatorial: {}, ecliptic: {}, combined: {} },
    savedLayerConfig: null,

    visibleBodies: { ...INITIAL_VISIBLE_BODIES },
    selectedObjectId: 'target',

    formulaLevel: 2,

    measurementPickingActive: false,
    pendingPointA: null,
    activeMeasurement: null,
    savedMeasurements: [],

    workspace: 'transform',
    theme: 'dark',
    leftSidebarOpen: true,
    rightSidebarOpen: true,
    rightTab: 'inspector',
    exportModalOpen: false,
    statusMessage: 'Siap — Mesin perhitungan tersinkron di 4 viewport bola langit.',

    setSourceSystem: (sourceSystem) =>
      set((s) => {
        // Carry current synchronized coordinates into the new source input so the point doesn't jump
        const nextInput: TransformationInputValues = {
          ...s.input,
          altitudeDeg: Number(s.result.horizon.altitudeDeg.toFixed(6)),
          azimuthDeg: Number(s.result.horizon.azimuthDeg.toFixed(6)),
          raHours: Number(s.result.equatorial.raHours.toFixed(6)),
          decDeg: Number(s.result.equatorial.decDeg.toFixed(6)),
          eclLonDeg: Number(s.result.ecliptic.lonDeg.toFixed(6)),
          eclLatDeg: Number(s.result.ecliptic.latDeg.toFixed(6)),
        };
        return recompute({ sourceSystem, input: nextInput });
      }),

    setTargetSystem: (targetSystem) => set(() => recompute({ targetSystem })),

    swapSystems: () =>
      set((s) => {
        const nextSource = s.targetSystem;
        const nextTarget = s.sourceSystem;
        const nextInput: TransformationInputValues = {
          altitudeDeg: Number(s.result.horizon.altitudeDeg.toFixed(6)),
          azimuthDeg: Number(s.result.horizon.azimuthDeg.toFixed(6)),
          raHours: Number(s.result.equatorial.raHours.toFixed(6)),
          decDeg: Number(s.result.equatorial.decDeg.toFixed(6)),
          eclLonDeg: Number(s.result.ecliptic.lonDeg.toFixed(6)),
          eclLatDeg: Number(s.result.ecliptic.latDeg.toFixed(6)),
        };
        return recompute({
          sourceSystem: nextSource,
          targetSystem: nextTarget,
          input: nextInput,
          statusMessage: `Menukar arah transformasi: ${nextSource.toUpperCase()} → ${nextTarget.toUpperCase()}.`,
        });
      }),

    reverseTransform: () => {
      get().swapSystems();
    },

    setInput: (partial) =>
      set((s) => recompute({ input: { ...s.input, ...partial }, selectedObjectId: 'target' })),

    setObserver: (partial) =>
      set((s) => {
        const nextObs = { ...s.observer, ...partial };
        const nextTime =
          partial.timezoneOffsetHours !== undefined
            ? { ...s.time, timezoneOffsetHours: partial.timezoneOffsetHours }
            : s.time;
        return recompute({ observer: nextObs, time: nextTime });
      }),

    applyLocationPreset: (presetId) => {
      const found = LOCATION_PRESETS.find((p) => p.id === presetId);
      if (!found) return;
      set((s) =>
        recompute({
          observer: { ...found.observer },
          time: { ...s.time, timezoneOffsetHours: found.observer.timezoneOffsetHours },
          statusMessage: `Lokasi pengamat diatur ke ${found.observer.name}.`,
        }),
      );
    },

    setTime: (partial) => set((s) => recompute({ time: { ...s.time, ...partial } })),

    setTimeNow: () => {
      const now = new Date();
      const tz = get().observer.timezoneOffsetHours;
      const localMs = now.getTime() + tz * 3600 * 1000;
      const d = new Date(localMs);
      set(() =>
        recompute({
          time: {
            year: d.getUTCFullYear(),
            month: d.getUTCMonth() + 1,
            day: d.getUTCDate(),
            hour: d.getUTCHours(),
            minute: d.getUTCMinutes(),
            second: d.getUTCSeconds(),
            timezoneOffsetHours: tz,
          },
          statusMessage: 'Waktu observasi disinkronkan ke waktu saat ini.',
        }),
      );
    },

    stepTimeMinutes: (deltaMinutes) => {
      const s = get();
      const tz = s.time.timezoneOffsetHours;
      const baseMs = Date.UTC(
        s.time.year,
        s.time.month - 1,
        s.time.day,
        s.time.hour,
        s.time.minute,
        Math.floor(s.time.second),
      );
      const next = new Date(baseMs + deltaMinutes * 60 * 1000);
      set(() =>
        recompute({
          time: {
            year: next.getUTCFullYear(),
            month: next.getUTCMonth() + 1,
            day: next.getUTCDate(),
            hour: next.getUTCHours(),
            minute: next.getUTCMinutes(),
            second: next.getUTCSeconds(),
            timezoneOffsetHours: tz,
          },
        }),
      );
    },

    setModelMode: (modelMode) =>
      set(() =>
        recompute({
          modelMode,
          statusMessage:
            modelMode === 'advanced'
              ? 'Mode Astronomi Lanjutan aktif (Presesi/Nutasi IAU, GAST, opsi Refraksi).'
              : 'Mode Dasar / Edukasi aktif (geometri bola langit ideal).',
        }),
      ),

    setCustomObliquityDeg: (customObliquityDeg) => set(() => recompute({ customObliquityDeg })),

    setAdvancedOptions: (partial) =>
      set((s) => recompute({ advancedOptions: { ...s.advancedOptions, ...partial } })),

    setRefraction: (partial) =>
      set((s) =>
        recompute({
          advancedOptions: {
            ...s.advancedOptions,
            refraction: { ...s.advancedOptions.refraction, ...partial },
          },
        }),
      ),

    setAngleFormat: (angleFormat) => set({ angleFormat }),

    applyEducationalPreset: (presetId) => {
      const preset = EDUCATIONAL_PRESETS.find((p) => p.id === presetId);
      if (!preset) return;
      set(() =>
        recompute({
          sourceSystem: preset.sourceSystem,
          targetSystem: preset.targetSystem,
          input: { ...INITIAL_INPUT, ...preset.input },
          observer: { ...preset.observer },
          time: { ...preset.time },
          modelMode: preset.modelMode ?? 'basic',
          customObliquityDeg: preset.customObliquityDeg ?? null,
          selectedObjectId: 'target',
          statusMessage: `Memuat contoh kasus: ${preset.label}.`,
        }),
      );
    },

    resetDefaults: () =>
      set(() =>
        recompute({
          sourceSystem: 'equatorial',
          targetSystem: 'horizon',
          input: { ...INITIAL_INPUT },
          observer: { ...INITIAL_OBSERVER },
          time: { ...INITIAL_TIME },
          modelMode: 'basic',
          customObliquityDeg: null,
          advancedOptions: { ...INITIAL_ADVANCED, refraction: { ...INITIAL_ADVANCED.refraction } },
          selectedObjectId: 'target',
          statusMessage: 'Parameter dikembalikan ke nilai bawaan.',
        }),
      ),

    adoptBodyCoordinatesAsTarget: (bodyId) => {
      const body = get().bodies.find((b) => b.id === bodyId);
      if (!body) return;
      set(() =>
        recompute({
          sourceSystem: 'equatorial',
          targetSystem: 'horizon',
          input: {
            raHours: Number(body.equatorial.raHours.toFixed(6)),
            decDeg: Number(body.equatorial.decDeg.toFixed(6)),
            altitudeDeg: Number(body.horizon.altitudeDeg.toFixed(6)),
            azimuthDeg: Number(body.horizon.azimuthDeg.toFixed(6)),
            eclLonDeg: Number(body.ecliptic.lonDeg.toFixed(6)),
            eclLatDeg: Number(body.ecliptic.latDeg.toFixed(6)),
          },
          selectedObjectId: bodyId,
          statusMessage: `Koordinat ${body.nameId} dimuat ke mesin transformasi & Formula Inspector.`,
        }),
      );
    },

    // Layout & camera actions
    setLayoutMode: (layoutMode) =>
      set((s) => {
        if (layoutMode === 'four') {
          return {
            layoutMode,
            focusedViewport: null,
            visibleViewports: ['horizon', 'equatorial', 'ecliptic', 'combined'],
          };
        }
        if (layoutMode === 'three') {
          return {
            layoutMode,
            focusedViewport: null,
            visibleViewports: ['horizon', 'equatorial', 'ecliptic'],
          };
        }
        if (layoutMode === 'two') {
          const cur = s.visibleViewports.slice(0, 2);
          return {
            layoutMode,
            focusedViewport: null,
            visibleViewports: cur.length === 2 ? cur : ['horizon', 'equatorial'],
          };
        }
        if (layoutMode === 'single') {
          const pick = s.focusedViewport ?? s.visibleViewports[0] ?? 'combined';
          return {
            layoutMode,
            focusedViewport: null,
            visibleViewports: [pick],
          };
        }
        // focus
        const pick = s.focusedViewport ?? s.visibleViewports[0] ?? 'combined';
        return {
          layoutMode: 'focus',
          focusedViewport: pick,
          visibleViewports: [pick],
        };
      }),

    toggleViewportInLayout: (vp) =>
      set((s) => {
        const exists = s.visibleViewports.includes(vp);
        let next = exists
          ? s.visibleViewports.filter((v) => v !== vp)
          : [...s.visibleViewports, vp];
        if (next.length === 0) next = [vp];
        const layoutMode: LayoutMode =
          next.length === 4 ? 'four' : next.length === 3 ? 'three' : next.length === 2 ? 'two' : 'single';
        return { visibleViewports: next, layoutMode, focusedViewport: null };
      }),

    setFocusedViewport: (vp) =>
      set(() => {
        if (!vp) {
          return {
            focusedViewport: null,
            layoutMode: 'four',
            visibleViewports: ['horizon', 'equatorial', 'ecliptic', 'combined'],
          };
        }
        return {
          focusedViewport: vp,
          layoutMode: 'focus',
          visibleViewports: [vp],
          statusMessage: `Mode Fokus: Viewport ${vp.toUpperCase()} diperbesar.`,
        };
      }),

    setCombinedOrientation: (combinedOrientation) => set({ combinedOrientation }),
    setSyncCameras: (syncCameras) => set({ syncCameras }),
    setCameraProjection: (cameraProjection) => set({ cameraProjection }),
    setQuality: (quality) => set({ quality }),
    requestCameraPreset: (target, preset) =>
      set((s) => ({
        cameraPresetRequest: {
          target,
          preset,
          nonce: (s.cameraPresetRequest?.nonce ?? 0) + 1,
        },
      })),

    triggerTransformAnimation: (fromFrame, toFrame) =>
      set({
        transformAnim: { active: true, fromFrame, toFrame, progress: 0 },
        combinedOrientation: fromFrame,
        statusMessage: `Animasi transformasi basis: ${fromFrame.toUpperCase()} → ${toFrame.toUpperCase()}.`,
      }),

    setTransformAnimProgress: (progress, active = true) =>
      set((s) => ({
        transformAnim: { ...s.transformAnim, progress, active },
        combinedOrientation: !active ? s.transformAnim.toFrame : s.combinedOrientation,
      })),

    setTimeSimPlaying: (timeSimPlaying) => set({ timeSimPlaying }),
    setTimeSimSpeed: (timeSimMinutesPerSec) => set({ timeSimMinutesPerSec }),

    // Layer manager actions
    setActiveLayerScope: (activeLayerScope) => set({ activeLayerScope }),

    toggleLayer: (key) =>
      set((s) => {
        if (s.activeLayerScope === 'global') {
          return { layers: { ...s.layers, [key]: !s.layers[key] } };
        }
        const vp = s.activeLayerScope;
        const currentEff = resolveEffectiveLayers(s.layers, s.perViewportLayers, vp)[key];
        return {
          perViewportLayers: {
            ...s.perViewportLayers,
            [vp]: { ...s.perViewportLayers[vp], [key]: !currentEff },
          },
        };
      }),

    setCategoryLayers: (keys, enabled) =>
      set((s) => {
        if (s.activeLayerScope === 'global') {
          const next = { ...s.layers };
          for (const k of keys) next[k] = enabled;
          return { layers: next };
        }
        const vp = s.activeLayerScope;
        const nextVp = { ...s.perViewportLayers[vp] };
        for (const k of keys) nextVp[k] = enabled;
        return { perViewportLayers: { ...s.perViewportLayers, [vp]: nextVp } };
      }),

    setAllLayers: (enabled) =>
      set((s) => {
        const allKeys = Object.keys(DEFAULT_LAYERS) as LayerKey[];
        if (s.activeLayerScope === 'global') {
          const next = { ...s.layers };
          for (const k of allKeys) next[k] = enabled;
          return {
            layers: next,
            perViewportLayers: { horizon: {}, equatorial: {}, ecliptic: {}, combined: {} },
          };
        }
        const vp = s.activeLayerScope;
        const nextVp: Partial<LayerVisibilityMap> = {};
        for (const k of allKeys) nextVp[k] = enabled;
        return { perViewportLayers: { ...s.perViewportLayers, [vp]: nextVp } };
      }),

    restoreDefaultLayers: () =>
      set({
        layers: { ...DEFAULT_LAYERS },
        perViewportLayers: { horizon: {}, equatorial: {}, ecliptic: {}, combined: {} },
        statusMessage: 'Konfigurasi layer dikembalikan ke default.',
      }),

    saveLayerConfiguration: () =>
      set((s) => ({
        savedLayerConfig: { ...s.layers },
        statusMessage: 'Konfigurasi layer saat ini disimpan dalam sesi.',
      })),

    loadLayerConfiguration: () =>
      set((s) =>
        s.savedLayerConfig
          ? {
              layers: { ...s.savedLayerConfig },
              statusMessage: 'Konfigurasi layer tersimpan dimuat kembali.',
            }
          : s,
      ),

    // Astronomical objects
    toggleBodyVisibility: (id) =>
      set((s) => ({
        visibleBodies: { ...s.visibleBodies, [id]: !s.visibleBodies[id] },
      })),

    setBodyGroupVisibility: (group, visible) =>
      set((s) => {
        const next = { ...s.visibleBodies };
        for (const entry of CELESTIAL_BODY_CATALOG) {
          if (group === 'all') next[entry.id] = visible;
          else if (group === 'sun' && entry.id === 'Sun') next[entry.id] = visible;
          else if (group === 'moon' && entry.id === 'Moon') next[entry.id] = visible;
          else if (group === 'planets' && (entry.category === 'planet' || entry.category === 'dwarf_planet')) {
            next[entry.id] = visible;
          }
        }
        return { visibleBodies: next };
      }),

    setSelectedObjectId: (selectedObjectId) => set({ selectedObjectId }),

    // Formula & measurement
    setFormulaLevel: (formulaLevel) => set({ formulaLevel }),

    setMeasurementPickingActive: (measurementPickingActive) =>
      set({
        measurementPickingActive,
        pendingPointA: measurementPickingActive ? null : get().pendingPointA,
        statusMessage: measurementPickingActive
          ? 'Mode Ukur Aktif: Klik 2 titik pada bola langit mana pun untuk mengukur separasi sudut.'
          : 'Mode ukur interaktif dinonaktifkan.',
      }),

    pickMeasurementPointFromHorizonVec: (label, vHor) => {
      const s = get();
      const pt = createMeasurementPointFromHorizonVec(
        `pt-${Date.now()}`,
        label,
        vHor,
        s.result.matricesToHorizon,
        s.result.timeState.activeLstDeg,
        s.result.timeState.obliquityDeg,
      );
      if (!s.pendingPointA) {
        set({
          pendingPointA: pt,
          statusMessage: `Titik A dipilih (${label}). Klik titik kedua pada bola langit.`,
        });
      } else {
        const record = measureSphericalSeparation(s.pendingPointA, pt);
        set({
          pendingPointA: null,
          activeMeasurement: record,
          measurementPickingActive: false,
          rightTab: 'measurement',
          rightSidebarOpen: true,
          statusMessage: `Pengukuran selesai: θ = ${record.angularSeparationDeg.toFixed(4)}°.`,
        });
      }
    },

    measureBetweenObjects: (idA, idB) => {
      const s = get();
      const resolvePt = (id: CelestialBodyId | 'target'): MeasurementPoint | null => {
        if (id === 'target') {
          return createMeasurementPointFromHorizonVec(
            'target',
            'Objek Target',
            s.result.vectors.horizon,
            s.result.matricesToHorizon,
            s.result.timeState.activeLstDeg,
            s.result.timeState.obliquityDeg,
          );
        }
        const b = s.bodies.find((x) => x.id === id);
        if (!b) return null;
        return createMeasurementPointFromHorizonVec(
          b.id,
          b.nameId,
          b.vectors.horizon,
          s.result.matricesToHorizon,
          s.result.timeState.activeLstDeg,
          s.result.timeState.obliquityDeg,
        );
      };
      const ptA = resolvePt(idA);
      const ptB = resolvePt(idB);
      if (!ptA || !ptB) return;
      const record = measureSphericalSeparation(ptA, ptB);
      set({
        activeMeasurement: record,
        pendingPointA: null,
        statusMessage: `Separasi sudut ${ptA.label} ↔ ${ptB.label} = ${record.angularSeparationDeg.toFixed(4)}°.`,
      });
    },

    saveActiveMeasurement: () =>
      set((s) =>
        s.activeMeasurement
          ? {
              savedMeasurements: [s.activeMeasurement, ...s.savedMeasurements],
              statusMessage: 'Hasil pengukuran disimpan ke riwayat sesi.',
            }
          : s,
      ),

    clearActiveMeasurement: () =>
      set({ activeMeasurement: null, pendingPointA: null }),

    deleteSavedMeasurement: (id) =>
      set((s) => ({
        savedMeasurements: s.savedMeasurements.filter((m) => m.id !== id),
      })),

    // UI workspace
    setWorkspace: (workspace) =>
      set(() => {
        if (workspace === 'measurement') {
          return { workspace, rightTab: 'measurement', rightSidebarOpen: true };
        }
        if (workspace === 'learning') {
          return { workspace, rightTab: 'formula', rightSidebarOpen: true };
        }
        if (workspace === 'explore') {
          return { workspace, rightTab: 'objects', rightSidebarOpen: true };
        }
        return { workspace, rightTab: 'inspector', rightSidebarOpen: true };
      }),

    setTheme: (theme) => {
      if (typeof document !== 'undefined') {
        document.documentElement.setAttribute('data-theme', theme);
      }
      set({ theme });
    },

    setLeftSidebarOpen: (leftSidebarOpen) => set({ leftSidebarOpen }),
    setRightSidebarOpen: (rightSidebarOpen) => set({ rightSidebarOpen }),
    setRightTab: (rightTab) => set({ rightTab, rightSidebarOpen: true }),
    setExportModalOpen: (exportModalOpen) => set({ exportModalOpen }),
    setStatusMessage: (statusMessage) => set({ statusMessage }),

    serializeProject: () => {
      const s = get();
      return {
        schemaVersion: '1.0',
        app: 'Koordinat Bola Langit',
        savedAtIso: new Date().toISOString(),
        sourceSystem: s.sourceSystem,
        targetSystem: s.targetSystem,
        input: s.input,
        observer: s.observer,
        time: s.time,
        modelMode: s.modelMode,
        customObliquityDeg: s.customObliquityDeg,
        advancedOptions: s.advancedOptions,
        layers: s.layers,
        perViewportLayers: s.perViewportLayers,
        visibleBodies: s.visibleBodies,
        layoutMode: s.layoutMode,
        visibleViewports: s.visibleViewports,
        combinedOrientation: s.combinedOrientation,
        syncCameras: s.syncCameras,
        cameraProjection: s.cameraProjection,
        formulaLevel: s.formulaLevel,
        angleFormat: s.angleFormat,
        savedMeasurements: s.savedMeasurements,
      };
    },

    loadProject: (data) => {
      set(() =>
        recompute({
          sourceSystem: data.sourceSystem,
          targetSystem: data.targetSystem,
          input: data.input,
          observer: data.observer,
          time: data.time,
          modelMode: data.modelMode,
          customObliquityDeg: data.customObliquityDeg ?? null,
          advancedOptions: data.advancedOptions ?? INITIAL_ADVANCED,
          layers: { ...DEFAULT_LAYERS, ...data.layers },
          perViewportLayers: data.perViewportLayers ?? { horizon: {}, equatorial: {}, ecliptic: {}, combined: {} },
          visibleBodies: { ...INITIAL_VISIBLE_BODIES, ...data.visibleBodies },
          layoutMode: data.layoutMode ?? 'four',
          visibleViewports: data.visibleViewports ?? ['horizon', 'equatorial', 'ecliptic', 'combined'],
          combinedOrientation: data.combinedOrientation ?? 'horizon',
          syncCameras: Boolean(data.syncCameras),
          cameraProjection: data.cameraProjection ?? 'perspective',
          formulaLevel: data.formulaLevel ?? 2,
          angleFormat: data.angleFormat ?? 'dms',
          savedMeasurements: data.savedMeasurements ?? [],
          statusMessage: `Proyek dimuat (disimpan pada ${data.savedAtIso}).`,
        }),
      );
    },
  };
});
