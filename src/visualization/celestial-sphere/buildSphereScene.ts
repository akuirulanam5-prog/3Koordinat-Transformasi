/**
 * Unified 3D Celestial Sphere Scene Builder for all 4 Viewports:
 *   1. Horizon Sphere    (Zenith up, NWZ right-handed)
 *   2. Equatorial Sphere (NCP up, Vernal Equinox Υ along -Z_three)
 *   3. Ecliptic Sphere   (NEP up, Vernal Equinox Υ along -Z_three, equator reference shown)
 *   4. Combined Sphere   (All 3 frames superimposed cleanly with controlled translucency)
 *
 * Every geometric element is derived directly from `TransformationResult` and
 * `CelestialBodyEphemeris[]` — ZERO duplicated astronomical formulas!
 */

import * as THREE from 'three';
import { DEG2RAD, formatDeg, formatHms } from '@/core/angles';
import { CoordinateSystemId } from '@/core/coordinate-frames';
import { CelestialBodyEphemeris, CelestialBodyId } from '@/core/ephemeris';
import { Mat3, mat3Identity, mat3MulVec, mat3Transpose } from '@/core/matrices';
import { MeasurementPoint, SphericalMeasurementRecord, solveAstronomicalTriangle } from '@/core/spherical-geometry';
import { TransformationResult } from '@/core/transformations';
import { Vec3, vecCross, vecNormalize } from '@/core/vectors';
import { LayerKey, LayerVisibilityMap, ViewportId, VisualQuality } from '@/store/useAstroStore';
import { createCelestialBodyMesh } from '../celestial-objects/bodyFactory';
import {
  FRAME_COLORS,
  createCelestialSphereShell,
  createCircleLine,
  createGreatCircleArcLine,
  createPointMarker,
  createReferencePlaneDisc,
  createTextSprite,
  createVectorArrow,
  mathVecToThree,
} from './geometryPrimitives';

export interface BuildSphereSceneParams {
  viewportId: ViewportId;
  result: TransformationResult;
  bodies: CelestialBodyEphemeris[];
  visibleBodies: Record<CelestialBodyId, boolean>;
  selectedObjectId: CelestialBodyId | 'target';
  layers: LayerVisibilityMap;
  combinedOrientation: CoordinateSystemId;
  isDark: boolean;
  quality: VisualQuality;
  pendingPointA: MeasurementPoint | null;
  activeMeasurement: SphericalMeasurementRecord | null;
}

/** Add an object tagged with its LayerKey so visibility follows Layer Manager immediately. */
function addLayerObject(
  parent: THREE.Group,
  layerKey: LayerKey,
  layers: LayerVisibilityMap,
  obj: THREE.Object3D,
): void {
  obj.userData.layerKey = layerKey;
  obj.visible = Boolean(layers[layerKey]);
  parent.add(obj);
}

/** Transform a vector from frame `src` into the display coordinate basis of `viewportId`. */
function getFrameToViewportMatrix(
  viewportId: ViewportId,
  srcFrame: CoordinateSystemId,
  result: TransformationResult,
  combinedOrientation: CoordinateSystemId,
): Mat3 {
  const displayFrame: CoordinateSystemId =
    viewportId === 'combined' ? combinedOrientation : viewportId;

  if (srcFrame === displayFrame) return mat3Identity();

  const { equatorialToHorizon, eclipticToHorizon, equatorialToEcliptic } =
    result.matricesToHorizon;

  if (displayFrame === 'horizon') {
    if (srcFrame === 'equatorial') return equatorialToHorizon;
    return eclipticToHorizon;
  }
  if (displayFrame === 'equatorial') {
    if (srcFrame === 'horizon') return mat3Transpose(equatorialToHorizon);
    return mat3Transpose(equatorialToEcliptic);
  }
  // displayFrame === 'ecliptic'
  if (srcFrame === 'equatorial') return equatorialToEcliptic;
  return mat3Transpose(eclipticToHorizon);
}

function mapVec(M: Mat3, v: Vec3): Vec3 {
  return vecNormalize(mat3MulVec(M, v));
}

