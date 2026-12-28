"use client";
import { useState } from "react";
import { X } from "lucide-react";
import { Badge, EmptyState } from "./ui";
import { SEVERITY_COLORS } from "./Theme";
import type { LiveTrafficItem } from "@/types";
import { formatNumber } from "@/utils/format";

export function severityOf(r: LiveTrafficItem): string {
  return r.risk_level === "low" ? "normal" : r.risk_level;
}
export function actionOf(r: LiveTrafficItem): string {
  if (r.risk_level === "critical" || r.risk_level === "high") return "Flagged";
  if (r.risk_level === "medium") return "Monitored";
  return "Allowed";
}

export default function IncidentTable({ rows, protocolNote }: { rows: LiveTrafficItem[]; protocolNote?: string }) {
  const [selected, setSelected] = useState<LiveTrafficItem | null>(null);
  if (protocolNote) return <EmptyState title="No data for this protocol" hint={protocolNote} />;
  if (!rows.length)
    return <EmptyState title="No live incidents in this range"
      hint="Real requests to this CyberGuard server will appear here the moment they happen. Nothing is simulated." />;
  return (
    <>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[980px] text-left text-sm">
          <thead><tr className="border-b border-[var(--cg-border)] text-[11px] uppercase tracking-wider text-[var(--cg-muted)]">
            <th className="py-2 pr-3">Timestamp</th><th className="py-2 pr-3">Severity</th>
            <th className="py-2 pr-3">Source IP</th><th className="py-2 pr-3">Destination endpoint</th>
            <th className="py-2 pr-3">Protocol</th><th className="py-2 pr-3">Attack signature</th>
            <th className="py-2 pr-3">Action taken</th><th className="py-2">Details</th>
          </tr></thead>
          <tbody>
            {rows.map((r) => {
              const sev = severityOf(r);
              return (
                <tr key={r.id} className="border-b border-[var(--cg-border)]/60 hover:bg-[var(--cg-hover)]">
                  <td className="whitespace-nowrap py-2.5 pr-3 font-mono text-xs text-[var(--cg-muted)]">
                    {new Date(r.timestamp).toLocaleString()}
                  </td>
                  <td className="py-2.5 pr-3">
                    <span className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase"
                      style={{ color: SEVERITY_COLORS[sev], background: `${SEVERITY_COLORS[sev]}1f`, border: `1px solid ${SEVERITY_COLORS[sev]}66` }}>
                      <span className="h-1.5 w-1.5 rounded-full" style={{ background: SEVERITY_COLORS[sev] }} />
                      {sev === "normal" ? "Normal" : sev}
                    </span>
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 font-mono text-xs text-[var(--cg-text)]">{r.ip_truncated}</td>
                  <td className="max-w-[300px] py-2.5 pr-3">
                    <span className="font-mono text-xs font-semibold text-[var(--cg-inbound)]">{r.method}</span>{" "}
                    <span className="break-all font-mono text-xs text-[var(--cg-muted)]">{r.path}</span>
                    <span className="block font-mono text-[11px] text-[var(--cg-muted)]">→ {r.status_code} · {Math.round(r.duration_ms)} ms</span>
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-xs text-[var(--cg-muted)]">HTTP/S</td>
                  <td className="py-2.5 pr-3 text-xs text-[var(--cg-text)]">
                    {r.rules.length ? r.rules.map((x) => x.rule).join(", ") : "—"}
                  </td>
                  <td className="py-2.5 pr-3">
                    <Badge className={actionOf(r) === "Flagged"
                      ? "border-orange-500/50 bg-orange-500/10 text-orange-500"
                      : actionOf(r) === "Monitored"
                        ? "border-yellow-500/50 bg-yellow-500/10 text-yellow-600"
                        : "border-emerald-500/50 bg-emerald-500/10 text-emerald-600"}>
                      {actionOf(r)}
                    </Badge>
                  </td>
                  <td className="py-2.5">
                    <button onClick={() => setSelected(r)}
                      className="rounded-lg border border-[var(--cg-border)] px-3 py-1.5 text-xs font-semibold text-[var(--cg-text)] transition hover:bg-[var(--cg-hover)]">
                      Details
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {selected && (
        <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label="Incident details">
          <div className="absolute inset-0 bg-black/60" onClick={() => setSelected(null)} />
          <aside className="absolute inset-y-0 right-0 w-full max-w-md overflow-y-auto border-l border-[var(--cg-border)] bg-[var(--cg-card)] p-6 shadow-2xl">
            <div className="mb-4 flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-[var(--cg-text)]">Incident #{selected.id}</h2>
                <p className="font-mono text-xs text-[var(--cg-muted)]">{new Date(selected.timestamp).toLocaleString()}</p>
              </div>
              <button onClick={() => setSelected(null)} aria-label="Close details"
                className="rounded-lg border border-[var(--cg-border)] p-1.5 text-[var(--cg-muted)] hover:text-[var(--cg-text)]">
                <X className="h-5 w-5" />
              </button>
            </div>
            <dl className="space-y-2.5 text-sm">
              {[
                ["Request", `${selected.method} ${selected.path}`],
                ["Status", String(selected.status_code)],
                ["Source IP (truncated)", selected.ip_truncated],
                ["Client", selected.user_agent_family],
                ["Latency", `${Math.round(selected.duration_ms)} ms`],
                ["Request bytes", formatNumber(selected.request_bytes)],
                ["Response bytes", formatNumber(selected.response_bytes)],
                ["Client rate", `${selected.requests_last_60s} req / 60s`],
                ["Client error rate", `${Math.round(selected.error_rate_60s * 100)}%`],
                ["Risk score", `${Math.round(selected.risk_score)} / 100 (${selected.risk_level})`],
                ["Action taken", actionOf(selected)],
              ].map(([k, v]) => (
                <div key={k} className="flex justify-between gap-4 border-b border-[var(--cg-border)]/60 pb-2">
                  <dt className="text-[var(--cg-muted)]">{k}</dt>
                  <dd className="break-all text-right font-mono text-xs font-medium text-[var(--cg-text)]">{v}</dd>
                </div>
              ))}
            </dl>
            <h3 className="mb-2 mt-5 text-sm font-bold text-[var(--cg-text)]">Rule signatures</h3>
            {selected.rules.length ? (
              <ul className="space-y-2 text-sm">
                {selected.rules.map((rule) => (
                  <li key={rule.rule} className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-hover)] p-3">
                    <p className="font-mono text-xs font-bold" style={{ color: SEVERITY_COLORS[rule.severity] ?? "var(--cg-text)" }}>{rule.rule}</p>
                    <p className="mt-1 text-xs text-[var(--cg-muted)]">{rule.description}</p>
                  </li>
                ))}
              </ul>
            ) : <p className="text-sm text-[var(--cg-muted)]">No rules triggered — clean request.</p>}
            <h3 className="mb-2 mt-5 text-sm font-bold text-[var(--cg-text)]">Raw event (real recorded fields)</h3>
            <pre className="overflow-x-auto rounded-lg border border-[var(--cg-border)] bg-[var(--cg-canvas)] p-3 font-mono text-[11px] leading-relaxed text-[var(--cg-muted)]">
              {JSON.stringify(selected, null, 2)}
            </pre>
            <p className="mt-3 text-xs text-[var(--cg-muted)]">
              Payload bodies are not stored, for privacy. IPs are stored only hashed/truncated.
            </p>
          </aside>
        </div>
      )}
    </>
  );
}
