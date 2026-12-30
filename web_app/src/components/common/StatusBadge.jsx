import { useTranslation } from 'react-i18next';

const STATUS_STYLES = {
  ACTIVE: { bg: 'bg-[#E6F2FF]', text: 'text-[#0057E7]', dot: 'bg-[#0057E7]' },
  SUSPENDED: { bg: 'bg-[#FEE2E2]', text: 'text-[#DC2626]', dot: 'bg-[#EF4444]' },
  DRAFT: { bg: 'bg-[#EEF2F6]', text: 'text-[#475569]', dot: 'bg-[#64748B]' },
  PLANNING: { bg: 'bg-[#E6F2FF]', text: 'text-[#0057E7]', dot: 'bg-[#0057E7]' },
  READY: { bg: 'bg-[#E0F5FC]', text: 'text-[#0284C7]', dot: 'bg-[#06B6D4]' },
  OPERATING: { bg: 'bg-[#E4F7EE]', text: 'text-[#0D9488]', dot: 'bg-[#10B981]' },
  PENDING: { bg: 'bg-[#E6F2FF]', text: 'text-[#0057E7]', dot: 'bg-[#0057E7]' },
  APPROVED: { bg: 'bg-[#E6F9EE]', text: 'text-[#16A34A]', dot: 'bg-[#16A34A]' },
  REJECTED: { bg: 'bg-[#FEE2E2]', text: 'text-[#DC2626]', dot: 'bg-[#EF4444]' },
  PUBLISHED: { bg: 'bg-[#E6F9EE]', text: 'text-[#16A34A]', dot: 'bg-[#16A34A]' },
  OFFERED: { bg: 'bg-[#E6F2FF]', text: 'text-[#0057E7]', dot: 'bg-[#0057E7]' },
  ACCEPTED: { bg: 'bg-[#E6F9EE]', text: 'text-[#16A34A]', dot: 'bg-[#16A34A]' },
  DECLINED: { bg: 'bg-[#FEE2E2]', text: 'text-[#DC2626]', dot: 'bg-[#EF4444]' },
  EXPIRED: { bg: 'bg-[#F1F5F9]', text: 'text-[#64748B]', dot: 'bg-[#64748B]' },
};

// Variant without dot (used in Dashboard Recent Projects)
const SOLID_PILL_STYLES = {
  PLANNING: 'bg-[#D6EBFF] text-[#0057E7]',
  READY: 'bg-[#CDEEFF] text-[#0284C7]',
  OPERATING: 'bg-[#CEF2FA] text-[#0284C7]',
  DRAFT: 'bg-[#DCEBFF] text-[#0A4DA8]',
};

export function StatusBadge({ status, showDot = true, compact = false, customLabel = null }) {
  const { t } = useTranslation();
  const key = String(status || '').toUpperCase();
  const label = customLabel || t(`status.${key}`, { defaultValue: status || '—' });

  if (!showDot && SOLID_PILL_STYLES[key]) {
    return (
      <span
        className={`inline-flex min-w-[84px] items-center justify-center rounded-md px-3 py-1 text-[12px] font-semibold ${SOLID_PILL_STYLES[key]}`}
      >
        {label}
      </span>
    );
  }

  const style = STATUS_STYLES[key] || {
    bg: 'bg-[#F1F5F9]',
    text: 'text-[#475569]',
    dot: 'bg-[#64748B]',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold ${style.bg} ${style.text} ${
        compact ? 'px-2.5 py-0.5 text-[12px]' : 'px-3 py-1 text-[12.5px]'
      }`}
    >
      {showDot && <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />}
      <span>{label}</span>
    </span>
  );
}
