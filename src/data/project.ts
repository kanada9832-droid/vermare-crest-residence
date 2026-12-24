export type Lang = 'en' | 'ru';

const BASE = (import.meta.env.BASE_URL || '/').replace(/\/$/, '');
export const withBase = (path: string): string =>
  `${BASE}${path.startsWith('/') ? path : `/${path}`}`;

export interface ChapterItem {
  id: 'waterfront' | 'crown' | 'interiors';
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
    desktopVideo: withBase('/media/flight-desktop.mp4'),
    mobileVideo: withBase('/media/flight-mobile.mp4'),
    desktopPoster: withBase('/media/flight-desktop-poster.jpg'),
    mobilePoster: withBase('/media/flight-mobile-poster.jpg'),
    durationSeconds: 10,
    desktopScrollMultiplier: 3.4,
    mobileScrollMultiplier: 2.2,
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

export const HERO_CHAPTERS: ChapterItem[] = [
  {
    id: 'waterfront',
    indexLabel: '01',
    start: 0.0,
    end: 0.38,
    seekProgress: 0.03,
    timecode: '00:00',
    label: { en: 'Waterfront', ru: 'Набережная' },
    eyebrow: {
      en: 'DUBAI CREEK WATERFRONT, UAE',
      ru: 'НАБЕРЕЖНАЯ DUBAI CREEK, ОАЭ',
    },
    titleLine1: { en: 'A higher', ru: 'Взгляд' },
    titleItalic: { en: 'perspective.', ru: 'выше воды.' },
    description: {
      en: 'The Crest Residence. Forty-eight private homes rising in brushed bronze above calm harbour water.',
      ru: 'The Crest Residence. Сорок восемь частных резиденций в сатинированной бронзе над тихой гладью канала.',
    },
    fallbackImage: withBase('/media/photos/waterfront-establishing.webp'),
    fallbackAlt: {
      en: 'The Crest Residence rising above its stepped travertine waterfront podium along Dubai Creek at golden hour',
      ru: 'Башня The Crest Residence над ступенчатым подиумом из травертина на набережной Dubai Creek в золотой час',
    },
  },
  {
    id: 'crown',
    indexLabel: '02',
    start: 0.38,
    end: 0.68,
    seekProgress: 0.49,
    timecode: '00:05',
    label: { en: 'The crown', ru: 'Корона' },
    eyebrow: {
      en: 'ARCHITECTURE / THE CROWN',
      ru: 'АРХИТЕКТУРА / КОРОНА',
    },
    titleLine1: { en: 'An open', ru: 'Открытая' },
    titleItalic: { en: 'crown.', ru: 'корона.' },
    description: {
      en: 'Slender champagne-bronze ribs climb past the glass, drawing one continuous arc against the desert sky.',
      ru: 'Тонкие рёбра из шампанской бронзы поднимаются выше остекления, очерчивая единую дугу на фоне неба.',
    },
    fallbackImage: withBase('/media/photos/crown-closeup.webp'),
    fallbackAlt: {
      en: 'Close-up of the asymmetric open brushed champagne-bronze crown enclosing the penthouse pavilion',
      ru: 'Крупный план асимметричной открытой короны из шампанской бронзы вокруг павильона пентхауса',
    },
  },
  {
    id: 'interiors',
    indexLabel: '03',
    start: 0.68,
    end: 1.0,
    seekProgress: 0.91,
    timecode: '00:09',
    label: { en: 'Interiors', ru: 'Интерьеры' },
    eyebrow: {
      en: 'INTERIORS / THE PENTHOUSE',
      ru: 'ИНТЕРЬЕРЫ / ПЕНТХАУС',
    },
    titleLine1: { en: 'The city', ru: 'Город' },
    titleItalic: { en: 'falls quiet.', ru: 'стихает.' },
    description: {
      en: 'Beyond the terrace, late afternoon light settles on honed travertine, Belgian linen, and warm American walnut.',
      ru: 'За порогом террасы вечерний свет ложится на матовый травертин, бельгийский лён и американский орех.',
    },
    fallbackImage: withBase('/media/photos/penthouse-salon-wide.webp'),
    fallbackAlt: {
      en: 'Sunlit penthouse living salon with honed travertine floor, walnut credenza, cream linen sofa, and bronze terrace doors',
      ru: 'Залитая закатным светом гостиная пентхауса с полом из травертина, ореховым буфетом и льняным диваном',
    },
  },
];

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
  {
    id: 'penthouse',
    featured: true,
    category: 'interiors',
    eyebrow: { en: 'Interiors', ru: 'Интерьеры' },
    title: { en: 'The penthouse', ru: 'Пентхаус' },
    caption: {
      en: 'Honed cream stone, limewash plaster, and natural walnut soften high-altitude light into calm domestic stillness.',
      ru: 'Матовый камень, известковая штукатурка и орех смягчают закатный свет на высоте до камерной тишины.',
    },
    src: withBase('/media/photos/penthouse-vertical-card.webp'),
    width: 864,
    height: 1152,
    alt: {
      en: 'Editorial vignette of the sunlit penthouse salon with linen sofa, travertine tables, relief art, and olive plinth',
      ru: 'Журнальный фрагмент гостиной пентхауса с льняным диваном, столиками из травертина и оливковой ветвью',
    },
  },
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
  {
    id: 'bedroom',
    featured: false,
    category: 'interiors',
    eyebrow: { en: 'Interiors', ru: 'Интерьеры' },
    title: { en: 'Sky master suite', ru: 'Мастер-спальня' },
    caption: {
      en: 'Corner canal panoramas framed by flush American walnut paneling, carved travertine monoliths, and sheer linen drapery.',
      ru: 'Угловые виды на канал в обрамлении панелей из американского ореха, тумб из травертина и лёгкого льна.',
    },
    src: withBase('/media/photos/master-bedroom-suite.webp'),
    width: 1344,
    height: 756,
    alt: {
      en: 'Master bedroom suite with American walnut wall paneling, linen bedding, and corner panoramic sunset water views',
      ru: 'Мастер-спальня с отделкой из американского ореха и панорамным угловым видом на закатный канал',
    },
  },
  {
    id: 'spa-bath',
    featured: false,
    category: 'interiors',
    eyebrow: { en: 'Interiors', ru: 'Интерьеры' },
    title: { en: 'Travertine sky bath', ru: 'Ванная-спа' },
    caption: {
      en: 'A monolithic carved travertine soaking tub positioned beside floor-to-ceiling bronze terrace doors high above the water.',
      ru: 'Монолитная чаша из цельного травертина у панорамных окон на высоте с видом на закатный горизонт.',
    },
    src: withBase('/media/photos/sky-spa-bathroom.webp'),
    width: 1152,
    height: 864,
    alt: {
      en: 'Sky spa bathroom with monolithic carved travertine freestanding soaking tub and floating walnut double vanity',
      ru: 'Ванная-спа с монолитной ванной из травертина и подвесной ореховой тумбой у панорамного окна',
    },
  },
  {
    id: 'kitchen',
    featured: false,
    category: 'interiors',
    eyebrow: { en: 'Interiors', ru: 'Интерьеры' },
    title: { en: 'Salon kitchen & dining', ru: 'Кухня и столовая' },
    caption: {
      en: 'Monolithic honed travertine kitchen island paired with concealed floor-to-ceiling walnut joinery overlooking the canal.',
      ru: 'Остров из цельного травертина и скрытые фасады из ореха рядом со столовой у панорамной террасы.',
    },
    src: withBase('/media/photos/sculptural-kitchen-dining.webp'),
    width: 1344,
    height: 756,
    alt: {
      en: 'Minimalist penthouse kitchen and dining room with monolithic travertine island and walnut cabinetry',
      ru: 'Минималистичная кухня-столовая с травертиновым островом и ореховыми шкафами в лучах заката',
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

export const UI_COPY = {
  meta: {
    title: 'The Crest Residence — VERMARE Private Real Estate',
    description:
      'Forty-eight private waterfront residences rising in brushed champagne bronze on Dubai Creek. Interactive 3D flight, gallery, architectural model, and residence dossier.',
  },
  nav: {
    skipContent: { en: 'Skip to content', ru: 'Перейти к содержанию' },
    skipFlight: { en: 'Skip flight', ru: 'Пропустить пролёт' },
    residence: { en: 'The residence', ru: 'Резиденция' },
    gallery: { en: 'Gallery', ru: 'Галерея' },
    study: { en: '3D study', ru: '3D-модель' },
    dossier: { en: 'Residence dossier', ru: 'Досье проекта' },
    menuOpen: { en: 'Open navigation menu', ru: 'Открыть меню' },
    menuClose: { en: 'Close navigation menu', ru: 'Закрыть меню' },
  },
  hero: {
    scrollPrompt: { en: 'Scroll to explore', ru: 'Листайте вниз' },
    filmEyebrow: { en: 'PROPERTY FILM · 00:10', ru: 'ФИЛЬМ О ПРОЕКТЕ · 00:10' },
    filmCta: { en: 'Watch the film', ru: 'Смотреть фильм' },
    filmDialogTitle: { en: 'The Crest Residence — Exterior to Penthouse Flight', ru: 'The Crest Residence — Полный 3D-пролёт' },
    play: { en: 'Play', ru: 'Воспроизвести' },
    pause: { en: 'Pause', ru: 'Пауза' },
    close: { en: 'Close', ru: 'Закрыть' },
    reducedNotice: {
      en: 'Static chapter view active — explore all three viewpoints below.',
      ru: 'Включён статичный режим просмотра — все три главы доступны ниже.',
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
    eyebrow: { en: 'Photographic gallery', ru: 'Фотогалерея' },
    titleLine1: { en: 'Three ways', ru: 'Три ракурса' },
    titleItalic: { en: 'in.', ru: 'внутрь.' },
    sideNote: {
      en: 'Follow the light from the water’s edge to the quiet rooms above.',
      ru: 'Проследите путь света от кромки воды до тихих комнат под самым небом.',
    },
    openLightboxHint: { en: 'Open gallery', ru: 'Открыть галерею' },
    prev: { en: 'Previous photograph', ru: 'Предыдущий кадр' },
    next: { en: 'Next photograph', ru: 'Следующий кадр' },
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
      en: 'Inquiry brief copied to clipboard. Backend submission channel is not yet connected in this local build.',
      ru: 'Текст заявки скопирован в буфер обмена. Серверный канал приёма заявок ещё не подключён в этой локальной сборке.',
    },
    integrationNote: {
      en: 'Local preview build: CRM / email submission endpoint is not connected yet. Form prepares and copies a formatted inquiry without simulating server delivery.',
      ru: 'Локальная сборка: серверный канал / CRM ещё не подключены. Форма проверяет поля и копирует готовую заявку без имитации отправки.',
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
