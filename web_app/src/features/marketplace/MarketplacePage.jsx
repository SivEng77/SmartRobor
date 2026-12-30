import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  ShoppingCart,
  Clock,
  BadgeCheck,
  XCircle,
  Store,
  CheckCircle2,
  XOctagon,
  ImageOff,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { StatusBadge } from '../../components/common/StatusBadge';
import { Pagination } from '../../components/common/Pagination';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import { formatDate, formatNumber, formatUnitPrice } from '../../utils/formatters';

const PAGE_SIZE = 6;

const TYPE_LABELS = {
  PRODUCT: 'Product',
  SERVICE: 'Service',
  RENTAL: 'Rental',
};

function ListingThumb({ src, alt, large = false }) {
  const [failed, setFailed] = useState(false);

  if (!src || failed) {
    return (
      <div
        className={`flex shrink-0 items-center justify-center rounded-lg bg-[#E6F2FF] text-[#0057E7] ${
          large ? 'h-48 w-full' : 'h-10 w-14'
        }`}
      >
        <ImageOff className={large ? 'h-8 w-8' : 'h-4 w-4'} />
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt}
      onError={() => setFailed(true)}
      className={`shrink-0 rounded-lg border border-[#E2E8F0] object-cover ${
        large ? 'h-48 w-full' : 'h-10 w-[62px]'
      }`}
    />
  );
}

