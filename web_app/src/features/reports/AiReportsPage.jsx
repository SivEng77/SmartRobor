import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  FileBarChart2,
  ClipboardList,
  Calendar,
  Layers,
  FileText,
  Printer,
  Download,
  Sparkles,
  AlertTriangle,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { EntityIcon } from '../../components/common/EntityIcon';
import { Pagination } from '../../components/common/Pagination';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import {
  formatCurrency,
  formatDate,
  formatNumber,
  formatPeriodMonth,
} from '../../utils/formatters';

const PAGE_SIZE = 6;

function ReportTypeBadge({ type }) {
  const isMonthly = type === 'MONTHLY';
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[12.5px] font-semibold ${
        isMonthly ? 'bg-[#E6F9EE] text-[#16A34A]' : 'bg-[#E6F2FF] text-[#0057E7]'
      }`}
    >
      {isMonthly ? <Calendar className="h-3.5 w-3.5" /> : <FileText className="h-3.5 w-3.5" />}
      <span>{isMonthly ? 'Monthly' : 'Plan'}</span>
    </span>
  );
}

export function AiReportsPage() {
  const { isDemo } = useAuth();
  const { demoReports, demoTotals } = useApp();
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [periodFilter, setPeriodFilter] = useState('ALL');
  const [page, setPage] = useState(1);
  const [activeReport, setActiveReport] = useState(() => {
    const viewId = searchParams.get('view');
    return viewId && isDemo ? demoReports.find((r) => r.id === viewId) || null : null;
  });

  const liveQuery = useQuery({
    queryKey: ['admin-reports', { search, typeFilter, periodFilter, page }],
    queryFn: () =>
      liveAdminApi.getReports({
        search: search.trim() || undefined,
        type: typeFilter !== 'ALL' ? typeFilter : undefined,
        period: periodFilter !== 'ALL' ? periodFilter : undefined,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = demoReports.filter((r) => {
      if (q && !r.projectTitle.toLowerCase().includes(q)) return false;
      if (typeFilter !== 'ALL' && r.reportType !== typeFilter) return false;
      if (periodFilter !== 'ALL') {
        const periodLabel = r.periodMonth ? formatPeriodMonth(r.periodMonth) : 'NONE';
        if (periodLabel !== periodFilter) return false;
      }
      return true;
    });
    const isUnfiltered = !q && typeFilter === 'ALL' && periodFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.reports.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.reports };
  }, [demoReports, demoTotals.reports, search, typeFilter, periodFilter, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = useMemo(
    () => (isDemo ? demoFiltered.items : liveQuery.data?.items || []),
    [isDemo, demoFiltered.items, liveQuery.data?.items]
  );
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  const activeVersions = useMemo(() => {
    if (!activeReport) return [];
    const pool = isDemo ? demoReports : rows;
    return pool
      .filter((r) => r.projectId === activeReport.projectId && r.reportType === activeReport.reportType)
      .sort((a, b) => b.versionNo - a.versionNo);
  }, [activeReport, isDemo, demoReports, rows]);

  function closeReport() {
    setActiveReport(null);
    if (searchParams.has('view')) {
      const next = new URLSearchParams(searchParams);
      next.delete('view');
      setSearchParams(next, { replace: true });
    }
  }

  function handlePrintReport() {
    window.print();
  }

  function handleDownloadSummary() {
    if (!activeReport) return;
    const lines = [
      `SmartRobor AI Report — ${activeReport.projectTitle} (v${activeReport.versionNo})`,
      `Type: ${activeReport.reportType === 'MONTHLY' ? 'Monthly Performance Report' : 'Business Plan'}`,
      `Generated: ${formatDate(activeReport.generatedAt)}`,
      activeReport.periodMonth ? `Period: ${formatPeriodMonth(activeReport.periodMonth)}` : '',
      `Model: ${activeReport.modelVersion || 'SmartRobor AI'}`,
      '',
      'EXECUTIVE SUMMARY',
      activeReport.executiveSummary || '',
      '',
      'BUSINESS OVERVIEW',
      activeReport.sections?.businessOverview || '',
      '',
      'MARKET ANALYSIS',
      activeReport.sections?.marketAnalysis || '',
      '',
      'RISK ASSESSMENT',
      activeReport.sections?.riskAssessment || '',
    ].filter(Boolean);

    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${activeReport.projectTitle.toLowerCase().replace(/\s+/g, '-')}-v${activeReport.versionNo}-report.txt`;
    link.click();
    URL.revokeObjectURL(url);
    toast.success('Report exported');
  }

  return (
    <div>
      <PageHeader title={t('reports.title')} subtitle={t('reports.subtitle')} />

      {/* KPI Cards (matching 09-AI-Reports.webp with trailing outline icons) */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={FileBarChart2}
          trailingIcon={FileText}
          label={t('reports.totalReports')}
          value={formatNumber(metrics.total)}
          onClick={() => {
            setTypeFilter('ALL');
            setPage(1);
          }}
          active={typeFilter === 'ALL'}
        />
        <MetricCard
          icon={ClipboardList}
          trailingIcon={ClipboardList}
          label={t('reports.businessPlans')}
          value={formatNumber(metrics.businessPlans)}
          onClick={() => {
            setTypeFilter('PLAN');
            setPage(1);
          }}
          active={typeFilter === 'PLAN'}
        />
        <MetricCard
          icon={Calendar}
          trailingIcon={Calendar}
          label={t('reports.monthlyReports')}
          value={formatNumber(metrics.monthlyReports)}
          onClick={() => {
            setTypeFilter('MONTHLY');
            setPage(1);
          }}
          active={typeFilter === 'MONTHLY'}
        />
        <MetricCard
          icon={Layers}
          trailingIcon={Layers}
          label={t('reports.projects')}
          value={formatNumber(metrics.projects)}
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
            placeholder={t('reports.searchPlaceholder')}
          />
          <FilterSelect
            value={typeFilter}
            onChange={(v) => {
              setTypeFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by report type"
            options={[
              { value: 'ALL', label: t('common.allReportTypes') },
              { value: 'PLAN', label: 'Business Plan' },
              { value: 'MONTHLY', label: 'Monthly Report' },
            ]}
          />
          <FilterSelect
            value={periodFilter}
            onChange={(v) => {
              setPeriodFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by period"
            options={[
              { value: 'ALL', label: t('common.allPeriods') },
              { value: 'Nov 2026', label: 'Nov 2026' },
              { value: 'Oct 2026', label: 'Oct 2026' },
              { value: 'NONE', label: 'Business plans (no period)' },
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
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('reports.project')}</th>
                  <th className="px-3 py-3">{t('reports.reportType')}</th>
                  <th className="px-3 py-3">{t('reports.version')}</th>
                  <th className="px-3 py-3">{t('reports.period')}</th>
                  <th className="px-3 py-3">{t('reports.generated')}</th>
                  <th className="rounded-r-lg w-[144px] py-3 pl-3 pr-4 text-center">{t('common.action')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((r) => (
                  <tr key={r.id} className="transition hover:bg-[#F8FBFF]">
                    <td className="py-3.5 pl-4 pr-3">
                      <div className="flex items-center gap-3">
                        <EntityIcon name={r.icon || 'store'} />
                        <span className="font-bold text-[#07143D]">{r.projectTitle}</span>
                      </div>
                    </td>
                    <td className="px-3 py-3.5">
                      <ReportTypeBadge type={r.reportType} />
                    </td>
                    <td className="px-3 py-3.5 font-medium text-[#0F172A] tabular-nums">
                      v{r.versionNo}
                    </td>
                    <td className="px-3 py-3.5 text-[#334155]">
                      {r.periodMonth ? formatPeriodMonth(r.periodMonth) : '—'}
                    </td>
                    <td className="px-3 py-3.5 text-[#334155] whitespace-nowrap">
                      {formatDate(r.generatedAt)}
                    </td>
                    <td className="py-3.5 pl-3 pr-4 text-center">
                      <button
                        type="button"
                        onClick={() => setActiveReport(r)}
                        className="sr-btn-outline h-8 min-w-[106px] px-4 text-[13px] cursor-pointer"
                      >
                        {t('common.viewReport')}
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
          unit="reports"
          onPageChange={setPage}
        />
      </section>

      {/* Full Report Viewer Drawer */}
      <DetailDrawer
        open={Boolean(activeReport)}
        onClose={closeReport}
        title={activeReport ? `${activeReport.projectTitle} — v${activeReport.versionNo}` : ''}
        subtitle={
          activeReport
            ? `Generated ${formatDate(activeReport.generatedAt)}${
                activeReport.periodMonth ? ` · Period: ${formatPeriodMonth(activeReport.periodMonth)}` : ''
              }`
            : ''
        }
        badge={activeReport && <ReportTypeBadge type={activeReport.reportType} />}
        width="max-w-2xl"
        footer={
          activeReport && (
            <>
              <button
                type="button"
                onClick={handleDownloadSummary}
                className="sr-btn-outline inline-flex h-9 items-center gap-1.5 px-4 text-[13px] cursor-pointer"
              >
                <Download className="h-4 w-4" />
                Export report
              </button>
              <button
                type="button"
                onClick={handlePrintReport}
                className="sr-btn-primary inline-flex h-9 items-center gap-1.5 px-4 text-[13px] cursor-pointer"
              >
                <Printer className="h-4 w-4" />
                Print / Save PDF
              </button>
            </>
          )
        }
      >
        {activeReport && (
          <div className="space-y-5">
            {/* Metadata & Estimate vs Actual Banner */}
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#DCEEFF] bg-[#F5FAFF] px-4 py-3 text-[12.5px]">
              <span className="font-medium text-[#334155]">
                Model: <strong className="text-[#07143D]">{activeReport.modelVersion || 'SmartRobor AI'}</strong>
                {activeReport.province ? ` · ${activeReport.province}` : ''}
              </span>
              <span
                className={`rounded-full px-2.5 py-0.5 text-[11.5px] font-semibold ${
                  activeReport.reportType === 'MONTHLY'
                    ? 'bg-[#E6F9EE] text-[#16A34A]'
                    : 'bg-[#DCEEFF] text-[#0057E7]'
                }`}
              >
                {activeReport.reportType === 'MONTHLY'
                  ? 'Actual Ledger Performance'
                  : 'AI-Estimated Projection'}
              </span>
            </div>

            {activeVersions.length > 1 && (
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[12.5px] font-semibold text-[#475569]">Available versions:</span>
                {activeVersions.map((ver) => (
                  <button
                    key={ver.id}
                    type="button"
                    onClick={() => setActiveReport(ver)}
                    className={`rounded-lg px-2.5 py-1 text-[12.5px] font-semibold transition cursor-pointer ${
                      ver.id === activeReport.id
                        ? 'bg-[#0057E7] text-white'
                        : 'border border-[#DCE4F0] bg-white text-[#334155] hover:bg-[#F1F7FF]'
                    }`}
                  >
                    v{ver.versionNo}
                    {ver.periodMonth ? ` (${formatPeriodMonth(ver.periodMonth)})` : ''}
                  </button>
                ))}
              </div>
            )}

            {/* Executive Summary */}
            <section className="rounded-xl border border-[#E8EEF6] p-4">
              <h3 className="text-[14.5px] font-bold text-[#07143D]">Executive Summary</h3>
              <p className="mt-1.5 text-[13.5px] leading-relaxed text-[#334155]">
                {activeReport.executiveSummary}
              </p>
            </section>

            {/* Financial Feasibility / Monthly Performance */}
            {activeReport.financials && (
              <section className="rounded-xl border border-[#E8EEF6] p-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-[14.5px] font-bold text-[#07143D]">
                    {activeReport.financials.isEstimate
                      ? 'Financial Feasibility (Estimated)'
                      : 'Monthly Financial Performance (Actual)'}
                  </h3>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 text-[13px]">
                  <div className="rounded-lg bg-[#F8FAFC] p-3">
                    <p className="text-[#64748B]">Startup Expenses</p>
                    <p className="mt-0.5 font-bold text-[#07143D]">
                      {formatCurrency(activeReport.financials.startupExpenses)}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#F8FAFC] p-3">
                    <p className="text-[#64748B]">
                      {activeReport.financials.isEstimate ? 'Est. Revenue / mo' : 'Actual Revenue'}
                    </p>
                    <p className="mt-0.5 font-bold text-[#07143D]">
                      {formatCurrency(activeReport.financials.monthlyRevenue)}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#F8FAFC] p-3">
                    <p className="text-[#64748B]">
                      {activeReport.financials.isEstimate ? 'Est. Expenses / mo' : 'Actual Expenses'}
                    </p>
                    <p className="mt-0.5 font-bold text-[#07143D]">
                      {formatCurrency(activeReport.financials.monthlyExpenses)}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#E6F9EE]/60 p-3">
                    <p className="text-[#475569]">
                      {activeReport.financials.isEstimate ? 'Est. Net Profit / mo' : 'Actual Net Profit'}
                    </p>
                    <p className="mt-0.5 font-bold text-[#16A34A]">
                      {formatCurrency(activeReport.financials.monthlyProfit)}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#F8FAFC] p-3">
                    <p className="text-[#64748B]">Break-even Orders / day</p>
                    <p className="mt-0.5 font-bold text-[#07143D]">
                      {activeReport.financials.breakEvenOrdersPerDay ?? '—'}
                    </p>
                  </div>
                  <div className="rounded-lg bg-[#F8FAFC] p-3">
                    <p className="text-[#64748B]">Funding Gap</p>
                    <p className="mt-0.5 font-bold text-[#07143D]">
                      {formatCurrency(activeReport.financials.fundingGap)}
                    </p>
                  </div>
                </div>
              </section>
            )}

            {/* Narrative Sections */}
            {activeReport.sections?.businessOverview && (
              <section className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="text-[14px] font-bold text-[#07143D]">Business Overview</h3>
                <p className="mt-1 text-[13.5px] leading-relaxed text-[#334155]">
                  {activeReport.sections.businessOverview}
                </p>
              </section>
            )}

            {activeReport.sections?.marketAnalysis && (
              <section className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="text-[14px] font-bold text-[#07143D]">Market Analysis</h3>
                <p className="mt-1 text-[13.5px] leading-relaxed text-[#334155]">
                  {activeReport.sections.marketAnalysis}
                </p>
              </section>
            )}

            {activeReport.sections?.riskAssessment && (
              <section className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="flex items-center gap-1.5 text-[14px] font-bold text-[#07143D]">
                  <AlertTriangle className="h-4 w-4 text-[#D97706]" />
                  Risk Assessment
                </h3>
                <p className="mt-1 text-[13.5px] leading-relaxed text-[#334155]">
                  {activeReport.sections.riskAssessment}
                </p>
              </section>
            )}

            {activeReport.recommendations && activeReport.recommendations.length > 0 && (
              <section className="rounded-xl border border-[#DCEEFF] bg-[#F8FBFF] p-4">
                <h3 className="flex items-center gap-1.5 text-[14px] font-bold text-[#07143D]">
                  <Sparkles className="h-4 w-4 text-[#0057E7]" />
                  AI Recommendations
                </h3>
                <ul className="mt-2 space-y-1.5 text-[13.5px] text-[#334155]">
                  {activeReport.recommendations.map((rec, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#0057E7]" />
                      <span>{rec}</span>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </div>
        )}
      </DetailDrawer>
    </div>
  );
}
