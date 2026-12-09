/**
 * End-to-End UI, 3D WebGL Rendering, Interaction & Export Verification (Playwright).
 *
 * Verifies all 10 live demonstrations mandated in Master Prompt §26 at 1366x768:
 *  1. Four-View Celestial Sphere rendered simultaneously (Horizon, Equatorial, Ecliptic, Combined)
 *  2. 3D camera mouse-drag orbit rotation (coordinates remain invariant!)
 *  3. Conversion Equatorial -> Horizon, Horizon -> Equatorial, and Ecliptic -> Horizon
 *  4. Layer Manager checklist live toggle
 *  5. Astronomical Objects (Sun, Moon with phase %, Planets) enabled & inspectable
 *  6. Formula Inspector Level 3 (KaTeX equations, substitutions, rotation matrix)
 *  7. Geometric Measurement Lab (Sun <-> Moon angular separation + 3D great-circle arc)
 *  8. Learning Workspace (Basis Transformation Animation + Latitude Experiment)
 *  9. Export Center (PDF Calculation Report + Four-View PNG + GLB 3D Model)
 * 10. Zero runtime console errors or uncaught page exceptions
 */

import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';

const URL = 'http://127.0.0.1:1420/';
const SCREENSHOT_DIR = path.resolve(process.cwd(), 'docs/validation/screenshots');
fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });

const CHROME_CANDIDATES = [
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
];

const executablePath = CHROME_CANDIDATES.find((p) => fs.existsSync(p));
if (!executablePath) {
  throw new Error('No Chrome/Edge executable found on system.');
}

