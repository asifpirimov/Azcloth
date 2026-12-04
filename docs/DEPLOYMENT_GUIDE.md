# AzCloth Deployment Guide

**Status**: Phase 2 Verified (`DEPLOYMENT_READY` locally pending Founder production gate; see [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md))  
**Production Domains**: Frontend `https://www.azcloth.store` (apex `azcloth.store` → `301` redirect to `www`) | Backend API `https://api.azcloth.store`  
**Stack**: Vercel (React 19 + Vite 8 + Serverless Sitemap) · Render (Python + Gunicorn + Django 5.2 + DRF) · Supabase PostgreSQL (Transaction Pooler `6543` / Session Pooler `5432`) · Cloudinary (Media) · Resend via `django-anymail` (Email)

> [!IMPORTANT]
> **Production Deployment Gate**: All local code, migration, static/build, and QA security gates (`QA_PASSED`) are resolved in the repository. **Do not deploy to production** until the Founder rotates the exposed Supabase DB password (§7.2), verifies all Render/Vercel secrets, approves applying migration `stores/0004` against production Supabase (`port 5432`), and explicitly approves the production release.

---

## 1. Architecture Overview

| Layer | Provider | Target Host / Service | Purpose |
| :--- | :--- | :--- | :--- |
| **Frontend & Edge** | Vercel | `www.azcloth.store` (`azcloth.store` apex) | Static Vite SPA (`frontend/dist`) + `/sitemap.xml` rewrite to serverless function (`frontend/api/sitemap.js`) |
| **Backend API** | Render Web Service | `api.azcloth.store` | Gunicorn + `config.wsgi:application`, WhiteNoise static serving (`staticfiles/`), DRF JSON API + Cookie JWT auth |
| **Database** | Supabase PostgreSQL | `aws-0-eu-west-1.pooler.supabase.com` | Runtime via Transaction Pooler (`6543`); migrations via Session Pooler (`5432`) or direct DB (`5432`) |
| **Media Storage** | Cloudinary | `api.cloudinary.com` | Persistent image storage for store logos/covers, product images, review images, and report images |
| **Transactional Email** | Resend (HTTPS 443) | `api.resend.com` | OTP verification emails via `django-anymail[resend]` (`anymail.backends.resend.EmailBackend`) |

---

## 2. Backend Deployment (Render)

### 2.1 Render Web Service Settings
- **Environment**: Python 3 (match local `venv` Python 3.x)
- **Region**: Frankfurt (`EU Central`) or Ireland (`EU West`) — co-located near Supabase `eu-west-1`
- **Root Directory**: `.` (repository root)
- **Build Command**:
  ```bash
  pip install -r requirements.txt && python manage.py collectstatic --noinput
  ```
- **Pre-Deploy Command** *(Recommended over chaining `migrate` inside Start Command)*:
  ```bash
  python manage.py migrate --noinput
  ```
  > [!IMPORTANT]
  > Avoid running `python manage.py migrate` inside the Gunicorn Start Command (`DEPLOYMENT.md:31`). On multi-worker/zero-downtime deploys, concurrent restarts race on migrations, and a failed migration blocks server boot without clean rollback visibility. Use Render's **Pre-Deploy Command** (or a manual Founder-approved migration step before deploy) using a Session/Direct DB URL (port `5432`, see §2.3).
- **Start Command** *(512 MB RAM Render Free/Starter plans)*:
  ```bash
  gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60 --access-logfile - --error-logfile -
  ```
  *(Use `--workers 2 --threads 2` only on instances with **>= 1 GB RAM**; `pandas`/`openpyxl` Excel bulk imports can cause OOM kills on 512 MB plans if multiple worker processes load simultaneously.)*
- **Health Check Path**: `/api/health/` (`api/views.py:46-58`, `api/urls.py`, exempted from SSL redirect via `SECURE_REDIRECT_EXEMPT` in `config/settings.py:30`). Returns `200 {"status": "ok", "database": "ok"}` (or `503` if DB is unreachable).

