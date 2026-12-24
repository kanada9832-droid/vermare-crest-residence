# VERMARE Private Real Estate — The Crest Residence

Флагманский архитектурный веб-сайт с непрерывным 3D-пролётом камеры из Blender 5.3.1, синхронизацией скролла через GSAP ScrollTrigger, редакционной галереей, интерактивным 3D-макетом на Three.js (GLB) и скачиваемым PDF-досье.

**Live Demo (GitHub Pages):** https://kanada9832-droid.github.io/vermare-crest-residence/

![Hero — Waterfront Approach](docs/verification/vp-desktop-1440x900-hero.png)

| Пролёт сквозь бронзовую корону (60%) | Интерактивный 3D-макет на Three.js |
|---|---|
| ![Flight through crown](docs/verification/scroll-fwd-060pct.png) | ![3D Study](docs/verification/vp-desktop-1440x900-study.png) |

---

## Структура проекта

```text
vermare-crest-project/
├── assets/                   # Исходные 12 фотографий Nano Banana 3 (не попадают в dist/)
├── brand/                    # Исходные SVG-логотипы VERMARE
├── docs/
│   ├── art-direction.md      # Арт-дирекшн, 6 узнаваемых признаков, раскадровка 0–100%
│   ├── contact-sheet.jpg     # Контактный лист отобранных фото
│   ├── dossier-preview/      # PNG-превью страниц PDF-досье
│   └── verification/         # Скриншоты Playwright, видео прохождения и audit-report.json
├── blender/
│   ├── build_scene.py        # Процедурный генератор полной 3D-сцены и отдельной модели макета
│   ├── render_flight.py      # Headless-рендерер (checkpoints / compare / draft / final / fallbacks)
│   ├── export_study_glb.py   # Экспорт облегчённого GLB из crest_tower_study.blend
│   ├── crest_residence_scene.blend  # Полная редактируемая сцена пролёта (240 кадров @ 24fps)
│   ├── crest_tower_study.blend      # Отдельная упрощённая модель для 3D-макета на сайте
│   └── renders/              # Рабочие рендеры и черновой пролёт draft_desktop.mp4 (вне dist/)
├── scripts/
│   ├── render_and_encode.ps1 # Возобновляемый финальный рендер + кодирование MP4 и постеров
│   ├── build_dossier_pdf.mjs # Генерация 2-страничного PDF-досье с проверкой кириллицы
│   └── verify_site.mjs       # Полная автопроверка сайта через Playwright
├── public/
│   ├── brand/                # Веб-SVG логотипы
│   ├── dossier/              # The-Crest-Residence-Dossier.pdf
│   ├── media/                # flight-desktop.mp4, flight-mobile.mp4, постеры, WebP-фото, WebGL-фолбэки
│   └── models/               # crest-tower.glb (оптимизирован через gltf-transform)
└── src/
    ├── data/project.ts       # Единый файл данных: тексты EN/RU, пути к медиа, 3 главы и 3D-ракурсы
    ├── layouts/BaseLayout.astro
    ├── components/           # Header, HeroCinema, AboutResidence, GallerySection, TowerAnatomy, DossierSection, ViewingFooter
    ├── scripts/              # i18n, heroCinema (GSAP), galleryLightbox, towerViewer (lazy Three.js), main
    └── styles/               # tokens.css, global.css
```

---

## Команды запуска сайта

> В Windows PowerShell 5.1 при политике ограниченного запуска скриптов используйте `npm.cmd` и `npx.cmd`.

```powershell
# Установка зависимостей
npm.cmd install

# Локальный dev-сервер (http://127.0.0.1:4321)
npm.cmd run dev

# Проверка типов Astro + продакшен-сборка в dist/ (не запускает повторный рендер Blender!)
npm.cmd run build

# Локальный предпросмотр собранного сайта dist/ (http://127.0.0.1:4321)
npm.cmd run preview
```

---

## Команды Blender: пересборка сцены, повторный рендер и экспорт GLB

```powershell
$Blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

# 1. Пересобрать редактируемые .blend-файлы из Python-скрипта
& $Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python .\blender\build_scene.py

# 2. Быстрый контрольный рендер 10 ключевых кадров (0..100%)
& $Blender --background --factory-startup --disable-autoexec .\blender\crest_residence_scene.blend --python-exit-code 1 --python .\blender\render_flight.py -- --mode checkpoints --camera desktop --engine BLENDER_EEVEE --samples 32

# 3. Полный возобновляемый финальный рендер (1920x1080 desktop + 720x1280 mobile) + H.264 MP4 + постеры
powershell -ExecutionPolicy Bypass -File .\scripts\render_and_encode.ps1 -DesktopSamples 28 -MobileSamples 20

# 4. Переэкспортировать и оптимизировать GLB для секции 3D-макета + 3 студийных WebGL-фолбэка
& $Blender --background --factory-startup --disable-autoexec .\blender\crest_tower_study.blend --python-exit-code 1 --python .\blender\export_study_glb.py
npx.cmd --yes @gltf-transform/cli optimize .\public\models\crest-tower.glb .\public\models\crest-tower.opt.glb --compress quantize --join false --simplify false
Move-Item -Force .\public\models\crest-tower.opt.glb .\public\models\crest-tower.glb
& $Blender --background --factory-startup --disable-autoexec .\blender\crest_tower_study.blend --python-exit-code 1 --python .\blender\render_flight.py -- --mode study-fallbacks --engine BLENDER_EEVEE --samples 48

# 5. Пересобрать 2-страничное PDF-досье и обновить размер файла в src/data/project.ts
node .\scripts\build_dossier_pdf.mjs
```

---

## Редактирование контента

Все заголовки, описания (EN + RU), границы трёх глав первого экрана (`start`, `end`, `seekProgress`), фотографии галереи, параметры 3D-камер (`cameraPos`, `targetPos`) и путь к PDF-досье вынесены в один файл: **`src/data/project.ts`**.

---

## Что осталось подключить перед публикацией

- **Форма «Записаться на просмотр» (`ViewingFooter.astro` / `src/scripts/main.ts`):** в локальной сборке намеренно не имитирует серверную отправку — она валидирует поля и копирует готовую заявку в буфер обмена. Для продакшена подключите ваш CRM webhook / API endpoint в `initViewingForm()`.
- **Домен и SEO:** при выкладке задайте `site: 'https://your-domain.com'` в `astro.config.mjs` и добавьте `robots.txt` / `sitemap.xml` под финальный домен.
