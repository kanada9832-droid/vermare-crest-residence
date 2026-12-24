/**
 * Comprehensive Playwright Verification & Visual Regression Suite
 * Covers every requirement of Spec §8 (desktop/tablet/mobile/wide, forward/backward scroll scrub,
 * chapters, lightbox, keyboard, reload mid-scene, 200% text scale, slow network, reduced motion,
 * WebGL fallback, 3D presets, PDF download, and motion walkthrough video).
 */

import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = path.resolve(__dirname, '..');
const OUT_DIR = path.join(PROJECT_DIR, 'docs', 'verification');
const BASE_URL = process.env.SITE_URL || 'http://127.0.0.1:4321';

function findBrowser() {
  const candidates = [
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) return p;
  }
  return undefined;
}

async function waitStable(page, ms = 350) {
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(ms);
}

async function getHeroBounds(page) {
  return await page.evaluate(() => {
    const hero = document.querySelector('[data-hero-section]');
    const spacer = hero?.closest('.pin-spacer') || hero;
    const rect = spacer.getBoundingClientRect();
    const top = rect.top + window.scrollY;
    const maxScroll = Math.max(1, rect.height - window.innerHeight);
    return { top, maxScroll, spacerHeight: rect.height };
  });
}

async function checkOverflowAndMedia(page, label) {
  return await page.evaluate((lbl) => {
    const doc = document.documentElement;
    const overflowX = doc.scrollWidth - doc.clientWidth;
    const brokenImgs = Array.from(document.querySelectorAll('img'))
      .filter((img) => {
        const style = window.getComputedStyle(img);
        if (style.display === 'none' || style.visibility === 'hidden' || img.offsetParent === null) return false;
        return !img.complete || img.naturalWidth === 0;
      })
      .map((img) => img.getAttribute('src'));
    const h1 = document.querySelector('h1');
    const h1Font = h1 ? window.getComputedStyle(h1).fontFamily : '';
    const h1Size = h1 ? window.getComputedStyle(h1).fontSize : '';
    return { label: lbl, overflowX, brokenImgs, h1Font, h1Size, scrollHeight: doc.scrollHeight };
  }, label);
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const executablePath = findBrowser();
  const report = {
    url: BASE_URL,
    browser: executablePath || 'msedge',
    consoleErrors: [],
    pageErrors: [],
    viewports: [],
    scrollCheckpointsForward: [],
    scrollCheckpointsBackward: [],
    interactions: {},
    edgeCases: {},
  };

  const browser = await chromium.launch({
    headless: true,
    executablePath,
    channel: executablePath ? undefined : 'msedge',
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'],
  });

  try {
    // -----------------------------------------------------------------------
    // 1. MULTI-VIEWPORT RESPONSIVE & FULL-SECTION VISUAL CHECKS
    // -----------------------------------------------------------------------
    const viewports = [
      { name: 'mobile-390x844', width: 390, height: 844, isMobile: true, hasTouch: true },
      { name: 'tablet-768x1024', width: 768, height: 1024, isMobile: false, hasTouch: true },
      { name: 'desktop-1440x900', width: 1440, height: 900, isMobile: false, hasTouch: false },
      { name: 'wide-1920x1080', width: 1920, height: 1080, isMobile: false, hasTouch: false },
    ];

    for (const vp of viewports) {
      const ctx = await browser.newContext({
        viewport: { width: vp.width, height: vp.height },
        isMobile: vp.isMobile,
        hasTouch: vp.hasTouch,
        deviceScaleFactor: 1,
      });
      const page = await ctx.newPage();
      const errs = [];
      page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
      page.on('pageerror', (e) => errs.push(e.message));

      await page.goto(BASE_URL, { waitUntil: 'networkidle' });
      await waitStable(page, 600);
      await page.screenshot({ path: path.join(OUT_DIR, `vp-${vp.name}-hero.png`) });

      // Scroll through sections to trigger lazy images + WebGL 3D study
      for (const secId of ['residence', 'gallery', 'study', 'dossier', 'viewing']) {
        await page.locator(`#${secId}`).scrollIntoViewIfNeeded();
        await waitStable(page, secId === 'study' ? 1400 : 450);
        if (vp.name === 'desktop-1440x900' || vp.name === 'mobile-390x844') {
          await page.screenshot({ path: path.join(OUT_DIR, `vp-${vp.name}-${secId}.png`) });
        }
      }

      const metrics = await checkOverflowAndMedia(page, vp.name);
      const studyState = await page.locator('#study-viewport').getAttribute('data-webgl');
      report.viewports.push({ ...metrics, studyWebglState: studyState, errors: errs });
      report.consoleErrors.push(...errs.map((e) => `[${vp.name}] ${e}`));
      await ctx.close();
    }

    // -----------------------------------------------------------------------
    // 2. DESKTOP 1440x900 FORWARD & BACKWARD SCROLL-CINEMA + INTERACTIONS
    // -----------------------------------------------------------------------
    const ctxMain = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctxMain.newPage();
    page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(`[main] ${m.text()}`); });
    page.on('pageerror', (e) => report.pageErrors.push(e.message));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await page.waitForFunction(() => {
      const v = document.querySelector('[data-hero-video]');
      return v && v.readyState >= 1 && Number.isFinite(v.duration) && v.duration > 0;
    }, { timeout: 15000 });
    await waitStable(page, 400);

    const bounds = await getHeroBounds(page);
    const pcts = [0, 25, 50, 60, 65, 75, 100];

    // Forward pass
    for (const pct of pcts) {
      const y = bounds.top + bounds.maxScroll * (pct / 100);
      await page.evaluate((scrollY) => window.scrollTo(0, scrollY), y);
      await page.waitForTimeout(420);
      const st = await page.evaluate(() => {
        const v = document.querySelector('[data-hero-video]');
        const activePanel = document.querySelector('[data-chapter-panel][data-active="true"]')?.getAttribute('data-chapter-panel');
        const tc = document.querySelector('[data-hero-timecode]')?.textContent;
        return { time: Number((v?.currentTime ?? 0).toFixed(2)), activePanel, tc };
      });
      await page.screenshot({ path: path.join(OUT_DIR, `scroll-fwd-${String(pct).padStart(3, '0')}pct.png`) });
      report.scrollCheckpointsForward.push({ pct, ...st });
    }

    // Pause stability check (no catching-up lurch after stopping scroll at 60%)
    await page.evaluate((y) => window.scrollTo(0, y), bounds.top + bounds.maxScroll * 0.60);
    await page.waitForTimeout(350);
    const tPause1 = await page.evaluate(() => document.querySelector('[data-hero-video]')?.currentTime ?? 0);
    await page.waitForTimeout(550);
    const tPause2 = await page.evaluate(() => document.querySelector('[data-hero-video]')?.currentTime ?? 0);
    report.interactions.pauseDriftSeconds = Number(Math.abs(tPause2 - tPause1).toFixed(4));

    // Backward pass (100 -> 0%)
    for (const pct of [100, 75, 65, 60, 50, 25, 0]) {
      const y = bounds.top + bounds.maxScroll * (pct / 100);
      await page.evaluate((scrollY) => window.scrollTo(0, scrollY), y);
      await page.waitForTimeout(400);
      const st = await page.evaluate(() => {
        const v = document.querySelector('[data-hero-video]');
        const activePanel = document.querySelector('[data-chapter-panel][data-active="true"]')?.getAttribute('data-chapter-panel');
        return { time: Number((v?.currentTime ?? 0).toFixed(2)), activePanel };
      });
      report.scrollCheckpointsBackward.push({ pct, ...st });
    }

    // Chapter button click
    await page.locator('[data-chapter-jump="crown"]').click();
    await page.waitForTimeout(900);
    const afterChapterClick = await page.evaluate(() => ({
      scrollY: Math.round(window.scrollY),
      activePanel: document.querySelector('[data-chapter-panel][data-active="true"]')?.getAttribute('data-chapter-panel'),
    }));
    report.interactions.chapterJumpCrown = afterChapterClick;

    // Reload mid-scene check
    await page.reload({ waitUntil: 'networkidle' });
    await waitStable(page, 500);
    report.interactions.midSceneReloadOk = await page.evaluate(() => document.querySelectorAll('[data-hero-section]').length === 1);

    // Language switch EN -> RU -> EN
    await page.locator('[data-set-lang="ru"]').click();
    await page.waitForTimeout(150);
    const ruTitle = await page.locator('#gallery .gallery-title').innerText();
    await page.locator('[data-set-lang="en"]').click();
    await page.waitForTimeout(150);
    report.interactions.i18nRuTitle = ruTitle.replace(/\s+/g, ' ').trim();

    // Gallery Lightbox open, ArrowRight, Escape & focus return
    const firstCard = page.locator('[data-gallery-open="0"]').first();
    await firstCard.scrollIntoViewIfNeeded();
    await firstCard.click();
    await page.waitForTimeout(250);
    const lbOpen1 = await page.locator('#gallery-lightbox').evaluate((d) => d.open);
    const counter1 = await page.locator('#lightbox-counter').innerText();
    await page.keyboard.press('ArrowRight');
    await page.waitForTimeout(200);
    const counter2 = await page.locator('#lightbox-counter').innerText();
    await page.screenshot({ path: path.join(OUT_DIR, 'interaction-lightbox.png') });
    await page.keyboard.press('Escape');
    await page.waitForTimeout(200);
    const lbClosed = await page.locator('#gallery-lightbox').evaluate((d) => !d.open);
    const focusReturned = await page.evaluate(() => document.activeElement?.getAttribute('data-gallery-open') === '0');
    report.interactions.lightbox = { lbOpen1, counter1, counter2, lbClosed, focusReturned };

    // 3D Study presets & drag rotation
    await page.locator('#study').scrollIntoViewIfNeeded();
    await waitStable(page, 1400);
    const studyWebgl = await page.locator('#study-viewport').getAttribute('data-webgl');
    await page.locator('[data-study-preset="crown"]').click();
    await page.waitForTimeout(1100);
    await page.screenshot({ path: path.join(OUT_DIR, 'interaction-3d-crown.png') });
    await page.locator('[data-study-preset="podium"]').click();
    await page.waitForTimeout(1100);
    await page.screenshot({ path: path.join(OUT_DIR, 'interaction-3d-podium.png') });
    await page.locator('#study-reset-view').click();
    await page.waitForTimeout(1050);
    const resetPressed = await page.locator('[data-study-preset="tower"]').getAttribute('aria-pressed');
    report.interactions.study3D = { studyWebgl, resetPressed };

    // PDF Dossier fetch & real size check
    const pdfInfo = await page.evaluate(async () => {
      const link = document.getElementById('dossier-download-link');
      const badge = document.getElementById('dossier-size-badge')?.textContent;
      const res = await fetch(link.getAttribute('href'));
      const buf = await res.arrayBuffer();
      return {
        status: res.status,
        contentType: res.headers.get('content-type'),
        bytes: buf.byteLength,
        badge,
      };
    });
    report.interactions.pdfDossier = pdfInfo;

    // Keyboard navigation & Skip flight
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.waitForTimeout(200);
    await page.keyboard.press('Tab');
    await page.keyboard.press('Tab');
    const focusedSkip = await page.evaluate(() => document.activeElement?.hasAttribute('data-skip-flight'));
    report.interactions.keyboardSkipLinkFocused = Boolean(focusedSkip);

    await ctxMain.close();

    // -----------------------------------------------------------------------
    // 3. EDGE CASES: REDUCED MOTION, 200% TEXT SCALE, NO WEBGL, SLOW NETWORK
    // -----------------------------------------------------------------------
    // Reduced motion
    const ctxRm = await browser.newContext({
      viewport: { width: 1440, height: 900 },
      reducedMotion: 'reduce',
    });
    const pageRm = await ctxRm.newPage();
    await pageRm.goto(BASE_URL, { waitUntil: 'networkidle' });
    await waitStable(pageRm, 400);
    const rmStatic = await pageRm.locator('[data-hero-section]').getAttribute('data-static');
    const rmCards = await pageRm.locator('.static-chapter-card').count();
    await pageRm.screenshot({ path: path.join(OUT_DIR, 'edge-reduced-motion.png') });
    report.edgeCases.reducedMotion = { dataStatic: rmStatic, visibleChapterCards: rmCards };
    await ctxRm.close();

    // WebGL failure fallback check (override getContext to return null for webgl)
    const ctxNoGl = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const pageNoGl = await ctxNoGl.newPage();
    await pageNoGl.addInitScript(() => {
      const orig = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function (type, ...rest) {
        if (String(type).includes('webgl')) return null;
        return orig.call(this, type, ...rest);
      };
    });
    await pageNoGl.goto(BASE_URL, { waitUntil: 'networkidle' });
    await pageNoGl.locator('#study').scrollIntoViewIfNeeded();
    await waitStable(pageNoGl, 600);
    const noGlState = await pageNoGl.locator('#study-viewport').getAttribute('data-webgl');
    await pageNoGl.locator('[data-study-preset="crown"]').click();
    await pageNoGl.waitForTimeout(250);
    const fallbackSrcCrown = await pageNoGl.locator('#study-fallback-img').getAttribute('src');
    await pageNoGl.screenshot({ path: path.join(OUT_DIR, 'edge-no-webgl-fallback.png') });
    report.edgeCases.noWebGL = { state: noGlState, switchedSrc: fallbackSrcCrown };
    await ctxNoGl.close();

    // 200% text scale check
    const ctxZoom = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const pageZoom = await ctxZoom.newPage();
    await pageZoom.goto(BASE_URL, { waitUntil: 'networkidle' });
    await pageZoom.addStyleTag({ content: 'html { font-size: 32px !important; }' });
    await waitStable(pageZoom, 400);
    const zoomOverflow = await pageZoom.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    report.edgeCases.textScale200 = { overflowX: zoomOverflow };
    await ctxZoom.close();

    // Slow network check (poster visible immediately while video streams)
    const ctxSlow = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const pageSlow = await ctxSlow.newPage();
    const cdp = await ctxSlow.newCDPSession(pageSlow);
    await cdp.send('Network.emulateNetworkConditions', {
      offline: false,
      downloadThroughput: (750 * 1024) / 8,
      uploadThroughput: (250 * 1024) / 8,
      latency: 150,
    });
    await pageSlow.goto(BASE_URL, { waitUntil: 'domcontentloaded' });
    await pageSlow.waitForTimeout(1200);
    const slowPosterOk = await pageSlow.evaluate(() => {
      const img = document.querySelector('[data-hero-poster]');
      return Boolean(img && img.complete && img.naturalWidth > 0);
    });
    report.edgeCases.slowNetwork = { posterVisibleEarly: slowPosterOk };
    await ctxSlow.close();

    // -----------------------------------------------------------------------
    // 4. SHORT MOTION WALKTHROUGH VIDEO RECORDING via system FFmpeg (Spec §8)
    // -----------------------------------------------------------------------
    const recDir = path.join(OUT_DIR, '_walkthrough_frames');
    fs.mkdirSync(recDir, { recursive: true });
    const ctxRec = await browser.newContext({ viewport: { width: 1280, height: 720 } });
    const pageRec = await ctxRec.newPage();
    await pageRec.goto(BASE_URL, { waitUntil: 'networkidle' });
    await pageRec.waitForFunction(() => {
      const v = document.querySelector('[data-hero-video]');
      return v && v.readyState >= 2;
    }, { timeout: 15000 });
    await pageRec.waitForTimeout(350);
    const recBounds = await getHeroBounds(pageRec);
    const totalSteps = 48;
    for (let step = 0; step <= totalSteps; step++) {
      const y = recBounds.top + recBounds.maxScroll * (step / 40);
      await pageRec.evaluate((sy) => window.scrollTo(0, sy), y);
      await pageRec.waitForTimeout(160);
      await pageRec.screenshot({
        path: path.join(recDir, `f_${String(step + 1).padStart(3, '0')}.png`),
      });
    }
    await ctxRec.close();
    const destMp4 = path.join(OUT_DIR, 'flight-walkthrough.mp4');
    execFileSync('ffmpeg', [
      '-y', '-framerate', '10', '-i', path.join(recDir, 'f_%03d.png'),
      '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
      destMp4,
    ], { stdio: 'ignore' });
    fs.rmSync(recDir, { recursive: true, force: true });
    report.walkthroughVideo = destMp4;
  } finally {
    await browser.close();
  }

  const reportPath = path.join(OUT_DIR, 'audit-report.json');
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2), 'utf8');
  console.log(JSON.stringify(report, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
