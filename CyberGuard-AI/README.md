# CYBERGUARD AI

**Intelligent Cybersecurity Threat Detection and Network Intelligence Platform**

> See Threats. Understand Risk. Stay Protected.

**Live site:** https://cyberguard-ai-dsu.vercel.app

A next-generation, enterprise-style Security Operations Center (SOC) platform built
completely from zero: machine-learning traffic classification (BENIGN/BOT),
behavioural anomaly detection, a configurable rule engine, transparent risk
scoring, a security investigation centre, an AI security copilot with
retrieval-augmented generation (RAG) over a defensive knowledge base, a security
event explorer, model management, automated PDF/DOCX reporting, and real-time
application-event monitoring. Suitable as a BCA final-year project and technical
demonstration.

## Architecture

| Layer | Technology |
|---|---|
| Frontend | Next.js 15.5.31, React 19, TypeScript 5.7, Tailwind CSS 3.4, Framer Motion 11, Recharts 2.15, Lucide, TanStack Query 5, React Hook Form + Zod |
| Backend | Python 3.12, FastAPI 0.115.6, Pydantic 2.10, SQLAlchemy 2.0, Alembic 1.14, Uvicorn 0.32 |
| Database | PostgreSQL 16 (Docker/production) · SQLite default for local dev/tests · Redis 7 optional (graceful fallback) |
| ML | scikit-learn 1.5.2 (Random Forest + Isolation Forest), pandas, NumPy, joblib |
| AI/RAG | Google Gemini (optional, backend key only) · ChromaDB + Sentence Transformers (optional extras) · built-in TF-IDF retrieval + extractive fallback |
| Reporting | ReportLab (PDF), python-docx (DOCX), Matplotlib charts |

Full pinned versions: `backend/requirements.txt`, `backend/requirements-ai.txt`,
`frontend/package.json`. API contract: `documentation/API_CONTRACT.md`.
Interactive API docs: `http://localhost:8000/docs` (OpenAPI).

## Quick start (local, no Docker)

Backend (terminal 1):

```bash
cd CyberGuard-AI/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python seed.py                 # roles + permanent private administrator + model (no sample/demo data)
uvicorn app.main:app --reload --port 8000
```

Frontend (terminal 2):

```bash
cd CyberGuard-AI/frontend
cp .env.example .env.local     # NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
npm install
npm run dev                    # http://localhost:3000
```

### Administrator account

Administrator credentials are private and are set via the `ADMIN_EMAIL` /
`ADMIN_PASSWORD` environment variables (seeded by `backend/seed.py`). They are
never shown in the UI or this README. Public registrations default to Viewer.
There are no demo accounts and no sample data: every counter in the console
reflects only real live traffic to the server and real uploaded CSVs.

## Docker Compose (PostgreSQL + Redis + backend + frontend)

```bash
cd CyberGuard-AI
cp .env.example .env           # set JWT_SECRET etc.
docker compose up --build
# frontend http://localhost:3000 · backend http://localhost:8000/docs
```

## Configuration

Copy `.env.example` and set values. Key variables: `DATABASE_URL`
(default SQLite file in `backend/`; use
`postgresql+psycopg2://user:pass@host:5432/cyberguard` for PostgreSQL),
`REDIS_URL` (optional), `JWT_SECRET` (required in production),
`GEMINI_API_KEY` (enables the Gemini assistant, which answers any question --
about this website, cybersecurity, stored data, or general topics -- grounded
by website context + knowledge-base extracts; without it the assistant uses a
clearly-labelled extractive RAG fallback and says Gemini is not configured),
`GEMINI_MODEL` (default `gemini-2.5-flash`, with automatic fallback to
`gemini-2.0-flash` then `gemini-1.5-flash`), `USE_CHROMA_RAG=1` with `requirements-ai.txt`
installed for ChromaDB/Sentence-Transformers retrieval, `CORS_ORIGINS`,
`ADMIN_EMAIL`, `ADMIN_PASSWORD`, `RATE_LIMIT_PER_MINUTE`. CSV upload has
**no file-size or row limit** (streamed to disk, parsed and analysed in chunks
with real-time progress over WebSockets).
API keys stay on the backend only.

