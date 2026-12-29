"use client";
import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bot, ExternalLink, Send, Sparkles, UserRound } from "lucide-react";
import Shell from "@/components/Shell";
import { Badge, PageHeader, btnGhost, btnPrimary, inputCls, panelCls } from "@/components/ui";
import { api } from "@/services/api";
import type { ChatResponse } from "@/types";
import { cn } from "@/utils/format";

interface Message {
  role: "user" | "assistant";
  text: string;
  retry?: string;
  sources?: ChatResponse["sources"];
  engine?: string;
  disclaimer?: string;
}

// Minimal, safe formatting for assistant answers: paragraphs, headings,
// bullet/numbered lists, **bold** and `code`. Rendered as React elements
// only — never raw HTML — so model output cannot inject markup.
function renderInline(text: string, keyPrefix: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).filter(Boolean);
  return parts.map((part, i) => {
    const key = `${keyPrefix}-${i}`;
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={key} className="font-semibold">{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code key={key} className="rounded bg-[var(--cg-hover)] px-1 py-0.5 font-mono text-[13px]">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <span key={key}>{part}</span>;
  });
}

function AssistantText({ text }: { text: string }) {
  const lines = text.split("\n");
  const blocks: React.ReactNode[] = [];
  let list: { ordered: boolean; items: string[] } | null = null;

  const flushList = () => {
    if (!list) return;
    const items = list.items.map((item, i) => (
      <li key={i} className="leading-relaxed">{renderInline(item, `li-${blocks.length}-${i}`)}</li>
    ));
    blocks.push(
      list.ordered ? (
        <ol key={`b-${blocks.length}`} className="list-decimal space-y-1 pl-5">{items}</ol>
      ) : (
        <ul key={`b-${blocks.length}`} className="list-disc space-y-1 pl-5">{items}</ul>
      ),
    );
    list = null;
  };

  lines.forEach((raw, idx) => {
    const line = raw.trim();
    const bullet = line.match(/^[-*•]\s+(.*)$/);
    const numbered = line.match(/^\d+[.)]\s+(.*)$/);
    const heading = line.match(/^#{1,4}\s+(.*)$/);
    if (bullet || numbered) {
      const ordered = Boolean(numbered);
      if (!list || list.ordered !== ordered) { flushList(); list = { ordered, items: [] }; }
      list.items.push((bullet ?? numbered)![1]);
      return;
    }
    flushList();
    if (!line) return;
    if (heading) {
      blocks.push(
        <p key={`b-${idx}`} className="pt-1 font-semibold">{renderInline(heading[1], `h-${idx}`)}</p>,
      );
    } else {
      blocks.push(
        <p key={`b-${idx}`} className="leading-relaxed">{renderInline(line, `p-${idx}`)}</p>,
      );
    }
  });
  flushList();

  return <div className="space-y-2 text-sm text-[var(--cg-text)]">{blocks}</div>;
}

const SUGGESTED = [
  "What can this website do? Give me a tour.",
  "What does a BOT classification actually mean?",
  "Why can an anomalous flow still be benign?",
  "How should I respond to suspected C2 beaconing?",
  "Explain the risk score factors in plain language.",
  "What does NIST CSF say about detection?",
  "How do I check if a login attempt looks suspicious?",
];

