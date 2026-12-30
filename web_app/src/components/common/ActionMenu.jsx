import { useEffect, useRef, useState } from 'react';
import { MoreHorizontal } from 'lucide-react';

export function ActionMenu({ items }) {
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    function handleOutside(e) {
      if (ref.current && !ref.current.contains(e.target)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [open]);

  return (
    <div className="relative inline-block text-left" ref={ref}>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        aria-label="Open row actions"
        aria-expanded={open}
        className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#07143D] transition hover:bg-[#EFF6FF] cursor-pointer"
      >
        <MoreHorizontal className="h-5 w-5" />
      </button>

      {open && (
        <div className="absolute right-0 z-30 mt-1 w-48 origin-top-right rounded-xl border border-[#E2E8F0] bg-white py-1.5 shadow-lg">
          {items.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.label}
                type="button"
                disabled={item.disabled}
                onClick={(e) => {
                  e.stopPropagation();
                  setOpen(false);
                  item.onClick();
                }}
                className={`flex w-full items-center gap-2.5 px-3.5 py-2 text-left text-[13.5px] font-medium transition cursor-pointer disabled:cursor-not-allowed disabled:opacity-45 ${
                  item.danger
                    ? 'text-[#DC2626] hover:bg-[#FEF2F2]'
                    : 'text-[#0F172A] hover:bg-[#F1F7FF]'
                }`}
              >
                {Icon && <Icon className="h-4 w-4 shrink-0" />}
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
