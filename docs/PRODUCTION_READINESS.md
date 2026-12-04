# AzCloth Production Readiness Report

**Phase 1 Baseline Audit**: 2026-12-03  
**Wave 3B Re-Verification**: 2026-12-03  
**Auditor**: Agent 4 (`devops`)  
**Overall Verdict**: **`DEPLOYMENT_READY` (Local Repository & QA Gates Passed — Pending Founder Approval & External Production Actions)**

> [!NOTE]
> All findings and verification results below are grounded in direct inspection of repository files and non-destructive local runs against isolated SQLite (`$env:DATABASE_URL="sqlite:///db.sqlite3"`). Live Supabase, Render, Vercel, Resend, and Cloudinary dashboards were NOT touched.  
> **Unverified Item (Blocked by Permission Timeout in Phase 1)**: Extracting key names from local `.env`, `.env_prod`, and `frontend/.env.local` timed out waiting for command permission (60s), so local secret file key completeness remains **Unverified** and must be confirmed by the Founder directly in Render/Vercel dashboards.

---

## 1. Executive Summary & Go/No-Go Gate

### Resolved Locally (`DEPLOYMENT_READY` Pending Founder Gate)

| Category | Status | Verified Resolution |
| :--- | :--- | :--- |
| **Reverse Proxy / HTTPS** | **RESOLVED LOCALLY** | `config/settings.py:27-30` sets `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `USE_X_FORWARDED_HOST = True`, and `SECURE_REDIRECT_EXEMPT = [r'^api/health/?$', r'^$']` when `not DEBUG`. |
| **Secret Key Fail-Safe** | **RESOLVED LOCALLY** | `config/settings.py:17,20-21` raises `ImproperlyConfigured` when `not DEBUG` and `SECRET_KEY` is missing or `django-insecure-*` (verified: `manage.py check` exits `1` with `ImproperlyConfigured` under `DEBUG=False` + `django-insecure-test-key`). |
| **Migration Parity** | **RESOLVED LOCALLY** | `apps/stores/migrations/0004_storereport_resolved_by_storereport_reviewed_at_and_more.py` committed; `makemigrations --check --dry-run` exits `0` (`No changes detected`). *(Applying `0004` to production Supabase requires Founder approval.)* |
| **Health Check & Logging** | **RESOLVED LOCALLY** | Added `GET /api/health/` (`api/views.py:46-58`, runs `SELECT 1`, returns `200`/`503`) and structured `LOGGING` dict (`config/settings.py:168-192`) streaming `INFO`/`WARNING`/`ERROR` to console. |
| **Static Files (`WhiteNoise`)** | **RESOLVED LOCALLY** | `config/settings.py:153-164` sets `whitenoise.storage.CompressedStaticFilesStorage` in both Cloudinary and fallback `STORAGES` blocks; `collectstatic --noinput --dry-run` exits `0` (`164 static files copied`). |
| **Secret & Git Hygiene** | **RESOLVED LOCALLY** | Deleted `test_db.py` (`git rm`); untracked 3 `.playwright-mcp/` artifacts (`git rm -r --cached .playwright-mcp`); `.gitignore` now ignores `.env_prod`, `.env_*`, `*.sqlite3`, `.playwright-mcp/`. |
| **Env Schema & Docs Sync** | **RESOLVED LOCALLY** | `.env.example`, `frontend/.env.example`, `DEPLOYMENT.md`, and `docs/DEPLOYMENT_GUIDE.md` aligned (`CLOUDINARY_*`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_*`, `?sslmode=require`, port `5432` migrations vs `6543` runtime, `/api/health/`, Gunicorn flags, `VITE_GOOGLE_CLIENT_ID`). |
| **Frontend Build & QA Gate** | **QA_PASSED** | `App.tsx:35` removed hardcoded `GOOGLE_CLIENT_ID` fallback; `vercel.json` enforces `azcloth.store` → `www.azcloth.store` `301` + security headers; `@qa-security` verified `44/44` Django tests + `typecheck`/`lint`/`build` (`QA_PASSED`). |

### Remaining Founder-Gated External / Production Steps

