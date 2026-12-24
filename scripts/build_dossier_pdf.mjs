/**
 * Generates the real 2-page bilingual architectural PDF dossier
 * (`public/dossier/The-Crest-Residence-Dossier.pdf`) using headless Edge/Chrome via Playwright,
 * verifies Cyrillic + Latin readability, and updates the exact byte size in `src/data/project.ts`.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_DIR = path.resolve(__dirname, '..');
const OUT_PDF = path.join(PROJECT_DIR, 'public', 'dossier', 'The-Crest-Residence-Dossier.pdf');
const OUT_PREVIEW_DIR = path.join(PROJECT_DIR, 'docs', 'dossier-preview');

function toDataUri(relPath, mime) {
  const abs = path.join(PROJECT_DIR, relPath);
  const buf = fs.readFileSync(abs);
  return `data:${mime};base64,${buf.toString('base64')}`;
}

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

async function main() {
  fs.mkdirSync(path.dirname(OUT_PDF), { recursive: true });
  fs.mkdirSync(OUT_PREVIEW_DIR, { recursive: true });

  const logoLight = toDataUri('brand/vermare-logo-light.svg', 'image/svg+xml');
  const logoDark = toDataUri('brand/vermare-logo-dark.svg', 'image/svg+xml');
  const coverImg = toDataUri('assets/hero/01-waterfront-establishing.jpg', 'image/jpeg');
  const facadeImg = toDataUri('assets/architecture/06-facade-canal-view.jpg', 'image/jpeg');
  const salonImg = toDataUri('assets/hero/04-penthouse-salon-wide.jpg', 'image/jpeg');
  const bathImg = toDataUri('assets/interiors/11-sky-spa-bathroom.jpg', 'image/jpeg');

  const html = `<!doctype html>
<html lang="ru">
<head>
  <meta charset="UTF-8" />
  <style>
    @page { size: A4 portrait; margin: 0; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: 'Segoe UI', 'Manrope', Arial, sans-serif;
      color: #181a18;
      background: #f6f1e7;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .page {
      width: 210mm;
      height: 297mm;
      position: relative;
      overflow: hidden;
      page-break-after: always;
    }
    .page:last-child { page-break-after: auto; }

    /* PAGE 1: OBSIDIAN COVER */
    .cover {
      background: #101916;
      color: #fff9ed;
      display: flex;
      flex-direction: column;
      padding: 18mm 18mm 16mm;
    }
    .cover-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid rgba(255, 249, 237, 0.18);
      padding-bottom: 6mm;
      margin-bottom: 10mm;
    }
    .cover-top img { height: 11mm; }
    .mono {
      font-family: 'Consolas', monospace;
      font-size: 8.5pt;
      letter-spacing: 0.16em;
      text-transform: uppercase;
      color: #e2c89f;
    }
    .cover-hero {
      width: 100%;
      height: 128mm;
      object-fit: cover;
      border: 1px solid rgba(255, 249, 237, 0.14);
      margin-bottom: 12mm;
    }
    .serif {
      font-family: Georgia, 'Times New Roman', serif;
      font-weight: 400;
      letter-spacing: -0.015em;
    }
    .cover-title {
      font-size: 38pt;
      line-height: 0.98;
      margin: 3mm 0 4mm;
    }
    .cover-title em { color: #e2c89f; font-style: italic; }
    .cover-sub {
      font-size: 10.5pt;
      line-height: 1.55;
      color: rgba(255, 249, 237, 0.82);
      max-width: 145mm;
      margin: 0 0 8mm;
    }
    .cover-ru {
      border-left: 2px solid #c4a373;
      padding-left: 4.5mm;
      font-size: 9.5pt;
      line-height: 1.55;
      color: rgba(255, 249, 237, 0.76);
      max-width: 150mm;
    }
    .cover-foot {
      margin-top: auto;
      padding-top: 5mm;
      border-top: 1px solid rgba(255, 249, 237, 0.16);
      display: flex;
      justify-content: space-between;
      font-size: 8pt;
      color: rgba(255, 249, 237, 0.62);
    }

    /* PAGE 2: EDITORIAL SPREAD */
    .spread {
      background: #f6f1e7;
      padding: 16mm 18mm 14mm;
      display: flex;
      flex-direction: column;
    }
    .spread-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid rgba(24, 26, 24, 0.14);
      padding-bottom: 5mm;
      margin-bottom: 8mm;
    }
    .spread-top img { height: 9.5mm; }
    .spread-top .mono { color: #6e5534; }
    .spread-h2 {
      font-size: 24pt;
      line-height: 1.05;
      margin: 0 0 4mm;
    }
    .spread-h2 em { color: #767066; font-style: italic; }
    .two-col {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 7mm;
      margin-bottom: 8mm;
    }
    .body-p {
      font-size: 9pt;
      line-height: 1.6;
      color: #4b4741;
      margin: 0;
    }
    .photo-grid {
      display: grid;
      grid-template-columns: 1.2fr 0.8fr;
      gap: 5mm;
      margin-bottom: 8mm;
    }
    .photo-grid img {
      width: 100%;
      height: 53mm;
      object-fit: cover;
    }
    .photo-wide {
      width: 100%;
      height: 50mm;
      object-fit: cover;
      margin-bottom: 6mm;
    }
    .specs {
      width: 100%;
      border-collapse: collapse;
      border-top: 1px solid rgba(24, 26, 24, 0.16);
      font-size: 8.5pt;
    }
    .specs tr { border-bottom: 1px solid rgba(24, 26, 24, 0.12); }
    .specs th {
      text-align: left;
      font-family: 'Consolas', monospace;
      font-weight: 400;
      font-size: 7.5pt;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: #6e5534;
      padding: 2.6mm 3mm 2.6mm 0;
      width: 44mm;
    }
    .specs td {
      padding: 2.6mm 0;
      color: #181a18;
    }
    .spread-foot {
      margin-top: auto;
      padding-top: 4mm;
      border-top: 1px solid rgba(24, 26, 24, 0.14);
      display: flex;
      justify-content: space-between;
      font-size: 7.5pt;
      color: #767066;
    }
  </style>
</head>
<body>
  <section class="page cover">
    <div class="cover-top">
      <img src="${logoLight}" alt="VERMARE" />
      <span class="mono">RESIDENCE DOSSIER · 2026</span>
    </div>
    <img class="cover-hero" src="${coverImg}" alt="The Crest Residence" />
    <span class="mono">DUBAI CREEK WATERFRONT · UAE</span>
    <h1 class="serif cover-title">The Crest<br/><em>Residence.</em></h1>
    <p class="cover-sub">
      Forty-eight private waterfront residences and a duplex penthouse sheltered beneath an open crown of brushed champagne bronze.
    </p>
    <p class="cover-ru">
      <strong>Досье резиденции (RU):</strong> 38-этажная камерная жилая башня на набережной Dubai Creek Waterfront.
      Трёхъярусный ступенчатый подиум из матового травертина, вертикальные ламели из сатинированной шампанской бронзы
      и открытая асимметричная корона вокруг павильона пентхауса.
    </p>
    <div class="cover-foot">
      <span>VERMARE PRIVATE REAL ESTATE</span>
      <span>PRIVATE APPOINTMENTS ONLY · Q4 2028</span>
    </div>
  </section>

  <section class="page spread">
    <div class="spread-top">
      <img src="${logoDark}" alt="VERMARE" />
      <span class="mono">ARCHITECTURE &amp; INTERIORS · 02 / 02</span>
    </div>

    <h2 class="serif spread-h2">From the open crown <em>to quiet rooms above the water.</em></h2>

    <div class="two-col">
      <p class="body-p">
        Rising from a three-tiered travertine podium at the canal edge, slender vertical fins in brushed champagne bronze
        trace a single asymmetric arc against the sky. Inside, honed cream travertine, warm American walnut, and Belgian linen
        bring calm domestic stillness to high-altitude light.
      </p>
      <p class="body-p">
        От набережной сквозь ритм бронзовых ламелей в залитую вечерним светом гостиную: панорамное осветлённое стекло
        раскрывает каждую резиденцию на тихую гладь канала и закатный горизонт, сохраняя приватность и тактильную тишину натуральных материалов.
      </p>
    </div>

    <img class="photo-wide" src="${salonImg}" alt="Penthouse Living Salon" />

    <div class="photo-grid">
      <img src="${facadeImg}" alt="East Bronze Facade View" />
      <img src="${bathImg}" alt="Travertine Sky Bath" />
    </div>

    <table class="specs">
      <tr><th>Location / Локация</th><td>Dubai Creek Waterfront, United Arab Emirates · Набережная Dubai Creek</td></tr>
      <tr><th>Elevation / Высота</th><td>38 levels · 168 metres (38 этажей · 168 метров)</td></tr>
      <tr><th>Collection / Коллекция</th><td>48 private residences &amp; Open Crown Penthouse (48 резиденций и пентхаус)</td></tr>
      <tr><th>Facade / Фасад</th><td>Brushed champagne bronze fins, low-iron glass, stepped travertine podium</td></tr>
      <tr><th>Interiors / Интерьеры</th><td>Honed cream travertine, limewash plaster, American walnut, Belgian linen</td></tr>
      <tr><th>Handover / Сдача</th><td>Q4 2028 · Private appointments only (Закрытые показы по записи)</td></tr>
    </table>

    <div class="spread-foot">
      <span>© 2026 VERMARE Private Real Estate — The Crest Residence</span>
      <span>Document prepared from approved architectural visuals</span>
    </div>
  </section>
</body>
</html>`;

  const executablePath = findBrowser();
  const browser = await chromium.launch({
    headless: true,
    executablePath,
    channel: executablePath ? undefined : 'msedge',
  });

  try {
    const page = await browser.newPage({ viewport: { width: 794, height: 1123 } });
    await page.setContent(html, { waitUntil: 'load' });
    await page.pdf({
      path: OUT_PDF,
      format: 'A4',
      printBackground: true,
      preferCSSPageSize: true,
    });
    // Also render PNG previews of Page 1 & Page 2 so we visually verify Cyrillic & layout!
    const pages = await page.locator('.page').all();
    for (let i = 0; i < pages.length; i++) {
      await pages[i].screenshot({ path: path.join(OUT_PREVIEW_DIR, `page-${i + 1}.png`) });
    }
  } finally {
    await browser.close();
  }

  const stat = fs.statSync(OUT_PDF);
  const sizeLabel = stat.size >= 1024 * 1024
    ? `${(stat.size / (1024 * 1024)).toFixed(2)} MB`
    : `${Math.round(stat.size / 1024)} KB`;

  // Sync exact real file size into src/data/project.ts (Spec §7.4!)
  const dataPath = path.join(PROJECT_DIR, 'src', 'data', 'project.ts');
  const raw = fs.readFileSync(dataPath, 'utf8');
  const updated = raw.replace(/fileSizeLabel:\s*'[^']*'/, `fileSizeLabel: '${sizeLabel}'`);
  fs.writeFileSync(dataPath, updated, 'utf8');

  console.log(`[OK] Generated PDF Dossier: ${OUT_PDF} (${sizeLabel}, ${stat.size} bytes)`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
