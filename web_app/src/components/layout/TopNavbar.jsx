import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Search,
  Calendar,
  Bell,
  ChevronDown,
  Menu,
  Settings,
  LogOut,
  CheckCheck,
  Database,
  Globe,
  RotateCcw,
} from 'lucide-react';
import { toast } from 'sonner';
import { useApp } from '../../store/AppContext';
import { useAuth } from '../../store/AuthContext';
import { Avatar } from '../common/Avatar';
import { setAppLanguage } from '../../locales/i18n';

export function TopNavbar() {
  const {
    setMobileMenuOpen,
    setSearchOpen,
    currentDateRange,
    dateRanges,
    dateRangeId,
    setDateRangeId,
    notifications,
    unreadNotificationCount,
    markAllNotificationsRead,
    markNotificationRead,
    resetDemoData,
  } = useApp();
  const { user, isDemo, switchMode, logout } = useAuth();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();

  const [dateOpen, setDateOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  const dateRef = useRef(null);
  const notifRef = useRef(null);
  const profileRef = useRef(null);

  useEffect(() => {
    function handleOutside(e) {
      if (dateRef.current && !dateRef.current.contains(e.target)) setDateOpen(false);
      if (notifRef.current && !notifRef.current.contains(e.target)) setNotifOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target)) setProfileOpen(false);
    }
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  function handleModeToggle() {
    const next = isDemo ? 'live' : 'demo';
    switchMode(next);
    setProfileOpen(false);
    toast.info(next === 'live' ? 'Switched to Live API mode' : 'Switched to Demo data mode');
    if (next === 'live') {
      navigate('/admin/login');
    } else {
      navigate('/admin/dashboard');
    }
  }

  function handleSignOut() {
    logout();
    setProfileOpen(false);
    toast.success('Signed out');
    navigate('/admin/login', { replace: true });
  }

  const displayName = user?.fullName || (isDemo ? 'Namchheav Ron' : 'Administrator');
  const visibleNotifications = isDemo ? notifications : [];
  const visibleUnreadCount = isDemo ? unreadNotificationCount : 0;

  return (
    <header className="no-print sticky top-0 z-20 flex h-16 items-center justify-between gap-2 border-b border-[#E8EEF6] bg-white px-3 sm:gap-3 sm:px-6">
      {/* Left: Mobile menu button + Global search */}
      <div className="flex flex-1 items-center gap-2 sm:gap-3 min-w-0">
        <button
          type="button"
          onClick={() => setMobileMenuOpen(true)}
          aria-label="Open navigation menu"
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-[#E2E8F0] text-[#07143D] hover:bg-[#F8FAFC] lg:hidden cursor-pointer"
        >
          <Menu className="h-5 w-5" />
        </button>

        <button
          type="button"
          onClick={() => setSearchOpen(true)}
          className="flex h-9 sm:h-10 w-full max-w-[175px] sm:max-w-[360px] min-w-0 items-center justify-between gap-2 rounded-[10px] border border-[#DCE4F0] bg-[#FAFBFD] px-2.5 sm:px-3 text-left text-[13px] sm:text-[13.5px] text-[#64748B] transition hover:border-[#BFD5F5] hover:bg-white cursor-pointer"
          aria-label="Search SmartRobor"
        >
          <span className="flex items-center gap-2 min-w-0 truncate">
            <Search className="h-4 w-4 shrink-0 text-[#475569]" />
            <span className="truncate">{t('header.searchPlaceholder')}</span>
          </span>
          <kbd className="hidden sm:inline-flex shrink-0 items-center gap-0.5 rounded-md border border-[#E2E8F0] bg-white px-1.5 py-0.5 font-sans text-[11px] font-semibold text-[#475569]">
            ⌘ K
          </kbd>
        </button>
      </div>

      {/* Right controls */}
      <div className="flex shrink-0 items-center gap-1.5 sm:gap-3">
        {/* Date range selector */}
        <div className="relative" ref={dateRef}>
          <button
            type="button"
            onClick={() => setDateOpen((v) => !v)}
            aria-expanded={dateOpen}
            className="flex h-9 sm:h-10 items-center gap-1.5 sm:gap-2 rounded-[10px] border border-[#DCE4F0] bg-white px-2 sm:px-3 text-[13px] font-medium text-[#07143D] transition hover:bg-[#F8FBFF] cursor-pointer"
          >
            <Calendar className="h-4 w-4 text-[#07143D]" />
            <span className="hidden md:inline whitespace-nowrap">{currentDateRange.label}</span>
            <ChevronDown className="hidden sm:block h-3.5 w-3.5 text-[#475569]" />
          </button>

          {dateOpen && (
            <div className="absolute right-0 z-40 mt-2 w-60 rounded-xl border border-[#E2E8F0] bg-white p-1.5 shadow-lg">
              {dateRanges.map((range) => (
                <button
                  key={range.id}
                  type="button"
                  onClick={() => {
                    setDateRangeId(range.id);
                    setDateOpen(false);
                    toast.success(`Date range updated: ${range.label}`);
                  }}
                  className={`flex w-full flex-col rounded-lg px-3 py-2 text-left transition cursor-pointer ${
                    range.id === dateRangeId
                      ? 'bg-[#E6F2FF] text-[#0057E7]'
                      : 'text-[#0F172A] hover:bg-[#F8FAFC]'
                  }`}
                >
                  <span className="text-[13px] font-semibold">{range.label}</span>
                  <span className="text-[11.5px] text-[#64748B]">{range.prevLabel}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="hidden h-6 w-px bg-[#E5EBF5] sm:block" />

        {/* Notification bell */}
        <div className="relative" ref={notifRef}>
          <button
            type="button"
            onClick={() => setNotifOpen((v) => !v)}
            aria-label={t('header.notifications')}
            aria-expanded={notifOpen}
            className="relative flex h-9 w-9 items-center justify-center rounded-lg text-[#07143D] transition hover:bg-[#F1F7FF] cursor-pointer"
          >
            <Bell className="h-[19px] w-[19px]" strokeWidth={1.9} />
            {visibleUnreadCount > 0 && (
              <span
                className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-[#0057E7] ring-2 ring-white"
                aria-label={`${visibleUnreadCount} unread notifications`}
              />
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 z-40 mt-2 w-80 max-w-[90vw] overflow-hidden rounded-2xl border border-[#E2E8F0] bg-white shadow-xl">
              <div className="flex items-center justify-between border-b border-[#EEF2F7] px-4 py-3">
                <span className="text-[14px] font-bold text-[#07143D]">
                  {t('header.notifications')}
                </span>
                {visibleUnreadCount > 0 && (
                  <button
                    type="button"
                    onClick={markAllNotificationsRead}
                    className="inline-flex items-center gap-1 text-[12px] font-semibold text-[#0057E7] hover:underline cursor-pointer"
                  >
                    <CheckCheck className="h-3.5 w-3.5" />
                    {t('header.markAllRead')}
                  </button>
                )}
              </div>
              <div className="max-h-72 divide-y divide-[#EEF2F7] overflow-y-auto">
                {visibleNotifications.length === 0 ? (
                  <p className="px-4 py-8 text-center text-[13px] text-[#64748B]">
                    No new notifications.
                  </p>
                ) : (
                  visibleNotifications.map((n) => (
                    <button
                      key={n.id}
                      type="button"
                      onClick={() => {
                        markNotificationRead(n.id);
                        setNotifOpen(false);
                        navigate(n.link);
                      }}
                      className={`flex w-full items-start gap-2.5 px-4 py-3 text-left transition hover:bg-[#F8FBFF] cursor-pointer ${
                        !n.read ? 'bg-[#F5FAFF]' : ''
                      }`}
                    >
                      <span
                        className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                          !n.read ? 'bg-[#0057E7]' : 'bg-transparent'
                        }`}
                      />
                      <div className="min-w-0">
                        <p className="text-[13px] font-semibold text-[#07143D] leading-snug">
                          {n.title}
                        </p>
                        <p className="mt-0.5 text-[12px] text-[#64748B] line-clamp-2">
                          {n.description}
                        </p>
                        <p className="mt-1 text-[11px] font-medium text-[#94A3B8]">{n.time}</p>
                      </div>
                    </button>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Admin profile dropdown */}
        <div className="relative" ref={profileRef}>
          <button
            type="button"
            onClick={() => setProfileOpen((v) => !v)}
            aria-expanded={profileOpen}
            className="flex items-center gap-2.5 rounded-xl py-1 pl-1 pr-2 transition hover:bg-[#F5F9FF] cursor-pointer"
          >
            <Avatar name={displayName} size="md" variant="solid" />
            <div className="hidden text-left sm:block">
              <p className="text-[13.5px] font-bold leading-tight text-[#07143D]">{displayName}</p>
              <p className="text-[11.5px] font-medium text-[#64748B]">
                {t('header.administrator')}
              </p>
            </div>
            <ChevronDown className="hidden h-3.5 w-3.5 text-[#475569] sm:block" />
          </button>

          {profileOpen && (
            <div className="absolute right-0 z-40 mt-2 w-60 rounded-xl border border-[#E2E8F0] bg-white p-1.5 shadow-xl">
              <div className="border-b border-[#EEF2F7] px-3 py-2.5">
                <p className="text-[13.5px] font-bold text-[#07143D]">{displayName}</p>
                <p className="truncate text-[12px] text-[#64748B]">{user?.email}</p>
                <span
                  className={`mt-1.5 inline-flex items-center rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                    isDemo
                      ? 'bg-[#DCEEFF] text-[#0057E7]'
                      : 'bg-[#E6F9EE] text-[#16A34A]'
                  }`}
                >
                  {isDemo ? t('demoData') : t('liveData')}
                </span>
              </div>

              <div className="py-1">
                <button
                  type="button"
                  onClick={() => {
                    setProfileOpen(false);
                    navigate('/admin/settings');
                  }}
                  className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-[#0F172A] hover:bg-[#F1F7FF] cursor-pointer"
                >
                  <Settings className="h-4 w-4 text-[#0057E7]" />
                  {t('header.profileSettings')}
                </button>

                <button
                  type="button"
                  onClick={() => {
                    const nextLang = i18n.language === 'km' ? 'en' : 'km';
                    setAppLanguage(nextLang);
                    setProfileOpen(false);
                    toast.success(
                      nextLang === 'km' ? 'បានប្តូរភាសាទៅជា ខ្មែរ' : 'Language switched to English'
                    );
                  }}
                  className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-[#0F172A] hover:bg-[#F1F7FF] cursor-pointer"
                >
                  <Globe className="h-4 w-4 text-[#0057E7]" />
                  {i18n.language === 'km' ? 'Switch to English' : 'ប្តូរទៅភាសាខ្មែរ (Khmer)'}
                </button>

                <button
                  type="button"
                  onClick={handleModeToggle}
                  className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-[#0F172A] hover:bg-[#F1F7FF] cursor-pointer"
                >
                  <Database className="h-4 w-4 text-[#0057E7]" />
                  {isDemo ? t('header.switchToLive') : t('header.switchToDemo')}
                </button>

                {isDemo && (
                  <button
                    type="button"
                    onClick={() => {
                      resetDemoData();
                      setProfileOpen(false);
                      toast.success('Synthetic demo data reset to reference state');
                    }}
                    className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-[#0F172A] hover:bg-[#F1F7FF] cursor-pointer"
                  >
                    <RotateCcw className="h-4 w-4 text-[#0057E7]" />
                    Reset demo data
                  </button>
                )}
              </div>

              <div className="border-t border-[#EEF2F7] pt-1">
                <button
                  type="button"
                  onClick={handleSignOut}
                  className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] font-medium text-[#DC2626] hover:bg-[#FEF2F2] cursor-pointer"
                >
                  <LogOut className="h-4 w-4" />
                  {t('nav.signOut')}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
