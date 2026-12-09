/**
 * Reusable 3D Celestial Sphere Geometry Primitives (Three.js).
 *
 * Uses `toThreeCoords(v)` from `@/core/vectors` exclusively so 3D visualization
 * follows mathematical computation with 100% geometric fidelity (det = +1).
 *
 * Consistent Scientific Color Identity:
 * - Horizon:    #4A9EFF (Blue)
 * - Equatorial: #2DD4BF (Teal)
 * - Ecliptic:   #F59E0B (Amber/Gold)
 * - Target:     #F43F5E (Rose/Crimson)
 * - Triangle:   #A78BFA (Violet)
 * - Measure:    #38BDF8 (Sky Cyan)
 */

import * as THREE from 'three';
import { sampleGreatCircleArc, sampleSmallCircle } from '@/core/spherical-geometry';
import { Vec3, toThreeCoords, vecNormalize } from '@/core/vectors';

export const FRAME_COLORS = {
  horizon: 0x4a9eff,
  horizonHex: '#4A9EFF',
  equatorial: 0x2dd4bf,
  equatorialHex: '#2DD4BF',
  ecliptic: 0xf59e0b,
  eclipticHex: '#F59E0B',
  target: 0xf43f5e,
  targetHex: '#F43F5E',
  triangle: 0xa78bfa,
  triangleHex: '#A78BFA',
  measure: 0x38bdf8,
  measureHex: '#38BDF8',
  axisMuted: 0x64748b,
  sphereWire: 0x334155,
} as const;

export function mathVecToThree(v: Vec3, radius = 1): THREE.Vector3 {
  const [x, y, z] = toThreeCoords(v);
  return new THREE.Vector3(x * radius, y * radius, z * radius);
}

/** Create a Three.js Line from an array of mathematical unit vectors. */
export function createCurveLine(
  mathPoints: Vec3[],
  color: number,
  opacity = 0.85,
  radius = 1.001,
  dashed = false,
): THREE.Line {
  const pts = mathPoints.map((p) => mathVecToThree(p, radius));
  const geom = new THREE.BufferGeometry().setFromPoints(pts);
  if (dashed) {
    const mat = new THREE.LineDashedMaterial({
      color,
      transparent: opacity < 1,
      opacity,
      dashSize: 0.04,
      gapSize: 0.025,
    });
    const line = new THREE.Line(geom, mat);
    line.computeLineDistances();
    return line;
  }
  const mat = new THREE.LineBasicMaterial({
    color,
    transparent: opacity < 1,
    opacity,
  });
  return new THREE.Line(geom, mat);
}

/** Create a great-circle arc between two unit vectors. */
export function createGreatCircleArcLine(
  u: Vec3,
  v: Vec3,
  color: number,
  opacity = 0.92,
  radius = 1.004,
  segments = 48,
  dashed = false,
): THREE.Line {
  return createCurveLine(sampleGreatCircleArc(u, v, segments), color, opacity, radius, dashed);
}

/** Create a small circle (or great circle if latRad = 0) perpendicular to `axis`. */
export function createCircleLine(
  axis: Vec3,
  latRad: number,
  color: number,
  opacity = 0.75,
  radius = 1.001,
  segments = 84,
  dashed = false,
): THREE.Line {
  return createCurveLine(sampleSmallCircle(axis, latRad, segments), color, opacity, radius, dashed);
}

/** Create a translucent circular reference plane perpendicular to a mathematical normal vector. */
export function createReferencePlaneDisc(
  normalMath: Vec3,
  color: number,
  opacity = 0.11,
  radius = 0.996,
  segments = 72,
): THREE.Mesh {
  const geom = new THREE.CircleGeometry(radius, segments);
  const mat = new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const mesh = new THREE.Mesh(geom, mat);
  // CircleGeometry lies in XY with normal +Z; align +Z to target normal in Three.js space
  const targetNormal = mathVecToThree(vecNormalize(normalMath), 1).normalize();
  const quat = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), targetNormal);
  mesh.quaternion.copy(quat);
  mesh.renderOrder = 1;
  return mesh;
}

/** Create a 3D arrow from origin (or custom start) along a mathematical direction. */
export function createVectorArrow(
  dirMath: Vec3,
  color: number,
  length = 1.0,
  originMath: Vec3 = [0, 0, 0],
  headLength = 0.08,
  headWidth = 0.036,
): THREE.ArrowHelper {
  const dir = mathVecToThree(vecNormalize(dirMath), 1).normalize();
  const orig = mathVecToThree(originMath, 1);
  return new THREE.ArrowHelper(dir, orig, length, color, headLength, headWidth);
}

