import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  Sparkles,
  Briefcase,
  CheckCircle2,
  Layers,
  ChevronRight,
  ArrowDown,
  ArrowUp,
  BarChart3,
  AlertTriangle,
  ClipboardCheck,
  Check,
  Info,
} from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { EntityIcon } from '../../components/common/EntityIcon';
import { Pagination } from '../../components/common/Pagination';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import { formatCurrency, formatDate, formatNumber } from '../../utils/formatters';

const PAGE_SIZE = 5;

function normalizeStringList(val) {
  if (!val) return [];
  if (typeof val === 'string') {
    const trimmed = val.trim();
    if (!trimmed) return [];
    if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
      try {
        return normalizeStringList(JSON.parse(trimmed));
      } catch {
        return [trimmed];
      }
    }
    return [trimmed];
  }
  if (Array.isArray(val)) {
    return val.map((item) =>
      typeof item === 'string' ? item : item?.text || item?.label || item?.title || JSON.stringify(item)
    );
  }
  if (typeof val === 'object') {
    return Object.entries(val).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`);
  }
  return [];
}

export function AiBusinessIdeasPage() {
  const { isDemo } = useAuth();
  const { demoIdeas, demoTotals } = useApp();
  const { t } = useTranslation();
  const [searchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [selectionFilter, setSelectionFilter] = useState('ALL');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState(null);

  const liveQuery = useQuery({
    queryKey: ['admin-ideas', { search, selectionFilter, sortDir, page }],
    queryFn: () =>
      liveAdminApi.getIdeas({
        search: search.trim() || undefined,
        selected:
          selectionFilter === 'SELECTED'
            ? true
            : selectionFilter === 'UNSELECTED'
              ? false
              : undefined,
        sort: `createdAt,${sortDir}`,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    let list = demoIdeas.filter((idea) => {
      if (
        q &&
        !idea.title.toLowerCase().includes(q) &&
        !idea.projectTitle.toLowerCase().includes(q)
      ) {
        return false;
      }
      if (selectionFilter === 'SELECTED' && !idea.selectedByOwner) return false;
      if (selectionFilter === 'UNSELECTED' && idea.selectedByOwner) return false;
      return true;
    });
    list = [...list].sort((a, b) => {
      const diff = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
      return sortDir === 'desc' ? -diff : diff;
    });
    const isUnfiltered = !q && selectionFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.ideas.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.ideas };
  }, [demoIdeas, demoTotals.ideas, search, selectionFilter, sortDir, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = useMemo(
    () => (isDemo ? demoFiltered.items : liveQuery.data?.items || []),
    [isDemo, demoFiltered.items, liveQuery.data?.items]
  );
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  const activeIdea = useMemo(() => {
    if (!rows.length) return null;
    if (selectedId) {
      const match = rows.find((r) => r.id === selectedId);
      if (match) return match;
    }
    return rows[0];
  }, [rows, selectedId]);

  const assumptions = normalizeStringList(activeIdea?.assumptions || activeIdea?.assumptionsJson);
  const risks = normalizeStringList(activeIdea?.risks || activeIdea?.risksJson);
  const checklist = normalizeStringList(
    activeIdea?.validationChecklist || activeIdea?.validationChecklistJson
  );

  return (
    <div>
      <PageHeader title={t('ideas.title')} subtitle={t('ideas.subtitle')} />

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={Sparkles}
          label={t('ideas.totalIdeas')}
          value={formatNumber(metrics.total)}
        />
        <MetricCard
          icon={Briefcase}
          label={t('ideas.projectsWithIdeas')}
          value={formatNumber(metrics.projectsWithIdeas)}
        />
        <MetricCard
          icon={CheckCircle2}
          label={t('ideas.selectedIdeas')}
          value={formatNumber(metrics.selectedIdeas)}
          onClick={() => {
            setSelectionFilter((f) => (f === 'SELECTED' ? 'ALL' : 'SELECTED'));
            setPage(1);
          }}
          active={selectionFilter === 'SELECTED'}
        />
        <MetricCard
          icon={Layers}
          label={t('ideas.ideasPerProject')}
          value={
            metrics.ideasPerProject !== undefined && metrics.ideasPerProject !== null
              ? Number(metrics.ideasPerProject).toFixed(1)
              : '0.0'
          }
        />
      </section>

      {/* Master-Detail Split Layout */}
      <section className="mt-5 grid grid-cols-1 gap-4 xl:grid-cols-[1.45fr_1fr]">
        {/* Left List Card */}
        <div className="sr-card flex flex-col overflow-hidden">
          <div className="flex flex-wrap items-center gap-3 p-4">
            <SearchInput
              value={search}
              onChange={(v) => {
                setSearch(v);
                setPage(1);
              }}
              placeholder={t('ideas.searchPlaceholder')}
            />
            <FilterSelect
              value={selectionFilter}
              onChange={(v) => {
                setSelectionFilter(v);
                setPage(1);
              }}
              ariaLabel="Filter by selection"
              options={[
                { value: 'ALL', label: t('common.allIdeas') },
                { value: 'SELECTED', label: 'Selected by owner' },
                { value: 'UNSELECTED', label: 'Unselected' },
              ]}
            />
          </div>

          {!isDemo && liveQuery.isError ? (
            <div className="p-4">
              <ErrorState
                message={extractApiError(liveQuery.error)}
                onRetry={() => liveQuery.refetch()}
              />
            </div>
          ) : !isDemo && liveQuery.isLoading ? (
            <TableSkeleton rows={5} cols={3} />
          ) : rows.length === 0 ? (
            <EmptyState />
          ) : (
            <div className="flex-1 overflow-x-auto px-4">
              <table className="w-full min-w-[480px] border-collapse text-left">
                <thead>
                  <tr className="sr-table-head text-[13px] font-semibold">
                    <th className="rounded-l-lg py-3 pl-4 pr-3">{t('ideas.idea')}</th>
                    <th className="px-3 py-3">{t('ideas.project')}</th>
                    <th className="px-3 py-3">
                      <button
                        type="button"
                        onClick={() => setSortDir((d) => (d === 'desc' ? 'asc' : 'desc'))}
                        className="inline-flex items-center gap-1 font-semibold text-[#07143D] hover:text-[#0057E7] cursor-pointer"
                      >
                        {t('ideas.created')}
                        {sortDir === 'desc' ? (
                          <ArrowDown className="h-3.5 w-3.5" />
                        ) : (
                          <ArrowUp className="h-3.5 w-3.5" />
                        )}
                      </button>
                    </th>
                    <th className="rounded-r-lg w-8 py-3 pr-3" />
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                  {rows.map((idea) => {
                    const isSelectedRow = activeIdea?.id === idea.id;
                    return (
                      <tr
                        key={idea.id}
                        onClick={() => setSelectedId(idea.id)}
                        className={`transition cursor-pointer ${
                          isSelectedRow
                            ? 'bg-[#DFF0FF]'
                            : 'hover:bg-[#F5FAFF]'
                        }`}
                      >
                        <td
                          className={`py-3.5 pl-4 pr-3 ${
                            isSelectedRow
                              ? 'border-l-4 border-[#0057E7] rounded-l-lg'
                              : 'border-l-4 border-transparent'
                          }`}
                        >
                          <div className="flex items-center gap-3">
                            <EntityIcon
                              name={idea.icon || 'coffee'}
                              className={isSelectedRow ? 'bg-[#C7E3FF]' : ''}
                            />
                            <span className="font-bold text-[#07143D]">{idea.title}</span>
                          </div>
                        </td>
                        <td className="px-3 py-3.5 text-[#334155]">{idea.projectTitle}</td>
                        <td className="px-3 py-3.5 text-[#334155] whitespace-nowrap">
                          {formatDate(idea.createdAt)}
                        </td>
                        <td className="py-3.5 pr-3 text-right">
                          <ChevronRight className="inline h-4 w-4 text-[#07143D]" />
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
            unit="ideas"
            compactLabel
            onPageChange={setPage}
          />
        </div>

        {/* Right Detail Panel */}
        <div className="sr-card flex flex-col p-6">
          {!activeIdea ? (
            <EmptyState
              icon={Sparkles}
              title="Select an AI business idea"
              description="Click any idea on the left to inspect its assumptions, risks, and validation checklist."
            />
          ) : (
            <div className="space-y-5">
              {/* Top header */}
              <div>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <h2 className="text-[22px] font-bold tracking-[-0.02em] text-[#07143D] leading-tight">
                    {activeIdea.title}
                  </h2>
                  {activeIdea.selectedByOwner && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCEEFF] px-3 py-1 text-[12px] font-semibold text-[#0057E7]">
                      <span className="flex h-4 w-4 items-center justify-center rounded-full bg-[#0057E7] text-white">
                        <Check className="h-2.5 w-2.5" strokeWidth={3} />
                      </span>
                      {t('ideas.selectedByOwner')}
                    </span>
                  )}
                </div>
                <p className="mt-1 text-[13.5px] text-[#475569]">
                  {activeIdea.projectTitle} · {activeIdea.province}
                </p>
                <p className="mt-3.5 text-[14px] leading-relaxed text-[#0F172A]">
                  {activeIdea.summary}
                </p>
              </div>

              <hr className="border-[#EEF2F7]" />

              {/* Assumptions */}
              <div className="flex items-start gap-3">
                <div className="mt-0.5 shrink-0 text-[#0057E7]">
                  <BarChart3 className="h-5 w-5" strokeWidth={2} />
                </div>
                <div className="min-w-0">
                  <h3 className="text-[15px] font-bold text-[#07143D]">{t('ideas.assumptions')}</h3>
                  {assumptions.length > 0 ? (
                    <ul className="mt-1 space-y-1 text-[13.5px] text-[#334155]">
                      {assumptions.map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1 text-[13px] text-[#64748B]">No assumptions recorded.</p>
                  )}
                </div>
              </div>

              {/* Risks */}
              <div className="flex items-start gap-3">
                <div className="mt-0.5 shrink-0 text-[#0057E7]">
                  <AlertTriangle className="h-5 w-5" strokeWidth={2} />
                </div>
                <div className="min-w-0">
                  <h3 className="text-[15px] font-bold text-[#07143D]">{t('ideas.risks')}</h3>
                  {risks.length > 0 ? (
                    <ul className="mt-1 space-y-1 text-[13.5px] text-[#334155]">
                      {risks.map((item, idx) => (
                        <li key={idx}>{item}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1 text-[13px] text-[#64748B]">No risks recorded.</p>
                  )}
                </div>
              </div>

              {/* Validation checklist */}
              <div className="flex items-start gap-3">
                <div className="mt-0.5 shrink-0 text-[#0057E7]">
                  <ClipboardCheck className="h-5 w-5" strokeWidth={2} />
                </div>
                <div className="min-w-0">
                  <h3 className="text-[15px] font-bold text-[#07143D]">
                    {t('ideas.validationChecklist')}
                  </h3>
                  {checklist.length > 0 ? (
                    <ul className="mt-1.5 space-y-1.5 text-[13.5px] text-[#0F172A]">
                      {checklist.map((item, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0057E7]" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1 text-[13px] text-[#64748B]">No checklist items recorded.</p>
                  )}
                </div>
              </div>

              {/* Optional AI Service Estimates (only rendered when actually provided by AI service) */}
              {activeIdea.aiEstimate && (
                <div className="rounded-xl border border-[#DCEEFF] bg-[#F5FAFF] p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="inline-flex items-center gap-1.5 text-[12.5px] font-bold text-[#07143D]">
                      <Info className="h-4 w-4 text-[#0057E7]" />
                      AI Financial Estimate
                    </span>
                    <span className="rounded-full bg-[#DCEEFF] px-2 py-0.5 text-[11px] font-semibold text-[#0057E7]">
                      {activeIdea.aiEstimate.modelVersion || 'AI estimate'}
                    </span>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2.5 text-[12.5px]">
                    <div>
                      <span className="text-[#64748B]">Est. Startup Cost</span>
                      <p className="font-bold text-[#07143D]">
                        {formatCurrency(activeIdea.aiEstimate.estimatedStartupCost)}
                      </p>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Est. Monthly Profit</span>
                      <p className="font-bold text-[#16A34A]">
                        {formatCurrency(activeIdea.aiEstimate.estimatedMonthlyProfit)}
                      </p>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Est. Monthly Revenue</span>
                      <p className="font-bold text-[#07143D]">
                        {formatCurrency(activeIdea.aiEstimate.estimatedMonthlyRevenue)}
                      </p>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Break-even</span>
                      <p className="font-bold text-[#07143D]">
                        {activeIdea.aiEstimate.breakEvenPeriod || '—'}
                      </p>
                    </div>
                  </div>
                  {activeIdea.aiEstimate.dataCoverage && (
                    <p className="mt-2.5 text-[11.5px] text-[#64748B]">
                      Reference basis: {activeIdea.aiEstimate.dataCoverage}
                    </p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
