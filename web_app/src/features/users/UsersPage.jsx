import { useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import {
  Users,
  Briefcase,
  Store,
  ShieldCheck,
  Plus,
  ArrowDown,
  ArrowUp,
  Eye,
  Pencil,
  Ban,
  CheckCircle2,
  UserCog,
  History,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageHeader } from '../../components/common/PageHeader';
import { MetricCard } from '../../components/common/MetricCard';
import { SearchInput, FilterSelect } from '../../components/common/FilterBar';
import { StatusBadge } from '../../components/common/StatusBadge';
import { Avatar } from '../../components/common/Avatar';
import { Pagination } from '../../components/common/Pagination';
import { ActionMenu } from '../../components/common/ActionMenu';
import { Modal } from '../../components/common/Modal';
import { DetailDrawer } from '../../components/common/DetailDrawer';
import { ConfirmDialog } from '../../components/common/ConfirmDialog';
import { EmptyState, ErrorState, TableSkeleton } from '../../components/common/States';
import { useAuth } from '../../store/AuthContext';
import { useApp } from '../../store/AppContext';
import { liveAdminApi } from '../../services/adminApi';
import { extractApiError } from '../../services/apiClient';
import { formatDate, formatNumber, maskPhoneNumber } from '../../utils/formatters';

const PAGE_SIZE = 6;

const ROLE_LABELS = {
  ENTREPRENEUR: 'Entrepreneur',
  PROVIDER: 'Provider',
  ADMIN: 'Admin',
};

const LANG_LABELS = {
  km: 'Khmer',
  en: 'English',
};

export function UsersPage() {
  const { isDemo, user: currentAdmin } = useAuth();
  const { demoUsers, demoTotals, demoAuditLog, demoAddUser, demoUpdateUser } = useApp();
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();

  const [search, setSearch] = useState(() => searchParams.get('search') || '');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [langFilter, setLangFilter] = useState('ALL');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);

  const [viewUser, setViewUser] = useState(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editingUser, setEditingUser] = useState(null);
  const [confirmToggleUser, setConfirmToggleUser] = useState(null);
  const [roleModalUser, setRoleModalUser] = useState(null);
  const [selectedRole, setSelectedRole] = useState('ENTREPRENEUR');
  const [roleError, setRoleError] = useState('');

  const [formData, setFormData] = useState({
    fullName: '',
    email: '',
    phone: '',
    password: '',
    role: 'ENTREPRENEUR',
    languagePreference: 'km',
  });
  const [formError, setFormError] = useState('');

  const liveQuery = useQuery({
    queryKey: ['admin-users', { search, roleFilter, statusFilter, langFilter, sortDir, page }],
    queryFn: () =>
      liveAdminApi.getUsers({
        search: search.trim() || undefined,
        role: roleFilter !== 'ALL' ? roleFilter : undefined,
        status: statusFilter !== 'ALL' ? statusFilter : undefined,
        language: langFilter !== 'ALL' ? langFilter : undefined,
        sort: `createdAt,${sortDir}`,
        page: page - 1,
        size: PAGE_SIZE,
      }),
    enabled: !isDemo,
    retry: 1,
  });

  const createMutation = useMutation({
    mutationFn: (payload) => liveAdminApi.createUser(payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      toast.success('User created successfully');
      setFormOpen(false);
    },
    onError: (err) => setFormError(extractApiError(err)),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => liveAdminApi.updateUser(id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      toast.success('User updated successfully');
      setFormOpen(false);
    },
    onError: (err) => setFormError(extractApiError(err)),
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }) => liveAdminApi.updateUserStatus(id, status),
    onSuccess: (_, vars) => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      toast.success(vars.status === 'SUSPENDED' ? 'Account suspended' : 'Account reactivated');
      setConfirmToggleUser(null);
    },
    onError: (err) => {
      toast.error(extractApiError(err));
      setConfirmToggleUser(null);
    },
  });

  const demoFiltered = useMemo(() => {
    const q = search.trim().toLowerCase();
    let list = demoUsers.filter((u) => {
      if (q && !u.fullName.toLowerCase().includes(q) && !u.email.toLowerCase().includes(q)) {
        return false;
      }
      if (roleFilter !== 'ALL' && u.role !== roleFilter) return false;
      if (statusFilter !== 'ALL' && u.accountStatus !== statusFilter) return false;
      if (langFilter !== 'ALL' && u.languagePreference !== langFilter) return false;
      return true;
    });
    list = [...list].sort((a, b) => {
      const diff = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
      return sortDir === 'desc' ? -diff : diff;
    });
    const isUnfiltered = !q && roleFilter === 'ALL' && statusFilter === 'ALL' && langFilter === 'ALL';
    const totalCount = isUnfiltered ? demoTotals.users.total : list.length;
    const start = ((page - 1) * PAGE_SIZE) % Math.max(list.length, 1);
    const items = isUnfiltered
      ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).length > 0
        ? list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)
        : list.slice(start, start + PAGE_SIZE)
      : list.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
    return { items, totalCount, metrics: demoTotals.users };
  }, [demoUsers, demoTotals.users, search, roleFilter, statusFilter, langFilter, sortDir, page]);

  const metrics = isDemo ? demoFiltered.metrics : liveQuery.data?.metrics || {};
  const rows = isDemo ? demoFiltered.items : liveQuery.data?.items || [];
  const totalItems = isDemo ? demoFiltered.totalCount : liveQuery.data?.totalElements || 0;

  const activeAdminCount = useMemo(() => {
    if (isDemo) {
      return demoUsers.filter((u) => u.role === 'ADMIN' && u.accountStatus === 'ACTIVE').length;
    }
    return metrics.admins ?? 2;
  }, [isDemo, demoUsers, metrics.admins]);

  function openAddModal() {
    setEditingUser(null);
    setFormError('');
    setFormData({
      fullName: '',
      email: '',
      phone: '',
      password: '',
      role: 'ENTREPRENEUR',
      languagePreference: 'km',
    });
    setFormOpen(true);
  }

  function openEditModal(u) {
    setEditingUser(u);
    setFormError('');
    setFormData({
      fullName: u.fullName,
      email: u.email,
      phone: u.phone || '',
      password: '',
      role: u.role,
      languagePreference: u.languagePreference || 'km',
    });
    setFormOpen(true);
  }

  function isSelf(u) {
    return (
      u.id === currentAdmin?.id ||
      (u.email && currentAdmin?.email && u.email.toLowerCase() === currentAdmin.email.toLowerCase())
    );
  }

  function canSuspend(u) {
    if (u.accountStatus === 'SUSPENDED') return true;
    if (isSelf(u)) return false;
    if (u.role === 'ADMIN' && activeAdminCount <= 1) return false;
    return true;
  }

  function handleSaveForm(e) {
    e.preventDefault();
    setFormError('');
    if (!formData.fullName.trim()) {
      setFormError('Full name is required.');
      return;
    }
    if (!editingUser) {
      if (!formData.email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email.trim())) {
        setFormError('Please enter a valid email address.');
        return;
      }
      if (!isDemo && formData.password.length < 8) {
        setFormError('Password must be at least 8 characters.');
        return;
      }
    }
    if (
      editingUser &&
      editingUser.role === 'ADMIN' &&
      formData.role !== 'ADMIN' &&
      activeAdminCount <= 1
    ) {
      setFormError('Cannot remove ADMIN role from the last active administrator.');
      return;
    }

    if (isDemo) {
      if (editingUser) {
        demoUpdateUser(
          editingUser.id,
          {
            fullName: formData.fullName.trim(),
            phone: formData.phone.trim() ? maskPhoneNumber(formData.phone.trim()) : editingUser.phone,
            role: formData.role,
            languagePreference: formData.languagePreference,
          },
          { action: 'UPDATED', detail: `Updated profile details (role: ${formData.role})` }
        );
        toast.success('User updated in Demo mode');
      } else {
        demoAddUser({
          fullName: formData.fullName.trim(),
          email: formData.email.trim().toLowerCase(),
          phone: formData.phone.trim() ? maskPhoneNumber(formData.phone.trim()) : '+855 12 *** 000',
          role: formData.role,
          languagePreference: formData.languagePreference,
        });
        toast.success('User added to Demo mode');
      }
      setFormOpen(false);
      return;
    }

    if (editingUser) {
      updateMutation.mutate({
        id: editingUser.id,
        payload: {
          fullName: formData.fullName.trim(),
          phone: formData.phone.trim() || null,
          role: formData.role,
          languagePreference: formData.languagePreference,
        },
      });
    } else {
      createMutation.mutate({
        fullName: formData.fullName.trim(),
        email: formData.email.trim().toLowerCase(),
        phone: formData.phone.trim() || null,
        password: formData.password,
        role: formData.role,
        languagePreference: formData.languagePreference,
      });
    }
  }

  function handleConfirmStatusToggle() {
    if (!confirmToggleUser) return;
    const nextStatus = confirmToggleUser.accountStatus === 'ACTIVE' ? 'SUSPENDED' : 'ACTIVE';
    if (nextStatus === 'SUSPENDED' && !canSuspend(confirmToggleUser)) {
      toast.error('This administrator account cannot be suspended.');
      setConfirmToggleUser(null);
      return;
    }
    if (isDemo) {
      demoUpdateUser(
        confirmToggleUser.id,
        { accountStatus: nextStatus },
        {
          action: nextStatus === 'SUSPENDED' ? 'SUSPENDED' : 'REACTIVATED',
          detail:
            nextStatus === 'SUSPENDED'
              ? 'Account suspended by administrator (synthetic demo)'
              : 'Account reactivated by administrator (synthetic demo)',
        }
      );
      toast.success(
        nextStatus === 'SUSPENDED'
          ? `${confirmToggleUser.fullName} has been suspended`
          : `${confirmToggleUser.fullName} has been reactivated`
      );
      setConfirmToggleUser(null);
      return;
    }
    statusMutation.mutate({ id: confirmToggleUser.id, status: nextStatus });
  }

  function openRoleModal(u) {
    setRoleModalUser(u);
    setSelectedRole(u.role);
    setRoleError('');
  }

  function handleRoleSubmit(e) {
    e.preventDefault();
    if (!roleModalUser) return;
    setRoleError('');
    if (selectedRole === roleModalUser.role) {
      setRoleModalUser(null);
      return;
    }
    if (roleModalUser.role === 'ADMIN' && selectedRole !== 'ADMIN') {
      if (isSelf(roleModalUser)) {
        setRoleError('Administrators cannot downgrade their own role.');
        return;
      }
      if (activeAdminCount <= 1 && roleModalUser.accountStatus === 'ACTIVE') {
        setRoleError('Cannot remove ADMIN role from the last active administrator.');
        return;
      }
    }
    if (isDemo) {
      demoUpdateUser(
        roleModalUser.id,
        { role: selectedRole },
        {
          action: 'ROLE_CHANGED',
          detail: `Role changed from ${roleModalUser.role} to ${selectedRole} (synthetic demo)`,
        }
      );
      toast.success(`${roleModalUser.fullName}'s role updated to ${ROLE_LABELS[selectedRole]}`);
      setRoleModalUser(null);
      return;
    }
    updateMutation.mutate(
      {
        id: roleModalUser.id,
        payload: {
          fullName: roleModalUser.fullName,
          phone: roleModalUser.phone || null,
          role: selectedRole,
          languagePreference: roleModalUser.languagePreference || 'km',
        },
      },
      {
        onSuccess: () => setRoleModalUser(null),
        onError: (err) => setRoleError(extractApiError(err)),
      }
    );
  }

  return (
    <div>
      <PageHeader
        title={t('users.title')}
        subtitle={t('users.subtitle')}
        action={
          <button
            type="button"
            onClick={openAddModal}
            className="sr-btn-primary inline-flex h-10 items-center gap-1.5 px-4 text-[13.5px] cursor-pointer"
          >
            <Plus className="h-4 w-4" strokeWidth={2.5} />
            {t('users.addUser')}
          </button>
        }
      />

      {/* KPI Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          icon={Users}
          label={t('users.totalUsers')}
          value={formatNumber(metrics.total)}
          onClick={() => {
            setRoleFilter('ALL');
            setPage(1);
          }}
          active={roleFilter === 'ALL'}
        />
        <MetricCard
          icon={Briefcase}
          label={t('users.entrepreneurs')}
          value={formatNumber(metrics.entrepreneurs)}
          onClick={() => {
            setRoleFilter('ENTREPRENEUR');
            setPage(1);
          }}
          active={roleFilter === 'ENTREPRENEUR'}
        />
        <MetricCard
          icon={Store}
          label={t('users.providers')}
          value={formatNumber(metrics.providers)}
          onClick={() => {
            setRoleFilter('PROVIDER');
            setPage(1);
          }}
          active={roleFilter === 'PROVIDER'}
        />
        <MetricCard
          icon={ShieldCheck}
          label={t('users.admins')}
          value={formatNumber(metrics.admins)}
          onClick={() => {
            setRoleFilter('ADMIN');
            setPage(1);
          }}
          active={roleFilter === 'ADMIN'}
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
            placeholder={t('users.searchPlaceholder')}
          />
          <FilterSelect
            value={roleFilter}
            onChange={(v) => {
              setRoleFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by role"
            options={[
              { value: 'ALL', label: t('common.allRoles') },
              { value: 'ENTREPRENEUR', label: 'Entrepreneur' },
              { value: 'PROVIDER', label: 'Provider' },
              { value: 'ADMIN', label: 'Admin' },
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
              { value: 'ACTIVE', label: 'Active' },
              { value: 'SUSPENDED', label: 'Suspended' },
            ]}
          />
          <FilterSelect
            value={langFilter}
            onChange={(v) => {
              setLangFilter(v);
              setPage(1);
            }}
            ariaLabel="Filter by language"
            options={[
              { value: 'ALL', label: t('common.allLanguages') },
              { value: 'km', label: 'Khmer' },
              { value: 'en', label: 'English' },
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
                  <th className="rounded-l-lg py-3 pl-4 pr-3">{t('users.user')}</th>
                  <th className="px-3 py-3">{t('users.phone')}</th>
                  <th className="px-3 py-3">{t('users.role')}</th>
                  <th className="px-3 py-3">{t('users.language')}</th>
                  <th className="px-3 py-3">{t('common.status')}</th>
                  <th className="px-3 py-3">
                    <button
                      type="button"
                      onClick={() => setSortDir((d) => (d === 'desc' ? 'asc' : 'desc'))}
                      className="inline-flex items-center gap-1 font-semibold text-[#07143D] hover:text-[#0057E7] cursor-pointer"
                    >
                      {t('users.joined')}
                      {sortDir === 'desc' ? (
                        <ArrowDown className="h-3.5 w-3.5" />
                      ) : (
                        <ArrowUp className="h-3.5 w-3.5" />
                      )}
                    </button>
                  </th>
                  <th className="rounded-r-lg w-[96px] py-3 pl-3 pr-4 text-center">{t('common.actions')}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2F7] text-[13.5px]">
                {rows.map((u) => {
                  const isSuspended = u.accountStatus === 'SUSPENDED';
                  const disableSuspend = !canSuspend(u);
                  return (
                    <tr key={u.id} className="transition hover:bg-[#F8FBFF]">
                      <td className="py-3.5 pl-4 pr-3">
                        <div className="flex items-center gap-3">
                          <Avatar name={u.fullName} size="md" />
                          <div className="min-w-0">
                            <p className="truncate font-bold text-[#07143D]">{u.fullName}</p>
                            <p className="truncate text-[12.5px] text-[#64748B]">{u.email}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-3 py-3.5 text-[#334155] tabular-nums">
                        {maskPhoneNumber(u.phone)}
                      </td>
                      <td className="px-3 py-3.5 font-medium text-[#0F172A]">
                        {ROLE_LABELS[u.role] || u.role}
                      </td>
                      <td className="px-3 py-3.5 text-[#334155]">
                        {LANG_LABELS[u.languagePreference] || u.languagePreference || 'Khmer'}
                      </td>
                      <td className="px-3 py-3.5">
                        <StatusBadge status={u.accountStatus} />
                      </td>
                      <td className="px-3 py-3.5 text-[#334155] whitespace-nowrap">
                        {formatDate(u.createdAt)}
                      </td>
                      <td className="py-3.5 pl-3 pr-4 text-center">
                        <ActionMenu
                          items={[
                            {
                              label: 'View details',
                              icon: Eye,
                              onClick: () => setViewUser(u),
                            },
                            {
                              label: 'Edit user',
                              icon: Pencil,
                              onClick: () => openEditModal(u),
                            },
                            {
                              label: 'Change role',
                              icon: UserCog,
                              disabled: isSelf(u),
                              onClick: () => openRoleModal(u),
                            },
                            {
                              label: isSuspended ? 'Reactivate account' : 'Suspend account',
                              icon: isSuspended ? CheckCircle2 : Ban,
                              danger: !isSuspended,
                              disabled: !isSuspended && disableSuspend,
                              onClick: () => setConfirmToggleUser(u),
                            },
                          ]}
                        />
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
          unit="users"
          onPageChange={setPage}
        />
      </section>

      {/* User Detail Drawer */}
      <DetailDrawer
        open={Boolean(viewUser)}
        onClose={() => setViewUser(null)}
        title={viewUser?.fullName || ''}
        subtitle={viewUser?.email}
        badge={viewUser && <StatusBadge status={viewUser.accountStatus} compact />}
      >
        {viewUser && (
          <div className="space-y-5">
            <div className="flex items-center gap-4 rounded-xl bg-[#F5F9FF] p-4">
              <Avatar name={viewUser.fullName} size="lg" variant="solid" />
              <div>
                <p className="text-[16px] font-bold text-[#07143D]">{viewUser.fullName}</p>
                <p className="text-[13px] text-[#475569]">{ROLE_LABELS[viewUser.role] || viewUser.role}</p>
              </div>
            </div>
            <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <dt className="text-[12px] font-medium text-[#64748B]">Email</dt>
                <dd className="mt-0.5 text-[14px] font-semibold text-[#07143D]">{viewUser.email}</dd>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <dt className="text-[12px] font-medium text-[#64748B]">Phone (masked)</dt>
                <dd className="mt-0.5 text-[14px] font-semibold text-[#07143D]">
                  {maskPhoneNumber(viewUser.phone)}
                </dd>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <dt className="text-[12px] font-medium text-[#64748B]">Preferred language</dt>
                <dd className="mt-0.5 text-[14px] font-semibold text-[#07143D]">
                  {LANG_LABELS[viewUser.languagePreference] || 'Khmer'}
                </dd>
              </div>
              <div className="rounded-xl border border-[#E8EEF6] p-3.5">
                <dt className="text-[12px] font-medium text-[#64748B]">Joined date</dt>
                <dd className="mt-0.5 text-[14px] font-semibold text-[#07143D]">
                  {formatDate(viewUser.createdAt)}
                </dd>
              </div>
            </dl>

            {isDemo && (
              <div className="rounded-xl border border-[#E8EEF6] p-4">
                <h3 className="flex items-center gap-1.5 text-[13.5px] font-bold text-[#07143D]">
                  <History className="h-4 w-4 text-[#0057E7]" />
                  Recent Demo Audit Activity
                </h3>
                {demoAuditLog.filter((a) => a.entityType === 'USER' && a.entityId === viewUser.id)
                  .length === 0 ? (
                  <p className="mt-2 text-[12.5px] text-[#64748B]">
                    No administrative edits recorded in this demo session yet.
                  </p>
                ) : (
                  <ul className="mt-2.5 space-y-2 text-[12.5px]">
                    {demoAuditLog
                      .filter((a) => a.entityType === 'USER' && a.entityId === viewUser.id)
                      .map((entry) => (
                        <li key={entry.id} className="rounded-lg bg-[#F8FAFC] px-3 py-2">
                          <div className="flex items-center justify-between font-semibold text-[#07143D]">
                            <span>{entry.action}</span>
                            <span className="text-[11px] font-normal text-[#64748B]">
                              {formatDate(entry.timestamp)}
                            </span>
                          </div>
                          <p className="mt-0.5 text-[#475569]">{entry.detail}</p>
                        </li>
                      ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        )}
      </DetailDrawer>

      {/* Change Role Modal */}
      <Modal
        open={Boolean(roleModalUser)}
        onClose={() => setRoleModalUser(null)}
        title="Change User Role"
        subtitle={
          roleModalUser ? `Update access permissions for ${roleModalUser.fullName}` : ''
        }
        maxWidth="max-w-md"
        footer={
          <>
            <button
              type="button"
              onClick={() => setRoleModalUser(null)}
              className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
            >
              {t('common.cancel')}
            </button>
            <button
              type="submit"
              form="change-role-form"
              className="sr-btn-primary h-9 px-4 text-[13.5px] cursor-pointer"
            >
              Confirm role change
            </button>
          </>
        }
      >
        <form id="change-role-form" onSubmit={handleRoleSubmit} className="space-y-4">
          {roleError && (
            <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-2.5 text-[13px] text-[#B91C1C]">
              {roleError}
            </div>
          )}
          <div>
            <label htmlFor="role-select-modal" className="block text-[13px] font-semibold text-[#07143D]">
              Assigned role
            </label>
            <select
              id="role-select-modal"
              value={selectedRole}
              onChange={(e) => setSelectedRole(e.target.value)}
              className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
            >
              <option value="ENTREPRENEUR">Entrepreneur</option>
              <option value="PROVIDER">Provider</option>
              <option value="ADMIN">Admin</option>
            </select>
          </div>
          <p className="text-[12.5px] text-[#64748B]">
            Role updates take effect immediately on the user&apos;s next request. Self-downgrading or
            removing the last active administrator is blocked.
          </p>
        </form>
      </Modal>

      {/* Add / Edit User Modal */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editingUser ? 'Edit User' : 'Add User'}
        subtitle={
          editingUser
            ? 'Update user profile details, role, or preferred language.'
            : 'Create a new SmartRobor account.'
        }
        footer={
          <>
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="sr-btn-outline h-9 px-4 text-[13.5px] cursor-pointer"
            >
              {t('common.cancel')}
            </button>
            <button
              type="submit"
              form="user-form"
              disabled={createMutation.isPending || updateMutation.isPending}
              className="sr-btn-primary h-9 px-4 text-[13.5px] cursor-pointer disabled:opacity-60"
            >
              {editingUser ? t('common.saveChanges') : t('users.addUser')}
            </button>
          </>
        }
      >
        <form id="user-form" onSubmit={handleSaveForm} className="space-y-4">
          {formError && (
            <div className="rounded-xl border border-[#FECACA] bg-[#FEF2F2] px-3.5 py-2.5 text-[13px] text-[#B91C1C]">
              {formError}
            </div>
          )}

          <div>
            <label className="block text-[13px] font-semibold text-[#07143D]">Full name *</label>
            <input
              type="text"
              value={formData.fullName}
              onChange={(e) => setFormData((f) => ({ ...f, fullName: e.target.value }))}
              placeholder="e.g. Sok Dara"
              className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
            />
          </div>

          <div>
            <label className="block text-[13px] font-semibold text-[#07143D]">Email address *</label>
            <input
              type="email"
              value={formData.email}
              disabled={Boolean(editingUser)}
              onChange={(e) => setFormData((f) => ({ ...f, email: e.target.value }))}
              placeholder="name@example.com"
              className="sr-input mt-1.5 h-10 w-full px-3 text-[14px] disabled:bg-[#F8FAFC] disabled:text-[#64748B]"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">Phone</label>
              <input
                type="text"
                value={formData.phone}
                onChange={(e) => setFormData((f) => ({ ...f, phone: e.target.value }))}
                placeholder="+855 12 345 678"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>

            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">Role</label>
              <select
                value={formData.role}
                onChange={(e) => setFormData((f) => ({ ...f, role: e.target.value }))}
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              >
                <option value="ENTREPRENEUR">Entrepreneur</option>
                <option value="PROVIDER">Provider</option>
                <option value="ADMIN">Admin</option>
              </select>
            </div>
          </div>

          {!editingUser && (
            <div>
              <label className="block text-[13px] font-semibold text-[#07143D]">
                Initial password {isDemo ? '(optional in Demo)' : '*'}
              </label>
              <input
                type="password"
                value={formData.password}
                onChange={(e) => setFormData((f) => ({ ...f, password: e.target.value }))}
                placeholder="Minimum 8 characters"
                className="sr-input mt-1.5 h-10 w-full px-3 text-[14px]"
              />
            </div>
          )}

          <div>
            <label className="block text-[13px] font-semibold text-[#07143D]">Language</label>
            <div className="mt-1.5 grid grid-cols-2 gap-2">
              {[
                { value: 'en', label: 'English' },
                { value: 'km', label: 'Khmer' },
              ].map((lang) => (
                <button
                  key={lang.value}
                  type="button"
                  onClick={() => setFormData((f) => ({ ...f, languagePreference: lang.value }))}
                  className={`h-9 rounded-lg border text-[13.5px] font-semibold transition cursor-pointer ${
                    formData.languagePreference === lang.value
                      ? 'border-[#0057E7] bg-[#0057E7] text-white'
                      : 'border-[#DCE4F0] bg-white text-[#334155] hover:bg-[#F8FAFC]'
                  }`}
                >
                  {lang.label}
                </button>
              ))}
            </div>
          </div>
        </form>
      </Modal>

      {/* Suspend / Reactivate Confirmation */}
      <ConfirmDialog
        open={Boolean(confirmToggleUser)}
        onClose={() => setConfirmToggleUser(null)}
        onConfirm={handleConfirmStatusToggle}
        variant={confirmToggleUser?.accountStatus === 'ACTIVE' ? 'danger' : 'primary'}
        title={
          confirmToggleUser?.accountStatus === 'ACTIVE'
            ? 'Suspend user account?'
            : 'Reactivate user account?'
        }
        message={
          confirmToggleUser?.accountStatus === 'ACTIVE'
            ? `Suspending ${confirmToggleUser?.fullName} will immediately revoke their API access until an administrator reactivates the account.`
            : `Reactivating ${confirmToggleUser?.fullName} will restore their access to SmartRobor.`
        }
        confirmLabel={
          confirmToggleUser?.accountStatus === 'ACTIVE' ? 'Suspend account' : 'Reactivate account'
        }
        loading={statusMutation.isPending}
      />
    </div>
  );
}
