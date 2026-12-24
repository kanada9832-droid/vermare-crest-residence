import tour from './crest-01.json';
export type Lang = 'en' | 'ru';

const BASE = (import.meta.env.BASE_URL || '/').replace(/\/$/, '');
export const withBase = (path: string): string =>
  `${BASE}${path.startsWith('/') ? path : `/${path}`}`;

export interface ChapterItem {
  id: string;
  indexLabel: string;
  start: number;
  end: number;
  seekProgress: number;
  timecode: string;
  label: Record<Lang, string>;
  eyebrow: Record<Lang, string>;
  titleLine1: Record<Lang, string>;
  titleItalic: Record<Lang, string>;
  description: Record<Lang, string>;
  fallbackImage: string;
  fallbackAlt: Record<Lang, string>;
}

export interface GalleryItem {
  id: string;
  featured: boolean;
  category: 'waterfront' | 'architecture' | 'interiors';
  eyebrow: Record<Lang, string>;
  title: Record<Lang, string>;
  caption: Record<Lang, string>;
  src: string;
  width: number;
  height: number;
  alt: Record<Lang, string>;
}

export interface StudyViewPreset {
  id: 'tower' | 'crown' | 'podium';
  label: Record<Lang, string>;
  levels: Record<Lang, string>;
  note: Record<Lang, string>;
  cameraPos: [number, number, number];
  targetPos: [number, number, number];
  fallbackSrc: string;
}

export const PROJECT_MEDIA = {
  logoLight: withBase('/brand/vermare-logo-light.svg'),
  logoDark: withBase('/brand/vermare-logo-dark.svg'),
  emblem: withBase('/brand/vermare-emblem.svg'),
  hero: {
    desktopVideo: withBase(`/media/${tour.id}/route.mp4`),
    mobileVideo: withBase(`/media/${tour.id}/portrait.mp4`),
    desktopPoster: withBase(`/media/${tour.id}/${tour.chapters[0].id}.jpg`),
    mobilePoster: withBase(`/media/${tour.id}/${tour.chapters[0].id}.jpg`),
    durationSeconds: tour.frames / tour.fps,
    totalFrames: tour.frames,
    fps: tour.fps,
    desktopScrollMultiplier: 6.2,
    mobileScrollMultiplier: 5.0,
  },
  aboutImage: {
    src: withBase('/media/photos/facade-canal-view.webp'),
    width: 1152,
    height: 864,
    alt: {
      en: 'View outward through the curved vertical brushed champagne-bronze facade fins toward Dubai Creek canal at sunset',
      ru: 'Вид из резиденции сквозь изогнутые вертикальные ламели из шампанской бронзы на канал Dubai Creek на закате',
    },
    caption: {
      en: 'EAST FACADE — VIEW THROUGH THE BRONZE LOUVRES AT GOLDEN HOUR',
      ru: 'ВОСТОЧНЫЙ ФАСАД — ВИД СКВОЗЬ БРОНЗОВЫЕ ЛАМЕЛИ НА ЗАКАТЕ',
    },
  },
  modelGlb: withBase('/models/crest-tower.glb'),
  dossier: {
    pdfUrl: withBase('/dossier/The-Crest-Residence-Dossier.pdf'),
    fileSizeLabel: '2.62 MB',
    coverImage: withBase('/media/photos/waterfront-establishing.webp'),
    spreadPrimary: withBase('/media/photos/penthouse-salon-wide.webp'),
    spreadSecondary: withBase('/media/photos/sky-spa-bathroom.webp'),
  },
};

// All stops and stills reference the same continuous camera take.
const asProgress = (frame: number) => (frame - 1) / (tour.frames - 1);
export const HERO_FOCUS = tour.focus.map(([frame, x]) => ({ p: asProgress(frame), x }));
export const HERO_CHAPTERS: ChapterItem[] = tour.chapters.map((chapter, i) => ({
  ...chapter,
  indexLabel: String(i + 1).padStart(2, '0'),
  start: asProgress(chapter.start),
  end: asProgress(tour.chapters[i + 1]?.start ?? tour.frames),
  seekProgress: asProgress(chapter.frame),
  timecode: new Date(1000 * (chapter.frame - 1) / tour.fps).toISOString().slice(14, 19),
  fallbackImage: withBase(`/media/${tour.id}/${chapter.id}.jpg`),
  fallbackAlt: chapter.description,
}));

