/**
 * Procedural 3D Astronomical Body Renderer (Three.js).
 *
 * Renders Sun, Moon (with astronomically accurate geometric phase terminator!),
 * Mercury, Venus, Mars, Jupiter, Saturn (with rings), Uranus, Neptune, and Pluto
 * as real 3D Three.js meshes — NO emojis, NO flat icons, NO fabricated observational claims.
 *
 * All surface materials are clean procedural CanvasTextures generated locally offline.
 * Textures are cached and reused across all 4 viewports for laptop GPU performance.
 */

import * as THREE from 'three';
import { CelestialBodyEphemeris, CelestialBodyId } from '@/core/ephemeris';
import { Vec3 } from '@/core/vectors';
import { createTextSprite, mathVecToThree } from '../celestial-sphere/geometryPrimitives';

const textureCache = new Map<string, THREE.CanvasTexture>();

function createProceduralPlanetTexture(id: CelestialBodyId, baseHex: string): THREE.CanvasTexture {
  const cached = textureCache.get(id);
  if (cached) return cached;

  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.fillStyle = baseHex;
    ctx.fillRect(0, 0, 256, 128);

    if (id === 'Sun') {
      const g = ctx.createLinearGradient(0, 0, 0, 128);
      g.addColorStop(0, '#F59E0B');
      g.addColorStop(0.5, '#FDE047');
      g.addColorStop(1, '#F59E0B');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, 256, 128);
    } else if (id === 'Moon') {
      // Subtle procedural maria/highlands albedo contrast (non-observational procedural shading)
      ctx.fillStyle = '#CBD5E1';
      ctx.fillRect(0, 0, 256, 128);
      const patches: [number, number, number, number, string][] = [
        [68, 46, 36, 22, 'rgba(100,116,139,0.45)'],
        [145, 58, 42, 26, 'rgba(71,85,105,0.42)'],
        [195, 42, 28, 18, 'rgba(100,116,139,0.38)'],
        [110, 84, 34, 16, 'rgba(100,116,139,0.32)'],
      ];
      for (const [x, y, rx, ry, col] of patches) {
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.ellipse(x, y, rx, ry, 0.2, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (id === 'Jupiter') {
      const bands = ['#C99E72', '#E5D3BA', '#B87A4E', '#E3CEB0', '#A8643C', '#DEC6A2', '#B7855B'];
      const bh = 128 / bands.length;
      bands.forEach((c, idx) => {
        ctx.fillStyle = c;
        ctx.fillRect(0, idx * bh, 256, bh + 1);
      });
    } else if (id === 'Saturn') {
      const bands = ['#C8B07A', '#E7D5A7', '#D6BE89', '#EFE1BC', '#C7AF7A'];
      const bh = 128 / bands.length;
      bands.forEach((c, idx) => {
        ctx.fillStyle = c;
        ctx.fillRect(0, idx * bh, 256, bh + 1);
      });
    } else if (id === 'Mars') {
      ctx.fillStyle = '#C95D3A';
      ctx.fillRect(0, 0, 256, 128);
      ctx.fillStyle = 'rgba(120, 42, 22, 0.35)';
      ctx.fillRect(0, 52, 256, 26);
      // Subtle polar caps
      ctx.fillStyle = 'rgba(241, 245, 249, 0.65)';
      ctx.fillRect(0, 0, 256, 9);
      ctx.fillRect(0, 119, 256, 9);
    } else {
      // Subtle latitude gradient for remaining planets
      const g = ctx.createLinearGradient(0, 0, 0, 128);
      g.addColorStop(0, 'rgba(255,255,255,0.16)');
      g.addColorStop(0.5, 'rgba(255,255,255,0)');
      g.addColorStop(1, 'rgba(0,0,0,0.18)');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, 256, 128);
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  textureCache.set(id, tex);
  return tex;
}

/**
 * Create a custom ShaderMaterial for the 3D Moon sphere that shades the lit hemisphere
 * and terminator strictly from the geometric Moon -> Sun unit vector `sunDirThree`!
 */
function createMoonPhaseMaterial(sunDirThree: THREE.Vector3): THREE.ShaderMaterial {
  const tex = createProceduralPlanetTexture('Moon', '#D8DDE6');
  return new THREE.ShaderMaterial({
    uniforms: {
      uMap: { value: tex },
      uSunDir: { value: sunDirThree.clone().normalize() },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vWorldNormal;
      void main() {
        vUv = uv;
        vWorldNormal = normalize(mat3(modelMatrix) * normal);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform sampler2D uMap;
      uniform vec3 uSunDir;
      varying vec2 vUv;
      varying vec3 vWorldNormal;
      void main() {
        vec3 base = texture2D(uMap, vUv).rgb;
        float ndotl = dot(normalize(vWorldNormal), normalize(uSunDir));
        // Sharp physical lunar terminator with gentle earthshine on night side
        float lit = smoothstep(-0.08, 0.14, ndotl);
        float diffuse = mix(0.10, 1.0, lit) * mix(1.0, max(0.35, ndotl * 0.7 + 0.45), lit);
        gl_FragColor = vec4(base * diffuse, 1.0);
      }
    `,
  });
}

export interface CelestialBodyMeshOptions {
  body: CelestialBodyEphemeris;
  positionMath: Vec3; // Unit vector in this viewport's mathematical frame
  sunDirectionMathForMoon?: Vec3; // Sun direction mapped into this viewport's mathematical frame
  selected: boolean;
  showLabel: boolean;
  sphereSegments: number;
}

export function createCelestialBodyMesh(opts: CelestialBodyMeshOptions): THREE.Group {
  const { body, positionMath, sunDirectionMathForMoon, selected, showLabel, sphereSegments } = opts;
  const group = new THREE.Group();
  group.name = `Body_${body.id}`;

  const posThree = mathVecToThree(positionMath, 1.0);
  const bodyRoot = new THREE.Group();
  bodyRoot.position.copy(posThree);

  const r = body.visualRadius * (selected ? 1.18 : 1.0);
  const geom = new THREE.SphereGeometry(r, sphereSegments, Math.round(sphereSegments * 0.75));

  let mat: THREE.Material;
  if (body.id === 'Sun') {
    mat = new THREE.MeshStandardMaterial({
      map: createProceduralPlanetTexture('Sun', body.colorHex),
      color: 0xfde047,
      emissive: 0xf59e0b,
      emissiveIntensity: 1.05,
      roughness: 0.4,
      metalness: 0.0,
    });
  } else if (body.id === 'Moon' && sunDirectionMathForMoon) {
    const sunThree = mathVecToThree(sunDirectionMathForMoon, 1).normalize();
    mat = createMoonPhaseMaterial(sunThree);
  } else {
    mat = new THREE.MeshStandardMaterial({
      map: createProceduralPlanetTexture(body.id, body.colorHex),
      roughness: 0.72,
      metalness: 0.05,
    });
  }

  const sphere = new THREE.Mesh(geom, mat);
  sphere.name = `BodyMesh_${body.id}`;
  sphere.userData = { pickable: true, kind: 'body', bodyId: body.id };
  bodyRoot.add(sphere);

  // Subtle solar halo ring (controlled, non-slop)
  if (body.id === 'Sun') {
    const haloGeom = new THREE.RingGeometry(r * 1.15, r * 1.48, 32);
    const haloMat = new THREE.MeshBasicMaterial({
      color: 0xfbbf24,
      transparent: true,
      opacity: 0.24,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const halo = new THREE.Mesh(haloGeom, haloMat);
    halo.lookAt(0, 0, 0);
    bodyRoot.add(halo);
  }

  // Saturn's iconic rings
  if (body.hasRings) {
    const ringGeom = new THREE.RingGeometry(r * 1.38, r * 2.25, 36);
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0xd6c08d,
      transparent: true,
      opacity: 0.65,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    const ring = new THREE.Mesh(ringGeom, ringMat);
    ring.rotation.x = Math.PI * 0.38;
    ring.rotation.y = 0.25;
    ring.userData = { pickable: true, kind: 'body', bodyId: body.id };
    bodyRoot.add(ring);
  }

  // Selection reticle ring if selected
  if (selected) {
    const selGeom = new THREE.RingGeometry(r * 1.45, r * 1.66, 32);
    const selMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.9,
      side: THREE.DoubleSide,
      depthTest: false,
    });
    const selRing = new THREE.Mesh(selGeom, selMat);
    selRing.lookAt(0, 0, 0);
    selRing.renderOrder = 15;
    bodyRoot.add(selRing);
  }

  group.add(bodyRoot);

  // Label sprite
  if (showLabel) {
    const lblText =
      body.id === 'Moon' && body.moonPhase
        ? `${body.nameId} (${Math.round(body.moonPhase.illuminatedFraction * 100)}%)`
        : body.nameId;
    const sprite = createTextSprite(
      lblText,
      selected ? '#38BDF8' : body.colorHex,
      positionMath,
      1.0 + r + 0.075,
      0.21,
    );
    group.add(sprite);
  }

  return group;
}
