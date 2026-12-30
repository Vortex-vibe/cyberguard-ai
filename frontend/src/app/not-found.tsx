import type { Metadata } from "next";
import Link from "next/link";
import Logo from "@/components/Logo";
import { btnGhost, btnPrimary } from "@/utils/classes";

export const metadata: Metadata = {
  title: "Page not found",
  robots: { index: false, follow: false },
};

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center bg-[var(--cg-canvas)] px-6 py-16 text-center">
      <Link href="/" aria-label="CyberGuard AI home">
        <Logo size={44} />
      </Link>
      <p className="mt-10 font-mono text-sm font-semibold tracking-widest text-[var(--cg-muted)]">
        404
      </p>
      <h1 className="mt-2 text-2xl font-extrabold tracking-tight text-[var(--cg-text)] sm:text-3xl">
        This page does not exist
      </h1>
      <p className="mt-3 max-w-md text-sm leading-relaxed text-[var(--cg-muted)]">
        The link may be old, or the address may have a typo. Nothing is broken
        on your side — head back and carry on from there.
      </p>
      <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
        <Link href="/" className={btnPrimary}>
          Go to home
        </Link>
        <Link href="/dashboard" className={btnGhost}>
          Open dashboard
        </Link>
      </div>
    </main>
  );
}
