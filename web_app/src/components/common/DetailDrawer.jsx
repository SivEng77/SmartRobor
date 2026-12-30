import { useEffect } from 'react';
import { X } from 'lucide-react';

export function DetailDrawer({ open, onClose, title, subtitle = null, badge = null, width = 'max-w-xl', children, footer = null }) {
  useEffect(() => {
    if (!open) return undefined;
    function onKey(e) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-[#07143D]/35 backdrop-blur-[1px]"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="sr-drawer-title"
    >
      <div className={`flex h-full w-full ${width} flex-col border-l border-[#E2E8F0] bg-white shadow-2xl`}>
        <div className="flex items-start justify-between gap-3 border-b border-[#EEF2F7] px-6 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 id="sr-drawer-title" className="truncate text-[19px] font-bold text-[#07143D]">
                {title}
              </h2>
              {badge}
            </div>
            {subtitle && <p className="mt-0.5 text-[13px] text-[#64748B]">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close panel"
            className="rounded-lg p-1.5 text-[#64748B] transition hover:bg-[#F1F5F9] hover:text-[#07143D] cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-6 py-5">{children}</div>

        {footer && (
          <div className="flex items-center justify-end gap-2.5 border-t border-[#EEF2F7] bg-[#F8FAFC] px-6 py-4">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}
