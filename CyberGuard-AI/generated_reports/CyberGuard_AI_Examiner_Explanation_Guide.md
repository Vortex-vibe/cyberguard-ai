# CyberGuard AI — Complete Examiner Explanation Guide

**Project:** CyberGuard AI — Intelligent Cybersecurity Threat Detection and Network Intelligence Platform
**Student:** Ayush Kumar (SCA24CA0009) · **Guide:** Akancha Minz
**Institution:** School of Computer Applications, Dayananda Sagar University
**Live website:** https://cyberguard-ai-dsu.vercel.app
**Tagline:** See Threats. Understand Risk. Stay Protected.

---

## 1. One-line explanation (start with this)

"CyberGuard AI is a Security Operations Center platform that analyses network traffic using four separate engines — Random Forest classification, Isolation Forest anomaly detection, a rule-based engine, and explainable risk scoring — and also monitors real live traffic to the server in real time, turning raw flow data into investigations and reports."

## 2. Thirty-second pitch

"Traditional tools either block traffic silently or produce alerts nobody can explain. CyberGuard AI keeps every engine's verdict separate and explainable: the Random Forest says BENIGN or BOT with a confidence, the Isolation Forest says whether behaviour is unusual, eight deterministic rules check known attack patterns, and a transparent risk score shows exactly which factors added points. On top of uploaded CSV analysis, it streams real HTTP traffic hitting the server live into a dual-theme SOC dashboard. Everything shown is real data — there is no simulated telemetry anywhere in the product."

## 3. Problem statement

- Networks generate huge volumes of flow records; manual inspection is impossible.
- Single-model detectors are black boxes — analysts cannot explain *why* something was flagged.
- Small teams and students lack an affordable, understandable SOC-style tool.
- Existing demos often show fake dashboards; CyberGuard shows only real analysed data.

## 4. Objectives

1. Classify network flows as BENIGN or BOT using supervised machine learning.
2. Detect unusual behaviour with unsupervised anomaly detection.
3. Apply deterministic security rules for known attack signatures.
4. Produce an explainable, factor-by-factor risk score (not a black-box number).
5. Monitor real live traffic to the server in real time.
6. Support investigations, events, reports, and role-based access like a real SOC.

## 5. System architecture

- **Frontend:** Next.js 15 + React 19 + TypeScript + Tailwind CSS, Recharts for charts, Framer Motion, Lucide icons, TanStack Query, React Hook Form + Zod. Hosted on Vercel.
- **Backend:** Python 3.12 + FastAPI + Pydantic + SQLAlchemy + Alembic + Uvicorn. Hosted on Render.
- **Database:** SQLite by default locally; PostgreSQL supported through environment/Docker. Redis optional with graceful fallback.
- **Machine learning:** scikit-learn — Random Forest (120 trees), Isolation Forest (100 trees), pandas, NumPy, joblib.
- **AI assistant:** Powered by Google Gemini as an independent assistant that answers any question — about this website, cybersecurity, stored analysis data, or general topics — grounded by full website context, a 13-article defensive knowledge base (NIST/CISA/MITRE referenced) and stored-data summaries when relevant, with conversation memory. If no Gemini API key is configured, it falls back to clearly labelled extractive knowledge-base answers with cited sources.
- **Reporting:** ReportLab PDF and python-docx Word reports with Matplotlib charts.
- **Code:** private GitHub repository; Render auto-deploys backend from it, Vercel serves the frontend.
- **Real-time:** WebSocket stream pushes live traffic events and CSV analysis progress to the browser instantly.

Data flow: Browser → Next.js frontend (Vercel) → REST/WebSocket → FastAPI backend (Render) → ML engines + rule engine + risk scoring → database → results, events, investigations, reports back to the dashboard.

## 6. The four engines (most important viva topic)

### Engine 1 — Random Forest classifier (supervised)
- Trained on 21 CIC-IDS2017-style flow features: flow duration, forward/backward packets and bytes, flow bytes/sec, packets/sec, inter-arrival times, packet length mean/std, SYN/ACK/PSH/RST flag counts, average packet size, initial window bytes, active/idle means.
- Output: BENIGN or BOT plus confidence.
- Holdout metrics on the labelled simulated training split: accuracy 0.9087, precision 0.9129, recall 0.8282, F1 0.8685, confusion matrix [[486, 23], [50, 241]].
- Honest scope: binary BENIGN/BOT only — it does not claim to classify every attack family.

### Engine 2 — Isolation Forest (unsupervised anomaly detection)
- Learns what normal flows look like; flags flows that are statistically unusual.
- Important: anomalous does not automatically mean malicious — it means "worth a human look".

### Engine 3 — Rule-based engine (deterministic)
- Eight hand-written rules, for example high SYN flag counts (possible SYN flood), extreme packet rates, tiny packets at high volume (beaconing-like), and abnormal flag combinations.
- Rules are transparent and auditable — an examiner can read every rule.