export function MarketplacePage() {
  const { isDemo } = useAuth();
  const { demoListings, demoTotals, demoAuditLog, demoReviewListing } = useApp();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [page, setPage] = useState(1);

  const initialReviewListing = useMemo(() => {
    const reviewId = searchParams.get('review');
    return reviewId && isDemo ? demoListings.find((l) => l.id === reviewId) || null : null;
  }, [searchParams, isDemo, demoListings]);

  const [activeListing, setActiveListing] = useState(initialReviewListing);
  const [moderationNote, setModerationNote] = useState(initialReviewListing?.moderationNote || '');
  const [noteError, setNoteError] = useState('');
  const [pendingDecision, setPendingDecision] = useState(null);

  const liveQuery = useQuery({
    queryKey: ['admin-listings', { search, typeFilter, statusFilter, page }],
    queryFn: () =>
      liveAdminApi.getListings({
        search: search.trim() || undefined,
        type: typeFilter !== 'ALL' ? typeFilter : undefined,
        status: statusFilter !== 'ALL' ? statusFilter : undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, decision, note }) => liveAdminApi.reviewListing(id, decision, note),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ['admin-listings'] });
      queryClient.invalidateQueries({ queryKey: ['admin-dashboard'] });
      toast.success(
        vars.decision === 'PUBLISHED'
          ? 'Listing approved and published'
          : 'Listing rejected'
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
    const list = demoListings.filter((l) => {
      if (q && !l.title.toLowerCase().includes(q) && !l.storeName.toLowerCase().includes(q)) {
        return false;
      }
      if (typeFilter !== 'ALL' && l.listingType !== typeFilter) return false;
      if (statusFilter !== 'ALL' && l.publicationStatus !== statusFilter) return false;
      return true;
    });
    const isUnfiltered = !q && typeFilter === 'ALL' && statusFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.listings.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.listings };
  }, [demoListings, demoTotals.listings, search, typeFilter, statusFilter, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = isDemo ? demoFiltered.items : liveQuery.data?.items || [];
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  function openDrawer(listing) {
    setActiveListing(listing);
    setModerationNote(listing.moderationNote || '');
    setNoteError('');
  }

  function closeDrawer() {
    setActiveListing(null);
    setModerationNote('');
    setNoteError('');
    if (searchParams.has('review')) {
      const next = new URLSearchParams(searchParams);
      next.delete('review');
      setSearchParams(next, { replace: true });
    }
  }

  function requestDecision(decision) {
    setNoteError('');
    if (decision === 'REJECTED' && !moderationNote.trim()) {
      setNoteError('Please enter a reason before rejecting this listing.');
      return;
    }
    setPendingDecision(decision);
  }

  function executeDecision() {
    if (!activeListing || !pendingDecision) return;
    if (isDemo) {
      demoReviewListing(activeListing.id, pendingDecision, moderationNote.trim());
      toast.success(
        pendingDecision === 'PUBLISHED'
          ? `${activeListing.title} published to Marketplace`
          : `${activeListing.title} rejected`
      );
      setPendingDecision(null);
      closeDrawer();
      return;
    }
    reviewMutation.mutate({
      id: activeListing.id,
      decision: pendingDecision,
      note: moderationNote.trim() || null,
    });
  }

  return (
    <div>
      <PageHeader title={t('marketplace.title')} subtitle={t('marketplace.subtitle')} />

      {/* KPI Cards (matching 06-Marketplace.webp with trailing cart icons) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={ShoppingCart}
          trailingIcon={ShoppingCart}
          label={t('marketplace.totalListings')}
          value={formatNumber(metrics.total)}
          onClick={() => {
            setStatusFilter('ALL');
            setPage(1);
          }}
          active={statusFilter === 'ALL'}
        />
        <MetricCard
          icon={Clock}
          trailingIcon={ShoppingCart}
          label={t('marketplace.pending')}
          value={formatNumber(metrics.pending)}
          onClick={() => {
            setStatusFilter('PENDING');
            setPage(1);
          }}
          active={statusFilter === 'PENDING'}
        />
        <MetricCard
          icon={BadgeCheck}
          trailingIcon={ShoppingCart}
          label={t('marketplace.published')}
          value={formatNumber(metrics.published)}
          onClick={() => {
            setStatusFilter('PUBLISHED');
            setPage(1);
          }}
          active={statusFilter === 'PUBLISHED'}
        />
        <MetricCard
          icon={XCircle}
          trailingIcon={ShoppingCart}
          label={t('marketplace.rejected')}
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
            placeholder={t('marketplace.searchPlaceholder')}
          />
          <FilterSelect
            value={typeFilter}
            onChange={(v) => {
              setTypeFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by listing type"
            options={[
              { value: 'ALL', label: t('common.allTypes') },
              { value: 'PRODUCT', label: 'Product' },
              { value: 'SERVICE', label: 'Service' },
              { value: 'RENTAL', label: 'Rental' },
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
              { value: 'PUBLISHED', label: 'Published' },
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
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('marketplace.listing')}</th>
                  <th className="px-3 py-3">{t('marketplace.store')}</th>
                  <th className="px-3 py-3">{t('marketplace.type')}</th>
                  <th className="px-3 py-3">{t('marketplace.unitPrice')}</th>
                  <th className="px-3 py-3">{t('common.status')}</th>
                  <th className="rounded-r-lg w-[116px] py-3 pl-3 pr-4 text-center">{t('common.action')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((item) => {
                  const isPending = item.publicationStatus === 'PENDING';
                  return (
                    <tr key={item.id} className="transition hover:bg-[#F8FBFF]">
                      <td className="py-3 pl-4 pr-3">
                        <div className="flex items-center gap-3">
                          <ListingThumb src={item.imageUrl} alt={item.title} />
                          <span className="font-bold text-[#07143D]">{item.title}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex items-center gap-2.5">
                          <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#E6F2FF] text-[#0057E7]">
                            <Store className="h-3.5 w-3.5" />
                          </span>
                          <span className="text-[#334155]">{item.storeName}</span>
                        </div>
                      </td>
                      <td className="px-3 py-3 text-[#334155]">
                        {TYPE_LABELS[item.listingType] || item.listingType}
                      </td>
                      <td className="px-3 py-3 font-medium text-[#0F172A] tabular-nums">
                        {formatUnitPrice(item.unitPrice, item.unitLabel)}
                      </td>
                      <td className="px-3 py-3">
                        <StatusBadge status={item.publicationStatus} />
                      </td>
                      <td className="py-3 pl-3 pr-4 text-center">
                        <button
                          type="button"
                          onClick={() => openDrawer(item)}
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
          unit="listings"
          onPageChange={setPage}
        />
      </section>

      {/* Listing Detail & Review Drawer */}
      <DetailDrawer
        open={Boolean(activeListing)}
        onClose={closeDrawer}
        title={activeListing?.title || ''}
        subtitle={
          activeListing ? `${activeListing.storeName} · ${activeListing.province || 'Cambodia'}` : ''
        }
        badge={activeListing && <StatusBadge status={activeListing.publicationStatus} compact />}
        footer={
          activeListing && (
            <>
              <button
                type="button"
                onClick={closeDrawer}
                className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
              >
                {t('common.close')}
              </button>
              {activeListing.publicationStatus !== 'REJECTED' && (
                <button
                  type="button"
                  onClick={() => requestDecision('REJECTED')}
                  className="inline-flex h-9 items-center gap-1.5 rounded-[10px] border border-[#FCA5A5] bg-[#FEF2F2] px-4 text-[13.5px] font-semibold text-[#DC2626] hover:bg-[#FEE2E2] cursor-pointer"
                >
                  <XOctagon className="h-4 w-4" />
                  {activeListing.publicationStatus === 'PUBLISHED' ? 'Unpublish / Reject' : 'Reject'}
                </button>
              )}
              {activeListing.publicationStatus !== 'PUBLISHED' && (
                <button
                  type="button"
                  onClick={() => requestDecision('PUBLISHED')}
                  className="sr-btn-primary inline-flex h-9 items-center gap-1.5 px-4 text-[13.5px] cursor-pointer"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  Approve & Publish
                </button>
              )}
            </>
          )
        }
      >
        {activeListing && (
          <div className="space-y-5">
            <ListingThumb src={activeListing.imageUrl} alt={activeListing.title} large />

            <div className="grid grid-cols-2 gap-3 text-[13px]">
              <div className="rounded-xl border border-[#E8EEF6] p-3">
                <p className="text-[#64748B]">Unit Price</p>
                <p className="mt-0.5 text-[15px] font-bold text-[#07143D]">
                  {formatUnitPrice(activeListing.unitPrice, activeListing.unitLabel)}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3">
                <p className="text-[#64748B]">Listing Type</p>
                <p className="mt-0.5 text-[15px] font-bold text-[#07143D]">
                  {TYPE_LABELS[activeListing.listingType] || activeListing.listingType}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3">
                <p className="text-[#64748B]">Availability</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {activeListing.quantityAvailable ?? 0} available (min order{' '}
                  {activeListing.minOrderQuantity ?? 1})
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3">
                <p className="text-[#64748B]">Category</p>
                <p className="mt-0.5 font-bold text-[#07143D]">
                  {activeListing.categoryName || 'General'}
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-[#E8EEF6] p-4 space-y-2 text-[13.5px]">
              <h3 className="font-bold text-[#07143D]">Description</h3>
              <p className="leading-relaxed text-[#334155]">
                {activeListing.description || 'No description provided.'}
              </p>
              <div className="pt-2 text-[12px] text-[#64748B]">
                Store: <strong className="text-[#07143D]">{activeListing.storeName}</strong>
                {activeListing.providerName ? ` (${activeListing.providerName})` : ''} · Submitted{' '}
                {formatDate(activeListing.createdAt)}
              </div>
            </div>

            <div>
              <label
                htmlFor="listing-moderation-note"
                className="block text-[13px] font-semibold text-[#07143D]"
              >
                Moderation note (required when rejecting)
              </label>
              <textarea
                id="listing-moderation-note"
                rows={3}
                value={moderationNote}
                onChange={(e) => {
                  setModerationNote(e.target.value);
                  setNoteError('');
                }}
                placeholder="Add quality check notes or reason for rejection..."
                className="sr-input mt-1.5 w-full p-3 text-[13.5px]"
              />
              {noteError && <p className="mt-1 text-[12.5px] font-medium text-[#DC2626]">{noteError}</p>}
            </div>

            {isDemo &&
              demoAuditLog.filter((a) => a.entityType === 'LISTING' && a.entityId === activeListing.id)
                .length > 0 && (
                <div className="rounded-xl border border-[#E8EEF6] p-4">
                  <h3 className="text-[13.5px] font-bold text-[#07143D]">
                    Moderation History (Demo Session)
                  </h3>
                  <ul className="mt-2 space-y-2 text-[12.5px]">
                    {demoAuditLog
                      .filter((a) => a.entityType === 'LISTING' && a.entityId === activeListing.id)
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
          pendingDecision === 'PUBLISHED'
            ? `Publish "${activeListing?.title}"?`
            : `Reject "${activeListing?.title}"?`
        }
        message={
          pendingDecision === 'PUBLISHED'
            ? 'This listing will immediately become visible to entrepreneurs in the SmartRobor Marketplace.'
            : `Reason: "${moderationNote.trim()}". The listing will be hidden from the marketplace.`
        }
        confirmLabel={pendingDecision === 'PUBLISHED' ? 'Confirm & Publish' : 'Confirm rejection'}
        loading={reviewMutation.isPending}
      />
    </div>
  );
}
