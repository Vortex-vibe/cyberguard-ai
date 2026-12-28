"use client";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen } from "lucide-react";
import { api, hasToken } from "@/services/api";
import type { KnowledgeArticle, Paginated } from "@/types";
import { Badge, EmptyState, Spinner, panelCls } from "@/components/ui";

const FALLBACK: KnowledgeArticle[] = [
  { slug: "botnet-traffic", title: "Recognising Botnet Command-and-Control Traffic", category: "Threats", summary: "Periodic beaconing, small payloads and unusual inter-arrival times are classic C2 fingerprints in flow data." },
  { slug: "anomaly-vs-malicious", title: "Anomaly ≠ Malicious", category: "Concepts", summary: "Isolation Forest flags statistical outliers; analyst context decides whether unusual means hostile." },
  { slug: "nist-csf", title: "Mapping Detections to NIST CSF", category: "Frameworks", summary: "How CyberGuard events align with the Detect and Respond functions of the NIST Cybersecurity Framework." },
];

export default function KnowledgePreview() {
  const { data, isLoading } = useQuery({
    queryKey: ["knowledge-preview"],
    queryFn: () => api<Paginated<KnowledgeArticle>>("/knowledge/articles"),
    enabled: typeof window !== "undefined" && hasToken(),
    retry: false,
  });
  const articles = (data?.items?.length ? data.items : FALLBACK).slice(0, 3);
  if (isLoading) return <Spinner label="Loading knowledge centre…" />;
  if (!articles.length) return <EmptyState title="Knowledge centre is empty" />;
  return (
    <div className="grid gap-5 md:grid-cols-3">
      {articles.map((a) => (
        <article key={a.slug} className={`${panelCls} flex flex-col transition hover:border-white/25`}>
          <div className="mb-3 flex items-center justify-between">
            <BookOpen className="h-5 w-5 text-cyanx" />
            <Badge>{a.category}</Badge>
          </div>
          <h3 className="font-bold text-white">{a.title}</h3>
          <p className="mt-2 flex-1 text-sm leading-relaxed text-slate-400">{a.summary}</p>
          <Link href="/intelligence" className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-cyanx hover:text-white">
            Read in Threat Intelligence <ArrowRight className="h-4 w-4" />
          </Link>
        </article>
      ))}
    </div>
  );
}
