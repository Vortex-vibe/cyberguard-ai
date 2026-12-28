# CyberGuard AI — Backend Notes

FastAPI backend implementing `documentation/API_CONTRACT.md` exactly.
Base URL `http://localhost:8000/api/v1`; WebSocket at both `/ws/events`
and `/api/v1/ws/events` (`?token=<access_token>`).

## Run / seed / train / test

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # optional AI extras: requirements-ai.txt
python seed.py                            # roles + model; admin only if ADMIN_EMAIL/ADMIN_PASSWORD set
uvicorn app.main:app --reload --port 8000 # API + /docs
pytest                                    # self-contained suite (temp SQLite + temp model dir)
python train_model.py                     # or: python -m app.ml.train
python -m app.ml.dataset                  # regenerate datasets/sample_traffic.csv (simulated)
python -m app.reports.academic            # academic PDF/DOCX into ../generated_reports/
alembic upgrade head                      # production schema (SQLite dev uses create_all on startup)
```

Accounts:
No demo accounts or default passwords: the administrator is created
only from `ADMIN_EMAIL`/`ADMIN_PASSWORD` env vars (see `seed.py`), and
the first registered user becomes Administrator.

Docker: from project root, `docker compose up --build` starts PostgreSQL,
Redis, backend (8000) and frontend (3000).

## Architecture

- `app/api/` — routers: `auth`, `analysis`, `assistant` (chat/knowledge),
  `platform` (dashboard, health, events, investigations, anomaly, models,
  reports, notifications, admin), `deps` (JWT + RBAC dependencies).
- `app/core/` — env settings (`config.py`), PBKDF2-HMAC-SHA256 password
  hashing + JWT access (30 min) / refresh (7 d) with `type` claims
  (`security.py`). In-process per-IP rate-limit middleware and restricted
  CORS live in `app/main.py`; errors are always `{"detail": "..."}`.
- `app/database/` — SQLAlchemy engine/session; `create_all` + role seeding
  on startup for SQLite dev; Alembic initial migration creates the same
  schema for PostgreSQL.
- `app/models/` — 13 tables: roles, users, analysis_sessions,
  traffic_records, predictions, anomaly_results, security_events,
  investigations, investigation_notes, notifications, reports,
  model_versions, audit_logs.
- `app/ml/` — deterministic simulated CIC-IDS2017-style dataset generator
  (seeded, overlapping BENIGN/BOT), Random Forest + Isolation Forest
  training with real holdout metrics saved to `trained_models/`
  (`model_info.json`), lazy train-on-first-use, configurable rule engine,
  transparent factor-listed risk scoring (points, never a probability).
- `app/rag/` — 9-article knowledge base; TF-IDF retrieval (sklearn) by
  default, optional ChromaDB + Sentence-Transformers (`USE_CHROMA_RAG=1`,
  needs `requirements-ai.txt`); assistant uses Gemini only when
  `GEMINI_API_KEY` is set (guarded import, timeout, fallback), otherwise
  an extractive answer from retrieved chunks + stored DB summaries.
  Always returns sources + disclaimer; never fabricates evidence.
- `app/reports/` — ReportLab PDF / python-docx DOCX analysis and
  investigation reports with matplotlib charts; academic report generator
  (cover/certificate/declaration/acknowledgement/TOC/7 chapters/references,
  A4, Times 12pt, 1.5 spacing, 1.5in left margin, page numbers,
  chapter-wise figure captions, screenshots embedded if present).
- `app/websocket/` — in-process application-event bus + connection manager;
  optional Redis pub/sub bridge when `REDIS_URL` is set. Labelled
  application-event/simulation stream, not live packet capture.
- `app/services/` — CSV ingestion (header-variant mapping, numeric
  coercion, data-quality issues, row cap with session message),
  multi-engine persistence, serializers, audit logging.

## Behaviour notes

- Registration: **first registered user becomes Administrator** (demo
  usability); subsequent registrations default to Viewer. Admins promote
  via `PATCH /admin/users/{id}`.
- RBAC: Viewer read-only (except profile + assistant chat), Analyst
  read/write, Administrator additionally users/model-train/anomaly-config.
- Uploads: `.csv` only, `MAX_UPLOAD_MB` (default 10), rows capped at
  `MAX_ROWS` (default 5000) with the cap stated in the session message.
  Records support `search`, `label`, `anomaly=true/false`,
  `sort` (e.g. `-risk_score`, `confidence`, `row_index`) and pagination.
  Confidence is a 0–1 model vote share. Report/export endpoints require
  auth and return files suitable for authenticated blob downloads.
- Events are created for BOT-classified and high/critical-risk rows.
- Environment: see root `.env.example` (`DATABASE_URL`, `REDIS_URL`,
  `JWT_SECRET`, `GEMINI_API_KEY`, `CORS_ORIGINS`, `MAX_UPLOAD_MB`,
  `MAX_ROWS`, `RATE_LIMIT_PER_MINUTE`, `ANOMALY_CONTAMINATION`,
  `MODEL_DIR`, `REPORT_DIR`, …). No real secrets are committed.

## Limitations (honest)

- Training/sample data is **simulated** CIC-IDS2017-style data, clearly
  labelled; metrics describe a held-out simulated split, not real-world
  detection rates. Real CIC-IDS2017 CSVs can be uploaded for analysis.
- Binary BENIGN/BOT labels only; 21-feature subset; no live packet capture.
- Rate limiting and the event bus are in-process by default (Redis optional).
- Gemini / ChromaDB paths are optional extras with tested fallbacks.
