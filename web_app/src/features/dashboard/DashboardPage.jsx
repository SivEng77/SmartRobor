import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Users, Briefcase, Store, ShoppingCart, ChevronDown } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { DashboardMetricCard } from '../../components/common/MetricCard';
import { ActiveUsersChart } from '../../components/charts/ActiveUsersChart';
import { ProjectsByStatusChart } from '../../components/charts/ProjectsByStatusChart';
import { UsersByRoleChart } from '../../components/charts/UsersByRoleChart';
import { StatusBadge } from '../../components/common/StatusBadge';
import { Avatar } from '../../components/common/Avatar';
import { EntityIcon } from '../../components/common/EntityIcon';
import { ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import { DEMO_DASHBOARD_SERIES } from '../../mocks/demoData';
import { formatNumber } from '../../utils/formatters';

function CardSelect({ value, onChange, options, ariaLabel }) {
  return (
    <div className="relative">
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        aria-label={ariaLabel}
        className="appearance-none rounded-lg border border-transparent bg-transparent py-1 pl-2 pr-6 text-[13px] font-medium text-[#334155] transition hover:border-[#E2E8F0] hover:bg-[#F8FAFC] focus:border-[#0057E7] focus:outline-none cursor-pointer"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      <ChevronDown className="pointer-events-none absolute right-1.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#475569]" />
    </div>
  );
}

export function DashboardPage() {
  const { isDemo } = useAuth();
  const { currentDateRange, demoTotals, demoProjects, demoStores, demoListings } = useApp();
  const { t } = useTranslation();
  const navigate = useNavigate();

  const [activityGranularity, setActivityGranularity] = useState('daily');
  const [projectsPeriod, setProjectsPeriod] = useState('month');
  const [rolesPeriod, setRolesPeriod] = useState('month');

  const liveQuery = useQuery({
    queryKey: ['admin-dashboard', currentDateRange.id, activityGranularity],
    queryFn: () =>
      liveAdminApi.getDashboard({
        range: currentDateRange.id,
        granularity: activityGranularity,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const demoDashboard = useMemo(() => {
    const scale = currentDateRange.scale || 1;
    const scaleInt = (v) => Math.round(v * scale);

    const activeSeries = (DEMO_DASHBOARD_SERIES[activityGranularity] || DEMO_DASHBOARD_SERIES.daily).map(
      (pt) => ({
        ...pt,
        value: Math.round(pt.value * scale),
      })
    );

    const pScale = projectsPeriod === 'quarter' ? 1.15 : projectsPeriod === 'year' ? 1.35 : scale;
    const rScale = rolesPeriod === 'quarter' ? 1.08 : rolesPeriod === 'year' ? 1.2 : scale;

    const pendingStoreItems = demoStores
      .filter((s) => s.moderationStatus === 'PENDING')
      .slice(0, 2)
      .map((s) => ({
        id: s.id,
        title: s.storeName,
        subtitle: 'Provider store',
        icon: 'store',
        link: `/admin/provider-stores?review=${s.id}`,
      }));

    const pendingListingItems = demoListings
      .filter((l) => l.publicationStatus === 'PENDING')
      .slice(0, 1)
      .map((l) => ({
        id: l.id,
        title: l.title,
        subtitle: 'Listing',
        icon: 'box',
        link: `/admin/marketplace?review=${l.id}`,
      }));

    // Order matches reference: Mekong Supply (store), Espresso Machine (listing), Dara Packaging (store)
    const pendingReviews = [];
    if (pendingStoreItems[0]) pendingReviews.push(pendingStoreItems[0]);
    if (pendingListingItems[0]) pendingReviews.push(pendingListingItems[0]);
    if (pendingStoreItems[1]) pendingReviews.push(pendingStoreItems[1]);

    return {
      kpis: {
        totalUsers: scaleInt(demoTotals.users.total),
        usersChange: scale === 1 ? '14.2%' : scale < 1 ? '11.4%' : '18.6%',
        businessProjects: scaleInt(demoTotals.projects.total),
        projectsChange: scale === 1 ? '11.7%' : scale < 1 ? '9.2%' : '15.4%',
        providerStores: scaleInt(demoTotals.stores.total),
        storesChange: scale === 1 ? '6.7%' : scale < 1 ? '5.1%' : '10.3%',
        marketplaceListings: scaleInt(demoTotals.listings.total),
        listingsChange: scale === 1 ? '18.9%' : scale < 1 ? '14.5%' : '23.1%',
        comparisonLabel: currentDateRange.prevLabel,
      },
      activeUsersSeries: activeSeries,
      projectsByStatus: [
        { name: 'Draft', value: Math.round(demoTotals.projects.draft * pScale) },
        { name: 'Planning', value: Math.round(demoTotals.projects.planning * pScale) },
        { name: 'Ready', value: Math.round(demoTotals.projects.ready * pScale) },
        { name: 'Operating', value: Math.round(demoTotals.projects.operating * pScale) },
      ],
      usersByRole: [
        { name: 'Entrepreneurs', value: Math.round(demoTotals.users.entrepreneurs * rScale) },
        { name: 'Providers', value: Math.round(demoTotals.users.providers * rScale) },
        { name: 'Admins', value: demoTotals.users.admins },
      ],
      recentProjects: demoProjects.slice(0, 4),
      pendingReviews,
    };
  }, [
    currentDateRange,
    activityGranularity,
    projectsPeriod,
    rolesPeriod,
    demoTotals,
    demoProjects,
    demoStores,
    demoListings,
  ]);

  if (!isDemo && liveQuery.isError) {
    return (
      <div>
        <PageHeader title={t('dashboard.title')} subtitle={t('dashboard.subtitle')} />
        <ErrorState
          title="Unable to load live dashboard metrics"
          message={extractApiError(liveQuery.error)}
          onRetry={() => liveQuery.refetch()}
        />
      </div>
    );
  }

  const data = isDemo ? demoDashboard : liveQuery.data;
  const isLoading = !isDemo && liveQuery.isLoading;

  return (
    <div>
      <PageHeader title={t('dashboard.title')} subtitle={t('dashboard.subtitle')} />

      {/* Top 4 KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <DashboardMetricCard
          icon={Users}
          label={t('dashboard.totalUsers')}
          value={isLoading ? '—' : formatNumber(data?.kpis?.totalUsers)}
          changePercent={data?.kpis?.usersChange || '0.0%'}
          comparisonLabel={data?.kpis?.comparisonLabel || currentDateRange.prevLabel}
          sparklineData={[18, 22, 20, 28, 26, 36, 33, 44]}
          iconBg="from-[#0066F5] to-[#004FD6]"
        />
        <DashboardMetricCard
          icon={Briefcase}
          label={t('dashboard.businessProjects')}
          value={isLoading ? '—' : formatNumber(data?.kpis?.businessProjects)}
          changePercent={data?.kpis?.projectsChange || '0.0%'}
          comparisonLabel={data?.kpis?.comparisonLabel || currentDateRange.prevLabel}
          sparklineData={[14, 19, 17, 25, 23, 31, 29, 39]}
          iconBg="from-[#0073F5] to-[#0057E7]"
        />
        <DashboardMetricCard
          icon={Store}
          label={t('dashboard.providerStores')}
          value={isLoading ? '—' : formatNumber(data?.kpis?.providerStores)}
          changePercent={data?.kpis?.storesChange || '0.0%'}
          comparisonLabel={data?.kpis?.comparisonLabel || currentDateRange.prevLabel}
          sparklineData={[12, 16, 15, 22, 20, 28, 26, 35]}
          iconBg="from-[#0066F5] to-[#004FD6]"
        />
        <DashboardMetricCard
          icon={ShoppingCart}
          label={t('dashboard.marketplaceListings')}
          value={isLoading ? '—' : formatNumber(data?.kpis?.marketplaceListings)}
          changePercent={data?.kpis?.listingsChange || '0.0%'}
          comparisonLabel={data?.kpis?.comparisonLabel || currentDateRange.prevLabel}
          sparklineData={[16, 21, 19, 28, 27, 37, 34, 46]}
          iconBg="from-[#00A3F5] to-[#0077E6]"
        />
      </section>

      {/* Middle 3 Charts */}
      <section className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-[1.42fr_1fr_1.05fr]">
        {/* Active Users Area Chart */}
        <div className="sr-card p-4 sm:p-5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 className="text-[16px] font-bold text-[#07143D]">{t('dashboard.activeUsers')}</h2>
            <CardSelect
              value={activityGranularity}
              onChange={setActivityGranularity}
              ariaLabel="Active users granularity"
              options={[
                { value: 'daily', label: t('dashboard.daily') },
                { value: 'weekly', label: t('dashboard.weekly') },
                { value: 'monthly', label: t('dashboard.monthly') },
              ]}
            />
          </div>
          {isLoading ? (
            <div className="h-[205px] animate-pulse rounded-xl bg-[#F1F6FC]" />
          ) : (
            <ActiveUsersChart data={data?.activeUsersSeries || []} />
          )}
        </div>

        {/* Projects by Status Bar Chart */}
        <div className="sr-card p-4 sm:p-5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 className="text-[16px] font-bold text-[#07143D]">
              {t('dashboard.projectsByStatus')}
            </h2>
            <CardSelect
              value={projectsPeriod}
              onChange={setProjectsPeriod}
              ariaLabel="Projects period"
              options={[
                { value: 'month', label: t('dashboard.thisMonth') },
                { value: 'quarter', label: t('dashboard.lastQuarter') },
                { value: 'year', label: t('dashboard.thisYear') },
              ]}
            />
          </div>
          {isLoading ? (
            <div className="h-[205px] animate-pulse rounded-xl bg-[#F1F6FC]" />
          ) : (
            <ProjectsByStatusChart data={data?.projectsByStatus || []} />
          )}
        </div>

        {/* Users by Role Donut Chart */}
        <div className="sr-card p-4 sm:p-5">
          <div className="mb-2 flex items-center justify-between gap-2">
            <h2 className="text-[16px] font-bold text-[#07143D]">{t('dashboard.usersByRole')}</h2>
            <CardSelect
              value={rolesPeriod}
              onChange={setRolesPeriod}
              ariaLabel="Users by role period"
              options={[
                { value: 'month', label: t('dashboard.thisMonth') },
                { value: 'quarter', label: t('dashboard.lastQuarter') },
                { value: 'year', label: t('dashboard.thisYear') },
              ]}
            />
          </div>
          {isLoading ? (
            <div className="h-[205px] animate-pulse rounded-xl bg-[#F1F6FC]" />
          ) : (
            <UsersByRoleChart
              data={data?.usersByRole || []}
              totalLabel={t('dashboard.totalUsers')}
            />
          )}
        </div>
      </section>

      {/* Bottom Row: Recent Projects + Pending Reviews */}
      <section className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-[1.62fr_1fr]">
        {/* Recent Projects */}
        <div className="sr-card overflow-hidden">
          <div className="flex items-center justify-between px-5 pt-4 pb-2">
            <h2 className="text-[16px] font-bold text-[#07143D]">
              {t('dashboard.recentProjects')}
            </h2>
            <button
              type="button"
              onClick={() => navigate('/admin/business-projects')}
              className="rounded-lg bg-[#DFF0FF] px-3 py-1.5 text-[12.5px] font-semibold text-[#0057E7] transition hover:bg-[#CDE5FF] cursor-pointer"
            >
              {t('common.viewAll')}
            </button>
          </div>

          {isLoading ? (
            <TableSkeleton rows={4} cols={4} />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[540px] border-collapse text-left">
                <thead>
                  <tr className="border-b border-[#EEF2F7] text-[12.5px] font-semibold text-[#475569]">
                    <th className="py-2.5 pl-5 pr-3">Project</th>
                    <th className="px-3 py-2.5">Owner</th>
                    <th className="px-3 py-2.5">Province</th>
                    <th className="py-2.5 pl-3 pr-5">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                  {(data?.recentProjects || []).map((proj) => (
                    <tr
                      key={proj.id}
                      onClick={() => navigate(`/admin/business-projects?view=${proj.id}`)}
                      className="transition hover:bg-[#F8FBFF] cursor-pointer"
                    >
                      <td className="py-3 pl-5 pr-3">
                        <div className="flex items-center gap-3">
                          <EntityIcon name={proj.icon || 'store'} size="sm" />
                          <span className="font-semibold text-[#07143D]">{proj.title}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex items-center gap-2.5">
                          <Avatar name={proj.ownerName} size="sm" />
                          <span className="text-[#334155]">{proj.ownerName}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3 text-[#334155]">{proj.province}</td>
                      <td className="py-3 pl-3 pr-5">
                        <StatusBadge status={proj.status} showDot={false} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Pending Reviews */}
        <div className="sr-card flex flex-col p-5">
          <h2 className="text-[16px] font-bold text-[#07143D]">
            {t('dashboard.pendingReviews')}
          </h2>

          <div className="mt-3 divide-y divide-[#EEF2F7]">
            {isLoading ? (
              <div className="space-y-3 py-2">
                {[1, 2, 3].map((k) => (
                  <div key={k} className="h-14 animate-pulse rounded-xl bg-[#F1F6FC]" />
                ))}
              </div>
            ) : (data?.pendingReviews || []).length === 0 ? (
              <p className="py-8 text-center text-[13.5px] text-[#64748B]">
                All store applications and listings are reviewed.
              </p>
            ) : (
              (data?.pendingReviews || []).map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-3 py-3.5 first:pt-2 last:pb-1"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <EntityIcon name={item.icon || 'store'} />
                    <div className="min-w-0">
                      <p className="truncate text-[14px] font-bold text-[#07143D]">{item.title}</p>
                      <p className="text-[12.5px] text-[#64748B]">{item.subtitle}</p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => navigate(item.link)}
                    className="shrink-0 rounded-lg border border-[#5EA1FA] bg-white px-4 py-1.5 text-[13px] font-semibold text-[#0057E7] transition hover:bg-[#EFF6FF] cursor-pointer"
                  >
                    {t('common.review')}
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
