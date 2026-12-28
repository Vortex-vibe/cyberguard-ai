"use client";
import Link from "next/link";
import {
  Bot, FileBarChart, FolderSearch, HeartPulse, History, Radar,
  ScrollText, ShieldAlert, ShieldCheck, UserRound,
} from "lucide-react";
import Shell from "@/components/Shell";
import { PageHeader, panelCls } from "@/components/ui";
import { useAuth } from "@/hooks/useAuth";

const ITEMS = [
  { href: "/intelligence", label: "Threat Intelligence", icon: ScrollText },
  { href: "/investigations", label: "Investigations", icon: FolderSearch },
  { href: "/events", label: "Incident Logs", icon: ShieldAlert },
  { href: "/anomaly", label: "Anomaly Detection", icon: Radar },
  { href: "/history", label: "History", icon: History },
  { href: "/reports", label: "Reports", icon: FileBarChart },
  { href: "/models", label: "Model Lab", icon: Bot },
  { href: "/health", label: "System Health", icon: HeartPulse },
  { href: "/profile", label: "Profile", icon: UserRound },
  { href: "/admin", label: "Administration", icon: ShieldCheck, adminOnly: true },
];

export default function MorePage() {
  const { user } = useAuth();
  const items = ITEMS.filter((i) => !i.adminOnly || user?.role === "Administrator");
  return (
    <Shell>
      <PageHeader title="More" />
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 xl:grid-cols-5">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <Link key={item.href} href={item.href}
              className={`${panelCls} flex flex-col items-start gap-3 transition hover:border-[var(--cg-inbound)]`}>
              <span className="rounded-xl border border-[var(--cg-border)] bg-[var(--cg-hover)] p-2.5 text-[var(--cg-inbound)]">
                <Icon className="h-5 w-5" />
              </span>
              <span className="text-sm font-semibold text-[var(--cg-text)]">{item.label}</span>
            </Link>
          );
        })}
      </div>
    </Shell>
  );
}
