import { useTranslation } from 'react-i18next';
import { useAuth } from '../../store/AuthContext';

export function PageHeader({ title, subtitle, action = null }) {
  const { isDemo } = useAuth();
  const { t } = useTranslation();

  return (
    <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-[26px] font-bold tracking-[-0.02em] text-[#07143D] leading-tight">
            {title}
          </h1>
          {isDemo && (
            <span className="inline-flex items-center rounded-full bg-[#DCEEFF] px-2.5 py-0.5 text-[12px] font-semibold text-[#0057E7]">
              {t('demoData')}
            </span>
          )}
        </div>
        {subtitle && (
          <p className="mt-1 text-[14px] text-[#475569] leading-snug">{subtitle}</p>
        )}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
