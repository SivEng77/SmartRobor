import { ChevronLeft, ChevronRight } from 'lucide-react';
import { formatNumber } from '../../utils/formatters';

function buildPageList(current, total) {
  if (total <= 5) {
    return Array.from({ length: total }, (_, i) => i + 1);
  }
  const pages = [];
  if (current <= 3) {
    pages.push(1, 2, 3, '...', total);
  } else if (current >= total - 2) {
    pages.push(1, '...', total - 2, total - 1, total);
  } else {
    pages.push(1, '...', current - 1, current, current + 1, '...', total);
  }
  return pages;
}

export function Pagination({
  page,
  pageSize,
  totalItems,
  displayedCount = null,
  unit = 'items',
  compactLabel = false,
  onPageChange,
}) {
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(1, page), totalPages);
  const from = totalItems === 0 ? 0 : (safePage - 1) * pageSize + 1;
  const to =
    totalItems === 0
      ? 0
      : displayedCount !== null
        ? Math.min(from + displayedCount - 1, totalItems)
        : Math.min(safePage * pageSize, totalItems);

  const pages = buildPageList(safePage, totalPages);

  return (
    <div className="flex flex-col gap-3 border-t border-[#EEF2F7] px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-[13px] text-[#475569] tabular-nums">
        {compactLabel
          ? `${from}–${to} of ${formatNumber(totalItems)} ${unit}`
          : `Showing ${from}–${to} of ${formatNumber(totalItems)} ${unit}`}
      </p>

      <nav className="flex items-center gap-1.5" aria-label="Pagination">
        <button
          type="button"
          onClick={() => onPageChange(Math.max(1, safePage - 1))}
          disabled={safePage <= 1}
          aria-label="Previous page"
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#E2E8F0] bg-white text-[#475569] transition hover:bg-[#F8FAFC] disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
        >
          <ChevronLeft className="h-4 w-4" />
        </button>

        {pages.map((item, idx) =>
          item === '...' ? (
            <span
              key={`ellipsis-${idx}`}
              className="flex h-8 w-7 items-center justify-center text-[13px] text-[#64748B]"
            >
              …
            </span>
          ) : (
            <button
              key={item}
              type="button"
              onClick={() => onPageChange(item)}
              aria-current={item === safePage ? 'page' : undefined}
              className={`flex h-8 min-w-8 items-center justify-center rounded-lg px-2 text-[13px] font-semibold transition cursor-pointer tabular-nums ${
                item === safePage
                  ? 'bg-[#0057E7] text-white shadow-xs'
                  : 'border border-[#E2E8F0] bg-white text-[#0F172A] hover:bg-[#F1F7FF] hover:border-[#BFD9FF]'
              }`}
            >
              {item}
            </button>
          )
        )}

        <button
          type="button"
          onClick={() => onPageChange(Math.min(totalPages, safePage + 1))}
          disabled={safePage >= totalPages}
          aria-label="Next page"
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#E2E8F0] bg-white text-[#475569] transition hover:bg-[#F8FAFC] disabled:cursor-not-allowed disabled:opacity-45 cursor-pointer"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      </nav>
    </div>
  );
}
