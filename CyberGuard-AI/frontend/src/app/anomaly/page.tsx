"use client";
import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Info, Radar, Settings2 } from "lucide-react";
import Shell from "@/components/Shell";
import { DualLine } from "@/components/Charts";
import RecordBreakdown from "@/features/RecordBreakdown";
import {
  Badge, ChartCard, EmptyState, ErrorState, Modal, PageHeader, Spinner, StatCard,
  btnPrimary, inputCls, labelCls, panelCls,
} from "@/components/ui";
import { api } from "@/services/api";
import { useAuth, isAdmin } from "@/hooks/useAuth";
import type { TrafficRecord } from "@/types";
import { cn, formatNumber, formatPercent } from "@/utils/format";
import { labelBadgeClass, riskBadgeClass } from "@/utils/risk";

interface AnomalySummary {
  total: number;
  anomalous: number;
  trend: { date: string; anomalies: number; total: number }[];
  recent: TrafficRecord[];
  note?: string;
}

export default function AnomalyPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [days, setDays] = useState(30);
  const [selected, setSelected] = useState<TrafficRecord | null>(null);
  const [contamination, setContamination] = useState("0.05");
  const [notice, setNotice] = useState<string | null>(null);

  const summary = useQuery({
    queryKey: ["anomaly", days],
    queryFn: () => api<AnomalySummary>(`/anomaly/summary?days=${days}`),
  });
  const config = useQuery({
    queryKey: ["anomaly-config"],
    queryFn: () => api<{ contamination: number; note?: string }>("/anomaly/config"),
  });
  useEffect(() => {
    if (config.data) setContamination(String(config.data.contamination));
  }, [config.data]);

  const saveConfig = useMutation({
    mutationFn: () => {
      const value = Number(contamination);
      if (Number.isNaN(value) || value <= 0 || value >= 0.5) throw new Error("Contamination must be between 0 and 0.5 (exclusive), e.g. 0.05.");
      return api("/anomaly/config", { method: "PUT", body: { contamination: value } });
    },
    onSuccess: () => { setNotice("Anomaly contamination updated. New analyses will use the new threshold."); void qc.invalidateQueries({ queryKey: ["anomaly-config"] }); },
    onError: (e) => setNotice(e instanceof Error ? e.message : "Failed to update config"),
  });

  const d = summary.data;
  const rate = d && d.total > 0 ? d.anomalous / d.total : 0;

  return (
    <Shell>
      <PageHeader title="Anomaly Detection" subtitle="Isolation Forest outliers across analysed traffic."
        actions={
          <div className="flex rounded-xl border border-cyan-400/20 bg-white/[0.03] p-1" role="group" aria-label="Time range">
            {[7, 30, 90].map((n) => (
              <button key={n} onClick={() => setDays(n)}
                className={cn("rounded-lg px-3.5 py-1.5 text-sm font-semibold transition",
                  days === n ? "bg-[#0E7C86] text-white" : "text-slate-400 hover:text-white")}>{n}d</button>
            ))}
          </div>
        } />
      {notice && <div className="mb-5 rounded-xl border border-cyan-400/25 bg-cyan-500/10 px-4 py-3 text-sm text-cyan-100" role="status">{notice}</div>}
      <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-violet-400/25 bg-violet-500/10 px-4 py-3 text-sm text-violet-100">
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
        <span><strong>Unusual ≠ malicious.</strong> {d?.note ?? "An anomaly is a statistical outlier. Backups, software updates and new services can all look anomalous while being legitimate — always corroborate with classification, rules and context."}</span>
      </div>

      {summary.isLoading ? <Spinner label="Loading anomaly summary…" />
        : summary.error ? <ErrorState message={summary.error instanceof Error ? summary.error.message : "Failed to load"} onRetry={() => void summary.refetch()} />
        : d && (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              <StatCard label="Records examined" value={formatNumber(d.total)} hint={`Last ${days} days`} icon={<Radar className="h-5 w-5" />} />
              <StatCard label="Anomalous" value={formatNumber(d.anomalous)} accent="#8B5CF6" icon={<Radar className="h-5 w-5" />} />
              <StatCard label="Anomaly rate" value={formatPercent(rate)} hint="Compare with configured contamination" accent="#FBBF24" icon={<Radar className="h-5 w-5" />} />
            </div>
            <div className="mt-5 grid gap-5 xl:grid-cols-3">
              <ChartCard title="Anomaly trend" subtitle="Total vs anomalous records per day" className="xl:col-span-2">
                <DualLine data={d.trend ?? []} />
              </ChartCard>
              <section className={panelCls}>
                <h2 className="mb-2 flex items-center gap-2 text-sm font-bold text-white"><Settings2 className="h-4 w-4 text-violetx" /> Contamination</h2>
                <p className="mb-4 text-sm text-slate-500">
                  Expected fraction of outliers the Isolation Forest assumes
                  {config.data?.note ? ` — ${config.data.note}` : "."} Higher values flag more records as anomalous.
                </p>
                {isAdmin(user) ? (
                  <div className="space-y-3">
                    <div>
                      <label className={labelCls} htmlFor="contamination">Contamination (0–0.5)</label>
                      <input id="contamination" type="number" step="0.01" min="0.001" max="0.49" className={inputCls}
                        value={contamination} onChange={(e) => setContamination(e.target.value)} />
                    </div>
                    <button className={`${btnPrimary} w-full`} disabled={saveConfig.isPending} onClick={() => saveConfig.mutate()}>
                      {saveConfig.isPending ? "Saving…" : "Update contamination"}
                    </button>
                  </div>
                ) : (
                  <p className="text-sm text-slate-400">
                    Current value: <span className="font-bold text-white">{config.data?.contamination ?? "—"}</span>.
                    Only administrators can change it.
                  </p>
                )}
              </section>
            </div>

            <section className={`${panelCls} mt-5`}>
              <h2 className="mb-3 font-bold text-white">Recent anomalous records</h2>
              {d.recent?.length ? (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[680px] text-left text-sm">
                    <thead><tr className="border-b border-white/[0.07] text-xs uppercase tracking-wider text-slate-500">
                      <th className="py-2 pr-3">Record</th><th className="py-2 pr-3">Label</th><th className="py-2 pr-3">Anomaly score</th>
                      <th className="py-2 pr-3">Risk</th><th className="py-2 pr-3">Explanation</th><th className="py-2" />
                    </tr></thead>
                    <tbody>
                      {d.recent.map((r) => (
                        <tr key={String(r.id)} className="border-b border-white/[0.04]">
                          <td className="py-2.5 pr-3 text-slate-400">#{r.row_index ?? r.id}{r.session_id != null ? ` · session ${r.session_id}` : ""}</td>
                          <td className="py-2.5 pr-3"><Badge className={labelBadgeClass(r.prediction?.label)}>{r.prediction?.label ?? "—"}</Badge></td>
                          <td className="py-2.5 pr-3 text-violet-200">{r.anomaly?.score?.toFixed?.(3) ?? "—"}</td>
                          <td className="py-2.5 pr-3"><Badge className={riskBadgeClass(r.risk?.level, r.risk?.score)}>{Math.round(r.risk?.score ?? 0)} · {(r.risk?.level ?? "?").toUpperCase()}</Badge></td>
                          <td className="max-w-[280px] truncate py-2.5 pr-3 text-slate-500">{r.anomaly?.explanation ?? "—"}</td>
                          <td className="py-2.5 text-right">
                            <button className="font-semibold text-cyanx hover:text-white" onClick={() => setSelected(r)}>Engines</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <EmptyState title="No anomalous records in this window" hint="Upload traffic or widen the time range." />}
            </section>
          </>
        )}
      {selected && (
        <Modal title="Anomalous record — engine breakdown" onClose={() => setSelected(null)}>
          <RecordBreakdown record={selected} />
        </Modal>
      )}
    </Shell>
  );
}