### Engine 4 — Explainable risk scoring
- A transparent points system: each contributing factor (BOT verdict, anomaly, rule hits, confidence) adds listed points.
- The UI shows the factor list, so any score can be explained line by line.
- It is deliberately **not** presented as a probability, because it is not calibrated.

Why four engines? Defence in depth and explainability: if the ML model misses something, rules may catch it; if rules miss it, anomaly detection may flag it; and the analyst always sees which engine said what.

## 7. Live Traffic (real-time, real data only)

- Middleware records every real HTTP request hitting the CyberGuard server: timestamp, method, endpoint, status code, duration, bytes, user-agent family, and a privacy-safe hashed/truncated client IP.
- Each request is analysed immediately: per-IP request rate in 60 seconds, error rate, sensitive/probe paths (for example /.env, /wp-admin), scanner user-agents, payload size, method and latency produce rule signatures and a risk level.
- Events stream to the dashboard over WebSocket the moment they happen; KPI cards, chart, donut and incident table update live.
- Honest label shown in the UI: "Real HTTP traffic to this CyberGuard server, analysed live. This is not packet capture of your local network." A cloud website cannot capture home/college LAN traffic without an agent on that network — saying so is a strength, not a weakness.
- Actions are Flagged / Monitored / Allowed. The system never claims "Blocked", because there is no firewall component.
- Retention is capped at the newest 5,000 live events; the UI labels the data-since time.

## 8. CSV traffic analysis (no file limit)

- Upload any CIC-IDS2017-style CSV — there is no application file-size or row limit.
- The file streams to the server in chunks and is parsed in 2,000-row batches, analysed and stored batch by batch, so memory stays bounded. Tested with a 60,000-row, 15.6 MB CSV.
- Headers are mapped automatically (different CIC-IDS2017 header spellings supported), schema is validated, and non-CSV files get a clear error.
- Progress streams live over WebSocket: rows processed, BOT count and anomaly count update while analysis runs.
- Results support filtering, search, sorting, pagination and CSV export. A single-record form also runs all four engines on one manually entered flow.

## 9. SOC dashboard UI (dual theme)

- Dark mode default: canvas #0B0F19, panels #111827, electric cyan #06B6D4 for inbound, emerald #10B981 for clean traffic.
- Light mode: canvas #F8FAFC, white panels, ocean blue #0284C7, deep teal #0D9488. Toggle in the header, choice remembered.
- Severity colours are identical in both modes: Critical #EF4444, High #F97316, Medium #EAB308, Normal #10B981.
- Collapsible sidebar: Dashboard, Live Traffic Overview, Threat Intelligence, Packet Inspector, Incident Logs, System Health, Investigations, AI Assistant, Anomaly Detection, Analysis History, Reports, Model Lab, Profile, Administration.
- Top bar: global search, 15M/1H/24H/7D time range, protocol filter, Live Stream pulse toggle, notification bell with real unread count, theme toggle.
- KPI cards: real traffic volume (req/min + bytes + sparkline), threats flagged, requests inspected/sec with real latency, anomalous/flagged IPs.
- 65/35 row: real-time traffic area chart (inbound, clean, high-risk) plus threat-breakdown donut of real rule signatures with top source IPs and endpoints.
- Live incident table with severity badges and a details drawer showing the full real event.
- Inter for UI text, JetBrains Mono for IPs, timestamps and metrics. Fully responsive; sidebar becomes a drawer on mobile.

## 10. Other modules

- **Threat Intelligence / Knowledge Centre:** 13 defensive articles with NIST, CISA and MITRE references.
- **AI Security Assistant:** Gemini-powered and independent — answers website queries, cybersecurity questions, stored-data questions and general questions, with conversation history and cited knowledge-base sources when relevant. Extractive fallback is labelled when no Gemini key is configured.
- **Investigations:** create cases, attach analysis sessions, add notes, set severity/status, export a report.
- **Security Event Explorer:** every BOT/anomaly/rule event, filterable.
- **Model Lab:** model version, metrics, confusion matrix, retraining, honest training-data labelling.
- **Reports Centre:** PDF/DOCX analysis and investigation reports with charts.
- **Admin Control Centre:** user management and audit logs (Administrator only).
- **System Health:** real API health, latency and component status.

## 11. Security implementation

- JWT access tokens (30 minutes) + refresh tokens (7 days), secure password hashing.
- Role-based access control: Administrator, Analyst, Viewer. Viewers are read-only except profile/assistant.
- One private permanent administrator account; no public demo credentials anywhere.
- Audit logging, rate limiting, CORS allowlist (only the real frontend origins), safe error messages, upload validation.
- Client IPs in live traffic are hashed and truncated for privacy; request bodies are not stored.

## 12. Data honesty (say this proudly)