Database migrations (production/PostgreSQL):

```bash
cd backend && alembic upgrade head
```

## Machine learning — honest scope

- Supervised Random Forest classifies **BENIGN vs BOT only** (the labels the
  training data supports). It does not claim detection of every attack category.
- Training uses a clearly-labelled, deterministically **simulated
  CIC-IDS2017-style sample dataset** (`datasets/sample_traffic.csv`,
  regenerate with `python -m app.ml.dataset`; retrain with
  `python train_model.py`). Real CIC-IDS2017 CSV uploads are supported with
  schema validation and header/feature mapping.
- Evaluation metrics, confusion matrix and feature importance shown in the
  Model Lab are computed from a real holdout split of that training run and
  stored in `trained_models/model_info.json` — never invented.
- Isolation Forest anomaly detection flags *unusual* behaviour, which is not
  necessarily malicious. Rule-engine findings and risk-score factors are shown
  separately per engine; the risk score is a transparent points total, **not**
  a probability.
- **Live Traffic** records and analyses every real HTTP request that hits
  this server (rate, errors, path sensitivity, payload, method → rules +
  transparent risk), stored in `live_traffic` (newest 5000 kept, IPs hashed/
  truncated) and streamed live over WebSockets. It is real server traffic,
  not packet capture of a local network.

## Tests

```bash
cd backend && .venv/bin/pytest -q          # auth, RBAC, CSV, ML, anomaly, rules, RAG, WS, reports
cd frontend && npm test                    # Vitest component/utility tests
cd frontend && npm run lint                # TypeScript check (tsc --noEmit)
cd frontend && npm run build               # production build
```

## Reports

- Per-analysis and investigation reports (PDF/DOCX) are generated in the
  Reports Centre / Investigations pages and via the API.
- Academic BCA report: `generated_reports/CyberGuard_AI_Project_Report.pdf`
  and `.docx` (regenerate with `cd backend && python -m app.reports.academic`),
  also downloadable from the Reports Centre. Personalised for Ayush Kumar
  (SCA24CA0009), guide Akancha Minz, School of Computer Applications,
  Dayananda Sagar University.
- BCA presentation (16 slides, DSU template, screenshots, proposed-model
  diagram and system workflow/DFD flowchart):
  `generated_reports/CyberGuard_AI_Presentation.pptx` and `.pdf`
  (regenerate with `python documentation/make_presentation.py`, requires
  python-pptx; template kept at `documentation/BCA5_SEE_PPT_TEMPLATE.pptx`).

## Project structure

```
CyberGuard-AI/
├── frontend/            Next.js app (src/app, components, features, hooks, services, types, utils, styles)
├── backend/             FastAPI app (app/api, core, database, models, schemas, services, ml, rag, reports, websocket; tests/)
├── datasets/            sample CSV (simulated, labelled)
├── trained_models/      joblib models + model_info.json
├── documentation/       API contract, build status, backend/frontend notes
├── screenshots/         UI screenshots used in the academic report
├── generated_reports/   academic PDF/DOCX
├── docker-compose.yml
├── .env.example
└── README.md
```

## Security notes

PBKDF2-HMAC-SHA256 password hashing, JWT access (30 min) + refresh (7 days)
tokens, role-based access control (Administrator/Analyst/Viewer), upload type validation (no size/row limit; streamed chunked parsing), input validation, CORS allowlist, per-IP rate limiting,
audit logging, safe error responses. Uploaded files are parsed as data only —
never executed. No unauthorised network activity is performed.

## Known limitations

See `documentation/BUILD_STATUS.md` for the verified build/test record and
current limitations (simulated training data, optional Gemini/Chroma/Redis/
PostgreSQL paths with local fallbacks).
