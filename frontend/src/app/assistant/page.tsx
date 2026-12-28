"use client";
import { useEffect, useRef, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Bot, ExternalLink, Loader2, Send, Sparkles, UserRound } from "lucide-react";
import Shell from "@/components/Shell";
import { Badge, PageHeader, btnGhost, btnPrimary, inputCls, panelCls } from "@/components/ui";
import { api } from "@/services/api";
import type { ChatResponse } from "@/types";
import { cn } from "@/utils/format";

interface Message {
  role: "user" | "assistant";
  text: string;
  sources?: ChatResponse["sources"];
  engine?: string;
  disclaimer?: string;
}

const SUGGESTED = [
  "What can this website do? Give me a tour.",
  "What does a BOT classification actually mean?",
  "Why can an anomalous flow still be benign?",
  "How should I respond to suspected C2 beaconing?",
  "Explain the risk score factors in plain language.",
  "What does NIST CSF say about detection?",
  "Explain photosynthesis in simple words.",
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
    onError: (e) => setMessages((m) => [...m, {
      role: "assistant",
      text: `I couldn't reach the assistant service: ${e instanceof Error ? e.message : "unknown error"}`,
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
          <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-white"><Sparkles className="h-4 w-4 text-violetx" /> Suggested prompts</h2>
          <div className="space-y-2">
            {SUGGESTED.map((s) => (
              <button key={s} onClick={() => send(s)} disabled={chat.isPending}
                className="w-full rounded-xl border border-white/[0.07] bg-white/[0.02] px-3.5 py-2.5 text-left text-sm text-slate-300 transition hover:border-white/25 hover:text-white disabled:opacity-50">
                {s}
              </button>
            ))}
          </div>
          <p className="mt-4 text-xs leading-relaxed text-slate-500">
            Engine label: <Badge>gemini</Badge> means Gemini answered (any question, grounded
            in website context and knowledge sources when relevant);{" "}
            <Badge className="border-violet-400/30 bg-violet-500/10 text-violet-300">extractive-fallback</Badge>{" "}
            means Gemini is not configured yet and the answer came directly from retrieved
            knowledge-base passages.
          </p>
        </aside>

        <section className={`${panelCls} flex min-h-[560px] flex-col xl:col-span-3`}>
          <div className="flex-1 space-y-4 overflow-y-auto pr-1" aria-live="polite">
            {messages.map((m, i) => (
              <div key={i} className={cn("flex gap-3", m.role === "user" && "flex-row-reverse")}>
                <div className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-full",
                  m.role === "user" ? "bg-[#0E7C86] text-white" : "border border-white/10 bg-white/[0.05] text-cyanx")}>
                  {m.role === "user" ? <UserRound className="h-5 w-5" /> : <Bot className="h-5 w-5" />}
                </div>
                <div className={cn("max-w-[85%] rounded-2xl px-4 py-3",
                  m.role === "user" ? "bg-[#123B4A] text-white" : "border border-white/[0.07] bg-white/[0.02]")}>
                  <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-100">{m.text}</p>
                  {m.engine && (
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <Badge className={m.engine === "gemini" ? undefined : "border-violet-400/30 bg-violet-500/10 text-violet-300"}>
                        engine: {m.engine}
                      </Badge>
                    </div>
                  )}
                  {m.sources && m.sources.length > 0 && (
                    <div className="mt-3 border-t border-white/[0.07] pt-2.5">
                      <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">Sources</p>
                      <ul className="space-y-1">
                        {m.sources.map((s, j) => (
                          <li key={j} className="text-xs text-slate-400">
                            {s.url ? (
                              <a href={s.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-cyanx hover:text-white">
                                {s.title} <ExternalLink className="h-3 w-3" />
                              </a>
                            ) : <span className="text-slate-300">{s.title}</span>}
                            {s.source && <span className="text-slate-500"> — {s.source}</span>}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {m.disclaimer && <p className="mt-3 text-[11px] italic text-slate-500">{m.disclaimer}</p>}
                </div>
              </div>
            ))}
            {chat.isPending && (
              <div className="flex items-center gap-3 text-sm text-slate-400">
                <Loader2 className="h-5 w-5 animate-spin text-cyanx" /> Thinking…
              </div>
            )}
            <div ref={bottomRef} />
          </div>
          <div className="mt-4 flex gap-2 border-t border-white/[0.07] pt-4">
            <input aria-label="Ask the assistant" className={inputCls} placeholder="Ask me anything — about CyberGuard, cybersecurity, or any general question…"
              value={input} onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") send(input); }} />
            <button className={btnPrimary} disabled={!input.trim() || chat.isPending} onClick={() => send(input)}>
              <Send className="h-4 w-4" /> Send
            </button>
            <button className={btnGhost} onClick={() => setMessages(messages.slice(0, 1))}>Clear</button>
          </div>
          <p className="mt-3 text-[11px] text-slate-600">
            Disclaimer: assistant answers support analyst judgement — they are not a substitute for incident-response procedures or professional advice.
          </p>
        </section>
      </div>
    </Shell>
  );
}
