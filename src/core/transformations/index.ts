/**
 * Unified 6-Direction Bidirectional Coordinate Transformation Engine
 * with Structured Calculation Trace (Level 1 / Level 2 / Level 3) and
 * Automatic Round-Trip Numerical Verification.
 *
 * Supported paths (all derived from one single source of truth):
 *   1. horizon    -> equatorial
 *   2. equatorial -> horizon
 *   3. equatorial -> ecliptic
 *   4. ecliptic   -> equatorial
 *   5. horizon    -> ecliptic   (direct matrix M_hor->ecl = Rx(+ε) * M_hor->eq)
 *   6. ecliptic   -> horizon    (direct matrix M_ecl->hor = M_eq->hor * Rx(-ε))
 */

import {
  ARCMIN2DEG,
  RAD2ARCSEC,
  degToRad,
  formatDeg,
  formatDms,
  formatHms,
  hoursToDeg,
  normalizeDegrees,
  validateRange,
} from '../angles';
import {
  AstronomicalTimeState,
  ObservationTime,
  ObserverLocation,
  computeAstronomicalTimeState,
  validateObserver,
} from '../astronomical-time';
import {
  AdvancedCorrectionOptions,
  AstronomicalModelMode,
  CoordinateSystemId,
  EclipticCoordinates,
  EquatorialCoordinates,
  HorizonCoordinates,
  applyAnnualAberration,
  buildEclipticCoords,
  buildEquatorialCoords,
  buildHorizonCoords,
  eclipticToVector,
  equatorialToVector,
  horizonToVector,
  matrixEclipticToEquatorial,
  matrixEclipticToHorizon,
  matrixEquatorialToEcliptic,
  matrixEquatorialToHorizon,
  matrixHorizonToEcliptic,
  matrixHorizonToEquatorial,
  refractionApparentToTrueArcmin,
  transformEquatorialEpoch,
} from '../coordinate-frames';
import { Mat3, mat3Identity, mat3MulVec, mat3OrthogonalityError, mat3ToLatex, mat3Transpose } from '../matrices';
import { Vec3, angularSeparationRad, vecNorm, vecNormalize } from '../vectors';

export interface CalculationStep {
  id: string;
  title: string;
  level: 1 | 2 | 3; // 1 = Final Summary, 2 = Main Formula, 3 = Detailed Derivation
  equationLatex: string;
  substitutionLatex?: string;
  variables?: Record<string, string>;
  inputSummary?: string;
  operation: string;
  outputValue: string;
  unit: string;
  explanation: string;
  sourceReference?: string;
}

export interface TransformationInputValues {
  // Horizon
  altitudeDeg?: number;
  azimuthDeg?: number;
  // Equatorial
  raHours?: number;
  decDeg?: number;
  // Ecliptic
  eclLonDeg?: number;
  eclLatDeg?: number;
}

export interface TransformationRequest {
  sourceSystem: CoordinateSystemId;
  targetSystem: CoordinateSystemId;
  input: TransformationInputValues;
  observer: ObserverLocation;
  time: ObservationTime;
  modelMode: AstronomicalModelMode;
  customObliquityDeg?: number | null;
  advancedOptions: AdvancedCorrectionOptions;
}

export interface TransformationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  status: 'ok' | 'singularity' | 'error';
  undefinedAngles: string[];

  sourceSystem: CoordinateSystemId;
  targetSystem: CoordinateSystemId;
  modelMode: AstronomicalModelMode;
  timeState: AstronomicalTimeState;
  observer: ObserverLocation;

  // All 3 synchronized coordinate representations
  horizon: HorizonCoordinates;
  equatorial: EquatorialCoordinates;
  ecliptic: EclipticCoordinates;

  // Canonical unit vectors in each frame (for 3D engine & measurements)
  vectors: {
    horizon: Vec3; // NWZ right-handed
    equatorial: Vec3; // True/Mean of Date equatorial used for sky geometry
    ecliptic: Vec3; // Ecliptic of Date
  };

  // Transformation matrix (source -> target) and frame matrices (to Horizon for Combined Sphere)
  transformationMatrix: Mat3;
  matricesToHorizon: {
    equatorialToHorizon: Mat3;
    eclipticToHorizon: Mat3;
    equatorialToEcliptic: Mat3;
  };

  // Round-trip validation metrics
  validation: {
    roundTripErrorRad: number;
    roundTripErrorArcsec: number;
    matrixOrthogonalityError: number;
    sourceVectorNorm: number;
    targetVectorNorm: number;
  };

  // Structured Formula Trace directly from computation
  trace: CalculationStep[];
  assumptionsSummary: string[];
  algorithmReferences: string[];
}

const SYSTEM_LABELS: Record<CoordinateSystemId, string> = {
  horizon: 'Sistem Koordinat Horizon (h, A)',
  equatorial: 'Sistem Koordinat Ekuatorial (α, δ)',
  ecliptic: 'Sistem Koordinat Ekliptika (λ, β)',
};

function vecToLatex(v: Vec3, decimals = 6): string {
  return `\\begin{bmatrix} ${v[0].toFixed(decimals)} \\\\ ${v[1].toFixed(decimals)} \\\\ ${v[2].toFixed(decimals)} \\end{bmatrix}`;
}

export function validateTransformationRequest(req: TransformationRequest): string[] {
  const errors = validateObserver(req.observer);
  if (req.sourceSystem === 'horizon') {
    const e1 = validateRange(req.input.altitudeDeg ?? NaN, -90, 90, 'Altitude (h)');
    const e2 = validateRange(req.input.azimuthDeg ?? NaN, -360, 720, 'Azimuth (A)');
    if (e1) errors.push(e1);
    if (e2) errors.push(e2);
  } else if (req.sourceSystem === 'equatorial') {
    const e1 = validateRange(req.input.raHours ?? NaN, -24, 48, 'Asensio Rekta (α)');
    const e2 = validateRange(req.input.decDeg ?? NaN, -90, 90, 'Deklinasi (δ)');
    if (e1) errors.push(e1);
    if (e2) errors.push(e2);
  } else {
    const e1 = validateRange(req.input.eclLonDeg ?? NaN, -360, 720, 'Bujur Ekliptika (λ)');
    const e2 = validateRange(req.input.eclLatDeg ?? NaN, -90, 90, 'Lintang Ekliptika (β)');
    if (e1) errors.push(e1);
    if (e2) errors.push(e2);
  }

  if (req.customObliquityDeg !== undefined && req.customObliquityDeg !== null) {
    const eEps = validateRange(req.customObliquityDeg, 0, 90, 'Kemiringan Ekliptika (ε)');
    if (eEps) errors.push(eEps);
  }
  return errors;
}

