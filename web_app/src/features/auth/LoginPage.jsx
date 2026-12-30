import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Lock, Mail, AlertCircle, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import { SmartRoborLogo } from '../../components/common/SmartRoborLogo';
import { useAuth } from '../../store/AuthContext';
import { extractApiError } from '../../services/apiClient';

export function LoginPage() {
  const { login, isDemo, switchMode, sessionExpired } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = location.state?.from?.pathname || '/admin/dashboard';

  const [email, setEmail] = useState(isDemo ? 'admin@example.com' : '');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    if (!email.trim()) {
      setError('Email address is required.');
      return;
    }
    if (!isDemo && !password) {
      setError('Password is required in Live API mode.');
      return;
    }
    setSubmitting(true);
    try {
      await login({ email: email.trim(), password });
      toast.success('Welcome to SmartRobor Admin');
      navigate(from, { replace: true });
    } catch (err) {
      if (err?.code === 'FORBIDDEN_ROLE') {
        navigate('/admin/forbidden', { replace: true });
        return;
      }
      setError(extractApiError(err, 'Invalid credentials. Please try again.'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F7F9FC] px-4 py-10">
      <div className="w-full max-w-[430px] rounded-2xl border border-[#E2E8F0] bg-white p-8 shadow-sm">
        <div className="flex flex-col items-center text-center">
          <SmartRoborLogo />
          <h1 className="mt-5 text-[23px] font-bold tracking-tight text-[#07143D]">
            Admin Sign In
          </h1>
          <p className="mt-1 text-[13.5px] text-[#64748B]">
            Sign in with your SmartRobor administrator account.
          </p>
        </div>

        {/* Mode selector */}
        <div className="mt-5 grid grid-cols-2 rounded-xl border border-[#DCE4F0] bg-[#F8FAFC] p-1">
          <button
            type="button"
            onClick={() => {
              switchMode('demo');
              setEmail('admin@example.com');
              setError('');
            }}
            className={`rounded-lg py-2 text-[13px] font-semibold transition cursor-pointer ${
              isDemo ? 'bg-[#0057E7] text-white shadow-xs' : 'text-[#475569] hover:text-[#07143D]'
            }`}
          >
            Demo Mode
          </button>
          <button
            type="button"
            onClick={() => {
              switchMode('live');
              setError('');
            }}
            className={`rounded-lg py-2 text-[13px] font-semibold transition cursor-pointer ${
              !isDemo ? 'bg-[#0057E7] text-white shadow-xs' : 'text-[#475569] hover:text-[#07143D]'
            }`}
          >
            Live API Mode
          </button>
        </div>

        {sessionExpired && (
          <div className="mt-4 flex items-start gap-2 rounded-xl border border-[#FDE68A] bg-[#FEFCE8] px-3.5 py-2.5 text-[13px] text-[#92400E]">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>Your session has expired. Please sign in again.</span>
          </div>
        )}

        {error && (
          <div className="mt-4 flex items-start gap-2 rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-2.5 text-[13px] text-[#B91C1C]">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="login-email" className="block text-[13px] font-semibold text-[#07143D]">
              Email address
            </label>
            <div className="relative mt-1.5">
              <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
              <input
                id="login-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@example.com"
                autoComplete="email"
                className="sr-input h-10 w-full pl-9 pr-3 text-[14px]"
              />
            </div>
          </div>

          <div>
            <label htmlFor="login-password" className="block text-[13px] font-semibold text-[#07143D]">
              Password
            </label>
            <div className="relative mt-1.5">
              <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
              <input
                id="login-password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={isDemo ? 'Optional in Demo mode' : 'Enter your password'}
                autoComplete="current-password"
                className="sr-input h-10 w-full pl-9 pr-10 text-[14px]"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-[#64748B] hover:text-[#07143D] cursor-pointer"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="sr-btn-primary mt-2 h-11 w-full text-[14.5px] cursor-pointer disabled:opacity-60"
          >
            {submitting
              ? 'Signing in...'
              : isDemo
                ? 'Enter Demo Dashboard'
                : 'Sign in to SmartRobor'}
          </button>
        </form>

        <div className="mt-5 flex items-center gap-2 rounded-xl bg-[#F1F7FF] px-3.5 py-2.5 text-[12px] text-[#334155]">
          <ShieldCheck className="h-4 w-4 shrink-0 text-[#0057E7]" />
          <span>
            {isDemo
              ? 'Demo mode uses isolated Cambodian sample data and never touches your database.'
              : 'Live mode authenticates via Spring Boot JWT (/api/v1/auth/login) and requires ADMIN role.'}
          </span>
        </div>
      </div>
    </div>
  );
}
