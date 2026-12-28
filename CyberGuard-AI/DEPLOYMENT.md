# CyberGuard AI — Permanent Deployment (Google-indexable)

Goal address: **https://cyberguard-ai-platform-beta.vercel.app**
(If that Vercel project name is taken, use `cyberguard-ai-dsu` and update
`NEXT_PUBLIC_SITE_URL` and the backend `CORS_ORIGINS` to match.)

## 1. Backend — Render (free)

1. Create a free account at https://render.com (sign in with GitHub or email).
2. Push this `CyberGuard-AI` folder to a GitHub repository, or use Render's
   manual deploy. Render reads `render.yaml` in this folder as a Blueprint:
   **New → Blueprint → select the repository**.
3. Service name: `cyberguard-ai-api`. It will be reachable at
   `https://cyberguard-ai-api-4mun.onrender.com` (check the exact URL Render shows).
4. Verify: open `https://cyberguard-ai-api-4mun.onrender.com/health` — expect
   `{"status":"ok",...}`. Free services sleep after inactivity, so the first
   request can take ~30–60 seconds. The SQLite database is ephemeral on the
   free tier and resets to the seeded demo data on redeploy.

## 2. Frontend — Vercel (free)

1. Create a free account at https://vercel.com.
2. **Add New → Project**, import the repository, set **Root Directory** to
   `frontend`, project name `cyberguard-ai-platform`.
3. Environment variables:
   - `NEXT_PUBLIC_API_URL=https://cyberguard-ai-api-4mun.onrender.com/api/v1`
   - `NEXT_PUBLIC_WS_URL=wss://cyberguard-ai-api.onrender.com`
   - `NEXT_PUBLIC_SITE_URL=https://cyberguard-ai-platform-beta.vercel.app`
4. Deploy. Verify the landing page, `/robots.txt` and `/sitemap.xml`, then
   sign in with the demo administrator account from the README.
5. If the backend URL differs from the one above, update
   `NEXT_PUBLIC_API_URL` / `NEXT_PUBLIC_WS_URL` in Vercel and redeploy, and
   set the backend `CORS_ORIGINS` on Render to the exact frontend origin.

## 3. Google Search Console

1. Go to https://search.google.com/search-console and add the Vercel URL as a
   **URL-prefix property**.
2. Verify ownership with the HTML meta tag method (add the tag via the
   `verification` field in `frontend/src/app/layout.tsx` metadata, redeploy,
   then click Verify), or the HTML file method.
3. Submit `https://cyberguard-ai-platform-beta.vercel.app/sitemap.xml` under
   **Sitemaps**, then use **URL Inspection → Request indexing** for the home page.
4. Indexing typically takes days to a few weeks. Searching the exact title
   "CyberGuard AI — Intelligent Cybersecurity Threat Detection and Network
   Intelligence Platform" is the fastest way to confirm it appeared.

## 4. Optional custom domain

Buy a domain (for example `cyberguardai.in`) in Vercel **Project → Settings →
Domains**, then update `NEXT_PUBLIC_SITE_URL`, backend `CORS_ORIGINS`, and add
the domain property in Search Console. A custom domain is not required for
Google indexing — the `vercel.app` address is indexable.