export const RESIDENCE_SPECS: Array<{
  label: Record<Lang, string>;
  value: Record<Lang, string>;
}> = [
  {
    label: { en: 'Location', ru: 'Локация' },
    value: { en: 'Dubai Creek Waterfront, UAE', ru: 'Набережная Dubai Creek, ОАЭ' },
  },
  {
    label: { en: 'Elevation', ru: 'Высота' },
    value: { en: '38 levels · 168 metres', ru: '38 этажей · 168 метров' },
  },
  {
    label: { en: 'Collection', ru: 'Коллекция' },
    value: {
      en: '48 private residences & crown penthouse',
      ru: '48 частных резиденций и пентхаус в короне',
    },
  },
  {
    label: { en: 'Facade', ru: 'Фасад' },
    value: {
      en: 'Brushed champagne bronze & low-iron glass',
      ru: 'Шампанская бронза и осветлённое стекло',
    },
  },
  {
    label: { en: 'Interiors', ru: 'Интерьеры' },
    value: {
      en: 'Honed cream travertine, American walnut, linen',
      ru: 'Матовый травертин, американский орех, лён',
    },
  },
  {
    label: { en: 'Handover', ru: 'Сдача' },
    value: { en: 'Q4 2028 · Private appointments', ru: 'IV квартал 2028 · Закрытые показы' },
  },
];

export const GALLERY_ITEMS: GalleryItem[] = [
  {
    id: 'waterfront',
    featured: true,
    category: 'waterfront',
    eyebrow: { en: 'Location', ru: 'Локация' },
    title: { en: 'The waterfront', ru: 'Набережная' },
    caption: {
      en: 'A three-level honed travertine podium steps quietly toward the calm canal promenade and palm-lined water edge.',
      ru: 'Трёхъярусный подиум из матового травертина мягко спускается к тихой прогулочной набережной канала.',
    },
    src: withBase('/media/photos/waterfront-podium.webp'),
    width: 1152,
    height: 864,
    alt: {
      en: 'Stepped three-tier travertine waterfront podium with palm terraces beneath the elliptical bronze-finned tower',
      ru: 'Трёхъярусный травертиновый подиум с пальмами и набережной у подножия эллиптической башни',
    },
  },
  {
    id: 'crown',
    featured: true,
    category: 'architecture',
    eyebrow: { en: 'Architecture', ru: 'Архитектура' },
    title: { en: 'The crown', ru: 'Корона' },
    caption: {
      en: 'Above level thirty-five, vertical brushed bronze ribs sweep upward into an asymmetric open crest around the sky pavilion.',
      ru: 'Выше 35-го этажа вертикальные бронзовые рёбра взмывают в открытую асимметричную дугу вокруг павильона.',
    },
    src: withBase('/media/photos/crown-vertical-card.webp'),
    width: 864,
    height: 1152,
    alt: {
      en: 'Vertical portrait of the open asymmetric brushed champagne-bronze crown against golden twilight sky',
      ru: 'Вертикальный портрет открытой асимметричной бронзовой короны на фоне закатного неба',
    },
  },
  ...HERO_CHAPTERS.slice(2).map((ch): GalleryItem => ({
    id: ch.id,
    featured: ch.id === 'salon',
    category: 'interiors',
    eyebrow: ch.eyebrow,
    title: ch.label,
    caption: ch.description,
    src: withBase(`/media/${tour.id}/gallery/${ch.id}.jpg`),
    width: 1920,
    height: 1080,
    alt: ch.description,
  })),
  {
    id: 'panorama',
    featured: false,
    category: 'waterfront',
    eyebrow: { en: 'Waterfront', ru: 'Панорама' },
    title: { en: 'Canal approach', ru: 'Силуэт на воде' },
    caption: {
      en: 'Seen across Dubai Creek at golden hour, the elliptical bronze tower balances slender height with calm horizontal water.',
      ru: 'Взгляд через канал Dubai Creek в золотой час: эллиптический силуэт башни отражается в спокойной воде.',
    },
    src: withBase('/media/photos/waterfront-establishing.webp'),
    width: 1344,
    height: 756,
    alt: {
      en: 'Full establishing golden-hour photograph of The Crest Residence along Dubai Creek canal',
      ru: 'Общий план The Crest Residence на берегу канала Dubai Creek на закате',
    },
  },
  {
    id: 'ascent',
    featured: false,
    category: 'architecture',
    eyebrow: { en: 'Facade', ru: 'Фасад' },
    title: { en: 'Bronze vertical rhythm', ru: 'Ритм бронзовых рёбер' },
    caption: {
      en: 'Recessed glass loggias sit behind crisp champagne-bronze fins that shade interiors from midday glare.',
      ru: 'Утопленные лоджии скрыты за вертикальными ламелями из шампанской бронзы, защищающими от полуденного солнца.',
    },
    src: withBase('/media/photos/tower-mid-ascent.webp'),
    width: 1344,
    height: 756,
    alt: {
      en: 'Elevated aerial view along the curved glass facade and brushed bronze fins of The Crest Residence',
      ru: 'Вид с воздуха вдоль изогнутого стеклянного фасада и бронзовых рёбер The Crest Residence',
    },
  },
];

