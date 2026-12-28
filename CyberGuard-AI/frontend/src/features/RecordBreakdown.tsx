"use client";
import { Badge } from "@/components/ui";
import type { TrafficRecord } from "@/types";
import { formatPercent } from "@/utils/format";
import { labelBadgeClass, riskBadgeClass, severityBadgeClass } from "@/utils/risk";

/** Shows the four engines separately: ML classification, anomaly, rules, risk. */
export default function RecordBreakdown({ record }: { record: TrafficRecord }) {
  const risk = record.risk ?? { score: 0, level: "unknown", factors: [] };
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <section className="rounded-2xl border border-cyan-400/15 bg-white/[0.02] p-4">
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-cyan-300">1 · ML Classification</h3>
        <div className="flex items-center gap-3">
          <Badge className={labelBadgeClass(record.prediction?.label)}>{record.prediction?.label ?? "—"}</Badge>
          <span className="text-sm text-slate-300">Confidence {formatPercent(record.prediction?.confidence)}</span>
        </div>
        <p className="mt-2 text-xs text-slate-500">Engine: {record.prediction?.engine ?? "Random Forest classifier"}</p>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/[0.06]">
          <div className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-violet-500"
            style={{ width: `${Math.min(100, Math.max(0, (record.prediction?.confidence ?? 0) <= 1 ? (record.prediction?.confidence ?? 0) * 100 : record.prediction?.confidence ?? 0))}%` }} />
        </div>
      </section>

      <section className="rounded-2xl border border-violet-400/20 bg-white/[0.02] p-4">
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-violet-300">2 · Anomaly Detection</h3>
        <div className="flex items-center gap-3">
          <Badge className={record.anomaly?.is_anomaly ? "border-violet-400/40 bg-violet-500/15 text-violet-200" : "border-slate-400/30 bg-slate-500/10 text-slate-300"}>
            {record.anomaly?.is_anomaly ? "ANOMALOUS" : "NORMAL"}
          </Badge>
          <span className="text-sm text-slate-300">Score {record.anomaly?.score?.toFixed?.(3) ?? record.anomaly?.score ?? "—"}</span>
        </div>
        <p className="mt-2 text-xs text-slate-500">Engine: {record.anomaly?.engine ?? "Isolation Forest"}</p>
        {record.anomaly?.explanation && <p className="mt-2 text-sm text-slate-400">{record.anomaly.explanation}</p>}
        <p className="mt-2 text-xs italic text-slate-500">Unusual does not automatically mean malicious — context matters.</p>
      </section>

      <section className="rounded-2xl border border-amber-400/20 bg-white/[0.02] p-4">
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-amber-300">3 · Rule Engine</h3>
        {record.rules?.length ? (
          <ul className="space-y-2">
            {record.rules.map((r, i) => (
              <li key={`${r.rule}-${i}`} className="flex items-start justify-between gap-3 text-sm">
                <span><span className="font-medium text-slate-200">{r.rule}</span>
                  <span className="block text-xs text-slate-500">{r.description}</span></span>
                <Badge className={severityBadgeClass(r.severity)}>{r.severity}</Badge>
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-slate-500">No deterministic rules triggered for this record.</p>}
      </section>

      <section className="rounded-2xl border border-red-400/20 bg-white/[0.02] p-4">
        <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-red-300">4 · Explainable Risk Score</h3>
        <div className="flex items-center gap-3">
          <span className="text-3xl font-extrabold text-white">{Math.round(risk.score)}<span className="text-base text-slate-500">/100</span></span>
          <Badge className={riskBadgeClass(risk.level, risk.score)}>{(risk.level ?? "unknown").toUpperCase()}</Badge>
        </div>
        {risk.factors?.length ? (
          <ul className="mt-3 space-y-1.5 text-sm">
            {risk.factors.map((f, i) => (
              <li key={`${f.factor}-${i}`} className="flex items-start justify-between gap-3">
                <span className="text-slate-300">{f.factor}{f.detail && <span className="block text-xs text-slate-500">{f.detail}</span>}</span>
                <span className="font-semibold text-amber-300">+{f.points}</span>
              </li>
            ))}
          </ul>
        ) : <p className="mt-2 text-sm text-slate-500">No risk factors contributed points.</p>}
      </section>

      {record.features && Object.keys(record.features).length > 0 && (
        <section className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-4 md:col-span-2">
          <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-400">Flow features</h3>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
            {Object.entries(record.features).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-2 border-b border-white/[0.04] pb-1">
                <dt className="text-slate-500">{k}</dt>
                <dd className="font-medium text-slate-200">{typeof v === "number" ? v.toLocaleString(undefined, { maximumFractionDigits: 2 }) : String(v)}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
    </div>
  );
}
