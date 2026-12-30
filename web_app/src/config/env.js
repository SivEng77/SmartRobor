const STORAGE_MODE_KEY = 'smartrobor_admin_mode';

export function getApiBaseUrl() {
  const configured = import.meta.env.VITE_API_BASE_URL;
  if (configured && typeof configured === 'string' && configured.trim().length > 0) {
    return configured.trim().replace(/\/+$/, '');
  }
  return 'http://localhost:8080';
}

export function getDefaultAppMode() {
  const envMode = (import.meta.env.VITE_APP_MODE || 'demo').toLowerCase().trim();
  return envMode === 'live' ? 'live' : 'demo';
}

export function getStoredAppMode() {
  try {
    const stored = window.localStorage.getItem(STORAGE_MODE_KEY);
    if (stored === 'demo' || stored === 'live') {
      return stored;
    }
  } catch {
    // Ignore storage read errors in private browsing contexts
  }
  return getDefaultAppMode();
}

export function setStoredAppMode(mode) {
  const valid = mode === 'live' ? 'live' : 'demo';
  try {
    window.localStorage.setItem(STORAGE_MODE_KEY, valid);
  } catch {
    // Ignore storage write errors
  }
  return valid;
}