// Normalized Three.js coordinates (GLB root scaled 0.02x: height ~3.0 units, Y=0 at base)
export const STUDY_PRESETS: StudyViewPreset[] = [
  {
    id: 'tower',
    label: { en: 'Full tower', ru: 'Вся башня' },
    levels: { en: 'LEVELS 01–38', ru: 'ЭТАЖИ 01–38' },
    note: {
      en: 'Complete 168-metre elliptical silhouette anchored by the stepped waterfront podium and crowned with an asymmetric bronze arc.',
      ru: 'Полный 168-метровый эллиптический силуэт на ступенчатом подиуме у воды с асимметричной бронзовой короной.',
    },
    cameraPos: [2.55, 2.35, 5.15],
    targetPos: [0.0, 1.38, 0.0],
    fallbackSrc: withBase('/media/study-fallbacks/study-tower.jpg'),
  },
  {
    id: 'crown',
    label: { en: 'Crown', ru: 'Корона' },
    levels: { en: 'LEVELS 35–38', ru: 'ЭТАЖИ 35–38' },
    note: {
      en: 'Recessed cylindrical penthouse pavilion sheltered by freestanding brushed champagne-bronze ribs rising into open sky.',
      ru: 'Утопленный цилиндрический павильон пентхауса, защищённый свободно стоящими рёбрами из шампанской бронзы.',
    },
    cameraPos: [1.05, 3.02, 1.82],
    targetPos: [0.0, 2.68, 0.0],
    fallbackSrc: withBase('/media/study-fallbacks/study-crown.jpg'),
  },
  {
    id: 'podium',
    label: { en: 'Podium', ru: 'Подиум' },
    levels: { en: 'LEVELS 01–03', ru: 'ЭТАЖИ 01–03' },
    note: {
      en: 'Three terraced honed travertine levels housing the residents arrival lobby, reflection pools, and canal promenade.',
      ru: 'Три ступенчатых яруса из матового травертина с приватным лобби, зеркальными бассейнами и набережной.',
    },
    cameraPos: [1.55, 0.62, 2.22],
    targetPos: [0.0, 0.24, 0.0],
    fallbackSrc: withBase('/media/study-fallbacks/study-podium.jpg'),
  },
];

const tourDuration = new Date(PROJECT_MEDIA.hero.durationSeconds * 1000).toISOString().slice(14,19);