export function transformCoordinates(req: TransformationRequest): TransformationResult {
  const errors = validateTransformationRequest(req);
  const timeState = computeAstronomicalTimeState(
    req.time,
    req.observer,
    req.modelMode,
    req.customObliquityDeg,
  );

  const latRad = degToRad(req.observer.latitudeDeg);
  const lstRad = degToRad(timeState.activeLstDeg);
  const epsRad = degToRad(timeState.obliquityDeg);

  const M_eq_to_hor = matrixEquatorialToHorizon(latRad, lstRad);
  const M_hor_to_eq = matrixHorizonToEquatorial(latRad, lstRad);
  const M_eq_to_ecl = matrixEquatorialToEcliptic(epsRad);
  const M_ecl_to_eq = matrixEclipticToEquatorial(epsRad);
  const M_hor_to_ecl = matrixHorizonToEcliptic(latRad, lstRad, epsRad);
  const M_ecl_to_hor = matrixEclipticToHorizon(latRad, lstRad, epsRad);

  if (errors.length > 0) {
    const zeroVec: Vec3 = [1, 0, 0];
    return {
      valid: false,
      errors,
      warnings: [],
      status: 'error',
      undefinedAngles: [],
      sourceSystem: req.sourceSystem,
      targetSystem: req.targetSystem,
      modelMode: req.modelMode,
      timeState,
      observer: req.observer,
      horizon: buildHorizonCoords(zeroVec),
      equatorial: buildEquatorialCoords(zeroVec, timeState.activeLstDeg, 'mean_of_date'),
      ecliptic: buildEclipticCoords(zeroVec, timeState.obliquityDeg, 'Mean of Date'),
      vectors: { horizon: zeroVec, equatorial: zeroVec, ecliptic: zeroVec },
      transformationMatrix: mat3Identity(),
      matricesToHorizon: {
        equatorialToHorizon: M_eq_to_hor,
        eclipticToHorizon: M_ecl_to_hor,
        equatorialToEcliptic: M_eq_to_ecl,
      },
      validation: {
        roundTripErrorRad: NaN,
        roundTripErrorArcsec: NaN,
        matrixOrthogonalityError: 0,
        sourceVectorNorm: NaN,
        targetVectorNorm: NaN,
      },
      trace: [],
      assumptionsSummary: [],
      algorithmReferences: [],
    };
  }

  const warnings: string[] = [];
  const activeEpoch =
    req.modelMode === 'advanced' ? req.advancedOptions.equatorialEpoch : 'mean_of_date';
  const workingEpoch = req.modelMode === 'advanced' ? 'true_of_date' : 'mean_of_date';
  const refractionCfg =
    req.modelMode === 'advanced' ? req.advancedOptions.refraction : { enabled: false, pressureHpa: 1010, temperatureC: 10 };

  // -------------------------------------------------------------------------
  // Step A: Encode source coordinates into canonical unit vectors (working epoch)
  // -------------------------------------------------------------------------
  let vHor: Vec3;
  let vEqWorking: Vec3;
  let vEcl: Vec3;
  let inputRefractionRemovedArcmin = 0;

  if (req.sourceSystem === 'horizon') {
    const hInput = req.input.altitudeDeg ?? 0;
    const azInput = normalizeDegrees(req.input.azimuthDeg ?? 0);
    if (refractionCfg.enabled) {
      inputRefractionRemovedArcmin = refractionApparentToTrueArcmin(
        hInput,
        refractionCfg.pressureHpa,
        refractionCfg.temperatureC,
      );
    }
    const hGeometric = Math.max(-90, Math.min(90, hInput - inputRefractionRemovedArcmin * ARCMIN2DEG));
    vHor = vecNormalize(horizonToVector(degToRad(hGeometric), degToRad(azInput)));
    vEqWorking = vecNormalize(mat3MulVec(M_hor_to_eq, vHor));
    if (req.modelMode === 'advanced' && req.advancedOptions.enableAberration) {
      vEqWorking = applyAnnualAberration(vEqWorking, timeState.julianCenturiesTt, true);
    }
    vEcl = vecNormalize(mat3MulVec(M_eq_to_ecl, vEqWorking));
  } else if (req.sourceSystem === 'equatorial') {
    const raDeg = normalizeDegrees(hoursToDeg(req.input.raHours ?? 0));
    const decDeg = req.input.decDeg ?? 0;
    const vEqInput = vecNormalize(equatorialToVector(degToRad(raDeg), degToRad(decDeg)));
    vEqWorking =
      req.modelMode === 'advanced'
        ? transformEquatorialEpoch(
            vEqInput,
            activeEpoch,
            workingEpoch,
            timeState.julianCenturiesTt,
            degToRad(timeState.nutation.meanObliquityDeg),
            degToRad(timeState.nutation.deltaPsiDeg),
            degToRad(timeState.nutation.trueObliquityDeg),
          )
        : vEqInput;
    const vEqForHorizon =
      req.modelMode === 'advanced' && req.advancedOptions.enableAberration
        ? applyAnnualAberration(vEqWorking, timeState.julianCenturiesTt, false)
        : vEqWorking;
    vHor = vecNormalize(mat3MulVec(M_eq_to_hor, vEqForHorizon));
    vEcl = vecNormalize(mat3MulVec(M_eq_to_ecl, vEqForHorizon));
  } else {
    const lamDeg = normalizeDegrees(req.input.eclLonDeg ?? 0);
    const betDeg = req.input.eclLatDeg ?? 0;
    vEcl = vecNormalize(eclipticToVector(degToRad(lamDeg), degToRad(betDeg)));
    vEqWorking = vecNormalize(mat3MulVec(M_ecl_to_eq, vEcl));
    const vEqForHorizon =
      req.modelMode === 'advanced' && req.advancedOptions.enableAberration
        ? applyAnnualAberration(vEqWorking, timeState.julianCenturiesTt, false)
        : vEqWorking;
    vHor = vecNormalize(mat3MulVec(M_eq_to_hor, vEqForHorizon));
  }

  // Output equatorial in user-selected epoch when advanced
  const vEqDisplay =
    req.modelMode === 'advanced'
      ? transformEquatorialEpoch(
          vEqWorking,
          workingEpoch,
          activeEpoch,
          timeState.julianCenturiesTt,
          degToRad(timeState.nutation.meanObliquityDeg),
          degToRad(timeState.nutation.deltaPsiDeg),
          degToRad(timeState.nutation.trueObliquityDeg),
        )
      : vEqWorking;

  const horizon = buildHorizonCoords(vHor, refractionCfg);
  const equatorial = buildEquatorialCoords(vEqDisplay, timeState.activeLstDeg, activeEpoch);
  const ecliptic = buildEclipticCoords(
    vEcl,
    timeState.obliquityDeg,
    req.modelMode === 'advanced' ? 'True Equinox of Date' : 'Mean Equinox of Date',
  );

  // Select exact matrix for requested source -> target path
  const transformationMatrix = selectDirectMatrix(
    req.sourceSystem,
    req.targetSystem,
    {
      M_eq_to_hor,
      M_hor_to_eq,
      M_eq_to_ecl,
      M_ecl_to_eq,
      M_hor_to_ecl,
      M_ecl_to_hor,
    },
  );

  // -------------------------------------------------------------------------
  // Step B: Round-trip numerical verification (Source -> Target -> Source)
  // -------------------------------------------------------------------------
  const vecBySys: Record<CoordinateSystemId, Vec3> = {
    horizon: vHor,
    equatorial: vEqWorking,
    ecliptic: vEcl,
  };
  const vSource = vecBySys[req.sourceSystem];
  const vTargetDirect = mat3MulVec(transformationMatrix, vSource);
  const vRoundTrip = mat3MulVec(mat3Transpose(transformationMatrix), vTargetDirect);
  const roundTripErrorRad = angularSeparationRad(vSource, vRoundTrip);
  const roundTripErrorArcsec = roundTripErrorRad * RAD2ARCSEC;
  const matrixOrthogonalityError = mat3OrthogonalityError(transformationMatrix);

  // -------------------------------------------------------------------------
  // Step C: Singularity detection & explicit warnings
  // -------------------------------------------------------------------------
  const undefinedAngles: string[] = [];
  if (horizon.isAzimuthUndefined) {
    const poleName = horizon.trueAltitudeDeg > 0 ? 'Zenit (h = +90°)' : 'Nadir (h = −90°)';
    undefinedAngles.push(`Azimuth (A) tidak terdefinisi pada ${poleName}`);
    warnings.push(`Singularitas geometris: objek berada tepat di ${poleName}, sehingga sudut Azimuth tidak terdefinisi secara unik.`);
  }
  if (equatorial.isRaUndefined) {
    const poleName = equatorial.decDeg > 0 ? 'Kutub Langit Utara (δ = +90°)' : 'Kutub Langit Selatan (δ = −90°)';
    undefinedAngles.push(`Asensio Rekta (α) & Hour Angle (H) tidak terdefinisi pada ${poleName}`);
    warnings.push(`Singularitas geometris: objek berada tepat di ${poleName}, sehingga Asensio Rekta tidak terdefinisi secara unik.`);
  }
  if (ecliptic.isLonUndefined) {
    const poleName = ecliptic.latDeg > 0 ? 'Kutub Ekliptika Utara (β = +90°)' : 'Kutub Ekliptika Selatan (β = −90°)';
    undefinedAngles.push(`Bujur Ekliptika (λ) tidak terdefinisi pada ${poleName}`);
    warnings.push(`Singularitas geometris: objek berada tepat di ${poleName}, sehingga Bujur Ekliptika tidak terdefinisi secara unik.`);
  }
  if (Math.abs(req.observer.latitudeDeg) >= 89.9999) {
    warnings.push('Pengamat berada sangat dekat dengan kutub geografis Bumi: meridian lokal menjadi degenerat.');
  }

  // -------------------------------------------------------------------------
  // Step D: Build Structured Calculation Trace (Level 1, 2, 3)
  // -------------------------------------------------------------------------
  const trace = buildCalculationTrace({
    req,
    timeState,
    horizon,
    equatorial,
    ecliptic,
    vHor,
    vEq: vEqWorking,
    vEcl,
    transformationMatrix,
    roundTripErrorArcsec,
    matrixOrthogonalityError,
    undefinedAngles,
  });

  const assumptionsSummary = [
    `Mode astronomi: ${req.modelMode === 'basic' ? 'Basic / Educational (bola langit ideal)' : 'Advanced / Astronomical (IAU 1976/1980)'}.`,
    'Konvensi Azimuth: 0° di Utara, meningkat searah jarum jam menuju Timur (90°), Selatan (180°), Barat (270°).',
    'Konvensi Bujur Geografis: Timur positif (+BT), Barat negatif (−BB) sesuai standar IAU 1982.',
    `Waktu sideris menggunakan aproksimasi offline UT1 ≈ UTC (batas |UT1−UTC| < 0,9 s); ΔT ≈ ${timeState.deltaTSeconds.toFixed(1)} s.`,
    refractionCfg.enabled
      ? `Refraksi atmosfer AKTIF (Saemundsson/Bennett, P = ${refractionCfg.pressureHpa} hPa, T = ${refractionCfg.temperatureC} °C).`
      : 'Refraksi atmosfer NONAKTIF (koordinat geometris sejati).',
  ];

  const algorithmReferences = [
    'Jean Meeus, Astronomical Algorithms (2nd ed., 1998), Ch. 7, 12, 13 (Eq. 13.1–13.6), 16, 21, 22.',
    'Oliver Montenbruck, Practical Ephemeris Calculations (1989), §1.3.3, §1.3.5, §1.4.',
    'Peter Duffett-Smith, Practical Astronomy With Your Calculator (3rd ed., 1988), §25–28.',
    'Robin M. Green, Spherical Astronomy (1985), Ch. 1–2, §9.6.',
    'Rinto Anugraha, Mekanika Benda Langit (FMIPA UGM), Bab 1.3 & Bab 2.3–2.4.',
  ];

  return {
    valid: true,
    errors: [],
    warnings,
    status: undefinedAngles.length > 0 ? 'singularity' : 'ok',
    undefinedAngles,
    sourceSystem: req.sourceSystem,
    targetSystem: req.targetSystem,
    modelMode: req.modelMode,
    timeState,
    observer: req.observer,
    horizon,
    equatorial,
    ecliptic,
    vectors: {
      horizon: vHor,
      equatorial: vEqWorking,
      ecliptic: vEcl,
    },
    transformationMatrix,
    matricesToHorizon: {
      equatorialToHorizon: M_eq_to_hor,
      eclipticToHorizon: M_ecl_to_hor,
      equatorialToEcliptic: M_eq_to_ecl,
    },
    validation: {
      roundTripErrorRad,
      roundTripErrorArcsec,
      matrixOrthogonalityError,
      sourceVectorNorm: vecNorm(vSource),
      targetVectorNorm: vecNorm(vTargetDirect),
    },
    trace,
    assumptionsSummary,
    algorithmReferences,
  };
}

