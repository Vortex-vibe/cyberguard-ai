"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { Moon, Sun } from "lucide-react";

export type Theme = "dark" | "light";
const KEY = "cyberguard-theme";
const ThemeCtx = createContext<{ theme: Theme; toggle: () => void }>({ theme: "dark", toggle: () => {} });
export const useTheme = () => useContext(ThemeCtx);

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>("dark");
  useEffect(() => {
    const saved = window.localStorage.getItem(KEY);
    const initial: Theme = saved === "light" ? "light" : "dark";
    setTheme(initial);
    document.documentElement.dataset.theme = initial;
  }, []);
  const toggle = useCallback(() => {
    setTheme((prev) => {
      const next: Theme = prev === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      window.localStorage.setItem(KEY, next);
      return next;
    });
  }, []);
  return <ThemeCtx.Provider value={{ theme, toggle }}>{children}</ThemeCtx.Provider>;
}

export function ThemeToggle({ className = "" }: { className?: string }) {
  const { theme, toggle } = useTheme();
  return (
    <button onClick={toggle} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
      title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
      className={`inline-flex items-center justify-center rounded-lg border border-[var(--cg-border)] bg-[var(--cg-card)] p-2 text-[var(--cg-muted)] transition hover:bg-[var(--cg-hover)] hover:text-[var(--cg-text)] ${className}`}>
      {theme === "dark" ? <Sun className="h-[18px] w-[18px]" /> : <Moon className="h-[18px] w-[18px]" />}
    </button>
  );
}

/** Chart colours that follow the active theme (spec tokens). */
export function useChartColors() {
  const { theme } = useTheme();
  return theme === "dark"
    ? { inbound: "#06B6D4", clean: "#10B981", grid: "rgba(156,163,175,0.14)", tick: "#9CA3AF",
        tooltipBg: "#111827", tooltipBorder: "#1F2937", tooltipText: "#F9FAFB", legend: "#D1D5DB" }
    : { inbound: "#0284C7", clean: "#0D9488", grid: "rgba(100,116,139,0.18)", tick: "#64748B",
        tooltipBg: "#FFFFFF", tooltipBorder: "#E2E8F0", tooltipText: "#0F172A", legend: "#334155" };
}
export const SEVERITY_COLORS: Record<string, string> = {
  critical: "#EF4444", high: "#F97316", medium: "#EAB308", low: "#10B981", normal: "#10B981",
};