| Gate | Owner | Required Action Before / During Go-Live |
| :--- | :--- | :--- |
| **1. Rotate Supabase DB Password (CRITICAL)** | Founder | Reset Supabase PostgreSQL password in Supabase Dashboard (because deleted `test_db.py` remains in Git history unless rewritten), update `DATABASE_URL` in Render (`?sslmode=require`), and decide on optional `git-filter-repo` history purge (`docs/DEPLOYMENT_GUIDE.md` §7.2). |
| **2. Render Environment Variables** | Founder | Set/verify `SECRET_KEY` (50+ random chars), `DEBUG=False`, `ALLOWED_HOSTS`, `DATABASE_URL` (`:6543?sslmode=require`), `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`, `RESEND_API_KEY`, `DEFAULT_FROM_EMAIL`, `GOOGLE_CLIENT_ID`, and `AUTH_COOKIE_SECURE`/`SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE`/`SECURE_SSL_REDIRECT`. |
| **3. Vercel Environment Variables & Assets** | Founder | Set/verify `VITE_API_URL=https://api.azcloth.store` and `VITE_GOOGLE_CLIENT_ID` (matching Render's `GOOGLE_CLIENT_ID`) in Vercel; trigger fresh production build. Add `logo-square.png` and `1200x630` `og-default.jpg` assets when ready. |
| **4. Production DB Backup & Migration `0004`** | Founder (approves) | Take Supabase snapshot/PITR verify, then run `python manage.py migrate --noinput` against Supabase **Session/Direct Pooler (port `5432`, `?sslmode=require`)** before or during Render deploy. |
| **5. Resend & DNS Verification** | Founder | Confirm Resend domain (`mail.azcloth.store` MX/SPF/DKIM + DMARC) is Verified; confirm Vercel `www.azcloth.store` + apex redirect (`azcloth.store` → `www`) and Render `api.azcloth.store` DNS CNAME/A records + Render Health Check Path `/api/health/`. |
| **6. Observability Tooling (Recommended)** | Founder | Approve adding Sentry (error tracking) and external uptime monitor (e.g., UptimeRobot on `www.azcloth.store`, `/sitemap.xml`, `api.azcloth.store/api/health/`) + verify local `.env`/`.env_prod` cleanup. |
| **7. Production Release Sign-Off** | Founder | Explicit Founder approval to merge/push and deploy backend (Render) + frontend (Vercel), followed by live smoke checks (OTP email, Cloudinary upload, guest WhatsApp flow, `/api/health/`, `/sitemap.xml`). |

---

## 2. Wave 3B Verification Command Results (Observed)

| Check | Command (Isolated Local SQLite) | Result | Exact Observed Output |
| :--- | :--- | :--- | :--- |
| **Django Deploy Check** | `$env:DATABASE_URL="sqlite:///db.sqlite3"; $env:DEBUG="False"; $env:ALLOWED_HOSTS="api.azcloth.store"; $env:SECRET_KEY="<58+ char dummy>"; venv\Scripts\python.exe manage.py check --deploy` | **PASS (Exit `0`)** | Stderr: `RESEND_API_KEY env var is not set — all email sends will fail.` Output: `System check identified no issues (0 silenced).` |
| **SECRET_KEY Fail-Fast Guard** | `$env:DATABASE_URL="sqlite:///db.sqlite3"; $env:DEBUG="False"; $env:SECRET_KEY="django-insecure-test-key"; venv\Scripts\python.exe manage.py check` | **PASS (Exit `1`, expected fail-fast)** | `django.core.exceptions.ImproperlyConfigured: SECRET_KEY must be set to a secure non-default value when DEBUG=False.` *(Note: in PowerShell, setting `$env:SECRET_KEY=""` unsets the OS env var so `environ` falls back to local `.env` if present; on Render where no `.env` exists, omitting `SECRET_KEY` triggers the `'django-insecure-development-key-only'` default and fails fast.)* |
| **Migration Parity Check** | `$env:DATABASE_URL="sqlite:///db.sqlite3"; venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | **PASS (Exit `0`)** | `No changes detected` |
| **Collectstatic Dry-Run** | `$env:DATABASE_URL="sqlite:///db.sqlite3"; venv\Scripts\python.exe manage.py collectstatic --noinput --dry-run` | **PASS (Exit `0`)** | `164 static files copied to 'C:\Users\Shocker\Projects\AzCloth_2\staticfiles'.` |
| **Git Hygiene Check** | `git ls-files \| Where-Object { $_ -match 'test_db\|playwright-mcp\|\.env' }` | **PASS (Exit `0`)** | Only `.env.example` and `frontend/.env.example` remain tracked; `test_db.py` and `.playwright-mcp/` removed from index. |
| **Full QA Suite (by `@qa-security`)** | `manage.py test --verbosity=2` + `frontend` `typecheck` / `lint` / `build` | **QA_PASSED** | Backend: `44/44` tests `OK` (`66.136s`); Frontend: `tsc -b --noEmit` (`0`), `oxlint` (`0 warnings, 0 errors` across 44 files), `vite build` (`1.50s`). |

---

## 3. Remaining Non-Blocking Backlog (P2 / Post-Launch Hardening)

1. **Pin Exact Dependency Versions (`requirements.txt:4,6-17`)**: 13 of 17 Python packages still lack version pins/upper bounds; pin tested versions after release stabilization to ensure reproducible Render builds.
2. **Gunicorn Worker & Memory Tuning**: Apply `--workers 2 --threads 2 --timeout 60 --access-logfile - --error-logfile -` on Render (documented in `DEPLOYMENT.md` & `docs/DEPLOYMENT_GUIDE.md`), sized to instance RAM (`pandas`/`openpyxl` imports).
3. **API Pagination & Sitemap Scaling (`config/settings.py`, `api/views.py`)**: `/api/sitemap-data/` now provides a lightweight payload (`stores`, `products`, `categories` with `published_count >= 4`), while public `/api/products/` and `/api/stores/` remain unpaginated until catalog scale warrants DRF pagination coordination with frontend.
4. **Redis Cache & Token Blacklist (`VULN-05`, `VULN-11`)**: `LocMemCache` OTP rate-limiting is per-worker under multi-worker Gunicorn, and `rest_framework_simplejwt.token_blacklist` is not yet enabled; plan Redis + blacklist as traffic grows.
5. **Sentry & External Uptime Monitoring**: Not yet installed in `requirements.txt` or `frontend/package.json`; add once Founder approves tooling/accounts.
6. **Non-JS Social Unfurling & Missing Raster Assets**: Vite SPA routes rely on client-side JS for per-product/store OG tags (`logo-square.png` and `og-default.jpg` are also not yet in `frontend/public/`); plan Vercel Edge Middleware/SSR meta-injection in a future phase.
