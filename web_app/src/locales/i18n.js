import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import en from './en.json';
import km from './km.json';

const LANG_KEY = 'smartrobor_admin_lang';

function getInitialLanguage() {
  try {
    const saved = window.localStorage.getItem(LANG_KEY);
    if (saved === 'en' || saved === 'km') return saved;
  } catch {
    // ignore
  }
  return 'en';
}

i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    km: { translation: km },
  },
  lng: getInitialLanguage(),
  fallbackLng: 'en',
  interpolation: {
    escapeValue: false,
  },
});

export function setAppLanguage(lang) {
  const valid = lang === 'km' ? 'km' : 'en';
  i18n.changeLanguage(valid);
  if (typeof document !== 'undefined') {
    document.documentElement.lang = valid;
  }
  try {
    window.localStorage.setItem(LANG_KEY, valid);
  } catch {
    // ignore
  }
}

if (typeof document !== 'undefined') {
  document.documentElement.lang = i18n.language || 'en';
}

export default i18n;
