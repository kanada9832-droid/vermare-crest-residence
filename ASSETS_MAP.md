# Карта визуальных ассетов (Assets Map)

Все **12 фотографий** сгенерированы через **Nano Banana 3** с единой архитектурой (мастер-референс экстерьера башни + мастер-референс интерьера пентхауса), поэтому на всех кадрах изображено **одно и то же здание**, одни и те же материалы (шампанская бронза, шлифованный кремовый травертин, американский орех, небелёный лён) и единый закатный свет Dubai Creek Harbour.

---

## 1. Логотипы бренда (`brand/`)

| Файл | Назначение |
|---|---|
| `brand/vermare-emblem.svg` | Круглая архитектурная эмблема (мотив бронзовых рёбер и асимметричной короны) — для фавиконки, футера, водяного знака в брошюре |
| `brand/vermare-logo-light.svg` | Светлый логотип `VERMARE / PRIVATE REAL ESTATE` — для шапки поверх Hero и тёмной 3D-секции |
| `brand/vermare-logo-dark.svg` | Тёмный логотип `VERMARE / PRIVATE REAL ESTATE` — для светлого скролл-хедера, футера и обложки досье |

---

## 2. Серия для 3-актного Scroll-Cinema Hero (`assets/hero/`)

Все 5 кадров в кинематографическом формате **16:9 (`1344×756`)** с «воздухом» слева для читаемого размещения крупного serif-заголовка.

| # | Файл | Размер | Сцена / Акт | Рекомендации по верстке и анимации |
|---|---|---|---|---|
| 01 | `assets/hero/01-waterfront-establishing.jpg` | `1344×756` (16:9) | **Act 01 Start** (`A higher perspective.`) | Башня справа, слева чистое закатное небо и канал — идеальная зона под заголовок. `object-position: 60% center`. |
| 02 | `assets/hero/02-tower-mid-ascent.jpg` | `1344×756` (16:9) | **Act 01 → 02** (Взлёт вдоль фасада) | Камера поднялась ближе и выше по тому же зданию. Делайте плавный crossfade + лёгкий `scale(1 → 1.06)` по прогрессу скролла. |
| 03 | `assets/hero/03-crown-closeup.jpg` | `1344×756` (16:9) | **Act 02** (`An open crown.`) | Крупный план открытой бронзовой короны и стеклянного павильона пентхауса. Отличный контраст неба слева для белого заголовка. |
| 04 | `assets/hero/04-penthouse-salon-wide.jpg` | `1344×756` (16:9) | **Act 03 Entry** (`The city falls quiet.`) | Вход внутрь пентхауса: справа видны те же бронзовые рёбра на террасе, по травертину ложится мягкий закатный свет. Добавьте деликатный левый scrim `linear-gradient(90deg, rgba(17,17,16,0.42), transparent 55%)`. |
| 05 | `assets/hero/05-penthouse-salon-close.jpg` | `1344×756` (16:9) | **Act 03 Final** (Финальный кадр Hero) | Более близкий спокойный ракурс на тот же диван с терракотовыми подушками и столики из травертина — плавный финал перед переходом на светлую секцию. |

---

## 3. Архитектура и редакционные кадры (`assets/architecture/`)

| # | Файл | Размер | Секция на сайте | Рекомендации по использованию |
|---|---|---|---|---|
| 06 | `assets/architecture/06-facade-canal-view.jpg` | `1152×864` (4:3) | **Section 2 — Editorial Overview** (правая колонка) | Вид изнутри башни сквозь изогнутые бронзовые ламели на тот же канал и горизонт. Идеально смотрится в рамке на тёплом бумажном фоне `#F5F2EB`. |
| 07 | `assets/architecture/07-waterfront-podium.jpg` | `1152×864` (4:3) | **Section 3 — Gallery Card 1** (`LOCATION / The waterfront`) + Lightbox | Нижний парадный ракурс с набережной на 3-уровневый ступенчатый травертиновый подиум и башню. Для белой подписи внизу добавьте нижний градиент `rgba(17,17,16,0.58) → transparent 45%`. |
| 08 | `assets/architecture/08-crown-vertical-card.jpg` | `864×1152` (3:4) | **Section 3 — Gallery Card 2** (`ARCHITECTURE / The crown`) + Lightbox | Вертикальный портрет открытой короны — нижняя тёмная часть фасада уже служит естественной подложкой под белый текст карточки! |

---

## 4. Интерьеры и полноэкранная галерея (`assets/interiors/`)

