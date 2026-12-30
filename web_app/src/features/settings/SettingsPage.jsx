import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { User, Shield, KeyRound, Lock, Eye, EyeOff } from 'lucide-react';
import { toast } from 'sonner';
import { PageHeader } from '../../components/common/PageHeader';
import { Avatar } from '../../components/common/Avatar';
import { Modal } from '../../components/common/Modal';
import { useAuth } from '../../store/AuthContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import { setAppLanguage } from '../../locales/i18n';

export function SettingsPage() {
  const { user, isDemo } = useAuth();
  return <SettingsPageForm key={`${isDemo ? 'demo' : 'live'}-${user?.id || 'none'}`} />;
}

function SettingsPageForm() {
  const { user, isDemo, updateCurrentUser } = useAuth();
  const { t, i18n } = useTranslation();

  const [fullName, setFullName] = useState(user?.fullName || '');
  const [email, setEmail] = useState(user?.email || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [language, setLanguage] = useState(
    user?.languagePreference || (i18n.language === 'km' ? 'km' : 'en')
  );

  // Change Password modal state
  const [pwOpen, setPwOpen] = useState(false);
  const [pwForm, setPwForm] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  });
  const [showPw, setShowPw] = useState({ current: false, next: false, confirm: false });
  const [pwError, setPwError] = useState('');

  const profileMutation = useMutation({
    mutationFn: (payload) => liveAdminApi.updateProfile(payload),
    onSuccess: (updated) => {
      updateCurrentUser(updated);
      setAppLanguage(updated.languagePreference || language);
      toast.success('Profile settings saved');
    },
    onError: (err) => toast.error(extractApiError(err)),
  });

  const passwordMutation = useMutation({
    mutationFn: (payload) => liveAdminApi.changePassword(payload),
    onSuccess: () => {
      toast.success('Password updated successfully');
      setPwOpen(false);
      setPwForm({ currentPassword: '', newPassword: '', confirmPassword: '' });
    },
    onError: (err) => setPwError(extractApiError(err)),
  });

  function handleLanguageSelect(nextLang) {
    setLanguage(nextLang);
    setAppLanguage(nextLang);
  }

  function handleCancel() {
    if (user) {
      setFullName(user.fullName || '');
      setEmail(user.email || '');
      setPhone(user.phone || '');
      const origLang = user.languagePreference || 'en';
      setLanguage(origLang);
      setAppLanguage(origLang);
    }
    toast.info('Changes discarded');
  }

  function handleSaveProfile(e) {
    e.preventDefault();
    if (!fullName.trim()) {
      toast.error('Full name cannot be empty.');
      return;
    }
    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      toast.error('Please enter a valid email address.');
      return;
    }

    if (isDemo) {
      updateCurrentUser({
        fullName: fullName.trim(),
        email: email.trim(),
        phone: phone.trim(),
        languagePreference: language,
      });
      setAppLanguage(language);
      toast.success('Profile details updated');
      return;
    }

    profileMutation.mutate({
      fullName: fullName.trim(),
      phone: phone.trim() || null,
      languagePreference: language,
    });
  }

  function handlePasswordSubmit(e) {
    e.preventDefault();
    setPwError('');

    if (!pwForm.currentPassword) {
      setPwError('Current password is required.');
      return;
    }
    if (pwForm.newPassword.length < 8) {
      setPwError('New password must be at least 8 characters long.');
      return;
    }
    if (pwForm.newPassword !== pwForm.confirmPassword) {
      setPwError('New password and confirmation do not match.');
      return;
    }

    if (isDemo) {
      toast.success('Password updated (Demo mode)');
      setPwOpen(false);
      setPwForm({ currentPassword: '', newPassword: '', confirmPassword: '' });
      return;
    }

    passwordMutation.mutate({
      currentPassword: pwForm.currentPassword,
      newPassword: pwForm.newPassword,
    });
  }

  return (
    <div>
      <PageHeader title={t('settings.title')} subtitle={t('settings.subtitle')} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.22fr_1fr] items-start">
        {/* LEFT PANEL — PROFILE DETAILS */}
        <section className="sr-card p-6">
          <div className="flex items-center gap-3.5">
            <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E6F2FF] text-[#0057E7]">
              <User className="h-5 w-5" strokeWidth={2} />
            </div>
            <h2 className="text-[20px] font-bold tracking-[-0.01em] text-[#07143D]">
              {t('settings.profileDetails')}
            </h2>
          </div>

          <div className="mt-5 flex items-center gap-4">
            <Avatar name={fullName || 'NR'} size="xl" variant="solid" />
            <div>
              <p className="text-[17px] font-bold text-[#07143D] leading-snug">
                {fullName || (isDemo ? 'Namchheav Ron' : 'Administrator')}
              </p>
              <p className="text-[13.5px] text-[#475569]">{t('header.administrator')}</p>
            </div>
          </div>

          <form onSubmit={handleSaveProfile} className="mt-6 space-y-4">
            <div>
              <label
                htmlFor="settings-fullname"
                className="block text-[13.5px] font-bold text-[#07143D]"
              >
                {t('settings.fullName')}
              </label>
              <input
                id="settings-fullname"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="sr-input mt-1.5 h-10 w-full px-3.5 text-[14px]"
              />
            </div>

            <div>
              <label
                htmlFor="settings-email"
                className="block text-[13.5px] font-bold text-[#07143D]"
              >
                {t('settings.emailAddress')}
              </label>
              <input
                id="settings-email"
                type="email"
                value={email}
                disabled={!isDemo}
                onChange={(e) => setEmail(e.target.value)}
                className="sr-input mt-1.5 h-10 w-full px-3.5 text-[14px] disabled:bg-[#F8FAFC] disabled:text-[#64748B]"
              />
            </div>

            <div>
              <label
                htmlFor="settings-phone"
                className="block text-[13.5px] font-bold text-[#07143D]"
              >
                {t('settings.phone')}
              </label>
              <input
                id="settings-phone"
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="sr-input mt-1.5 h-10 w-full px-3.5 text-[14px]"
              />
            </div>

            <div>
              <span className="block text-[13.5px] font-bold text-[#07143D]">
                {t('settings.preferredLanguage')}
              </span>
              <div
                className="mt-1.5 grid grid-cols-2 overflow-hidden rounded-[10px] border border-[#D4DFEC] bg-white"
                role="group"
                aria-label="Preferred language"
              >
                <button
                  type="button"
                  onClick={() => handleLanguageSelect('en')}
                  aria-pressed={language === 'en'}
                  className={`h-10 text-[14px] font-semibold transition cursor-pointer ${
                    language === 'en'
                      ? 'bg-[#0057E7] text-white'
                      : 'bg-white text-[#07143D] hover:bg-[#F5F9FF]'
                  }`}
                >
                  {t('settings.english')}
                </button>
                <button
                  type="button"
                  onClick={() => handleLanguageSelect('km')}
                  aria-pressed={language === 'km'}
                  className={`h-10 text-[14px] font-semibold transition cursor-pointer ${
                    language === 'km'
                      ? 'bg-[#0057E7] text-white'
                      : 'bg-white text-[#07143D] hover:bg-[#F5F9FF]'
                  }`}
                >
                  {t('settings.khmer')}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between gap-3 pt-4 border-t border-[#EEF2F7]">
              <button
                type="button"
                onClick={handleCancel}
                className="sr-btn-outline h-10 px-5 text-[14px] cursor-pointer"
              >
                {t('common.cancel')}
              </button>
              <button
                type="submit"
                disabled={profileMutation.isPending}
                className="sr-btn-primary h-10 px-6 text-[14px] cursor-pointer disabled:opacity-60"
              >
                {profileMutation.isPending ? 'Saving...' : t('common.saveChanges')}
              </button>
            </div>
          </form>
        </section>

        {/* RIGHT COLUMN — ACCOUNT & SECURITY */}
        <div className="space-y-5">
          {/* Account card */}
          <section className="sr-card p-6">
            <div className="flex items-center gap-3.5">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E6F2FF] text-[#0057E7]">
                <Shield className="h-5 w-5" strokeWidth={2} />
              </div>
              <h2 className="text-[20px] font-bold tracking-[-0.01em] text-[#07143D]">
                {t('settings.account')}
              </h2>
            </div>

            <div className="mt-5 divide-y divide-[#EEF2F7]">
              <div className="grid grid-cols-[130px_1fr] items-center py-3.5">
                <span className="text-[14px] font-bold text-[#07143D]">{t('settings.role')}</span>
                <span className="inline-flex items-center gap-2 text-[14.5px] font-medium text-[#0F172A]">
                  Admin
                  <Lock className="h-4 w-4 text-[#64748B]" aria-label="Read-only" />
                </span>
              </div>

              <div className="grid grid-cols-[130px_1fr] items-center py-3.5">
                <span className="text-[14px] font-bold text-[#07143D]">{t('settings.status')}</span>
                <div>
                  <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E6F9EE] px-3.5 py-1 text-[13px] font-semibold text-[#16A34A]">
                    <span className="h-2 w-2 rounded-full bg-[#16A34A]" />
                    Active
                  </span>
                </div>
              </div>
            </div>
          </section>

          {/* Security card */}
          <section className="sr-card p-6">
            <div className="flex items-center gap-3.5">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#E6F2FF] text-[#0057E7]">
                <KeyRound className="h-5 w-5" strokeWidth={2} />
              </div>
              <h2 className="text-[20px] font-bold tracking-[-0.01em] text-[#07143D]">
                {t('settings.security')}
              </h2>
            </div>

            <div className="mt-5 border-b border-[#EEF2F7] pb-4 grid grid-cols-[130px_1fr] items-center">
              <span className="text-[14px] font-bold text-[#07143D]">{t('settings.password')}</span>
              <span className="tracking-[0.22em] text-[15px] font-bold text-[#07143D] select-none">
                ••••••••
              </span>
            </div>

            <div className="mt-4">
              <button
                type="button"
                onClick={() => {
                  setPwError('');
                  setPwOpen(true);
                }}
                className="sr-btn-outline h-10 px-4 text-[14px] cursor-pointer"
              >
                {t('settings.changePassword')}
              </button>
            </div>
          </section>
        </div>
      </div>

      {/* Change Password Modal */}
      <Modal
        open={pwOpen}
        onClose={() => setPwOpen(false)}
        title={t('settings.changePassword')}
        subtitle="Use a strong password with at least 8 characters."
        maxWidth="max-w-md"
        footer={
          <>
            <button
              type="button"
              onClick={() => setPwOpen(false)}
              className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
            >
              {t('common.cancel')}
            </button>
            <button
              type="submit"
              form="change-pw-form"
              disabled={passwordMutation.isPending}
              className="sr-btn-primary h-9 px-4 text-[13.5px] cursor-pointer disabled:opacity-60"
            >
              {passwordMutation.isPending ? 'Saving...' : t('common.save')}
            </button>
          </>
        }
      >
        <form id="change-pw-form" onSubmit={handlePasswordSubmit} className="space-y-4">
          {pwError && (
            <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-2.5 text-[13px] text-[#B91C1C]">
              {pwError}
            </div>
          )}

          {[
            { key: 'currentPassword', label: 'Current password', showKey: 'current' },
            { key: 'newPassword', label: 'New password', showKey: 'next' },
            { key: 'confirmPassword', label: 'Confirm new password', showKey: 'confirm' },
          ].map((field) => (
            <div key={field.key}>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                {field.label}
              </label>
              <div className="relative mt-1.5">
                <input
                  type={showPw[field.showKey] ? 'text' : 'password'}
                  value={pwForm[field.key]}
                  onChange={(e) =>
                    setPwForm((prev) => ({ ...prev, [field.key]: e.target.value }))
                  }
                  className="sr-input h-10 w-full pl-3.5 pr-10 text-[14px]"
                />
                <button
                  type="button"
                  onClick={() =>
                    setShowPw((prev) => ({ ...prev, [field.showKey]: !prev[field.showKey] }))
                  }
                  aria-label={`Toggle ${field.label} visibility`}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-[#64748B] hover:text-[#07143D] cursor-pointer"
                >
                  {showPw[field.showKey] ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>
          ))}
        </form>
      </Modal>
    </div>
  );
}
