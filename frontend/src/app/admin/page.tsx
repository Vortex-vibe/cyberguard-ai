"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, ScrollText, ShieldAlert, Users } from "lucide-react";
import Shell from "@/components/Shell";
import { Badge, EmptyState, ErrorState, PageHeader, Spinner, StatCard, inputCls, panelCls } from "@/components/ui";
import { api } from "@/services/api";
import { isAdmin, useAuth } from "@/hooks/useAuth";
import type { Paginated, User } from "@/types";
import { formatDate, formatNumber, titleCase } from "@/utils/format";

interface AuditLog { id: number | string; user_email?: string; action: string; detail?: string; created_at?: string; }

const ROLES = ["Administrator", "Analyst", "Viewer"];

export default function AdminPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const admin = isAdmin(user);

  const stats = useQuery({
    queryKey: ["admin-stats"], enabled: admin,
    queryFn: () => api<Record<string, number>>("/admin/stats"),
  });
  const users = useQuery({
    queryKey: ["admin-users"], enabled: admin,
    queryFn: () => api<Paginated<User>>("/admin/users"),
  });
  const logs = useQuery({
    queryKey: ["admin-audit"], enabled: admin,
    queryFn: () => api<Paginated<AuditLog>>("/admin/audit-logs"),
  });

  const patchUser = useMutation({
    mutationFn: ({ id, body }: { id: number | string; body: { role?: string; is_active?: boolean } }) =>
      api<User>(`/admin/users/${id}`, { method: "PATCH", body }),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ["admin-users"] }); void qc.invalidateQueries({ queryKey: ["admin-audit"] }); },
  });

  if (!admin) {
    return (
      <Shell>
        <PageHeader title="Administration" />
        <section className={`${panelCls} flex flex-col items-center gap-3 py-16 text-center`}>
          <ShieldAlert className="h-12 w-12 text-amber-400" />
          <h2 className="text-xl font-extrabold text-white">Access denied</h2>
          <p className="max-w-md text-sm text-slate-400">
            Administration requires the Administrator role. You are signed in as{" "}
            <strong className="text-slate-200">{user?.role}</strong>. Ask an administrator to promote your account if you need access.
          </p>
        </section>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageHeader title="Administration" subtitle="Users, roles, platform counts and the audit trail." />
      {patchUser.isError && (
        <div className="mb-5 rounded-xl border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-200" role="alert">
          {patchUser.error instanceof Error ? patchUser.error.message : "User update failed"}
        </div>
      )}

      {stats.isLoading ? <Spinner label="Loading platform stats…" />
        : stats.error ? <ErrorState message={stats.error instanceof Error ? stats.error.message : "Failed to load stats"} onRetry={() => void stats.refetch()} />
        : stats.data && (
          <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {Object.entries(stats.data).slice(0, 8).map(([k, v], i) => (
              <StatCard key={k} label={titleCase(k)} value={formatNumber(v)}
                accent={["#22D3EE", "#8B5CF6", "#34D399", "#FBBF24"][i % 4]}
                icon={<Activity className="h-5 w-5" />} />
            ))}
          </div>
        )}

      <section className={`${panelCls} mb-5`}>
        <h2 className="mb-3 flex items-center gap-2 font-bold text-white"><Users className="h-5 w-5 text-cyanx" /> Users & roles</h2>
        {users.isLoading ? <Spinner />
          : users.error ? <ErrorState message={users.error instanceof Error ? users.error.message : "Failed to load users"} onRetry={() => void users.refetch()} />
          : users.data?.items.length ? (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] text-left text-sm">
                <thead><tr className="border-b border-white/[0.07] text-xs uppercase tracking-wider text-slate-500">
                  <th className="py-2 pr-3">User</th><th className="py-2 pr-3">Role</th><th className="py-2 pr-3">Active</th><th className="py-2">Joined</th>
                </tr></thead>
                <tbody>
                  {users.data.items.map((u) => (
                    <tr key={String(u.id)} className="border-b border-white/[0.04]">
                      <td className="py-3 pr-3">
                        <span className="font-medium text-slate-100">{u.full_name}</span>
                        <span className="block text-xs text-slate-500">{u.email}</span>
                      </td>
                      <td className="py-3 pr-3">
                        <select aria-label={`Role for ${u.email}`} className={`${inputCls} !w-44 !py-1.5`} value={u.role}
                          disabled={patchUser.isPending}
                          onChange={(e) => patchUser.mutate({ id: u.id, body: { role: e.target.value } })}>
                          {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                        </select>
                      </td>
                      <td className="py-3 pr-3">
                        <button
                          onClick={() => patchUser.mutate({ id: u.id, body: { is_active: !u.is_active } })}
                          disabled={patchUser.isPending}
                          aria-pressed={u.is_active}
                          className={`relative h-6 w-11 rounded-full transition ${u.is_active ? "bg-emerald-500/70" : "bg-slate-600/60"}`}>
                          <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white transition-all ${u.is_active ? "left-[22px]" : "left-0.5"}`} />
                          <span className="sr-only">{u.is_active ? "Deactivate" : "Activate"} {u.email}</span>
                        </button>
                        <Badge className={`ml-2 ${u.is_active ? "border-emerald-400/30 bg-emerald-500/10 text-emerald-300" : "border-red-400/30 bg-red-500/10 text-red-300"}`}>
                          {u.is_active ? "Active" : "Inactive"}
                        </Badge>
                      </td>
                      <td className="py-3 text-slate-400">{formatDate(u.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <EmptyState title="No users returned" />}
      </section>

      <section className={panelCls}>
        <h2 className="mb-3 flex items-center gap-2 font-bold text-white"><ScrollText className="h-5 w-5 text-violetx" /> Audit logs</h2>
        {logs.isLoading ? <Spinner />
          : logs.error ? <ErrorState message={logs.error instanceof Error ? logs.error.message : "Failed to load audit logs"} onRetry={() => void logs.refetch()} />
          : logs.data?.items.length ? (
            <div className="max-h-[480px] overflow-y-auto">
              <table className="w-full min-w-[640px] text-left text-sm">
                <thead className="sticky top-0 bg-[#101A2E]"><tr className="border-b border-white/[0.07] text-xs uppercase tracking-wider text-slate-500">
                  <th className="py-2 pr-3">Action</th><th className="py-2 pr-3">User</th><th className="py-2 pr-3">Detail</th><th className="py-2">When</th>
                </tr></thead>
                <tbody>
                  {logs.data.items.map((l) => (
                    <tr key={String(l.id)} className="border-b border-white/[0.04]">
                      <td className="py-2.5 pr-3"><Badge>{titleCase(l.action)}</Badge></td>
                      <td className="py-2.5 pr-3 text-slate-300">{l.user_email ?? "system"}</td>
                      <td className="max-w-[320px] truncate py-2.5 pr-3 text-slate-500">{l.detail ?? "—"}</td>
                      <td className="py-2.5 text-slate-400">{formatDate(l.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <EmptyState title="No audit entries yet" />}
      </section>
    </Shell>
  );
}