/** Create a small spherical marker dot on the unit sphere. */
export function createPointMarker(
  posMath: Vec3,
  color: number,
  size = 0.022,
  radius = 1.0,
): THREE.Mesh {
  const geom = new THREE.SphereGeometry(size, 16, 12);
  const mat = new THREE.MeshBasicMaterial({ color });
  const mesh = new THREE.Mesh(geom, mat);
  mesh.position.copy(mathVecToThree(posMath, radius));
  return mesh;
}

/**
 * Create a crisp high-DPI canvas sprite text label in 3D space.
 * Sprite labels are rendered directly inside the WebGL canvas, guaranteeing
 * they appear cleanly in all PNG projection exports!
 */
export function createTextSprite(
  text: string,
  colorHex: string,
  posMath: Vec3,
  radius = 1.11,
  scaleFactor = 0.24,
  bgColor = 'rgba(11, 16, 26, 0.72)',
): THREE.Sprite {
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d');
  const fontSize = 36;
  const padX = 16;
  const padY = 10;

  if (ctx) {
    ctx.font = `600 ${fontSize}px "IBM Plex Sans", "Segoe UI", sans-serif`;
    const metrics = ctx.measureText(text);
    const w = Math.ceil(metrics.width + padX * 2);
    const h = fontSize + padY * 2;
    canvas.width = Math.max(64, w);
    canvas.height = Math.max(40, h);

    // Draw subtle pill backdrop
    ctx.fillStyle = bgColor;
    const r = 8;
    ctx.beginPath();
    ctx.moveTo(r, 0);
    ctx.lineTo(canvas.width - r, 0);
    ctx.quadraticCurveTo(canvas.width, 0, canvas.width, r);
    ctx.lineTo(canvas.width, canvas.height - r);
    ctx.quadraticCurveTo(canvas.width, canvas.height, canvas.width - r, canvas.height);
    ctx.lineTo(r, canvas.height);
    ctx.quadraticCurveTo(0, canvas.height, 0, canvas.height - r);
    ctx.lineTo(0, r);
    ctx.quadraticCurveTo(0, 0, r, 0);
    ctx.closePath();
    ctx.fill();

    // Subtle hairline border
    ctx.strokeStyle = colorHex;
    ctx.globalAlpha = 0.45;
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.globalAlpha = 1;

    // Text
    ctx.font = `600 ${fontSize}px "IBM Plex Sans", "Segoe UI", sans-serif`;
    ctx.fillStyle = colorHex;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, canvas.width / 2, canvas.height / 2 + 1);
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;

  const mat = new THREE.SpriteMaterial({
    map: texture,
    transparent: true,
    depthTest: false,
  });
  const sprite = new THREE.Sprite(mat);
  sprite.position.copy(mathVecToThree(posMath, radius));
  const aspect = canvas.width / Math.max(1, canvas.height);
  sprite.scale.set(scaleFactor * aspect * 0.42, scaleFactor * 0.42, 1);
  sprite.renderOrder = 20;
  return sprite;
}

/** Create the translucent celestial sphere shell + subtle outer horizon rim. */
export function createCelestialSphereShell(isDark: boolean, segments = 48): THREE.Group {
  const group = new THREE.Group();
  group.name = 'CelestialSphereShell';

  const sphereGeom = new THREE.SphereGeometry(0.992, segments, Math.round(segments * 0.75));
  const sphereMat = new THREE.MeshPhysicalMaterial({
    color: isDark ? 0x0f172a : 0xdbeafe,
    transparent: true,
    opacity: isDark ? 0.14 : 0.18,
    roughness: 0.9,
    metalness: 0.0,
    side: THREE.FrontSide,
    depthWrite: false,
  });
  const shell = new THREE.Mesh(sphereGeom, sphereMat);
  shell.name = 'CelestialSphereGlass';
  shell.userData = { pickableSphere: true };
  shell.renderOrder = 0;
  group.add(shell);

  // Subtle origin Earth marker at center of celestial sphere
  const earthGeom = new THREE.SphereGeometry(0.032, 20, 16);
  const earthMat = new THREE.MeshStandardMaterial({
    color: 0x3b82f6,
    roughness: 0.65,
    metalness: 0.1,
    emissive: 0x0c2448,
    emissiveIntensity: 0.35,
  });
  const earth = new THREE.Mesh(earthGeom, earthMat);
  earth.name = 'OriginEarthObserver';
  group.add(earth);

  return group;
}

/** Recursively dispose geometries, materials, and textures in a Three.js Object3D. */
export function disposeObject3D(obj: THREE.Object3D): void {
  obj.traverse((child) => {
    const mesh = child as THREE.Mesh | THREE.Line | THREE.Sprite;
    if ('geometry' in mesh && mesh.geometry) {
      mesh.geometry.dispose();
    }
    if ('material' in mesh && mesh.material) {
      const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      for (const m of mats) {
        if ('map' in m && m.map && typeof (m.map as THREE.Texture).dispose === 'function') {
          (m.map as THREE.Texture).dispose();
        }
        m.dispose();
      }
    }
  });
}
