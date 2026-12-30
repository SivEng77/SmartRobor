import { Link } from 'react-router-dom';
import { ShieldAlert, Lock, FileQuestion } from 'lucide-react';
import { SmartRoborLogo } from '../../components/common/SmartRoborLogo';

function StatusScreen({ icon: Icon, code, title, description, ctaLabel, ctaTo }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-[#F7F9FC] px-4 py-10 text-center">
      <SmartRoborLogo />
      <div className="mt-8 w-full max-w-md rounded-2xl border border-[#E2E8F0] bg-white p-8 shadow-xs">
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-[#E6F2FF] text-[#0057E7]">
          <Icon className="h-7 w-7" />
        </div>
        <p className="mt-4 text-[13px] font-bold uppercase tracking-wider text-[#0057E7]">{code}</p>
        <h1 className="mt-1 text-[22px] font-bold text-[#07143D]">{title}</h1>
        <p className="mt-2 text-[14px] text-[#475569]">{description}</p>
        <Link
          to={ctaTo}
          className="sr-btn-primary mt-6 inline-flex h-10 items-center justify-center px-5 text-[14px]"
        >
          {ctaLabel}
        </Link>
      </div>
    </div>
  );
}

export function UnauthorizedPage() {
  return (
    <StatusScreen
      icon={Lock}
      code="401 Unauthorized"
      title="Authentication required"
      description="Please sign in with an authorized SmartRobor administrator account to view this page."
      ctaLabel="Go to Sign In"
      ctaTo="/admin/login"
    />
  );
}

export function ForbiddenPage() {
  return (
    <StatusScreen
      icon={ShieldAlert}
      code="403 Forbidden"
      title="Administrator access required"
      description="Your account does not have ADMIN privileges to access the SmartRobor Admin Dashboard."
      ctaLabel="Back to Sign In"
      ctaTo="/admin/login"
    />
  );
}

export function NotFoundPage() {
  return (
    <StatusScreen
      icon={FileQuestion}
      code="404 Not Found"
      title="Page not found"
      description="The admin route you requested does not exist or may have been moved."
      ctaLabel="Return to Dashboard"
      ctaTo="/admin/dashboard"
    />
  );
}
