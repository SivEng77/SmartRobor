import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  Store,
  Clock,
  BadgeCheck,
  XCircle,
  MapPin,
  Phone,
  FileText,
  CheckCircle2,
  XOctagon,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { StatusBadge } from '../../components/common/StatusBadge';
import { EntityIcon } from '../../components/common/EntityIcon';
import { Avatar } from '../../components/common/Avatar';
import { Pagination } from '../../components/common/Pagination';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import {
  CAMBODIA_PROVINCES,
  formatDate,
  formatNumber,
  maskPhoneNumber,
} from '../../utils/formatters';

const PAGE_SIZE = 6;

export function ProviderStoresPage() {
  const { isDemo } = useAuth();
  const { demoStores, demoTotals, demoAuditLog, demoReviewStore } = useApp();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [provinceFilter, setProvinceFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [page, setPage] = useState(1);

  const initialReviewStore = useMemo(() => {
    const reviewId = searchParams.get('review');
    return reviewId && isDemo ? demoStores.find((s) => s.id === reviewId) || null : null;
  }, [searchParams, isDemo, demoStores]);

  const [activeStore, setActiveStore] = useState(initialReviewStore);
  const [rejectionNote, setRejectionNote] = useState(initialReviewStore?.moderationNote || '');
  const [noteError, setNoteError] = useState('');
  const [pendingDecision, setPendingDecision] = useState(null);

  const liveQuery = useQuery({
    queryKey: ['admin-stores', { search, provinceFilter, statusFilter, page }],
    queryFn: () =>
      liveAdminApi.getStores({
        search: search.trim() || undefined,
        province: provinceFilter !== 'ALL' ? provinceFilter : undefined,
        status: statusFilter !== 'ALL' ? statusFilter : undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, decision, note }) => liveAdminApi.reviewStore(id, decision, note),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ['admin-stores'] });
      queryClient.invalidateQueries({ queryKey: ['admin-dashboard'] });
      toast.success(
        vars.decision === 'APPROVED'
          ? 'Provider store approved successfully'
          : 'Provider store application rejected'
      );
      setPendingDecision(null);
      closeDrawer();
    },
    onError: (err) => {
      toast.error(extractApiError(err));
      setPendingDecision(null);
    },
  });

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = demoStores.filter((s) => {
      if (q && !s.storeName.toLowerCase().includes(q) && !s.providerName.toLowerCase().includes(q)) {
        return false;
      }
      if (provinceFilter !== 'ALL' && s.province !== provinceFilter) return false;
      if (statusFilter !== 'ALL' && s.moderationStatus !== statusFilter) return false;
      return true;
    });
    const isUnfiltered = !q && provinceFilter === 'ALL' && statusFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.stores.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.stores };
  }, [demoStores, demoTotals.stores, search, provinceFilter, statusFilter, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = isDemo ? demoFiltered.items : liveQuery.data?.items || [];
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  function openDrawer(store) {
    setActiveStore(store);
    setRejectionNote(store.moderationNote || '');
    setNoteError('');
  }

  function closeDrawer() {
    setActiveStore(null);
    setRejectionNote('');
    setNoteError('');
    if (searchParams.has('review')) {
      const next = new URLSearchParams(searchParams);
      next.delete('review');
      setSearchParams(next, { replace: true });
    }
  }

  function requestDecision(decision) {
    setNoteError('');
    if (decision === 'REJECTED' && !rejectionNote.trim()) {
      setNoteError('Please enter a clear reason before rejecting this store application.');
      return;
    }
    setPendingDecision(decision);
  }

  function executeDecision() {
    if (!activeStore || !pendingDecision) return;
    if (isDemo) {
      demoReviewStore(
        activeStore.id,
        pendingDecision,
        rejectionNote.trim() ||
          (pendingDecision === 'APPROVED' ? 'Verified and approved by administrator.' : '')
      );
      toast.success(
        pendingDecision === 'APPROVED'
          ? `${activeStore.storeName} approved`
          : `${activeStore.storeName} rejected`
      );
      setPendingDecision(null);
      closeDrawer();
      return;
    }
    reviewMutation.mutate({
      id: activeStore.id,
      decision: pendingDecision,
      note: rejectionNote.trim() || null,
    });
  }

  return (
    <div>
      <PageHeader title={t('providers.title')} subtitle={t('providers.subtitle')} />

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={Store}
          label={t('providers.totalStores')}
          value={formatNumber(metrics.total)}
          onClick={() => {
            setStatusFilter('ALL');
            setPage(1);
          }}
          active={statusFilter === 'ALL'}
        />
        <MetricCard
          icon={Clock}
          label={t('providers.pendingReview')}
          value={formatNumber(metrics.pending)}
          onClick={() => {
            setStatusFilter('PENDING');
            setPage(1);
          }}
          active={statusFilter === 'PENDING'}
        />
        <MetricCard
          icon={BadgeCheck}
          label={t('providers.approved')}
          value={formatNumber(metrics.approved)}
          onClick={() => {
            setStatusFilter('APPROVED');
            setPage(1);
          }}
          active={statusFilter === 'APPROVED'}
        />
        <MetricCard
          icon={XCircle}
          label={t('providers.rejected')}
          value={formatNumber(metrics.rejected)}
          onClick={() => {
            setStatusFilter('REJECTED');
            setPage(1);
          }}
          active={statusFilter === 'REJECTED'}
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
            placeholder={t('providers.searchPlaceholder')}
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
              { value: 'PENDING', label: 'Pending' },
              { value: 'APPROVED', label: 'Approved' },
              { value: 'REJECTED', label: 'Rejected' },
            ]}
          />
        </div>

        {!isDemo && liveQuery.isError ? (
          <div className="p-4">
            <ErrorState message={extractApiError(liveQuery.error)} onRetry={() => liveQuery.refetch()} />
          </div>
        ) : !isDemo && liveQuery.isLoading ? (
          <TableSkeleton rows={6} cols={6} />
        ) : rows.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="overflow-x-auto px-4">
            <table className="w-full min-w-[820px] border-collapse text-left">
              <thead>
                <tr className="sr-table-head text-[13px] font-semibold">
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('providers.storeName')}</th>
                  <th className="px-3 py-3">{t('providers.provider')}</th>
                  <th className="px-3 py-3">{t('common.province')}</th>
                  <th className="px-3 py-3">{t('providers.contactPhone')}</th>
                  <th className="px-3 py-3">{t('common.status')}</th>
                  <th className="rounded-r-lg w-[116px] py-3 pl-3 pr-4 text-center">{t('common.action')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((store) => {
                  const isPending = store.moderationStatus === 'PENDING';
                  return (
                    <tr key={store.id} className="transition hover:bg-[#F8FBFF]">
                      <td className="py-3.5 pl-4 pr-3">
                        <div className="flex items-center gap-3">
                          <EntityIcon name={store.icon || 'store'} />
                          <span className="font-bold text-[#07143D]">{store.storeName}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3.5">
                        <div className="flex items-center gap-2.5">
                          <Avatar name={store.providerName} size="sm" />
                          <span className="text-[#334155]">{store.providerName}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3.5 text-[#334155]">{store.province}</td>
                      <td className="px-3 py-3.5 text-[#334155] tabular-nums">
                        {maskPhoneNumber(store.contactPhone)}
                      </td>
                      <td className="px-3 py-3.5">
                        <StatusBadge status={store.moderationStatus} />
                      </td>
                      <td className="py-3.5 pl-3 pr-4 text-center">
                        <button
                          type="button"
                          onClick={() => openDrawer(store)}
                          className={
                            isPending
                              ? 'sr-btn-primary h-8 min-w-[84px] px-4 text-[13px] cursor-pointer'
                              : 'sr-btn-outline h-8 min-w-[84px] px-4 text-[13px] cursor-pointer'
                          }
                        >
                          {isPending ? t('common.review') : t('common.view')}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        <Pagination
          page={page}
          pageSize={PAGE_SIZE}
          totalItems={totalItems}
          displayedCount={rows.length}
          unit="stores"
          onPageChange={setPage}
        />
      </section>

      {/* Store Review / Detail Drawer */}
      <DetailDrawer
        open={Boolean(activeStore)}
        onClose={closeDrawer}
        title={activeStore?.storeName || ''}
        subtitle={
          activeStore ? `${activeStore.providerName} · ${activeStore.province}` : ''
        }
        badge={activeStore && <StatusBadge status={activeStore.moderationStatus} compact />}
        footer={
          activeStore && (
            <>
              <button
                type="button"
                onClick={closeDrawer}
                className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
              >
                {t('common.close')}
              </button>
              {activeStore.moderationStatus !== 'REJECTED' && (
                <button
                  type="button"
                  onClick={() => requestDecision('REJECTED')}
                  className="inline-flex h-9 items-center gap-1.5 rounded-[10px] border border-[#FCA5A5] bg-[#FEF2F2] px-4 text-[13.5px] font-semibold text-[#DC2626] transition hover:bg-[#FEE2E2] cursor-pointer"
                >
                  <XOctagon className="h-4 w-4" />
                  Reject
                </button>
              )}
              {activeStore.moderationStatus !== 'APPROVED' && (
                <button
                  type="button"
                  onClick={() => requestDecision('APPROVED')}
                  className="sr-btn-primary inline-flex h-9 items-center gap-1.5 px-4 text-[13.5px] cursor-pointer"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  Approve store
                </button>
              )}
            </>
          )
        }
      >
        {activeStore && (
          <div className="space-y-5">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[12px] font-medium text-[#64748B]">Provider</p>
                <p className="mt-0.5 text-[14px] font-bold text-[#07143D]">
                  {activeStore.providerName}
                </p>
                {activeStore.providerEmail && (
                  <p className="text-[12px] text-[#64748B]">{activeStore.providerEmail}</p>
                )}
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="flex items-center gap-1 text-[12px] font-medium text-[#64748B]">
                  <Phone className="h-3.5 w-3.5 text-[#0057E7]" /> Contact Phone
                </p>
                <p className="mt-0.5 text-[14px] font-bold text-[#07143D]">
                  {maskPhoneNumber(activeStore.contactPhone)}
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-[#E8EEF6] p-4 space-y-2 text-[13.5px]">
              <p className="flex items-center gap-1.5 font-semibold text-[#07143D]">
                <MapPin className="h-4 w-4 text-[#0057E7]" /> Address & Location
              </p>
              <p className="text-[#334155]">
                {activeStore.addressText || `${activeStore.province}, Cambodia`}
              </p>
              {activeStore.verifiedAt && (
                <p className="text-[12px] text-[#64748B]">
                  Last reviewed: {formatDate(activeStore.verifiedAt)}
                </p>
              )}
            </div>

            {/* Verification Documents */}
            <div className="rounded-xl border border-[#E8EEF6] p-4">
              <h3 className="text-[14px] font-bold text-[#07143D]">Verification Documents</h3>
              {activeStore.documents && activeStore.documents.length > 0 ? (
                <ul className="mt-2.5 space-y-2">
                  {activeStore.documents.map((doc) => (
                    <li
                      key={doc.name}
                      className="flex items-center justify-between rounded-lg bg-[#F8FAFC] px-3 py-2 text-[13px]"
                    >
                      <span className="flex items-center gap-2 font-medium text-[#0F172A]">
                        <FileText className="h-4 w-4 text-[#0057E7]" />
                        {doc.name}
                      </span>
                      <span className="text-[12px] font-semibold text-[#475569]">{doc.status}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-1.5 text-[13px] text-[#64748B]">
                  No supplementary document files attached in the current database record.
                </p>
              )}
            </div>

            {/* Moderation Note */}
            <div>
              <label
                htmlFor="store-moderation-note"
                className="block text-[13px] font-semibold text-[#07143D]"
              >
                Moderation decision note (required for rejection)
              </label>
              <textarea
                id="store-moderation-note"
                rows={3}
                value={rejectionNote}
                onChange={(e) => {
                  setRejectionNote(e.target.value);
                  setNoteError('');
                }}
                placeholder="Enter verification notes or rejection reason..."
                className="sr-input mt-1.5 w-full p-3 text-[13.5px]"
              />
              {noteError && <p className="mt-1 text-[12.5px] font-medium text-[#DC2626]">{noteError}</p>}
            </div>

            {isDemo &&
              demoAuditLog.filter((a) => a.entityType === 'STORE' && a.entityId === activeStore.id)
                .length > 0 && (
                <div className="rounded-xl border border-[#E8EEF6] p-4">
                  <h3 className="text-[13.5px] font-bold text-[#07143D]">
                    Moderation History (Demo Session)
                  </h3>
                  <ul className="mt-2 space-y-2 text-[12.5px]">
                    {demoAuditLog
                      .filter((a) => a.entityType === 'STORE' && a.entityId === activeStore.id)
                      .map((entry) => (
                        <li key={entry.id} className="rounded-lg bg-[#F8FAFC] px-3 py-2">
                          <div className="flex items-center justify-between font-semibold text-[#07143D]">
                            <span>
                              {entry.action} · {entry.actor}
                            </span>
                            <span className="text-[11px] font-normal text-[#64748B]">
                              {formatDate(entry.timestamp)}
                            </span>
                          </div>
                          <p className="mt-0.5 text-[#475569]">{entry.detail}</p>
                        </li>
                      ))}
                  </ul>
                </div>
              )}
          </div>
        )}
      </DetailDrawer>

      <ConfirmDialog
        open={Boolean(pendingDecision)}
        onClose={() => setPendingDecision(null)}
        onConfirm={executeDecision}
        variant={pendingDecision === 'REJECTED' ? 'danger' : 'primary'}
        title={
          pendingDecision === 'APPROVED'
            ? `Approve ${activeStore?.storeName}?`
            : `Reject ${activeStore?.storeName}?`
        }
        message={
          pendingDecision === 'APPROVED'
            ? 'Approving this store marks the provider as verified so their marketplace listings can be published.'
            : `Rejection reason: "${rejectionNote.trim()}". The provider will see this note and must address it before re-review.`
        }
        confirmLabel={pendingDecision === 'APPROVED' ? 'Confirm approval' : 'Confirm rejection'}
        loading={reviewMutation.isPending}
      />
    </div>
  );
}
