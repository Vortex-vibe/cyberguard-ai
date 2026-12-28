"""RAG retrieval (TF-IDF default; optional ChromaDB) + assistant service.

Answer engines, in order:
1. Gemini via the REST generateContent API (only if GEMINI_API_KEY is set).
   Gemini answers ANY question independently -- about this website, the
   user's stored data, cybersecurity, or completely general topics -- using
   website context, knowledge-base extracts and stored-data summaries as
   grounding when relevant.
2. Extractive fallback composed from retrieved knowledge chunks, with a
   clear note that Gemini is not configured yet.
The assistant never fabricates stored evidence: session/investigation
context is summarised only from rows actually present in the database.
"""
from __future__ import annotations

import logging
import re
import threading

import httpx

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings
from app.rag.knowledge import ARTICLES

logger = logging.getLogger("cyberguard.assistant")
LAST_GEMINI_ERROR: str | None = None

DISCLAIMER = ("AI-generated answer (Gemini when configured; otherwise extractive from the "
              "CyberGuard AI knowledge base). Verify important details before acting; security "
              "guidance here is not a substitute for professional incident response.")

SYSTEM_INSTRUCTION = (
    "You are the CyberGuard AI assistant, powered by Gemini. Answer ANY question the user "
    "asks -- about this website/product, cybersecurity, their stored analysis data, or "
    "completely general topics (science, coding, study help, everyday questions). Be "
    "helpful, accurate, and concise but complete. Use the provided website context, "
    "knowledge-base extracts and stored-data summary as grounding when relevant; for "
    "general questions, answer from your own knowledge. Never invent stored-data numbers, "
    "events or hosts -- only cite stored data actually provided to you. If you are unsure, "
    "say so. Refuse only genuinely harmful requests, following normal safety policy. "
    "Format answers as readable markdown-ish plain text suitable for a chat window."
)

WEBSITE_CONTEXT = """CyberGuard AI -- Intelligent Cybersecurity Threat Detection and Network
Intelligence Platform. Tagline: "See Threats. Understand Risk. Stay Protected."
Live site: https://cyberguard-ai-dsu.vercel.app (also https://cyberguard-ai-platform-beta.vercel.app).
Backend API: https://cyberguard-ai-api-4mun.onrender.com (Render free tier; sleeps when idle,
first request can take ~50 seconds). Frontend: Next.js/React/TypeScript on Vercel. Backend:
Python FastAPI on Render. Code in a private GitHub repository.

Purpose: a Security Operations Center (SOC) platform, built as a BCA final-year academic
project (Ayush Kumar, SCA24CA0009, guide Akancha Minz, School of Computer Applications,
Dayananda Sagar University). It analyses network traffic and monitors real live traffic.

Four analysis engines, always reported separately:
1. Random Forest classifier (supervised, scikit-learn): BENIGN or BOT verdict with confidence,
   from 21 CIC-IDS2017-style flow features. Binary only -- it does not classify every attack
   family. Holdout metrics on the labelled simulated training split: accuracy 0.9087,
   precision 0.9129, recall 0.8282, F1 0.8685.
2. Isolation Forest (unsupervised): flags statistically unusual behaviour. Anomalous does not
   automatically mean malicious.
3. Rule-based engine: eight deterministic rules (e.g. SYN-flood-like flag patterns, extreme
   packet rates, beaconing-like tiny packets).
4. Explainable risk scoring: transparent points total with listed contributing factors.
   It is NOT a probability.

Live Traffic (/live and dashboard): middleware records every real HTTP request hitting the
CyberGuard server (method, endpoint, status, duration, bytes, user-agent family, hashed/
truncated client IP) and analyses it immediately (per-IP rate, error rate, probe paths like
/.env, scanner user-agents) producing rule signatures and risk levels, streamed to the browser
over WebSocket in real time. Honest scope: real HTTP traffic to this server only -- NOT packet
capture of a home/college LAN (that needs an agent on that network). Actions are Flagged /
Monitored / Allowed; there is no firewall, so nothing is claimed "Blocked". Retention: newest
5,000 live events. Only HTTP/S is captured; SSH/DNS/TCP-UDP filters honestly show empty.

CSV analysis (Packet Inspector, /traffic): upload any CIC-IDS2017-style CSV with no
application file-size or row limit; the file streams in chunks and is parsed/analysed in
2,000-row batches with live WebSocket progress. Headers are auto-mapped, schema validated.
Results support filter/search/sort/pagination and CSV export. A single-record form runs all
four engines on one manually entered flow.

Pages: landing (/), login/register, Dashboard (SOC grid: KPI cards, real-time traffic chart,
threat-signature donut, live incident table with details drawer), Live Traffic Overview,
Threat Intelligence / Knowledge Centre (13 defensive articles, NIST/CISA/MITRE referenced),
Packet Inspector, Incident Logs (security events), Investigations (cases with notes, attached
sessions, severity/status, report export), AI Assistant (this chat), Anomaly Detection,
Analysis History, Reports Centre (PDF/DOCX reports with charts), Model Lab (metrics, confusion
matrix, retraining), System Health, Profile, Administration (user management, audit logs).

UI: dual dark/light theme with header toggle (choice remembered). Dark: canvas #0B0F19,
cyan #06B6D4 inbound, emerald #10B981 clean. Light: canvas #F8FAFC, ocean #0284C7, teal
#0D9488. Severity colours both modes: Critical #EF4444, High #F97316, Medium #EAB308,
Normal #10B981. Inter for UI, JetBrains Mono for IPs/metrics. Collapsible sidebar, global
search, 15M/1H/24H/7D time range, protocol filter, Live Stream toggle, notification bell.

Accounts/security: JWT access (30 min) + refresh (7 days) tokens, secure password hashing,
role-based access (Administrator, Analyst, Viewer; Viewer read-only except profile/assistant),
one private permanent administrator account, no public demo credentials, audit logging, rate
limiting, CORS allowlist. Public registration creates a Viewer account.

Data honesty: no fake/simulated output anywhere in the product -- a fresh deployment shows
zero records until real data arrives. The only simulated element is the training dataset
(deterministically generated CIC-IDS2017-style data, clearly labelled), because the real
dataset is large/licence-restricted; real CIC-IDS2017 CSVs can be uploaded and the model
retrained. Metrics validate the pipeline on held-out simulated data, not real-world rates.

How to use: log in, check the Dashboard for live KPIs, open Live Traffic and refresh the site
on another device to watch events stream in, upload a CSV in Packet Inspector to run the four
engines, open Investigations to build a case, generate PDF/DOCX reports in Reports Centre,
check Model Lab for metrics. Also runs locally on Windows via START_CYBERGUARD_WINDOWS.bat
or Docker Compose.

Known limitations: simulated training data; binary BENIGN/BOT only; live traffic is HTTP/S to
this server, not raw packets/other protocols; no blocking/firewall; free-tier hosting sleeps;
live retention capped at 5,000 events."""

