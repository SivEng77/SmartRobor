/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { getStoredAppMode, setStoredAppMode } from '../config/env';
import { DEMO_ADMIN_USER } from '../mocks/demoData';
import { liveAdminApi } from '../services/adminApi';
import { getAuthToken, registerAuthHandlers, setAuthToken } from '../services/apiClient';
import { setAppLanguage } from '../locales/i18n';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [appMode, setAppModeState] = useState(() => getStoredAppMode());
  const [user, setUser] = useState(() => (getStoredAppMode() === 'demo' ? DEMO_ADMIN_USER : null));
  const [loading, setLoading] = useState(() => getStoredAppMode() === 'live' && Boolean(getAuthToken()));
  const [sessionExpired, setSessionExpired] = useState(false);

  const isDemo = appMode === 'demo';

  const loadLiveUser = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const profile = await liveAdminApi.getMe();
      setUser(profile);
      if (profile?.languagePreference) {
        setAppLanguage(profile.languagePreference);
      }
      setSessionExpired(false);
    } catch {
      setAuthToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isDemo) return;
    let active = true;
    const token = getAuthToken();
    if (!token) return;
    liveAdminApi
      .getMe()
      .then((profile) => {
        if (!active) return;
        setUser(profile);
        if (profile?.languagePreference) {
          setAppLanguage(profile.languagePreference);
        }
        setSessionExpired(false);
      })
      .catch(() => {
        if (!active) return;
        setAuthToken(null);
        setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [isDemo]);

  useEffect(() => {
    registerAuthHandlers({
      onUnauthorized: () => {
        if (!isDemo) {
          setAuthToken(null);
          setUser(null);
          setSessionExpired(true);
        }
      },
      onForbidden: () => {},
    });
  }, [isDemo]);

  const switchMode = useCallback((nextMode) => {
    const valid = setStoredAppMode(nextMode);
    setAppModeState(valid);
    if (valid === 'demo') {
      setUser(DEMO_ADMIN_USER);
      setSessionExpired(false);
      setLoading(false);
    } else {
      setUser(null);
    }
  }, []);

  const login = useCallback(
    async ({ email, password }) => {
      if (isDemo) {
        const demoProfile = {
          ...DEMO_ADMIN_USER,
          email: email?.trim() || DEMO_ADMIN_USER.email,
        };
        setUser(demoProfile);
        setSessionExpired(false);
        return demoProfile;
      }
      const auth = await liveAdminApi.login(email, password);
      if (auth?.user?.role !== 'ADMIN') {
        setAuthToken(null);
        const err = new Error('Administrator privileges are required to access SmartRobor Admin.');
        err.code = 'FORBIDDEN_ROLE';
        throw err;
      }
      setAuthToken(auth.accessToken);
      setUser(auth.user);
      if (auth.user?.languagePreference) {
        setAppLanguage(auth.user.languagePreference);
      }
      setSessionExpired(false);
      return auth.user;
    },
    [isDemo]
  );

  const logout = useCallback(() => {
    setAuthToken(null);
    setUser(null);
    setSessionExpired(false);
  }, []);

  const updateCurrentUser = useCallback((patch) => {
    setUser((prev) => (prev ? { ...prev, ...patch } : prev));
  }, []);

  const value = useMemo(
    () => ({
      appMode,
      isDemo,
      user,
      isAuthenticated: Boolean(user),
      isAdmin: user?.role === 'ADMIN',
      loading,
      sessionExpired,
      switchMode,
      login,
      logout,
      updateCurrentUser,
      refreshUser: loadLiveUser,
    }),
    [appMode, isDemo, user, loading, sessionExpired, switchMode, login, logout, updateCurrentUser, loadLiveUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