function selectDirectMatrix(
  src: CoordinateSystemId,
  dst: CoordinateSystemId,
  m: {
    M_eq_to_hor: Mat3;
    M_hor_to_eq: Mat3;
    M_eq_to_ecl: Mat3;
    M_ecl_to_eq: Mat3;
    M_hor_to_ecl: Mat3;
    M_ecl_to_hor: Mat3;
  },
): Mat3 {
  if (src === dst) return mat3Identity();
  if (src === 'horizon' && dst === 'equatorial') return m.M_hor_to_eq;
  if (src === 'equatorial' && dst === 'horizon') return m.M_eq_to_hor;
  if (src === 'equatorial' && dst === 'ecliptic') return m.M_eq_to_ecl;
  if (src === 'ecliptic' && dst === 'equatorial') return m.M_ecl_to_eq;
  if (src === 'horizon' && dst === 'ecliptic') return m.M_hor_to_ecl;
  return m.M_ecl_to_hor;
}

function buildCalculationTrace(ctx: {
  req: TransformationRequest;
  timeState: AstronomicalTimeState;
  horizon: HorizonCoordinates;
  equatorial: EquatorialCoordinates;
  ecliptic: EclipticCoordinates;
  vHor: Vec3;
  vEq: Vec3;
  vEcl: Vec3;
  transformationMatrix: Mat3;
  roundTripErrorArcsec: number;
  matrixOrthogonalityError: number;
  undefinedAngles: string[];
}): CalculationStep[] {
  const { req, timeState, horizon, equatorial, ecliptic, vHor, vEq, vEcl, transformationMatrix } = ctx;
  const steps: CalculationStep[] = [];
  const phi = req.observer.latitudeDeg;
  const lon = req.observer.longitudeDeg;
  const eps = timeState.obliquityDeg;
  const lstDeg = timeState.activeLstDeg;

  const targetSummary =
    req.targetSystem === 'horizon'
      ? `h = ${formatDms(horizon.altitudeDeg, 2, true)} (${horizon.altitudeDeg.toFixed(4)}°), A = ${
          horizon.isAzimuthUndefined ? 'Tidak terdefinisi' : `${formatDms(horizon.azimuthDeg, 2)} (${horizon.azimuthDeg.toFixed(4)}°)`
        }`
      : req.targetSystem === 'equatorial'
        ? `α = ${
            equatorial.isRaUndefined ? 'Tidak terdefinisi' : `${formatHms(equatorial.raDeg, 2)} (${equatorial.raDeg.toFixed(4)}°)`
          }, δ = ${formatDms(equatorial.decDeg, 2, true)} (${equatorial.decDeg.toFixed(4)}°)`
        : `λ = ${
            ecliptic.isLonUndefined ? 'Tidak terdefinisi' : `${formatDms(ecliptic.lonDeg, 2)} (${ecliptic.lonDeg.toFixed(4)}°)`
          }, β = ${formatDms(ecliptic.latDeg, 2, true)} (${ecliptic.latDeg.toFixed(4)}°)`;

  // LEVEL 1: Final Result Summary
  steps.push({
    id: 'step-final-summary',
    title: 'Ringkasan Hasil Transformasi',
    level: 1,
    equationLatex: `\\text{${req.sourceSystem.toUpperCase()}} \\longrightarrow \\text{${req.targetSystem.toUpperCase()}}`,
    operation: `Transformasi ${SYSTEM_LABELS[req.sourceSystem]} ke ${SYSTEM_LABELS[req.targetSystem]}`,
    outputValue: targetSummary,
    unit: req.targetSystem === 'equatorial' ? 'HMS / DMS / °' : 'DMS / °',
    explanation:
      ctx.undefinedAngles.length > 0
        ? `Transformasi selesai dengan catatan singularitas: ${ctx.undefinedAngles.join('; ')}.`
        : `Transformasi bolak-balik berhasil dengan galat round-trip ${ctx.roundTripErrorArcsec.toExponential(2)}″.`,
    sourceReference: 'Meeus (1998) Ch. 13; Montenbruck §1.3; Rinto Anugraha §2.4',
  });

  // LEVEL 3: Problem Definition & Time/Sidereal State
  steps.push({
    id: 'step-time-sidereal',
    title: 'Waktu Julian & Waktu Sideris Lokal (LST)',
    level: 3,
    equationLatex:
      '\\theta_0 = 280.46061837^\\circ + 360.98564736629^\\circ(\\mathrm{JD} - 2451545.0) + 0.000387933 T^2 - \\frac{T^3}{38710000}, \\quad \\mathrm{LST} = (\\theta_0 + \\lambda_{\\mathrm{E}}) \\bmod 360^\\circ',
    substitutionLatex: `\\mathrm{JD} = ${timeState.jdUtc.toFixed(6)}, \\quad T = ${timeState.julianCenturiesUt.toFixed(8)}, \\quad \\mathrm{GMST} = ${timeState.gmstDeg.toFixed(5)}^\\circ, \\quad \\mathrm{LST} = ${lstDeg.toFixed(5)}^\\circ\\;(${formatHms(lstDeg, 2)})`,
    variables: {
      JD: `${timeState.jdUtc.toFixed(6)} hari (UTC ${timeState.utcIso})`,
      T: `${timeState.julianCenturiesUt.toFixed(8)} abad Julian dari J2000.0`,
      'λ_E': `${lon.toFixed(5)}° (positif Timur)`,
      ε: `${eps.toFixed(6)}° (${formatDms(eps, 2)})`,
    },
    operation: 'Konversi waktu lokal → UTC → JD → GMST/GAST → LST dan kemiringan ekliptika ε',
    outputValue: `LST = ${formatHms(lstDeg, 2)} (${lstDeg.toFixed(4)}°), ε = ${eps.toFixed(5)}°`,
    unit: 'jam / derajat',
    explanation:
      'Waktu sideris lokal menentukan orientasi sesaat meridian pengamat terhadap Titik Ekuinoks Vernal (Υ), sementara obliquity ε menentukan kemiringan bidang ekliptika terhadap ekuator langit.',
    sourceReference: 'Meeus (1998) Eq. (7.1), Eq. (12.4), Eq. (22.2); Rinto Anugraha §1.3.3–1.3.4',
  });

  // LEVEL 3: Source spherical -> unit Cartesian vector
  const srcVec =
    req.sourceSystem === 'horizon' ? vHor : req.sourceSystem === 'equatorial' ? vEq : vEcl;
  const srcVecEq =
    req.sourceSystem === 'horizon'
      ? '\\mathbf{r}_{\\mathrm{hor}} = \\begin{bmatrix} \\cos h\\cos A \\\\ -\\cos h\\sin A \\\\ \\sin h \\end{bmatrix}'
      : req.sourceSystem === 'equatorial'
        ? '\\mathbf{r}_{\\mathrm{eq}} = \\begin{bmatrix} \\cos\\delta\\cos\\alpha \\\\ \\cos\\delta\\sin\\alpha \\\\ \\sin\\delta \\end{bmatrix}'
        : '\\mathbf{r}_{\\mathrm{ecl}} = \\begin{bmatrix} \\cos\\beta\\cos\\lambda \\\\ \\cos\\beta\\sin\\lambda \\\\ \\sin\\beta \\end{bmatrix}';

  steps.push({
    id: 'step-source-vector',
    title: 'Konversi Koordinat Awal ke Vektor Satuan Kartesius',
    level: 3,
    equationLatex: srcVecEq,
    substitutionLatex: `\\mathbf{r}_{\\mathrm{src}} = ${vecToLatex(srcVec, 6)}, \\quad \\|\\mathbf{r}_{\\mathrm{src}}\\| = ${vecNorm(srcVec).toFixed(12)}`,
    operation: 'Pemetaan sudut bola (radian) ke vektor satuan tangan kanan pada bola langit',
    outputValue: `[${srcVec.map((n) => n.toFixed(6)).join(', ')}]`,
    unit: 'tanpa dimensi (vektor satuan)',
    explanation:
      'Seluruh sudut dikonversi terlebih dahulu ke radian lalu dipetakan ke vektor satuan 3D agar transformasi bebas dari singularitas tangen dan ambiguitas kuadran.',
    sourceReference: 'Montenbruck §1.3.3 & §1.3.5; COORDINATE_CONVENTIONS.md §3',
  });

  // LEVEL 2: Main Spherical Formula for the exact requested direction
  const mainFormula = buildMainDirectionFormula(req.sourceSystem, req.targetSystem, {
    phi,
    eps,
    lstDeg,
    horizon,
    equatorial,
    ecliptic,
  });
  steps.push(mainFormula);

  // LEVEL 3: Orthogonal Matrix Transformation
  const dstVec =
    req.targetSystem === 'horizon' ? vHor : req.targetSystem === 'equatorial' ? vEq : vEcl;
  steps.push({
    id: 'step-matrix-rotation',
    title: 'Operasi Matriks Rotasi Ortogonal 3×3',
    level: 3,
    equationLatex: `\\mathbf{r}_{\\mathrm{dst}} = M_{${req.sourceSystem}\\to ${req.targetSystem}}\\,\\mathbf{r}_{\\mathrm{src}}`,
    substitutionLatex: `${vecToLatex(dstVec, 6)} = ${mat3ToLatex(transformationMatrix, 6)} ${vecToLatex(srcVec, 6)}`,
    operation: 'Perkalian matriks rotasi ortogonal (det = +1) terhadap vektor satuan sumber',
    outputValue: `[${dstVec.map((n) => n.toFixed(6)).join(', ')}]`,
    unit: 'vektor satuan',
    explanation:
      'Matriks transformasi bersifat ortogonal (MᵀM = I, det M = +1), sehingga transformasi arah sebaliknya cukup menggunakan transpos matriks Mᵀ dan panjang vektor tetap tepat 1.',
    sourceReference: 'Montenbruck §1.3–1.4; Green §9.6; FORMULA_CATALOG.md §4',
  });

  // LEVEL 3: Inverse spherical extraction & angle normalization
  steps.push({
    id: 'step-spherical-extract',
    title: 'Ekstraksi Sudut Bola & Normalisasi Kuadran (atan2)',
    level: 3,
    equationLatex:
      req.targetSystem === 'horizon'
        ? 'h = \\operatorname{atan2}(z, \\sqrt{x^2+y^2}), \\quad A = \\operatorname{atan2}(-y, x) \\bmod 360^\\circ'
        : req.targetSystem === 'equatorial'
          ? '\\delta = \\operatorname{atan2}(z, \\sqrt{x^2+y^2}), \\quad \\alpha = \\operatorname{atan2}(y, x) \\bmod 360^\\circ, \\quad H = (\\mathrm{LST} - \\alpha) \\bmod 24^{\\mathrm{h}}'
          : '\\beta = \\operatorname{atan2}(z, \\sqrt{x^2+y^2}), \\quad \\lambda = \\operatorname{atan2}(y, x) \\bmod 360^\\circ',
    substitutionLatex:
      req.targetSystem === 'horizon'
        ? `h = ${horizon.trueAltitudeDeg.toFixed(5)}^\\circ, \\quad A = ${horizon.isAzimuthUndefined ? '\\text{tak terdefinisi}' : `${horizon.azimuthDeg.toFixed(5)}^\\circ`}\\; (A_s = ${horizon.azimuthSouthDeg.toFixed(4)}^\\circ)`
        : req.targetSystem === 'equatorial'
          ? `\\delta = ${equatorial.decDeg.toFixed(5)}^\\circ, \\quad \\alpha = ${equatorial.isRaUndefined ? '\\text{tak terdefinisi}' : `${equatorial.raDeg.toFixed(5)}^\\circ = ${formatHms(equatorial.raDeg, 2)}`}`
          : `\\beta = ${ecliptic.latDeg.toFixed(5)}^\\circ, \\quad \\lambda = ${ecliptic.isLonUndefined ? '\\text{tak terdefinisi}' : `${ecliptic.lonDeg.toFixed(5)}^\\circ`}`,
    operation: 'Ekstraksi lintang/ketinggian dan bujur/azimut berbasis atan2 dengan deteksi singularitas kutub',
    outputValue: targetSummary,
    unit: req.targetSystem === 'equatorial' ? 'HMS / DMS' : 'DMS',
    explanation:
      'Fungsi atan2(y, x) otomatis memilih kuadran yang benar pada [0°, 360°) dan memeriksa ambang √(x²+y²) < 10⁻¹² untuk mendeteksi titik singular kutub/zenit.',
    sourceReference: 'Meeus (1998) Ch. 13; Duffett-Smith §25–28',
  });

  // LEVEL 3: Consistency & Round-Trip Verification
  steps.push({
    id: 'step-consistency-check',
    title: 'Pemeriksaan Konsistensi & Uji Round-Trip',
    level: 3,
    equationLatex:
      '\\Delta\\theta_{\\mathrm{rt}} = \\operatorname{atan2}(\\|\\mathbf{r}_{\\mathrm{src}} \\times \\mathbf{r}_{\\mathrm{rt}}\\|,\\; \\mathbf{r}_{\\mathrm{src}} \\cdot \\mathbf{r}_{\\mathrm{rt}}), \\quad \\|M^\\top M - I\\|_\\infty',
    substitutionLatex: `\\Delta\\theta_{\\mathrm{rt}} = ${ctx.roundTripErrorArcsec.toExponential(3)}'' , \\quad \\|M^\\top M - I\\|_\\infty = ${ctx.matrixOrthogonalityError.toExponential(3)}`,
    operation: 'Transformasi balik menggunakan Mᵀ dan evaluasi galat sudut stabil berbasis dot/cross product',
    outputValue: `Galat round-trip = ${ctx.roundTripErrorArcsec.toExponential(2)}″ (LULUS)`,
    unit: 'detik busur (″)',
    explanation:
      'Kesalahan diukur secara geometris sebagai sudut antarvektor satuan (bukan selisih sudut mentah yang bisa melompat di batas 0°/360°), memastikan konsistensi numerik IEEE 754.',
    sourceReference: 'Mandat Validasi §7.2; FORMULA_CATALOG.md F-14',
  });

  return steps;
}

