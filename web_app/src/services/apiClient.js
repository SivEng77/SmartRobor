import axios from 'axios';
import { getApiBaseUrl } from '../config/env';

const TOKEN_STORAGE_KEY = 'smartrobor_admin_token';

export function getAuthToken() {
  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export function setAuthToken(token) {
  try {
    if (token) {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

export const apiClient = axios.create({
  baseURL: getApiBaseUrl(),
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = getAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let unauthorizedHandler = null;
let forbiddenHandler = null;

export function registerAuthHandlers({ onUnauthorized, onForbidden }) {
  unauthorizedHandler = onUnauthorized;
  forbiddenHandler = onForbidden;
}

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status;
    const url = error?.config?.url || '';
    const isAuthEndpoint = url.includes('/api/v1/auth/login') || url.includes('/api/v1/auth/register');
    if (status === 401 && !isAuthEndpoint && unauthorizedHandler) {
      unauthorizedHandler(error);
    } else if (status === 403 && !isAuthEndpoint && forbiddenHandler) {
      forbiddenHandler(error);
    }
    return Promise.reject(error);
  }
);

export function extractApiError(error, fallback = 'Request failed. Please try again.') {
  if (error?.response?.data?.message) {
    return error.response.data.message;
  }
  if (error?.response?.data?.fieldErrors) {
    const first = Object.values(error.response.data.fieldErrors)[0];
    if (first) return String(first);
  }
  if (error?.code === 'ERR_NETWORK') {
    return 'Unable to connect to the SmartRobor backend API. Verify the Spring Boot server is running.';
  }
  return error?.message || fallback;
}