### 2.2 Required Backend Environment Variables (Render)

| Variable | Required Value / Format | Code Reference | Notes |
| :--- | :--- | :--- | :--- |
| `SECRET_KEY` | 50+ char cryptographically random string | `config/settings.py:17,20-21` | Fails fast with `ImproperlyConfigured` if missing or `django-insecure-*` when `DEBUG=False` |
| `DEBUG` | `False` | `config/settings.py:18` | Must be `False` in production |
| `ALLOWED_HOSTS` | `api.azcloth.store,azcloth.store,www.azcloth.store,<service>.onrender.com` | `config/settings.py:23` | Include Render's `.onrender.com` hostname if Render health checks use it |
| `DATABASE_URL` | `postgres://postgres.<ref>:<password>@aws-0-eu-west-1.pooler.supabase.com:6543/postgres?sslmode=require` | `config/settings.py:100-106` | Include `?sslmode=require`; `DISABLE_SERVER_SIDE_CURSORS=True` is auto-set for `postgresql` |
| `CORS_ALLOWED_ORIGINS` | `https://www.azcloth.store,https://azcloth.store` | `config/settings.py:217-220` | Exact origin scheme + host, no trailing slash |
| `CSRF_TRUSTED_ORIGINS` | `https://www.azcloth.store,https://azcloth.store` | `config/settings.py:221-224` | Required for Django admin / cookie-authenticated POSTs |
| `SECURE_SSL_REDIRECT` | `True` | `config/settings.py:27-30` | Safe behind Render proxy (`SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `USE_X_FORWARDED_HOST = True`, `SECURE_REDIRECT_EXEMPT = [r'^api/health/?$', r'^$']`) |
| `SECURE_HSTS_SECONDS` | `31536000` (start small e.g. `300` during initial rollout, then `31536000`) | `config/settings.py:31` | Documented in `.env.example` |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | `True` | `config/settings.py:32` | Ensure all subdomains of `azcloth.store` use HTTPS |
| `SECURE_HSTS_PRELOAD` | `True` | `config/settings.py:33` | Optional; only keep `True` if intending HSTS preload |
| `SESSION_COOKIE_SECURE` | `True` | `config/settings.py:34` | Documented in `.env.example` |
| `CSRF_COOKIE_SECURE` | `True` | `config/settings.py:35` | Documented in `.env.example` |
| `AUTH_COOKIE_SECURE` | `True` | `config/settings.py:233` | Used by `set_auth_cookies` (`api/auth_views.py`) |
| `GOOGLE_CLIENT_ID` | `<client-id>.apps.googleusercontent.com` | `config/settings.py:239` | Must match `VITE_GOOGLE_CLIENT_ID` on Vercel |
| `RESEND_API_KEY` | `re_...` ("Sending access" permission only) | `config/settings.py:182-192` | Logs startup error if missing when `DEBUG=False` |
| `DEFAULT_FROM_EMAIL` | `noreply@mail.azcloth.store` (or verified root/subdomain sender) | `config/settings.py:180` | Must match Resend verified domain |
| `CLOUDINARY_CLOUD_NAME` | Cloudinary cloud name | `config/settings.py:139` | **Required** for persistent media; documented in `DEPLOYMENT.md` & `.env.example` |
| `CLOUDINARY_API_KEY` | Cloudinary API key | `config/settings.py:140` | Required together with Cloud Name & Secret |
| `CLOUDINARY_API_SECRET` | Cloudinary API secret | `config/settings.py:141` | Required; if any of the 3 is empty, `STORAGES` falls back to ephemeral local `FileSystemStorage` |

### 2.3 Supabase PostgreSQL Connection & Migration Safety
- **Runtime Connection (Port `6543` — Transaction Pooler)**:
  - `config/settings.py:98-99` automatically sets `DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True` for `postgresql` engines, which is required for PgBouncer transaction pooling.
  - Keep `CONN_MAX_AGE = 0` (Django default, currently unset) when using PgBouncer Transaction Pooler (`6543`), and enforce TLS with `?sslmode=require`.
- **Schema Migrations (Port `5432` — Session Pooler or Direct Connection)**:
  - DDL migrations and Django advisory/table locks can fail or hang on PgBouncer Transaction Mode (`6543`).
  - Run `python manage.py migrate` using Supabase's **Session Pooler (`:5432`)** or direct DB host (`db.<project-ref>.supabase.co:5432`) with `?sslmode=require`.
- **Pre-Migration Safety Checklist**:
  1. Verify locally that `makemigrations --check --dry-run` exits `0` (verified `No changes detected` after Phase 2 `stores/0004` migration).
  2. Take a manual Supabase backup / confirm Point-in-Time Recovery (PITR) or `pg_dump` snapshot before applying schema migrations.
  3. Inspect SQL with `python manage.py sqlmigrate stores 0004` and review for destructive drops or table locks.
  4. Obtain explicit Founder approval before running migrations against production Supabase.

### 2.4 Media Storage (Cloudinary) & Static Files (WhiteNoise)
- **Media (`STORAGES["default"]`)**:
  - `config/settings.py:143-165` switches `STORAGES["default"]` to `cloudinary_storage.storage.MediaCloudinaryStorage` whenever `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` are all set (otherwise falling back to `FileSystemStorage`).
  - All three `CLOUDINARY_*` env vars **must** be configured on Render before accepting seller/user image uploads; otherwise files write to Render's ephemeral filesystem and vanish on restart/redeploy.
- **Static Files (`STORAGES["staticfiles"]`)**:
  - `whitenoise.middleware.WhiteNoiseMiddleware` (`config/settings.py:70`) serves `STATIC_ROOT` (`staticfiles/`).
  - `config/settings.py:153-164` now configures `whitenoise.storage.CompressedStaticFilesStorage` in both Cloudinary-enabled and fallback `STORAGES` blocks (verified via `collectstatic --noinput --dry-run`: `164 static files copied`).

### 2.5 Email Setup (Resend)
1. In Resend Dashboard → **Domains** → verify a dedicated sending subdomain (e.g., `mail.azcloth.store`) via MX, SPF TXT, and DKIM TXT (`resend._domainkey.mail.azcloth.store`).
2. Add DMARC TXT record at `_dmarc.azcloth.store` (`v=DMARC1; p=none; rua=mailto:<monitored-mailbox>`).
3. Create an API key with **Sending access** only and set `RESEND_API_KEY` + `DEFAULT_FROM_EMAIL` on Render.
4. Note: `config/settings.py:173` sets `ANYMAIL["REQUESTS_TIMEOUT"] = 10` (seconds). On email send failure during registration, `api/auth_views.py:240-246` deletes the unverified user and returns HTTP `503`.

---

## 3. Frontend Deployment (Vercel)

### 3.1 Vercel Project Settings
- **Framework Preset**: Vite
- **Root Directory**: `frontend`
- **Install Command**: `npm ci` (prefer deterministic lockfile install over `npm install`)
- **Build Command**: `npm run build` (runs `vite build` → outputs to `frontend/dist`)
- **Output Directory**: `dist`
- **Routing & Headers (`frontend/vercel.json`)**:
  - Redirects `azcloth.vercel.app/*` and apex `azcloth.store/*` → `https://www.azcloth.store/$1` (`301` permanent).
  - Sets `X-Content-Type-Options: nosniff` and `Referrer-Policy: strict-origin-when-cross-origin` globally (`/(.*)`).
  - Adds `X-Robots-Tag: noindex, nofollow` to `/cart`, `/login`, `/register`, `/forgot-password`, `/store-register`, `/profile`, `/seller/:path*`, `/admin/:path*`.
  - Rewrites `/sitemap.xml` → `/api/sitemap` (`frontend/api/sitemap.js`, backed by `/api/sitemap-data/`).
  - Rewrites all other routes `/(.*)` → `/index.html` for React Router SPA routing.

### 3.2 Required Frontend Environment Variables (Vercel)

| Variable | Value | Scope | Reference |
| :--- | :--- | :--- | :--- |
| `VITE_API_URL` | `https://api.azcloth.store` | Production + Serverless Function (`sitemap.js`) | `frontend/src/*`, `frontend/api/sitemap.js:7` |
| `VITE_GOOGLE_CLIENT_ID` | `<client-id>.apps.googleusercontent.com` | Production (Build-time) | `frontend/src/App.tsx:34`, `frontend/.env.example:2` |

> [!NOTE]
> `VITE_*` variables are baked into the client bundle at build time (`vite build`), and `VITE_API_URL` is also read at runtime by the Vercel serverless function `frontend/api/sitemap.js:7`. Trigger a fresh Vercel deployment after changing any `VITE_*` variable.

---

## 4. DNS & Canonical Domain Configuration

Current code references canonical domain `https://www.azcloth.store` in `frontend/vercel.json:11`, `frontend/api/sitemap.js:9`, and `frontend/public/robots.txt:12`.

| Record | Host / Name | Target / Provider | Purpose |
| :--- | :--- | :--- | :--- |
| `A` | `@` (`azcloth.store`) | Vercel Apex IP (per Vercel Domains UI) | Apex domain |
| `CNAME` | `www` | `cname.vercel-dns.com` | Primary frontend (`www.azcloth.store`) — configure `@` → `www` redirect in Vercel |
| `CNAME` | `api` | `<render-service>.onrender.com` | Backend API (`api.azcloth.store`) |
| `MX` / `TXT` | `mail` (or chosen subdomain) | Resend DNS records | Outbound transactional email verification |
| `TXT` | `resend._domainkey.mail` | Resend DKIM key | DKIM signing |
| `TXT` | `_dmarc` | `v=DMARC1; p=none; rua=mailto:...` | DMARC monitoring |

> [!WARNING]
> Do **not** deploy Vercel Preview URLs (`*.vercel.app`) against production cookie auth without awareness: `SIMPLE_JWT['AUTH_COOKIE_SAMESITE']` is `'None'` (`Secure=True`), which modern browsers may block as third-party cookies on `*.vercel.app` → `api.azcloth.store`, whereas `www.azcloth.store` → `api.azcloth.store` shares the `azcloth.store` site boundary.

---

## 5. Pre-Deployment Verification Checklist (Local / Non-Destructive)

Always use a local SQLite override so live Supabase data is never touched:

```powershell
# PowerShell 5.1 — Backend deploy & migration checks (safe local SQLite)
$env:DEBUG = "False"
$env:SECRET_KEY = "dummy-check-only-key-not-real-0123456789abcdef-long-enough"
$env:DATABASE_URL = "sqlite:///db.sqlite3"
venv\Scripts\python.exe manage.py check --deploy
venv\Scripts\python.exe manage.py makemigrations --check --dry-run
venv\Scripts\python.exe manage.py collectstatic --noinput --dry-run

# Frontend verification
Set-Location frontend
npm run typecheck
npm run lint
npm run build
```

---

## 6. Backup, Recovery & Rollback Procedures

### 6.1 Database Backup & Recovery (Supabase)
- **Before every schema migration or bulk data operation**:
  - Verify automated daily Supabase backups (or PITR on Pro plan) and export an explicit logical dump (`pg_dump --format=custom --no-owner --no-acl`) using the **Direct / Session Pooler (`5432`)** connection string.
  - Store backup artifacts encrypted outside the Git repository (never commit `.sql` or `.dump` files).
- **Restore Procedure**:
  1. Put backend into maintenance or pause write endpoints if recovering from data corruption.
  2. Restore via Supabase Dashboard Backup/PITR or `pg_restore` into a staging database first to verify row counts and integrity.
  3. Obtain Founder sign-off before restoring production.

### 6.2 Application Rollback Procedures
- **Vercel (Frontend)**:
  1. Open Vercel Dashboard → **Deployments**.
  2. Locate the last known healthy production deployment and select **Promote to Production** (instant edge rollback, no rebuild required).
  3. Verify `https://www.azcloth.store/`, `/stores`, `/sitemap.xml`, and browser console/network requests to `api.azcloth.store`.
- **Render (Backend)**:
  1. Open Render Dashboard → **Events** / **Deploys** → click **Rollback** to the previous successful deploy (or revert the commit on `main` and redeploy).
  2. **Important**: If the failed release included a Django database migration, verify backward compatibility with the old code before rolling back code alone. If a schema change is incompatible, roll back the migration explicitly (`python manage.py migrate <app> <previous_migration>`) or restore from the pre-deploy DB backup with Founder approval.

---

## 7. Secret Hygiene & Credential Rotation Runbook

### 7.1 Secret Hygiene Rules
- Never commit `.env`, `.env_prod`, `.env_*`, `frontend/.env.local`, `*.sqlite3`, or `.dump` files.
- Always keep `.env.example` and `frontend/.env.example` synchronized with placeholder values only whenever new settings are introduced in `config/settings.py` or `frontend/src/`.
- Rotate `SECRET_KEY`, `RESEND_API_KEY`, `CLOUDINARY_API_SECRET`, and `DATABASE_URL` password immediately if any credential is ever exposed in logs, screenshots, or Git history.

### 7.2 Supabase Credential Rotation & Optional Git History Purge Runbook
Because a legacy scratch script (`test_db.py`) previously tracked in Git contained a plaintext Supabase PostgreSQL password (deleted from the working tree in Wave 1), treat the exposed Supabase database password as compromised until rotated:

1. **Rotate the Supabase Database Password (Founder-gated production action)**:
   - Log into the **Supabase Dashboard** → select the AzCloth project → **Project Settings → Database → Database Password → Reset database password**.
   - Generate a strong random password (32+ chars, URL-safe or properly percent-encoded in `DATABASE_URL`).
   - **Immediately update `DATABASE_URL`** in:
     - **Render Dashboard → Environment** (using Transaction Pooler port `6543` with `?sslmode=require`).
     - Any local non-committed `.env` / `.env_prod` files (if still used; prefer storing production credentials exclusively in Render/Vercel + a password manager).
   - Trigger a Render redeploy / restart and verify `/api/health/` returns `200 {"status": "ok", "database": "ok"}`.

2. **Check & Rotate Other Exposed Secrets (If Applicable)**:
   - Audit whether any other credentials (`SECRET_KEY`, `RESEND_API_KEY`, `CLOUDINARY_API_SECRET`) ever appeared in tracked files or logs; rotate them in Render / Resend / Cloudinary dashboards if uncertain.

3. **Optional Git History Purge (Only with Founder approval & coordinated team re-clone)**:
   - Removing `test_db.py` from `HEAD` prevents future checkouts from containing the file, **but the old password remains in Git commit history** unless rewritten.
   - Rotating the Supabase password in Step 1 invalidates the leaked credential immediately (the primary defense).
   - If you also want `test_db.py` scrubbed from Git history (e.g., before inviting external contributors or making a repo mirror):
     ```powershell
     # Coordinate with all collaborators first — rewriting history changes commit SHAs!
     # Install git-filter-repo (recommended over git filter-branch):
     pip install git-filter-repo
     # Run on a fresh mirror clone, inspect, then force-push with Founder approval:
     git filter-repo --path test_db.py --invert-paths
     ```
   - After force-pushing rewritten history, every collaborator must re-clone (or reset hard to the new `main`) so the purged commit is not re-pushed.
