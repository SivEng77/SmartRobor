/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  DATE_RANGES,
  DEMO_BASELINE_TOTALS,
  INITIAL_DEMO_BENCHMARKS,
  INITIAL_DEMO_IDEAS,
  INITIAL_DEMO_LISTINGS,
  INITIAL_DEMO_NOTIFICATIONS,
  INITIAL_DEMO_PROJECTS,
  INITIAL_DEMO_QUOTATIONS,
  INITIAL_DEMO_REPORTS,
  INITIAL_DEMO_STORES,
  INITIAL_DEMO_USERS,
} from '../mocks/demoData';

const SIDEBAR_STORAGE_KEY = 'smartrobor_sidebar_collapsed';

const AppContext = createContext(null);

function countMatching(list, predicate) {
  let count = 0;
  for (let i = 0; i < list.length; i += 1) {
    if (predicate(list[i])) count += 1;
  }
  return count;
}

export function AppProvider({ children }) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    try {
      return window.localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true';
    } catch {
      return false;
    }
  });
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [dateRangeId, setDateRangeId] = useState(DATE_RANGES[0].id);
  const [notifications, setNotifications] = useState(INITIAL_DEMO_NOTIFICATIONS);

  const [demoUsers, setDemoUsers] = useState(INITIAL_DEMO_USERS);
  const [demoProjects] = useState(INITIAL_DEMO_PROJECTS);
  const [demoIdeas] = useState(INITIAL_DEMO_IDEAS);
  const [demoStores, setDemoStores] = useState(INITIAL_DEMO_STORES);
  const [demoListings, setDemoListings] = useState(INITIAL_DEMO_LISTINGS);
  const [demoQuotations] = useState(INITIAL_DEMO_QUOTATIONS);
  const [demoBenchmarks, setDemoBenchmarks] = useState(INITIAL_DEMO_BENCHMARKS);
  const [demoReports] = useState(INITIAL_DEMO_REPORTS);
  const [demoAuditLog, setDemoAuditLog] = useState([]);

  const appendDemoAudit = useCallback((entityType, entityId, action, detail) => {
    setDemoAuditLog((prev) => [
      {
        id: `audit-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        entityType,
        entityId,
        action,
        detail,
        actor: 'Namchheav Ron',
        timestamp: new Date().toISOString(),
      },
      ...prev,
    ]);
  }, []);

  const resetDemoData = useCallback(() => {
    setDemoUsers(INITIAL_DEMO_USERS);
    setDemoStores(INITIAL_DEMO_STORES);
    setDemoListings(INITIAL_DEMO_LISTINGS);
    setDemoBenchmarks(INITIAL_DEMO_BENCHMARKS);
    setNotifications(INITIAL_DEMO_NOTIFICATIONS);
    setDateRangeId(DATE_RANGES[0].id);
    setDemoAuditLog([]);
  }, []);

  const toggleSidebar = useCallback(() => {
    setSidebarCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem(SIDEBAR_STORAGE_KEY, String(next));
      } catch {
        // ignore
      }
      return next;
    });
  }, []);

  useEffect(() => {
    function handleKeyDown(e) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
      }
    }
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const currentDateRange = useMemo(
    () => DATE_RANGES.find((r) => r.id === dateRangeId) || DATE_RANGES[0],
    [dateRangeId]
  );

  const unreadNotificationCount = useMemo(
    () => notifications.filter((n) => !n.read).length,
    [notifications]
  );

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  const markNotificationRead = useCallback((id) => {
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  }, []);

  const demoAddUser = useCallback(
    (newUser) => {
      const record = {
        ...newUser,
        id: `usr-${Date.now()}`,
        accountStatus: 'ACTIVE',
        createdAt: new Date().toISOString(),
        projectsCount: 0,
      };
      setDemoUsers((prev) => [record, ...prev]);
      appendDemoAudit('USER', record.id, 'CREATED', `Created ${record.role} account for ${record.fullName}`);
      return record;
    },
    [appendDemoAudit]
  );

  const demoUpdateUser = useCallback(
    (userId, patch, auditSummary = null) => {
      setDemoUsers((prev) => prev.map((u) => (u.id === userId ? { ...u, ...patch } : u)));
      if (auditSummary) {
        appendDemoAudit('USER', userId, auditSummary.action, auditSummary.detail);
      }
    },
    [appendDemoAudit]
  );

  const demoReviewStore = useCallback(
    (storeId, decision, note) => {
      setDemoStores((prev) =>
        prev.map((s) =>
          s.id === storeId
            ? {
                ...s,
                moderationStatus: decision,
                moderationNote: note || s.moderationNote,
                verifiedAt: new Date().toISOString(),
              }
            : s
        )
      );
      appendDemoAudit('STORE', storeId, decision, note || `Marked store as ${decision}`);
    },
    [appendDemoAudit]
  );

  const demoReviewListing = useCallback(
    (listingId, decision, note) => {
      setDemoListings((prev) =>
        prev.map((l) =>
          l.id === listingId
            ? {
                ...l,
                publicationStatus: decision,
                moderationNote: note || l.moderationNote,
              }
            : l
        )
      );
      appendDemoAudit('LISTING', listingId, decision, note || `Marked listing as ${decision}`);
    },
    [appendDemoAudit]
  );

  const demoSaveBenchmark = useCallback((payload, existingId = null) => {
    if (existingId) {
      setDemoBenchmarks((prev) =>
        prev.map((b) => (b.id === existingId ? { ...b, ...payload } : b))
      );
    } else {
      const record = {
        ...payload,
        id: `bench-${Date.now()}`,
        icon: payload.benchmarkType === 'REGULATORY_FEE' ? 'document' : 'store',
      };
      setDemoBenchmarks((prev) => [record, ...prev]);
    }
  }, []);

  // Purely derived totals from reference baseline + exact state delta (100% React 19 StrictMode safe)
  const demoTotals = useMemo(
    () => ({
      users: {
        total: DEMO_BASELINE_TOTALS.users.total + (demoUsers.length - INITIAL_DEMO_USERS.length),
        entrepreneurs:
          DEMO_BASELINE_TOTALS.users.entrepreneurs +
          (countMatching(demoUsers, (u) => u.role === 'ENTREPRENEUR') -
            countMatching(INITIAL_DEMO_USERS, (u) => u.role === 'ENTREPRENEUR')),
        providers:
          DEMO_BASELINE_TOTALS.users.providers +
          (countMatching(demoUsers, (u) => u.role === 'PROVIDER') -
            countMatching(INITIAL_DEMO_USERS, (u) => u.role === 'PROVIDER')),
        admins:
          DEMO_BASELINE_TOTALS.users.admins +
          (countMatching(demoUsers, (u) => u.role === 'ADMIN') -
            countMatching(INITIAL_DEMO_USERS, (u) => u.role === 'ADMIN')),
      },
      projects: DEMO_BASELINE_TOTALS.projects,
      ideas: DEMO_BASELINE_TOTALS.ideas,
      stores: {
        total: DEMO_BASELINE_TOTALS.stores.total + (demoStores.length - INITIAL_DEMO_STORES.length),
        pending: Math.max(
          0,
          DEMO_BASELINE_TOTALS.stores.pending +
            (countMatching(demoStores, (s) => s.moderationStatus === 'PENDING') -
              countMatching(INITIAL_DEMO_STORES, (s) => s.moderationStatus === 'PENDING'))
        ),
        approved: Math.max(
          0,
          DEMO_BASELINE_TOTALS.stores.approved +
            (countMatching(demoStores, (s) => s.moderationStatus === 'APPROVED') -
              countMatching(INITIAL_DEMO_STORES, (s) => s.moderationStatus === 'APPROVED'))
        ),
        rejected: Math.max(
          0,
          DEMO_BASELINE_TOTALS.stores.rejected +
            (countMatching(demoStores, (s) => s.moderationStatus === 'REJECTED') -
              countMatching(INITIAL_DEMO_STORES, (s) => s.moderationStatus === 'REJECTED'))
        ),
      },
      listings: {
        total:
          DEMO_BASELINE_TOTALS.listings.total +
          (demoListings.length - INITIAL_DEMO_LISTINGS.length),
        pending: Math.max(
          0,
          DEMO_BASELINE_TOTALS.listings.pending +
            (countMatching(demoListings, (l) => l.publicationStatus === 'PENDING') -
              countMatching(INITIAL_DEMO_LISTINGS, (l) => l.publicationStatus === 'PENDING'))
        ),
        published: Math.max(
          0,
          DEMO_BASELINE_TOTALS.listings.published +
            (countMatching(demoListings, (l) => l.publicationStatus === 'PUBLISHED') -
              countMatching(INITIAL_DEMO_LISTINGS, (l) => l.publicationStatus === 'PUBLISHED'))
        ),
        rejected: Math.max(
          0,
          DEMO_BASELINE_TOTALS.listings.rejected +
            (countMatching(demoListings, (l) => l.publicationStatus === 'REJECTED') -
              countMatching(INITIAL_DEMO_LISTINGS, (l) => l.publicationStatus === 'REJECTED'))
        ),
      },
      quotations: DEMO_BASELINE_TOTALS.quotations,
      benchmarks: {
        total:
          DEMO_BASELINE_TOTALS.benchmarks.total +
          (demoBenchmarks.length - INITIAL_DEMO_BENCHMARKS.length),
        marketPrices:
          DEMO_BASELINE_TOTALS.benchmarks.marketPrices +
          (countMatching(demoBenchmarks, (b) => b.benchmarkType === 'MARKET_PRICE') -
            countMatching(INITIAL_DEMO_BENCHMARKS, (b) => b.benchmarkType === 'MARKET_PRICE')),
        regulatoryFees:
          DEMO_BASELINE_TOTALS.benchmarks.regulatoryFees +
          (countMatching(demoBenchmarks, (b) => b.benchmarkType === 'REGULATORY_FEE') -
            countMatching(INITIAL_DEMO_BENCHMARKS, (b) => b.benchmarkType === 'REGULATORY_FEE')),
        provinces: DEMO_BASELINE_TOTALS.benchmarks.provinces,
      },
      reports: DEMO_BASELINE_TOTALS.reports,
    }),
    [demoUsers, demoStores, demoListings, demoBenchmarks]
  );

  const value = useMemo(
    () => ({
      sidebarCollapsed,
      toggleSidebar,
      mobileMenuOpen,
      setMobileMenuOpen,
      searchOpen,
      setSearchOpen,
      dateRangeId,
      setDateRangeId,
      currentDateRange,
      dateRanges: DATE_RANGES,
      notifications,
      unreadNotificationCount,
      markAllNotificationsRead,
      markNotificationRead,
      demoUsers,
      demoProjects,
      demoIdeas,
      demoStores,
      demoListings,
      demoQuotations,
      demoBenchmarks,
      demoReports,
      demoTotals,
      demoAuditLog,
      resetDemoData,
      demoAddUser,
      demoUpdateUser,
      demoReviewStore,
      demoReviewListing,
      demoSaveBenchmark,
    }),
    [
      sidebarCollapsed,
      toggleSidebar,
      mobileMenuOpen,
      searchOpen,
      dateRangeId,
      currentDateRange,
      notifications,
      unreadNotificationCount,
      markAllNotificationsRead,
      markNotificationRead,
      demoUsers,
      demoProjects,
      demoIdeas,
      demoStores,
      demoListings,
      demoQuotations,
      demoBenchmarks,
      demoReports,
      demoTotals,
      demoAuditLog,
      resetDemoData,
      demoAddUser,
      demoUpdateUser,
      demoReviewStore,
      demoReviewListing,
      demoSaveBenchmark,
    ]
  );

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
}
