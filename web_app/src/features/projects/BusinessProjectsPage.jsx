import { useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  FileEdit,
  ClipboardList,
  CheckCircle2,
  Store,
  Eye,
  Sparkles,
  FileCheck2,
  MapPin,
  DollarSign,
  Calendar,
} from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { StatusBadge } from '../../components/common/StatusBadge';
import { EntityIcon } from '../../components/common/EntityIcon';
import { Pagination } from '../../components/common/Pagination';
import { ActionMenu } from '../../components/common/ActionMenu';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import {
  CAMBODIA_PROVINCES,
  formatCurrency,
  formatDate,
  formatNumber,
} from '../../utils/formatters';

const PAGE_SIZE = 6;

export function BusinessProjectsPage() {
  const { isDemo } = useAuth();
  const { demoProjects, demoTotals, demoQuotations, demoReports } = useApp();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [provinceFilter, setProvinceFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [entryModeFilter, setEntryModeFilter] = useState('ALL');
  const [page, setPage] = useState(1);
  const [selectedProject, setSelectedProject] = useState(() => {
    const viewId = searchParams.get('view');
    return viewId && isDemo ? demoProjects.find((p) => p.id === viewId) || null : null;
  });

  const liveQuery = useQuery({
    queryKey: ['admin-projects', { search, provinceFilter, statusFilter, entryModeFilter, page }],
    queryFn: () =>
      liveAdminApi.getProjects({
        search: search.trim() || undefined,
        province: provinceFilter !== 'ALL' ? provinceFilter : undefined,
        status: statusFilter !== 'ALL' ? statusFilter : undefined,
        entryMode: entryModeFilter !== 'ALL' ? entryModeFilter : undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = demoProjects.filter((p) => {
      if (q && !p.title.toLowerCase().includes(q) && !p.ownerName.toLowerCase().includes(q)) {
        return false;
      }
      if (provinceFilter !== 'ALL' && p.province !== provinceFilter) return false;
      if (statusFilter !== 'ALL' && p.status !== statusFilter) return false;
      if (entryModeFilter !== 'ALL' && p.entryMode !== entryModeFilter) return false;
      return true;
    });
    const isUnfiltered =
      !q && provinceFilter === 'ALL' && statusFilter === 'ALL' && entryModeFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.projects.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.projects };
  }, [demoProjects, demoTotals.projects, search, provinceFilter, statusFilter, entryModeFilter, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = isDemo ? demoFiltered.items : liveQuery.data?.items || [];
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  const relatedQuotations = useMemo(() => {
    if (!selectedProject || !isDemo) return selectedProject?.quotations || [];
    return demoQuotations.filter((q) => q.projectId === selectedProject.id);
  }, [selectedProject, isDemo, demoQuotations]);

  const relatedReports = useMemo(() => {
    if (!selectedProject || !isDemo) return selectedProject?.reports || [];
    return demoReports.filter((r) => r.projectId === selectedProject.id);
  }, [selectedProject, isDemo, demoReports]);

  return (
    <div>
      <PageHeader
        title={t('projects.title')}
        subtitle={t('projects.subtitle', { count: formatNumber(metrics.total ?? 860) })}
      />

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={FileEdit}
          label={t('projects.draft')}
          value={formatNumber(metrics.draft)}
          onClick={() => {
            setStatusFilter((s) => (s === 'DRAFT' ? 'ALL' : 'DRAFT'));
            setPage(1);
          }}
          active={statusFilter === 'DRAFT'}
        />
        <MetricCard
          icon={ClipboardList}
          label={t('projects.planning')}
          value={formatNumber(metrics.planning)}
          onClick={() => {
            setStatusFilter((s) => (s === 'PLANNING' ? 'ALL' : 'PLANNING'));
            setPage(1);
          }}
          active={statusFilter === 'PLANNING'}
        />
        <MetricCard
          icon={CheckCircle2}
          label={t('projects.ready')}
          value={formatNumber(metrics.ready)}
          onClick={() => {
            setStatusFilter((s) => (s === 'READY' ? 'ALL' : 'READY'));
            setPage(1);
          }}
          active={statusFilter === 'READY'}
        />
        <MetricCard
          icon={Store}
          label={t('projects.operating')}
          value={formatNumber(metrics.operating)}
          onClick={() => {
            setStatusFilter((s) => (s === 'OPERATING' ? 'ALL' : 'OPERATING'));
            setPage(1);
          }}
          active={statusFilter === 'OPERATING'}
        />
      </section>

      {/* Main Table Card */}
      <section className="sr-card mt-5 overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 p-4">
          <SearchInput
            value={search}
            onChange={(v) => {
              setSearch(v);
              setPage(1);
            }}
            placeholder={t('projects.searchPlaceholder')}
          />
          <FilterSelect
            value={provinceFilter}
            onChange={(v) => {
              setProvinceFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by province"
            options={[
              { value: 'ALL', label: t('common.allProvinces') },
              ...CAMBODIA_PROVINCES.map((p) => ({ value: p, label: p })),
            ]}
          />
          <FilterSelect
            value={statusFilter}
            onChange={(v) => {
              setStatusFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by status"
            options={[
              { value: 'ALL', label: t('common.allStatuses') },
              { value: 'DRAFT', label: 'Draft' },
              { value: 'PLANNING', label: 'Planning' },
              { value: 'READY', label: 'Ready' },
              { value: 'OPERATING', label: 'Operating' },
            ]}
          />
          <FilterSelect
            value={entryModeFilter}
            onChange={(v) => {
              setEntryModeFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by entry mode"
            options={[
              { value: 'ALL', label: t('common.allEntryModes') },
              { value: 'NEW', label: 'New' },
              { value: 'EXISTING', label: 'Existing' },
            ]}
          />
        </div>

        {!isDemo && liveQuery.isError ? (
          <div className="p-4">
            <ErrorState message={extractApiError(liveQuery.error)} onRetry={() => liveQuery.refetch()} />
          </div>
        ) : !isDemo && liveQuery.isLoading ? (
          <TableSkeleton rows={6} cols={7} />
        ) : rows.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="overflow-x-auto px-4">
            <table className="w-full min-w-[820px] border-collapse text-left">
              <thead>
                <tr className="sr-table-head text-[13px] font-semibold">
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('projects.project')}</th>
                  <th className="px-3 py-3">{t('projects.owner')}</th>
                  <th className="px-3 py-3">{t('common.province')}</th>
                  <th className="px-3 py-3">{t('projects.budgetUsd')}</th>
                  <th className="px-3 py-3">{t('projects.entryMode')}</th>
                  <th className="px-3 py-3">{t('common.status')}</th>
                  <th className="rounded-r-lg w-[96px] py-3 pl-3 pr-4 text-center">{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((proj) => (
                  <tr
                    key={proj.id}
                    onClick={() => setSelectedProject(proj)}
                    className="transition hover:bg-[#F8FBFF] cursor-pointer"
                  >
                    <td className="py-3.5 pl-4 pr-3">
                      <div className="flex items-center gap-3">
                        <EntityIcon name={proj.icon || 'store'} />
                        <span className="font-bold text-[#07143D]">{proj.title}</span>
                      </div>
                    </td>
                    <td className="px-3 py-3.5 text-[#334155]">{proj.ownerName}</td>
                    <td className="px-3 py-3.5 text-[#334155]">{proj.province}</td>
                    <td className="px-3 py-3.5 font-semibold text-[#07143D] tabular-nums">
                      {formatCurrency(proj.budgetAmount)}
                    </td>
                    <td className="px-3 py-3.5 text-[#334155]">
                      {proj.entryMode === 'EXISTING' ? 'Existing' : 'New'}
                    </td>
                    <td className="px-3 py-3.5">
                      <StatusBadge status={proj.status} />
                    </td>
                    <td className="py-3.5 pl-3 pr-4 text-center">
                      <ActionMenu
                        items={[
                          {
                            label: 'View project details',
                            icon: Eye,
                            onClick: () => setSelectedProject(proj),
                          },
                          {
                            label: 'Inspect AI ideas',
                            icon: Sparkles,
                            onClick: () =>
                              navigate(`/admin/ai-business-ideas?search=${encodeURIComponent(proj.title)}`),
                          },
                          {
                            label: 'View AI reports',
                            icon: FileCheck2,
                            onClick: () =>
                              navigate(`/admin/ai-reports?search=${encodeURIComponent(proj.title)}`),
                          },
                        ]}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <Pagination
          page={page}
          pageSize={PAGE_SIZE}
          totalItems={totalItems}
          displayedCount={rows.length}
          unit="projects"
          onPageChange={setPage}
        />
      </section>

      {/* Project Detail Drawer */}
      <DetailDrawer
        open={Boolean(selectedProject)}
        onClose={() => setSelectedProject(null)}
        title={selectedProject?.title || ''}
        subtitle={
          selectedProject
            ? `${selectedProject.ownerName} · ${selectedProject.province}`
            : ''
        }
        badge={selectedProject && <StatusBadge status={selectedProject.status} compact />}
        width="max-w-2xl"
      >
        {selectedProject && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-xl border border-[#E8EEF6] bg-[#F8FBFF] p-3.5">
                <div className="flex items-center gap-1.5 text-[12px] font-medium text-[#64748B]">
                  <DollarSign className="h-3.5 w-3.5 text-[#0057E7]" />
                  Startup Budget
                </div>
                <p className="mt-1 text-[18px] font-bold text-[#07143D]">
                  {formatCurrency(selectedProject.budgetAmount)}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] bg-[#F8FBFF] p-3.5">
                <div className="flex items-center gap-1.5 text-[12px] font-medium text-[#64748B]">
                  <MapPin className="h-3.5 w-3.5 text-[#0057E7]" />
                  Location
                </div>
                <p className="mt-1 text-[15px] font-bold text-[#07143D]">
                  {selectedProject.province}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] bg-[#F8FBFF] p-3.5">
                <div className="flex items-center gap-1.5 text-[12px] font-medium text-[#64748B]">
                  <Calendar className="h-3.5 w-3.5 text-[#0057E7]" />
                  Entry Mode
                </div>
                <p className="mt-1 text-[15px] font-bold text-[#07143D]">
                  {selectedProject.entryMode === 'EXISTING' ? 'Existing business' : 'New business'}
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-[#E8EEF6] p-4 space-y-2.5 text-[13.5px]">
              <h3 className="text-[14px] font-bold text-[#07143D]">Business Information</h3>
              <p className="text-[#334155]">
                <span className="font-semibold text-[#07143D]">Owner:</span> {selectedProject.ownerName}
                {selectedProject.ownerEmail ? ` (${selectedProject.ownerEmail})` : ''}
              </p>
              {selectedProject.category && (
                <p className="text-[#334155]">
                  <span className="font-semibold text-[#07143D]">Category:</span>{' '}
                  {selectedProject.category}
                </p>
              )}
              {selectedProject.selectedIdeaTitle && (
                <p className="text-[#334155]">
                  <span className="font-semibold text-[#07143D]">Selected AI Idea:</span>{' '}
                  <span className="rounded-md bg-[#E6F2FF] px-2 py-0.5 font-semibold text-[#0057E7]">
                    {selectedProject.selectedIdeaTitle}
                  </span>
                </p>
              )}
              {selectedProject.skills && (
                <p className="text-[#334155]">
                  <span className="font-semibold text-[#07143D]">Founder Skills:</span>{' '}
                  {selectedProject.skills}
                </p>
              )}
              {selectedProject.goals && (
                <p className="text-[#334155]">
                  <span className="font-semibold text-[#07143D]">Goals:</span>{' '}
                  {selectedProject.goals}
                </p>
              )}
              <div className="flex flex-wrap gap-4 pt-1 text-[12.5px] text-[#64748B]">
                <span>Created: {formatDate(selectedProject.createdAt)}</span>
                {selectedProject.openedOn && (
                  <span>Opened on: {formatDate(selectedProject.openedOn)}</span>
                )}
              </div>
            </div>

            {selectedProject.feasibility && (
              <div className="rounded-xl border border-[#DCEEFF] bg-[#F5FAFF] p-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-[14px] font-bold text-[#07143D]">Financial Feasibility</h3>
                  <span className="rounded-full bg-[#DCEEFF] px-2.5 py-0.5 text-[11px] font-semibold text-[#0057E7]">
                    AI Estimate
                  </span>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-3 text-[13px] sm:grid-cols-3">
                  <div>
                    <p className="text-[#64748B]">Est. Startup Cost</p>
                    <p className="font-bold text-[#07143D]">
                      {formatCurrency(selectedProject.feasibility.startupCost)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[#64748B]">Est. Monthly Revenue</p>
                    <p className="font-bold text-[#07143D]">
                      {formatCurrency(selectedProject.feasibility.monthlyRevenue)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[#64748B]">Est. Monthly Profit</p>
                    <p className="font-bold text-[#16A34A]">
                      {formatCurrency(selectedProject.feasibility.monthlyProfit)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[#64748B]">Est. Monthly Expenses</p>
                    <p className="font-bold text-[#07143D]">
                      {formatCurrency(selectedProject.feasibility.monthlyExpenses)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[#64748B]">Break-even Period</p>
                    <p className="font-bold text-[#07143D]">
                      {selectedProject.feasibility.breakEvenMonths} months
                    </p>
                  </div>
                  <div>
                    <p className="text-[#64748B]">Risk Assessment</p>
                    <p className="font-bold text-[#07143D]">
                      {selectedProject.feasibility.riskLevel}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {relatedQuotations.length > 0 && (
              <div className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="text-[14px] font-bold text-[#07143D]">
                  Related Quotations ({relatedQuotations.length})
                </h3>
                <ul className="mt-2.5 divide-y divide-[#EEF2F7] text-[13px]">
                  {relatedQuotations.map((q) => (
                    <li key={q.id} className="flex items-center justify-between py-2">
                      <div>
                        <p className="font-semibold text-[#07143D]">{q.listingTitle}</p>
                        <p className="text-[12px] text-[#64748B]">
                          Qty {q.requestedQuantity} · {q.storeName}
                        </p>
                      </div>
                      <StatusBadge status={q.status} compact />
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {relatedReports.length > 0 && (
              <div className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="text-[14px] font-bold text-[#07143D]">
                  Business Reports ({relatedReports.length})
                </h3>
                <ul className="mt-2.5 divide-y divide-[#EEF2F7] text-[13px]">
                  {relatedReports.map((r) => (
                    <li key={r.id} className="flex items-center justify-between py-2">
                      <div>
                        <p className="font-semibold text-[#07143D]">
                          {r.reportType === 'MONTHLY' ? 'Monthly Report' : 'Business Plan'} (v
                          {r.versionNo})
                        </p>
                        <p className="text-[12px] text-[#64748B]">
                          Generated {formatDate(r.generatedAt)}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedProject(null);
                          navigate(`/admin/ai-reports?view=${r.id}`);
                        }}
                        className="text-[12.5px] font-semibold text-[#0057E7] hover:underline cursor-pointer"
                      >
                        Open report
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </DetailDrawer>
    </div>
  );
}
