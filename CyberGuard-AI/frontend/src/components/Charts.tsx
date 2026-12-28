"use client";
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart,
  Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { EmptyState } from "./ui";

import { useChartColors as useLegacyColors } from "./Theme";
function useTick() { const c = useLegacyColors(); return { fill: c.tick, fontSize: 11 }; }
function useTooltip() { const c = useLegacyColors(); return { background: c.tooltipBg, border: `1px solid ${c.tooltipBorder}`, borderRadius: 12, color: c.tooltipText, fontSize: 12 }; }

export function TrendArea({ data, dataKey = "count", color = "#22D3EE" }: {
  data: { date: string; [k: string]: string | number }[]; dataKey?: string; color?: string;
}) {
  const tick = useTick(); const tooltipStyle = useTooltip(); const chartC = useLegacyColors();
  if (!data.length) return <EmptyState title="No trend data yet" hint="Upload traffic or wait for activity to accumulate." />;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
        <defs>
          <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity={0.45} />
            <stop offset="100%" stopColor={color} stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke={chartC.grid} />
        <XAxis dataKey="date" tick={tick} tickLine={false} />
        <YAxis tick={tick} tickLine={false} allowDecimals={false} />
        <Tooltip contentStyle={tooltipStyle} />
        <Area type="monotone" dataKey={dataKey} stroke={color} strokeWidth={2.5} fill="url(#trendFill)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function DualLine({ data }: { data: { date: string; anomalies: number; total: number }[] }) {
  const tick = useTick(); const tooltipStyle = useTooltip(); const chartC = useLegacyColors();
  if (!data.length) return <EmptyState title="No anomaly trend yet" />;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
        <CartesianGrid stroke={chartC.grid} />
        <XAxis dataKey="date" tick={tick} tickLine={false} />
        <YAxis tick={tick} tickLine={false} allowDecimals={false} />
        <Tooltip contentStyle={tooltipStyle} />
        <Legend wrapperStyle={{ fontSize: 12, color: chartC.legend }} />
        <Line type="monotone" dataKey="total" name="Total records" stroke="#22D3EE" strokeWidth={2.5} dot={false} />
        <Line type="monotone" dataKey="anomalies" name="Anomalies" stroke="#8B5CF6" strokeWidth={2.5} dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function Donut({ data }: { data: { label: string; count: number }[] }) {
  const tick = useTick(); const tooltipStyle = useTooltip(); const chartC = useLegacyColors();
  const colors: Record<string, string> = { BENIGN: "#34D399", BOT: "#F87171" };
  const filtered = data.filter((d) => d.count > 0);
  if (!filtered.length) return <EmptyState title="No classifications yet" />;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie data={filtered} dataKey="count" nameKey="label" innerRadius={62} outerRadius={95} paddingAngle={3} stroke={chartC.tooltipBg} strokeWidth={2}>
          {filtered.map((d) => <Cell key={d.label} fill={colors[d.label.toUpperCase()] ?? "#22D3EE"} />)}
        </Pie>
        <Tooltip contentStyle={tooltipStyle} />
        <Legend wrapperStyle={{ fontSize: 12, color: chartC.legend }} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function RiskBars({ distribution }: { distribution: Record<string, number> }) {
  const tick = useTick(); const tooltipStyle = useTooltip(); const chartC = useLegacyColors();
  const order = ["low", "medium", "high", "critical"];
  const colors: Record<string, string> = { low: "#34D399", medium: "#FBBF24", high: "#FB923C", critical: "#F87171" };
  const data = order.map((k) => ({ level: k[0].toUpperCase() + k.slice(1), count: distribution[k] ?? distribution[k.toUpperCase()] ?? 0, fill: colors[k] }));
  if (data.every((d) => d.count === 0)) return <EmptyState title="No risk-scored records yet" />;
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
        <CartesianGrid stroke={chartC.grid} vertical={false} />
        <XAxis dataKey="level" tick={tick} tickLine={false} />
        <YAxis tick={tick} tickLine={false} allowDecimals={false} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(34,211,238,0.06)" }} />
        <Bar dataKey="count" radius={[8, 8, 0, 0]}>
          {data.map((d) => <Cell key={d.level} fill={d.fill} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function FeatureImportance({ data, limit = 10 }: {
  data: { feature: string; importance: number }[]; limit?: number;
}) {
  const tick = useTick(); const tooltipStyle = useTooltip(); const chartC = useLegacyColors();
  const rows = [...data].sort((a, b) => b.importance - a.importance).slice(0, limit)
    .map((d) => ({ feature: d.feature, importance: Number((d.importance * (d.importance <= 1 ? 100 : 1)).toFixed(2)) }));
  if (!rows.length) return <EmptyState title="No feature importance available" hint="Train or load a model first." />;
  return (
    <ResponsiveContainer width="100%" height={Math.max(220, rows.length * 30)}>
      <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 16, left: 8, bottom: 0 }}>
        <CartesianGrid stroke={chartC.grid} horizontal={false} />
        <XAxis type="number" tick={tick} tickLine={false} unit="%" />
        <YAxis type="category" dataKey="feature" tick={{ ...tick, fontSize: 10 }} tickLine={false} width={150} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(139,92,246,0.08)" }} formatter={(v) => [`${v}%`, "Importance"]} />
        <Bar dataKey="importance" fill="#8B5CF6" radius={[0, 8, 8, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

/* ---- SOC real-time charts (theme-aware, real live_traffic buckets) ---- */
import { useState as useSocState } from "react";
import { SEVERITY_COLORS, useChartColors } from "./Theme";
import type { LiveBucket } from "@/types";

export function Sparkline({ data, color }: { data: number[]; color?: string }) {
  const c = useChartColors();
  const stroke = color ?? c.inbound;
  if (!data.length) return <div className="h-10 text-xs text-[var(--cg-muted)]">No data in range</div>;
  const rows = data.map((v, i) => ({ i, v }));
  return (
    <ResponsiveContainer width="100%" height={40}>
      <AreaChart data={rows} margin={{ top: 2, right: 0, left: 0, bottom: 0 }}>
        <Area type="monotone" dataKey="v" stroke={stroke} strokeWidth={2} fill={stroke} fillOpacity={0.18} isAnimationActive={false} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function LiveTrafficChart({ buckets }: { buckets: LiveBucket[] }) {
  const c = useChartColors();
  const [hidden, setHidden] = useSocState<Record<string, boolean>>({});
  const series = [
    { key: "inbound", name: "Inbound requests", color: c.inbound },
    { key: "clean", name: "Clean traffic", color: c.clean },
    { key: "high_risk", name: "High-risk flagged", color: SEVERITY_COLORS.high },
  ];
  // Bucket times arrive in UTC; label them in the viewer's local timezone
  // so the timeline matches their clock (e.g. IST, not UTC).
  const spanMs = buckets.length > 1
    ? new Date(buckets[buckets.length - 1].time).getTime() - new Date(buckets[0].time).getTime() : 0;
  const rows = buckets.map((b) => ({
    ...b,
    label: new Date(b.time).toLocaleString(undefined, spanMs > 24 * 3600_000
      ? { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: false }
      : { hour: "2-digit", minute: "2-digit", hour12: false }),
  }));
  if (!buckets.length || buckets.every((b) => b.inbound === 0))
    return <EmptyState title="No live traffic in this range yet" hint="Real requests to this server will chart here as they happen. Nothing is simulated." />;
  const tooltipStyle = { background: c.tooltipBg, border: `1px solid ${c.tooltipBorder}`, borderRadius: 10, color: c.tooltipText, fontSize: 12 };
  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-2">
        {series.map((s) => (
          <button key={s.key} onClick={() => setHidden((h) => ({ ...h, [s.key]: !h[s.key] }))}
            aria-pressed={!hidden[s.key]}
            className={`inline-flex items-center gap-1.5 rounded-full border border-[var(--cg-border)] px-2.5 py-1 text-[11px] font-semibold ${hidden[s.key] ? "opacity-40" : ""} text-[var(--cg-text)]`}>
            <span className="h-2 w-2 rounded-full" style={{ background: s.color }} />{s.name}
          </button>
        ))}
      </div>
      <ResponsiveContainer width="100%" height={300}>
        <AreaChart data={rows} margin={{ top: 8, right: 12, left: -14, bottom: 0 }}>
          <defs>
            {series.map((s) => (
              <linearGradient key={s.key} id={`soc-${s.key}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={s.color} stopOpacity={0.4} />
                <stop offset="100%" stopColor={s.color} stopOpacity={0.02} />
              </linearGradient>
            ))}
          </defs>
          <CartesianGrid stroke={c.grid} />
          <XAxis dataKey="label" tick={{ fill: c.tick, fontSize: 11 }} tickLine={false} minTickGap={28} />
          <YAxis tick={{ fill: c.tick, fontSize: 11 }} tickLine={false} allowDecimals={false} />
          <Tooltip contentStyle={tooltipStyle} />
          {series.filter((s) => !hidden[s.key]).map((s) => (
            <Area key={s.key} type="monotone" dataKey={s.key} name={s.name} stroke={s.color}
              strokeWidth={2.5} fill={`url(#soc-${s.key})`} isAnimationActive={false} />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SignatureDonut({ data }: { data: { signature: string; count: number }[] }) {
  const c = useChartColors();
  const palette = [SEVERITY_COLORS.critical, SEVERITY_COLORS.high, SEVERITY_COLORS.medium, c.inbound, c.clean, "#8B5CF6", "#EC4899", "#64748B"];
  const rows = data.filter((d) => d.count > 0);
  if (!rows.length) return <EmptyState title="No rule signatures triggered" hint="Real signature hits from live analysis will appear here." />;
  const tooltipStyle = { background: c.tooltipBg, border: `1px solid ${c.tooltipBorder}`, borderRadius: 10, color: c.tooltipText, fontSize: 12 };
  return (
    <ResponsiveContainer width="100%" height={240}>
      <PieChart>
        <Pie data={rows} dataKey="count" nameKey="signature" innerRadius={58} outerRadius={88} paddingAngle={3} stroke={c.tooltipBg} strokeWidth={2}>
          {rows.map((d, i) => <Cell key={d.signature} fill={palette[i % palette.length]} />)}
        </Pie>
        <Tooltip contentStyle={tooltipStyle} />
        <Legend wrapperStyle={{ fontSize: 11, color: c.legend }} />
      </PieChart>
    </ResponsiveContainer>
  );
}
