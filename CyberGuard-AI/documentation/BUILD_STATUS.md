# CyberGuard AI — Build Status

Built completely from zero in `~/workspace/CyberGuard-AI/` on 2026-12-22.
No previous project was inspected or reused.

Environment: Python 3.12.3, Node v24.22.1, npm 10.9.4, ~149 GB disk, tight RAM
(installs/builds/training run sequentially). No Docker daemon and no system
browser were available in the build environment; Docker Compose is provided
and YAML-validated but was not executed here. Screenshots are real captures of
the running production frontend via Playwright Chromium headless shell
(installed as screenshot tooling only, not a runtime dependency).

## Phases — all complete and verified
- [x] Phase 1: Architecture, folder structure, API contract (documentation/API_CONTRACT.md)
- [x] Phase 2: Backend + database (13 tables) + Alembic initial migration
- [x] Phase 3: Authentication (JWT access/refresh, PBKDF2) + RBAC + audit logs
- [x] Phase 4: ML Random Forest (BENIGN/BOT) + Isolation Forest + 8-rule engine + transparent risk scoring
- [x] Phase 5: AI assistant + RAG (13-article knowledge base, TF-IDF + synonym expansion;
      optional ChromaDB/Sentence-Transformers and Gemini, extractive fallback with sources)
- [x] Phase 6: Frontend Next.js/TypeScript, 16 pages, new visual identity + SVG logo
- [x] Phase 7: Frontend↔backend integration (live smoke tests below)
- [x] Phase 8: Investigations + events + notifications + admin
- [x] Phase 9: Reporting PDF/DOCX + academic report (22-page PDF) + 12 real screenshots
- [x] Phase 10: Automated tests (below)
- [x] Phase 11: README, .env.example, docker-compose.yml, backend/frontend notes

## Commands run (verification)
```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m app.ml.dataset        # simulated sample CSV (120 rows)
.venv/bin/python seed.py                  # demo users + model + sample session/investigation
.venv/bin/pytest -q                       # 19 passed
.venv/bin/alembic upgrade head --sql      # migration SQL generates cleanly
cd ../frontend && npm install
npm run lint                              # tsc --noEmit: clean
npm test                                  # Vitest: 13 passed (4 files)
npm run build                             # Next.js 15.5.31 production build: 16 routes OK
# live smoke: uvicorn :8000 + next start :3000
#   GET /health 200 · demo admin login OK · dashboard summary OK (200 records)
#   assistant chat -> extractive-fallback with botnet sources
#   POST /analysis/upload sample_traffic.csv -> session with 120 rows
#   GET /reports/academic/pdf -> 200, 2,289,897 bytes
#   OpenAPI: 42 paths
backend/.venv/bin/python documentation/capture_screenshots.py   # 12 PNGs
cd backend && .venv/bin/python -m app.reports.academic          # PDF + DOCX
```

## Model (real holdout metrics, simulated data)
RandomForest (120 trees) + IsolationForest (100 trees), 4,000 simulated rows,
80/20 split: accuracy 0.9087, precision 0.9129, recall 0.8282, F1 0.8685,
confusion matrix [[486, 23], [50, 241]] (BENIGN/BOT). Stored in
`trained_models/model_info.json`; artifacts in `trained_models/*.joblib`.

## Bugs found and fixed during verification
- EmailStr rejected `.local` demo/test domains → custom email validator
  allowing local demo domains (demo login + tests now pass).
- WebSocket handler accessed lazy `user.role` after session close
  (DetachedInstanceError) → capture values before close + joined eager load.
- Landing page imported class constants from a `"use client"` module, so hero
  CTA buttons lost styling (RSC client-reference stringification) → constants
  moved to `src/utils/classes.ts`.
- Next.js 15.1.4 had a flagged security vulnerability → upgraded/pinned
  Next.js 15.5.31 and rebuilt.
- RAG retrieval for "bot traffic" ranked incidental mentions first → title
  weighting + synonym expansion; botnet article now ranks first.
- Knowledge base lacked explicit malware/phishing/DDoS/best-practices
  articles → added 4 articles (13 total) with NIST/CISA/MITRE references.
- Academic report chapters/figures restructured to the specified 7 chapters
  with chapter-wise figure numbering (Fig 1.1, 4.1–4.2, 5.1–5.6 screenshots,
  6.1 metrics chart) and real screenshot embedding.

## Known limitations (honest)
- Training data is a clearly-labelled, deterministically simulated
  CIC-IDS2017-style sample (BENIGN/BOT only); metrics validate the pipeline,
  not real-world detection. Real CIC-IDS2017 CSV uploads are supported.
- Gemini, ChromaDB/Sentence-Transformers, Redis and PostgreSQL are optional
  paths with documented fallbacks (extractive RAG, TF-IDF, in-process
  cache/events, SQLite). None were exercised with live external services here
  (no API key / Docker daemon in the build environment); code paths are
  guarded and fall back gracefully. Docker Compose was YAML-validated only.
- WebSocket stream is application events/simulation, not live packet capture.
- Academic report cover/certificate use [Student Name]/[Guide Name]/
  [Institution Name] placeholders to fill in; no university template was supplied.
- Demo credentials are for local demonstration only; change before deployment.
- `npm run start` prints a Next.js standalone-output warning but serves
  correctly (verified HTTP 200); Docker uses the standalone server directly.
