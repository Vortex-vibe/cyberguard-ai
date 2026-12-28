"use client";
import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Activity, AlertTriangle, Gauge, Globe, Timer } from "lucide-react";
import Shell from "@/components/Shell";
import IncidentTable from "@/components/IncidentTable";
import { LiveTrafficChart, SignatureDonut } from "@/components/Charts";
import { useSocControls } from "@/components/SocControls";
import { ChartCard, ErrorState, PageHeader, Spinner, StatCard, panelCls } from "@/components/ui";
import { api, connectEvents } from "@/services/api";
import type { LiveSummary, LiveTimeseries, LiveTrafficItem } from "@/types";
import { formatNumber } from "@/utils/format";

function LiveInner() {
  const soc = useSocControls();
  const params = useSearchParams();
  const flaggedOnly = params.get("flagged") === "1";
  const [stream, setStream] = useState<LiveTrafficItem[]>([]);
  const [connected, setConnected] = useState(false);

  const recent = useQuery({
    queryKey: ["live-recent", soc.minutes, soc.protocol, soc.search, flaggedOnly],
    queryFn: () => api<{ items: LiveTrafficItem[]; protocol_note?: string }>(
      `/live/recent?limit=200&minutes=${soc.minutes}&protocol=${soc.protocol}&search=${encodeURIComponent(soc.search)}&flagged_only=${flaggedOnly}`),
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

  useEffect(() => {
    if (!soc.liveStream) { setConnected(false); return; }
    return connectEvents((event) => {
      setConnected(true);
      if (event.type !== "live_traffic") return;
      const item = event.data as unknown as LiveTrafficItem;
      setStream((prev) => [item, ...prev.filter((r) => r.id !== item.id)].slice(0, 200));
    });
  }, [soc.liveStream]);

  const rows = useMemo(() => {
    if (soc.protocol !== "all" && soc.protocol !== "https") return [];
    const seen = new Set<number>(); const merged: LiveTrafficItem[] = [];
    const needle = soc.search.toLowerCase();
    for (const row of [...stream, ...(recent.data?.items ?? [])]) {
      if (seen.has(row.id)) continue;
      if (flaggedOnly && row.risk_level !== "high" && row.risk_level !== "critical") continue;
      if (needle && !`${row.path} ${row.method} ${row.ip_truncated} ${row.rules.map((r) => r.rule).join(" ")}`.toLowerCase().includes(needle)) continue;
      seen.add(row.id); merged.push(row);
    }
    return merged.slice(0, 200);
  }, [stream, recent.data, soc.search, soc.protocol, flaggedOnly]);

  const s = summary.data;
  return (
    <Shell>
      <PageHeader
        title="Live Traffic"
        subtitle="Real requests to this server, live. Not local packet capture."
        actions={
          <span className="inline-flex items-center gap-2 rounded-full border border-emerald-500/50 bg-emerald-500/10 px-3 py-1.5 text-xs font-semibold text-emerald-600">
            <span className="relative flex h-2 w-2">
              {soc.liveStream && connected && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />}
              <span className="relative inline-flex h-2 w-2 rounded-full bg-[#10B981]" />
            </span>
            {!soc.liveStream ? "Stream paused" : connected ? "Streaming live" : "Connecting…"}
          </span>
        }
      />
      {summary.error ? (
        <ErrorState message={summary.error instanceof Error ? summary.error.message : "Failed to load live summary"}
          onRetry={() => void summary.refetch()} />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard label="Requests / min" value={formatNumber(s?.requests_per_minute ?? 0)} hint="Last 60s" icon={<Activity className="h-5 w-5" />} />
            <StatCard label={`Requests (${soc.range})`} value={formatNumber(s?.total_requests ?? 0)} hint={`${formatNumber(s?.unique_clients ?? 0)} unique clients`} icon={<Globe className="h-5 w-5" />} />
            <StatCard label="Error rate" value={`${s?.error_percent ?? 0}%`} hint={`${formatNumber(s?.error_count ?? 0)} errors (${soc.range})`} accent="#EAB308" icon={<AlertTriangle className="h-5 w-5" />} />
            <StatCard label="Avg latency" value={`${Math.round(s?.avg_latency_ms ?? 0)} ms`} hint="Response time" accent="var(--cg-inbound)" icon={<Timer className="h-5 w-5" />} />
            <StatCard label="Threats flagged" value={formatNumber(s?.threats_flagged ?? 0)} hint={`High/critical · ${formatNumber(s?.flagged_ips ?? 0)} flagged IPs`} accent="#EF4444" icon={<Gauge className="h-5 w-5" />} />
          </div>

          <div className="mt-5 grid gap-5 xl:grid-cols-[65fr_35fr]">
            <ChartCard title="Traffic"
              subtitle={soc.range}>
              <LiveTrafficChart buckets={series.data?.buckets ?? []} />
            </ChartCard>
            <ChartCard title="Threats">
              <SignatureDonut data={s?.signature_counts ?? []} />
              <p className="mt-2 text-xs text-[var(--cg-muted)]">
                Risk: low {s?.risk_counts.low ?? 0} · med {s?.risk_counts.medium ?? 0} · high {s?.risk_counts.high ?? 0} · critical {s?.risk_counts.critical ?? 0}. IPs hashed/truncated.
              </p>
            </ChartCard>
          </div>

          <section className={`${panelCls} mt-5`}>
            <h2 className="mb-3 text-sm font-bold text-[var(--cg-text)]">
              Live incidents{flaggedOnly ? " · flagged" : ""}
            </h2>
            {recent.isLoading && rows.length === 0 ? <Spinner label="Loading live traffic…" />
              : <IncidentTable rows={rows} protocolNote={recent.data?.protocol_note} />}
          </section>
        </>
      )}
    </Shell>
  );
}

export default function LiveTrafficPage() {
  return <Suspense fallback={null}><LiveInner /></Suspense>;
}
