# Deployment status and free-tier checklist — 2026-12-10

## Verified status

The repository branch `integration/v1.6.3-engine` contains the frontend and backend source, but it does not contain a verified public deployment URL or deployment configuration. The following candidate deployment files were checked and are absent: `vercel.json`, `frontend/vercel.json`, `render.yaml`, `fly.toml`, and `frontend/.env.production`.

The frontend reads build-time variables from `frontend/src/lib/supabase.ts`:
- `VITE_SUPABASE_URL`
- `VITE_SUPABASE_ANON_KEY`
- `VITE_API_BASE_URL`

The backend requires server-only configuration from `.env.example`:
- `SUPABASE_URL`
- `SUPABASE_PUBLISHABLE_KEY`
- `SUPABASE_SERVICE_ROLE_KEY` (server only; never in frontend or Git)
- optional `SUPABASE_JWT_SECRET`
- `CORS_ORIGINS`

Without the frontend build-time variables, the browser app has no configured Supabase session or backend API URL. A static frontend-only URL would therefore not constitute a working application.

## Free-tier deployment target (proposal, not yet deployed)

- Frontend: Vercel free/Hobby static deployment, root directory `frontend`, build `npm run build`, output `dist`.
- Backend: Render free web service, root directory `backend`, Dockerfile `backend/Dockerfile`, health check `/health`.
- Database/auth/storage: existing Supabase Free project.

Before deploying, confirm current free-tier quotas and regional availability in each provider dashboard. Do not select paid instances, paid add-ons, paid domains, or paid build plans. Render free services may sleep and have resource/availability limits; they are suitable for preview only, not a production availability commitment. No hosting resources have been created and no costs have been incurred.

## Required release-time configuration

1. Deploy backend with the server-only Supabase secrets configured as host environment variables.
2. Set backend `APP_ENV=development` only for isolated synthetic QA; use `production` for the real app and keep synthetic provenance disabled.
3. Set backend `CORS_ORIGINS` to the exact frontend origin.
4. Build frontend with the three `VITE_*` values above; only the Supabase publishable/anon key may be exposed to the browser.
5. Verify `GET /health`, authentication, workspace creation, tenant-scoped sync snapshot, requirement resolution, and API error handling.
6. Verify offline PWA shell, WASM cache, and sync recovery on real iOS Safari and a second device.
7. Do not expose formulation as production-ready until approved requirement profiles, same-tenant verified lots/COAs/assays, active supplier prices and ingredient-use policies exist and independent scientific/field gates pass.

## Current user-facing URL

**Not yet available.** Do not use the unrelated poultry-health app domain or guess a Vercel/Render URL. Once the hosting connections are available and a deployment is completed, record the exact provider-assigned frontend URL and backend health URL here.


---

## Latest verified status — 2026-12-17

The original 2026-12-10 section above is historical. The current state is:

- No public Frontend URL and no public Backend URL have been deployed or verified.
- Existing Supabase project `rizjpwmyvxvtbyzcnnvr` is ACTIVE_HEALTHY in `eu-central-2`; its API URL is `https://rizjpwmyvxvtbyzcnnvr.supabase.co`, not the web application URL.
- Auth UI already exists in `frontend/src/AuthGate.tsx`; sign-up/sign-in methods exist in `frontend/src/lib/auth.tsx`; Workspace creation requires deployed API endpoint `POST /v1/workspaces`.
- Supabase Local `config.toml` now enables sign-up and redirects localhost:5173. Hosted Auth settings are not verified or changed by this local config.
- New root `render.yaml` describes a Frankfurt free Preview backend and static frontend. Required secrets are entered only in Render Dashboard. Auto deploy is off.
- Backend Dockerfile now honors the hosting platform's `PORT`.
- No Render/Vercel/Cloudflare resources were created and no costs incurred.
- Render Free backend is Preview-only; it spins down after 15 minutes idle and can take about one minute to wake. Do not treat it as a production availability commitment.
- Vercel Hobby was excluded for this professional/commercial app because the official terms restrict Hobby to personal/non-commercial use.

### Next actions
1. Connect Render to GitHub and sync the root Blueprint `render.yaml` on `integration/v1.6.3-engine`.
2. Supply `SUPABASE_PUBLISHABLE_KEY`, server-only `SUPABASE_SERVICE_ROLE_KEY`, Frontend `VITE_SUPABASE_ANON_KEY`, and exact `CORS_ORIGINS` in Render; never commit secrets.
3. Deploy API, then static site; set the actual static origin in Backend CORS and redeploy.
4. Configure hosted Supabase Auth Site URL and exact redirect allow-list using the actual static URL; verify Email provider/signups.
5. Test signup, confirmation email, login, workspace creation, session persistence, tenant isolation and API health.
6. Record exact URLs and CI results in `docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md`.

See `docs/DEPLOYMENT_HANDOFF_2026-12-17_FA.md` for the complete step-by-step handoff. Until Preview E2E and all scientific/operational gates pass, `production_eligible=false`.