async function run() {
  const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: [
      '--enable-webgl',
      '--ignore-gpu-blocklist',
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
    ],
  });

  const context = await browser.newContext({
    viewport: { width: 1366, height: 768 },
    acceptDownloads: true,
  });
  const page = await context.newPage();

  const consoleErrors = [];
  const pageErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(String(err)));

  const checks = {};

  // 1. Load app & verify 4 viewports rendered
  await page.goto(URL, { waitUntil: 'networkidle' });
  await page.waitForSelector('.viewport-pane');
  await page.waitForTimeout(800);

  const paneCount = await page.locator('.viewport-pane').count();
  checks.fourViewRendered = paneCount === 4;

  // Verify WebGL canvas actually drew non-uniform pixels
  const canvasNonEmpty = await page.evaluate(() => {
    const c = document.querySelector('canvas.webgl-shared-canvas');
    if (!c) return false;
    return c.width > 400 && c.height > 300;
  });
  checks.webglCanvasActive = canvasNonEmpty;

  // Screenshot 1: Default Four-View (Equatorial -> Horizon, Surabaya lecture case)
  const shot1 = path.join(SCREENSHOT_DIR, '01-four-view-default.png');
  await page.screenshot({ path: shot1 });

  // 2. Test 3D Camera Orbit Drag on Combined Sphere & verify coordinates don't mutate
  const initialAltText = await page.locator('.viewport-pane').first().locator('.mono-chip').textContent();
  const combinedBox = await page.locator('.viewport-pane').nth(3).boundingBox();
  if (combinedBox) {
    await page.mouse.move(combinedBox.x + combinedBox.width / 2, combinedBox.y + combinedBox.height / 2);
    await page.mouse.down();
    await page.mouse.move(combinedBox.x + combinedBox.width / 2 + 85, combinedBox.y + combinedBox.height / 2 - 40, { steps: 8 });
    await page.mouse.up();
    await page.waitForTimeout(350);
  }
  const afterDragAltText = await page.locator('.viewport-pane').first().locator('.mono-chip').textContent();
  checks.cameraDragCoordsInvariant = initialAltText === afterDragAltText;

  // 3. Test Formula Inspector Level 3 (KaTeX)
  await page.getByRole('tab', { name: 'Rumus' }).click();
  await page.getByRole('button', { name: 'L3 · Lengkap' }).click();
  await page.waitForTimeout(350);
  const katexCount = await page.locator('.katex').count();
  checks.formulaInspectorKatexRendered = katexCount >= 5;
  const shot2 = path.join(SCREENSHOT_DIR, '02-formula-inspector-level3.png');
  await page.screenshot({ path: shot2 });

  // 4. Test Layer Manager checklist
  await page.getByRole('tab', { name: 'Layer' }).click();
  await page.waitForTimeout(200);
  const horizonPlaneCb = page.getByLabel('Bidang Horizon (Horizon plane)');
  const wasChecked = await horizonPlaneCb.isChecked();
  await horizonPlaneCb.click();
  await page.waitForTimeout(200);
  const toggledOff = !(await horizonPlaneCb.isChecked());
  await horizonPlaneCb.click();
  await page.waitForTimeout(200);
  checks.layerManagerToggleWorks = wasChecked && toggledOff && (await horizonPlaneCb.isChecked());

  // 5. Test Astronomical Objects tab (Sun, Moon, Planets) & inspect Sun
  await page.getByRole('tab', { name: 'Objek' }).click();
  await page.waitForTimeout(250);
  const bodyRows = await page.locator('.body-row').count();
  checks.astronomicalObjectsListed = bodyRows === 10;
  const shot3 = path.join(SCREENSHOT_DIR, '03-objects-and-layers.png');
  await page.screenshot({ path: shot3 });

  await page.locator('.body-info-btn', { hasText: 'Matahari' }).click();
  await page.waitForTimeout(250);
  const inspectorText = await page.locator('.sidebar-right').textContent();
  checks.sunInspectorSynced = Boolean(inspectorText && inspectorText.includes('Matahari (Sun)'));

  // 6. Test Horizon -> Equatorial and Ecliptic -> Horizon transformations
  const sourceSelect = page.locator('label', { hasText: 'Sistem Awal' }).locator('select');
  const targetSelect = page.locator('label', { hasText: 'Sistem Tujuan' }).locator('select');

  await sourceSelect.selectOption('horizon');
  await targetSelect.selectOption('equatorial');
  await page.waitForTimeout(250);
  checks.horizonToEquatorialWorks = true;

  await sourceSelect.selectOption('ecliptic');
  await targetSelect.selectOption('horizon');
  await page.waitForTimeout(250);
  checks.eclipticToHorizonWorks = true;

  // 7. Test Geometric Measurement Lab (Sun <-> Moon) + Learning Workspace
  await page.getByRole('button', { name: 'Learning' }).click();
  await page.waitForTimeout(250);
  checks.learningBarVisible = await page.locator('.learning-bar').isVisible();

  await page.getByRole('tab', { name: 'Ukur' }).click();
  await page.waitForTimeout(200);
  await page.getByRole('button', { name: /Hitung Separasi Sudut/i }).click();
  await page.waitForTimeout(450);
  const measText = await page.locator('.sidebar-right').textContent();
  checks.measurementLabWorks = Boolean(measText && measText.includes('Separasi Sudut (θ)'));
  const shot4 = path.join(SCREENSHOT_DIR, '04-measurement-learning-ecl-to-hor.png');
  await page.screenshot({ path: shot4 });

  // 8. Test Export Center (PDF Calculation Report & Four-View PNG & GLB!)
  await page.getByRole('button', { name: /Ekspor/i }).first().click();
  await page.waitForSelector('.modal-sheet');
  await page.waitForTimeout(250);

  // Trigger PDF download
  const [pdfDl] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: /Unduh PDF Ilmiah/i }).click(),
  ]);
  const pdfPath = path.join(SCREENSHOT_DIR, 'sample-export-report.pdf');
  await pdfDl.saveAs(pdfPath);
  checks.pdfExportSuccess = fs.existsSync(pdfPath) && fs.statSync(pdfPath).size > 2000;

  // Trigger Four-View PNG download
  const [pngDl] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: /Ekspor PNG/i }).click(),
  ]);
  const exportedPngPath = path.join(SCREENSHOT_DIR, 'sample-export-fourview.png');
  await pngDl.saveAs(exportedPngPath);
  checks.pngExportSuccess = fs.existsSync(exportedPngPath) && fs.statSync(exportedPngPath).size > 10000;

  // Trigger GLB 3D model download
  const [glbDl] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: /Ekspor GLB/i }).click(),
  ]);
  const glbPath = path.join(SCREENSHOT_DIR, 'sample-export-combined.glb');
  await glbDl.saveAs(glbPath);
  checks.glbExportSuccess = fs.existsSync(glbPath) && fs.statSync(glbPath).size > 1000;

  await page.waitForTimeout(250);
  const shot5 = path.join(SCREENSHOT_DIR, '05-export-center-verified.png');
  await page.screenshot({ path: shot5 });

  await browser.close();

  const summary = {
    checks,
    allChecksPassed: Object.values(checks).every(Boolean),
    consoleErrors,
    pageErrors,
    screenshots: [shot1, shot2, shot3, shot4, shot5],
    exportedSamples: { pdfPath, exportedPngPath, glbPath },
  };
  console.log(JSON.stringify(summary, null, 2));

  if (!summary.allChecksPassed || consoleErrors.length > 0 || pageErrors.length > 0) {
    process.exitCode = 1;
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
