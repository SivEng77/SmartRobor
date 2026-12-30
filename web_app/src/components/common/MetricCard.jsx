import { ArrowUp, ArrowDown } from 'lucide-react';
import { SparklineChart } from '../charts/SparklineChart';

export function MetricCard({
  icon: Icon,
  label,
  value,
  trailingIcon: TrailingIcon = null,
  onClick = null,
  active = false,
}) {
  const Component = onClick ? 'button' : 'div';
  return (
    <Component
      type={onClick ? 'button' : undefined}
      onClick={onClick || undefined}
      className={`sr-card flex items-center justify-between gap-3 px-4 py-4 text-left transition-all ${
        onClick ? 'cursor-pointer hover:border-[#BDD8FF] hover:shadow-sm' : ''
      } ${active ? 'border-[#0057E7] ring-2 ring-[#0057E7]/15' : ''}`}
    >
      <div className="flex items-center gap-3.5 min-w-0">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#E6F2FF] text-[#0057E7]">
          {Icon && <Icon className="h-[22px] w-[22px]" strokeWidth={1.9} />}
        </div>
        <div className="min-w-0">
          <p className="truncate text-[13px] font-medium text-[#334155]">{label}</p>
          <p className="mt-0.5 text-[27px] font-bold tracking-[-0.02em] text-[#07143D] leading-tight tabular-nums">
            {value}
          </p>
        </div>
      </div>
      {TrailingIcon && (
        <div className="hidden sm:flex shrink-0 text-[#0057E7]/85 pr-1">
          <TrailingIcon className="h-6 w-6" strokeWidth={1.7} />
        </div>
      )}
    </Component>
  );
}

export function DashboardMetricCard({
  icon: Icon,
  label,
  value,
  changePercent,
  comparisonLabel,
  sparklineData,
  iconBg = 'from-[#0066F5] to-[#0050D8]',
  positive = true,
}) {
  return (
    <div className="sr-card flex flex-col justify-between gap-3 px-4 py-4">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-3 min-w-0">
          <div
            className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br ${iconBg} text-white shadow-xs`}
          >
            {Icon && <Icon className="h-5 w-5" strokeWidth={2} />}
          </div>
          <div className="min-w-0">
            <p className="truncate text-[13px] font-medium text-[#334155]">{label}</p>
            <p className="text-[26px] font-bold tracking-[-0.02em] text-[#07143D] leading-tight tabular-nums">
              {value}
            </p>
          </div>
        </div>
        <div className="w-[74px] h-[38px] shrink-0 pt-1">
          <SparklineChart data={sparklineData} />
        </div>
      </div>

      <div className="flex items-center gap-1.5 text-[12px]">
        <span
          className={`inline-flex items-center gap-0.5 font-semibold ${
            positive ? 'text-[#0057E7]' : 'text-[#DC2626]'
          }`}
        >
          {positive ? (
            <ArrowUp className="h-3.5 w-3.5" strokeWidth={2.5} />
          ) : (
            <ArrowDown className="h-3.5 w-3.5" strokeWidth={2.5} />
          )}
          {changePercent}
        </span>
        <span className="truncate text-[#64748B]">{comparisonLabel}</span>
      </div>
    </div>
  );
}