export const UI_COPY = {
  meta: {
    title: 'The Crest Residence — VERMARE Private Real Estate',
    description:
      'Forty-eight private waterfront residences rising in brushed champagne bronze on Dubai Creek. Interactive 3D flight, gallery, architectural model, and residence dossier.',
  },
  nav: {
    skipContent: { en: 'Skip to content', ru: 'Перейти к содержанию' },
    skipFlight: { en: 'Skip tour', ru: 'Пропустить' },
    residence: { en: 'The residence', ru: 'Резиденция' },
    gallery: { en: 'Gallery', ru: 'Галерея' },
    study: { en: '3D study', ru: '3D-модель' },
    dossier: { en: 'Residence dossier', ru: 'Досье проекта' },
    menuOpen: { en: 'Open navigation menu', ru: 'Открыть меню' },
    menuClose: { en: 'Close navigation menu', ru: 'Закрыть меню' },
  },
  hero: {
    scrollPrompt: { en: 'Scroll', ru: 'Листайте' },
    filmEyebrow: { en: tourDuration, ru: tourDuration },
    filmCta: { en: 'Play tour', ru: 'Смотреть тур' },
    filmDialogTitle: { en: 'The Crest Residence — Penthouse 01', ru: 'The Crest Residence — Пентхаус 01' },
    play: { en: 'Play', ru: 'Воспроизвести' },
    pause: { en: 'Pause', ru: 'Пауза' },
    close: { en: 'Close', ru: 'Закрыть' },
    reducedNotice: {
      en: 'Penthouse 01 · A room-by-room tour',
      ru: 'Пентхаус 01 · Прогулка по квартире',
    },
  },
  about: {
    titleLine1: { en: 'The Crest', ru: 'The Crest' },
    titleLine2: { en: 'Residence.', ru: 'Residence.' },
    paragraph: {
      en: 'Rising from a three-tiered travertine podium at the water’s edge, a single sweep of brushed champagne bronze traces the elliptical tower against the sky. Behind the fins, floor-to-ceiling low-iron glass opens every residence to uninterrupted water and horizon views.',
      ru: 'Поднимаясь с трёхъярусного травертинового подиума у самой кромки воды, плавная дуга из сатинированной шампанской бронзы очерчивает силуэт эллиптической башни. За вертикальными ламелями панорамное остекление открывает из каждой резиденции чистый вид на канал и закатный горизонт.',
    },
  },
  gallery: {
    eyebrow: { en: 'Architectural views', ru: 'Визуализации' },
    titleLine1: { en: 'Inside', ru: 'Снаружи' },
    titleItalic: { en: '& out', ru: 'и внутри' },
    sideNote: {
      en: 'Follow the light from the water’s edge to the quiet rooms above.',
      ru: 'Проследите путь света от кромки воды до тихих комнат под самым небом.',
    },
    openLightboxHint: { en: 'Open gallery', ru: 'Открыть галерею' },
    prev: { en: 'Previous view', ru: 'Предыдущий кадр' },
    next: { en: 'Next view', ru: 'Следующий кадр' },
  },
  study: {
    eyebrow: { en: 'Interactive model', ru: 'Интерактивная модель' },
    titleLine1: { en: 'Anatomy of', ru: 'Устройство' },
    titleItalic: { en: 'the tower.', ru: 'здания.' },
    description: {
      en: 'Turn the building in your hands. Follow its brushed bronze ribs from the stepped travertine podium to the open curve of the crown.',
      ru: 'Поверните здание в руках. Проследите линию бронзовых рёбер от ступенчатого подиума из травертина до открытого изгиба короны.',
    },
    viewportLeft: { en: 'ARCHITECTURAL STUDY', ru: 'АРХИТЕКТУРНЫЙ МАКЕТ' },
    viewportRight: { en: '3D / ORBIT', ru: '3D / ОРБИТА' },
    viewportFallbackRight: { en: 'STUDIO VIEWS', ru: 'СТУДИЙНЫЕ РАКУРСЫ' },
    hint: {
      en: 'Drag to rotate · Use arrow keys when focused',
      ru: 'Потяните для вращения · Стрелки на клавиатуре',
    },
    resetView: { en: 'Reset view', ru: 'Общий вид' },
    loading: { en: 'Loading 3D architectural model…', ru: 'Загрузка 3D-макета…' },
    fallbackNotice: {
      en: 'Static studio viewpoints shown (WebGL unavailable). Use the buttons to switch angles.',
      ru: 'Показаны студийные рендеры (WebGL недоступен). Переключайте ракурсы кнопками.',
    },
  },
  dossier: {
    eyebrow: { en: 'Printed monograph', ru: 'Архитектурное досье' },
    titleLine1: { en: 'The residence', ru: 'Досье' },
    titleItalic: { en: 'dossier.', ru: 'резиденции.' },
    description: {
      en: 'A curated two-page illustrated monograph detailing the architecture, material palette, and private waterfront setting.',
      ru: 'Иллюстрированное двухстраничное издание с ключевыми фактами об архитектуре, материалах и расположении у воды.',
    },
    downloadBtn: { en: 'Download dossier', ru: 'Скачать досье' },
    coverSubtitle: { en: 'A higher perspective.', ru: 'Взгляд выше воды.' },
    spreadHeader: { en: 'From the crown to the interior', ru: 'От короны к тишине интерьера' },
  },
  viewing: {
    eyebrow: { en: 'Private appointments', ru: 'Закрытые показы' },
    titleLine1: { en: 'Request a', ru: 'Записаться' },
    titleItalic: { en: 'private viewing.', ru: 'на просмотр.' },
    description: {
      en: 'Arrange a private architectural presentation in Dubai or a live walkthrough with a VERMARE senior advisor. By appointment only.',
      ru: 'Назначьте закрытую архитектурную презентацию в Дубае или приватную онлайн-сессию со старшим советником VERMARE.',
    },
    nameLabel: { en: 'Your name', ru: 'Ваше имя' },
    namePlaceholder: { en: 'Full name', ru: 'Имя и фамилия' },
    emailLabel: { en: 'Email address', ru: 'Электронная почта' },
    emailPlaceholder: { en: 'name@example.com', ru: 'name@example.com' },
    residenceLabel: { en: 'Residence of interest', ru: 'Интересующий формат' },
    residences: [
      { value: 'waterfront-residence', en: 'Waterfront Residence (Levels 04–24)', ru: 'Резиденция у воды (этажи 04–24)' },
      { value: 'sky-residence', en: 'Sky Residence (Levels 25–35)', ru: 'Видовая резиденция (этажи 25–35)' },
      { value: 'crown-penthouse', en: 'The Open Crown Penthouse (Levels 36–38)', ru: 'Пентхаус в открытой короне (этажи 36–38)' },
    ],
    noteLabel: { en: 'Preferred dates or notes (optional)', ru: 'Удобные даты или комментарий' },
    notePlaceholder: { en: 'In-person in Dubai or private video briefing…', ru: 'Личная встреча в Дубае или онлайн-показ…' },
    prepareBtn: { en: 'Copy inquiry brief', ru: 'Скопировать заявку' },
    copiedNotice: {
      en: 'Inquiry copied. Paste it into a message to your advisor.',
      ru: 'Заявка скопирована. Вставьте её в сообщение консультанту.',
    },
    integrationNote: {
      en: 'This form copies your inquiry so you can send it yourself.',
      ru: 'Здесь можно скопировать заявку и отправить её консультанту самостоятельно.',
    },
  },
  footer: {
    meta: {
      en: 'Dubai Creek Waterfront, UAE · Private appointments only · © 2026 VERMARE Private Real Estate',
      ru: 'Набережная Dubai Creek, ОАЭ · Только по записи · © 2026 VERMARE Private Real Estate',
    },
    backToTop: { en: 'Back to top', ru: 'Наверх' },
  },
};
