/**
 * Four-View Celestial Sphere 3D Viewport Engine.
 *
 * Architecture (per `threejs-scene` & `threejs-performance` skills):
 * - ONE shared WebGLRenderer with scissor-test multi-viewport rendering (zero context bloat).
 * - Independent Perspective + Orthographic cameras & OrbitControls per viewport.
 * - Optional camera synchronization across all active viewports.
 * - Real quaternion basis animation when demonstrating coordinate frame transformations.
 * - Accurate scissored-rect Raycaster for 3D celestial object selection & measurement picking.
 * - Direct Export Bridge (PNG individual / Four-View composite / GLB via GLTFExporter).
 */

import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';
import {
  Camera,
  Compass,
  Maximize2,
  Minimize2,
  RotateCcw,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import {
  CameraPresetId,
  ViewportId,
  resolveEffectiveLayers,
  useAstroStore,
} from '@/store/useAstroStore';
import { fromThreeCoords, vecNormalize } from '@/core/vectors';
import { mat3MulVec } from '@/core/matrices';
import type { CelestialBodyId } from '@/core/ephemeris';
import { buildSphereSceneContent } from './celestial-sphere/buildSphereScene';
import { FRAME_COLORS, disposeObject3D } from './celestial-sphere/geometryPrimitives';

const VIEWPORT_META: Record<
  ViewportId,
  { title: string; subtitle: string; color: string }
> = {
  horizon: {
    title: 'Horizon Sphere',
    subtitle: 'SKH · Altitude (h) & Azimuth (A)',
    color: FRAME_COLORS.horizonHex,
  },
  equatorial: {
    title: 'Equatorial Sphere',
    subtitle: 'SKE · Asensio Rekta (α) & Deklinasi (δ)',
    color: FRAME_COLORS.equatorialHex,
  },
  ecliptic: {
    title: 'Ecliptic Sphere',
    subtitle: 'SKEk · Bujur (λ) & Lintang Ekliptika (β)',
    color: FRAME_COLORS.eclipticHex,
  },
  combined: {
    title: 'Combined Celestial Sphere',
    subtitle: 'Gabungan SKH + SKE + SKEk Tersinkron',
    color: '#CBD5E1',
  },
};

const ALL_VIEWPORTS: ViewportId[] = ['horizon', 'equatorial', 'ecliptic', 'combined'];

interface ViewportRuntime {
  id: ViewportId;
  scene: THREE.Scene;
  contentRoot: THREE.Group | null;
  perspCam: THREE.PerspectiveCamera;
  orthoCam: THREE.OrthographicCamera;
  controls: OrbitControls;
  domElement: HTMLDivElement | null;
}

export interface ViewportExportBridge {
  capturePngDataUrl: (
    target: ViewportId | 'four_view',
    width: number,
    height: number,
    transparentBg: boolean,
  ) => string | null;
  exportGlbBuffer: (target: ViewportId) => Promise<Uint8Array>;
}

let activeExportBridge: ViewportExportBridge | null = null;

export function getViewportExportBridge(): ViewportExportBridge | null {
  return activeExportBridge;
}

function getCameraPresetPosition(preset: CameraPresetId): THREE.Vector3 {
  switch (preset) {
    case 'zenith':
    case 'ncp':
      return new THREE.Vector3(0.01, 3.65, 0.08);
    case 'scp':
      return new THREE.Vector3(0.01, -3.65, 0.08);
    case 'horizon':
    case 'equatorial':
    case 'ecliptic':
      return new THREE.Vector3(3.1, 0.62, 2.0);
    case 'side':
      return new THREE.Vector3(3.65, 0.0, 0.0);
    case 'default':
    default:
      return new THREE.Vector3(2.48, 1.56, 2.48);
  }
}

export const FourViewCanvas: React.FC = () => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const paneRefs = useRef<Record<ViewportId, HTMLDivElement | null>>({
    horizon: null,
    equatorial: null,
    ecliptic: null,
    combined: null,
  });

  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const runtimesRef = useRef<Record<ViewportId, ViewportRuntime> | null>(null);
  const needsRenderRef = useRef(true);
  const syncingRef = useRef(false);
  const pointerDownPosRef = useRef<{ x: number; y: number; vp: ViewportId } | null>(null);
  const [openPresetMenu, setOpenPresetMenu] = useState<ViewportId | null>(null);

  const visibleViewports = useAstroStore((s) => s.visibleViewports);
  const layoutMode = useAstroStore((s) => s.layoutMode);
  const focusedViewport = useAstroStore((s) => s.focusedViewport);
  const combinedOrientation = useAstroStore((s) => s.combinedOrientation);
  const syncCameras = useAstroStore((s) => s.syncCameras);
  const cameraProjection = useAstroStore((s) => s.cameraProjection);
  const quality = useAstroStore((s) => s.quality);
  const theme = useAstroStore((s) => s.theme);
  const result = useAstroStore((s) => s.result);
  const bodies = useAstroStore((s) => s.bodies);
  const visibleBodies = useAstroStore((s) => s.visibleBodies);
  const selectedObjectId = useAstroStore((s) => s.selectedObjectId);
  const layers = useAstroStore((s) => s.layers);
  const perViewportLayers = useAstroStore((s) => s.perViewportLayers);
  const cameraPresetRequest = useAstroStore((s) => s.cameraPresetRequest);
  const measurementPickingActive = useAstroStore((s) => s.measurementPickingActive);
  const pendingPointA = useAstroStore((s) => s.pendingPointA);
  const activeMeasurement = useAstroStore((s) => s.activeMeasurement);
  const transformAnim = useAstroStore((s) => s.transformAnim);

  const setFocusedViewport = useAstroStore((s) => s.setFocusedViewport);
  const setCombinedOrientation = useAstroStore((s) => s.setCombinedOrientation);
  const setSelectedObjectId = useAstroStore((s) => s.setSelectedObjectId);
  const setRightTab = useAstroStore((s) => s.setRightTab);
  const pickMeasurementPointFromHorizonVec = useAstroStore(
    (s) => s.pickMeasurementPointFromHorizonVec,
  );
  const setTransformAnimProgress = useAstroStore((s) => s.setTransformAnimProgress);
  const requestCameraPreset = useAstroStore((s) => s.requestCameraPreset);

  // -------------------------------------------------------------------------
  // 1. Initialize Single WebGLRenderer + 4 Scenes + 4 Camera/OrbitControls pairs
  // -------------------------------------------------------------------------
  useEffect(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;

    THREE.ColorManagement.enabled = true;
    const renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: true,
      preserveDrawingBuffer: true,
      powerPreference: 'high-performance',
    });
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.setScissorTest(true);
    rendererRef.current = renderer;

    const runtimes = {} as Record<ViewportId, ViewportRuntime>;
    for (const id of ALL_VIEWPORTS) {
      const scene = new THREE.Scene();
      const ambient = new THREE.AmbientLight(0xffffff, 0.72);
      const dirLight = new THREE.DirectionalLight(0xffffff, 1.05);
      dirLight.position.set(4, 5, 3);
      scene.add(ambient, dirLight);

      const perspCam = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
      perspCam.position.copy(getCameraPresetPosition('default'));

      const orthoCam = new THREE.OrthographicCamera(-1.6, 1.6, 1.6, -1.6, 0.01, 100);
      orthoCam.position.copy(getCameraPresetPosition('default'));

      const dummyEl = paneRefs.current[id] ?? container;
      const controls = new OrbitControls(perspCam, dummyEl);
      controls.enableDamping = true;
      controls.dampingFactor = 0.08;
      controls.minDistance = 1.45;
      controls.maxDistance = 7.5;
      controls.target.set(0, 0, 0);

      controls.addEventListener('change', () => {
        needsRenderRef.current = true;
        // Keep ortho camera synced with perspective camera position/target
        orthoCam.position.copy(perspCam.position);
        orthoCam.lookAt(controls.target);
        const dist = perspCam.position.distanceTo(controls.target);
        orthoCam.zoom = 3.1 / Math.max(0.8, dist);
        orthoCam.updateProjectionMatrix();

        // Synchronized camera broadcast when enabled
        if (useAstroStore.getState().syncCameras && !syncingRef.current && runtimesRef.current) {
          syncingRef.current = true;
          for (const otherId of ALL_VIEWPORTS) {
            if (otherId === id) continue;
            const other = runtimesRef.current[otherId];
            other.perspCam.position.copy(perspCam.position);
            other.controls.target.copy(controls.target);
            other.perspCam.lookAt(controls.target);
            other.orthoCam.position.copy(perspCam.position);
            other.orthoCam.zoom = orthoCam.zoom;
            other.orthoCam.lookAt(controls.target);
            other.orthoCam.updateProjectionMatrix();
          }
          syncingRef.current = false;
        }
      });

      runtimes[id] = {
        id,
        scene,
        contentRoot: null,
        perspCam,
        orthoCam,
        controls,
        domElement: paneRefs.current[id],
      };
    }
    runtimesRef.current = runtimes;

    // ResizeObserver sizing strictly from container clientWidth/clientHeight (per ui-ux-pro-max)
    const updateSize = () => {
      const w = container.clientWidth;
      const h = container.clientHeight;
      if (w <= 0 || h <= 0) return;
      const q = useAstroStore.getState().quality;
      const dprCap = q === 'high' ? 2 : q === 'balanced' ? 1.5 : 1;
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, dprCap));
      renderer.setSize(w, h, false);
      needsRenderRef.current = true;
    };
    updateSize();
    const ro = new ResizeObserver(updateSize);
    ro.observe(container);

    // Register Export Bridge (PNG & GLB using exact live state)
    activeExportBridge = {
      capturePngDataUrl: (target, width, height, transparentBg) => {
        const currentRuntimes = runtimesRef.current;
        if (!currentRuntimes) return null;
        const state = useAstroStore.getState();
        const isDarkTheme = state.theme === 'dark';
        const bgColor = isDarkTheme ? 0x0b111c : 0xf1f5f9;

        const offRenderer = new THREE.WebGLRenderer({
          antialias: true,
          alpha: transparentBg,
          preserveDrawingBuffer: true,
        });
        offRenderer.outputColorSpace = THREE.SRGBColorSpace;
        offRenderer.toneMapping = THREE.ACESFilmicToneMapping;
        offRenderer.setSize(width, height, false);
        offRenderer.setPixelRatio(1);
        offRenderer.setClearColor(bgColor, transparentBg ? 0 : 1);

        const drawOne = (
          vpId: ViewportId,
          vx: number,
          vy: number,
          vw: number,
          vh: number,
        ) => {
          const rt = currentRuntimes[vpId];
          const cam =
            state.cameraProjection === 'orthographic'
              ? rt.orthoCam.clone()
              : rt.perspCam.clone();
          const aspect = vw / Math.max(1, vh);
          if (cam instanceof THREE.PerspectiveCamera) {
            cam.aspect = aspect;
          } else {
            const halfH = 1.65;
            cam.left = -halfH * aspect;
            cam.right = halfH * aspect;
            cam.top = halfH;
            cam.bottom = -halfH;
          }
          cam.updateProjectionMatrix();
          offRenderer.setViewport(vx, vy, vw, vh);
          offRenderer.setScissor(vx, vy, vw, vh);
          offRenderer.setScissorTest(true);
          offRenderer.render(rt.scene, cam);
        };

        if (target === 'four_view') {
          const hw = Math.floor(width / 2);
          const hh = Math.floor(height / 2);
          // WebGL y=0 is bottom
          drawOne('horizon', 0, hh, hw, height - hh);
          drawOne('equatorial', hw, hh, width - hw, height - hh);
          drawOne('ecliptic', 0, 0, hw, hh);
          drawOne('combined', hw, 0, width - hw, hh);
        } else {
          drawOne(target, 0, 0, width, height);
        }

        // Composite subtle scientific title & legend onto 2D canvas
        const outCanvas = document.createElement('canvas');
        outCanvas.width = width;
        outCanvas.height = height;
        const ctx = outCanvas.getContext('2d');
        if (ctx) {
          if (!transparentBg) {
            ctx.fillStyle = isDarkTheme ? '#0B111C' : '#F1F5F9';
            ctx.fillRect(0, 0, width, height);
          }
          ctx.drawImage(offRenderer.domElement, 0, 0);

          // Draw subtle grid dividers & labels
          const labelColor = isDarkTheme ? '#E2E8F0' : '#0F172A';
          ctx.font = `600 ${Math.max(14, Math.round(height * 0.019))}px "IBM Plex Sans", sans-serif`;
          if (target === 'four_view') {
            ctx.strokeStyle = isDarkTheme ? 'rgba(148,163,184,0.28)' : 'rgba(15,23,42,0.2)';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(width / 2, 0);
            ctx.lineTo(width / 2, height);
            ctx.moveTo(0, height / 2);
            ctx.lineTo(width, height / 2);
            ctx.stroke();

            const labels: [ViewportId, number, number][] = [
              ['horizon', 18, 28],
              ['equatorial', width / 2 + 18, 28],
              ['ecliptic', 18, height / 2 + 28],
              ['combined', width / 2 + 18, height / 2 + 28],
            ];
            for (const [vid, lx, ly] of labels) {
              ctx.fillStyle = VIEWPORT_META[vid].color;
              ctx.fillText(VIEWPORT_META[vid].title, lx, ly);
            }
          } else {
            ctx.fillStyle = VIEWPORT_META[target].color;
            ctx.fillText(VIEWPORT_META[target].title, 20, 30);
          }

          // Footer legend with observer & timestamp
          ctx.font = `500 ${Math.max(11, Math.round(height * 0.014))}px "IBM Plex Mono", monospace`;
          ctx.fillStyle = labelColor;
          ctx.globalAlpha = 0.8;
          const footer = `Koordinat Bola Langit · ${state.observer.name} (φ=${state.observer.latitudeDeg.toFixed(3)}°, λ=${state.observer.longitudeDeg.toFixed(3)}°) · UTC ${state.result.timeState.utcIso.slice(0, 19)} · Skala marker visual tidak proporsional jarak fisik`;
          ctx.fillText(footer, 18, height - 16);
          ctx.globalAlpha = 1;
        }

        const dataUrl = outCanvas.toDataURL('image/png');
        offRenderer.dispose();
        return dataUrl;
      },

      exportGlbBuffer: (target) =>
        new Promise<Uint8Array>((resolve, reject) => {
          const currentRuntimes = runtimesRef.current;
          if (!currentRuntimes) {
            reject(new Error('Scene 3D belum siap.'));
            return;
          }
          const rt = currentRuntimes[target];
          // Clone exportable geometry (meshes & lines; skip Sprite CanvasTextures that GLTF doesn't support well)
          const exportGroup = new THREE.Group();
          exportGroup.name = `KoordinatBolaLangit_${target}`;
          exportGroup.userData = {
            app: 'Koordinat Bola Langit',
            viewport: target,
            exportedAt: new Date().toISOString(),
          };
          if (rt.contentRoot) {
            rt.contentRoot.traverse((obj) => {
              if (!obj.visible) return;
              if (obj instanceof THREE.Mesh || obj instanceof THREE.Line) {
                const clone = obj.clone();
                obj.updateWorldMatrix(true, false);
                clone.applyMatrix4(obj.matrixWorld);
                clone.position.set(0, 0, 0);
                clone.rotation.set(0, 0, 0);
                clone.scale.set(1, 1, 1);
                // Re-apply world transform cleanly
                clone.matrix.copy(obj.matrixWorld);
                clone.matrix.decompose(clone.position, clone.quaternion, clone.scale);
                exportGroup.add(clone);
              }
            });
          }

          const exporter = new GLTFExporter();
          exporter.parse(
            exportGroup,
            (glb) => {
              if (glb instanceof ArrayBuffer) {
                resolve(new Uint8Array(glb));
              } else {
                const enc = new TextEncoder();
                resolve(enc.encode(JSON.stringify(glb, null, 2)));
              }
            },
            (err) => reject(err),
            { binary: true },
          );
        }),
    };

    // Main render loop (controlled updates: renders only when needed or animating)
    let rafId = 0;
    let lastTs = performance.now();

    const animate = (now: number) => {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min(0.1, (now - lastTs) / 1000);
      lastTs = now;

      const state = useAstroStore.getState();

      // Advance transformation basis animation smoothly if active
      if (state.transformAnim.active) {
        const nextP = Math.min(1, state.transformAnim.progress + dt * 0.65);
        setTransformAnimProgress(nextP, nextP < 1);
        needsRenderRef.current = true;
      }

      // Check damping on active controls
      let dampingActive = false;
      for (const vpId of state.visibleViewports) {
        const rt = runtimes[vpId];
        if (rt && rt.controls.update()) {
          dampingActive = true;
        }
      }

      if (!needsRenderRef.current && !dampingActive) return;
      needsRenderRef.current = false;

      const contRect = container.getBoundingClientRect();
      if (contRect.width <= 0 || contRect.height <= 0) return;

      const bgHex = state.theme === 'dark' ? 0x0b111c : 0xf1f5f9;
      renderer.setScissorTest(false);
      renderer.setClearColor(bgHex, 1);
      renderer.clear(true, true, false);
      renderer.setScissorTest(true);

      for (const vpId of state.visibleViewports) {
        const paneEl = paneRefs.current[vpId];
        if (!paneEl) continue;
        const rect = paneEl.getBoundingClientRect();
        if (rect.width <= 2 || rect.height <= 2) continue;

        const left = Math.round(rect.left - contRect.left);
        const bottom = Math.round(contRect.bottom - rect.bottom);
        const w = Math.round(rect.width);
        const h = Math.round(rect.height);

        const rt = runtimes[vpId];
        const aspect = w / Math.max(1, h);

        let activeCam: THREE.Camera;
        if (state.cameraProjection === 'orthographic') {
          const halfH = 1.65;
          rt.orthoCam.left = -halfH * aspect;
          rt.orthoCam.right = halfH * aspect;
          rt.orthoCam.top = halfH;
          rt.orthoCam.bottom = -halfH;
          rt.orthoCam.updateProjectionMatrix();
          activeCam = rt.orthoCam;
        } else {
          rt.perspCam.aspect = aspect;
          rt.perspCam.updateProjectionMatrix();
          activeCam = rt.perspCam;
        }

        // Apply smooth basis quaternion rotation preview on combined sphere during animation
        if (vpId === 'combined' && rt.contentRoot) {
          if (state.transformAnim.active) {
            const ease = 1 - Math.pow(1 - state.transformAnim.progress, 3);
            rt.contentRoot.rotation.y = (1 - ease) * 0.45;
            rt.contentRoot.rotation.x = Math.sin(ease * Math.PI) * 0.22;
          } else {
            rt.contentRoot.rotation.set(0, 0, 0);
          }
        }

        renderer.setViewport(left, bottom, w, h);
        renderer.setScissor(left, bottom, w, h);
        renderer.render(rt.scene, activeCam);
      }
    };

    rafId = requestAnimationFrame(animate);

    return () => {
      cancelAnimationFrame(rafId);
      ro.disconnect();
      activeExportBridge = null;
      for (const id of ALL_VIEWPORTS) {
        const rt = runtimes[id];
        rt.controls.dispose();
        if (rt.contentRoot) {
          rt.scene.remove(rt.contentRoot);
          disposeObject3D(rt.contentRoot);
        }
      }
      renderer.dispose();
      rendererRef.current = null;
      runtimesRef.current = null;
    };
  }, [setTransformAnimProgress]);

  // -------------------------------------------------------------------------
  // 2. Re-bind OrbitControls DOM elements when visible viewports/layout change
  // -------------------------------------------------------------------------
  useEffect(() => {
    const runtimes = runtimesRef.current;
    if (!runtimes) return;
    for (const id of ALL_VIEWPORTS) {
      const rt = runtimes[id];
      const paneEl = paneRefs.current[id];
      if (paneEl && rt.domElement !== paneEl) {
        rt.controls.disconnect();
        rt.controls.connect(paneEl);
        rt.domElement = paneEl;
      }
    }
    needsRenderRef.current = true;
  }, [visibleViewports, layoutMode, focusedViewport]);

  // -------------------------------------------------------------------------
  // 3. Rebuild Scene Geometry cleanly when astronomical state or layers change
  // -------------------------------------------------------------------------
  useEffect(() => {
    const runtimes = runtimesRef.current;
    if (!runtimes || !result.valid) return;
    const isDark = theme === 'dark';

    for (const vpId of ALL_VIEWPORTS) {
      const rt = runtimes[vpId];
      if (rt.contentRoot) {
        rt.scene.remove(rt.contentRoot);
        disposeObject3D(rt.contentRoot);
        rt.contentRoot = null;
      }
      const effLayers = resolveEffectiveLayers(layers, perViewportLayers, vpId);
      const nextContent = buildSphereSceneContent({
        viewportId: vpId,
        result,
        bodies,
        visibleBodies,
        selectedObjectId,
        layers: effLayers,
        combinedOrientation,
        isDark,
        quality,
        pendingPointA,
        activeMeasurement,
      });
      rt.scene.add(nextContent);
      rt.contentRoot = nextContent;
    }
    needsRenderRef.current = true;
  }, [
    result,
    bodies,
    visibleBodies,
    selectedObjectId,
    layers,
    perViewportLayers,
    combinedOrientation,
    theme,
    quality,
    pendingPointA,
    activeMeasurement,
  ]);

  // Update pixel ratio when quality changes
  useEffect(() => {
    const renderer = rendererRef.current;
    const container = containerRef.current;
    if (!renderer || !container) return;
    const dprCap = quality === 'high' ? 2 : quality === 'balanced' ? 1.5 : 1;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, dprCap));
    renderer.setSize(container.clientWidth, container.clientHeight, false);
    needsRenderRef.current = true;
  }, [quality, cameraProjection, syncCameras, transformAnim.active]);

  // -------------------------------------------------------------------------
  // 4. Handle Camera Preset Requests
  // -------------------------------------------------------------------------
  useEffect(() => {
    if (!cameraPresetRequest || !runtimesRef.current) return;
    const targets: ViewportId[] =
      cameraPresetRequest.target === 'all' ? ALL_VIEWPORTS : [cameraPresetRequest.target];
    const pos = getCameraPresetPosition(cameraPresetRequest.preset);
    for (const id of targets) {
      const rt = runtimesRef.current[id];
      rt.perspCam.position.copy(pos);
      rt.controls.target.set(0, 0, 0);
      rt.perspCam.lookAt(0, 0, 0);
      rt.controls.update();
    }
    needsRenderRef.current = true;
  }, [cameraPresetRequest]);

  // -------------------------------------------------------------------------
  // 5. Scissored-Viewport Pointer Picking (Object selection & Measurement)
  // -------------------------------------------------------------------------
  const handlePanePointerDown = (vpId: ViewportId, e: React.PointerEvent<HTMLDivElement>) => {
    pointerDownPosRef.current = { x: e.clientX, y: e.clientY, vp: vpId };
  };

  const handlePanePointerUp = (vpId: ViewportId, e: React.PointerEvent<HTMLDivElement>) => {
    const down = pointerDownPosRef.current;
    pointerDownPosRef.current = null;
    if (!down || down.vp !== vpId) return;
    const distPx = Math.hypot(e.clientX - down.x, e.clientY - down.y);
    if (distPx > 5) return; // Ignore orbit drag!

    const paneEl = paneRefs.current[vpId];
    const runtimes = runtimesRef.current;
    if (!paneEl || !runtimes) return;

    const rect = paneEl.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;

    const ndc = new THREE.Vector2(
      ((e.clientX - rect.left) / rect.width) * 2 - 1,
      -((e.clientY - rect.top) / rect.height) * 2 + 1,
    );

    const rt = runtimes[vpId];
    const cam = cameraProjection === 'orthographic' ? rt.orthoCam : rt.perspCam;
    const raycaster = new THREE.Raycaster();
    raycaster.setFromCamera(ndc, cam);

    if (!rt.contentRoot) return;
    const hits = raycaster.intersectObjects(rt.contentRoot.children, true);

    // 1. Check pickable celestial bodies / target first
    const bodyHit = hits.find((h) => h.object.userData?.pickable);
    if (bodyHit) {
      const bodyId = bodyHit.object.userData.bodyId as CelestialBodyId | 'target';
      if (measurementPickingActive) {
        if (bodyId === 'target') {
          pickMeasurementPointFromHorizonVec('Objek X', result.vectors.horizon);
        } else {
          const found = bodies.find((b) => b.id === bodyId);
          if (found) pickMeasurementPointFromHorizonVec(found.nameId, found.vectors.horizon);
        }
      } else {
        setSelectedObjectId(bodyId);
        setRightTab('inspector');
      }
      return;
    }

    // 2. If measurement picking is active, pick point directly on celestial sphere surface!
    if (measurementPickingActive) {
      const sphereHit = hits.find((h) => h.object.userData?.pickableSphere);
      if (sphereHit) {
        const pThree = sphereHit.point.clone().normalize();
        const vViewport = vecNormalize(fromThreeCoords([pThree.x, pThree.y, pThree.z]));
        // Map back from viewport basis to canonical Horizon NWZ vector
        const displayFrame = vpId === 'combined' ? combinedOrientation : vpId;
        let vHor = vViewport;
        if (displayFrame === 'equatorial') {
          vHor = vecNormalize(mat3MulVec(result.matricesToHorizon.equatorialToHorizon, vViewport));
        } else if (displayFrame === 'ecliptic') {
          vHor = vecNormalize(mat3MulVec(result.matricesToHorizon.eclipticToHorizon, vViewport));
        }
        const label = pendingPointA ? 'Titik Bola B' : 'Titik Bola A';
        pickMeasurementPointFromHorizonVec(label, vHor);
      }
    }
  };

  // Zoom & keyboard helpers for each pane
  const zoomPane = (vpId: ViewportId, factor: number) => {
    const rt = runtimesRef.current?.[vpId];
    if (!rt) return;
    const offset = rt.perspCam.position.clone().sub(rt.controls.target);
    const nextLen = Math.min(7.2, Math.max(1.5, offset.length() * factor));
    offset.setLength(nextLen);
    rt.perspCam.position.copy(rt.controls.target).add(offset);
    rt.controls.update();
    needsRenderRef.current = true;
  };

  const handlePaneKeyDown = (vpId: ViewportId, e: React.KeyboardEvent<HTMLDivElement>) => {
    const rt = runtimesRef.current?.[vpId];
    if (!rt) return;
    const step = 0.14;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      const angle = e.key === 'ArrowLeft' ? step : -step;
      rt.perspCam.position.applyAxisAngle(new THREE.Vector3(0, 1, 0), angle);
      rt.controls.update();
      needsRenderRef.current = true;
    } else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
      e.preventDefault();
      const spherical = new THREE.Spherical().setFromVector3(rt.perspCam.position);
      spherical.phi = Math.max(0.12, Math.min(Math.PI - 0.12, spherical.phi + (e.key === 'ArrowUp' ? -step : step)));
      rt.perspCam.position.setFromSpherical(spherical);
      rt.controls.update();
      needsRenderRef.current = true;
    } else if (e.key === '+' || e.key === '=') {
      e.preventDefault();
      zoomPane(vpId, 0.85);
    } else if (e.key === '-') {
      e.preventDefault();
      zoomPane(vpId, 1.18);
    } else if (e.key.toLowerCase() === 'r') {
      e.preventDefault();
      requestCameraPreset(vpId, 'default');
    }
  };

  const gridClass =
    visibleViewports.length === 1
      ? 'viewport-grid-1'
      : visibleViewports.length === 2
        ? 'viewport-grid-2'
        : visibleViewports.length === 3
          ? 'viewport-grid-3'
          : 'viewport-grid-4';

  return (
    <div ref={containerRef} className="viewport-stage" aria-label="Area Visualisasi Bola Langit 3D">
      <canvas ref={canvasRef} className="webgl-shared-canvas" />

      <div className={`viewport-grid ${gridClass}`}>
        {visibleViewports.map((vpId) => {
          const meta = VIEWPORT_META[vpId];
          const isFocused = focusedViewport === vpId;
          return (
            <div
              key={vpId}
              ref={(el) => {
                paneRefs.current[vpId] = el;
              }}
              tabIndex={0}
              role="region"
              aria-label={`${meta.title} — ${meta.subtitle}`}
              className={`viewport-pane ${measurementPickingActive ? 'picking-active' : ''}`}
              onPointerDown={(e) => handlePanePointerDown(vpId, e)}
              onPointerUp={(e) => handlePanePointerUp(vpId, e)}
              onKeyDown={(e) => handlePaneKeyDown(vpId, e)}
            >
              {/* Minimal Scientific Viewport Header */}
              <div
                className="viewport-pane-header"
                onPointerDown={(e) => e.stopPropagation()}
              >
                <div className="vp-title-wrap">
                  <span className="vp-dot" style={{ backgroundColor: meta.color }} />
                  <div>
                    <div className="vp-title">{meta.title}</div>
                    <div className="vp-subtitle">{meta.subtitle}</div>
                  </div>
                </div>

                <div className="vp-controls">
                  {vpId === 'combined' && (
                    <select
                      className="vp-mini-select"
                      aria-label="Orientasi basis bola gabungan"
                      value={combinedOrientation}
                      onChange={(e) => setCombinedOrientation(e.target.value as 'horizon' | 'equatorial' | 'ecliptic')}
                      title="Basis acuan orientasi bola gabungan (tidak mengubah nilai koordinat)"
                    >
                      <option value="horizon">Basis: Horizon</option>
                      <option value="equatorial">Basis: Ekuatorial</option>
                      <option value="ecliptic">Basis: Ekliptika</option>
                    </select>
                  )}

                  <div className="vp-preset-wrap">
                    <button
                      type="button"
                      className="vp-icon-btn"
                      title="Preset sudut pandang kamera"
                      onClick={() => setOpenPresetMenu(openPresetMenu === vpId ? null : vpId)}
                    >
                      <Camera size={13} />
                    </button>
                    {openPresetMenu === vpId && (
                      <div className="vp-preset-menu">
                        {(
                          [
                            ['default', 'Perspektif Bawaan'],
                            ['zenith', 'Zenit / Kutub Utara'],
                            ['scp', 'Nadir / Kutub Selatan'],
                            ['horizon', 'Sisi Bidang Dasar'],
                            ['side', 'Tampak Samping'],
                          ] as [CameraPresetId, string][]
                        ).map(([pId, pLbl]) => (
                          <button
                            key={pId}
                            type="button"
                            className="vp-preset-item"
                            onClick={() => {
                              requestCameraPreset(vpId, pId);
                              setOpenPresetMenu(null);
                            }}
                          >
                            {pLbl}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  <button
                    type="button"
                    className="vp-icon-btn"
                    title="Perbesar (Zoom In)"
                    onClick={() => zoomPane(vpId, 0.85)}
                  >
                    <ZoomIn size={13} />
                  </button>
                  <button
                    type="button"
                    className="vp-icon-btn"
                    title="Perkecil (Zoom Out)"
                    onClick={() => zoomPane(vpId, 1.18)}
                  >
                    <ZoomOut size={13} />
                  </button>
                  <button
                    type="button"
                    className="vp-icon-btn"
                    title="Reset kamera (R)"
                    onClick={() => requestCameraPreset(vpId, 'default')}
                  >
                    <RotateCcw size={13} />
                  </button>
                  <button
                    type="button"
                    className="vp-icon-btn"
                    title={isFocused ? 'Kembali ke Four View' : 'Fokuskan viewport ini'}
                    onClick={() => setFocusedViewport(isFocused ? null : vpId)}
                  >
                    {isFocused ? <Minimize2 size={13} /> : <Maximize2 size={13} />}
                  </button>
                </div>
              </div>

              {/* Compact Bottom Coordinate Watermark */}
              <div className="viewport-pane-footer" onPointerDown={(e) => e.stopPropagation()}>
                {vpId === 'horizon' && (
                  <span className="mono-chip">
                    h {result.horizon.altitudeDeg.toFixed(2)}° · A{' '}
                    {result.horizon.isAzimuthUndefined ? 'Tak terdef.' : `${result.horizon.azimuthDeg.toFixed(2)}°`}
                  </span>
                )}
                {vpId === 'equatorial' && (
                  <span className="mono-chip">
                    α {result.equatorial.isRaUndefined ? 'Tak terdef.' : `${result.equatorial.raHours.toFixed(3)}h`} · δ{' '}
                    {result.equatorial.decDeg.toFixed(2)}°
                  </span>
                )}
                {vpId === 'ecliptic' && (
                  <span className="mono-chip">
                    λ {result.ecliptic.isLonUndefined ? 'Tak terdef.' : `${result.ecliptic.lonDeg.toFixed(2)}°`} · β{' '}
                    {result.ecliptic.latDeg.toFixed(2)}°
                  </span>
                )}
                {vpId === 'combined' && (
                  <span className="mono-chip">
                    <Compass size={11} style={{ marginRight: 4 }} />
                    ε {result.timeState.obliquityDeg.toFixed(3)}° · LST {result.timeState.activeLstHours.toFixed(2)}h
                  </span>
                )}
                {measurementPickingActive && (
                  <span className="picking-pill">
                    {pendingPointA ? 'Klik Titik B pada bola' : 'Klik Titik A pada bola'}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
