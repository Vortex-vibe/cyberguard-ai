"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Database, FlaskConical, RefreshCw, TriangleAlert } from "lucide-react";
import Shell from "@/components/Shell";
import { FeatureImportance } from "@/components/Charts";
import {
  Badge, ChartCard, EmptyState, ErrorState, PageHeader, Spinner, StatCard, btnPrimary, panelCls,
} from "@/components/ui";
import { api } from "@/services/api";
import { isAdmin, useAuth } from "@/hooks/useAuth";
import type { ModelInfo, Paginated } from "@/types";
import { formatDate, formatPercent, titleCase } from "@/utils/format";

function ConfusionMatrix({ matrix, labels }: { matrix: number[][]; labels: string[] }) {
  const max = Math.max(1, ...matrix.flat());
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[340px] text-center text-sm" aria-label="Confusion matrix">
        <thead>
          <tr className="text-xs uppercase tracking-wider text-slate-500">
            <th className="p-2 text-left">Actual \ Predicted</th>
            {labels.map((l) => <th key={l} className="p-2">{l}</th>)}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={i}>
              <th className="p-2 text-left text-xs uppercase tracking-wider text-slate-500">{labels[i] ?? `Class ${i}`}</th>
              {row.map((v, j) => (
                <td key={j} className="p-1">
                  <div className="rounded-xl px-3 py-4 font-extrabold text-white"
                    style={{ background: i === j ? `rgba(34,211,238,${0.12 + (v / max) * 0.55})` : `rgba(248,113,113,${0.08 + (v / max) * 0.5})` }}>
                    {v}
                  </div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="mt-2 text-xs text-slate-500">Diagonal (cyan) = correct predictions. Off-diagonal (red) = errors.</p>
    </div>
  );
}

export default function ModelsPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const current = useQuery({ queryKey: ["model-current"], queryFn: () => api<ModelInfo>("/models/current") });
  const versions = useQuery({ queryKey: ["models"], queryFn: () => api<Paginated<ModelInfo>>("/models") });

  const train = useMutation({
    mutationFn: () => api<ModelInfo>("/models/train", { method: "POST" }),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["model-current"] });
      void qc.invalidateQueries({ queryKey: ["models"] });
      void qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const m = current.data;
  const metrics = m?.metrics ?? {};
  const labels = m?.labels?.length ? m.labels : ["BENIGN", "BOT"];
  const limitations = Array.isArray(m?.limitations) ? m.limitations : m?.limitations ? [m.limitations] : [];

  return (
    <Shell>
      <PageHeader title="Model Lab" subtitle="Current classifier, honest metrics, and what it cannot do."
        actions={isAdmin(user) ? (
          <button className={btnPrimary} disabled={train.isPending} onClick={() => train.mutate()}>
            <RefreshCw className={train.isPending ? "h-4 w-4 animate-spin" : "h-4 w-4"} />
            {train.isPending ? "Retraining…" : "Retrain on simulated training data"}
          </button>
        ) : undefined} />
      {train.isSuccess && <div className="mb-5 rounded-xl border border-emerald-400/25 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-100" role="status">Model retrained on the labelled simulated training data. Metrics below are refreshed.</div>}
      {train.isError && <div className="mb-5 rounded-xl border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-200" role="alert">{train.error instanceof Error ? train.error.message : "Retraining failed"}</div>}
      {!isAdmin(user) && <p className="mb-5 text-sm text-slate-500">Retraining is restricted to administrators; you can inspect the model freely.</p>}

      {current.isLoading ? <Spinner label="Loading model…" />
        : current.error ? <ErrorState message={current.error instanceof Error ? current.error.message : "Failed to load model"} onRetry={() => void current.refetch()} />
        : m && (
          <>
            <section className={`${panelCls} mb-5 flex flex-wrap items-center justify-between gap-4`}>
              <div className="flex items-center gap-4">
                <div className="rounded-2xl border border-cyan-400/25 bg-cyan-400/10 p-3.5 text-cyanx"><Bot className="h-7 w-7" /></div>
                <div>
                  <h2 className="text-lg font-extrabold text-white">{m.algorithm ?? "Random Forest"} {m.version ? <span className="text-slate-500">· {m.version}</span> : ""}</h2>
                  <p className="text-sm text-slate-500">
                    Labels: {labels.join(" / ")} · {m.features?.length ?? 21} features
                    {m.trained_at ? ` · trained ${formatDate(m.trained_at)}` : ""}
                  </p>
                </div>
              </div>
              {m.status && <Badge>{titleCase(m.status)}</Badge>}
            </section>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard label="Accuracy" value={formatPercent(metrics.accuracy)} icon={<FlaskConical className="h-5 w-5" />} />
              <StatCard label="Precision" value={formatPercent(metrics.precision)} accent="#8B5CF6" icon={<FlaskConical className="h-5 w-5" />} />
              <StatCard label="Recall" value={formatPercent(metrics.recall)} accent="#34D399" icon={<FlaskConical className="h-5 w-5" />} />
              <StatCard label="F1 score" value={formatPercent(metrics.f1)} accent="#FBBF24" icon={<FlaskConical className="h-5 w-5" />} />
            </div>
            <p className="mt-3 text-xs text-slate-500">Metrics are measured on a held-out split of the clearly labelled simulated CIC-IDS2017-style sample unless a real dataset was supplied — treat them as pipeline validation, not real-world detection rates.</p>

            <div className="mt-5 grid gap-5 xl:grid-cols-2">
              <ChartCard title="Confusion matrix" subtitle="Held-out evaluation">
                {metrics.confusion_matrix?.length
                  ? <ConfusionMatrix matrix={metrics.confusion_matrix} labels={labels} />
                  : <EmptyState title="No confusion matrix available" />}
              </ChartCard>
              <ChartCard title="Feature importance" subtitle="Relative contribution to classification">
                <FeatureImportance data={m.feature_importance ?? []} limit={12} />
              </ChartCard>
            </div>

            <div className="mt-5 grid gap-5 xl:grid-cols-2">
              <section className={panelCls}>
                <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-white"><Database className="h-4 w-4 text-cyanx" /> Dataset</h2>
                {typeof m.dataset === "string"
                  ? <p className="text-sm leading-relaxed text-slate-400">{m.dataset}</p>
                  : m.dataset
                    ? <pre className="whitespace-pre-wrap break-words text-xs text-slate-400">{JSON.stringify(m.dataset, null, 2)}</pre>
                    : <p className="text-sm text-slate-500">Deterministically simulated CIC-IDS2017-style sample (BENIGN/BOT), clearly labelled wherever used.</p>}
                {m.features && m.features.length > 0 && (
                  <div className="mt-4 flex flex-wrap gap-1.5">
                    {m.features.map((f) => <Badge key={f} className="border-white/10 bg-white/[0.03] text-slate-400">{f}</Badge>)}
                  </div>
                )}
              </section>
              <section className={panelCls}>
                <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-white"><TriangleAlert className="h-4 w-4 text-amber-300" /> Limitations</h2>
                {limitations.length ? (
                  <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-400">
                    {limitations.map((l, i) => <li key={i}>{l}</li>)}
                  </ul>
                ) : (
                  <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-400">
                    <li>Trained on simulated data by default — real traffic distributions will differ.</li>
                    <li>Binary BENIGN/BOT only; attack-family attribution needs labelled multi-class data.</li>
                    <li>Flow features cannot see encrypted payload content.</li>
                  </ul>
                )}
              </section>
            </div>

            <section className={`${panelCls} mt-5`}>
              <h2 className="mb-3 text-sm font-bold text-white">Model versions</h2>
              {versions.isLoading ? <Spinner />
                : versions.data?.items.length ? (
                  <ul className="space-y-2">
                    {versions.data.items.map((v, i) => (
                      <li key={`${v.version ?? i}`} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.07] bg-white/[0.02] px-4 py-3 text-sm">
                        <span className="font-medium text-white">{v.algorithm ?? "Model"} {v.version ? `· ${v.version}` : ""}</span>
                        <span className="text-slate-500">{v.trained_at ? formatDate(v.trained_at) : ""}</span>
                        {v.metrics?.accuracy !== undefined && <Badge>acc {formatPercent(v.metrics.accuracy)}</Badge>}
                        {v.status && <Badge className="border-violet-400/30 bg-violet-500/10 text-violet-300">{titleCase(v.status)}</Badge>}
                      </li>
                    ))}
                  </ul>
                ) : <EmptyState title="No version history returned" />}
            </section>
          </>
        )}
    </Shell>
  );
}
