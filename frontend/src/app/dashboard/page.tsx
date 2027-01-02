"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Activity, Gauge, HeartPulse, Radar, ShieldAlert, Wifi } from "lucide-react";
import Shell from "@/components/Shell";
import { Donut, FeatureImportance, LiveTrafficChart, RiskBars, SignatureDonut, Sparkline, TrendArea } from "@/components/Charts";
import IncidentTable from "@/components/IncidentTable";
import { useSocControls } from "@/components/SocControls";
import { Badge, ChartCard, EmptyState, ErrorState, PageHeader, Spinner, panelCls } from "@/components/ui";
import { api, connectEvents } from "@/services/api";
import type { DashboardSummary, LiveSummary, LiveTimeseries, LiveTrafficItem } from "@/types";
import { formatNumber, titleCase, truncate } from "@/utils/format";
import { severityBadgeClass, statusBadgeClass } from "@/utils/risk";

function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(2)} MB`;
  return `${(n / 1024 ** 3).toFixed(2)} GB`;
}

function Kpi({ label, value, hint, icon, accent, children }: {
  label: string; value: string; hint: string; icon: React.ReactNode; accent: string; children?: React.ReactNode;
}) {
  return (
    <section className={`${panelCls} relative overflow-hidden`}>
      <div className="absolute inset-x-0 top-0 h-0.5" style={{ background: accent }} />
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[var(--cg-muted)]">{label}</p>
          <p className="mt-2 font-mono text-3xl font-extrabold text-[var(--cg-text)]">{value}</p>
          <p className="mt-1 text-xs text-[var(--cg-muted)]">{hint}</p>
        </div>
        <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-hover)] p-2.5" style={{ color: accent }}>{icon}</div>
      </div>
      {children}
    </section>
  );
}

export default function DashboardPage() {
  const soc = useSocControls();
  const [stream, setStream] = useState<LiveTrafficItem[]>([]);
  const dash = useQuery({
    queryKey: ["dashboard"],
    queryFn: () => api<DashboardSummary>("/dashboard/summary?days=30"),
  });
  const summary = useQuery({
    queryKey: ["live-summary", soc.minutes],
    queryFn: () => api<LiveSummary>(`/live/summary?minutes=${soc.minutes}`),
    refetchInterval: soc.liveStream ? 15000 : false,
  });
  const series = useQuery({
    queryKey: ["live-timeseries", soc.minutes],
    queryFn: () => api<LiveTimeseries>(`/live/timeseries?minutes=${soc.minutes}`),
    refetchInterval: soc.liveStream ? 15000 : false,
  });
  const recent = useQuery({
    queryKey: ["live-recent", soc.minutes, soc.protocol, soc.search],
    queryFn: () => api<{ items: LiveTrafficItem[]; protocol_note?: string }>(
      `/live/recent?limit=100&minutes=${soc.minutes}&protocol=${soc.protocol}&search=${encodeURIComponent(soc.search)}`),
    refetchInterval: soc.liveStream ? 30000 : false,
  });

  useEffect(() => {
    if (!soc.liveStream) return;
    return connectEvents((event) => {
      if (event.type !== "live_traffic") return;
      const item = event.data as unknown as LiveTrafficItem;
      setStream((prev) => [item, ...prev.filter((r) => r.id !== item.id)].slice(0, 100));
    });
  }, [soc.liveStream]);

  const rows = useMemo(() => {
    if (soc.protocol !== "all" && soc.protocol !== "https") return [];
    const seen = new Set<number>(); const merged: LiveTrafficItem[] = [];
    const needle = soc.search.toLowerCase();
    for (const row of [...stream, ...(recent.data?.items ?? [])]) {
      if (seen.has(row.id)) continue;
      if (needle && !`${row.path} ${row.method} ${row.ip_truncated} ${row.rules.map((r) => r.rule).join(" ")}`.toLowerCase().includes(needle)) continue;
      seen.add(row.id); merged.push(row);
    }
    return merged.slice(0, 50);
  }, [stream, recent.data, soc.search, soc.protocol]);

  const s = summary.data;
  const d = dash.data;
  const buckets = series.data?.buckets ?? [];
  const threats = (s?.threats_flagged ?? 0) + (d?.bot ?? 0);

  return (
    <Shell>
      <PageHeader title="Overview"
        subtitle="Real traffic, analysed live."
        actions={<Link href="/live" className="inline-flex items-center gap-2 rounded-lg bg-[var(--cg-inbound)] px-4 py-2.5 text-sm font-semibold text-white hover:opacity-90">
          <Activity className="h-4 w-4" /> Live Traffic</Link>} />
      {summary.error ? (
        <ErrorState message={summary.error instanceof Error ? summary.error.message : "Failed to load live data"}
          onRetry={() => void summary.refetch()} />
      ) : (
        <>
          {/* Row 1 — KPI cards (real data) */}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Kpi label="Traffic" accent="var(--cg-inbound)" icon={<Wifi className="h-5 w-5" />}
              value={`${formatNumber(s?.requests_per_minute ?? 0)} req/min`}
              hint={`${formatBytes(s?.total_bytes ?? 0)} · ${formatNumber(s?.total_requests ?? 0)} requests`}>
              <div className="mt-3"><Sparkline data={buckets.map((b) => b.inbound)} /></div>
            </Kpi>
            <Kpi label="Threats flagged" accent="#EF4444" icon={<ShieldAlert className="h-5 w-5" />}
              value={formatNumber(threats)}
              hint={`${formatNumber(s?.threats_flagged ?? 0)} live · ${formatNumber(d?.bot ?? 0)} BOT flows`}>
              <div className="mt-3 flex gap-2">
                <Badge className="border-red-500/50 bg-red-500/10 text-red-500">Critical {s?.risk_counts.critical ?? 0}</Badge>
                <Badge className="border-orange-500/50 bg-orange-500/10 text-orange-500">High {s?.risk_counts.high ?? 0}</Badge>
              </div>
            </Kpi>
            <Kpi label="Inspected / sec" accent="var(--cg-clean)" icon={<Gauge className="h-5 w-5" />}
              value={`${(s?.requests_per_second ?? 0).toFixed(2)} rps`}
              hint={`${Math.round(s?.avg_latency_ms ?? 0)} ms · ${s?.error_percent ?? 0}% errors`}>
              <div className="mt-3"><Sparkline data={buckets.map((b) => b.clean)} color="var(--cg-clean)" /></div>
            </Kpi>
            <Kpi label="Flagged IPs" accent="#F97316" icon={<Radar className="h-5 w-5" />}
              value={formatNumber(s?.flagged_ips ?? 0)}
              hint={`${formatNumber(s?.unique_clients ?? 0)} clients`}>
              <Link href="/live?flagged=1" className="mt-3 inline-block text-sm font-bold text-[var(--cg-inbound)] hover:underline">
                Review →
              </Link>
            </Kpi>
          </div>

          {/* Row 2 — chart + breakdown */}
          <div className="mt-5 grid gap-5 xl:grid-cols-[65fr_35fr]">
            <ChartCard title="Traffic" subtitle={soc.range}>
              <LiveTrafficChart buckets={buckets} />
            </ChartCard>
            <ChartCard title="Threats">
              <SignatureDonut data={s?.signature_counts ?? []} />
              <div className="mt-3 space-y-3">
                <div>
                  <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[var(--cg-muted)]">Top IPs</p>
                  {(s?.top_sources ?? []).length ? (
                    <ul className="space-y-1.5">
                      {(s?.top_sources ?? []).slice(0, 5).map((x) => (
                        <li key={x.ip} className="flex justify-between gap-3 text-sm">
                          <span className="font-mono text-xs text-[var(--cg-text)]">{x.ip}</span>
                          <span className="font-mono text-xs text-[var(--cg-muted)]">{formatNumber(x.count)}</span>
                        </li>
                      ))}
                    </ul>
                  ) : <p className="text-sm text-[var(--cg-muted)]">None yet.</p>}
                </div>
                <div>
                  <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[var(--cg-muted)]">Top endpoints</p>
                  {(s?.top_paths ?? []).length ? (
                    <ul className="space-y-1.5">
                      {(s?.top_paths ?? []).slice(0, 5).map((x) => (
                        <li key={x.path} className="flex justify-between gap-3 text-sm">
                          <span className="truncate font-mono text-xs text-[var(--cg-text)]">{x.path}</span>
                          <span className="font-mono text-xs text-[var(--cg-muted)]">{formatNumber(x.count)}</span>
                        </li>
                      ))}
                    </ul>
                  ) : <p className="text-sm text-[var(--cg-muted)]">None yet.</p>}
                </div>
              </div>
            </ChartCard>
          </div>

          {/* Row 3 — incident stream */}
          <section className={`${panelCls} mt-5`}>
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-bold text-[var(--cg-text)]">Live incidents</h2>
              <span className="text-xs text-[var(--cg-muted)]">
                {soc.liveStream ? "Live" : "Paused"} · {soc.range}
              </span>
            </div>
            {recent.isLoading && !rows.length ? <Spinner label="Loading…" />
              : <IncidentTable rows={rows} protocolNote={recent.data?.protocol_note} />}
          </section>

          {/* Analysed-upload overview (real uploads only) */}
          {dash.isLoading ? <Spinner label="Loading…" /> : d && (
            <>
              {d.total_records === 0 && (
                <div className="mt-5"><EmptyState title="No uploads yet" hint="Analyse a traffic CSV to see results here." action={{ label: "Analyse traffic", href: "/traffic" }} /></div>
              )}
              <div className="mt-5 grid gap-5 xl:grid-cols-2">
                <ChartCard title="Uploads / day">
                  <TrendArea data={(d.activity ?? []).map((a) => ({ date: a.date, count: a.count }))} />
                </ChartCard>
                <ChartCard title="Risk">
                  <RiskBars distribution={d.risk_distribution ?? {}} />
                </ChartCard>
                <ChartCard title="Benign vs BOT">
                  <Donut data={d.classification_distribution ?? []} />
                </ChartCard>
                <ChartCard title="Key features">
                  <FeatureImportance data={d.feature_importance ?? []} limit={8} />
                </ChartCard>
              </div>
              <section className={`${panelCls} mt-5`}>
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="flex items-center gap-2 text-sm font-bold text-[var(--cg-text)]">
                    <HeartPulse className="h-4 w-4 text-[var(--cg-inbound)]" /> Recent events
                  </h2>
                  <Link href="/events" className="text-sm font-semibold text-[var(--cg-inbound)] hover:underline">View all</Link>
                </div>
                {d.recent_events?.length ? (
                  <ul className="space-y-2">
                    {d.recent_events.slice(0, 6).map((e) => (
                      <li key={String(e.id)} className="flex flex-wrap items-center gap-2 border-b border-[var(--cg-border)]/60 pb-2 text-sm">
                        <span className="font-medium text-[var(--cg-text)]">{titleCase(e.event_type)}</span>
                        <Badge className={severityBadgeClass(e.severity)}>{e.severity}</Badge>
                        <Badge className={statusBadgeClass(e.status)}>{titleCase(e.status)}</Badge>
                        <span className="text-xs text-[var(--cg-muted)]">{truncate(typeof e.detail === "string" ? e.detail : e.source ?? "", 80)}</span>
                      </li>
                    ))}
                  </ul>
                ) : <EmptyState title="No events yet" />}
              </section>
            </>
          )}
        </>
      )}
    </Shell>
  );
}
