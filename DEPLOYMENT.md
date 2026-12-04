# AzCloth Deployment Guide

This document outlines the configurations needed to deploy AzCloth to production using **Render (Backend)** and **Vercel (Frontend)**. For the full operational runbook, pre-deploy checks, backup/rollback procedures, and credential rotation guide, see [docs/PRODUCTION_READINESS.md](docs/PRODUCTION_READINESS.md) and [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md).

## 1. Backend (Render)
The backend is a Django + Django REST Framework application running behind Gunicorn, connected to Supabase PostgreSQL via the Transaction Pooler (port `6543`) at runtime and the Session/Direct Pooler (port `5432`) for migrations.

### Render Web Service Configuration
- **Environment**: Python
- **Root Directory**: `.` (Root of the repository)
- **Build Command**: `pip install -r requirements.txt && python manage.py collectstatic --noinput`
- **Pre-Deploy Command** *(recommended over chaining `migrate` inside Start Command)*: `python manage.py migrate --noinput` (run against port `5432` Session/Direct URL with `?sslmode=require` after backup and Founder approval)
- **Start Command** *(512 MB RAM plans)*: `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60 --access-logfile - --error-logfile -` *(Use `--workers 2 --threads 2` only on >= 1 GB RAM plans to avoid `pandas`/`openpyxl` OOM during concurrent Excel bulk imports.)*
- **Health Check Path**: `/api/health/`
- **Region**: Frankfurt (EU Central) or Ireland (EU West) to minimize latency to Supabase (`eu-west-1`).

### Required Environment Variables (Render)
Make sure to add these in the Render dashboard:
* `SECRET_KEY`: A secure random string (50+ characters; never leave unset when `DEBUG=False`).
* `DEBUG`: `False`
* `ALLOWED_HOSTS`: `api.azcloth.store,azcloth.store,www.azcloth.store,<service>.onrender.com`
* `DATABASE_URL`: Supabase Transaction Pooler URL with SSL:
  `postgres://postgres.[PROJECT-REF]:[PASSWORD]@aws-0-eu-west-1.pooler.supabase.com:6543/postgres?sslmode=require`
* `CORS_ALLOWED_ORIGINS`: `https://www.azcloth.store,https://azcloth.store`
* `CSRF_TRUSTED_ORIGINS`: `https://www.azcloth.store,https://azcloth.store`
* `AUTH_COOKIE_SECURE`: `True`
* `SESSION_COOKIE_SECURE`: `True`
* `CSRF_COOKIE_SECURE`: `True`
* `SECURE_SSL_REDIRECT`: `True` *(requires `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` in `config/settings.py`)*
* `SECURE_HSTS_SECONDS`: `31536000`
* `SECURE_HSTS_INCLUDE_SUBDOMAINS`: `True`
* `SECURE_HSTS_PRELOAD`: `True`
* `CLOUDINARY_CLOUD_NAME`: Your Cloudinary cloud name
* `CLOUDINARY_API_KEY`: Your Cloudinary API key
* `CLOUDINARY_API_SECRET`: Your Cloudinary API secret
* `GOOGLE_CLIENT_ID`: Your Google OAuth Client ID
* `RESEND_API_KEY`: Your Resend "Sending access" API key (see Email Setup below).
* `DEFAULT_FROM_EMAIL`: `noreply@mail.azcloth.store` (your verified Resend subdomain)

### Migrations (Supabase Port `5432` vs `6543`)
- **Runtime traffic (`DATABASE_URL` on Render)**: Uses Supabase **Transaction Pooler (port `6543`)** with `?sslmode=require` (`DISABLE_SERVER_SIDE_CURSORS = True` is enabled automatically in `config/settings.py`).
- **Schema migrations (`python manage.py migrate`)**: Do **not** run DDL migrations through PgBouncer Transaction Mode (`6543`), which can fail or hang on transactional DDL/locks. Run migrations against Supabase's **Session Pooler or Direct connection (port `5432`)** with `?sslmode=require`, via Render's Pre-Deploy Command or a Founder-approved manual migration after taking a DB backup.

### Email Setup (Resend)

Transactional email is sent via [Resend](https://resend.com) over HTTPS (port 443). SMTP is not used.

**Step-by-step:**

1. **Create a Resend account** at https://resend.com/signup.
2. **Verify your sending domain.**
   - Go to **Resend dashboard → Domains → Add Domain**.
   - Resend recommends verifying a subdomain (e.g. `mail.azcloth.store`) to protect deliverability of your root domain.
   - Add exactly the DNS records shown in the Resend dashboard (MX, SPF TXT, and DKIM TXT at `resend._domainkey.<your-subdomain>`).
   - Wait for domain status to show **Verified** before proceeding.
3. **Create an API key.**
   - Go to https://resend.com/api-keys → **Create API Key**.
   - Choose **"Sending access"** permission only (not full access).
4. **Set `RESEND_API_KEY` on Render.**
   - In the Render dashboard, go to your web service → **Environment** → add `RESEND_API_KEY = re_...`.
   - Also set `DEFAULT_FROM_EMAIL = noreply@mail.azcloth.store` (use the subdomain you verified).
5. **Deploy** (merge to `main` and push after Founder approval — Render auto-deploys).
6. **Verify:** Register a test account with a real email address. Check that the OTP arrives and that the sender shows as your verified domain.

**Optional: DMARC**
Add a TXT record `_dmarc.azcloth.store` with value `v=DMARC1; p=none; rua=mailto:YOUREMAIL@azcloth.store` using an address you actually read. Start with `p=none` (monitor only).

### Media Storage (Cloudinary Persistence)
Render provides an **ephemeral** local filesystem, so any file saved to local `media/` is lost on restart or redeploy.
`config/settings.py` automatically switches `STORAGES["default"]` to `cloudinary_storage.storage.MediaCloudinaryStorage` when `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET` are all set. All three `CLOUDINARY_*` environment variables **must** be configured on Render before accepting store or product image uploads.

---

## 2. Frontend (Vercel)
The frontend is a React application built with Vite and Tailwind CSS.

### Vercel Project Configuration
- **Framework Preset**: Vite
- **Root Directory**: `frontend`
- **Install Command**: `npm ci`
- **Build Command**: `npm run build`
- **Output Directory**: `dist`

### Required Environment Variables (Vercel)
* `VITE_API_URL`: `https://api.azcloth.store`
* `VITE_GOOGLE_CLIENT_ID`: Your Google OAuth Client ID (must match `GOOGLE_CLIENT_ID` on Render)

*(A `vercel.json` file is already included in the `frontend/` directory to handle SPA rewrites to `index.html`, `/sitemap.xml` -> `/api/sitemap`, `noindex` headers on private routes, and `azcloth.vercel.app` redirects.)*

---

## 3. Domain & DNS Configuration

We point the frontend to `www.azcloth.store` / `azcloth.store` and the backend to `api.azcloth.store`.

### Vercel (`azcloth.store` & `www.azcloth.store`)
In your Vercel project, add `www.azcloth.store` (primary) and `azcloth.store` (redirecting apex `azcloth.store` → `www.azcloth.store`):
* **Type:** `A`
* **Name:** `@` (Root)
* **Value:** *(Provided by Vercel, typically `76.76.21.21`)*

* **Type:** `CNAME`
* **Name:** `www`
* **Value:** `cname.vercel-dns.com`

### Render (`api.azcloth.store`)
In your Render web service, add the custom domain `api.azcloth.store`:
* **Type:** `CNAME`
* **Name:** `api`
* **Value:** *(Provided by Render, e.g., `your-app-name.onrender.com`)*
