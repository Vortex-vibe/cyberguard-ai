"use client";
import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowUpDown, Download, FileSpreadsheet, FlaskConical, Search, UploadCloud } from "lucide-react";
import Shell from "@/components/Shell";
import RecordBreakdown from "@/features/RecordBreakdown";
import {
  Badge, EmptyState, ErrorState, Modal, PageHeader, Pagination, Spinner,
  btnGhost, btnPrimary, inputCls, labelCls, panelCls,
} from "@/components/ui";
import { api, buildQuery, connectEvents, downloadFile } from "@/services/api";
import { DEFAULT_FEATURES, FEATURES, type AnalysisSession, type Paginated, type TrafficRecord } from "@/types";
import { cn, formatDate, formatNumber, formatPercent, truncate } from "@/utils/format";
import { labelBadgeClass, riskBadgeClass } from "@/utils/risk";

const PAGE_SIZE = 15;

export default function TrafficPage() {
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [preview, setPreview] = useState<string[][]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [label, setLabel] = useState("");
  const [anomaly, setAnomaly] = useState("");
  const [sort, setSort] = useState("row_index");
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<TrafficRecord | null>(null);
  const [predictValues, setPredictValues] = useState<Record<string, string>>(
    Object.fromEntries(Object.entries(DEFAULT_FEATURES).map(([k, v]) => [k, String(v)])),
  );
  const [predictResult, setPredictResult] = useState<TrafficRecord | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [progress, setProgress] = useState<{ rows: number; bot: number; anomalies: number; done: boolean } | null>(null);

  useEffect(() => connectEvents((event) => {
    if (event.type !== "analysis_progress") return;
    const d = event.data as { rows_processed?: number; bot?: number; anomalies?: number; done?: boolean };
    setProgress({ rows: d.rows_processed ?? 0, bot: d.bot ?? 0,
                  anomalies: d.anomalies ?? 0, done: Boolean(d.done) });
  }), []);

  const sessions = useQuery({
    queryKey: ["sessions", "traffic"],
    queryFn: () => api<Paginated<AnalysisSession>>("/analysis/sessions?page=1&page_size=50"),
  });
  const records = useQuery({
    queryKey: ["records", sessionId, search, label, anomaly, sort, page],
    enabled: Boolean(sessionId),
    queryFn: () => api<Paginated<TrafficRecord>>(
      `/analysis/sessions/${sessionId}/records${buildQuery({ search, label, anomaly, sort, page, page_size: PAGE_SIZE })}`,
    ),
  });
  const sessionDetail = useQuery({
    queryKey: ["session", sessionId],
    enabled: Boolean(sessionId),
    queryFn: () => api<AnalysisSession>(`/analysis/sessions/${sessionId}`),
  });

  const upload = useMutation({
    mutationFn: (f: File) => {
      const fd = new FormData();
      fd.append("file", f);
      return api<AnalysisSession>("/analysis/upload", { formData: fd });
    },
    onMutate: () => setProgress({ rows: 0, bot: 0, anomalies: 0, done: false }),
    onSuccess: (s) => {
      setNotice(`Analysed ${formatNumber(s.row_count)} rows from ${s.filename ?? "upload"} — classification, anomaly, rules and risk ran per row.`);
      setSessionId(String(s.id)); setPage(1);
      void qc.invalidateQueries({ queryKey: ["sessions"] });
      void qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (e) => setFileError(e instanceof Error ? e.message : "Upload failed"),
  });

  const predict = useMutation({
    mutationFn: () => {
      const features: Record<string, number> = {};
      for (const f of FEATURES) {
        const n = Number(predictValues[f]);
        if (Number.isNaN(n)) throw new Error(`"${f}" must be a number.`);
        features[f] = n;
      }
      return api<TrafficRecord>("/analysis/predict", { body: { features } });
    },
    onSuccess: setPredictResult,
    onError: (e) => setNotice(e instanceof Error ? e.message : "Prediction failed"),
  });

  const onPickFile = async (f: File | undefined) => {
    setFileError(null); setPreview([]);
    if (!f) { setFile(null); return; }
    if (!f.name.toLowerCase().endsWith(".csv")) { setFileError("Please choose a .csv file."); return; }
    if (f.size === 0) { setFileError("That file is empty."); return; }
    setFile(f);
    const text = await f.slice(0, 64 * 1024).text();
    setPreview(text.split(/\r?\n/).filter(Boolean).slice(0, 6).map((line) => line.split(",").slice(0, 8)));
  };

  const summary = sessionDetail.data?.summary;

  return (
    <Shell>
      <PageHeader title="Traffic Analysis" subtitle="Upload CIC-IDS2017-style flow CSVs. Every row is scored by classification, anomaly detection, rules and explainable risk — separately."
 />
      {notice && <div className="mb-5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100" role="status">{notice}</div>}

      <div className="grid gap-5 xl:grid-cols-5">
        <section className={`${panelCls} xl:col-span-2`}>
          <h2 className="mb-1 flex items-center gap-2 font-bold text-white"><UploadCloud className="h-5 w-5 text-cyanx" /> Upload flow CSV</h2>
          <p className="mb-4 text-sm text-slate-500">Common CIC-IDS2017 header variants are mapped automatically (trimmed, case-insensitive). <span className="font-semibold text-slate-300">No file size or row limit</span> — the file is streamed and analysed in chunks with live progress.</p>
          <input ref={fileRef} type="file" accept=".csv,text/csv" className="hidden"
            onChange={(e) => void onPickFile(e.target.files?.[0])} />
          <button type="button" onClick={() => fileRef.current?.click()}
            className="flex w-full flex-col items-center gap-2 rounded-2xl border border-dashed border-cyan-400/35 bg-cyan-400/[0.04] px-4 py-8 text-center transition hover:border-cyan-400/70">
            <FileSpreadsheet className="h-9 w-9 text-cyanx" />
            <span className="text-sm font-semibold text-white">{file ? file.name : "Choose a CSV file"}</span>
            <span className="text-xs text-slate-500">{file ? `${(file.size / 1024).toFixed(1)} KB — ready to analyse` : ".csv — no file size or row limit"}</span>
          </button>
          {fileError && <p role="alert" className="mt-3 rounded-xl border border-red-400/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">{fileError}</p>}
          {preview.length > 0 && (
            <div className="mt-4 overflow-x-auto rounded-xl border border-white/[0.07]">
              <table className="w-full text-left text-xs">
                <tbody>
                  {preview.map((row, i) => (
                    <tr key={i} className={i === 0 ? "bg-cyan-400/10 font-semibold text-cyan-100" : "text-slate-400"}>
                      {row.map((c, j) => <td key={j} className="whitespace-nowrap px-2.5 py-1.5">{truncate(c, 18)}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="border-t border-white/[0.06] px-3 py-1.5 text-[11px] text-slate-500">Preview: first rows, first 8 columns.</p>
            </div>
          )}
          <button className={`${btnPrimary} mt-4 w-full`} disabled={!file || upload.isPending}
            onClick={() => file && upload.mutate(file)}>
            {upload.isPending
              ? (progress && progress.rows > 0 ? "Analysing…" : "Uploading…")
              : "Analyse upload"}
          </button>
          {progress && (upload.isPending || progress.done) && (
            <div className="mt-4 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3" role="status" aria-live="polite">
              <div className="flex items-center justify-between text-sm">
                <span className="font-semibold text-cyan-100">{progress.done ? "Analysis complete" : progress.rows > 0 ? "Analysing live…" : "Uploading file…"}</span>
                <span className="font-mono text-cyan-200">{formatNumber(progress.rows)} rows</span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/10">
                <div className={`h-full rounded-full bg-cyan-400 transition-all ${progress.done ? "w-full" : "w-2/3 animate-pulse"}`} />
              </div>
              <p className="mt-2 text-xs text-cyan-200/80">
                {progress.rows > 0
                  ? `${formatNumber(progress.bot)} BOT · ${formatNumber(progress.anomalies)} anomalies so far`
                  : "Large files take a while to upload and analyse on free hosting — keep this tab open."}
              </p>
            </div>
          )}
        </section>

        <section className={`${panelCls} xl:col-span-3`}>
          <h2 className="mb-3 font-bold text-white">Analysis sessions</h2>
          {sessions.isLoading ? <Spinner label="Loading sessions…" />
            : sessions.error ? <ErrorState message={sessions.error instanceof Error ? sessions.error.message : "Failed to load sessions"} onRetry={() => void sessions.refetch()} />
            : sessions.data?.items.length ? (
              <ul className="max-h-[420px] space-y-2 overflow-y-auto pr-1">
                {sessions.data.items.map((s) => (
                  <li key={String(s.id)}>
                    <button onClick={() => { setSessionId(String(s.id)); setPage(1); }}
                      className={cn("flex w-full items-center justify-between gap-3 rounded-xl border px-4 py-3 text-left transition",
                        sessionId === String(s.id) ? "border-cyan-400/50 bg-cyan-400/10" : "border-white/[0.07] bg-white/[0.02] hover:border-cyan-400/30")}>
                      <span className="min-w-0">
                        <span className="block truncate font-medium text-white">{s.filename ?? `Session #${s.id}`}</span>
                        <span className="text-xs text-slate-500">{formatNumber(s.row_count)} rows · {formatDate(s.created_at)}</span>
                      </span>
                      {s.status && <Badge>{s.status}</Badge>}
                    </button>
                  </li>
                ))}
              </ul>
            ) : <EmptyState title="No sessions yet" hint="Upload a real flow CSV to get started. No file size or row limit." />}
          {summary && (
            <div className="mt-4 grid grid-cols-3 gap-3 text-center">
              {[["Benign", summary.benign, "#34D399"], ["Bot", summary.bot, "#F87171"], ["Anomalies", summary.anomalies, "#8B5CF6"]].map(([l, v, c]) => (
                <div key={String(l)} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                  <p className="text-xl font-extrabold" style={{ color: String(c) }}>{formatNumber(v as number)}</p>
                  <p className="text-xs uppercase tracking-wider text-slate-500">{l}</p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      <section className={`${panelCls} mt-5`}>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-bold text-white">Session records {sessionId ? <span className="text-slate-500">· #{sessionId}</span> : ""}</h2>
          {sessionId && (
            <button className={btnGhost} onClick={() => void downloadFile(`/analysis/sessions/${sessionId}/export.csv`, `session-${sessionId}-export.csv`).catch((e) => setNotice(e instanceof Error ? e.message : "Export failed"))}>
              <Download className="h-4 w-4" /> Export CSV
            </button>
          )}
        </div>
        {!sessionId ? <EmptyState title="Select a session" hint="Choose a session above (or upload a CSV) to inspect per-record engine verdicts." /> : (
          <>
            <div className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                <input aria-label="Search records" placeholder="Search records…" className={`${inputCls} pl-9`} value={search}
                  onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
              </div>
              <select aria-label="Filter by label" className={inputCls} value={label} onChange={(e) => { setLabel(e.target.value); setPage(1); }}>
                <option value="">All labels</option><option value="BENIGN">BENIGN</option><option value="BOT">BOT</option>
              </select>
              <select aria-label="Filter by anomaly" className={inputCls} value={anomaly} onChange={(e) => { setAnomaly(e.target.value); setPage(1); }}>
                <option value="">Anomaly: all</option><option value="true">Anomalous only</option><option value="false">Normal only</option>
              </select>
              <select aria-label="Sort records" className={inputCls} value={sort} onChange={(e) => { setSort(e.target.value); setPage(1); }}>
                <option value="row_index">Sort: row order</option>
                <option value="-risk_score">Sort: risk high → low</option>
                <option value="risk_score">Sort: risk low → high</option>
                <option value="-confidence">Sort: confidence high → low</option>
              </select>
            </div>
            {records.isLoading ? <Spinner label="Loading records…" />
              : records.error ? <ErrorState message={records.error instanceof Error ? records.error.message : "Failed to load records"} onRetry={() => void records.refetch()} />
              : records.data?.items.length ? (
                <>
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[760px] text-left text-sm">
                      <thead><tr className="border-b border-white/[0.07] text-xs uppercase tracking-wider text-slate-500">
                        <th className="py-2 pr-3">Row</th><th className="py-2 pr-3">Label</th><th className="py-2 pr-3">Confidence</th>
                        <th className="py-2 pr-3">Anomaly</th><th className="py-2 pr-3">Rules</th>
                        <th className="py-2 pr-3"><span className="inline-flex items-center gap-1">Risk <ArrowUpDown className="h-3 w-3" /></span></th><th className="py-2" />
                      </tr></thead>
                      <tbody>
                        {records.data.items.map((r) => (
                          <tr key={String(r.id)} className="border-b border-white/[0.04] hover:bg-white/[0.02]">
                            <td className="py-2.5 pr-3 text-slate-400">#{r.row_index ?? r.id}</td>
                            <td className="py-2.5 pr-3"><Badge className={labelBadgeClass(r.prediction?.label)}>{r.prediction?.label ?? "—"}</Badge></td>
                            <td className="py-2.5 pr-3 text-slate-300">{formatPercent(r.prediction?.confidence)}</td>
                            <td className="py-2.5 pr-3">{r.anomaly?.is_anomaly
                              ? <Badge className="border-violet-400/40 bg-violet-500/15 text-violet-200">ANOMALOUS</Badge>
                              : <span className="text-slate-500">Normal</span>}</td>
                            <td className="py-2.5 pr-3 text-slate-300">{r.rules?.length ?? 0} hit{(r.rules?.length ?? 0) === 1 ? "" : "s"}</td>
                            <td className="py-2.5 pr-3"><Badge className={riskBadgeClass(r.risk?.level, r.risk?.score)}>{Math.round(r.risk?.score ?? 0)} · {(r.risk?.level ?? "?").toUpperCase()}</Badge></td>
                            <td className="py-2.5 text-right">
                              <button className="text-sm font-semibold text-cyanx hover:text-white" onClick={() => setSelected(r)}>Engines</button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <Pagination page={page} pageSize={PAGE_SIZE} total={records.data.total} onPage={setPage} />
                </>
              ) : <EmptyState title="No records match" hint="Try clearing the search or filters." />}
          </>
        )}
      </section>

      <section className={`${panelCls} mt-5`}>
        <h2 className="mb-1 flex items-center gap-2 font-bold text-white"><FlaskConical className="h-5 w-5 text-violetx" /> Single-record prediction</h2>
        <p className="mb-4 text-sm text-slate-500">Enter the 21 flow features of a real record and run all four engines on it.</p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {FEATURES.map((f) => (
            <div key={f}>
              <label htmlFor={`feat-${f}`} className={labelCls}>{f}</label>
              <input id={`feat-${f}`} type="number" step="any" className={inputCls} value={predictValues[f]}
                onChange={(e) => setPredictValues((v) => ({ ...v, [f]: e.target.value }))} />
            </div>
          ))}
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <button className={btnPrimary} disabled={predict.isPending} onClick={() => predict.mutate()}>
            {predict.isPending ? "Predicting…" : "Run four engines"}
          </button>
          <button className={btnGhost} onClick={() => setPredictValues(Object.fromEntries(Object.entries(DEFAULT_FEATURES).map(([k, v]) => [k, String(v)])))}>
            Reset values
          </button>
        </div>
        {predictResult && <div className="mt-5"><RecordBreakdown record={predictResult} /></div>}
      </section>

      {selected && (
        <Modal title={`Record #${selected.row_index ?? selected.id} — engine breakdown`} onClose={() => setSelected(null)}>
          <RecordBreakdown record={selected} />
        </Modal>
      )}
    </Shell>
  );
}
