import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { TopNavbar } from './TopNavbar';
import { GlobalSearchModal } from '../common/GlobalSearchModal';
import { useApp } from '../../store/AppContext';

export function AdminLayout() {
  const { sidebarCollapsed } = useApp();

  return (
    <div className="min-h-screen bg-[#F7F9FC] text-[#0F172A]">
      <Sidebar />
      <div
        className={`flex min-h-screen min-w-0 flex-col overflow-x-clip transition-[padding-left] duration-200 ease-out ${
          sidebarCollapsed ? 'lg:pl-[74px]' : 'lg:pl-[242px]'
        }`}
      >
        <TopNavbar />
        <main className="min-w-0 flex-1 px-4 py-5 sm:px-6 lg:px-7 lg:py-6">
          <div className="mx-auto w-full max-w-[1440px]">
            <Outlet />
          </div>
        </main>
      </div>
      <GlobalSearchModal />
    </div>
  );
}
