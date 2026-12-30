import { useEffect } from 'react';
import { X } from 'lucide-react';

export function Modal({ open, onClose, title, subtitle = null, maxWidth = 'max-w-lg', children, footer = null }) {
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
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#07143D]/40 p-4 backdrop-blur-[1px]"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="sr-modal-title"
    >
      <div className={`w-full ${maxWidth} overflow-hidden rounded-2xl border border-[#E2E8F0] bg-white shadow-xl`}>
        <div className="flex items-start justify-between gap-4 border-b border-[#EEF2F7] px-6 py-4">
          <div>
            <h2 id="sr-modal-title" className="text-[18px] font-bold text-[#07143D]">
              {title}
            </h2>
            {subtitle && <p className="mt-0.5 text-[13px] text-[#64748B]">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-[#64748B] transition hover:bg-[#F1F5F9] hover:text-[#07143D] cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="max-h-[75vh] overflow-y-auto px-6 py-5">{children}</div>

        {footer && (
          <div className="flex items-center justify-end gap-2.5 border-t border-[#EEF2F7] bg-[#F8FAFC] px-6 py-3.5">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}