| # | Файл | Размер | Секция на сайте | Рекомендации по использованию |
|---|---|---|---|---|
| 09 | `assets/interiors/09-penthouse-vertical-card.jpg` | `864×1152` (3:4) | **Section 3 — Gallery Card 3** (`INTERIORS / The penthouse`) + Lightbox | Вертикальный журнальный кадр гостиной пентхауса (тот же рельеф, оливковая ветвь на постаменте, травертин). |
| 10 | `assets/interiors/10-master-bedroom-suite.jpg` | `1344×756` (16:9) | **Gallery Lightbox / Penthouse Tour / Dossier spread** | Мастер-спальня с угловой панорамой канала, панелями из американского ореха и наружными бронзовыми ламелями. |
| 11 | `assets/interiors/11-sky-spa-bathroom.jpg` | `1152×864` (4:3) | **Gallery Lightbox / Penthouse Tour / Dossier spread** | Ванная-спа с монолитной чашей из травертина у панорамных окон и двойной тумбой из ореха. |
| 12 | `assets/interiors/12-sculptural-kitchen-dining.jpg` | `1344×756` (16:9) | **Gallery Lightbox / Penthouse Tour / Dossier spread** | Кухонный остров из цельного травертина, скрытые ореховые шкафы и столовая группа у закатной террасы. |

---

## 5. Бонусные промпты для Nano Banana 3 (после сброса квоты)

Во время сборки этого пакета Nano Banana 3 исчерпал текущую 5-часовую квоту генерации после 12 основных кадров. Самого набора уже **полностью достаточно** для запуска всего сайта (а секцию `Anatomy of the tower` по ТЗ лучше вообще делать настоящим интерактивным Three.js 3D-макетом, как в референсе!).

Если позже захочешь догенерировать 4 дополнительных кадра в ту же папку, просто передай в Nano Banana 3 наш мастер-референс (`01-waterfront-establishing.jpg` и/или `04-penthouse-salon-wide.jpg`) с этими готовыми промптами:

### Бонус А — Переходный кадр «С террасы короны внутрь пентхауса» (Act 2 → Act 3)
> *Референсы:* `01-waterfront-establishing.jpg` + `04-penthouse-salon-wide.jpg` · *Формат:* `16:9`  
> `Ultra-photorealistic 16:9 architectural transition photograph at late golden hour: camera stands on the honed pale-travertine sky terrace inside the curved vertical brushed champagne-bronze exterior fins of the reference tower's open crown, looking straight through wide-open floor-to-ceiling champagne-bronze sliding glass doors directly into the sunlit penthouse living salon from the interior reference (travertine floor, sand limewash walls, walnut credenza, cream linen sofa). Warm golden rim light, calm negative space on left, no text, no logos, no people.`

### Бонус B — Инфинити-бассейн на крыше внутри короны (Level 36 Sky Pool)
> *Референс:* `03-crown-closeup.jpg` · *Формат:* `16:9`  
> `Ultra-photorealistic 16:9 golden-hour architectural photograph of a serene rooftop infinity pool nestled inside the curved brushed champagne-bronze open crown of the reference skyscraper. Mirror-still pool water reflecting pastel blue and warm apricot sunset sky, honed cream travertine pool deck, minimalist walnut-and-linen sun loungers, vertical bronze fins arching overhead framing the vast Dubai Creek skyline far below. Quiet Aman-style luxury, no text, no people.`

### Бонус C — Студийный тёмный 3D-макет башни (запасной рендер для 3D-секции, пока нет Three.js)
> *Референс:* `01-waterfront-establishing.jpg` · *Формат:* `3:4`  
> `Isolated 3:4 studio architectural scale-model render of the exact skyscraper from the reference image (3-level stepped curved travertine podium, elliptical glass shaft with vertical brushed champagne-bronze fins, warm glowing residential interior floors, asymmetric sweeping open bronze crown with cylindrical glass penthouse) floating cleanly on a seamless deep matte obsidian-charcoal studio background (#111110). Crisp champagne-gold architectural rim lighting, zero surrounding city or water, generous dark negative space around all edges, no text or labels.`

### Бонус D — Редакционный мокап печатного досье на бумажном фоне
> *Референсы:* `01-waterfront-establishing.jpg` + `04-penthouse-salon-wide.jpg` · *Формат:* `4:3`  
> `Overhead studio editorial flat-lay photograph on warm off-white alabaster paper (#F5F2EB) showing a luxury matte architectural hardcover brochure cover featuring the sunset tower photograph slightly angled beside an open minimalist interior spread page, soft natural late-afternoon sunlight shadows across the paper, ultra-clean luxury real estate print photography, no distracting clutter.`
