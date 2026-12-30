import { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, ArrowRight, X } from 'lucide-react';
import { useApp } from '../../store/AppContext';
import { useAuth } from '../../store/AuthContext';

const QUICK_ROUTES = [
  { label: 'Admin Dashboard', path: '/admin/dashboard', section: 'Pages' },
  { label: 'Users Management', path: '/admin/users', section: 'Pages' },
  { label: 'Business Projects', path: '/admin/business-projects', section: 'Pages' },
  { label: 'AI Business Ideas', path: '/admin/ai-business-ideas', section: 'Pages' },
  { label: 'Provider Stores', path: '/admin/provider-stores', section: 'Pages' },
  { label: 'Marketplace Listings', path: '/admin/marketplace', section: 'Pages' },
  { label: 'Quotations', path: '/admin/quotations', section: 'Pages' },
  { label: 'Market Benchmarks', path: '/admin/market-benchmarks', section: 'Pages' },
  { label: 'AI Reports', path: '/admin/ai-reports', section: 'Pages' },
  { label: 'Settings', path: '/admin/settings', section: 'Pages' },
];

export function GlobalSearchModal() {
  const { searchOpen } = useApp();
  if (!searchOpen) return null;
  return <GlobalSearchModalBody />;
}

function GlobalSearchModalBody() {
  const { setSearchOpen, demoUsers, demoProjects, demoStores, demoListings, demoBenchmarks } = useApp();
  const { isDemo } = useAuth();
  const [query, setQuery] = useState('');
  const inputRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    inputRef.current?.focus();
    function onKey(e) {
      if (e.key === 'Escape') setSearchOpen(false);
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [setSearchOpen]);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = [];

    QUICK_ROUTES.forEach((route) => {
      if (!q || route.label.toLowerCase().includes(q)) {
        list.push(route);
      }
    });

    if (isDemo && q.length >= 1) {
      demoUsers
        .filter((u) => u.fullName.toLowerCase().includes(q) || u.email.toLowerCase().includes(q))
        .slice(0, 3)
        .forEach((u) =>
          list.push({
            label: `${u.fullName} (${u.email})`,
            path: `/admin/users?search=${encodeURIComponent(u.fullName)}`,
            section: 'Users',
          })
        );

      demoProjects
        .filter((p) => p.title.toLowerCase().includes(q) || p.province.toLowerCase().includes(q))
        .slice(0, 3)
        .forEach((p) =>
          list.push({
            label: `${p.title} · ${p.province}`,
            path: `/admin/business-projects?search=${encodeURIComponent(p.title)}`,
            section: 'Projects',
          })
        );

      demoStores
        .filter((s) => s.storeName.toLowerCase().includes(q))
        .slice(0, 3)
        .forEach((s) =>
          list.push({
            label: `${s.storeName} · ${s.province}`,
            path: `/admin/provider-stores?search=${encodeURIComponent(s.storeName)}`,
            section: 'Provider Stores',
          })
        );

      demoListings
        .filter((l) => l.title.toLowerCase().includes(q))
        .slice(0, 3)
        .forEach((l) =>
          list.push({
            label: `${l.title} (${l.storeName})`,
            path: `/admin/marketplace?search=${encodeURIComponent(l.title)}`,
            section: 'Marketplace',
          })
        );

      demoBenchmarks
        .filter((b) => b.itemName.toLowerCase().includes(q) || b.province.toLowerCase().includes(q))
        .slice(0, 3)
        .forEach((b) =>
          list.push({
            label: `${b.itemName} · ${b.province}`,
            path: `/admin/market-benchmarks?search=${encodeURIComponent(b.itemName)}`,
            section: 'Market Benchmarks',
          })
        );
    }

    return list.slice(0, 12);
  }, [query, isDemo, demoUsers, demoProjects, demoStores, demoListings, demoBenchmarks]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-[#07143D]/40 px-4 pt-20 backdrop-blur-[1px]"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) setSearchOpen(false);
      }}
      role="dialog"
      aria-modal="true"
      aria-label="Global search"
    >
      <div className="w-full max-w-xl overflow-hidden rounded-2xl border border-[#E2E8F0] bg-white shadow-2xl">
        <div className="flex items-center gap-3 border-b border-[#EEF2F7] px-4 py-3.5">
          <Search className="h-5 w-5 text-[#0057E7]" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search pages, users, projects, stores, listings, benchmarks..."
            className="flex-1 text-[14.5px] text-[#0F172A] outline-none placeholder:text-[#94A3B8]"
          />
          <button
            type="button"
            onClick={() => setSearchOpen(false)}
            className="rounded-md p-1 text-[#64748B] hover:bg-[#F1F5F9] cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-80 overflow-y-auto p-2">
          {results.length === 0 ? (
            <p className="py-8 text-center text-[13.5px] text-[#64748B]">No matches found for &ldquo;{query}&rdquo;</p>
          ) : (
            results.map((item, idx) => (
              <button
                key={`${item.path}-${idx}`}
                type="button"
                onClick={() => {
                  setSearchOpen(false);
                  navigate(item.path);
                }}
                className="flex w-full items-center justify-between rounded-xl px-3.5 py-2.5 text-left transition hover:bg-[#EFF6FF] cursor-pointer"
              >
                <div>
                  <span className="text-[11px] font-semibold uppercase tracking-wide text-[#0057E7]">
                    {item.section}
                  </span>
                  <p className="text-[14px] font-medium text-[#07143D]">{item.label}</p>
                </div>
                <ArrowRight className="h-4 w-4 text-[#94A3B8]" />
              </button>
            ))
          )}
        </div>

        <div className="flex items-center justify-between border-t border-[#EEF2F7] bg-[#F8FAFC] px-4 py-2 text-[11.5px] text-[#64748B]">
          <span>Navigate quickly across SmartRobor Admin</span>
          <span>ESC to close</span>
        </div>
      </div>
    </div>
  );
}
