"use client";
import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, BookOpen, ExternalLink, Search } from "lucide-react";
import Shell from "@/components/Shell";
import { Badge, EmptyState, ErrorState, PageHeader, Spinner, btnGhost, inputCls, panelCls } from "@/components/ui";
import { api, buildQuery } from "@/services/api";
import type { KnowledgeArticle, Paginated } from "@/types";
import { cn } from "@/utils/format";

export default function IntelligencePage() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [slug, setSlug] = useState<string | null>(null);

  const list = useQuery({
    queryKey: ["knowledge", search, category],
    queryFn: () => api<Paginated<KnowledgeArticle>>(`/knowledge/articles${buildQuery({ search, category })}`),
  });
  const all = useQuery({
    queryKey: ["knowledge-all"],
    queryFn: () => api<Paginated<KnowledgeArticle>>("/knowledge/articles"),
  });
  const article = useQuery({
    queryKey: ["knowledge-article", slug],
    enabled: Boolean(slug),
    queryFn: () => api<KnowledgeArticle>(`/knowledge/articles/${slug}`),
  });

  const categories = useMemo(
    () => Array.from(new Set((all.data?.items ?? []).map((a) => a.category))).sort(),
    [all.data],
  );

  return (
    <Shell>
      <PageHeader title="Threat Intelligence" subtitle="Knowledge centre with authoritative references — NIST, CISA and MITRE ATT&CK." />
      {slug ? (
        <section className={panelCls}>
          <button className={`${btnGhost} mb-5`} onClick={() => setSlug(null)}><ArrowLeft className="h-4 w-4" /> All articles</button>
          {article.isLoading ? <Spinner label="Loading article…" />
            : article.error ? <ErrorState message={article.error instanceof Error ? article.error.message : "Failed to load article"} onRetry={() => void article.refetch()} />
            : article.data && (
              <article className="mx-auto max-w-3xl">
                <Badge>{article.data.category}</Badge>
                <h2 className="mt-3 text-3xl font-extrabold text-white">{article.data.title}</h2>
                {article.data.summary && <p className="mt-3 text-lg leading-relaxed text-slate-400">{article.data.summary}</p>}
                <div className="mt-6 space-y-4 text-[15px] leading-relaxed text-slate-300">
                  {(article.data.body ?? "").split(/\n{2,}/).filter(Boolean).map((para, i) => (
                    para.startsWith("## ")
                      ? <h3 key={i} className="pt-2 text-xl font-bold text-white">{para.replace(/^##\s*/, "")}</h3>
                      : para.startsWith("# ")
                        ? <h3 key={i} className="pt-2 text-xl font-bold text-white">{para.replace(/^#\s*/, "")}</h3>
                        : <p key={i} className="whitespace-pre-wrap">{para}</p>
                  ))}
                </div>
                {article.data.references && article.data.references.length > 0 && (
                  <div className="mt-8 border-t border-white/[0.07] pt-5">
                    <h3 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-400">References</h3>
                    <ul className="space-y-2">
                      {article.data.references.map((r, i) => (
                        <li key={i}>
                          <a href={r.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 text-sm text-cyanx hover:text-white">
                            {r.name} <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </article>
            )}
        </section>
      ) : (
        <>
          <div className="mb-5 grid gap-3 sm:grid-cols-[1fr_auto]">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
              <input aria-label="Search articles" placeholder="Search botnets, beaconing, NIST, MITRE…" className={`${inputCls} pl-9`}
                value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => setCategory("")}
                className={cn("rounded-xl border px-3.5 py-2 text-sm font-medium transition",
                  category === "" ? "border-cyan-400/50 bg-cyan-400/10 text-white" : "border-white/[0.08] text-slate-400 hover:text-white")}>
                All
              </button>
              {categories.map((c) => (
                <button key={c} onClick={() => setCategory(c)}
                  className={cn("rounded-xl border px-3.5 py-2 text-sm font-medium transition",
                    category === c ? "border-cyan-400/50 bg-cyan-400/10 text-white" : "border-white/[0.08] text-slate-400 hover:text-white")}>
                  {c}
                </button>
              ))}
            </div>
          </div>
          {list.isLoading ? <Spinner label="Loading knowledge centre…" />
            : list.error ? <ErrorState message={list.error instanceof Error ? list.error.message : "Failed to load articles"} onRetry={() => void list.refetch()} />
            : list.data?.items.length ? (
              <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
                {list.data.items.map((a) => (
                  <article key={a.slug} className={`${panelCls} flex flex-col transition hover:-translate-y-0.5 hover:border-white/25`}>
                    <div className="mb-3 flex items-center justify-between">
                      <BookOpen className="h-5 w-5 text-cyanx" />
                      <Badge>{a.category}</Badge>
                    </div>
                    <h2 className="font-bold text-white">{a.title}</h2>
                    <p className="mt-2 flex-1 text-sm leading-relaxed text-slate-400">{a.summary}</p>
                    {a.references && a.references.length > 0 && (
                      <p className="mt-3 text-xs text-slate-500">Refs: {a.references.map((r) => r.name).join(" · ")}</p>
                    )}
                    <button className="mt-4 text-left text-sm font-semibold text-cyanx hover:text-white" onClick={() => setSlug(a.slug)}>
                      Read article →
                    </button>
                  </article>
                ))}
              </div>
            ) : <EmptyState title="No articles match" hint="Try a different search term or category." />}
        </>
      )}
    </Shell>
  );
}
