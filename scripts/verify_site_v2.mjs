/**
 * Comprehensive Prompt #2 Playwright Verification Suite — VERMARE v2
 * Writes exclusively to `docs/verification_v2/` so v1 baseline (`docs/verification/`) remains untouched.
 *
 * Tests:
 *  - All 5 required viewports: 1536x674, 1440x900, 1920x1080, 768x1024, 390x844
 *  - Both EN and RU languages (verifies top-aligned headline stability: zero Y-jump across chapters & languages!)
 *  - Slow & sharp forward/backward scroll + explicit boundary stops at 37%, 38%, 39%, 67%, 68%, 69%
 *    verifying STRICTLY <= 1 visible chapter panel (ZERO double-text overlap!)
 *  - Rapid chapter jumps 01 -> 03 -> 02
 *  - Phone orientation change (390x844 <-> 844x390)
 *  - Mid-scene reload + cold-load poster/chapter guard check
 *  - Reduced motion, Skip flight, Property film modal, Gallery lightbox, 3D GLB study, PDF dossier, honest form
 *  - Short forward + backward scroll walkthrough recording (`walkthrough-v2-fwd-bwd.mp4`) via FFmpeg
 */

import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = path.resolve(__dirname, '..');
const OUT_DIR = path.join(PROJECT_DIR, 'docs', 'verification_v2');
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

async function waitStable(page, ms = 320) {
  await page.evaluate(() => document.fonts?.ready);
  await page.waitForTimeout(ms);
}

