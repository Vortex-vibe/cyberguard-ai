"use client";
import { motion } from "framer-motion";
import { AlertTriangle, Inbox, Loader2, X } from "lucide-react";
import Link from "next/link";
import { useEffect, type ReactNode } from "react";
import { cn } from "@/utils/format";

export { btnGhost, btnPrimary, inputCls, labelCls, panelCls } from "@/utils/classes";
import { btnGhost, btnPrimary, panelCls } from "@/utils/classes";

export function Badge({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold", className ?? "border-cyan-400/30 bg-cyan-500/10 text-cyan-300")}>
      {children}
    </span>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-14 text-[var(--cg-muted)]" role="status">
      <Loader2 className="h-6 w-6 animate-spin text-cyanx" />
      <span className="text-sm">{label}</span>
    </div>
  );
}

export function EmptyState({ title, hint, action }: {
  title: string; hint?: string; action?: { label: string; href: string };
}) {
  return (
    <div className="flex flex-col items-center gap-2 py-12 text-center">
      <Inbox className="h-9 w-9 text-[var(--cg-muted)]" aria-hidden="true" />
      <p className="font-medium text-[var(--cg-text)]">{title}</p>
      {hint && <p className="max-w-md text-sm text-[var(--cg-muted)]">{hint}</p>}
      {action && <Link href={action.href} className={`${btnPrimary} mt-3`}>{action.label}</Link>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center gap-3 py-12 text-center" role="alert">
      <AlertTriangle className="h-9 w-9 text-amber-400" />
      <p className="max-w-lg text-sm text-[var(--cg-text)]">{message}</p>
      {onRetry && <button onClick={onRetry} className={btnGhost}>Try again</button>}
    </div>
  );
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[var(--cg-text)] sm:text-3xl">{title}</h1>
        {subtitle && <p className="mt-1 max-w-2xl text-sm text-[var(--cg-muted)]">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </motion.div>
  );
}

export function StatCard({ label, value, hint, icon, accent = "#22D3EE" }: {
  label: string; value: ReactNode; hint?: string; icon?: ReactNode; accent?: string;
}) {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} className={cn(panelCls, "relative overflow-hidden")}>
      <div className="absolute inset-x-0 top-0 h-0.5" style={{ background: `linear-gradient(90deg, transparent, ${accent}, transparent)` }} />
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--cg-muted)]">{label}</p>
          <p className="mt-2 text-3xl font-extrabold text-[var(--cg-text)]">{value}</p>
          {hint && <p className="mt-1 text-xs text-[var(--cg-muted)]">{hint}</p>}
        </div>
        {icon && <div className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-hover)] p-2.5" style={{ color: accent }}>{icon}</div>}
      </div>
    </motion.div>
  );
}

export function ChartCard({ title, subtitle, children, className }: {
  title: string; subtitle?: string; children: ReactNode; className?: string;
}) {
  return (
    <section className={cn(panelCls, className)}>
      <h2 className="text-sm font-bold text-[var(--cg-text)]">{title}</h2>
      {subtitle && <p className="mb-3 mt-0.5 text-xs text-[var(--cg-muted)]">{subtitle}</p>}
      {children}
    </section>
  );
}

export function Pagination({ page, pageSize, total, onPage }: {
  page: number; pageSize: number; total: number; onPage: (p: number) => void;
}) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  if (total === 0) return null;
  return (
    <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-sm text-[var(--cg-muted)]">
      <span>Page {page} of {pages} · {total} result{total === 1 ? "" : "s"}</span>
      <div className="flex gap-2">
        <button className={btnGhost} disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
        <button className={btnGhost} disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
      </div>
    </div>
  );
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", onKey);
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prevOverflow;
    };
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/70 p-0 backdrop-blur-sm sm:items-center sm:p-6" role="dialog" aria-modal="true" aria-label={title}
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <motion.div initial={{ opacity: 0, scale: 0.97, y: 12 }} animate={{ opacity: 1, scale: 1, y: 0 }}
        className="glass max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-t-3xl p-6 shadow-panel sm:rounded-3xl">
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 className="text-lg font-bold text-[var(--cg-text)]">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="rounded-lg border border-[var(--cg-border)] p-1.5 text-[var(--cg-muted)] hover:text-[var(--cg-text)]">
            <X className="h-5 w-5" />
          </button>
        </div>
        {children}
      </motion.div>
    </div>
  );
}

