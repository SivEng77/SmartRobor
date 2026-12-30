import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  Layers,
  BarChart3,
  FileText,
  MapPin,
  Plus,
  TrendingUp,
  Gavel,
  Info,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { EntityIcon } from '../../components/common/EntityIcon';
import { Pagination } from '../../components/common/Pagination';
import { Modal } from '../../components/common/Modal';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import {
  CAMBODIA_PROVINCES,
  formatDate,
  formatNumber,
  formatUsdRange,
} from '../../utils/formatters';

const PAGE_SIZE = 6;

function BenchmarkTypeBadge({ type }) {
  const isReg = type === 'REGULATORY_FEE';
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E6F2FF] px-3 py-1 text-[12.5px] font-semibold text-[#0057E7]">
      {isReg ? <Gavel className="h-3.5 w-3.5" /> : <TrendingUp className="h-3.5 w-3.5" />}
      <span>{isReg ? 'Regulatory fee' : 'Market price'}</span>
    </span>
  );
}

export function MarketBenchmarksPage() {
  const { isDemo } = useAuth();
  const { demoBenchmarks, demoTotals, demoSaveBenchmark } = useApp();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [provinceFilter, setProvinceFilter] = useState('ALL');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [page, setPage] = useState(1);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [viewingBenchmark, setViewingBenchmark] = useState(null);
  const [formError, setFormError] = useState('');
  const [form, setForm] = useState({
    itemName: '',
    itemNameKm: '',
    categoryName: '',
    benchmarkType: 'MARKET_PRICE',
    province: 'Phnom Penh',
    minCostUsd: '',
    maxCostUsd: '',
    unitLabel: '',
    sourceOrg: '',
    sourceUrl: '',
    lastVerifiedAt: '2026-12-28',
    notes: '',
  });

  const liveQuery = useQuery({
    queryKey: ['admin-benchmarks', { search, provinceFilter, typeFilter, page }],
    queryFn: () =>
      liveAdminApi.getBenchmarks({
        search: search.trim() || undefined,
        province: provinceFilter !== 'ALL' ? provinceFilter : undefined,
        type: typeFilter !== 'ALL' ? typeFilter : undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const saveMutation = useMutation({
    mutationFn: ({ id, payload }) =>
      id ? liveAdminApi.updateBenchmark(id, payload) : liveAdminApi.createBenchmark(payload),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ['admin-benchmarks'] });
      toast.success(vars.id ? 'Benchmark updated successfully' : 'Benchmark added successfully');
      setModalOpen(false);
    },
    onError: (err) => setFormError(extractApiError(err)),
  });

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = demoBenchmarks.filter((b) => {
      if (q && !b.itemName.toLowerCase().includes(q) && !b.province.toLowerCase().includes(q)) {
        return false;
      }
      if (provinceFilter !== 'ALL' && b.province !== provinceFilter) return false;
      if (typeFilter !== 'ALL' && b.benchmarkType !== typeFilter) return false;
      return true;
    });
    const isUnfiltered = !q && provinceFilter === 'ALL' && typeFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.benchmarks.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.benchmarks };
  }, [demoBenchmarks, demoTotals.benchmarks, search, provinceFilter, typeFilter, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = isDemo ? demoFiltered.items : liveQuery.data?.items || [];
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  function openAdd() {
    setEditing(null);
    setFormError('');
    setForm({
      itemName: '',
      itemNameKm: '',
      categoryName: '',
      benchmarkType: 'MARKET_PRICE',
      province: 'Phnom Penh',
      minCostUsd: '',
      maxCostUsd: '',
      unitLabel: 'kg',
      sourceOrg: '',
      sourceUrl: '',
      lastVerifiedAt: new Date().toISOString().slice(0, 10),
      notes: '',
    });
    setModalOpen(true);
  }

  function openEdit(item) {
    setEditing(item);
    setFormError('');
    setForm({
      itemName: item.itemName || '',
      itemNameKm: item.itemNameKm || '',
      categoryName: item.categoryName || '',
      benchmarkType: item.benchmarkType || 'MARKET_PRICE',
      province: item.province || 'Phnom Penh',
      minCostUsd: String(item.minCostUsd ?? ''),
      maxCostUsd: String(item.maxCostUsd ?? ''),
      unitLabel: item.unitLabel || '',
      sourceOrg: item.sourceOrg || '',
      sourceUrl: item.sourceUrl || '',
      lastVerifiedAt: item.lastVerifiedAt || new Date().toISOString().slice(0, 10),
      notes: item.notes || '',
    });
    setModalOpen(true);
  }

  function handleSubmit(e) {
    e.preventDefault();
    setFormError('');

    const minVal = Number(form.minCostUsd);
    const maxVal = Number(form.maxCostUsd);

    if (!form.itemName.trim()) {
      setFormError('Item name (English) is required.');
      return;
    }
    if (!form.province.trim()) {
      setFormError('Province is required.');
      return;
    }
    if (form.minCostUsd === '' || Number.isNaN(minVal) || minVal < 0) {
      setFormError('Minimum price must be a non-negative number.');
      return;
    }
    if (form.maxCostUsd === '' || Number.isNaN(maxVal) || maxVal < 0) {
      setFormError('Maximum price must be a non-negative number.');
      return;
    }
    if (minVal > maxVal) {
      setFormError('Minimum price cannot exceed maximum price.');
      return;
    }
    if (!form.unitLabel.trim()) {
      setFormError('Unit label is required (e.g. kg, month, permit, pack, day).');
      return;
    }
    if (!form.sourceOrg.trim()) {
      setFormError('Data source organization is required for auditability.');
      return;
    }
    if (!form.lastVerifiedAt) {
      setFormError('Verification date is required.');
      return;
    }

    const payload = {
      itemName: form.itemName.trim(),
      itemNameKm: form.itemNameKm.trim() || null,
      categoryName: form.categoryName.trim() || null,
      benchmarkType: form.benchmarkType,
      province: form.province,
      minCostUsd: minVal,
      maxCostUsd: maxVal,
      unitLabel: form.unitLabel.trim(),
      sourceOrg: form.sourceOrg.trim(),
      sourceUrl: form.sourceUrl.trim() || null,
      lastVerifiedAt: form.lastVerifiedAt,
      notes: form.notes.trim() || null,
    };

    if (isDemo) {
      demoSaveBenchmark(payload, editing?.id || null);
      toast.success(
        editing ? 'Benchmark updated in Demo mode' : 'Benchmark added to Demo mode'
      );
      setModalOpen(false);
      return;
    }

    saveMutation.mutate({ id: editing?.id || null, payload });
  }

  return (
    <div>
      <PageHeader
        title={t('benchmarks.title')}
        subtitle={t('benchmarks.subtitle')}
        action={
          <button
            type="button"
            onClick={openAdd}
            className="sr-btn-primary inline-flex h-10 items-center gap-1.5 px-4 text-[13.5px] cursor-pointer"
          >
            <Plus className="h-4 w-4" strokeWidth={2.5} />
            {t('benchmarks.addBenchmark')}
          </button>
        }
      />

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={Layers}
          label={t('benchmarks.totalBenchmarks')}
          value={formatNumber(metrics.total)}
          onClick={() => {
            setTypeFilter('ALL');
            setPage(1);
          }}
          active={typeFilter === 'ALL'}
        />
        <MetricCard
          icon={BarChart3}
          label={t('benchmarks.marketPrices')}
          value={formatNumber(metrics.marketPrices)}
          onClick={() => {
            setTypeFilter('MARKET_PRICE');
            setPage(1);
          }}
          active={typeFilter === 'MARKET_PRICE'}
        />
        <MetricCard
          icon={FileText}
          label={t('benchmarks.regulatoryFees')}
          value={formatNumber(metrics.regulatoryFees)}
          onClick={() => {
            setTypeFilter('REGULATORY_FEE');
            setPage(1);
          }}
          active={typeFilter === 'REGULATORY_FEE'}
        />
        <MetricCard
          icon={MapPin}
          label={t('benchmarks.provinces')}
          value={formatNumber(metrics.provinces)}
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
            placeholder={t('benchmarks.searchPlaceholder')}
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
            value={typeFilter}
            onChange={(v) => {
              setTypeFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by benchmark type"
            options={[
              { value: 'ALL', label: t('common.allTypes') },
              { value: 'MARKET_PRICE', label: 'Market price' },
              { value: 'REGULATORY_FEE', label: 'Regulatory fee' },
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
            <table className="w-full min-w-[840px] border-collapse text-left">
              <thead>
                <tr className="sr-table-head text-[13px] font-semibold">
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('benchmarks.item')}</th>
                  <th className="px-3 py-3">{t('benchmarks.type')}</th>
                  <th className="px-3 py-3">{t('common.province')}</th>
                  <th className="px-3 py-3">{t('benchmarks.usdRange')}</th>
                  <th className="px-3 py-3">{t('benchmarks.unit')}</th>
                  <th className="px-3 py-3">{t('benchmarks.verified')}</th>
                  <th className="rounded-r-lg w-[112px] py-3 pl-3 pr-4 text-center">{t('common.action')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((b) => (
                  <tr
                    key={b.id}
                    onClick={() => setViewingBenchmark(b)}
                    className="transition hover:bg-[#F8FBFF] cursor-pointer"
                  >
                    <td className="py-3.5 pl-4 pr-3">
                      <div className="flex items-center gap-3" title={b.sourceOrg || undefined}>
                        <EntityIcon name={b.icon || 'store'} />
                        <span className="font-bold text-[#07143D]">{b.itemName}</span>
                      </div>
                    </td>
                    <td className="px-3 py-3.5">
                      <BenchmarkTypeBadge type={b.benchmarkType} />
                    </td>
                    <td className="px-3 py-3.5 text-[#334155]">{b.province}</td>
                    <td className="px-3 py-3.5 font-semibold text-[#07143D] tabular-nums">
                      {formatUsdRange(b.minCostUsd, b.maxCostUsd)}
                    </td>
                    <td className="px-3 py-3.5 text-[#334155]">{b.unitLabel}</td>
                    <td className="px-3 py-3.5">
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E6F9EE] px-3 py-1 text-[12.5px] font-semibold text-[#16A34A] whitespace-nowrap">
                        <span className="h-1.5 w-1.5 rounded-full bg-[#16A34A]" />
                        {formatDate(b.lastVerifiedAt)}
                      </span>
                    </td>
                    <td className="py-3.5 pl-3 pr-4 text-center">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          openEdit(b);
                        }}
                        className="sr-btn-primary h-8 min-w-[74px] px-4 text-[13px] cursor-pointer"
                      >
                        {t('common.edit')}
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
          unit="benchmarks"
          onPageChange={setPage}
        />
      </section>

      {/* Add / Edit Benchmark Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? 'Edit Market Benchmark' : 'Add Market Benchmark'}
        subtitle="Maintain verified Cambodian provincial reference costs (USD)."
        maxWidth="max-w-xl"
        footer={
          <>
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
            >
              {t('common.cancel')}
            </button>
            <button
              type="submit"
              form="benchmark-form"
              disabled={saveMutation.isPending}
              className="sr-btn-primary h-9 px-4 text-[13.5px] cursor-pointer disabled:opacity-60"
            >
              {editing ? t('common.saveChanges') : t('benchmarks.addBenchmark')}
            </button>
          </>
        }
      >
        <form id="benchmark-form" onSubmit={handleSubmit} className="space-y-4">
          {isDemo && (
            <div className="flex items-start gap-2 rounded-xl border border-[#DCEEFF] bg-[#F5FAFF] px-3.5 py-2.5 text-[12px] text-[#334155]">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#0057E7]" />
              <span>
                Demo mode edits are kept locally in memory and are never treated as verified
                production research data.
              </span>
            </div>
          )}

          {formError && (
            <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-2.5 text-[13px] text-[#B91C1C]">
              {formError}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Item name (English) *
              </label>
              <input
                type="text"
                value={form.itemName}
                onChange={(e) => setForm((f) => ({ ...f, itemName: e.target.value }))}
                placeholder="e.g. Coffee beans"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Item name (Khmer)
              </label>
              <input
                type="text"
                value={form.itemNameKm}
                onChange={(e) => setForm((f) => ({ ...f, itemNameKm: e.target.value }))}
                placeholder="ឧ. គ្រាប់កាហ្វេ"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Benchmark type *
              </label>
              <select
                value={form.benchmarkType}
                onChange={(e) => setForm((f) => ({ ...f, benchmarkType: e.target.value }))}
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              >
                <option value="MARKET_PRICE">Market price</option>
                <option value="REGULATORY_FEE">Regulatory fee</option>
              </select>
            </div>

            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">Province *</label>
              <select
                value={form.province}
                onChange={(e) => setForm((f) => ({ ...f, province: e.target.value }))}
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              >
                {CAMBODIA_PROVINCES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Min price (USD) *
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.minCostUsd}
                onChange={(e) => setForm((f) => ({ ...f, minCostUsd: e.target.value }))}
                placeholder="8"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Max price (USD) *
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.maxCostUsd}
                onChange={(e) => setForm((f) => ({ ...f, maxCostUsd: e.target.value }))}
                placeholder="12"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">Unit *</label>
              <input
                type="text"
                value={form.unitLabel}
                onChange={(e) => setForm((f) => ({ ...f, unitLabel: e.target.value }))}
                placeholder="kg / month / permit"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Data source organization *
              </label>
              <input
                type="text"
                value={form.sourceOrg}
                onChange={(e) => setForm((f) => ({ ...f, sourceOrg: e.target.value }))}
                placeholder="e.g. Ministry of Commerce / OWSO"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Verified date *
              </label>
              <input
                type="date"
                value={form.lastVerifiedAt}
                onChange={(e) => setForm((f) => ({ ...f, lastVerifiedAt: e.target.value }))}
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
          </div>

          <div>
            <label className="block text-[13px] font-semibold text-[#07143D]">
              Source URL (optional)
            </label>
            <input
              type="url"
              value={form.sourceUrl}
              onChange={(e) => setForm((f) => ({ ...f, sourceUrl: e.target.value }))}
              placeholder="https://..."
              className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
            />
          </div>

          <div>
            <label className="block text-[13px] font-semibold text-[#07143D]">Notes</label>
            <textarea
              rows={2}
              value={form.notes}
              onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))}
              placeholder="Context on price range, seasonal factors, or verification methodology..."
              className="sr-input mt-1.5 w-full p-3 text-[13.5px]"
            />
          </div>
        </form>
      </Modal>

      {/* Benchmark Detail Drawer */}
      <DetailDrawer
        open={Boolean(viewingBenchmark)}
        onClose={() => setViewingBenchmark(null)}
        title={viewingBenchmark?.itemName || ''}
        subtitle={
          viewingBenchmark
            ? `${viewingBenchmark.province}${viewingBenchmark.itemNameKm ? ` · ${viewingBenchmark.itemNameKm}` : ''}`
            : ''
        }
        badge={viewingBenchmark && <BenchmarkTypeBadge type={viewingBenchmark.benchmarkType} />}
        footer={
          viewingBenchmark && (
            <>
              <button
                type="button"
                onClick={() => setViewingBenchmark(null)}
                className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
              >
                {t('common.close')}
              </button>
              <button
                type="button"
                onClick={() => {
                  const target = viewingBenchmark;
                  setViewingBenchmark(null);
                  openEdit(target);
                }}
                className="sr-btn-primary h-9 px-4 text-[13.5px] cursor-pointer"
              >
                {t('common.edit')}
              </button>
            </>
          )
        }
      >
        {viewingBenchmark && (
          <div className="space-y-4">
            {isDemo && (
              <div className="flex items-start gap-2 rounded-xl border border-[#DCEEFF] bg-[#F5FAFF] px-3.5 py-2.5 text-[12.5px] text-[#334155]">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#0057E7]" />
                <span>
                  Synthetic demo benchmark value — illustrative only, not verified production
                  research data. Editing does not trigger AI model retraining.
                </span>
              </div>
            )}
            <div className="grid grid-cols-2 gap-3 text-[13px]">
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">USD Reference Range</p>
                <p className="mt-0.5 text-[16px] font-bold text-[#07143D]">
                  {formatUsdRange(viewingBenchmark.minCostUsd, viewingBenchmark.maxCostUsd)} /{' '}
                  {viewingBenchmark.unitLabel}
                </p>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <p className="text-[#64748B]">Verified Date</p>
                <p className="mt-0.5 text-[15px] font-bold text-[#16A34A]">
                  {formatDate(viewingBenchmark.lastVerifiedAt)}
                </p>
              </div>
            </div>
            <div className="rounded-xl border border-[#E8EEF6] p-4 space-y-2 text-[13.5px]">
              <p>
                <span className="font-semibold text-[#07143D]">Data Source:</span>{' '}
                <span className="text-[#334155]">{viewingBenchmark.sourceOrg || '—'}</span>
              </p>
              {viewingBenchmark.categoryName && (
                <p>
                  <span className="font-semibold text-[#07143D]">Category:</span>{' '}
                  <span className="text-[#334155]">{viewingBenchmark.categoryName}</span>
                </p>
              )}
              {viewingBenchmark.sourceUrl && (
                <p>
                  <span className="font-semibold text-[#07143D]">Reference URL:</span>{' '}
                  <a
                    href={viewingBenchmark.sourceUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="text-[#0057E7] hover:underline break-all"
                  >
                    {viewingBenchmark.sourceUrl}
                  </a>
                </p>
              )}
              {viewingBenchmark.notes && (
                <p className="pt-1 text-[#334155]">{viewingBenchmark.notes}</p>
              )}
            </div>
          </div>
        )}
      </DetailDrawer>
    </div>
  );
}
