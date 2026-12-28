"use client";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpenCheck, Download, FileBarChart, FileText } from "lucide-react";
import Shell from "@/components/Shell";
import {
  Badge, EmptyState, ErrorState, PageHeader, Spinner,
  btnGhost, btnPrimary, inputCls, labelCls, panelCls,
} from "@/components/ui";
import { api, downloadFile } from "@/services/api";
import type { AnalysisSession, Paginated, ReportItem } from "@/types";
import { formatDate } from "@/utils/format";

export default function ReportsPage() {
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [format, setFormat] = useState<"pdf" | "docx">("pdf");
  const [title, setTitle] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const reports = useQuery({
    queryKey: ["reports"],
    queryFn: () => api<Paginated<ReportItem>>("/reports"),
  });
  const sessions = useQuery({
    queryKey: ["sessions", "reports"],
    queryFn: () => api<Paginated<AnalysisSession>>("/analysis/sessions?page=1&page_size=50"),
  });

  const generate = useMutation({
    mutationFn: () => api<ReportItem>("/reports", {
      body: { session_id: Number(sessionId) || sessionId, format, ...(title.trim() ? { title: title.trim() } : {}) },
    }),
    onSuccess: (r) => {
      setNotice(`Report generated${r.title ? `: ${r.title}` : ""}. Download it from the list below.`);
      void qc.invalidateQueries({ queryKey: ["reports"] });
    },
    onError: (e) => setNotice(e instanceof Error ? e.message : "Report generation failed"),
  });

  const download = (path: string, filename: string) =>
    void downloadFile(path, filename).catch((e) =>
      setNotice(e instanceof Error ? e.message : "Download failed — the file may not exist yet."));

  return (
    <Shell>
      <PageHeader title="Reports" subtitle="Professional PDF/DOCX exports for analysis sessions, plus the academic report." />
      {notice && <div className="mb-5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100" role="status">{notice}</div>}

      <div className="grid gap-5 xl:grid-cols-5">
        <section className={`${panelCls} h-fit xl:col-span-2`}>
          <h2 className="mb-4 flex items-center gap-2 font-bold text-white"><FileBarChart className="h-5 w-5 text-cyanx" /> Generate session report</h2>
          <div className="space-y-3">
            <div>
              <label className={labelCls} htmlFor="report-session">Analysis session</label>
              <select id="report-session" className={inputCls} value={sessionId} onChange={(e) => setSessionId(e.target.value)}>
                <option value="">Choose session…</option>
                {(sessions.data?.items ?? []).map((s) => (
                  <option key={String(s.id)} value={String(s.id)}>#{s.id} · {s.filename ?? "session"} ({s.row_count ?? "?"} rows)</option>
                ))}
              </select>
              {sessions.data?.items.length === 0 && <p className="mt-1.5 text-xs text-slate-500">No sessions yet — upload traffic first.</p>}
            </div>
            <div>
              <label className={labelCls} htmlFor="report-format">Format</label>
              <select id="report-format" className={inputCls} value={format} onChange={(e) => setFormat(e.target.value as "pdf" | "docx")}>
                <option value="pdf">PDF</option>
                <option value="docx">DOCX (Word)</option>
              </select>
            </div>
            <div>
              <label className={labelCls} htmlFor="report-title">Title (optional)</label>
              <input id="report-title" className={inputCls} placeholder="Weekly botnet traffic review" value={title}
                onChange={(e) => setTitle(e.target.value)} />
            </div>
            <button className={`${btnPrimary} w-full`} disabled={!sessionId || generate.isPending} onClick={() => generate.mutate()}>
              {generate.isPending ? "Generating…" : `Generate ${format.toUpperCase()} report`}
            </button>
          </div>

          <div className="mt-6 border-t border-white/[0.07] pt-5">
            <h3 className="mb-2 flex items-center gap-2 text-sm font-bold text-white"><BookOpenCheck className="h-4 w-4 text-violetx" /> Academic report</h3>
            <p className="mb-3 text-sm text-slate-500">The full project write-up — architecture, methodology, evaluation and limitations. Returns a clear error if it has not been generated yet.</p>
            <div className="flex flex-wrap gap-2">
              <button className={btnGhost} onClick={() => download("/reports/academic/pdf", "cyberguard-academic-report.pdf")}>
                <Download className="h-4 w-4" /> Academic PDF
              </button>
              <button className={btnGhost} onClick={() => download("/reports/academic/docx", "cyberguard-academic-report.docx")}>
                <Download className="h-4 w-4" /> Academic DOCX
              </button>
            </div>
          </div>
        </section>

        <section className={`${panelCls} xl:col-span-3`}>
          <h2 className="mb-3 font-bold text-white">Generated reports</h2>
          {reports.isLoading ? <Spinner label="Loading reports…" />
            : reports.error ? <ErrorState message={reports.error instanceof Error ? reports.error.message : "Failed to load reports"} onRetry={() => void reports.refetch()} />
            : reports.data?.items.length ? (
              <ul className="space-y-2">
                {reports.data.items.map((r) => (
                  <li key={String(r.id)} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.07] bg-white/[0.02] px-4 py-3">
                    <span className="flex min-w-0 items-center gap-3">
                      <FileText className="h-5 w-5 shrink-0 text-cyanx" />
                      <span className="min-w-0">
                        <span className="block truncate font-medium text-white">{r.title ?? `Report #${r.id}`}</span>
                        <span className="text-xs text-slate-500">
                          {r.session_id != null ? `Session #${r.session_id} · ` : ""}{formatDate(r.created_at)}
                        </span>
                      </span>
                      {r.format && <Badge>{String(r.format).toUpperCase()}</Badge>}
                    </span>
                    <button className={btnGhost}
                      onClick={() => download(`/reports/${r.id}/download`, `cyberguard-report-${r.id}.${r.format ?? "pdf"}`)}>
                      <Download className="h-4 w-4" /> Download
                    </button>
                  </li>
                ))}
              </ul>
            ) : <EmptyState title="No reports yet" hint="Generate your first session report using the form." />}
        </section>
      </div>
    </Shell>
  );
}
