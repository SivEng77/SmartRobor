import { NavLink, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  Home,
  Users,
  Briefcase,
  Sparkles,
  Store,
  ShoppingCart,
  FileText,
  BarChart3,
  FileCheck2,
  Settings,
  LogOut,
  ChevronsLeft,
  ChevronsRight,
  X,
} from 'lucide-react';
import { toast } from 'sonner';
import { SmartRoborLogo } from '../common/SmartRoborLogo';
import { useApp } from '../../store/AppContext';
import { useAuth } from '../../store/AuthContext';

const NAV_ITEMS = [
  { to: '/admin/dashboard', key: 'nav.dashboard', icon: Home },
  { to: '/admin/users', key: 'nav.users', icon: Users },
  { to: '/admin/business-projects', key: 'nav.businessProjects', icon: Briefcase },
  { to: '/admin/ai-business-ideas', key: 'nav.aiBusinessIdeas', icon: Sparkles },
  { to: '/admin/provider-stores', key: 'nav.providerStores', icon: Store },
  { to: '/admin/marketplace', key: 'nav.marketplace', icon: ShoppingCart },
  { to: '/admin/quotations', key: 'nav.quotations', icon: FileText },
  { to: '/admin/market-benchmarks', key: 'nav.marketBenchmarks', icon: BarChart3 },
  { to: '/admin/ai-reports', key: 'nav.aiReports', icon: FileCheck2 },
  { to: '/admin/settings', key: 'nav.settings', icon: Settings },
];

export function Sidebar() {
  const { sidebarCollapsed, toggleSidebar, mobileMenuOpen, setMobileMenuOpen } = useApp();
  const { logout } = useAuth();
  const { t } = useTranslation();
  const navigate = useNavigate();

  function handleSignOut() {
    logout();
    setMobileMenuOpen(false);
    toast.success('Signed out successfully');
    navigate('/admin/login', { replace: true });
  }

  function renderContent(isMobile = false) {
    const collapsed = !isMobile && sidebarCollapsed;

    return (
      <div className="flex h-full flex-col bg-white">
        {/* Top brand bar */}
        <div
          className={`flex h-16 shrink-0 items-center border-b border-[#EEF2F7] ${
            collapsed ? 'justify-center px-2' : 'justify-between px-4'
          }`}
        >
          <NavLink
            to="/admin/dashboard"
            onClick={() => isMobile && setMobileMenuOpen(false)}
            className="focus-visible:outline-2 focus-visible:outline-[#0057E7] rounded-lg"
          >
            <SmartRoborLogo collapsed={collapsed} />
          </NavLink>

          {isMobile ? (
            <button
              type="button"
              onClick={() => setMobileMenuOpen(false)}
              aria-label="Close navigation menu"
              className="rounded-lg p-1.5 text-[#475569] hover:bg-[#F1F5F9] cursor-pointer"
            >
              <X className="h-5 w-5" />
            </button>
          ) : (
            !collapsed && (
              <button
                type="button"
                onClick={toggleSidebar}
                aria-label="Collapse sidebar"
                title="Collapse sidebar"
                className="rounded-lg p-1.5 text-[#334155] transition hover:bg-[#EFF6FF] hover:text-[#0057E7] cursor-pointer"
              >
                <ChevronsLeft className="h-4 w-4" />
              </button>
            )
          )}
        </div>

        {collapsed && !isMobile && (
          <div className="flex justify-center pt-2">
            <button
              type="button"
              onClick={toggleSidebar}
              aria-label="Expand sidebar"
              title="Expand sidebar"
              className="rounded-lg p-1.5 text-[#334155] transition hover:bg-[#EFF6FF] hover:text-[#0057E7] cursor-pointer"
            >
              <ChevronsRight className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Navigation links */}
        <nav
          className="flex-1 space-y-1 overflow-y-auto px-3 py-3.5"
          aria-label="Admin navigation"
        >
          {NAV_ITEMS.map(({ to, key, icon: Icon }) => {
            const label = t(key);
            return (
              <NavLink
                key={to}
                to={to}
                title={collapsed ? label : undefined}
                onClick={() => isMobile && setMobileMenuOpen(false)}
                className={({ isActive }) =>
                  `group relative flex items-center rounded-[10px] transition-colors ${
                    collapsed ? 'justify-center px-2.5 py-2.5' : 'gap-3 px-3 py-2.5'
                  } ${
                    isActive
                      ? 'bg-[#DFF0FF] font-semibold text-[#0057E7]'
                      : 'font-medium text-[#0F172A] hover:bg-[#F2F7FF]'
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      className={`h-[19px] w-[19px] shrink-0 ${
                        isActive ? 'text-[#0057E7]' : 'text-[#0057E7]'
                      }`}
                      strokeWidth={isActive ? 2.2 : 1.9}
                    />
                    {!collapsed && <span className="truncate text-[14px]">{label}</span>}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        {/* Bottom Sign out */}
        <div className="shrink-0 p-3">
          <button
            type="button"
            onClick={handleSignOut}
            title={collapsed ? t('nav.signOut') : undefined}
            className={`flex w-full items-center rounded-xl border border-[#E2E8F0] bg-white text-[14px] font-medium text-[#0F172A] transition hover:border-[#BFD8FF] hover:bg-[#F8FBFF] cursor-pointer ${
              collapsed ? 'justify-center p-2.5' : 'gap-2.5 px-3.5 py-2.5'
            }`}
          >
            <LogOut className="h-[18px] w-[18px] shrink-0 text-[#0057E7]" strokeWidth={1.9} />
            {!collapsed && <span>{t('nav.signOut')}</span>}
          </button>
        </div>
      </div>
    );
  }

  return (
    <>
      {/* Desktop persistent sidebar */}
      <aside
        className={`no-print hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:flex-col border-r border-[#E8EEF6] bg-white transition-[width] duration-200 ease-out ${
          sidebarCollapsed ? 'lg:w-[74px]' : 'lg:w-[242px]'
        }`}
      >
        {renderContent(false)}
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileMenuOpen && (
        <div
          className="no-print fixed inset-0 z-50 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Mobile navigation"
        >
          <div
            className="fixed inset-0 bg-[#07143D]/40 backdrop-blur-[1px]"
            onClick={() => setMobileMenuOpen(false)}
          />
          <div className="relative z-10 flex w-[260px] max-w-[82vw] flex-col shadow-2xl">
            {renderContent(true)}
          </div>
        </div>
      )}
    </>
  );
}
