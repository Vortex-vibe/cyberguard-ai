import Link from "next/link";
import {
  ArrowRight, Bot, FileBarChart, FolderSearch, Gauge, Radar, ScrollText,
  ShieldCheck, UploadCloud,
} from "lucide-react";
import Logo from "@/components/Logo";
import KnowledgePreview from "@/features/KnowledgePreview";
import { ThemeToggle } from "@/components/Theme";

const ENGINES = [
  { icon: Bot, title: "Random Forest classification", text: "BENIGN vs BOT, with confidence." },
  { icon: Radar, title: "Isolation Forest anomaly detection", text: "Flags unusual flows." },
  { icon: ScrollText, title: "Deterministic rule engine", text: "Auditable attack-pattern checks." },
  { icon: Gauge, title: "Explainable risk scoring", text: "0–100 score, factors listed." },
];

const STEPS = [
  { icon: UploadCloud, title: "Ingest flows", text: "Any-size CSV, streamed live." },
  { icon: ShieldCheck, title: "Four engines assess", text: "Verdicts shown separately." },
  { icon: FolderSearch, title: "Investigate", text: "Track cases to resolution." },
  { icon: FileBarChart, title: "Report", text: "PDF & DOCX exports." },
];


const btnDark = "inline-flex items-center justify-center gap-2 rounded-lg bg-[#0A2E3F] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#0E3D52]";
const btnLight = "inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-[#0A1F33] transition hover:border-slate-400";

