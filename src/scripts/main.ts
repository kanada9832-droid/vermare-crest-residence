import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { UI_COPY } from '../data/project';
import { getCurrentLang, initI18n } from './i18n';
import { initHeroCinema } from './heroCinema';
import { initGalleryLightbox } from './galleryLightbox';
import { initTowerViewer } from './towerViewer';

gsap.registerPlugin(ScrollTrigger);

function initHeaderAndDrawer(): () => void {
  const header = document.getElementById('site-header');
  const openBtn = document.getElementById('mobile-menu-open');
  const closeBtn = document.getElementById('mobile-menu-close');
  const drawer = document.getElementById('mobile-drawer');
  const drawerLinks = Array.from(document.querySelectorAll<HTMLAnchorElement>('[data-drawer-link]'));
  const backTopBtn = document.getElementById('back-to-top');

  // Dynamic header theme switching (hero -> light paper -> dark obsidian 3D -> light paper)
  const themedSections = Array.from(document.querySelectorAll<HTMLElement>('[data-header-theme]'));
  const heroEl = document.getElementById('top');

  const updateHeaderTheme = () => {
    if (!header) return;
    const probeY = header.offsetHeight + 44;
    let nextTheme = 'hero';

    for (const sec of themedSections) {
      const rect = sec.getBoundingClientRect();
      if (rect.top <= probeY && rect.bottom > probeY) {
        nextTheme = sec.dataset.headerTheme || 'light';
        break;
      }
    }

    if (heroEl) {
      const hRect = heroEl.getBoundingClientRect();
      if (hRect.bottom > probeY) {
        nextTheme = 'hero';
      }
    }

    if (header.dataset.theme !== nextTheme) {
      header.dataset.theme = nextTheme;
    }
  };

  let rafId = 0;
  const onScroll = () => {
    if (!rafId) {
      rafId = requestAnimationFrame(() => {
        rafId = 0;
        updateHeaderTheme();
      });
    }
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  updateHeaderTheme();

  // Mobile Drawer
  const setDrawer = (open: boolean) => {
    if (!drawer || !openBtn) return;
    drawer.dataset.open = open ? 'true' : 'false';
    drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
    openBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) {
      closeBtn?.focus();
    } else {
      openBtn.focus();
    }
  };

  const onOpen = () => setDrawer(true);
  const onClose = () => setDrawer(false);
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Escape' && drawer?.dataset.open === 'true') {
      setDrawer(false);
    }
  };

  openBtn?.addEventListener('click', onOpen);
  closeBtn?.addEventListener('click', onClose);
  window.addEventListener('keydown', onKey);

  const linkOffs: Array<() => void> = [];
  drawerLinks.forEach((a) => {
    const onLink = () => {
      if (drawer) {
        drawer.dataset.open = 'false';
        drawer.setAttribute('aria-hidden', 'true');
        openBtn?.setAttribute('aria-expanded', 'false');
      }
    };
    a.addEventListener('click', onLink);
    linkOffs.push(() => a.removeEventListener('click', onLink));
  });

  const onBackTop = () => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' });
  };
  backTopBtn?.addEventListener('click', onBackTop);

  return () => {
    if (rafId) cancelAnimationFrame(rafId);
    window.removeEventListener('scroll', onScroll);
    window.removeEventListener('resize', onScroll);
    openBtn?.removeEventListener('click', onOpen);
    closeBtn?.removeEventListener('click', onClose);
    window.removeEventListener('keydown', onKey);
    backTopBtn?.removeEventListener('click', onBackTop);
    linkOffs.forEach((off) => off());
  };
}

function initEditorialReveals(): () => void {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced) return () => {};

  const ctx = gsap.context(() => {
    document.querySelectorAll<HTMLElement>('[data-reveal]').forEach((el) => {
      gsap.from(el, {
        y: 16,
        opacity: 0,
        duration: 0.42,
        ease: 'power3.out',
        clearProps: 'transform,opacity',
        scrollTrigger: {
          trigger: el,
          start: 'top 96%',
          once: true,
        },
      });
    });
  });

  return () => ctx.revert();
}

function initViewingForm(): () => void {
  const form = document.getElementById('viewing-form') as HTMLFormElement | null;
  const statusEl = document.getElementById('viewing-form-status');
  if (!form || !statusEl) return () => {};

  const onSubmit = async (e: Event) => {
    e.preventDefault();
    const lang = getCurrentLang();
    const fd = new FormData(form);
    const name = String(fd.get('name') ?? '').trim();
    const email = String(fd.get('email') ?? '').trim();
    const residence = String(fd.get('residence') ?? '').trim();
    const note = String(fd.get('note') ?? '').trim();

    if (!name || !email || !email.includes('@')) {
      statusEl.textContent =
        lang === 'ru'
          ? 'Пожалуйста, укажите имя и корректный адрес электронной почты.'
          : 'Please enter your name and a valid email address.';
      return;
    }

    const summary = [
      'VERMARE Private Real Estate — The Crest Residence (Viewing Request)',
      `Name: ${name}`,
      `Email: ${email}`,
      `Interest: ${residence}`,
      note ? `Notes: ${note}` : '',
    ]
      .filter(Boolean)
      .join('\n');

    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(summary);
      statusEl.textContent = UI_COPY.viewing.copiedNotice[lang];
    } catch {
      const hint = lang === 'ru' ? 'Скопируйте текст вручную' : 'Copy the text manually';
      statusEl.textContent = hint;
      const fallback = document.createElement('textarea');
      fallback.readOnly = true;
      fallback.setAttribute('aria-label', hint);
      fallback.rows = 6;
      fallback.value = summary;
      statusEl.append(fallback);
      fallback.select();
    }
  };

  form.addEventListener('submit', onSubmit);
  return () => form.removeEventListener('submit', onSubmit);
}

export function initSite(): () => void {
  const cleanups = [
    initI18n(),
    initHeaderAndDrawer(),
    initHeroCinema(),
    initGalleryLightbox(),
    initTowerViewer(),
    initEditorialReveals(),
    initViewingForm(),
  ];

  return () => {
    cleanups.forEach((fn) => fn());
  };
}
