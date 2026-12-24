import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { HERO_CHAPTERS, HERO_FOCUS, PROJECT_MEDIA, GALLERY_ITEMS } from '../data/project';
import { getCurrentLang, onLangChange } from './i18n';

gsap.registerPlugin(ScrollTrigger);

interface NetworkInfo {
  saveData?: boolean;
}

function formatSec(sec: number): string {
  const clamped = Math.max(0, Math.round(sec));
  const m = Math.floor(clamped / 60);
  const s = clamped % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

// Pan the portrait crop along with the physical camera. The landscape film stays uncropped.
function focusAt(p: number) {
  const end = HERO_FOCUS.findIndex((point) => point.p >= p);
  if (end < 1) return end === 0 ? HERO_FOCUS[0].x : HERO_FOCUS[HERO_FOCUS.length - 1].x;
  const a = HERO_FOCUS[end - 1];
  const b = HERO_FOCUS[end];
  return a.x + (b.x - a.x) * smoothstep(a.p, b.p, p);
}

export function initHeroCinema(): () => void {
  const section = document.querySelector<HTMLElement>('[data-hero-section]');
  const pin = document.querySelector<HTMLElement>('[data-hero-pin]');
  const video = document.querySelector<HTMLVideoElement>('[data-hero-video]');
  if (!section || !pin || !video) return () => {};

  const poster = pin.querySelector<HTMLImageElement>('[data-hero-poster]');
  const inspect = pin.querySelector<HTMLButtonElement>('[data-inspect]');
  const progressBar = pin.querySelector<HTMLElement>('[data-hero-progress]');
  const bufferBar = pin.querySelector<HTMLElement>('[data-hero-buffer]');
  const loadStatus = pin.querySelector<HTMLElement>('[data-hero-load-status]');
  const loadText = pin.querySelector<HTMLElement>('[data-hero-load-text]');
  const count = pin.querySelector<HTMLElement>('[data-hero-chapter-count]');
  const panels = Array.from(pin.querySelectorAll<HTMLElement>('[data-chapter-panel]'));
  const jumps = Array.from(pin.querySelectorAll<HTMLButtonElement>('[data-chapter-jump]'));
  const plan = document.querySelector<HTMLDialogElement>('#tour-plan');
  const stops = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-stop]'));
  const openPlan = pin.querySelector<HTMLButtonElement>('[data-plan-open]');
  const steps = Array.from(pin.querySelectorAll<HTMLButtonElement>('[data-tour-step]'));

  const reducedMq = window.matchMedia('(prefers-reduced-motion: reduce)');
  const mobileMq = window.matchMedia('(max-width: 767px)');
  const saveData = (navigator as Navigator & { connection?: NetworkInfo }).connection?.saveData;
  const listener = new AbortController();
  const options = { signal: listener.signal };

  const totalFrames = PROJECT_MEDIA.hero.totalFrames || 520;
  const fps = PROJECT_MEDIA.hero.fps || 20;
  const last = HERO_CHAPTERS.length - 1;

  let active = -1;
  let scroll: ScrollTrigger | undefined;
  let progress = 0;
  let wanted = 0;
  let animation = 0;
  let previous = 0;
  let ready = false;
  let failed = false;
  let loading = false;
  let loadPct = 0;
  let activeBlobUrl: string | null = null;
  let fetchAbort: AbortController | null = null;

  // Frame-exact single-flight seek deduplication: NEVER flush decoder twice for the same frame!
  let pendingFrame = 0;
  let lastSeekedFrame = -1;

  const portrait = window.matchMedia('(max-aspect-ratio: 8/9)');
  let src = portrait.matches ? PROJECT_MEDIA.hero.mobileVideo : PROJECT_MEDIA.hero.desktopVideo;

  const updateLoadUI = (pct: number, done: boolean) => {
    loadPct = pct;
    if (bufferBar) {
      bufferBar.style.transform = `scaleX(${Math.max(0, Math.min(1, pct / 100))})`;
      bufferBar.dataset.done = done ? 'true' : 'false';
    }
    if (!loadStatus || !loadText) return;
    if (done || failed) {
      loadStatus.hidden = true;
      return;
    }
    const lang = getCurrentLang();
    loadStatus.hidden = false;
    loadText.textContent =
      pct > 0
        ? lang === 'ru'
          ? `Загрузка тура · ${Math.round(pct)}%`
          : `Loading tour · ${Math.round(pct)}%`
        : lang === 'ru'
          ? 'Загрузка тура…'
          : 'Loading tour…';
  };

  const offLangLoad = onLangChange(() => {
    if (!ready && !failed && loading) updateLoadUI(loadPct, false);
  });

  // Always runs at 60/120fps cleanly decoupled from media decoder thread
  const paint = (p: number) => {
    if (progressBar) progressBar.style.transform = `scaleX(${p})`;
    const idx = HERO_CHAPTERS.findIndex((ch, i) => p < ch.end || i === last);
    const ch = HERO_CHAPTERS[idx];
    if (active !== idx) {
      active = idx;
      pin.dataset.stop = ch.id;
      if (inspect) {
        const galleryIndex = GALLERY_ITEMS.findIndex(
          (item) => item.id === ch.id && item.category === 'interiors'
        );
        inspect.hidden = galleryIndex === -1;
        inspect.dataset.galleryOpen = String(galleryIndex);
      }
      if (!ready && poster) {
        poster.src = ch.fallbackImage;
        poster.style.objectPosition = `${focusAt(ch.seekProgress)}% 44%`;
      }
      if (count) count.textContent = `${ch.indexLabel} / ${String(last + 1).padStart(2, '0')}`;
      jumps.forEach((b, i) => b.setAttribute('aria-current', String(i === idx)));
      stops.forEach((b) => b.setAttribute('aria-current', String(b.dataset.stop === ch.id)));
      panels.forEach((panel, i) => {
        panel.dataset.active = String(i === idx);
        panel.setAttribute('aria-hidden', String(i !== idx));
        if (i !== idx) panel.style.opacity = '0';
      });
    }
    const fadeIn = idx === 0 ? 1 : smoothstep(ch.start, ch.start + 0.012, p);
    const fadeOut = idx === last ? 1 : 1 - smoothstep(ch.end - 0.012, ch.end, p);
    panels[idx].style.opacity = String(fadeIn * fadeOut);
    panels[idx].style.transform = `translate3d(0, ${(9 * (fadeOut - fadeIn)).toFixed(2)}px, 0)`;
    video.style.objectPosition = `${focusAt(p).toFixed(2)}% 44%`;
  };

  const flushSeek = () => {
    if (!ready || video.seeking || !Number.isFinite(video.duration) || video.duration <= 0) return;
    if (pendingFrame === lastSeekedFrame) {
      video.dataset.ready = 'true';
      return;
    }
    lastSeekedFrame = pendingFrame;
    const targetTime = Math.min(video.duration - 0.02, (pendingFrame + 0.35) / fps);
    try {
      video.currentTime = targetTime;
    } catch {
      lastSeekedFrame = -1;
    }
  };

  const present = (p: number) => {
    progress = p;
    paint(p);
    pendingFrame = Math.max(0, Math.min(totalFrames - 1, Math.round(p * (totalFrames - 1))));
    if (ready) flushSeek();
  };

  const tick = (now: number) => {
    const dt = Math.min(50, Math.max(1, now - previous));
    previous = now;
    const distance = wanted - progress;
    if (Math.abs(distance) < 0.0004) {
      animation = 0;
      present(wanted);
      return;
    }
    // Crisp architectural inertia (65ms time constant) -> responsive, silky, zero mushiness
    present(progress + distance * (1 - Math.exp(-dt / 65)));
    animation = requestAnimationFrame(tick);
  };

  const sync = (next: number, immediate = false) => {
    wanted = Math.max(0, Math.min(1, next));
    if (immediate || !ready || wanted === 0 || wanted === 1) {
      if (animation) cancelAnimationFrame(animation);
      animation = 0;
      present(wanted);
    } else if (!animation) {
      previous = performance.now();
      animation = requestAnimationFrame(tick);
    }
  };

  const markReady = () => {
    if (ready || !Number.isFinite(video.duration) || video.duration <= 0) return;
    ready = true;
    video.pause();
    updateLoadUI(100, true);
    lastSeekedFrame = -1;
    present(progress);
    video.dataset.ready = 'true';
  };

  let loadId = 0;
  const loadVideo = async () => {
    if (loading) return;
    loading = true;
    ready = false;
    lastSeekedFrame = -1;
    const request = ++loadId;

    fetchAbort?.abort();
    fetchAbort = new AbortController();
    updateLoadUI(2, false);

    try {
      const res = await fetch(src, { signal: fetchAbort.signal });
      if (!res.ok) throw new Error(String(res.status));

      const totalBytes = Number(res.headers.get('Content-Length') || '0');
      let blob: Blob;

      if (res.body && totalBytes > 0) {
        const reader = res.body.getReader();
        const chunks: BlobPart[] = [];
        let received = 0;
        let lastEmit = 0;
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          if (value) {
            chunks.push(value);
            received += value.byteLength;
            const now = performance.now();
            if (now - lastEmit > 80 || received >= totalBytes) {
              lastEmit = now;
              updateLoadUI(Math.min(99, (received / totalBytes) * 100), false);
            }
          }
        }
        blob = new Blob(chunks, { type: 'video/mp4' });
      } else {
        blob = await res.blob();
      }

      if (listener.signal.aborted || request !== loadId) return;
      if (activeBlobUrl) URL.revokeObjectURL(activeBlobUrl);
      activeBlobUrl = URL.createObjectURL(blob);
      video.src = activeBlobUrl;
      video.load();
    } catch (err) {
      if ((err as Error)?.name === 'AbortError' || listener.signal.aborted || request !== loadId) return;
      video.src = src;
      video.load();
    }
  };

  const mount = () => {
    scroll?.kill();
    scroll = undefined;
    const stills = Boolean(failed || reducedMq.matches || saveData);
    section.dataset.static = String(stills);
    if (stills) {
      updateLoadUI(100, true);
      plan?.close();
      ScrollTrigger.refresh();
      return;
    }
    void loadVideo();
    scroll = ScrollTrigger.create({
      trigger: section,
      pin,
      start: 'top top',
      end: () =>
        '+=' +
        Math.round(
          window.innerHeight *
            (mobileMq.matches
              ? PROJECT_MEDIA.hero.mobileScrollMultiplier
              : PROJECT_MEDIA.hero.desktopScrollMultiplier)
        ),
      anticipatePin: 1,
      invalidateOnRefresh: true,
      onUpdate: (self) => sync(self.progress),
    });
    sync(scroll.progress, true);
  };

  const visit = (idx: number) => {
    if (!scroll || !HERO_CHAPTERS[idx]) return;
    const p = HERO_CHAPTERS[idx].seekProgress;
    const top = scroll.start + (scroll.end - scroll.start) * p;
    window.scrollTo({ top, behavior: 'instant' });
    ScrollTrigger.update();
    sync(p, true);
  };

  const leave = () => document.getElementById('residence')?.scrollIntoView({ behavior: 'instant' });
  jumps.forEach((btn, idx) => btn.addEventListener('click', () => visit(idx), options));
  steps.forEach((btn) =>
    btn.addEventListener(
      'click',
      () => {
        const next = active + Number(btn.dataset.tourStep);
        if (next > last) leave();
        else visit(next < 0 ? last : next);
      },
      options
    )
  );
  openPlan?.addEventListener('click', () => plan?.showModal(), options);
  plan?.querySelector('[data-plan-close]')?.addEventListener('click', () => plan.close(), options);
  plan?.addEventListener(
    'click',
    (e) => {
      if (e.target === plan) plan.close();
    },
    options
  );
  stops.forEach((btn) =>
    btn.addEventListener(
      'click',
      () => {
        plan?.close();
        visit(HERO_CHAPTERS.findIndex((ch) => ch.id === btn.dataset.stop));
      },
      options
    )
  );
  document.querySelectorAll('[data-skip-flight]').forEach((btn) =>
    btn.addEventListener(
      'click',
      (e) => {
        e.preventDefault();
        leave();
      },
      options
    )
  );

  video.addEventListener('loadeddata', markReady, options);
  video.addEventListener('canplay', markReady, options);
  video.addEventListener(
    'loadedmetadata',
    () => {
      if (video.readyState >= 2) markReady();
    },
    options
  );
  video.addEventListener(
    'seeked',
    () => {
      if (!ready) return;
      video.dataset.ready = 'true';
      if (pendingFrame !== lastSeekedFrame) {
        flushSeek();
      }
    },
    options
  );
  video.addEventListener(
    'error',
    () => {
      failed = true;
      ready = false;
      mount();
    },
    options
  );

  // Unlock iOS / mobile Safari hardware video frame decode cleanly on first touch
  window.addEventListener(
    'touchstart',
    () => {
      if (!ready && video.src) {
        video
          .play()
          .then(() => {
            video.pause();
            markReady();
          })
          .catch(() => {});
      }
    },
    { once: true, passive: true, signal: listener.signal }
  );

  reducedMq.addEventListener('change', mount, options);
  portrait.addEventListener(
    'change',
    () => {
      const nextSrc = portrait.matches
        ? PROJECT_MEDIA.hero.mobileVideo
        : PROJECT_MEDIA.hero.desktopVideo;
      if (src !== nextSrc) {
        src = nextSrc;
        loading = false;
        if (scroll) void loadVideo();
      }
    },
    options
  );

  paint(0);
  mount();
  document.fonts.ready.then(() => {
    if (scroll) ScrollTrigger.refresh();
  });

  // Fullscreen Property Film Modal
  const filmTrigger = document.getElementById('open-film-dialog') as HTMLButtonElement | null;
  const filmDialog = document.getElementById('film-dialog') as HTMLDialogElement | null;
  const filmClose = document.getElementById('film-dialog-close') as HTMLButtonElement | null;
  const filmVideo = document.getElementById('film-dialog-video') as HTMLVideoElement | null;
  const filmToggle = document.getElementById('film-toggle-play') as HTMLButtonElement | null;
  const filmTime = document.getElementById('film-dialog-time');

  const syncFilmToggleLabel = () => {
    if (!filmToggle || !filmVideo) return;
    const lang = getCurrentLang();
    filmToggle.textContent = filmVideo.paused
      ? lang === 'ru'
        ? 'Воспроизвести'
        : 'Play'
      : lang === 'ru'
        ? 'Пауза'
        : 'Pause';
  };

  const openFilm = () => {
    if (!filmDialog || !filmVideo) return;
    const desiredSrc =
      src === PROJECT_MEDIA.hero.desktopVideo && activeBlobUrl
        ? activeBlobUrl
        : new URL(PROJECT_MEDIA.hero.desktopVideo, location.href).href;
    if (filmVideo.src !== desiredSrc) {
      filmVideo.src = desiredSrc;
    }
    filmVideo.currentTime = 0;
    filmDialog.showModal();
    filmVideo.play().catch(() => {});
    syncFilmToggleLabel();
  };

  const closeFilm = () => {
    if (!filmDialog || !filmVideo) return;
    filmVideo.pause();
    if (filmDialog.open) filmDialog.close();
    filmTrigger?.focus({ preventScroll: true });
  };

  const onFilmToggle = () => {
    if (!filmVideo) return;
    if (filmVideo.paused) {
      filmVideo.play().catch(() => {});
    } else {
      filmVideo.pause();
    }
    syncFilmToggleLabel();
  };

  const onFilmTimeUpdate = () => {
    if (!filmVideo || !filmTime) return;
    const d = Number.isFinite(filmVideo.duration)
      ? filmVideo.duration
      : PROJECT_MEDIA.hero.durationSeconds;
    filmTime.textContent = `${formatSec(filmVideo.currentTime)} / ${formatSec(d)}`;
  };

  const onFilmCancel = () => {
    filmVideo?.pause();
    filmTrigger?.focus({ preventScroll: true });
  };

  filmTrigger?.addEventListener('click', openFilm);
  filmClose?.addEventListener('click', closeFilm);
  filmToggle?.addEventListener('click', onFilmToggle);
  filmVideo?.addEventListener('timeupdate', onFilmTimeUpdate);
  filmVideo?.addEventListener('play', syncFilmToggleLabel);
  filmVideo?.addEventListener('pause', syncFilmToggleLabel);
  filmDialog?.addEventListener('cancel', onFilmCancel);

  return () => {
    listener.abort();
    fetchAbort?.abort();
    offLangLoad();
    scroll?.kill();
    scroll = undefined;
    if (animation) cancelAnimationFrame(animation);
    if (activeBlobUrl) URL.revokeObjectURL(activeBlobUrl);
    filmTrigger?.removeEventListener('click', openFilm);
    filmClose?.removeEventListener('click', closeFilm);
    filmToggle?.removeEventListener('click', onFilmToggle);
    filmVideo?.removeEventListener('timeupdate', onFilmTimeUpdate);
    filmVideo?.removeEventListener('play', syncFilmToggleLabel);
    filmVideo?.removeEventListener('pause', syncFilmToggleLabel);
    filmDialog?.removeEventListener('cancel', onFilmCancel);
  };
}