GEMINI_FALLBACK_MODELS = ("gemini-3.8-flash", "gemini-3.5-flash-lite",
                          "gemini-3.5-flash", "gemini-2.5-flash")
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _chunks() -> list[dict]:
    chunks = []
    for article in ARTICLES:
        for para in article["body"].split("\n\n"):
            chunks.append({"slug": article["slug"], "title": article["title"],
                           "category": article["category"], "text": para.strip(),
                           "references": article["references"]})
    return chunks


class TfidfRetriever:
    """Default retriever: sklearn TF-IDF over article paragraph chunks."""

    def __init__(self) -> None:
        self.chunks = _chunks()
        # Title/category repeated to weight topical chunks (e.g. the botnet
        # article for "bot traffic") above incidental mentions elsewhere.
        corpus = [f"{c['title']} {c['title']} {c['title']} {c['category']} {c['text']}"
                  for c in self.chunks]
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2),
                                          sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform(corpus)

    # Lightweight synonym expansion so natural phrasing ("bot traffic",
    # "defend") matches knowledge-base vocabulary ("botnet", "mitigation").
    _SYNONYMS = {
        "bot": "botnet botnet command control beaconing",
        "bots": "botnet botnet",
        "defend": "defence defense mitigation response protect",
        "defense": "defence mitigation response",
        "attack": "malicious intrusion threat",
        "hacker": "attacker malicious",
        "virus": "malware",
        "anomalous": "anomaly outlier unusual",
        "ddos": "denial service distributed flooding",
        "phishing": "phishing credential email social engineering",
    }

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        if not query.strip():
            return []
        expanded = query + " " + " ".join(
            self._SYNONYMS[w] for w in re.findall(r"[a-z]+", query.lower())
            if w in self._SYNONYMS)
        scores = cosine_similarity(self.vectorizer.transform([expanded]), self.matrix)[0]
        ranked = sorted(range(len(self.chunks)), key=lambda i: scores[i], reverse=True)
        return [{**self.chunks[i], "score": round(float(scores[i]), 4)}
                for i in ranked[:top_k] if scores[i] > 0.02]


class ChromaRetriever:
    """Optional ChromaDB + Sentence-Transformers retriever (guarded imports)."""

    def __init__(self) -> None:
        import chromadb  # noqa: F401  (raises if extra not installed)
        from chromadb.utils import embedding_functions

        self.chunks = _chunks()
        client = chromadb.EphemeralClient()
        embed = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2")
        self.collection = client.get_or_create_collection("cyberguard-kb", embedding_function=embed)
        if self.collection.count() == 0:
            self.collection.add(
                ids=[str(i) for i in range(len(self.chunks))],
                documents=[c["text"] for c in self.chunks],
                metadatas=[{"slug": c["slug"], "title": c["title"]} for c in self.chunks])

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        result = self.collection.query(query_texts=[query], n_results=top_k)
        out = []
        for idx, dist in zip(result["ids"][0], result["distances"][0]):
            out.append({**self.chunks[int(idx)], "score": round(1.0 - float(dist), 4)})
        return out


_retriever = None
_lock = threading.Lock()


def get_retriever():
    global _retriever
    if _retriever is None:
        with _lock:
            if _retriever is None:
                if settings.use_chroma_rag:
                    try:
                        _retriever = ChromaRetriever()
                    except Exception:
                        _retriever = TfidfRetriever()
                else:
                    _retriever = TfidfRetriever()
    return _retriever


