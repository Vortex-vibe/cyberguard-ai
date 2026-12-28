"use client";
import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bell, HeartPulse, Plug, PlugZap, Radio } from "lucide-react";
import Shell from "@/components/Shell";
import { Badge, EmptyState, ErrorState, PageHeader, Spinner, StatCard, btnGhost, btnPrimary, panelCls } from "@/components/ui";
import { api, WS_URL, getAccessToken } from "@/services/api";
import { formatDate, formatNumber, titleCase } from "@/utils/format";
import { statusBadgeClass } from "@/utils/risk";

interface Health { status: string; database?: string; redis?: string; model?: string; version?: string; uptime_seconds?: number; }
interface SystemHealth { status: string; checks: Record<string, string>; counts: Record<string, number>; }
interface StreamEvent { type: string; message: string; data?: unknown; timestamp?: string; }
interface Notification { id: number | string; title: string; body?: string; is_read: boolean; created_at?: string; }

const TYPE_COLORS: Record<string, string> = {
  hello: "border-cyan-400/30 bg-cyan-500/10 text-cyan-300",
  analysis: "border-emerald-400/30 bg-emerald-500/10 text-emerald-300",
  health: "border-slate-400/30 bg-slate-500/10 text-slate-300",
  model: "border-violet-400/30 bg-violet-500/10 text-violet-300",
  alert: "border-red-400/30 bg-red-500/10 text-red-300",
  live_traffic: "border-cyan-400/30 bg-cyan-500/10 text-cyan-300",
  analysis_progress: "border-emerald-400/30 bg-emerald-500/10 text-emerald-300",
};

