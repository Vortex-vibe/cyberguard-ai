"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity, Bell, ChevronLeft, ChevronRight, LayoutDashboard, LogOut, Menu,
  MoreHorizontal, ScanSearch, Search, Sparkles, X,
} from "lucide-react";
import Logo from "./Logo";
import { Badge, Spinner } from "./ui";
import { ThemeToggle } from "./Theme";
import { useSocControls, type RangeKey } from "./SocControls";
import { useAuth } from "@/hooks/useAuth";
import { api, getAccessToken } from "@/services/api";
import { cn } from "@/utils/format";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/live", label: "Live Traffic", icon: Activity },
  { href: "/traffic", label: "Analyse", icon: ScanSearch },
  { href: "/assistant", label: "AI Assistant", icon: Sparkles },
  { href: "/more", label: "More", icon: MoreHorizontal },
];
const MORE_ROUTES = ["/intelligence", "/investigations", "/events", "/anomaly",
  "/history", "/reports", "/models", "/health", "/admin", "/profile"];
const RANGES: RangeKey[] = ["15M", "1H", "24H", "7D"];
const PROTOCOLS = [
  { value: "all", label: "All protocols" }, { value: "https", label: "HTTP/S" },
  { value: "ssh", label: "SSH" }, { value: "dns", label: "DNS" }, { value: "tcpudp", label: "TCP/UDP" },
];

interface Note { id: number; title: string; body: string; is_read: boolean; created_at: string }