export function buildSphereSceneContent(params: BuildSphereSceneParams): THREE.Group {
  const {
    viewportId,
    result,
    bodies,
    visibleBodies,
    selectedObjectId,
    layers,
    combinedOrientation,
    isDark,
    quality,
    pendingPointA,
    activeMeasurement,
  } = params;

  const root = new THREE.Group();
  root.name = `SphereRoot_${viewportId}`;

  const segs = quality === 'high' ? 64 : quality === 'balanced' ? 48 : 32;
  const circleSegs = quality === 'high' ? 96 : quality === 'balanced' ? 72 : 48;
  const labelBg = isDark ? 'rgba(11, 16, 26, 0.78)' : 'rgba(248, 250, 252, 0.88)';

  // 1. Base Celestial Sphere Shell + Origin Earth
  root.add(createCelestialSphereShell(isDark, segs));

  const M_hor = getFrameToViewportMatrix(viewportId, 'horizon', result, combinedOrientation);
  const M_eq = getFrameToViewportMatrix(viewportId, 'equatorial', result, combinedOrientation);
  const M_ecl = getFrameToViewportMatrix(viewportId, 'ecliptic', result, combinedOrientation);

  const isCombined = viewportId === 'combined';
  const planeOpacityScale = isCombined ? 0.65 : 1.0;

  // =========================================================================
  // 2. HORIZON FRAME ELEMENTS (in Horizon Sphere & Combined Sphere)
  // =========================================================================
  if (viewportId === 'horizon' || isCombined) {
    const horGroup = new THREE.Group();
    horGroup.name = 'HorizonFrameGroup';

    const zenith = mapVec(M_hor, [0, 0, 1]);
    const nadir = mapVec(M_hor, [0, 0, -1]);
    const north = mapVec(M_hor, [1, 0, 0]);
    const south = mapVec(M_hor, [-1, 0, 0]);
    const west = mapVec(M_hor, [0, 1, 0]);
    const east = mapVec(M_hor, [0, -1, 0]);

    addLayerObject(
      horGroup,
      'horizonPlane',
      layers,
      createReferencePlaneDisc(zenith, FRAME_COLORS.horizon, 0.11 * planeOpacityScale, 0.994, circleSegs),
    );
    addLayerObject(
      horGroup,
      'horizonCircle',
      layers,
      createCircleLine(zenith, 0, FRAME_COLORS.horizon, 0.92, 1.002, circleSegs),
    );

    // Zenith & Nadir markers + vertical axis
    const znGroup = new THREE.Group();
    znGroup.add(createPointMarker(zenith, FRAME_COLORS.horizon, 0.022));
    znGroup.add(createPointMarker(nadir, FRAME_COLORS.horizon, 0.017));
    znGroup.add(createGreatCircleArcLine(nadir, zenith, FRAME_COLORS.horizon, 0.35, 1.0, 2, true));
    if (layers.angleLabels) {
      znGroup.add(createTextSprite('Zenit (Z)', FRAME_COLORS.horizonHex, zenith, 1.13, 0.23, labelBg));
      znGroup.add(createTextSprite('Nadir', '#94A3B8', nadir, 1.13, 0.19, labelBg));
    }
    addLayerObject(horGroup, 'zenithNadir', layers, znGroup);

    // Cardinal Points (U / T / S / B)
    const cardGroup = new THREE.Group();
    const cardinals: [string, Vec3, string][] = [
      ['U (0°)', north, FRAME_COLORS.horizonHex],
      ['T (90°)', east, FRAME_COLORS.horizonHex],
      ['S (180°)', south, '#94A3B8'],
      ['B (270°)', west, '#94A3B8'],
    ];
    for (const [lbl, v, col] of cardinals) {
      cardGroup.add(createPointMarker(v, FRAME_COLORS.horizon, 0.018));
      cardGroup.add(createTextSprite(lbl, col, v, 1.11, 0.2, labelBg));
    }
    addLayerObject(horGroup, 'cardinalPoints', layers, cardGroup);

    // Observer Meridian (great circle passing through N, Z, S, Nadir -> normal = East/West)
    addLayerObject(
      horGroup,
      'observerMeridian',
      layers,
      createCircleLine(east, 0, FRAME_COLORS.horizon, 0.72, 1.003, circleSegs),
    );

    // Altitude parallel circles (30°, 60°, -30°)
    const altGrid = new THREE.Group();
    for (const deg of [-30, 30, 60]) {
      altGrid.add(createCircleLine(zenith, deg * DEG2RAD, FRAME_COLORS.horizon, isCombined ? 0.15 : 0.26, 0.999, circleSegs, true));
    }
    addLayerObject(horGroup, 'altitudeCircles', layers, altGrid);

    // Vertical circles (Prime Vertical E-Z-W + 45° diagonals)
    const vertGrid = new THREE.Group();
    vertGrid.add(createCircleLine(north, 0, FRAME_COLORS.horizon, isCombined ? 0.16 : 0.3, 1.0, circleSegs, true));
    if (!isCombined) {
      const ne = mapVec(M_hor, [Math.SQRT1_2, -Math.SQRT1_2, 0]);
      const nw = mapVec(M_hor, [Math.SQRT1_2, Math.SQRT1_2, 0]);
      vertGrid.add(createCircleLine(ne, 0, FRAME_COLORS.horizon, 0.16, 0.999, circleSegs, true));
      vertGrid.add(createCircleLine(nw, 0, FRAME_COLORS.horizon, 0.16, 0.999, circleSegs, true));
    }
    addLayerObject(horGroup, 'verticalCircles', layers, vertGrid);

    // Local Celestial Poles shown inside Horizon Sphere
    const ncpInHor = mapVec(M_eq, [0, 0, 1]);
    const scpInHor = mapVec(M_eq, [0, 0, -1]);
    const polesGroup = new THREE.Group();
    polesGroup.add(createPointMarker(ncpInHor, FRAME_COLORS.equatorial, 0.02));
    polesGroup.add(createPointMarker(scpInHor, FRAME_COLORS.equatorial, 0.02));
    // Polar axis line through center
    const axisPts = [mathVecToThree(scpInHor, 1.04), mathVecToThree(ncpInHor, 1.04)];
    const axisLine = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(axisPts),
      new THREE.LineDashedMaterial({ color: FRAME_COLORS.equatorial, opacity: 0.55, transparent: true, dashSize: 0.04, gapSize: 0.03 }),
    );
    axisLine.computeLineDistances();
    polesGroup.add(axisLine);
    if (layers.angleLabels && !isCombined) {
      polesGroup.add(createTextSprite('KLU', FRAME_COLORS.equatorialHex, ncpInHor, 1.12, 0.2, labelBg));
      polesGroup.add(createTextSprite('KLS', FRAME_COLORS.equatorialHex, scpInHor, 1.12, 0.2, labelBg));
    }
    addLayerObject(horGroup, 'localCelestialPoles', layers, polesGroup);

    // Target Azimuth arc along horizon + Altitude arc along object's vertical circle
    const vTgt = mapVec(M_hor, result.vectors.horizon);
    if (!result.horizon.isAzimuthUndefined) {
      const projHor = mapVec(M_hor, [
        Math.cos(result.horizon.azimuthDeg * DEG2RAD),
        -Math.sin(result.horizon.azimuthDeg * DEG2RAD),
        0,
      ]);
      // Azimuth arc from North clockwise through East to projHor
      const azPts: Vec3[] = [];
      const azRad = result.horizon.azimuthDeg * DEG2RAD;
      const steps = Math.max(12, Math.ceil((result.horizon.azimuthDeg / 360) * 64));
      for (let i = 0; i <= steps; i++) {
        const a = (azRad * i) / steps;
        azPts.push(mapVec(M_hor, [Math.cos(a), -Math.sin(a), 0]));
      }
      const azGroup = new THREE.Group();
      const azGeom = new THREE.BufferGeometry().setFromPoints(azPts.map((p) => mathVecToThree(p, 1.008)));
      azGroup.add(new THREE.Line(azGeom, new THREE.LineBasicMaterial({ color: FRAME_COLORS.horizon })));
      if (layers.angleLabels && azPts.length > 2) {
        const midAz = azPts[Math.floor(azPts.length / 2)];
        azGroup.add(
          createTextSprite(
            `A=${result.horizon.azimuthDeg.toFixed(1)}°`,
            FRAME_COLORS.horizonHex,
            midAz,
            1.09,
            0.18,
            labelBg,
          ),
        );
      }
      addLayerObject(horGroup, 'azimuthLines', layers, azGroup);

      // Altitude arc from projHor up/down to target
      const altArcGroup = new THREE.Group();
      altArcGroup.add(createGreatCircleArcLine(projHor, vTgt, FRAME_COLORS.target, 0.95, 1.009, 32));
      if (layers.angleLabels) {
        const midAlt = vecNormalize([
          projHor[0] + vTgt[0],
          projHor[1] + vTgt[1],
          projHor[2] + vTgt[2],
        ]);
        altArcGroup.add(
          createTextSprite(
            `h=${formatDeg(result.horizon.altitudeDeg, 1, true)}`,
            FRAME_COLORS.targetHex,
            midAlt,
            1.11,
            0.19,
            labelBg,
          ),
        );
      }
      addLayerObject(horGroup, 'angularArcs', layers, altArcGroup);
    }

    root.add(horGroup);
  }

  // =========================================================================
  // 3. EQUATORIAL FRAME ELEMENTS (in Equatorial Sphere, Ecliptic ref, & Combined)
  // =========================================================================
  if (viewportId === 'equatorial' || isCombined) {
    const eqGroup = new THREE.Group();
    eqGroup.name = 'EquatorialFrameGroup';

    const ncp = mapVec(M_eq, [0, 0, 1]);
    const scp = mapVec(M_eq, [0, 0, -1]);
    const vernal = mapVec(M_eq, [1, 0, 0]);
    const ra6 = mapVec(M_eq, [0, 1, 0]);

    addLayerObject(
      eqGroup,
      'equatorPlane',
      layers,
      createReferencePlaneDisc(ncp, FRAME_COLORS.equatorial, 0.10 * planeOpacityScale, 0.992, circleSegs),
    );
    addLayerObject(
      eqGroup,
      'equatorCircle',
      layers,
      createCircleLine(ncp, 0, FRAME_COLORS.equatorial, 0.92, 1.002, circleSegs),
    );

    // NCP & SCP
    const cpGroup = new THREE.Group();
    cpGroup.add(createPointMarker(ncp, FRAME_COLORS.equatorial, 0.022));
    cpGroup.add(createPointMarker(scp, FRAME_COLORS.equatorial, 0.018));
    if (layers.angleLabels) {
      cpGroup.add(createTextSprite('KLU (+90°)', FRAME_COLORS.equatorialHex, ncp, 1.13, 0.21, labelBg));
      cpGroup.add(createTextSprite('KLS (−90°)', '#94A3B8', scp, 1.13, 0.19, labelBg));
    }
    addLayerObject(eqGroup, 'celestialPoles', layers, cpGroup);

    // Vernal Equinox (First Point of Aries Υ)
    const veGroup = new THREE.Group();
    veGroup.add(createPointMarker(vernal, 0xfef08a, 0.024));
    if (layers.angleLabels) {
      veGroup.add(createTextSprite('Υ (0h)', '#FEF08A', vernal, 1.12, 0.2, labelBg));
    }
    addLayerObject(eqGroup, 'vernalEquinox', layers, veGroup);

    // Declination parallels (±30°, ±60°)
    const decGrid = new THREE.Group();
    for (const d of [-60, -30, 30, 60]) {
      decGrid.add(createCircleLine(ncp, d * DEG2RAD, FRAME_COLORS.equatorial, isCombined ? 0.14 : 0.26, 0.999, circleSegs, true));
    }
    addLayerObject(eqGroup, 'declinationCircles', layers, decGrid);

    // Hour circles (0h/12h, 6h/18h, plus 3h/9h in individual view)
    const hcGrid = new THREE.Group();
    hcGrid.add(createCircleLine(ra6, 0, FRAME_COLORS.equatorial, isCombined ? 0.18 : 0.34, 1.0, circleSegs, true));
    hcGrid.add(createCircleLine(vernal, 0, FRAME_COLORS.equatorial, isCombined ? 0.14 : 0.26, 1.0, circleSegs, true));
    addLayerObject(eqGroup, 'hourCircles', layers, hcGrid);

    // Equatorial Axes (+x=Υ, +y=6h, +z=NCP)
    const axesGroup = new THREE.Group();
    axesGroup.add(createVectorArrow(vernal, FRAME_COLORS.equatorial, 0.96, [0, 0, 0], 0.06, 0.028));
    axesGroup.add(createVectorArrow(ra6, FRAME_COLORS.equatorial, 0.96, [0, 0, 0], 0.06, 0.028));
    axesGroup.add(createVectorArrow(ncp, FRAME_COLORS.equatorial, 1.05, [0, 0, 0], 0.07, 0.032));
    addLayerObject(eqGroup, 'equatorialAxes', layers, axesGroup);

    // Active object RA arc along equator + Declination arc
    if (!result.equatorial.isRaUndefined) {
      const raRad = result.equatorial.raDeg * DEG2RAD;
      const raPts: Vec3[] = [];
      const steps = Math.max(12, Math.ceil((result.equatorial.raDeg / 360) * 64));
      for (let i = 0; i <= steps; i++) {
        const a = (raRad * i) / steps;
        raPts.push(mapVec(M_eq, [Math.cos(a), Math.sin(a), 0]));
      }
      const raGroup = new THREE.Group();
      raGroup.add(
        new THREE.Line(
          new THREE.BufferGeometry().setFromPoints(raPts.map((p) => mathVecToThree(p, 1.008))),
          new THREE.LineBasicMaterial({ color: FRAME_COLORS.equatorial }),
        ),
      );
      if (layers.angleLabels && raPts.length > 2 && !isCombined) {
        raGroup.add(
          createTextSprite(
            `α=${formatHms(result.equatorial.raDeg, 0)}`,
            FRAME_COLORS.equatorialHex,
            raPts[Math.floor(raPts.length / 2)],
            1.1,
            0.18,
            labelBg,
          ),
        );
      }
      addLayerObject(eqGroup, 'raLines', layers, raGroup);

      // Declination arc
      const projEq = mapVec(M_eq, [Math.cos(raRad), Math.sin(raRad), 0]);
      const vTgtEq = mapVec(M_eq, result.vectors.equatorial);
      const decArc = new THREE.Group();
      decArc.add(createGreatCircleArcLine(projEq, vTgtEq, FRAME_COLORS.equatorial, 0.92, 1.009, 32));
      if (layers.angleLabels && !isCombined) {
        const mid = vecNormalize([projEq[0] + vTgtEq[0], projEq[1] + vTgtEq[1], projEq[2] + vTgtEq[2]]);
        decArc.add(
          createTextSprite(
            `δ=${formatDeg(result.equatorial.decDeg, 1, true)}`,
            FRAME_COLORS.equatorialHex,
            mid,
            1.11,
            0.18,
            labelBg,
          ),
        );
      }
      addLayerObject(eqGroup, 'angularArcs', layers, decArc);
    }

    root.add(eqGroup);
  }

  // =========================================================================
  // 4. ECLIPTIC FRAME ELEMENTS (in Ecliptic Sphere & Combined Sphere)
  // =========================================================================
  if (viewportId === 'ecliptic' || isCombined) {
    const eclGroup = new THREE.Group();
    eclGroup.name = 'EclipticFrameGroup';

    const nep = mapVec(M_ecl, [0, 0, 1]);
    const sep = mapVec(M_ecl, [0, 0, -1]);
    const vernal = mapVec(M_ecl, [1, 0, 0]);
    const lam90 = mapVec(M_ecl, [0, 1, 0]);

    addLayerObject(
      eclGroup,
      'eclipticPlane',
      layers,
      createReferencePlaneDisc(nep, FRAME_COLORS.ecliptic, 0.10 * planeOpacityScale, 0.990, circleSegs),
    );
    addLayerObject(
      eclGroup,
      'eclipticCircle',
      layers,
      createCircleLine(nep, 0, FRAME_COLORS.ecliptic, 0.92, 1.002, circleSegs),
    );

    // NEP & SEP
    const epGroup = new THREE.Group();
    epGroup.add(createPointMarker(nep, FRAME_COLORS.ecliptic, 0.022));
    epGroup.add(createPointMarker(sep, FRAME_COLORS.ecliptic, 0.018));
    if (layers.angleLabels) {
      epGroup.add(createTextSprite('KEU (+90°)', FRAME_COLORS.eclipticHex, nep, 1.13, 0.21, labelBg));
      epGroup.add(createTextSprite('KES (−90°)', '#94A3B8', sep, 1.13, 0.19, labelBg));
    }
    addLayerObject(eclGroup, 'eclipticPoles', layers, epGroup);

    // Ecliptic latitude parallels (±30°, ±60°)
    const latGrid = new THREE.Group();
    for (const b of [-60, -30, 30, 60]) {
      latGrid.add(createCircleLine(nep, b * DEG2RAD, FRAME_COLORS.ecliptic, isCombined ? 0.14 : 0.26, 0.999, circleSegs, true));
    }
    addLayerObject(eclGroup, 'eclLatitudeCircles', layers, latGrid);

    // Ecliptic longitude meridians (0°/180°, 90°/270°)
    const lonGrid = new THREE.Group();
    lonGrid.add(createCircleLine(lam90, 0, FRAME_COLORS.ecliptic, isCombined ? 0.16 : 0.32, 1.0, circleSegs, true));
    lonGrid.add(createCircleLine(vernal, 0, FRAME_COLORS.ecliptic, isCombined ? 0.14 : 0.24, 1.0, circleSegs, true));
    if (!isCombined) {
      lonGrid.add(createPointMarker(vernal, 0xfef08a, 0.022));
      if (layers.angleLabels) {
        lonGrid.add(createTextSprite('Υ (λ=0°)', '#FEF08A', vernal, 1.12, 0.2, labelBg));
      }
    }
    addLayerObject(eclGroup, 'eclLongitudeCircles', layers, lonGrid);

    // Ecliptic coordinate axes
    const eclAxes = new THREE.Group();
    eclAxes.add(createVectorArrow(vernal, FRAME_COLORS.ecliptic, 0.95, [0, 0, 0], 0.06, 0.028));
    eclAxes.add(createVectorArrow(lam90, FRAME_COLORS.ecliptic, 0.95, [0, 0, 0], 0.06, 0.028));
    eclAxes.add(createVectorArrow(nep, FRAME_COLORS.ecliptic, 1.05, [0, 0, 0], 0.07, 0.032));
    addLayerObject(eclGroup, 'eclipticAxes', layers, eclAxes);

    // Reference Celestial Equator circle + Obliquity ε arc between NCP and NEP!
    const ncpInThis = mapVec(M_eq, [0, 0, 1]);
    const obliqGroup = new THREE.Group();
    if (!isCombined) {
      obliqGroup.add(createCircleLine(ncpInThis, 0, FRAME_COLORS.equatorial, 0.52, 1.001, circleSegs, true));
      obliqGroup.add(createPointMarker(ncpInThis, FRAME_COLORS.equatorial, 0.018));
      if (layers.angleLabels) {
        obliqGroup.add(createTextSprite('KLU', FRAME_COLORS.equatorialHex, ncpInThis, 1.12, 0.18, labelBg));
      }
    }
    obliqGroup.add(createGreatCircleArcLine(ncpInThis, nep, 0xfbbf24, 0.95, 1.012, 24));
    if (layers.angleLabels) {
      const midEps = vecNormalize([
        ncpInThis[0] + nep[0],
        ncpInThis[1] + nep[1],
        ncpInThis[2] + nep[2],
      ]);
      obliqGroup.add(
        createTextSprite(
          `ε=${result.timeState.obliquityDeg.toFixed(2)}°`,
          FRAME_COLORS.eclipticHex,
          midEps,
          1.12,
          0.18,
          labelBg,
        ),
      );
    }
    addLayerObject(eclGroup, 'obliquityArc', layers, obliqGroup);

    // Active object ecliptic longitude & latitude arcs (on Ecliptic individual view)
    if (!isCombined && !result.ecliptic.isLonUndefined) {
      const lamRad = result.ecliptic.lonDeg * DEG2RAD;
      const lamPts: Vec3[] = [];
      const steps = Math.max(12, Math.ceil((result.ecliptic.lonDeg / 360) * 64));
      for (let i = 0; i <= steps; i++) {
        const a = (lamRad * i) / steps;
        lamPts.push(mapVec(M_ecl, [Math.cos(a), Math.sin(a), 0]));
      }
      const arcGroup = new THREE.Group();
      arcGroup.add(
        new THREE.Line(
          new THREE.BufferGeometry().setFromPoints(lamPts.map((p) => mathVecToThree(p, 1.008))),
          new THREE.LineBasicMaterial({ color: FRAME_COLORS.ecliptic }),
        ),
      );
      const projEcl = mapVec(M_ecl, [Math.cos(lamRad), Math.sin(lamRad), 0]);
      const vTgtEcl = mapVec(M_ecl, result.vectors.ecliptic);
      arcGroup.add(createGreatCircleArcLine(projEcl, vTgtEcl, FRAME_COLORS.ecliptic, 0.92, 1.009, 28));
      if (layers.angleLabels) {
        arcGroup.add(
          createTextSprite(
            `λ=${result.ecliptic.lonDeg.toFixed(1)}°`,
            FRAME_COLORS.eclipticHex,
            lamPts[Math.floor(lamPts.length / 2)],
            1.1,
            0.18,
            labelBg,
          ),
        );
      }
      addLayerObject(eclGroup, 'angularArcs', layers, arcGroup);
    }

    root.add(eclGroup);
  }

  // =========================================================================
  // 5. ADVANCED GEOMETRY LAYERS (Target Vector, Astronomical Triangle Z–P–X,
  //    Normals, Rotation Axis, Auxiliary Lines, Tangent Vector)
  // =========================================================================
  const advGroup = new THREE.Group();
  advGroup.name = 'AdvancedGeometryGroup';

  const vTargetInViewport = mapVec(M_hor, result.vectors.horizon);
  const zenithInViewport = mapVec(M_hor, [0, 0, 1]);
  const ncpInViewport = mapVec(M_eq, [0, 0, 1]);
  const scpInViewport = mapVec(M_eq, [0, 0, -1]);
  const nepInViewport = mapVec(M_ecl, [0, 0, 1]);

  // Active Target Object marker (always visible & selectable)
  const targetMarker = createPointMarker(
    vTargetInViewport,
    FRAME_COLORS.target,
    selectedObjectId === 'target' ? 0.036 : 0.029,
    1.0,
  );
  targetMarker.name = 'TargetObjectMarker';
  targetMarker.userData = { pickable: true, kind: 'target', bodyId: 'target' };
  advGroup.add(targetMarker);

  if (layers.angleLabels) {
    advGroup.add(
      createTextSprite('Objek X', FRAME_COLORS.targetHex, vTargetInViewport, 1.12, 0.21, labelBg),
    );
  }

  // Unit vector arrow from Origin to Target Object X
  addLayerObject(
    advGroup,
    'transformationVector',
    layers,
    createVectorArrow(vTargetInViewport, FRAME_COLORS.target, 0.99, [0, 0, 0], 0.08, 0.035),
  );

  // Basis Unit Vectors (active viewport basis)
  const uvGroup = new THREE.Group();
  uvGroup.add(createVectorArrow([1, 0, 0], 0x94a3b8, 0.65, [0, 0, 0], 0.05, 0.022));
  uvGroup.add(createVectorArrow([0, 1, 0], 0x94a3b8, 0.65, [0, 0, 0], 0.05, 0.022));
  uvGroup.add(createVectorArrow([0, 0, 1], 0x94a3b8, 0.65, [0, 0, 0], 0.05, 0.022));
  addLayerObject(advGroup, 'unitVectors', layers, uvGroup);

  // Astronomical Spherical Triangle Z–P–X (Zenith – Elevated Pole – Target Object)
  if (viewportId === 'horizon' || isCombined) {
    const triInfo = solveAstronomicalTriangle(
      result.observer.latitudeDeg,
      result.horizon,
      result.equatorial,
    );
    const poleVec = triInfo.elevatedPole === 'NCP' ? ncpInViewport : scpInViewport;
    const triGroup = new THREE.Group();
    triGroup.add(createGreatCircleArcLine(zenithInViewport, poleVec, FRAME_COLORS.triangle, 0.9, 1.012, 36));
    triGroup.add(createGreatCircleArcLine(zenithInViewport, vTargetInViewport, FRAME_COLORS.triangle, 0.9, 1.012, 36));
    triGroup.add(createGreatCircleArcLine(poleVec, vTargetInViewport, FRAME_COLORS.triangle, 0.9, 1.012, 36));
    if (layers.angleLabels) {
      const midZP = vecNormalize([zenithInViewport[0] + poleVec[0], zenithInViewport[1] + poleVec[1], zenithInViewport[2] + poleVec[2]]);
      triGroup.add(
        createTextSprite(
          `90°−|φ|=${triInfo.coLatitudeDeg.toFixed(1)}°`,
          FRAME_COLORS.triangleHex,
          midZP,
          1.11,
          0.17,
          labelBg,
        ),
      );
    }
    addLayerObject(advGroup, 'astronomicalTriangle', layers, triGroup);
  }

  // Plane Normal Vectors (Z, NCP, NEP)
  const normGroup = new THREE.Group();
  normGroup.add(createVectorArrow(zenithInViewport, FRAME_COLORS.horizon, 1.18, [0, 0, 0], 0.07, 0.03));
  normGroup.add(createVectorArrow(ncpInViewport, FRAME_COLORS.equatorial, 1.18, [0, 0, 0], 0.07, 0.03));
  normGroup.add(createVectorArrow(nepInViewport, FRAME_COLORS.ecliptic, 1.18, [0, 0, 0], 0.07, 0.03));
  addLayerObject(advGroup, 'normalVectors', layers, normGroup);

  // Rotation Axis (Vernal Equinox axis for Rx(ε) and East-West axis for meridian tilt)
  const rotAxesGroup = new THREE.Group();
  const veVec = mapVec(M_eq, [1, 0, 0]);
  const ewVec = mapVec(M_hor, [0, -1, 0]);
  rotAxesGroup.add(createVectorArrow(veVec, 0xfef08a, 1.22, [0, 0, 0], 0.07, 0.03));
  rotAxesGroup.add(createVectorArrow(ewVec, 0x38bdf8, 1.22, [0, 0, 0], 0.07, 0.03));
  addLayerObject(advGroup, 'rotationAxes', layers, rotAxesGroup);

  // Auxiliary diurnal circle (small circle of object's declination path across the sky!)
  const auxGroup = new THREE.Group();
  auxGroup.add(
    createCircleLine(
      ncpInViewport,
      result.equatorial.decDeg * DEG2RAD,
      FRAME_COLORS.target,
      0.42,
      1.001,
      circleSegs,
      true,
    ),
  );
  addLayerObject(advGroup, 'auxiliaryLines', layers, auxGroup);

  // Extra small circles & great circles through object
  const scGroup = new THREE.Group();
  scGroup.add(
    createCircleLine(
      zenithInViewport,
      result.horizon.trueAltitudeDeg * DEG2RAD,
      FRAME_COLORS.horizon,
      0.38,
      1.001,
      circleSegs,
      true,
    ),
  );
  addLayerObject(advGroup, 'smallCircles', layers, scGroup);

  const gcGroup = new THREE.Group();
  const gcNormal = vecCross(zenithInViewport, vTargetInViewport);
  if (Math.hypot(gcNormal[0], gcNormal[1], gcNormal[2]) > 1e-6) {
    gcGroup.add(createCircleLine(vecNormalize(gcNormal), 0, 0x94a3b8, 0.25, 1.001, circleSegs, true));
  }
  addLayerObject(advGroup, 'greatCircles', layers, gcGroup);

  // Tangent vector along diurnal motion at Target Object (d/dt ~ -ncp × r)
  const tangGroup = new THREE.Group();
  const tangRaw = vecCross(vTargetInViewport, ncpInViewport);
  if (Math.hypot(tangRaw[0], tangRaw[1], tangRaw[2]) > 1e-6) {
    tangGroup.add(
      createVectorArrow(vecNormalize(tangRaw), 0x38bdf8, 0.34, vTargetInViewport, 0.06, 0.028),
    );
  }
  addLayerObject(advGroup, 'tangentVectors', layers, tangGroup);

  root.add(advGroup);

  // =========================================================================
  // 6. ASTRONOMICAL OBJECTS (Sun, Moon with real phase terminator, Planets)
  // =========================================================================
  const bodiesGroup = new THREE.Group();
  bodiesGroup.name = 'CelestialBodiesGroup';
  const bodySegs = quality === 'high' ? 28 : quality === 'balanced' ? 20 : 14;

  for (const body of bodies) {
    if (!visibleBodies[body.id]) continue;
    const posInViewport = mapVec(M_hor, body.vectors.horizon);
    const sunDirForMoon =
      body.id === 'Moon' && body.moonPhase
        ? mapVec(M_eq, body.moonPhase.sunDirectionInEq)
        : undefined;

    bodiesGroup.add(
      createCelestialBodyMesh({
        body,
        positionMath: posInViewport,
        sunDirectionMathForMoon: sunDirForMoon,
        selected: selectedObjectId === body.id,
        showLabel: layers.angleLabels,
        sphereSegments: bodySegs,
      }),
    );
  }
  root.add(bodiesGroup);

  // =========================================================================
  // 7. GEOMETRIC MEASUREMENT LABORATORY OVERLAY (Points A & B + Great-Circle Arc)
  // =========================================================================
  if (pendingPointA || activeMeasurement) {
    const measGroup = new THREE.Group();
    measGroup.name = 'MeasurementOverlayGroup';

    if (pendingPointA) {
      const pA = mapVec(M_hor, pendingPointA.vHor);
      measGroup.add(createPointMarker(pA, FRAME_COLORS.measure, 0.032, 1.005));
      measGroup.add(createTextSprite('Titik A', FRAME_COLORS.measureHex, pA, 1.13, 0.2, labelBg));
    }
    if (activeMeasurement) {
      const pA = mapVec(M_hor, activeMeasurement.pointA.vHor);
      const pB = mapVec(M_hor, activeMeasurement.pointB.vHor);
      measGroup.add(createPointMarker(pA, FRAME_COLORS.measure, 0.03, 1.005));
      measGroup.add(createPointMarker(pB, FRAME_COLORS.measure, 0.03, 1.005));
      measGroup.add(createGreatCircleArcLine(pA, pB, FRAME_COLORS.measure, 1.0, 1.015, 56));
      const midSum: Vec3 = [pA[0] + pB[0], pA[1] + pB[1], pA[2] + pB[2]];
      const midLen = Math.hypot(midSum[0], midSum[1], midSum[2]);
      const midPt = midLen > 1e-4 ? vecNormalize(midSum) : mapVec(M_hor, [0, 0, 1]);
      measGroup.add(
        createTextSprite(
          `θ = ${activeMeasurement.angularSeparationDeg.toFixed(2)}°`,
          FRAME_COLORS.measureHex,
          midPt,
          1.14,
          0.22,
          labelBg,
        ),
      );
    }
    root.add(measGroup);
  }

  return root;
}
