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
