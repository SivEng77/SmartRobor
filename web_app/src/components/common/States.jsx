import { Inbox, AlertCircle, RefreshCw } from 'lucide-react';

export function EmptyState({
  icon: Icon = Inbox,
  title = 'No matching records found',
  description = 'Try adjusting your search or filter criteria.',
  action = null,
}) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E6F2FF] text-[#0057E7]">
        <Icon className="h-6 w-6" />
      </div>
      <h3 className="mt-3.5 text-[15px] font-semibold text-[#07143D]">{title}</h3>
      <p className="mt-1 max-w-sm text-[13.5px] text-[#64748B]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({
  title = 'Unable to load data',
  message = 'An error occurred while contacting the SmartRobor API.',
  onRetry = null,
}) {
  return (
    <div className="sr-card flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FEE2E2] text-[#DC2626]">
        <AlertCircle className="h-6 w-6" />
      </div>
      <h3 className="mt-3.5 text-[16px] font-bold text-[#07143D]">{title}</h3>
      <p className="mt-1.5 max-w-md text-[13.5px] text-[#475569]">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="sr-btn-primary mt-5 inline-flex h-10 items-center gap-2 px-4 text-[13.5px] cursor-pointer"
        >
          <RefreshCw className="h-4 w-4" />
          Retry
        </button>
      )}
    </div>
  );
}

export function TableSkeleton({ rows = 6, cols = 6 }) {
  return (
    <div className="divide-y divide-[#EEF2F7] px-5 py-2">
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} className="grid gap-4 py-4" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}>
          {Array.from({ length: cols }).map((__, c) => (
            <div key={c} className="h-4 animate-pulse rounded-md bg-[#EBF2FA]" />
          ))}
        </div>
      ))}
    </div>
  );
}
