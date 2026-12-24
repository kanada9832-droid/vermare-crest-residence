import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { HERO_CHAPTERS, PROJECT_MEDIA } from '../data/project';
import { getCurrentLang } from './i18n';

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

export function initHeroCinema(): () => void {
  const section = document.querySelector<HTMLElement>('[data-hero-section]');
  const pinEl = document.querySelector<HTMLElement>('[data-hero-pin]');
  const video = document.querySelector<HTMLVideoElement>('[data-hero-video]');
  const progressBar = document.querySelector<HTMLElement>('[data-hero-progress]');
  const countEl = document.querySelector<HTMLElement>('[data-hero-chapter-count]');
  const timeEl = document.querySelector<HTMLElement>('[data-hero-timecode]');
  const panels = Array.from(document.querySelectorAll<HTMLElement>('[data-chapter-panel]'));
  const chapterBtns = Array.from(document.querySelectorAll<HTMLButtonElement>('[data-chapter-jump]'));
  const skipBtns = Array.from(document.querySelectorAll<HTMLElement>('[data-skip-flight]'));

  if (!section || !pinEl || !video) return () => {};

  const reducedMq = window.matchMedia('(prefers-reduced-motion: reduce)');
  const mobileMq = window.matchMedia('(max-width: 767px)');
  const conn = (navigator as Navigator & { connection?: NetworkInfo }).connection;
  const saveData = Boolean(conn?.saveData);

  let activeChapterIdx = 0;
  let scrollTriggerInst: ScrollTrigger | null = null;
  let currentProgress = 0;

  // Coalesced single-flight rAF video scrubbing backed by an in-memory Blob URL
  // (eliminates HTTP 206 range-request aborts over GitHub Pages / CDN!)
  let videoReady = false;
  let duration = PROJECT_MEDIA.hero.durationSeconds;
  let desiredTime = 0;
  let pendingRaf = 0;
  let hasQueuedSeek = false;
  let loadedVariant: 'desktop' | 'mobile' | null = null;
  let activeBlobUrl: string | null = null;
  let fetchAbort: AbortController | null = null;
  let isDisposed = false;

  const setStaticMode = (isStatic: boolean) => {
    section.dataset.static = isStatic ? 'true' : 'false';
    if (isStatic && scrollTriggerInst) {
      scrollTriggerInst.kill();
      scrollTriggerInst = null;
      ScrollTrigger.refresh();
    }
  };

  const applySeek = () => {
    pendingRaf = 0;
    if (!videoReady || !Number.isFinite(duration) || duration <= 0) return;
    const clamped = Math.max(0, Math.min(duration - 0.04, desiredTime));
    if (Math.abs(video.currentTime - clamped) < 0.015) {
      hasQueuedSeek = false;
      return;
    }
    if (video.seeking) {
      hasQueuedSeek = true;
      return;
    }
    hasQueuedSeek = false;
    try {
      video.currentTime = clamped;
    } catch {
      // Ignore seek before buffer settles
    }
  };

  const scheduleSeek = (progress: number) => {
    desiredTime = progress * Math.max(0, duration - 0.04);
    if (!pendingRaf) {
      pendingRaf = requestAnimationFrame(applySeek);
    }
  };

  const onSeeked = () => {
    if (hasQueuedSeek && !pendingRaf) {
      pendingRaf = requestAnimationFrame(applySeek);
    }
  };

  const markVideoReady = () => {
    if (!Number.isFinite(video.duration) || video.duration <= 0) return;
    duration = video.duration;
    videoReady = true;
    video.dataset.ready = 'true';
    video.pause();
    scheduleSeek(currentProgress);
  };

  const onLoadedData = () => {
    markVideoReady();
  };

  const onLoadedMetadata = () => {
    if (video.readyState >= 2) {
      markVideoReady();
    }
  };

  const onVideoError = () => {
    videoReady = false;
    setStaticMode(true);
  };

  // Unlock frame decoding cleanly on iOS/mobile Safari on first touch if needed
  const unlockMobileDecode = () => {
    if (!videoReady && video.src) {
      video
        .play()
        .then(() => {
          video.pause();
          markVideoReady();
        })
        .catch(() => {});
    }
  };

  const loadMatchingVideo = async () => {
    const variant: 'desktop' | 'mobile' = mobileMq.matches ? 'mobile' : 'desktop';
    if (loadedVariant === variant) return;
    loadedVariant = variant;
    videoReady = false;
    video.dataset.ready = 'false';

    fetchAbort?.abort();
    fetchAbort = new AbortController();

    const src = variant === 'mobile' ? PROJECT_MEDIA.hero.mobileVideo : PROJECT_MEDIA.hero.desktopVideo;

    try {
      // Download the entire compact MP4 once into browser RAM so scrubbing has ZERO network seeks!
      const res = await fetch(src, { signal: fetchAbort.signal });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      if (isDisposed || loadedVariant !== variant) return;

      if (activeBlobUrl) {
        URL.revokeObjectURL(activeBlobUrl);
      }
      activeBlobUrl = URL.createObjectURL(blob);
      video.src = activeBlobUrl;
      video.load();
    } catch (err) {
      if ((err as Error)?.name === 'AbortError' || isDisposed) return;
      // Fallback to direct URL if Blob fetch is blocked
      video.src = src;
      video.load();
    }
  };

  const updateChapterUI = (progress: number) => {
    currentProgress = Math.max(0, Math.min(1, progress));

    if (progressBar) {
      progressBar.style.transform = `scaleX(${currentProgress})`;
    }

    if (timeEl) {
      const totalDur = Number.isFinite(duration) && duration > 0 ? duration : PROJECT_MEDIA.hero.durationSeconds;
      timeEl.textContent = `${formatSec(currentProgress * totalDur)} / ${formatSec(totalDur)}`;
    }

    // Chapter boundaries matching Art Direction: 0-38%, 38-68%, 68-100%
    let nextIdx = 0;
    for (let i = 0; i < HERO_CHAPTERS.length; i++) {
      const ch = HERO_CHAPTERS[i];
      if (currentProgress >= ch.start && (currentProgress < ch.end || i === HERO_CHAPTERS.length - 1)) {
        nextIdx = i;
        break;
      }
    }

    if (nextIdx !== activeChapterIdx) {
      const prevPanel = panels[activeChapterIdx];
      const nextPanel = panels[nextIdx];
      activeChapterIdx = nextIdx;

      if (prevPanel) {
        prevPanel.dataset.active = 'false';
        prevPanel.setAttribute('aria-hidden', 'true');
        gsap.to(prevPanel, {
          opacity: 0,
          y: -14,
          duration: 0.28,
          ease: 'power2.out',
          overwrite: 'auto',
        });
      }
      if (nextPanel) {
        nextPanel.dataset.active = 'true';
        nextPanel.setAttribute('aria-hidden', 'false');
        gsap.fromTo(
          nextPanel,
          { opacity: 0, y: 16 },
          { opacity: 1, y: 0, duration: 0.42, ease: 'power3.out', overwrite: 'auto' }
        );
      }

      chapterBtns.forEach((btn, idx) => {
        btn.setAttribute('aria-current', idx === activeChapterIdx ? 'true' : 'false');
      });

      if (countEl) {
        countEl.textContent = `${HERO_CHAPTERS[activeChapterIdx].indexLabel} / 0${HERO_CHAPTERS.length}`;
      }
    }
  };

  const mountScrollTrigger = () => {
    if (scrollTriggerInst) {
      scrollTriggerInst.kill();
      scrollTriggerInst = null;
    }
    if (reducedMq.matches || saveData) {
      setStaticMode(true);
      return;
    }

    setStaticMode(false);
    void loadMatchingVideo();

    scrollTriggerInst = ScrollTrigger.create({
      trigger: section,
      pin: pinEl,
      start: 'top top',
      end: () => {
        const mult = mobileMq.matches
          ? PROJECT_MEDIA.hero.mobileScrollMultiplier
          : PROJECT_MEDIA.hero.desktopScrollMultiplier;
        return `+=${Math.round(window.innerHeight * mult)}`;
      },
      scrub: true,
      anticipatePin: 1,
      invalidateOnRefresh: true,
      onUpdate: (self) => {
        updateChapterUI(self.progress);
        scheduleSeek(self.progress);
      },
    });

    updateChapterUI(scrollTriggerInst.progress);
    scheduleSeek(scrollTriggerInst.progress);
  };

  const btnCleanups: Array<() => void> = [];
  chapterBtns.forEach((btn) => {
    const onClick = () => {
      if (!scrollTriggerInst) return;
      const seekP = Number(btn.dataset.seekProgress ?? '0');
      const targetScroll =
        scrollTriggerInst.start + (scrollTriggerInst.end - scrollTriggerInst.start) * seekP;
      window.scrollTo({
        top: targetScroll,
        behavior: reducedMq.matches ? 'auto' : 'smooth',
      });
    };
    btn.addEventListener('click', onClick);
    btnCleanups.push(() => btn.removeEventListener('click', onClick));
  });

  skipBtns.forEach((btn) => {
    const onClick = (e: Event) => {
      e.preventDefault();
      const target = document.getElementById('residence');
      if (target) {
        target.scrollIntoView({ behavior: reducedMq.matches ? 'auto' : 'smooth' });
      }
    };
    btn.addEventListener('click', onClick);
    btnCleanups.push(() => btn.removeEventListener('click', onClick));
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
    if (filmVideo.paused) {
      filmToggle.textContent = lang === 'ru' ? 'Воспроизвести' : 'Play';
    } else {
      filmToggle.textContent = lang === 'ru' ? 'Пауза' : 'Pause';
    }
  };

  const openFilm = () => {
    if (!filmDialog || !filmVideo) return;
    const desiredSrc = activeBlobUrl || (mobileMq.matches
      ? PROJECT_MEDIA.hero.mobileVideo
      : PROJECT_MEDIA.hero.desktopVideo);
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
    filmTrigger?.focus();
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
    const d = Number.isFinite(filmVideo.duration) ? filmVideo.duration : 10;
    filmTime.textContent = `${formatSec(filmVideo.currentTime)} / ${formatSec(d)}`;
  };

  const onFilmCancel = () => {
    filmVideo?.pause();
    filmTrigger?.focus();
  };

  filmTrigger?.addEventListener('click', openFilm);
  filmClose?.addEventListener('click', closeFilm);
  filmToggle?.addEventListener('click', onFilmToggle);
  filmVideo?.addEventListener('timeupdate', onFilmTimeUpdate);
  filmVideo?.addEventListener('play', syncFilmToggleLabel);
  filmVideo?.addEventListener('pause', syncFilmToggleLabel);
  filmDialog?.addEventListener('cancel', onFilmCancel);

  video.addEventListener('loadeddata', onLoadedData);
  video.addEventListener('loadedmetadata', onLoadedMetadata);
  video.addEventListener('seeked', onSeeked);
  video.addEventListener('error', onVideoError);
  window.addEventListener('touchstart', unlockMobileDecode, { once: true, passive: true });

  let resizeTimer = 0;
  const onResizeOrOrient = () => {
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => {
      if (!reducedMq.matches && !saveData) {
        void loadMatchingVideo();
        ScrollTrigger.refresh();
      }
    }, 180);
  };

  const onReducedChange = () => mountScrollTrigger();

  window.addEventListener('orientationchange', onResizeOrOrient);
  mobileMq.addEventListener('change', onResizeOrOrient);
  reducedMq.addEventListener('change', onReducedChange);

  mountScrollTrigger();

  if (document.fonts?.ready) {
    document.fonts.ready.then(() => {
      if (scrollTriggerInst) ScrollTrigger.refresh();
    });
  }

  return () => {
    isDisposed = true;
    fetchAbort?.abort();
    if (activeBlobUrl) URL.revokeObjectURL(activeBlobUrl);
    if (pendingRaf) cancelAnimationFrame(pendingRaf);
    window.clearTimeout(resizeTimer);
    scrollTriggerInst?.kill();
    video.removeEventListener('loadeddata', onLoadedData);
    video.removeEventListener('loadedmetadata', onLoadedMetadata);
    video.removeEventListener('seeked', onSeeked);
    video.removeEventListener('error', onVideoError);
    window.removeEventListener('touchstart', unlockMobileDecode);
    window.removeEventListener('orientationchange', onResizeOrOrient);
    mobileMq.removeEventListener('change', onResizeOrOrient);
    reducedMq.removeEventListener('change', onReducedChange);
    filmTrigger?.removeEventListener('click', openFilm);
    filmClose?.removeEventListener('click', closeFilm);
    filmToggle?.removeEventListener('click', onFilmToggle);
    filmVideo?.removeEventListener('timeupdate', onFilmTimeUpdate);
    filmVideo?.removeEventListener('play', syncFilmToggleLabel);
    filmVideo?.removeEventListener('pause', syncFilmToggleLabel);
    filmDialog?.removeEventListener('cancel', onFilmCancel);
    btnCleanups.forEach((off) => off());
  };
}
