import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { FileText, Clock, Tag, CheckCircle2, Info } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { StatusBadge } from '../../components/common/StatusBadge';
import { EntityIcon } from '../../components/common/EntityIcon';
import { Pagination } from '../../components/common/Pagination';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import { formatCurrency, formatDate, formatNumber } from '../../utils/formatters';

const PAGE_SIZE = 6;

export function QuotationsPage() {
  const { isDemo } = useAuth();
  const { demoQuotations, demoTotals } = useApp();
  const { t } = useTranslation();

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [projectFilter, setProjectFilter] = useState('ALL');
  const [page, setPage] = useState(1);
  const [selectedQuote, setSelectedQuote] = useState(null);

  const liveQuery = useQuery({
    queryKey: ['admin-quotations', { search, statusFilter, projectFilter, page }],
    queryFn: () =>
      liveAdminApi.getQuotations({
        search: search.trim() || undefined,
        status: statusFilter !== 'ALL' ? statusFilter : undefined,
        project: projectFilter !== 'ALL' ? projectFilter : undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const liveRows = useMemo(() => liveQuery.data?.items || [], [liveQuery.data?.items]);

  const projectNames = useMemo(() => {
    const source = isDemo ? demoQuotations : liveRows;
    const set = new Set(source.map((q) => q.projectTitle).filter(Boolean));
    return Array.from(set);
  }, [isDemo, demoQuotations, liveRows]);

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = demoQuotations.filter((item) => {
      if (
        q &&
        !item.projectTitle.toLowerCase().includes(q) &&
        !item.listingTitle.toLowerCase().includes(q)
      ) {
        return false;
      }
      if (statusFilter !== 'ALL' && item.status !== statusFilter) return false;
      if (projectFilter !== 'ALL' && item.projectTitle !== projectFilter) return false;
      return true;
    });
    const isUnfiltered = !q && statusFilter === 'ALL' && projectFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.quotations.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.quotations };
  }, [demoQuotations, demoTotals.quotations, search, statusFilter, projectFilter, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = isDemo ? demoFiltered.items : liveQuery.data?.items || [];
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  return (
    <div>
      <PageHeader title={t('quotations.title')} subtitle={t('quotations.subtitle')} />

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={FileText}
          label={t('quotations.totalRequests')}
          value={formatNumber(metrics.total)}
          onClick={() => {
            setStatusFilter('ALL');
            setPage(1);
          }}
          active={statusFilter === 'ALL'}
        />
        <MetricCard
          icon={Clock}
          label={t('quotations.pending')}
          value={formatNumber(metrics.pending)}
          onClick={() => {
            setStatusFilter('PENDING');
            setPage(1);
          }}
          active={statusFilter === 'PENDING'}
        />
        <MetricCard
          icon={Tag}
          label={t('quotations.offered')}
          value={formatNumber(metrics.offered)}
          onClick={() => {
            setStatusFilter('OFFERED');
            setPage(1);
          }}
          active={statusFilter === 'OFFERED'}
        />
        <MetricCard
          icon={CheckCircle2}
          label={t('quotations.accepted')}
          value={formatNumber(metrics.accepted)}
          onClick={() => {
            setStatusFilter('ACCEPTED');
            setPage(1);
          }}
          active={statusFilter === 'ACCEPTED'}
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
            placeholder={t('quotations.searchPlaceholder')}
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
              { value: 'PENDING', label: 'Pending' },
              { value: 'OFFERED', label: 'Offered' },
              { value: 'ACCEPTED', label: 'Accepted' },
              { value: 'DECLINED', label: 'Declined' },
              { value: 'EXPIRED', label: 'Expired' },
            ]}
          />
          <FilterSelect
            value={projectFilter}
            onChange={(v) => {
              setProjectFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by project"
            options={[
              { value: 'ALL', label: t('common.allProjects') },
              ...projectNames.map((name) => ({ value: name, label: name })),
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
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('quotations.project')}</th>
                  <th className="px-3 py-3">{t('quotations.listing')}</th>
                  <th className="px-3 py-3">{t('quotations.qty')}</th>
                  <th className="px-3 py-3">{t('quotations.offeredTotal')}</th>
                  <th className="px-3 py-3">{t('quotations.validUntil')}</th>
                  <th className="px-3 py-3">{t('common.status')}</th>
                  <th className="rounded-r-lg w-[116px] py-3 pl-3 pr-4 text-center">{t('common.action')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((q) => (
                  <tr key={q.id} className="transition hover:bg-[#F8FBFF]">
                    <td className="py-3.5 pl-4 pr-3">
                      <div className="flex items-center gap-3">
                        <EntityIcon name={q.icon || 'store'} />
                        <span className="font-bold text-[#07143D]">{q.projectTitle}</span>
                      </div>
                    </td>
                    <td className="px-3 py-3.5 text-[#334155]">{q.listingTitle}</td>
                    <td className="px-3 py-3.5 text-[#334155] tabular-nums">{q.requestedQuantity}</td>
                    <td className="px-3 py-3.5 font-semibold text-[#07143D] tabular-nums">
                      {q.offeredTotalPrice !== null && q.offeredTotalPrice !== undefined
                        ? formatCurrency(q.offeredTotalPrice)
                        : '—'}
                    </td>
                    <td className="px-3 py-3.5 text-[#334155] whitespace-nowrap">
                      {q.validUntil ? formatDate(q.validUntil) : '—'}
                    </td>
                    <td className="px-3 py-3.5">
                      <StatusBadge status={q.status} />
                    </td>
                    <td className="py-3.5 pl-3 pr-4 text-center">
                      <button
                        type="button"
                        onClick={() => setSelectedQuote(q)}
                        className="sr-btn-outline h-8 min-w-[80px] px-4 text-[13px] cursor-pointer"
                      >
                        {t('common.view')}
                      </button>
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
          unit="requests"
          onPageChange={setPage}
        />
      </section>

      {/* Read-only Monitoring Detail Drawer */}
      <DetailDrawer
        open={Boolean(selectedQuote)}
        onClose={() => setSelectedQuote(null)}
        title={selectedQuote ? `${selectedQuote.projectTitle} — ${selectedQuote.listingTitle}` : ''}
        subtitle={
          selectedQuote ? `Supplier: ${selectedQuote.storeName} (${selectedQuote.providerName})` : ''
        }
        badge={selectedQuote && <StatusBadge status={selectedQuote.status} compact />}
      >
        {selectedQuote && (
          <div className="space-y-5">
            <div className="flex items-start gap-2.5 rounded-xl border border-[#DCEEFF] bg-[#F5FAFF] px-3.5 py-2.5 text-[12.5px] text-[#334155]">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#0057E7]" />
              <span>
                Administrator monitoring view. Only the project entrepreneur can accept or decline
                provider quotation offers.
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 text-[13px]">
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Entrepreneur</p>
                <p className="mt-0.5 font-bold text-[#07143D]">{selectedQuote.entrepreneurName}</p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Provider & Store</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {selectedQuote.providerName} · {selectedQuote.storeName}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Requested Quantity</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {selectedQuote.requestedQuantity} {selectedQuote.unitLabel || ''}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Offered Unit / Total</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {selectedQuote.offeredUnitPrice !== null &&
                  selectedQuote.offeredUnitPrice !== undefined
                    ? `${formatCurrency(selectedQuote.offeredUnitPrice)} / ${formatCurrency(
                        selectedQuote.offeredTotalPrice
                      )}`
                    : 'Awaiting provider offer'}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Requested Date</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {formatDate(selectedQuote.createdAt)}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Valid Until</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {selectedQuote.validUntil ? formatDate(selectedQuote.validUntil) : '—'}
                </p>
              </div>
            </div>

            {selectedQuote.entrepreneurNote && (
              <div className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="text-[13.5px] font-bold text-[#07143D]">Entrepreneur Request Note</h3>
                <p className="mt-1 text-[13.5px] text-[#334155]">
                  {selectedQuote.entrepreneurNote}
                </p>
              </div>
            )}

            {selectedQuote.providerTermsNote && (
              <div className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="text-[13.5px] font-bold text-[#07143D]">Provider Offer Terms</h3>
                <p className="mt-1 text-[13.5px] text-[#334155]">
                  {selectedQuote.providerTermsNote}
                </p>
              </div>
            )}

            {selectedQuote.decidedAt && (
              <p className="text-[12.5px] text-[#64748B]">
                Decision timestamp: {formatDate(selectedQuote.decidedAt)}
              </p>
            )}
          </div>
        )}
      </DetailDrawer>
    </div>
  );
}