def search_knowledge(query: str, top_k: int = 4) -> list[dict]:
    return get_retriever().search(query, top_k=top_k)


def _sources(chunks: list[dict]) -> list[dict]:
    seen, sources = set(), []
    for chunk in chunks:
        if chunk["slug"] not in seen:
            seen.add(chunk["slug"])
            sources.append({"title": chunk["title"], "source": "CyberGuard AI knowledge base",
                            "url": f"/knowledge/{chunk['slug']}"})
        for ref in chunk.get("references", [])[:1]:
            if ref["url"] not in seen:
                seen.add(ref["url"])
                sources.append({"title": ref["name"], "source": "External reference", "url": ref["url"]})
    return sources[:6]


def _extractive_answer(message: str, chunks: list[dict], context: str) -> str:
    note = ("Gemini is not configured yet, so I can only answer from the CyberGuard AI "
            "knowledge base right now. Once the administrator sets the GEMINI_API_KEY "
            "environment variable on the backend, I will be able to answer any question -- "
            "about this website, cybersecurity, or any general topic.")
    if not chunks and not context:
        return (note + "\n\nI could not find relevant material in the knowledge base for "
                "that question. Meanwhile, try asking about botnet traffic, anomaly "
                "detection, Random Forest or Isolation Forest models, the CIC-IDS2017 "
                "dataset, incident response, network segmentation, patching, or logging "
                "and SIEM practice.")
    parts = [note]
    if context:
        parts.append("Based on your stored data:\n" + context)
    if chunks:
        parts.append("From the knowledge base:\n" + "\n\n".join(c["text"] for c in chunks[:3]))
    return "\n\n".join(parts)


def _model_chain() -> list[str]:
    chain: list[str] = []
    for model in (settings.gemini_model, *GEMINI_FALLBACK_MODELS):
        model = (model or "").strip()
        if model and model not in chain:
            chain.append(model)
    return chain


def _gemini_contents(message: str, chunks: list[dict], context: str,
                     history: list[dict] | None) -> list[dict]:
    contents: list[dict] = []
    for turn in (history or [])[-10:]:
        role = "model" if turn.get("role") in ("assistant", "model") else "user"
        text = str(turn.get("content") or "").strip()[:4000]
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})
    kb = "\n\n".join(f"[{c['title']}] {c['text']}" for c in chunks) or "(no relevant extracts)"
    prompt = (
        f"Website context:\n{WEBSITE_CONTEXT}\n\n"
        f"Knowledge-base extracts (use when relevant):\n{kb}\n\n"
        f"Stored-data summary (only cite numbers/events actually listed here):\n"
        f"{context or '(none provided)'}\n\n"
        f"User question: {message}")
    contents.append({"role": "user", "parts": [{"text": prompt}]})
    return contents


def _gemini_answer(message: str, chunks: list[dict], context: str,
                   history: list[dict] | None = None) -> str | None:
    """Gemini REST generateContent. Returns None on any failure (caller falls back).

    The API key is sent only in the x-goog-api-key header and is never logged.
    """
    if not settings.gemini_api_key:
        return None
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": _gemini_contents(message, chunks, context, history),
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 2048},
    }
    headers = {"x-goog-api-key": settings.gemini_api_key,
               "Content-Type": "application/json"}
    global LAST_GEMINI_ERROR
    for model in _model_chain():
        try:
            response = httpx.post(
                f"{GEMINI_API_BASE}/{model}:generateContent",
                json=payload, headers=headers, timeout=30.0)
        except Exception as exc:  # network/timeout -- record type only, never the key
            LAST_GEMINI_ERROR = f"{model}: {type(exc).__name__}"
            logger.warning("Gemini request failed: %s", LAST_GEMINI_ERROR)
            continue
        if response.status_code != 200:
            detail = ""
            try:
                detail = str(response.json().get("error", {}).get("message", ""))[:200]
            except Exception:
                detail = response.text[:200]
            LAST_GEMINI_ERROR = f"{model}: HTTP {response.status_code} {detail}"
            logger.warning("Gemini request failed: %s", LAST_GEMINI_ERROR)
            continue  # try the next model in the chain
        try:
            data = response.json()
            parts = data["candidates"][0]["content"]["parts"]
            text = "".join(part.get("text", "") for part in parts).strip()
        except Exception:
            return None
        if text:
            LAST_GEMINI_ERROR = None
            return text
        LAST_GEMINI_ERROR = f"{model}: empty response"
    return None


def answer_question(message: str, context: str = "",
                    history: list[dict] | None = None) -> dict:
    chunks = search_knowledge(message, top_k=4)
    gemini = _gemini_answer(message, chunks, context, history=history)
    if gemini:
        return {"answer": gemini, "sources": _sources(chunks),
                "engine": "gemini", "disclaimer": DISCLAIMER}
    return {"answer": _extractive_answer(message, chunks, context),
            "sources": _sources(chunks),
            "engine": "extractive-fallback", "disclaimer": DISCLAIMER}


def clean_query(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()