- There is **no fake output** in the product: no seeded sessions, no invented dashboard numbers, no simulated live feed. A fresh deployment shows zero records until real data arrives.
- The one simulated element is the **training dataset**: deterministically generated CIC-IDS2017-style data, clearly labelled everywhere, because the real CIC-IDS2017 dataset is large and licence-restricted. Users can upload real CIC-IDS2017 CSVs, and the model can be retrained.
- Metrics therefore validate the pipeline on held-out simulated data; they are not claimed as real-world detection rates.

## 13. Deployment

- Frontend on Vercel: https://cyberguard-ai-dsu.vercel.app (short, free, topic-based name).
- Backend on Render free tier; it sleeps when idle, so the first request can take up to ~50 seconds — warn the examiner before the demo and open the site once beforehand to wake it.
- Code in a private GitHub repository; backend auto-deploys on push.
- SEO: title/description metadata, Open Graph, robots.txt, sitemap.xml, structured data, Google Search Console verified. Search name: "CyberGuard AI — Intelligent Cybersecurity Threat Detection and Network Intelligence Platform".
- Also runs locally on Windows with a one-click launcher (START_CYBERGUARD_WINDOWS.bat) and via Docker Compose.

## 14. Testing

- Backend: 23 pytest tests (auth/RBAC, analysis, platform, live traffic, seed cleanup, unlimited upload).
- Frontend: 13 Vitest tests, TypeScript check clean, production build succeeds (23 routes).
- Manual verification: 60,000-row CSV analysed; live traffic, admin login and dashboard verified on the deployed site.

## 15. Demo flow (2 minutes)

1. Open the live site, show the landing page and theme toggle.
2. Log in as administrator.
3. Dashboard: point at KPI cards and say "every number here is real traffic to this server."
4. Live Traffic page: refresh another tab / open the site on your phone and watch events stream in real time; open a Details drawer.
5. Packet Inspector: upload a CSV, watch live progress, then filter BOT records and open one record's four-engine verdict.
6. Model Lab: show metrics and say the training-data limitation honestly.
7. Reports: generate a PDF report.
8. Close with future scope.

## 16. Likely viva questions and answers

**Q: Why Random Forest?** It handles non-linear flow features well, is robust to feature scale, gives feature importance, and trains fast on tabular data — a strong baseline for flow classification.

**Q: Why Isolation Forest as well?** Supervised models only catch patterns resembling training data. Isolation Forest is unsupervised, so it can flag novel/unseen behaviour.

**Q: Is the risk score a probability?** No. It is a transparent points total with listed factors. Calling it a probability without calibration would be dishonest.

**Q: Is the live traffic real?** Yes — real HTTP requests to this server, recorded by middleware and analysed immediately. It is not LAN packet capture; that would need an agent (for example a Zeek/Suricata sensor) on the target network, which is future scope.

**Q: Why is training data simulated?** The real CIC-IDS2017 set is large and licence-restricted. The simulated set uses identical feature names/labels and is labelled everywhere; the system accepts real CIC-IDS2017 uploads and retraining.

**Q: What attacks can it detect?** Binary BENIGN/BOT classification, behavioural anomalies, and rule signatures such as SYN-flood-like flag patterns, probe paths and scanner behaviour in live traffic. It does not claim multi-class attack classification.

**Q: How is the API secured?** JWT + refresh tokens, password hashing, RBAC, audit logs, rate limiting, CORS allowlist, input validation.

**Q: How does unlimited CSV upload work without crashing?** Chunked streaming upload, 2,000-row parse/analyse/insert batches, SQL aggregation for summaries — memory stays bounded regardless of file size. The physical ceiling is server disk/memory.

**Q: Why Next.js + FastAPI?** Next.js gives a fast, typed, server-rendered React UI; FastAPI gives typed Python APIs that sit naturally beside scikit-learn/pandas.

**Q: What happens when Render sleeps?** Free tier spins down when idle; first request wakes it (~50s). No traffic is recorded while asleep. A paid instance or keep-alive removes this.

## 17. Limitations (state them before the examiner finds them)

- Training data is simulated and labelled; real-world accuracy will differ.
- Binary BENIGN/BOT only; no multi-class attack taxonomy.
- Live traffic covers HTTP/S requests to this server, not raw packets or other protocols; SSH/DNS filters honestly show empty.
- No firewall/blocking action — detection and flagging only.
- Free-tier hosting sleeps; live retention capped at 5,000 events.
- Chroma/Redis/PostgreSQL paths are implemented with fallbacks but were not exercised against live external services; Gemini activates once its API key is set on the backend.

## 18. Future scope

- Real CIC-IDS2017 / CIC-IDS2018 training and multi-class classification.
- Network sensor agent (Zeek/Suricata) for true packet-level live capture.
- Firewall integration for actual blocking/quarantine actions.
- Custom domain, paid always-on hosting, PostgreSQL + Redis in production.
- Alerting integrations (email/Slack), threat-intel feeds, and model drift monitoring.

## 19. Closing line

"CyberGuard AI demonstrates a complete, honest SOC pipeline — ingestion, four-engine analysis, explainable risk, real-time monitoring, investigations and reporting — deployed live, with every number on screen coming from real data."
