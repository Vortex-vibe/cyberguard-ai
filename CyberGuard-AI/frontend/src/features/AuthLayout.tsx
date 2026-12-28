"use client";
import Link from "next/link";
import type { ReactNode } from "react";
import Logo from "@/components/Logo";
import { ThemeToggle } from "@/components/Theme";

export default function AuthLayout({ title, subtitle, children, footer }: {
  title: string; subtitle: string; children: ReactNode; footer: ReactNode;
}) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--cg-canvas)] px-4 py-10">
      <div className="w-full max-w-md rounded-xl border border-[var(--cg-border)] bg-[var(--cg-card)] p-7 sm:p-9">
        <div className="mb-7 flex items-start justify-between"><Link href="/"><Logo size={40} /></Link><ThemeToggle /></div>
        <h1 className="text-2xl font-bold tracking-tight text-[var(--cg-text)]">{title}</h1>
        <p className="mb-6 mt-1 text-sm text-[var(--cg-muted)]">{subtitle}</p>
        {children}
        <div className="mt-6 border-t border-[var(--cg-border)] pt-4 text-center text-sm text-[var(--cg-muted)]">{footer}</div>
      </div>
    </div>
  );
}