export default function Shell({ children }: { children: ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const soc = useSocControls();
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!loading && (!user || !getAccessToken())) router.replace("/login");
  }, [loading, user, router]);
  useEffect(() => { setOpen(false); }, [pathname]);
  useEffect(() => {
    setCollapsed(window.localStorage.getItem("cyberguard-sidebar") === "collapsed");
  }, []);

  const health = useQuery({
    queryKey: ["shell-health"],
    queryFn: async () => {
      const start = performance.now();
      const data = await api<{ status: string; uptime_seconds?: number }>("/health");
      return { ...data, latencyMs: Math.round(performance.now() - start) };
    },
    refetchInterval: 30000, enabled: Boolean(user),
  });
  const notes = useQuery({
    queryKey: ["notifications"],
    queryFn: () => api<{ items: Note[] }>("/notifications"),
    refetchInterval: 30000, enabled: Boolean(user),
  });
  const unread = (notes.data?.items ?? []).filter((n) => !n.is_read).length;

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--cg-canvas)]">
        <Spinner label="Loading…" />
      </div>
    );
  }

  const toggleCollapsed = () => {
    setCollapsed((c) => {
      window.localStorage.setItem("cyberguard-sidebar", c ? "expanded" : "collapsed");
      return !c;
    });
  };
  const healthy = health.data?.status === "ok";
  const statusText = health.isLoading
    ? "Checking…"
    : healthy
      ? `Protected · ${health.data?.latencyMs} ms`
      : "Degraded";

  const sidebar = (rail: boolean) => (
    <div className="flex h-full flex-col">
      <Link href="/dashboard" className={cn("pb-5 pt-6", rail ? "flex justify-center px-2" : "px-5")}>
        <Logo size={38} showText={!rail} />
      </Link>
      <nav className="flex-1 space-y-1 overflow-y-auto px-3" aria-label="Main navigation">
        {NAV.map((item) => {
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`) ||
            (item.href === "/more" && MORE_ROUTES.some((r) => pathname === r || pathname.startsWith(`${r}/`)));
          const Icon = item.icon;
          return (
            <Link key={item.href} href={item.href} title={rail ? item.label : undefined}
              aria-label={rail ? item.label : undefined} aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3.5 py-2.5 text-sm font-medium transition",
                rail && "justify-center px-2",
                active
                  ? "border border-[var(--cg-border)] bg-[var(--cg-hover)] text-[var(--cg-text)]"
                  : "text-[var(--cg-muted)] hover:bg-[var(--cg-hover)] hover:text-[var(--cg-text)]",
              )}>
              <Icon className={cn("h-[18px] w-[18px] shrink-0", active ? "text-[var(--cg-inbound)]" : "")} />
              {!rail && item.label}
            </Link>
          );
        })}
      </nav>
      <div className={cn("mx-3 mb-3 flex items-center gap-2 rounded-lg border border-[var(--cg-border)] bg-[var(--cg-hover)] px-3 py-2.5", rail && "justify-center px-2")}
        title={statusText}>
        <span className="relative flex h-2.5 w-2.5 shrink-0">
          {healthy && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />}
          <span className={cn("relative inline-flex h-2.5 w-2.5 rounded-full", healthy ? "bg-[#10B981]" : "bg-[#EF4444]")} />
        </span>
        {!rail && <span className="text-[11px] font-semibold leading-tight text-[var(--cg-text)]">{statusText}</span>}
      </div>
      <div className="border-t border-[var(--cg-border)] p-4">
        <div className={cn("mb-3 flex items-center gap-3", rail && "justify-center")}>
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[var(--cg-inbound)] text-sm font-bold text-white">
            {(user.full_name || user.email).slice(0, 1).toUpperCase()}
          </div>
          {!rail && (
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-[var(--cg-text)]">{user.full_name || user.email}</p>
              <p className="truncate text-xs text-[var(--cg-muted)]">{user.email}</p>
            </div>
          )}
        </div>
        {!rail && (
          <div className="flex items-center justify-between gap-2">
            <Badge>{user.role}</Badge>
            <button onClick={async () => { await logout(); router.replace("/login"); }}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-sm text-[var(--cg-muted)] transition hover:bg-red-500/10 hover:text-red-500">
              <LogOut className="h-4 w-4" /> Logout
            </button>
          </div>
        )}
      </div>
    </div>
  );

  const utilityBar = (
    <div className="flex flex-wrap items-center gap-2">
      <form className="relative min-w-[180px] flex-1 sm:max-w-xs"
        onSubmit={(e) => { e.preventDefault(); router.push("/live"); }}>
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--cg-muted)]" />
        <input value={soc.search} onChange={(e) => soc.setSearch(e.target.value)}
          placeholder="Search…" aria-label="Global search"
          className="w-full rounded-lg border border-[var(--cg-border)] bg-[var(--cg-card)] py-2 pl-9 pr-3 font-mono text-xs text-[var(--cg-text)] placeholder:text-[var(--cg-muted)] outline-none focus:border-[var(--cg-inbound)]" />
      </form>
      <div className="flex rounded-lg border border-[var(--cg-border)] bg-[var(--cg-card)] p-0.5" role="group" aria-label="Live time range">
        {RANGES.map((r) => (
          <button key={r} onClick={() => soc.setRange(r)}
            className={cn("rounded-md px-2.5 py-1.5 font-mono text-[11px] font-bold transition",
              soc.range === r ? "bg-[var(--cg-inbound)] text-white" : "text-[var(--cg-muted)] hover:text-[var(--cg-text)]")}>
            {r}
          </button>
        ))}
      </div>
      <select value={soc.protocol} onChange={(e) => soc.setProtocol(e.target.value)} aria-label="Protocol filter"
        className="rounded-lg border border-[var(--cg-border)] bg-[var(--cg-card)] px-2.5 py-2 text-xs font-semibold text-[var(--cg-text)] outline-none">
        {PROTOCOLS.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
      </select>
      <button onClick={() => soc.setLiveStream(!soc.liveStream)} aria-pressed={soc.liveStream}
        className={cn("inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-bold transition",
          soc.liveStream
            ? "border-emerald-500/50 bg-emerald-500/10 text-emerald-600"
            : "border-[var(--cg-border)] bg-[var(--cg-card)] text-[var(--cg-muted)]")}>
        <span className="relative flex h-2 w-2">
          {soc.liveStream && <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />}
          <span className={cn("relative inline-flex h-2 w-2 rounded-full", soc.liveStream ? "bg-[#10B981]" : "bg-[var(--cg-muted)]")} />
        </span>
        {soc.liveStream ? "Live" : "Paused"}
      </button>
      <div className="relative">
        <button onClick={() => setBellOpen((b) => !b)} aria-label={`Notifications, ${unread} unread`}
          className="relative inline-flex items-center justify-center rounded-lg border border-[var(--cg-border)] bg-[var(--cg-card)] p-2 text-[var(--cg-muted)] transition hover:bg-[var(--cg-hover)] hover:text-[var(--cg-text)]">
          <Bell className="h-[18px] w-[18px]" />
          {unread > 0 && (
            <span className="absolute -right-1.5 -top-1.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-[#EF4444] px-1 font-mono text-[10px] font-bold text-white">
              {unread}
            </span>
          )}
        </button>
        {bellOpen && (
          <div className="absolute right-0 z-50 mt-2 w-80 max-w-[85vw] rounded-xl border border-[var(--cg-border)] bg-[var(--cg-card)] p-3 shadow-2xl">
            <p className="mb-2 text-sm font-bold text-[var(--cg-text)]">Notifications</p>
            {(notes.data?.items ?? []).length ? (
              <ul className="max-h-80 space-y-2 overflow-y-auto">
                {(notes.data?.items ?? []).slice(0, 10).map((n) => (
                  <li key={n.id} className={cn("rounded-lg border border-[var(--cg-border)] p-3", !n.is_read && "bg-[var(--cg-hover)]")}>
                    <p className="text-sm font-semibold text-[var(--cg-text)]">{n.title}</p>
                    <p className="mt-0.5 text-xs text-[var(--cg-muted)]">{n.body}</p>
                    {!n.is_read && (
                      <button className="mt-2 text-xs font-semibold text-[var(--cg-inbound)]"
                        onClick={async () => {
                          await api(`/notifications/${n.id}/read`, { method: "POST" });
                          void queryClient.invalidateQueries({ queryKey: ["notifications"] });
                        }}>
                        Mark read
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            ) : <p className="text-sm text-[var(--cg-muted)]">No notifications.</p>}
          </div>
        )}
      </div>
      <ThemeToggle />
    </div>
  );

  return (
    <div className="min-h-screen bg-[var(--cg-canvas)] text-[var(--cg-text)]">
      <a href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-[60] focus:rounded-lg focus:border focus:border-[var(--cg-border)] focus:bg-[var(--cg-card)] focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-[var(--cg-text)]">
        Skip to main content
      </a>
      <header className="sticky top-0 z-40 border-b border-[var(--cg-border)] bg-[var(--cg-canvas)]/95 px-4 py-3 backdrop-blur lg:hidden">
        <div className="mb-3 flex items-center justify-between">
          <Logo size={32} />
          <button onClick={() => setOpen(true)} aria-label="Open navigation"
            className="rounded-lg border border-[var(--cg-border)] p-2 text-[var(--cg-muted)]">
            <Menu className="h-5 w-5" />
          </button>
        </div>
        {utilityBar}
      </header>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-black/70" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 border-r border-[var(--cg-border)] bg-[var(--cg-card)]">
            <button onClick={() => setOpen(false)} aria-label="Close navigation"
              className="absolute right-3 top-3 rounded-lg border border-[var(--cg-border)] p-1.5 text-[var(--cg-muted)]">
              <X className="h-5 w-5" />
            </button>
            {sidebar(false)}
          </aside>
        </div>
      )}
      <aside className={cn("fixed inset-y-0 left-0 z-30 hidden border-r border-[var(--cg-border)] bg-[var(--cg-card)] transition-all lg:block",
        collapsed ? "w-[76px]" : "w-72")}>
        {sidebar(collapsed)}
        <button onClick={toggleCollapsed} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="absolute -right-3 top-24 z-40 rounded-full border border-[var(--cg-border)] bg-[var(--cg-card)] p-1 text-[var(--cg-muted)] shadow hover:text-[var(--cg-text)]">
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </aside>
      <div className={cn("transition-all", collapsed ? "lg:pl-[76px]" : "lg:pl-72")}>
        <header className="sticky top-0 z-40 hidden border-b border-[var(--cg-border)] bg-[var(--cg-canvas)]/95 px-8 py-3 backdrop-blur lg:block">
          {utilityBar}
        </header>
        <main id="main-content" tabIndex={-1} className="relative mx-auto w-full max-w-[1500px] px-4 py-6 focus:outline-none sm:px-6 lg:px-8 lg:py-8">
          {children}
          <footer className="mt-12 border-t border-[var(--cg-border)] pt-4 text-xs text-[var(--cg-muted)]">
            CyberGuard AI · Live Traffic = real requests to this server, not local packet capture.
          </footer>
        </main>
      </div>
    </div>
  );
}
