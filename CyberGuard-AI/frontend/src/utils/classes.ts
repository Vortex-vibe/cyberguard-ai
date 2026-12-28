// Shared Tailwind class strings (theme-token based, server-safe).
export const inputCls =
  "w-full rounded-lg border border-[var(--cg-border)] bg-[var(--cg-canvas)] px-3.5 py-2.5 text-sm text-[var(--cg-text)] placeholder:text-[var(--cg-muted)] outline-none transition focus:border-[var(--cg-inbound)] focus:ring-2 focus:ring-[var(--cg-inbound)]/25 disabled:opacity-50";
export const labelCls = "mb-1.5 block text-xs font-semibold uppercase tracking-wider text-[var(--cg-muted)]";
export const btnPrimary =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-[var(--cg-inbound)] px-4 py-2.5 text-sm font-semibold text-white transition hover:opacity-90 focus:outline-none focus:ring-2 focus:ring-[var(--cg-inbound)]/40 disabled:cursor-not-allowed disabled:opacity-50";
export const btnGhost =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-[var(--cg-border)] bg-transparent px-4 py-2.5 text-sm font-medium text-[var(--cg-text)] transition hover:bg-[var(--cg-hover)] disabled:cursor-not-allowed disabled:opacity-50";
export const panelCls = "glass rounded-xl p-5";