export default function HealthPage() {
  const health = useQuery({ queryKey: ["health"], queryFn: () => api<Health>("/health"), refetchInterval: 30_000 });
  const system = useQuery({ queryKey: ["health-system"], queryFn: () => api<SystemHealth>("/health/system"), refetchInterval: 30_000 });
  const notifications = useQuery({
    queryKey: ["notifications"],
    queryFn: () => api<{ items: Notification[] }>("/notifications"),
  });

  const [connected, setConnected] = useState(false);
  const [stream, setStream] = useState<StreamEvent[]>([]);
  const [wsError, setWsError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const disconnect = () => {
    wsRef.current?.close();
    wsRef.current = null;
    setConnected(false);
  };

  const connect = () => {
    const token = getAccessToken();
    if (!token) { setWsError("No access token — sign in again."); return; }
    setWsError(null);
    const ws = new WebSocket(`${WS_URL}/api/v1/ws/events?token=${encodeURIComponent(token)}`);
    wsRef.current = ws;
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onerror = () => setWsError("WebSocket connection error. Is the backend running and NEXT_PUBLIC_WS_URL correct?");
    ws.onmessage = (event) => {
      try {
        const parsed = JSON.parse(String(event.data)) as StreamEvent;
        setStream((s) => [{ ...parsed, timestamp: parsed.timestamp ?? new Date().toISOString() }, ...s].slice(0, 100));
      } catch {
        setStream((s) => [{ type: "health", message: String(event.data), timestamp: new Date().toISOString() }, ...s].slice(0, 100));
      }
    };
  };

  useEffect(() => () => { wsRef.current?.close(); }, []);

  const alerts = stream.filter((e) => e.type === "alert").slice(0, 5);
  const uptime = health.data?.uptime_seconds;

  return (
    <Shell>
      <PageHeader title="System Health" subtitle="Service checks, platform counts and the real-time event stream (live traffic, analysis progress, alerts)." />

      {health.isLoading || system.isLoading ? <Spinner label="Checking system health…" />
        : health.error && system.error ? (
          <ErrorState message={health.error instanceof Error ? health.error.message : "Health check failed"}
            onRetry={() => { void health.refetch(); void system.refetch(); }} />
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard label="Overall status" value={titleCase(system.data?.status ?? health.data?.status ?? "unknown")}
                icon={<HeartPulse className="h-5 w-5" />} />
              <StatCard label="API version" value={health.data?.version ?? "—"} accent="#8B5CF6" icon={<HeartPulse className="h-5 w-5" />} />
              <StatCard label="Uptime" value={uptime !== undefined ? `${Math.floor(uptime / 3600)}h ${Math.floor((uptime % 3600) / 60)}m` : "—"}
                accent="#34D399" icon={<HeartPulse className="h-5 w-5" />} />
              <StatCard label="Stream" value={connected ? "Connected" : "Disconnected"} accent={connected ? "#34D399" : "#FBBF24"}
                icon={<Radio className="h-5 w-5" />} />
            </div>

            <div className="mt-5 grid gap-5 xl:grid-cols-2">
              <section className={panelCls}>
                <h2 className="mb-3 text-sm font-bold text-white">Service checks</h2>
                <dl className="space-y-2 text-sm">
                  {Object.entries(system.data?.checks ?? {
                    database: health.data?.database, redis: health.data?.redis, model: health.data?.model,
                  }).map(([k, v]) => (
                    <div key={k} className="flex items-center justify-between border-b border-white/[0.04] pb-2">
                      <dt className="text-slate-400">{titleCase(k)}</dt>
                      <dd><Badge className={statusBadgeClass(String(v ?? "unknown"))}>{String(v ?? "unknown")}</Badge></dd>
                    </div>
                  ))}
                </dl>
                <p className="mt-3 text-xs text-slate-500">Redis/PostgreSQL are optional — documented fallbacks (in-process cache/events, SQLite) report their own status here.</p>
              </section>
              <section className={panelCls}>
                <h2 className="mb-3 text-sm font-bold text-white">Platform counts</h2>
                {system.data?.counts && Object.keys(system.data.counts).length ? (
                  <dl className="grid grid-cols-2 gap-3 text-sm">
                    {Object.entries(system.data.counts).map(([k, v]) => (
                      <div key={k} className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-3">
                        <dt className="text-xs uppercase tracking-wider text-slate-500">{titleCase(k)}</dt>
                        <dd className="mt-1 text-xl font-extrabold text-white">{formatNumber(v)}</dd>
                      </div>
                    ))}
                  </dl>
                ) : <EmptyState title="No counts reported" />}
              </section>
            </div>
          </>
        )}

      <section className={`${panelCls} mt-5`}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 font-bold text-white"><Radio className="h-5 w-5 text-cyanx" /> Real-time event stream</h2>
            <p className="mt-1 max-w-2xl text-sm text-slate-500">
              Real events as they happen: <strong className="text-slate-300">live analysed requests to this server</strong>,
              CSV analysis progress, health, model and alert events. It is <strong className="text-slate-300">not packet capture of your local network</strong>.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge className={connected ? "border-emerald-400/30 bg-emerald-500/10 text-emerald-300" : "border-amber-400/30 bg-amber-500/10 text-amber-300"}>
              <span className={`h-2 w-2 rounded-full ${connected ? "animate-pulse bg-emerald-400" : "bg-amber-400"}`} />
              {connected ? "Live" : "Offline"}
            </Badge>
            {connected
              ? <button className={btnGhost} onClick={disconnect}><PlugZap className="h-4 w-4" /> Disconnect</button>
              : <button className={btnPrimary} onClick={connect}><Plug className="h-4 w-4" /> Connect</button>}
            {stream.length > 0 && <button className={btnGhost} onClick={() => setStream([])}>Clear</button>}
          </div>
        </div>
        {wsError && <p role="alert" className="mt-3 rounded-xl border border-red-400/30 bg-red-500/10 px-3 py-2 text-sm text-red-200">{wsError}</p>}

        {alerts.length > 0 && (
          <div className="mt-4 rounded-xl border border-red-400/25 bg-red-500/[0.07] p-4">
            <h3 className="mb-2 flex items-center gap-2 text-sm font-bold text-red-200"><Bell className="h-4 w-4" /> Recent alerts</h3>
            <ul className="space-y-1.5 text-sm text-red-100">
              {alerts.map((a, i) => <li key={i}>{a.message} <span className="text-xs text-red-300/70">· {formatDate(a.timestamp)}</span></li>)}
            </ul>
          </div>
        )}

        <div className="mt-4 max-h-[420px] space-y-2 overflow-y-auto pr-1" aria-live="polite">
          {stream.length ? stream.map((e, i) => (
            <div key={`${e.timestamp}-${i}`} className="flex flex-wrap items-start gap-3 rounded-xl border border-white/[0.06] bg-white/[0.02] px-4 py-3">
              <Badge className={TYPE_COLORS[e.type] ?? TYPE_COLORS.health}>{e.type}</Badge>
              <div className="min-w-0 flex-1">
                <p className="text-sm text-slate-200">{e.message}</p>
                {e.data !== undefined && e.data !== null && (
                  <p className="mt-0.5 truncate font-mono text-[11px] text-slate-500">
                    {typeof e.data === "string" ? e.data : JSON.stringify(e.data)}
                  </p>
                )}
              </div>
              <span className="text-xs text-slate-500">{formatDate(e.timestamp)}</span>
            </div>
          )) : (
            <EmptyState title={connected ? "Connected — waiting for events…" : "Stream disconnected"}
              hint="Connect to receive live traffic, analysis progress, health, model and alert events in real time." />
          )}
        </div>
      </section>

      <section className={`${panelCls} mt-5`}>
        <h2 className="mb-3 flex items-center gap-2 font-bold text-white"><Bell className="h-5 w-5 text-violetx" /> Notifications</h2>
        {notifications.isLoading ? <Spinner />
          : notifications.data?.items.length ? (
            <ul className="space-y-2">
              {notifications.data.items.slice(0, 10).map((n) => (
                <li key={String(n.id)} className="flex items-start justify-between gap-3 rounded-xl border border-white/[0.07] bg-white/[0.02] px-4 py-3">
                  <span>
                    <span className="font-medium text-slate-100">{n.title}</span>
                    {n.body && <span className="block text-sm text-slate-500">{n.body}</span>}
                  </span>
                  <span className="flex shrink-0 items-center gap-2">
                    {!n.is_read && <Badge>Unread</Badge>}
                    <span className="text-xs text-slate-500">{formatDate(n.created_at)}</span>
                  </span>
                </li>
              ))}
            </ul>
          ) : <EmptyState title="No notifications" />}
      </section>
    </Shell>
  );
}
