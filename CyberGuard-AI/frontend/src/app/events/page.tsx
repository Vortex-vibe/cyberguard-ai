"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Search } from "lucide-react";
import Shell from "@/components/Shell";
import {
  Badge, EmptyState, ErrorState, Modal, PageHeader, Pagination, Spinner,
  btnPrimary, inputCls, labelCls, panelCls,
} from "@/components/ui";
import { api, buildQuery } from "@/services/api";
import { isAnalystOrAbove, useAuth } from "@/hooks/useAuth";
import type { Paginated, SecurityEvent } from "@/types";
import { formatDate, titleCase, truncate } from "@/utils/format";
import { severityBadgeClass, statusBadgeClass } from "@/utils/risk";

const PAGE_SIZE = 15;
const STATUSES = ["new", "open", "investigating", "contained", "resolved", "closed"];
const SEVERITIES = ["low", "medium", "high", "critical"];

export default function EventsPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [type, setType] = useState("");
  const [severity, setSeverity] = useState("");
  const [status, setStatus] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [sort, setSort] = useState("-timestamp");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<SecurityEvent | null>(null);
  const [newStatus, setNewStatus] = useState("investigating");
  const [notice, setNotice] = useState<string | null>(null);

  const events = useQuery({
    queryKey: ["events", search, type, severity, status, dateFrom, dateTo, sort, page],
    queryFn: () => api<Paginated<SecurityEvent>>(`/events${buildQuery({
      search, type, severity, status, date_from: dateFrom, date_to: dateTo, sort, page, page_size: PAGE_SIZE,
    })}`),
  });

  const updateStatus = useMutation({
    mutationFn: () => api<SecurityEvent>(`/events/${selected?.id}`, { method: "PATCH", body: { status: newStatus } }),
    onSuccess: (e) => {
      setSelected(e);
      setNotice(`Event #${e.id} status updated to ${titleCase(e.status)}.`);
      void qc.invalidateQueries({ queryKey: ["events"] });
    },
    onError: (e) => setNotice(e instanceof Error ? e.message : "Update failed"),
  });

  const resetPage = () => setPage(1);

  return (
    <Shell>
      <PageHeader title="Security Events" subtitle="Explorer for detection, analysis and system events. Analysts and administrators can update status." />
      {notice && <div className="mb-5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100" role="status">{notice}</div>}
      <section className={panelCls}>
        <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input aria-label="Search events" placeholder="Search events…" className={`${inputCls} pl-9`} value={search}
              onChange={(e) => { setSearch(e.target.value); resetPage(); }} />
          </div>
          <input aria-label="Event type" placeholder="Type (e.g. bot_detected)" className={inputCls} value={type}
            onChange={(e) => { setType(e.target.value); resetPage(); }} />
          <select aria-label="Severity" className={inputCls} value={severity} onChange={(e) => { setSeverity(e.target.value); resetPage(); }}>
            <option value="">All severities</option>
            {SEVERITIES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
          </select>
          <select aria-label="Status" className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value); resetPage(); }}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
          </select>
          <div><label className={labelCls} htmlFor="date-from">From</label>
            <input id="date-from" type="date" className={inputCls} value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); resetPage(); }} /></div>
          <div><label className={labelCls} htmlFor="date-to">To</label>
            <input id="date-to" type="date" className={inputCls} value={dateTo} onChange={(e) => { setDateTo(e.target.value); resetPage(); }} /></div>
          <div><label className={labelCls} htmlFor="event-sort">Sort</label>
            <select id="event-sort" className={inputCls} value={sort} onChange={(e) => { setSort(e.target.value); resetPage(); }}>
              <option value="-timestamp">Newest first</option>
              <option value="timestamp">Oldest first</option>
              <option value="-severity">Severity high → low</option>
              <option value="severity">Severity low → high</option>
            </select></div>
        </div>

        {events.isLoading ? <Spinner label="Loading events…" />
          : events.error ? <ErrorState message={events.error instanceof Error ? events.error.message : "Failed to load events"} onRetry={() => void events.refetch()} />
          : events.data?.items.length ? (
            <>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[780px] text-left text-sm">
                  <thead><tr className="border-b border-white/[0.07] text-xs uppercase tracking-wider text-slate-500">
                    <th className="py-2 pr-3">Event</th><th className="py-2 pr-3">Source</th><th className="py-2 pr-3">Severity</th>
                    <th className="py-2 pr-3">Status</th><th className="py-2 pr-3">When</th><th className="py-2" />
                  </tr></thead>
                  <tbody>
                    {events.data.items.map((e) => (
                      <tr key={String(e.id)} className="border-b border-white/[0.04] hover:bg-white/[0.02]">
                        <td className="py-2.5 pr-3">
                          <span className="font-medium text-slate-100">{titleCase(e.event_type)}</span>
                          <span className="block text-xs text-slate-500">{truncate(typeof e.detail === "string" ? e.detail : "", 72)}</span>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-400">{e.source ?? "—"}</td>
                        <td className="py-2.5 pr-3"><Badge className={severityBadgeClass(e.severity)}>{e.severity}</Badge></td>
                        <td className="py-2.5 pr-3"><Badge className={statusBadgeClass(e.status)}>{titleCase(e.status)}</Badge></td>
                        <td className="py-2.5 pr-3 text-slate-400">{formatDate(e.timestamp ?? e.created_at)}</td>
                        <td className="py-2.5 text-right">
                          <button className="font-semibold text-cyanx hover:text-white"
                            onClick={() => { setSelected(e); setNewStatus(e.status); }}>Details</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination page={page} pageSize={PAGE_SIZE} total={events.data.total} onPage={setPage} />
            </>
          ) : <EmptyState title="No events match these filters" hint="Widen the date range or clear filters." />}
      </section>

      {selected && (
        <Modal title={`Event #${selected.id} — ${titleCase(selected.event_type)}`} onClose={() => setSelected(null)}>
          <dl className="grid gap-3 text-sm sm:grid-cols-2">
            {[
              ["Severity", selected.severity], ["Status", titleCase(selected.status)],
              ["Source", selected.source ?? "—"], ["Timestamp", formatDate(selected.timestamp ?? selected.created_at)],
              ["Session", selected.session_id != null ? `#${selected.session_id}` : "—"],
              ["Investigation", selected.investigation_id != null ? `#${selected.investigation_id}` : "—"],
            ].map(([k, v]) => (
              <div key={k} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                <dt className="text-xs uppercase tracking-wider text-slate-500">{k}</dt>
                <dd className="mt-1 font-medium text-slate-100">{v}</dd>
              </div>
            ))}
          </dl>
          <div className="mt-4 rounded-xl border border-white/[0.07] bg-white/[0.02] p-4">
            <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-400">Detail</h3>
            {typeof selected.detail === "string"
              ? <p className="text-sm leading-relaxed text-slate-300">{selected.detail}</p>
              : <pre className="whitespace-pre-wrap break-words text-xs text-slate-400">{JSON.stringify(selected.detail ?? {}, null, 2)}</pre>}
          </div>
          {isAnalystOrAbove(user) ? (
            <div className="mt-5 flex flex-wrap items-end gap-3">
              <div className="min-w-[200px] flex-1">
                <label className={labelCls} htmlFor="new-status">Update status</label>
                <select id="new-status" className={inputCls} value={newStatus} onChange={(e) => setNewStatus(e.target.value)}>
                  {STATUSES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
                </select>
              </div>
              <button className={btnPrimary} disabled={updateStatus.isPending || newStatus === selected.status}
                onClick={() => updateStatus.mutate()}>
                {updateStatus.isPending ? "Updating…" : "Update status"}
              </button>
            </div>
          ) : (
            <p className="mt-5 text-sm text-slate-500">Your Viewer role can inspect events; Analyst or Administrator is required to change status.</p>
          )}
        </Modal>
      )}
    </Shell>
  );
}