export default function AssistantPage() {
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", text: "Hi — ask me anything." },
  ]);
  const [input, setInput] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);

  const chat = useMutation({
    mutationFn: ({ message, history }: { message: string; history: { role: string; content: string }[] }) =>
      api<ChatResponse>("/assistant/chat", { body: { message, history } }),
    onSuccess: (res) => setMessages((m) => [...m, {
      role: "assistant", text: res.answer, sources: res.sources,
      engine: res.engine, disclaimer: res.disclaimer,
    }]),
    onError: (_e, vars) => setMessages((m) => [...m, {
      role: "assistant",
      text: "Sorry — I couldn't get an answer just now. The service may be waking up or busy. Please try again in a moment.",
      retry: vars.message,
    }]),
  });

  const send = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || chat.isPending) return;
    const history = messages.slice(-10).map((m) => ({ role: m.role, content: m.text }));
    setMessages((m) => [...m, { role: "user", text: trimmed }]);
    setInput("");
    chat.mutate({ message: trimmed, history });
  };

  return (
    <Shell>
      <PageHeader title="AI Assistant" subtitle="Ask anything. Powered by Gemini." />
      <div className="grid gap-5 xl:grid-cols-4">
        <aside className={`${panelCls} h-fit xl:col-span-1`}>
          <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-[var(--cg-text)]"><Sparkles className="h-4 w-4 text-violetx" /> Suggested prompts</h2>
          <div className="space-y-2">
            {SUGGESTED.map((s) => (
              <button key={s} onClick={() => send(s)} disabled={chat.isPending}
                className="w-full rounded-xl border border-[var(--cg-border)] bg-[var(--cg-canvas)] px-3.5 py-2.5 text-left text-sm text-[var(--cg-text)] transition hover:bg-[var(--cg-hover)] disabled:opacity-50">
                {s}
              </button>
            ))}
          </div>
          <p className="mt-4 text-xs leading-relaxed text-[var(--cg-muted)]">
            Answers use your CyberGuard data and security knowledge where relevant.
            Each reply shows which engine answered.
          </p>
        </aside>

        <section className={`${panelCls} flex min-h-[560px] flex-col xl:col-span-3`}>
          <div className="flex-1 space-y-4 overflow-y-auto pr-1" aria-live="polite">
            {messages.map((m, i) => (
              <div key={i} className={cn("flex gap-3", m.role === "user" && "flex-row-reverse")}>
                <div style={m.role === "user" ? { color: "#fff" } : undefined} className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-full",
                  m.role === "user" ? "bg-[#0E7C86]" : "border border-[var(--cg-border)] bg-[var(--cg-hover)] text-[var(--cg-inbound)]")}>
                  {m.role === "user" ? <UserRound className="h-5 w-5" /> : <Bot className="h-5 w-5" />}
                </div>
                <div className={cn("max-w-[85%] rounded-2xl px-4 py-3",
                  m.role === "user" ? "bg-[var(--cg-inbound)]" : "border border-[var(--cg-border)] bg-[var(--cg-canvas)]")}>
                  {m.role === "user" ? (
                    <p style={{ color: "#fff" }} className="whitespace-pre-wrap text-sm leading-relaxed">{m.text}</p>
                  ) : (
                    <AssistantText text={m.text} />
                  )}
                  {m.engine && (
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <Badge className={m.engine === "gemini" ? undefined : "border-violet-400/30 bg-violet-500/10 text-violet-300"}>
                        engine: {m.engine}
                      </Badge>
                    </div>
                  )}
                  {m.sources && m.sources.length > 0 && (
                    <div className="mt-3 border-t border-[var(--cg-border)] pt-2.5">
                      <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[var(--cg-muted)]">Sources</p>
                      <ul className="space-y-1">
                        {m.sources.map((s, j) => (
                          <li key={j} className="text-xs text-[var(--cg-muted)]">
                            {s.url ? (
                              <a href={s.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[var(--cg-inbound)] hover:underline">
                                {s.title} <ExternalLink className="h-3 w-3" />
                              </a>
                            ) : <span className="text-[var(--cg-text)]">{s.title}</span>}
                            {s.source && <span> — {s.source}</span>}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {m.retry && (
                    <button onClick={() => send(m.retry!)} disabled={chat.isPending}
                      className="mt-3 rounded-lg border border-[var(--cg-border)] px-3 py-1.5 text-xs font-medium text-[var(--cg-text)] transition hover:bg-[var(--cg-hover)] disabled:opacity-50">
                      Try again
                    </button>
                  )}
                  {m.disclaimer && <p className="mt-3 text-[11px] italic text-[var(--cg-muted)]">{m.disclaimer}</p>}
                </div>
              </div>
            ))}
            {chat.isPending && (
              <div className="flex items-center gap-3" role="status" aria-label="Assistant is thinking">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-[var(--cg-border)] bg-[var(--cg-hover)] text-[var(--cg-inbound)]">
                  <Bot className="h-5 w-5" />
                </div>
                <div className="flex items-center gap-1.5 rounded-2xl border border-[var(--cg-border)] bg-[var(--cg-canvas)] px-4 py-3.5">
                  <span className="h-2 w-2 animate-bounce rounded-full bg-[var(--cg-muted)] [animation-delay:0ms]" />
                  <span className="h-2 w-2 animate-bounce rounded-full bg-[var(--cg-muted)] [animation-delay:150ms]" />
                  <span className="h-2 w-2 animate-bounce rounded-full bg-[var(--cg-muted)] [animation-delay:300ms]" />
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>
          <div className="mt-4 flex items-end gap-2 border-t border-[var(--cg-border)] pt-4">
            <textarea aria-label="Ask the assistant" rows={2} className={`${inputCls} resize-none`}
              placeholder="Ask me anything — about CyberGuard, cybersecurity, or any general question…"
              value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }} />
            <button className={btnPrimary} disabled={!input.trim() || chat.isPending} onClick={() => send(input)}>
              <Send className="h-4 w-4" /> Send
            </button>
            <button className={btnGhost} onClick={() => setMessages(messages.slice(0, 1))}>Clear</button>
          </div>
          <p className="mt-3 text-[11px] text-[var(--cg-muted)]">
            Disclaimer: assistant answers support analyst judgement — they are not a substitute for incident-response procedures or professional advice.
          </p>
        </section>
      </div>
    </Shell>
  );
}
