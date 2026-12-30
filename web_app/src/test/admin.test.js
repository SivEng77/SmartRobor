import assert from 'node:assert/strict';
import test from 'node:test';
import {
  formatCurrency,
  formatDate,
  formatNumber,
  formatUnitPrice,
  formatUsdRange,
  getInitials,
  maskPhoneNumber,
} from '../utils/formatters.js';
import {
  DEMO_BASELINE_TOTALS,
  INITIAL_DEMO_BENCHMARKS,
  INITIAL_DEMO_IDEAS,
  INITIAL_DEMO_LISTINGS,
  INITIAL_DEMO_PROJECTS,
  INITIAL_DEMO_QUOTATIONS,
  INITIAL_DEMO_REPORTS,
  INITIAL_DEMO_STORES,
  INITIAL_DEMO_USERS,
} from '../mocks/demoData.js';

test('formatters format numbers, currency, USD ranges, and dates accurately', () => {
  assert.equal(formatNumber(2400), '2,400');
  assert.equal(formatCurrency(2500), '$2,500');
  assert.equal(formatCurrency(null), '—');
  assert.equal(formatUsdRange(8, 12), '$8–12');
  assert.equal(formatUsdRange(250, 400), '$250–400');
  assert.equal(formatDate('2026-12-28T09:15:00Z'), 'Dec 28, 2026');
  assert.equal(formatUnitPrice(420, 'each'), '$420 each');
  assert.equal(formatUnitPrice(45, 'day'), '$45 per day');
  assert.equal(getInitials('Namchheav Ron'), 'NR');
  assert.equal(getInitials('Sok Dara'), 'SD');
});

test('maskPhoneNumber masks Cambodian phone numbers safely', () => {
  assert.equal(maskPhoneNumber('+855 12 884 482'), '+855 12 *** 482');
  assert.equal(maskPhoneNumber('+855 96 *** 305'), '+855 96 *** 305');
  assert.equal(maskPhoneNumber(null), '—');
});

test('demo dataset matches exact reference KPI totals and entities', () => {
  assert.equal(DEMO_BASELINE_TOTALS.users.total, 2400);
  assert.equal(DEMO_BASELINE_TOTALS.users.entrepreneurs, 2100);
  assert.equal(DEMO_BASELINE_TOTALS.users.providers, 288);
  assert.equal(DEMO_BASELINE_TOTALS.users.admins, 12);
  assert.equal(DEMO_BASELINE_TOTALS.projects.total, 860);
  assert.equal(DEMO_BASELINE_TOTALS.projects.draft, 340);
  assert.equal(DEMO_BASELINE_TOTALS.projects.planning, 260);
  assert.equal(DEMO_BASELINE_TOTALS.projects.ready, 160);
  assert.equal(DEMO_BASELINE_TOTALS.projects.operating, 100);
  assert.equal(DEMO_BASELINE_TOTALS.ideas.total, 2160);
  assert.equal(DEMO_BASELINE_TOTALS.stores.total, 128);
  assert.equal(DEMO_BASELINE_TOTALS.listings.total, 1540);
  assert.equal(DEMO_BASELINE_TOTALS.quotations.total, 360);
  assert.equal(DEMO_BASELINE_TOTALS.benchmarks.total, 240);
  assert.equal(DEMO_BASELINE_TOTALS.reports.total, 980);

  assert.equal(INITIAL_DEMO_USERS[0].fullName, 'Sok Dara');
  assert.equal(INITIAL_DEMO_PROJECTS[0].title, 'Lotus Coffee');
  assert.equal(INITIAL_DEMO_IDEAS[0].title, 'Coffee cart');
  assert.equal(INITIAL_DEMO_STORES[0].storeName, 'Mekong Supply');
  assert.equal(INITIAL_DEMO_LISTINGS[0].title, 'Espresso Machine');
  assert.equal(INITIAL_DEMO_QUOTATIONS[0].listingTitle, 'Paper Cups');
  assert.equal(INITIAL_DEMO_BENCHMARKS[0].itemName, 'Coffee beans');
  assert.equal(INITIAL_DEMO_REPORTS[0].projectTitle, 'Lotus Coffee');
});

test('all demo benchmarks have valid non-negative min <= max USD ranges', () => {
  for (const b of INITIAL_DEMO_BENCHMARKS) {
    assert.ok(b.minCostUsd >= 0, `${b.itemName} minCostUsd must be >= 0`);
    assert.ok(b.maxCostUsd >= b.minCostUsd, `${b.itemName} maxCostUsd must be >= minCostUsd`);
    assert.ok(b.sourceOrg && b.sourceOrg.length > 0, `${b.itemName} must cite sourceOrg`);
  }
});

test('synthetic demo dataset supports multi-page pagination and historical report versions', () => {
  assert.ok(INITIAL_DEMO_USERS.length >= 18, 'Users demo dataset should span 3+ pages');
  assert.ok(INITIAL_DEMO_PROJECTS.length >= 10, 'Projects demo dataset should span 2+ pages');

  const lotusPlans = INITIAL_DEMO_REPORTS.filter(
    (r) => r.projectId === 'proj-1' && r.reportType === 'PLAN'
  );
  assert.equal(lotusPlans.length, 2, 'Lotus Coffee should have v2 and v1 business plans');

  const greenFarmMonthly = INITIAL_DEMO_REPORTS.filter(
    (r) => r.projectId === 'proj-3' && r.reportType === 'MONTHLY'
  );
  assert.equal(greenFarmMonthly.length, 2, 'Green Farm should have v5 and v4 monthly reports');
});
