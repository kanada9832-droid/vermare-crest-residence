import { GALLERY_ITEMS, UI_COPY } from '../data/project';
import { getCurrentLang, onLangChange } from './i18n';

export function initGalleryLightbox(): () => void {
  const dialog = document.getElementById('gallery-lightbox') as HTMLDialogElement | null;
  const imgEl = document.getElementById('lightbox-img') as HTMLImageElement | null;
  const eyebrowEl = document.getElementById('lightbox-eyebrow');
  const titleEl = document.getElementById('lightbox-title');
  const captionEl = document.getElementById('lightbox-caption');
  const counterEl = document.getElementById('lightbox-counter');
  const prevBtn = document.getElementById('lightbox-prev');
  const nextBtn = document.getElementById('lightbox-next');
  const closeBtn = document.getElementById('lightbox-close');
  const swipeZone = document.getElementById('lightbox-swipe-zone');
  const triggers = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-gallery-open]'));

  if (!dialog || !imgEl) return () => {};

  const surface = document.getElementById('gallery-surface');
  const zoom = document.getElementById('gallery-zoom');
  const magnify = dialog.querySelector<HTMLButtonElement>('[data-zoom-toggle]');
  let enlarged = false;
  const setZoom = (value: boolean, x = .5, y = .5) => {
    if (!zoom || !surface) return;
    enlarged = value;
    zoom.setAttribute('aria-pressed', String(enlarged));
    magnify?.setAttribute('aria-pressed',String(enlarged));
    surface.scrollLeft = enlarged ? surface.scrollWidth * x - surface.clientWidth / 2 : 0;
    surface.scrollTop = enlarged ? surface.scrollHeight * y - surface.clientHeight / 2 : 0;
  };
  const zoomHere = (e: MouseEvent) => {
    const rect = imgEl.getBoundingClientRect();
    if (!e.detail || !rect.width || !rect.height) return setZoom(!enlarged);
    setZoom(!enlarged,(e.clientX-rect.x)/rect.width,(e.clientY-rect.y)/rect.height);
  };
  const toggleZoom = () => setZoom(!enlarged);
  zoom?.addEventListener('click', zoomHere);
  magnify?.addEventListener('click', toggleZoom);
  let activeIdx = 0;
  let lastTrigger: HTMLElement | null = null;
  let touchStartX = 0;

  const renderItem = () => {
    setZoom(false);
    const item = GALLERY_ITEMS[activeIdx];
    const lang = getCurrentLang();
    prevBtn?.setAttribute("aria-label",UI_COPY.gallery.prev[lang]);
    nextBtn?.setAttribute("aria-label",UI_COPY.gallery.next[lang]);
    imgEl.src = item.src;
    imgEl.alt = item.alt[lang];
    if (eyebrowEl) eyebrowEl.textContent = item.eyebrow[lang];
    if (titleEl) titleEl.textContent = item.title[lang];
    if (captionEl) captionEl.textContent = item.caption[lang];
    if (counterEl) {
      counterEl.textContent = `${String(activeIdx + 1).padStart(2, '0')} / ${String(GALLERY_ITEMS.length).padStart(2, '0')}`;
    }
  };

  const openAt = (index: number, trigger: HTMLElement | null) => {
    activeIdx = ((index % GALLERY_ITEMS.length) + GALLERY_ITEMS.length) % GALLERY_ITEMS.length;
    lastTrigger = trigger;
    renderItem();
    if (!dialog.open) {
      dialog.showModal();
    }
    closeBtn?.focus();
  };

  const close = () => {
    if (dialog.open) dialog.close();
    lastTrigger?.focus({preventScroll:true});
  };

  const step = (delta: number) => {
    activeIdx = (activeIdx + delta + GALLERY_ITEMS.length) % GALLERY_ITEMS.length;
    renderItem();
  };

  const onPrev = () => step(-1);
  const onNext = () => step(1);

  const onKeyDown = (e: KeyboardEvent) => {
    if (!dialog.open) return;
    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      step(-1);
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      step(1);
    }
  };

  const onDialogClick = (e: MouseEvent) => {
    if (e.target === dialog) close();
  };

  const onDialogCancel = () => {
    lastTrigger?.focus({preventScroll:true});
  };

  const onTouchStart = (e: TouchEvent) => {
    touchStartX = e.changedTouches[0]?.clientX ?? 0;
  };

  const onTouchEnd = (e: TouchEvent) => {
    const endX = e.changedTouches[0]?.clientX ?? 0;
    const dx = endX - touchStartX;
    if (!enlarged && Math.abs(dx) > 45) {
      step(dx < 0 ? 1 : -1);
    }
  };

  const triggerCleanups: Array<() => void> = [];
  triggers.forEach((btn) => {
    const onClick = () => {
      const idx = Number(btn.dataset.galleryOpen ?? '0');
      openAt(idx, btn);
    };
    btn.addEventListener('click', onClick);
    triggerCleanups.push(() => btn.removeEventListener('click', onClick));
  });

  prevBtn?.addEventListener('click', onPrev);
  nextBtn?.addEventListener('click', onNext);
  closeBtn?.addEventListener('click', close);
  dialog.addEventListener('keydown', onKeyDown);
  dialog.addEventListener('click', onDialogClick);
  dialog.addEventListener('cancel', onDialogCancel);
  swipeZone?.addEventListener('touchstart', onTouchStart, { passive: true });
  swipeZone?.addEventListener('touchend', onTouchEnd, { passive: true });

  const offLang = onLangChange(() => {
    if (dialog.open) renderItem();
  });

  return () => {
    zoom?.removeEventListener("click", zoomHere);
    magnify?.removeEventListener("click", toggleZoom);
    triggerCleanups.forEach((off) => off());
    prevBtn?.removeEventListener('click', onPrev);
    nextBtn?.removeEventListener('click', onNext);
    closeBtn?.removeEventListener('click', close);
    dialog.removeEventListener('keydown', onKeyDown);
    dialog.removeEventListener('click', onDialogClick);
    dialog.removeEventListener('cancel', onDialogCancel);
    swipeZone?.removeEventListener('touchstart', onTouchStart);
    swipeZone?.removeEventListener('touchend', onTouchEnd);
    offLang();
  };
}