export default function LandingPage() {
  return (
    <div className="landing-root min-h-screen bg-[#F7F8FA] text-[#0A1F33]">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            name: "CyberGuard AI",
            applicationCategory: "SecurityApplication",
            operatingSystem: "Web",
            description:
              "Intelligent cybersecurity threat detection and network intelligence platform using Random Forest classification, Isolation Forest anomaly detection, a rule engine and explainable risk scoring.",
            author: { "@type": "Organization", name: "CyberGuard AI" },
          }),
        }}
      />
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
          <Logo size={36} tone="light" />
          <nav className="flex items-center gap-2 sm:gap-3" aria-label="Main">
            <a href="#platform" className="hidden px-3 py-2 text-sm font-medium text-slate-600 hover:text-[#0A1F33] md:block">Platform</a>
            <a href="#how" className="hidden px-3 py-2 text-sm font-medium text-slate-600 hover:text-[#0A1F33] md:block">How it works</a>
            <a href="#knowledge" className="hidden px-3 py-2 text-sm font-medium text-slate-600 hover:text-[#0A1F33] md:block">Knowledge centre</a>
            <Link href="/login" className="rounded-lg px-4 py-2.5 text-sm font-semibold text-[#0A1F33] hover:bg-slate-100">Sign in</Link>
            <Link href="/register" className="rounded-lg bg-[#0E7C86] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#0B6871]">Get started</Link>
            <ThemeToggle />
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="border-b border-slate-200 bg-white">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:py-24">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#0E7C86]">
              Cybersecurity Threat Detection · Network Intelligence
            </p>
            <h1 className="mt-4 text-4xl font-bold leading-[1.12] tracking-tight sm:text-5xl">
              Know which traffic to trust, and exactly why.
            </h1>
            <p className="mt-5 max-w-xl text-lg leading-relaxed text-slate-600">
              Four engines analyse your traffic — and show exactly why.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/register" className={btnDark}>Create an account <ArrowRight className="h-4 w-4" /></Link>
              <Link href="/login" className={btnLight}>Sign in to the console</Link>
            </div>
            <dl className="mt-10 grid max-w-lg grid-cols-3 divide-x divide-slate-200 border-y border-slate-200 py-5">
              {[["21", "flow features"], ["4", "detection engines"], ["0–100", "explainable risk"]].map(([v, l], i) => (
                <div key={l} className={i === 0 ? "pr-4" : "px-4"}>
                  <dt className="order-2 mt-1 block text-xs uppercase tracking-wider text-slate-500">{l}</dt>
                  <dd className="text-2xl font-bold">{v}</dd>
                </div>
              ))}
            </dl>
          </div>

          {/* Live traffic panel (real data only, shown after sign-in) */}
          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-[0_20px_50px_-20px_rgba(10,31,51,0.25)]">
            <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-5 py-3">
              <p className="text-sm font-semibold">Live Traffic — real-time analysis</p>
              <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-emerald-700 ring-1 ring-emerald-200">
                Real data only
              </span>
            </div>
            <div className="space-y-4 px-5 py-6 text-sm leading-relaxed text-slate-600">
              <p>Real requests to this server, analysed live. CSV uploads of any size, scored the same way.</p>
              <p className="text-xs text-slate-500">
                Real data only — no simulated output. Server traffic, not local packet capture.
              </p>
              <Link href="/login" className={btnDark}>Sign in to see live traffic <ArrowRight className="h-4 w-4" /></Link>
            </div>
          </div>
        </div>
      </section>

      {/* Engines */}
      <section id="platform" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-20">
        <div className="max-w-2xl">
          <h2 className="text-3xl font-bold tracking-tight">Four engines. One verdict you can audit.</h2>
          <p className="mt-3 leading-relaxed text-slate-600">
            Each engine shows its reasoning separately.
          </p>
        </div>
        <div className="mt-10 grid gap-px overflow-hidden rounded-xl border border-slate-200 bg-slate-200 sm:grid-cols-2 lg:grid-cols-4">
          {ENGINES.map((e) => (
            <article key={e.title} className="bg-white p-6">
              <e.icon className="h-6 w-6 text-[#0E7C86]" />
              <h3 className="mt-4 font-bold">{e.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{e.text}</p>
            </article>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" className="border-y border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-20">
          <h2 className="text-3xl font-bold tracking-tight">How it works</h2>
          <ol className="mt-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s, i) => (
              <li key={s.title}>
                <p className="text-sm font-bold text-[#0E7C86]">Step {i + 1}</p>
                <h3 className="mt-2 flex items-center gap-2 font-bold">
                  <s.icon className="h-5 w-5 text-slate-500" /> {s.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{s.text}</p>
              </li>
            ))}
          </ol>
          <div className="mt-12 flex flex-col gap-4 rounded-xl border border-slate-200 bg-[#F7F8FA] p-6 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="font-bold">AI Assistant</h3>
              <p className="mt-1 max-w-2xl text-sm leading-relaxed text-slate-600">
                Gemini-powered, with cited sources.
              </p>
            </div>
            <Link href="/login" className={`${btnDark} shrink-0`}>Try the assistant <ArrowRight className="h-4 w-4" /></Link>
          </div>
        </div>
      </section>

      {/* Knowledge */}
      <section id="knowledge" className="bg-[#0A1F33]">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:py-20">
          <div className="max-w-2xl">
            <h2 className="text-3xl font-bold tracking-tight text-white">Threat-intelligence knowledge centre</h2>
            <p className="mt-3 leading-relaxed text-slate-300">
              Searchable articles with NIST, CISA and MITRE references.
            </p>
          </div>
          <div className="mt-10"><KnowledgePreview /></div>
        </div>
      </section>

      {/* CTA */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center sm:p-12">
          <h2 className="text-3xl font-bold tracking-tight">See your network clearly.</h2>
          <p className="mx-auto mt-3 max-w-xl leading-relaxed text-slate-600">
            Upload a CSV. Get a verdict on every record.
          </p>
          <div className="mt-7 flex flex-wrap justify-center gap-3">
            <Link href="/register" className={btnDark}>Create an account</Link>
            <Link href="/login" className={btnLight}>Sign in</Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-4 px-4 py-8 text-sm text-slate-500 sm:flex-row sm:items-center sm:px-6">
          <Logo size={30} tone="light" />
          <p className="max-w-xl">
            CyberGuard AI · Real server traffic only. Training data is simulated and labelled.
          </p>
        </div>
      </footer>
    </div>
  );
}
