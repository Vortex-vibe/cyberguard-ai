# CyberGuard AI — Frontend Notes

Next.js 15.1 (App Router) + React 19 + TypeScript (strict) + Tailwind CSS 3.4 +
Framer Motion 11 + Recharts 2.15 + Lucide + TanStack Query v5 +
React Hook Form + Zod. Tests: Vitest + Testing Library + jsdom.
Built from zero against `documentation/API_CONTRACT.md` only.

## Run

```bash
cd frontend
cp .env.example .env.local   # adjust if backend is not on localhost:8000
npm install                  # .npmrc sets legacy-peer-deps (recharts/React 19 peers)
npm run dev                  # http://localhost:3000
npm run lint                 # tsc --noEmit
npm test                     # vitest run
npm run build && npm start   # production, port 3000
docker build -t cyberguard-frontend . && docker run -p 3000:3000 cyberguard-frontend
```

## Environment

| Variable | Default | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` | REST base (contract base) |
| `NEXT_PUBLIC_WS_URL` | `ws://localhost:8000` | WebSocket origin; client connects to `${NEXT_PUBLIC_WS_URL}/api/v1/ws/events?token=…` |

> WebSocket path assumption: the contract lists `WS /ws/events` under the
> `/api/v1` base (like every REST path), so the client uses
> `/api/v1/ws/events`. If the backend mounts it at `/ws/events`, change one
> line in `src/app/health/page.tsx`.

## Routes (16)

| Route | Page |
|---|---|
| `/` | Landing: animated canvas network, four engines, how-it-works, knowledge preview, CTA |
| `/login` | RHF+Zod login, demo credentials hint + autofill (`admin@cyberguard.local` / `CyberGuard@123`) |
| `/register` | RHF+Zod registration (confirm password) |
| `/dashboard` | Summary cards, risk bars, traffic trend, classification donut, feature importance, recent events/investigations, model+system health, 7/30/90-day filter |
| `/traffic` | CSV upload (validation + preview), sample CSV download, sessions, records search/label/anomaly filters + sorting + pagination, per-record 4-engine modal, CSV export, single-record predict (21 features prefilled) |
| `/investigations` | List/search/status filter, create, detail: status/severity/recommendations edit, notes, attach session, PDF/DOCX export |
| `/assistant` | Chat UI, sources, engine label (`gemini` / `extractive-fallback`), disclaimer, suggested prompts |
| `/anomaly` | Summary, dual-line trend, recent anomalous records + engine modal, “unusual ≠ malicious” note, admin contamination form |
| `/intelligence` | Knowledge centre search + category filter, article reader with NIST/CISA/MITRE references |
| `/events` | Explorer: search/type/severity/status/date filters, sorting, pagination, detail modal, status update (Analyst+) |
| `/history` | Session history search + summary stats + links to traffic/reports |
| `/reports` | Generate PDF/DOCX per session, reports list + download, academic report PDF/DOCX |
| `/models` | Model lab: current model, metric cards, confusion-matrix heat table, feature importance, dataset/limitations, admin retrain, versions |
| `/profile` | Account/role display, edit name, change password |
| `/admin` | Admin only (others see access denied): stats, users role/active edit, audit logs |
| `/health` | Health checks + counts, WebSocket application-event stream (connect/disconnect, labelled simulation — not packet capture), recent alerts, notifications |

All data pages are client components (no build-time fetching); the landing page
is a server component with client islands (animated network, knowledge preview).
Protected routes use the `Shell` guard: no token / failed `/auth/me` → `/login`.

## Structure

- `src/app/<route>/page.tsx` — pages
- `src/components/` — `Logo` (inline SVG shield+eye+circuit), `Shell` (sidebar,
  mobile drawer, auth guard), `ui` (Badge/Spinner/EmptyState/ErrorState/
  PageHeader/StatCard/ChartCard/Pagination/Modal/SampleBanner + shared classes),
  `Charts` (Recharts wrappers, client-only), `AnimatedNetwork` (canvas), `Providers`
- `src/features/` — `RecordBreakdown` (ML vs anomaly vs rules vs risk, separately),
  `AuthLayout`, `KnowledgePreview`
- `src/hooks/useAuth.tsx` — auth context (`login/register/logout/refreshUser`, role helpers)
- `src/services/api.ts` — typed fetch client: Bearer token from `localStorage`,
  refresh-on-401 exactly once (deduped), `{"detail": …}` error parsing,
  authenticated blob downloads, query builder
- `src/types/` — contract types + the 21 features + sample values
- `src/utils/` — `format` (numbers/percent/dates/cn), `risk` (levels/colours/badges)
- `src/styles/globals.css` — Tailwind + scrollbar/selection/glass/grid utilities

## Design tokens

- Background `#0B0F17` (ink), surfaces `#101A2E` / `#0F1B33` (midnight/deepblue)
- Highlights electric cyan `#22D3EE`, accents violet `#8B5CF6`
- Risk: low `#34D399`, medium `#FBBF24`, high `#FB923C`, critical `#F87171`
- Glass panels (`.glass`) used selectively; system font stack (Inter first if
  installed) — no build-time network/font dependency
- Brand: CYBERGUARD AI — “See Threats. Understand Risk. Stay Protected.”
- Framer Motion page/card/modal transitions; `prefers-reduced-motion` respected
  by the canvas network

## Tests

`src/utils/format.test.ts`, `src/utils/risk.test.ts`,
`src/components/Logo.test.tsx` (Logo + StatCard), `src/services/api.test.ts`
(token helpers + query builder, no network). Run `npm test`.

## Contract deviations / assumptions

- None intentional. Defensive handling where the contract is loose:
  `detail` may be string or object (events), `dataset`/`limitations` may be
  string/array/object (models), confidence may be 0–1 or 0–100, risk
  distribution keys lower- or upper-case, sort values sent as
  `row_index`/`-risk_score`/`-confidence`/`-timestamp`/`-severity` (backend may
  ignore unknown sorts), anomaly filter sent as `true`/`false`, IDs may be
  number or string (numeric coercion attempted for `session_id`).
- Downloads (sample CSV, session export, investigation/report/academic files)
  are fetched with the Authorization header as blobs rather than plain links,
  so protected endpoints work.
- Knowledge preview on the landing page shows static fallback articles when
  logged out (the endpoint may require auth) and live articles when a token exists.

## Known risks / limitations

- **Not installed/built in this phase** (RAM constraint; coordinator installs
  sequentially). TypeScript was written strict, but `tsc`/build/test results
  are pending first install.
- Recharts 2.15 peer range may not formally include React 19 — `.npmrc`
  (`legacy-peer-deps=true`) is included; charts are client-only components so
  SSR issues are avoided. If Recharts misbehaves at runtime, wrap `Charts`
  imports in `next/dynamic` with `ssr: false`.
- `npm ci` in the Dockerfile needs a committed `package-lock.json`; without
  one it falls back to `npm install`. Standalone output (`server.js`) is used.
- Tokens in `localStorage` (per task spec) — XSS-sensitive by design trade-off;
  refresh rotation is handled client-side.
- CSV preview splits naively on commas (preview only; real parsing is server-side).
