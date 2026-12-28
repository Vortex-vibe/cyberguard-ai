"use client";
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FolderPlus, Link2, MessageSquarePlus, Search } from "lucide-react";
import Shell from "@/components/Shell";
import {
  Badge, EmptyState, ErrorState, PageHeader, Pagination, Spinner,
  btnGhost, btnPrimary, inputCls, labelCls, panelCls,
} from "@/components/ui";
import { api, buildQuery, downloadFile } from "@/services/api";
import type { AnalysisSession, Investigation, Paginated } from "@/types";
import { cn, formatDate, titleCase } from "@/utils/format";
import { severityBadgeClass, statusBadgeClass } from "@/utils/risk";

const SEVERITIES = ["low", "medium", "high", "critical"];
const STATUSES = ["open", "investigating", "contained", "resolved", "closed"];

export default function InvestigationsPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState({ title: "", description: "", severity: "medium", session_id: "" });
  const [note, setNote] = useState("");
  const [attachId, setAttachId] = useState("");
  const [edit, setEdit] = useState({ status: "open", severity: "medium", recommendations: "" });

  const list = useQuery({
    queryKey: ["investigations", search, status, page],
    queryFn: () => api<Paginated<Investigation>>(`/investigations${buildQuery({ search, status, page, page_size: 12 })}`),
  });
  const detail = useQuery({
    queryKey: ["investigation", selectedId],
    enabled: Boolean(selectedId),
    queryFn: () => api<Investigation>(`/investigations/${selectedId}`),
  });
  const sessions = useQuery({
    queryKey: ["sessions", "investigations"],
    queryFn: () => api<Paginated<AnalysisSession>>("/analysis/sessions?page=1&page_size=50"),
  });

  useEffect(() => {
    if (detail.data) setEdit({
      status: detail.data.status ?? "open",
      severity: detail.data.severity ?? "medium",
      recommendations: detail.data.recommendations ?? "",
    });
  }, [detail.data]);

  const invalidate = () => {
    void qc.invalidateQueries({ queryKey: ["investigations"] });
    void qc.invalidateQueries({ queryKey: ["investigation", selectedId] });
  };
  const fail = (e: unknown) => setNotice(e instanceof Error ? e.message : "Something went wrong");

  const create = useMutation({
    mutationFn: () => api<Investigation>("/investigations", {
      body: { title: form.title, description: form.description, severity: form.severity,
        ...(form.session_id ? { session_id: Number(form.session_id) || form.session_id } : {}) },
    }),
    onSuccess: (inv) => { setNotice(`Investigation “${inv.title}” created.`); setSelectedId(String(inv.id)); setForm({ title: "", description: "", severity: "medium", session_id: "" }); invalidate(); },
    onError: fail,
  });
  const update = useMutation({
    mutationFn: () => api<Investigation>(`/investigations/${selectedId}`, { method: "PATCH", body: edit }),
    onSuccess: () => { setNotice("Investigation updated."); invalidate(); },
    onError: fail,
  });
  const addNote = useMutation({
    mutationFn: () => api(`/investigations/${selectedId}/notes`, { body: { body: note } }),
    onSuccess: () => { setNote(""); invalidate(); },
    onError: fail,
  });
  const attach = useMutation({
    mutationFn: () => api(`/investigations/${selectedId}/attach`, { body: { session_id: Number(attachId) || attachId } }),
    onSuccess: () => { setNotice("Session attached."); invalidate(); },
    onError: fail,
  });

  const inv = detail.data;
  const sessionOptions = sessions.data?.items ?? [];

  return (
    <Shell>
      <PageHeader title="Investigations" subtitle="Turn suspicious traffic into tracked cases with notes, evidence sessions and recommendations." />
      {notice && <div className="mb-5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100" role="status">{notice}</div>}

      <div className="grid gap-5 xl:grid-cols-5">
        <div className="space-y-5 xl:col-span-2">
          <section className={panelCls}>
            <h2 className="mb-4 flex items-center gap-2 font-bold text-white"><FolderPlus className="h-5 w-5 text-cyanx" /> New investigation</h2>
            <div className="space-y-3">
              <div><label className={labelCls} htmlFor="inv-title">Title</label>
                <input id="inv-title" className={inputCls} placeholder="Suspected C2 beaconing from finance VLAN"
                  value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
              <div><label className={labelCls} htmlFor="inv-desc">Description</label>
                <textarea id="inv-desc" rows={3} className={inputCls} placeholder="What was observed, where, and why it matters…"
                  value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
              <div className="grid grid-cols-2 gap-3">
                <div><label className={labelCls} htmlFor="inv-sev">Severity</label>
                  <select id="inv-sev" className={inputCls} value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })}>
                    {SEVERITIES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
                  </select></div>
                <div><label className={labelCls} htmlFor="inv-session">Attach session (optional)</label>
                  <select id="inv-session" className={inputCls} value={form.session_id} onChange={(e) => setForm({ ...form, session_id: e.target.value })}>
                    <option value="">None</option>
                    {sessionOptions.map((s) => <option key={String(s.id)} value={String(s.id)}>#{s.id} · {s.filename ?? "session"}</option>)}
                  </select></div>
              </div>
              <button className={`${btnPrimary} w-full`} disabled={!form.title.trim() || create.isPending} onClick={() => create.mutate()}>
                {create.isPending ? "Creating…" : "Create investigation"}
              </button>
            </div>
          </section>

          <section className={panelCls}>
            <div className="mb-3 grid gap-3 sm:grid-cols-2">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                <input aria-label="Search investigations" placeholder="Search…" className={`${inputCls} pl-9`} value={search}
                  onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
              </div>
              <select aria-label="Filter by status" className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}>
                <option value="">All statuses</option>
                {STATUSES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
              </select>
            </div>
            {list.isLoading ? <Spinner />
              : list.error ? <ErrorState message={list.error instanceof Error ? list.error.message : "Failed to load"} onRetry={() => void list.refetch()} />
              : list.data?.items.length ? (
                <>
                  <ul className="space-y-2">
                    {list.data.items.map((i) => (
                      <li key={String(i.id)}>
                        <button onClick={() => setSelectedId(String(i.id))}
                          className={cn("w-full rounded-xl border px-4 py-3 text-left transition",
                            selectedId === String(i.id) ? "border-cyan-400/50 bg-cyan-400/10" : "border-white/[0.07] bg-white/[0.02] hover:border-cyan-400/30")}>
                          <span className="block font-medium text-white">{i.title}</span>
                          <span className="mt-1.5 flex flex-wrap gap-1.5">
                            <Badge className={severityBadgeClass(i.severity)}>{i.severity}</Badge>
                            <Badge className={statusBadgeClass(i.status)}>{titleCase(i.status)}</Badge>
                            <span className="text-xs text-slate-500">{formatDate(i.created_at)}</span>
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                  <Pagination page={page} pageSize={12} total={list.data.total} onPage={setPage} />
                </>
              ) : <EmptyState title="No investigations found" hint="Create your first case using the form above." />}
          </section>
        </div>

        <section className={`${panelCls} xl:col-span-3`}>
          {!selectedId ? <EmptyState title="Select an investigation" hint="Pick a case on the left to see notes, linked evidence and exports." />
            : detail.isLoading ? <Spinner label="Loading investigation…" />
            : detail.error ? <ErrorState message={detail.error instanceof Error ? detail.error.message : "Failed to load"} onRetry={() => void detail.refetch()} />
            : inv && (
              <div className="space-y-6">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-extrabold text-white">{inv.title}</h2>
                    <p className="mt-1 text-sm text-slate-400">{inv.description || "No description."}</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      <Badge className={severityBadgeClass(inv.severity)}>{inv.severity}</Badge>
                      <Badge className={statusBadgeClass(inv.status)}>{titleCase(inv.status)}</Badge>
                      {inv.session_id != null && <Badge>Session #{inv.session_id}</Badge>}
                      <span className="text-xs text-slate-500">Opened {formatDate(inv.created_at)}</span>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button className={btnGhost} onClick={() => void downloadFile(`/investigations/${inv.id}/report.pdf`, `investigation-${inv.id}.pdf`).catch(fail)}>
                      <Download className="h-4 w-4" /> PDF
                    </button>
                    <button className={btnGhost} onClick={() => void downloadFile(`/investigations/${inv.id}/report.docx`, `investigation-${inv.id}.docx`).catch(fail)}>
                      <Download className="h-4 w-4" /> DOCX
                    </button>
                  </div>
                </div>

                {(inv.linked_session || inv.session_summary) && (
                  <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-4 text-sm">
                    <h3 className="mb-1 font-bold text-white">Linked session evidence</h3>
                    <pre className="whitespace-pre-wrap break-words text-xs text-slate-400">
                      {JSON.stringify(inv.session_summary ?? inv.linked_session, null, 2)}
                    </pre>
                  </div>
                )}

                <div className="grid gap-3 sm:grid-cols-2">
                  <div><label className={labelCls} htmlFor="edit-status">Status</label>
                    <select id="edit-status" className={inputCls} value={edit.status} onChange={(e) => setEdit({ ...edit, status: e.target.value })}>
                      {STATUSES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
                    </select></div>
                  <div><label className={labelCls} htmlFor="edit-sev">Severity</label>
                    <select id="edit-sev" className={inputCls} value={edit.severity} onChange={(e) => setEdit({ ...edit, severity: e.target.value })}>
                      {SEVERITIES.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
                    </select></div>
                </div>
                <div>
                  <label className={labelCls} htmlFor="edit-rec">Recommendations</label>
                  <textarea id="edit-rec" rows={4} className={inputCls} placeholder="Isolate host, block C2 domain, force password reset…"
                    value={edit.recommendations} onChange={(e) => setEdit({ ...edit, recommendations: e.target.value })} />
                </div>
                <button className={btnPrimary} disabled={update.isPending} onClick={() => update.mutate()}>
                  {update.isPending ? "Saving…" : "Save status / severity / recommendations"}
                </button>

                <div className="flex flex-wrap items-end gap-3 border-t border-white/[0.07] pt-5">
                  <div className="min-w-[220px] flex-1">
                    <label className={labelCls} htmlFor="attach">Attach analysis session</label>
                    <select id="attach" className={inputCls} value={attachId} onChange={(e) => setAttachId(e.target.value)}>
                      <option value="">Choose session…</option>
                      {sessionOptions.map((s) => <option key={String(s.id)} value={String(s.id)}>#{s.id} · {s.filename ?? "session"} ({s.row_count ?? "?"} rows)</option>)}
                    </select>
                  </div>
                  <button className={btnGhost} disabled={!attachId || attach.isPending} onClick={() => attach.mutate()}>
                    <Link2 className="h-4 w-4" /> Attach
                  </button>
                </div>

                <div className="border-t border-white/[0.07] pt-5">
                  <h3 className="mb-3 font-bold text-white">Analyst notes</h3>
                  {inv.notes?.length ? (
                    <ul className="mb-4 space-y-3">
                      {inv.notes.map((n) => (
                        <li key={String(n.id)} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3.5">
                          <p className="text-sm text-slate-200">{n.body}</p>
                          <p className="mt-1 text-xs text-slate-500">{n.author ?? "Analyst"} · {formatDate(n.created_at)}</p>
                        </li>
                      ))}
                    </ul>
                  ) : <p className="mb-4 text-sm text-slate-500">No notes yet. Document your reasoning as you investigate.</p>}
                  <div className="flex gap-2">
                    <input aria-label="Add a note" className={inputCls} placeholder="Add a note…" value={note}
                      onChange={(e) => setNote(e.target.value)}
                      onKeyDown={(e) => { if (e.key === "Enter" && note.trim()) addNote.mutate(); }} />
                    <button className={btnPrimary} disabled={!note.trim() || addNote.isPending} onClick={() => addNote.mutate()}>
                      <MessageSquarePlus className="h-4 w-4" /> Add
                    </button>
                  </div>
                </div>
              </div>
            )}
        </section>
      </div>
    </Shell>
  );
}