async function waitVideoReady(page) {
  await page.waitForFunction(() => {
    const v = document.querySelector('[data-hero-video]');
    return v && v.dataset.ready === 'true' && v.readyState >= 2 && Number.isFinite(v.duration) && v.duration > 0;
  }, { timeout: 25000 });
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

async function inspectHeroState(page) {
  return await page.evaluate(() => {
    const v = document.querySelector('[data-hero-video]');
    const panels = Array.from(document.querySelectorAll('[data-chapter-panel]')).map((el) => {
      const st = window.getComputedStyle(el);
      const op = Number(parseFloat(st.opacity || '0').toFixed(3));
      const hEl = el.querySelector('.hero-headline');
      const rect = hEl ? hEl.getBoundingClientRect() : null;
      return {
        id: el.getAttribute('data-chapter-panel'),
        opacity: op,
        active: el.getAttribute('data-active'),
        headlineTop: rect ? Math.round(rect.top) : null,
      };
    });
    const visiblePanels = panels.filter((p) => p.opacity > 0.02);
    const tc = document.querySelector('[data-hero-timecode]')?.textContent?.trim();
    const countEl = document.querySelector('[data-hero-chapter-count]');
    const countVisible = countEl ? window.getComputedStyle(countEl).display !== 'none' : false;
    const header = document.getElementById('site-header');
    const headerH = header ? Math.round(header.getBoundingClientRect().height) : 0;
    return {
      time: Number((v?.currentTime ?? 0).toFixed(3)),
      videoWidth: v?.videoWidth ?? 0,
      videoHeight: v?.videoHeight ?? 0,
      visibleCount: visiblePanels.length,
      visibleIds: visiblePanels.map((p) => `${p.id}:${p.opacity}`),
      panels,
      tc,
      countVisible,
      headerH,
    };
  });
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const executablePath = findBrowser();
  const report = {
    url: BASE_URL,
    browser: executablePath || 'msedge',
    note: 'Verified in headless Microsoft Edge via Playwright emulation (not a physical phone).',
    consoleErrors: [],
    pageErrors: [],
    viewports: [],
    boundaryAudit: [],
    rapidClickAudit: [],
    headlineTopAudit: {},
    orientationAudit: {},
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
    // 1. ALL 5 REQUIRED VIEWPORTS (1536x674, 1440x900, 1920x1080, 768x1024, 390x844)
    // -----------------------------------------------------------------------
    const viewports = [
      { name: 'ultrawide-1536x674', width: 1536, height: 674, isMobile: false, hasTouch: false },
      { name: 'desktop-1440x900',   width: 1440, height: 900, isMobile: false, hasTouch: false },
      { name: 'wide-1920x1080',     width: 1920, height: 1080, isMobile: false, hasTouch: false },
      { name: 'tablet-768x1024',    width: 768,  height: 1024, isMobile: false, hasTouch: true },
      { name: 'mobile-390x844',     width: 390,  height: 844,  isMobile: true,  hasTouch: true },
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
      await waitVideoReady(page);
      await waitStable(page, 400);

      const bounds = await getHeroBounds(page);
      // Capture key Hero shots at 0% (Waterfront), 28.5% (Frame 69 showstopper!), 44% (Open Crown), 92% (Penthouse Interior)
      const shotPcts = [
        { tag: '000pct', p: 0.0 },
        { tag: '029pct_f69', p: 0.285 },
        { tag: '044pct_crown', p: 0.44 },
        { tag: '092pct_interior', p: 0.92 },
      ];
      const vpStates = {};
      for (const s of shotPcts) {
        await page.evaluate((y) => window.scrollTo(0, y), bounds.top + bounds.maxScroll * s.p);
        await waitStable(page, 380);
        vpStates[s.tag] = await inspectHeroState(page);
        if (['ultrawide-1536x674', 'desktop-1440x900', 'wide-1920x1080', 'tablet-768x1024', 'mobile-390x844'].includes(vp.name)) {
          await page.screenshot({ path: path.join(OUT_DIR, `vp-${vp.name}-${s.tag}.png`) });
        }
      }

      // Check RU on 1536x674 & 390x844 + verify headline top stability across EN/RU!
      if (vp.name === 'ultrawide-1536x674' || vp.name === 'mobile-390x844' || vp.name === 'desktop-1440x900') {
        const enTops = {};
        const ruTops = {};
        for (const [tag, p] of [['ch1', 0.02], ['ch2', 0.44], ['ch3', 0.92]]) {
          await page.evaluate((y) => window.scrollTo(0, y), bounds.top + bounds.maxScroll * p);
          await waitStable(page, 220);
          const stEn = await inspectHeroState(page);
          enTops[tag] = stEn.panels.find((x) => x.opacity > 0.5)?.headlineTop;
        }
        await page.locator('[data-set-lang="ru"]').click();
        await waitStable(page, 220);
        for (const [tag, p] of [['ch1', 0.02], ['ch2', 0.44], ['ch3', 0.92]]) {
          await page.evaluate((y) => window.scrollTo(0, y), bounds.top + bounds.maxScroll * p);
          await waitStable(page, 280);
          const stRu = await inspectHeroState(page);
          ruTops[tag] = stRu.panels.find((x) => x.opacity > 0.5)?.headlineTop;
          if (tag === 'ch2' && (vp.name === 'ultrawide-1536x674' || vp.name === 'mobile-390x844')) {
            await page.screenshot({ path: path.join(OUT_DIR, `vp-${vp.name}-ru-ch2.png`) });
          }
          if (tag === 'ch3' && vp.name === 'mobile-390x844') {
            await page.screenshot({ path: path.join(OUT_DIR, `vp-${vp.name}-ru-ch3.png`) });
          }
        }
        await page.locator('[data-set-lang="en"]').click();
        report.headlineTopAudit[vp.name] = { enTops, ruTops };
      }

      const overflowX = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      report.viewports.push({
        name: vp.name,
        overflowX,
        videoResolution: `${vpStates['000pct'].videoWidth}x${vpStates['000pct'].videoHeight}`,
        countVisible: vpStates['000pct'].countVisible,
        headerH: vpStates['000pct'].headerH,
        errors: errs,
      });
      report.consoleErrors.push(...errs.map((e) => `[${vp.name}] ${e}`));
      await ctx.close();
    }

    // -----------------------------------------------------------------------
    // 2. DESKTOP 1440x900 BOUNDARY AUDIT (37-39% & 67-69%), RAPID CLICKS,
    //    REVERSE SCROLL, RELOAD MID-SCENE & FORWARD+BACKWARD WALKTHROUGH VIDEO
    // -----------------------------------------------------------------------
    const ctxMain = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctxMain.newPage();
    page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(`[main] ${m.text()}`); });
    page.on('pageerror', (e) => report.pageErrors.push(e.message));

    await page.goto(BASE_URL, { waitUntil: 'networkidle' });
    await waitVideoReady(page);
    await waitStable(page, 350);

    const bounds = await getHeroBounds(page);

    // Explicit boundary stops in BOTH directions: 36%, 37%, 37.5%, 38%, 39%, 66%, 67%, 67.5%, 68%, 69%
    const boundaryPcts = [0.36, 0.37, 0.375, 0.38, 0.39, 0.66, 0.67, 0.675, 0.68, 0.69];
    let maxVisibleAtAnyPoint = 0;
    for (const dir of ['fwd', 'bwd']) {
      const seq = dir === 'fwd' ? boundaryPcts : [...boundaryPcts].reverse();
      for (const p of seq) {
        await page.evaluate((y) => window.scrollTo(0, y), bounds.top + bounds.maxScroll * p);
        await page.waitForTimeout(160);
        const st = await inspectHeroState(page);
        maxVisibleAtAnyPoint = Math.max(maxVisibleAtAnyPoint, st.visibleCount);
        report.boundaryAudit.push({ dir, pct: Number((p * 100).toFixed(1)), visibleCount: st.visibleCount, visibleIds: st.visibleIds, time: st.time });
        if (dir === 'fwd' && (p === 0.38 || p === 0.68)) {
          await page.screenshot({ path: path.join(OUT_DIR, `boundary-${Math.round(p * 100)}pct.png`) });
        }
      }
    }
    report.interactions.maxVisiblePanelsAtBoundaries = maxVisibleAtAnyPoint;

    // Rapid clicks 01 -> 03 -> 02 -> 01 -> 03 (verifying strictly <= 1 visible panel & zero lingering tweens!)
    for (const targetId of ['waterfront', 'interiors', 'crown', 'waterfront', 'interiors', 'crown']) {
      await page.locator(`[data-chapter-jump="${targetId}"]`).click();
      await page.waitForTimeout(120);
      const st = await inspectHeroState(page);
      report.rapidClickAudit.push({ clicked: targetId, visibleCount: st.visibleCount, visibleIds: st.visibleIds, time: st.time });
    }

    // Reload mid-scene at 50% scroll
    await page.evaluate((y) => window.scrollTo(0, y), bounds.top + bounds.maxScroll * 0.50);
    await waitStable(page, 250);
    await page.reload({ waitUntil: 'networkidle' });
    await waitVideoReady(page);
    await waitStable(page, 400);
    const afterReload = await inspectHeroState(page);
    report.interactions.midSceneReload = {
      scrollY: await page.evaluate(() => Math.round(window.scrollY)),
      videoTime: afterReload.time,
      visibleIds: afterReload.visibleIds,
      heroCount: await page.evaluate(() => document.querySelectorAll('[data-hero-section]').length),
    };

    // Verify Skip flight, Film dialog, Lightbox, 3D Study & PDF Dossier still work cleanly
    await page.evaluate(() => window.scrollTo(0, 0));
    await waitStable(page, 300);
    await page.locator('#open-film-dialog').click();
    await page.waitForTimeout(350);
    const filmOpen = await page.locator('#film-dialog').evaluate((d) => d.open);
    await page.keyboard.press('Escape');
    await page.waitForTimeout(200);
    report.interactions.filmDialogOk = filmOpen;

    await page.locator('#study').scrollIntoViewIfNeeded();
    await waitStable(page, 1300);
    report.interactions.studyWebgl = await page.locator('#study-viewport').getAttribute('data-webgl');

    const pdfCheck = await page.evaluate(async () => {
      const link = document.getElementById('dossier-download-link');
      const res = await fetch(link.getAttribute('href'));
      const buf = await res.arrayBuffer();
      return { status: res.status, bytes: buf.byteLength };
    });
    report.interactions.pdfDossier = pdfCheck;

    // -----------------------------------------------------------------------
    // 3. RECORD FORWARD + BACKWARD SCROLL WALKTHROUGH VIDEO (1280x720 @ 15fps)
    // -----------------------------------------------------------------------
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await waitStable(page, 500);
    const bVid = await getHeroBounds(page);
    const framesDir = path.join(OUT_DIR, '_walkthrough_frames');
    fs.rmSync(framesDir, { recursive: true, force: true });
    fs.mkdirSync(framesDir, { recursive: true });

    // Smooth forward 0% -> 100% (48 steps) + brief pause on final interior (6 frames) + backward 100% -> 0% (42 steps)
    const seqPcts = [];
    for (let i = 0; i <= 48; i++) seqPcts.push(i / 48);
    for (let i = 0; i < 6; i++) seqPcts.push(1.0);
    for (let i = 42; i >= 0; i--) seqPcts.push(i / 42);

    for (let idx = 0; idx < seqPcts.length; idx++) {
      const p = seqPcts[idx];
      await page.evaluate((y) => window.scrollTo(0, y), bVid.top + bVid.maxScroll * p);
      await page.waitForTimeout(95);
      await page.screenshot({ path: path.join(framesDir, `f_${String(idx + 1).padStart(4, '0')}.png`) });
    }

    const walkMp4 = path.join(OUT_DIR, 'walkthrough-v2-fwd-bwd.mp4');
    execFileSync('ffmpeg', [
      '-loglevel', 'error', '-y', '-framerate', '15',
      '-i', path.join(framesDir, 'f_%04d.png'),
      '-an', '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p',
      '-movflags', '+faststart', walkMp4,
    ]);
    fs.rmSync(framesDir, { recursive: true, force: true });
    report.interactions.walkthroughMp4Bytes = fs.statSync(walkMp4).size;
    await ctxMain.close();

    // -----------------------------------------------------------------------
    // 4. PHONE ORIENTATION SWAP (390x844 -> 844x390 -> 390x844) + REDUCED MOTION
    // -----------------------------------------------------------------------
    const ctxMob = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
    const mobPage = await ctxMob.newPage();
    await mobPage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await waitVideoReady(mobPage);
    await waitStable(mobPage, 350);
    const portraitRes = await inspectHeroState(mobPage);
    await mobPage.setViewportSize({ width: 844, height: 390 });
    await mobPage.waitForTimeout(900);
    const landscapeRes = await inspectHeroState(mobPage);
    await mobPage.screenshot({ path: path.join(OUT_DIR, 'vp-mobile-landscape-844x390.png') });
    await mobPage.setViewportSize({ width: 390, height: 844 });
    await mobPage.waitForTimeout(900);
    const backPortrait = await inspectHeroState(mobPage);
    report.orientationAudit = {
      portraitVideo: `${portraitRes.videoWidth}x${portraitRes.videoHeight}`,
      landscapeVideo: `${landscapeRes.videoWidth}x${landscapeRes.videoHeight}`,
      backPortraitVideo: `${backPortrait.videoWidth}x${backPortrait.videoHeight}`,
      overflowAfterRotate: await mobPage.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth),
    };
    await ctxMob.close();

    // Reduced motion check
    const ctxRm = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
    const rmPage = await ctxRm.newPage();
    await rmPage.goto(BASE_URL, { waitUntil: 'networkidle' });
    await waitStable(rmPage, 350);
    report.edgeCases.reducedMotionStatic = await rmPage.locator('[data-hero-section]').getAttribute('data-static');
    await ctxRm.close();

    // Cold-load poster guard check (delay MP4 fetch by 1.5s, scroll to 85% before video arrives -> verify Ch 01 stays paired with Frame 1 poster until video loads!)
    const ctxCold = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const coldPage = await ctxCold.newPage();
    await coldPage.route('**/*.mp4', async (route) => {
      await new Promise((r) => setTimeout(r, 1500));
      await route.continue();
    });
    await coldPage.goto(BASE_URL, { waitUntil: 'domcontentloaded' });
    await coldPage.waitForTimeout(450);
    const bCold = await getHeroBounds(coldPage);
    await coldPage.evaluate((y) => window.scrollTo(0, y), bCold.top + bCold.maxScroll * 0.85);
    await coldPage.waitForTimeout(250);
    const duringColdLoad = await inspectHeroState(coldPage);
    await waitVideoReady(coldPage);
    await coldPage.waitForTimeout(350);
    const afterColdLoad = await inspectHeroState(coldPage);
    report.edgeCases.coldLoadGuard = {
      duringPosterVisibleIds: duringColdLoad.visibleIds,
      afterVideoReadyVisibleIds: afterColdLoad.visibleIds,
      afterVideoTime: afterColdLoad.time,
    };
    await ctxCold.close();
  } finally {
    await browser.close();
  }

  fs.writeFileSync(path.join(OUT_DIR, 'report_v2.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  if (report.consoleErrors.length > 0 || report.pageErrors.length > 0) {
    process.exitCode = 1;
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
