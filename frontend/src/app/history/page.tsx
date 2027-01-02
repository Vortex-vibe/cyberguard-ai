"use client";
import Link from "next/link";
import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { FileBarChart, History, Search, UploadCloud } from "lucide-react";
import Shell from "@/components/Shell";
import {
  Badge, EmptyState, ErrorState, PageHeader, Pagination, Spinner, StatCard,
  btnGhost, inputCls, panelCls,
} from "@/components/ui";
import { api, buildQuery } from "@/services/api";
import type { AnalysisSession, Paginated } from "@/types";
import { formatDate, formatNumber } from "@/utils/format";
import { statusBadgeClass } from "@/utils/risk";

const PAGE_SIZE = 12;

export default function HistoryPage() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const sessions = useQuery({
    queryKey: ["history", search, page],
    queryFn: () => api<Paginated<AnalysisSession>>(`/analysis/sessions${buildQuery({ search, page, page_size: PAGE_SIZE })}`),
  });

  const stats = useMemo(() => {
    const items = sessions.data?.items ?? [];
    return {
      shown: items.length,
      rows: items.reduce((sum, s) => sum + (s.row_count ?? 0), 0),
      total: sessions.data?.total ?? 0,
    };
  }, [sessions.data]);

  return (
    <Shell>
      <PageHeader title="Analysis History" subtitle="Every uploaded session, searchable — jump back into traffic records or generate a report."
        actions={<Link href="/traffic" className={btnGhost}><UploadCloud className="h-4 w-4" /> New analysis</Link>} />
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <StatCard label="Total sessions" value={formatNumber(stats.total)} icon={<History className="h-5 w-5" />} />
        <StatCard label="Sessions on this page" value={formatNumber(stats.shown)} accent="#8B5CF6" icon={<History className="h-5 w-5" />} />
        <StatCard label="Rows on this page" value={formatNumber(stats.rows)} accent="#34D399" icon={<History className="h-5 w-5" />} />
      </div>
      <section className={panelCls}>
        <div className="relative mb-4 max-w-md">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input aria-label="Search sessions" placeholder="Search by filename…" className={`${inputCls} pl-9`} value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        </div>
        {sessions.isLoading ? <Spinner label="Loading history…" />
          : sessions.error ? <ErrorState message={sessions.error instanceof Error ? sessions.error.message : "Failed to load history"} onRetry={() => void sessions.refetch()} />
          : sessions.data?.items.length ? (
            <>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[720px] text-left text-sm">
                  <thead><tr className="border-b border-white/[0.07] text-xs uppercase tracking-wider text-slate-500">
                    <th className="py-2 pr-3">Session</th><th className="py-2 pr-3">Rows</th><th className="py-2 pr-3">Status</th>
                    <th className="py-2 pr-3">Analysed</th><th className="py-2 text-right">Actions</th>
                  </tr></thead>
                  <tbody>
                    {sessions.data.items.map((s) => (
                      <tr key={String(s.id)} className="border-b border-white/[0.04] hover:bg-white/[0.02]">
                        <td className="py-3 pr-3">
                          <span className="font-medium text-slate-100">{s.filename ?? `Session #${s.id}`}</span>
                          <span className="block text-xs text-slate-500">#{s.id}{s.columns ? ` · ${s.columns.length} columns` : ""}</span>
                        </td>
                        <td className="py-3 pr-3 text-slate-300">{formatNumber(s.row_count)}</td>
                        <td className="py-3 pr-3">{s.status ? <Badge className={statusBadgeClass(s.status)}>{s.status}</Badge> : "—"}</td>
                        <td className="py-3 pr-3 text-slate-400">{formatDate(s.created_at)}</td>
                        <td className="py-3 text-right">
                          <span className="inline-flex gap-3">
                            <Link href="/traffic" className="inline-flex items-center gap-1 font-semibold text-cyanx hover:text-white">
                              <UploadCloud className="h-4 w-4" /> Records
                            </Link>
                            <Link href="/reports" className="inline-flex items-center gap-1 font-semibold text-violet-300 hover:text-white">
                              <FileBarChart className="h-4 w-4" /> Report
                            </Link>
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination page={page} pageSize={PAGE_SIZE} total={sessions.data.total} onPage={setPage} />
            </>
          ) : <EmptyState title="No sessions in history" hint="Upload a traffic CSV to start building history." action={{ label: "Analyse traffic", href: "/traffic" }} />}
      </section>
    </Shell>
  );
}
