export type RiskLevel = "low" | "medium" | "high" | "critical" | "unknown";

export function normalizeRisk(level: string | null | undefined, score?: number): RiskLevel {
  const l = (level ?? "").toLowerCase();
  if (l.includes("crit")) return "critical";
  if (l.includes("high")) return "high";
  if (l.includes("med")) return "medium";
  if (l.includes("low")) return "low";
  if (score !== undefined && !Number.isNaN(score)) {
    if (score >= 80) return "critical";
    if (score >= 60) return "high";
    if (score >= 35) return "medium";
    return "low";
  }
  return "unknown";
}

export const RISK_COLORS: Record<RiskLevel, string> = {
  low: "#34D399",
  medium: "#FBBF24",
  high: "#FB923C",
  critical: "#F87171",
  unknown: "#94A3B8",
};

export function riskBadgeClass(level: string | null | undefined, score?: number): string {
  switch (normalizeRisk(level, score)) {
    case "critical": return "bg-red-500/15 text-red-300 border-red-400/30";
    case "high": return "bg-orange-500/15 text-orange-300 border-orange-400/30";
    case "medium": return "bg-amber-500/15 text-amber-300 border-amber-400/30";
    case "low": return "bg-emerald-500/15 text-emerald-300 border-emerald-400/30";
    default: return "bg-slate-500/15 text-slate-300 border-slate-400/30";
  }
}

export function severityBadgeClass(severity: string | null | undefined): string {
  return riskBadgeClass(severity);
}

export function labelBadgeClass(label: string | null | undefined): string {
  const l = (label ?? "").toUpperCase();
  if (l === "BOT" || l.includes("MALIC")) return "bg-red-500/15 text-red-300 border-red-400/30";
  if (l === "BENIGN") return "bg-emerald-500/15 text-emerald-300 border-emerald-400/30";
  return "bg-cyan-500/15 text-cyan-300 border-cyan-400/30";
}

export function statusBadgeClass(status: string | null | undefined): string {
  const s = (status ?? "").toLowerCase();
  if (["resolved", "closed", "completed", "healthy", "ok", "active"].includes(s))
    return "bg-emerald-500/15 text-emerald-300 border-emerald-400/30";
  if (["open", "new", "pending", "investigating", "in_progress", "in progress"].includes(s))
    return "bg-cyan-500/15 text-cyan-300 border-cyan-400/30";
  if (["failed", "error", "critical", "rejected"].includes(s))
    return "bg-red-500/15 text-red-300 border-red-400/30";
  return "bg-violet-500/15 text-violet-300 border-violet-400/30";
}
