import type { Lang } from '../data/project';

type LangListener = (lang: Lang) => void;

let currentLang: Lang = 'en';
const listeners = new Set<LangListener>();

export function getCurrentLang(): Lang {
  return currentLang;
}

export function onLangChange(fn: LangListener): () => void {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

export function applyLanguage(lang: Lang): void {
  currentLang = lang;
  document.documentElement.lang = lang;
  document.documentElement.dataset.lang = lang;

  try {
    localStorage.setItem('vermare_lang', lang);
  } catch {
    // Storage disabled in private mode
  }

  document.querySelectorAll<HTMLElement>('[data-en][data-ru]').forEach((el) => {
    const val = el.dataset[lang];
    if (val !== undefined) {
      el.textContent = val;
    }
  });

  document.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>('[data-placeholder-en][data-placeholder-ru]').forEach((el) => {
    const val = lang === 'ru' ? el.dataset.placeholderRu : el.dataset.placeholderEn;
    if (val !== undefined) {
      el.placeholder = val;
    }
  });

  document.querySelectorAll<HTMLImageElement>('[data-alt-en][data-alt-ru]').forEach((el) => {
    const val = lang === 'ru' ? el.dataset.altRu : el.dataset.altEn;
    if (val !== undefined) {
      el.alt = val;
    }
  });

  document.querySelectorAll<HTMLButtonElement>('[data-set-lang]').forEach((btn) => {
    btn.setAttribute('aria-pressed', btn.dataset.setLang === lang ? 'true' : 'false');
  });

  listeners.forEach((fn) => fn(lang));
}

export function initI18n(): () => void {
  let saved: Lang = 'en';
  try {
    const raw = localStorage.getItem('vermare_lang');
    if (raw === 'ru' || raw === 'en') saved = raw;
  } catch {
    // Ignore storage errors
  }

  const handlers: Array<() => void> = [];
  document.querySelectorAll<HTMLButtonElement>('[data-set-lang]').forEach((btn) => {
    const onClick = () => {
      const target = btn.dataset.setLang === 'ru' ? 'ru' : 'en';
      applyLanguage(target);
    };
    btn.addEventListener('click', onClick);
    handlers.push(() => btn.removeEventListener('click', onClick));
  });

  applyLanguage(saved);

  return () => {
    handlers.forEach((off) => off());
  };
}