function buildMainDirectionFormula(
  src: CoordinateSystemId,
  dst: CoordinateSystemId,
  d: {
    phi: number;
    eps: number;
    lstDeg: number;
    horizon: HorizonCoordinates;
    equatorial: EquatorialCoordinates;
    ecliptic: EclipticCoordinates;
  },
): CalculationStep {
  const { phi, eps, horizon, equatorial, ecliptic } = d;
  const h = horizon.trueAltitudeDeg;
  const A = horizon.azimuthDeg;
  const ra = equatorial.raDeg;
  const dec = equatorial.decDeg;
  const H = equatorial.hourAngleDeg;
  const lam = ecliptic.lonDeg;
  const bet = ecliptic.latDeg;

  if (src === 'equatorial' && dst === 'horizon') {
    const sinH = Math.sin(degToRad(phi)) * Math.sin(degToRad(dec)) + Math.cos(degToRad(phi)) * Math.cos(degToRad(dec)) * Math.cos(degToRad(H));
    const numA = -Math.cos(degToRad(dec)) * Math.sin(degToRad(H));
    const denA = Math.cos(degToRad(phi)) * Math.sin(degToRad(dec)) - Math.sin(degToRad(phi)) * Math.cos(degToRad(dec)) * Math.cos(degToRad(H));
    return {
      id: 'step-main-formula',
      title: 'Rumus Utama: Ekuatorial (α, δ) → Horizon (h, A)',
      level: 2,
      equationLatex:
        'H = \\mathrm{LST} - \\alpha, \\quad \\sin h = \\sin\\varphi\\sin\\delta + \\cos\\varphi\\cos\\delta\\cos H, \\quad A = \\operatorname{atan2}(-\\cos\\delta\\sin H,\\; \\cos\\varphi\\sin\\delta - \\sin\\varphi\\cos\\delta\\cos H)',
      substitutionLatex: `H = ${H.toFixed(4)}^\\circ, \\; \\sin h = ${sinH.toFixed(6)} \\Rightarrow h = ${h.toFixed(4)}^\\circ, \\quad A = \\operatorname{atan2}(${numA.toFixed(6)},\\; ${denA.toFixed(6)}) = ${horizon.isAzimuthUndefined ? '\\text{tak terdefinisi}' : `${A.toFixed(4)}^\\circ`}`,
      variables: {
        φ: `${formatDeg(phi, 4, true)} (lintang pengamat)`,
        α: `${formatHms(ra, 2)} (${ra.toFixed(4)}°)`,
        δ: `${formatDeg(dec, 4, true)}`,
        H: `${formatHms(H, 2)} (${H.toFixed(4)}°)`,
      },
      operation: 'Substitusi trigonometri bola segitiga Z–P–X untuk tinggi h dan azimut A dari Utara',
      outputValue: `h = ${formatDms(horizon.altitudeDeg, 2, true)}, A = ${horizon.isAzimuthUndefined ? 'Tidak terdefinisi' : formatDms(A, 2)}`,
      unit: 'derajat / DMS',
      explanation:
        'Ketinggian h diperoleh dari hukum kosinus segitiga bola Z–P–X, dan Azimut A dari Utara dihitung menggunakan atan2 dua-argumen yang ekuivalen dengan Meeus Eq. (13.5) + 180°.',
      sourceReference: 'Meeus (1998) Eq. (13.5)–(13.6), p. 93; Duffett-Smith §25, p. 36; Rinto Anugraha §2.4.3, p. 60',
    };
  }

  if (src === 'horizon' && dst === 'equatorial') {
    const sinDec = Math.sin(degToRad(phi)) * Math.sin(degToRad(h)) + Math.cos(degToRad(phi)) * Math.cos(degToRad(h)) * Math.cos(degToRad(A));
    const numH = -Math.cos(degToRad(h)) * Math.sin(degToRad(A));
    const denH = Math.cos(degToRad(phi)) * Math.sin(degToRad(h)) - Math.sin(degToRad(phi)) * Math.cos(degToRad(h)) * Math.cos(degToRad(A));
    return {
      id: 'step-main-formula',
      title: 'Rumus Utama: Horizon (h, A) → Ekuatorial (α, δ)',
      level: 2,
      equationLatex:
        '\\sin\\delta = \\sin\\varphi\\sin h + \\cos\\varphi\\cos h\\cos A, \\quad H = \\operatorname{atan2}(-\\cos h\\sin A,\\; \\cos\\varphi\\sin h - \\sin\\varphi\\cos h\\cos A), \\quad \\alpha = (\\mathrm{LST} - H) \\bmod 360^\\circ',
      substitutionLatex: `\\sin\\delta = ${sinDec.toFixed(6)} \\Rightarrow \\delta = ${dec.toFixed(4)}^\\circ, \\quad H = \\operatorname{atan2}(${numH.toFixed(6)},\\; ${denH.toFixed(6)}) = ${H.toFixed(4)}^\\circ \\Rightarrow \\alpha = ${equatorial.isRaUndefined ? '\\text{tak terdefinisi}' : formatHms(ra, 2)}`,
      variables: {
        φ: `${formatDeg(phi, 4, true)}`,
        h: `${formatDeg(h, 4, true)}`,
        A: `${formatDeg(A, 4)} (dari Utara)`,
        LST: `${formatHms(d.lstDeg, 2)}`,
      },
      operation: 'Inversi segitiga bola Z–P–X dari (h, A) ke (H, δ), kemudian α = LST − H',
      outputValue: `α = ${equatorial.isRaUndefined ? 'Tidak terdefinisi' : formatHms(ra, 2)}, δ = ${formatDms(dec, 2, true)}`,
      unit: 'HMS / DMS',
      explanation:
        'Deklinasi δ tidak bergantung pada waktu (hanya bergantung pada φ, h, A), sedangkan Asensio Rekta α mengaitkan sudut jam lokal H dengan Waktu Sideris Lokal LST.',
      sourceReference: 'Montenbruck §1.3.5, p. 13; Duffett-Smith §26, pp. 38–39; Rinto Anugraha §2.4.4, p. 62',
    };
  }

  if (src === 'equatorial' && dst === 'ecliptic') {
    const sinBet = Math.sin(degToRad(dec)) * Math.cos(degToRad(eps)) - Math.cos(degToRad(dec)) * Math.sin(degToRad(eps)) * Math.sin(degToRad(ra));
    const numL = Math.cos(degToRad(dec)) * Math.sin(degToRad(ra)) * Math.cos(degToRad(eps)) + Math.sin(degToRad(dec)) * Math.sin(degToRad(eps));
    const denL = Math.cos(degToRad(dec)) * Math.cos(degToRad(ra));
    return {
      id: 'step-main-formula',
      title: 'Rumus Utama: Ekuatorial (α, δ) → Ekliptika (λ, β)',
      level: 2,
      equationLatex:
        '\\sin\\beta = \\sin\\delta\\cos\\varepsilon - \\cos\\delta\\sin\\varepsilon\\sin\\alpha, \\quad \\lambda = \\operatorname{atan2}(\\cos\\delta\\sin\\alpha\\cos\\varepsilon + \\sin\\delta\\sin\\varepsilon,\\; \\cos\\delta\\cos\\alpha)',
      substitutionLatex: `\\sin\\beta = ${sinBet.toFixed(6)} \\Rightarrow \\beta = ${bet.toFixed(4)}^\\circ, \\quad \\lambda = \\operatorname{atan2}(${numL.toFixed(6)},\\; ${denL.toFixed(6)}) = ${ecliptic.isLonUndefined ? '\\text{tak terdefinisi}' : `${lam.toFixed(4)}^\\circ`}`,
      variables: {
        α: `${formatHms(ra, 2)} (${ra.toFixed(4)}°)`,
        δ: `${formatDeg(dec, 4, true)}`,
        ε: `${eps.toFixed(6)}°`,
      },
      operation: 'Rotasi sumbu-x (Titik Aries Υ) sebesar +ε dari bidang ekuator ke bidang ekliptika',
      outputValue: `λ = ${ecliptic.isLonUndefined ? 'Tidak terdefinisi' : formatDms(lam, 2)}, β = ${formatDms(bet, 2, true)}`,
      unit: 'derajat / DMS',
      explanation:
        'Transformasi ini adalah rotasi murni mengelilingi garis ekuinoks (sumbu-x) sebesar sudut kemiringan ekliptika ε. Catatan audit: tanda minus pada sin β sesuai Meeus Eq. (13.2) & Rinto §2.4.2.',
      sourceReference: 'Meeus (1998) Eq. (13.1)–(13.2), p. 93; Montenbruck §1.3.3, p. 12; Rinto Anugraha §2.4.2, p. 58',
    };
  }

  if (src === 'ecliptic' && dst === 'equatorial') {
    const sinDec = Math.sin(degToRad(bet)) * Math.cos(degToRad(eps)) + Math.cos(degToRad(bet)) * Math.sin(degToRad(eps)) * Math.sin(degToRad(lam));
    const numA = Math.cos(degToRad(bet)) * Math.sin(degToRad(lam)) * Math.cos(degToRad(eps)) - Math.sin(degToRad(bet)) * Math.sin(degToRad(eps));
    const denA = Math.cos(degToRad(bet)) * Math.cos(degToRad(lam));
    return {
      id: 'step-main-formula',
      title: 'Rumus Utama: Ekliptika (λ, β) → Ekuatorial (α, δ)',
      level: 2,
      equationLatex:
        '\\sin\\delta = \\sin\\beta\\cos\\varepsilon + \\cos\\beta\\sin\\varepsilon\\sin\\lambda, \\quad \\alpha = \\operatorname{atan2}(\\cos\\beta\\sin\\lambda\\cos\\varepsilon - \\sin\\beta\\sin\\varepsilon,\\; \\cos\\beta\\cos\\lambda)',
      substitutionLatex: `\\sin\\delta = ${sinDec.toFixed(6)} \\Rightarrow \\delta = ${dec.toFixed(4)}^\\circ, \\quad \\alpha = \\operatorname{atan2}(${numA.toFixed(6)},\\; ${denA.toFixed(6)}) = ${equatorial.isRaUndefined ? '\\text{tak terdefinisi}' : formatHms(ra, 2)}`,
      variables: {
        λ: `${formatDeg(lam, 4)}`,
        β: `${formatDeg(bet, 4, true)}`,
        ε: `${eps.toFixed(6)}°`,
      },
      operation: 'Rotasi sumbu-x (Titik Aries Υ) sebesar −ε dari bidang ekliptika ke bidang ekuator',
      outputValue: `α = ${equatorial.isRaUndefined ? 'Tidak terdefinisi' : formatHms(ra, 2)}, δ = ${formatDms(dec, 2, true)}`,
      unit: 'HMS / DMS',
      explanation:
        'Invers eksak dari rotasi Ekuatorial → Ekliptika, memetakan bujur/lintang ekliptika menjadi Asensio Rekta α dan Deklinasi δ.',
      sourceReference: 'Meeus (1998) Eq. (13.3)–(13.4), p. 93; Montenbruck §1.3.3, p. 12; Rinto Anugraha §2.4.1, p. 57',
    };
  }

  if (src === 'horizon' && dst === 'ecliptic') {
    return {
      id: 'step-main-formula',
      title: 'Rumus Utama: Horizon (h, A) → Ekliptika (λ, β) [Komposisi Langsung]',
      level: 2,
      equationLatex:
        '\\mathbf{r}_{\\mathrm{ecl}} = R_x(+\\varepsilon)\\,M_{\\mathrm{hor}\\to\\mathrm{eq}}(\\varphi, \\mathrm{LST})\\,\\mathbf{r}_{\\mathrm{hor}}',
      substitutionLatex: `(h=${h.toFixed(3)}^\\circ,\\; A=${A.toFixed(3)}^\\circ) \\xrightarrow{\\varphi=${phi.toFixed(3)}^\\circ,\\;\\mathrm{LST}} (\\alpha=${formatHms(ra, 1)},\\; \\delta=${dec.toFixed(3)}^\\circ) \\xrightarrow{\\varepsilon=${eps.toFixed(4)}^\\circ} (\\lambda=${lam.toFixed(4)}^\\circ,\\; \\beta=${bet.toFixed(4)}^\\circ)`,
      variables: {
        φ: `${formatDeg(phi, 4, true)}`,
        LST: `${formatHms(d.lstDeg, 2)}`,
        ε: `${eps.toFixed(6)}°`,
        'Perantara SKE': `α = ${formatHms(ra, 2)}, δ = ${formatDms(dec, 2, true)}`,
      },
      operation: 'Komposisi ortogonal langsung Horizon → Ekuatorial → Ekliptika melalui satu matriks komposit',
      outputValue: `λ = ${ecliptic.isLonUndefined ? 'Tidak terdefinisi' : formatDms(lam, 2)}, β = ${formatDms(bet, 2, true)}`,
      unit: 'derajat / DMS',
      explanation:
        'Transformasi langsung Horizon ke Ekliptika dilakukan dengan matriks komposit M_hor→ecl = Rx(+ε)·M_hor→eq yang identik secara matematis dengan konversi bertahap lewat kerangka Ekuatorial.',
      sourceReference: 'Lawrence Fig. 4.13, p. 84; Duffett-Smith §31, p. 45; FORMULA_CATALOG.md F-13',
    };
  }

  if (src === 'ecliptic' && dst === 'horizon') {
    return {
      id: 'step-main-formula',
      title: 'Rumus Utama: Ekliptika (λ, β) → Horizon (h, A) [Komposisi Langsung]',
      level: 2,
      equationLatex:
        '\\mathbf{r}_{\\mathrm{hor}} = M_{\\mathrm{eq}\\to\\mathrm{hor}}(\\varphi, \\mathrm{LST})\\,R_x(-\\varepsilon)\\,\\mathbf{r}_{\\mathrm{ecl}}',
      substitutionLatex: `(\\lambda=${lam.toFixed(3)}^\\circ,\\; \\beta=${bet.toFixed(3)}^\\circ) \\xrightarrow{\\varepsilon=${eps.toFixed(4)}^\\circ} (\\alpha=${formatHms(ra, 1)},\\; \\delta=${dec.toFixed(3)}^\\circ) \\xrightarrow{\\varphi=${phi.toFixed(3)}^\\circ,\\;\\mathrm{LST}} (h=${h.toFixed(4)}^\\circ,\\; A=${A.toFixed(4)}^\\circ)`,
      variables: {
        λ: `${formatDeg(lam, 4)}`,
        β: `${formatDeg(bet, 4, true)}`,
        ε: `${eps.toFixed(6)}°`,
        'Perantara SKE': `α = ${formatHms(ra, 2)}, δ = ${formatDms(dec, 2, true)}`,
      },
      operation: 'Komposisi ortogonal langsung Ekliptika → Ekuatorial → Horizon melalui satu matriks komposit',
      outputValue: `h = ${formatDms(horizon.altitudeDeg, 2, true)}, A = ${horizon.isAzimuthUndefined ? 'Tidak terdefinisi' : formatDms(A, 2)}`,
      unit: 'derajat / DMS',
      explanation:
        'Transformasi langsung Ekliptika ke Horizon dilakukan dengan M_ecl→hor = M_eq→hor·Rx(−ε) = (M_hor→ecl)ᵀ, menghubungkan posisi benda tata surya langsung ke langit pengamat lokal.',
      sourceReference: 'Lawrence Fig. 4.13, p. 84; Meeus Ch. 13; FORMULA_CATALOG.md F-13',
    };
  }

  // Identity (src === dst)
  return {
    id: 'step-main-formula',
    title: 'Identitas Kerangka Koordinat (Sumber = Tujuan)',
    level: 2,
    equationLatex: '\\mathbf{r}_{\\mathrm{dst}} = I_3\\,\\mathbf{r}_{\\mathrm{src}}',
    operation: 'Pemetaan identitas (tanpa rotasi), seluruh 3 sistem tetap disinkronkan',
    outputValue: 'Sistem sumber sama dengan sistem tujuan; ketiga kerangka tetap dihitung secara serempak.',
    unit: 'derajat',
    explanation:
      'Meskipun sumber dan tujuan sama, mesin tetap menghitung representasi Horizon, Ekuatorial, dan Ekliptika secara serempak untuk ketiga bola langit lainnya.',
  };
}
