# AzCloth — Final Controlled Production Release Audit

**Audit Date:** 2026-12-03  
**Program Authority:** Chief Orchestrator & Technical Program Director (synthesizing independent evidence from all 7 specialist agents: `qa-security`, `engineering`, `devops`, `product-architect`, `business-marketing`, `smm-content`, `seo-growth`)  
**Scope:** Independent adversarial code, security, infrastructure, business-model, SEO, brand, and operational release readiness audit  
**Target Environment:** Frontend `https://www.azcloth.store` (Vercel) · Backend `https://api.azcloth.store` (Render) · Database (Supabase PostgreSQL) · Media (Cloudinary) · Email (Resend)

> **Evidence Standard:** Every status below strictly distinguishes **`VERIFIED`** (confirmed by code inspection and/or local isolated command execution), **`NOT VERIFIED`** (external/live runtime not executed), **`BLOCKED`** (cannot proceed without external action), and **`REQUIRES FOUNDER APPROVAL`**. Zero secrets were read or printed; all Django checks ran strictly against isolated local SQLite.

---

## 1. Verified Fixes & Evidence

### 1.1 Automated Verification Baseline (Post-Final-Edit, Observed)

| Check | Exact Command / Scope | Result | Status |
| :--- | :--- | :--- | :--- |
| **Backend Automated Test Suite (`qa-security`)** | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test --verbosity=2` | **50/50 PASSED (`89.383s`, Exit 0)** (`19` email delivery + `31` security/API/lifecycle tests in `api/tests/test_security_and_api.py`) | **`VERIFIED`** *(Mocked external Resend/Google OAuth; SQLite)* |
| **Django System Check** | `$env:DATABASE_URL="sqlite:///db.sqlite3"; venv\Scripts\python.exe manage.py check` | **Exit 0 (`0 issues`)** | **`VERIFIED`** *(Original working tree only. In a fresh checkout — including Render builds — `check` and `check --deploy` report `staticfiles.W004` because the empty `static/` directory in `STATICFILES_DIRS` is not tracked by Git. Warning only; add `static/.gitkeep` or drop the entry.)* |
| **Migration Parity & Rollback (`devops`)** | `makemigrations --check --dry-run` + isolated temp SQLite `migrate` → `migrate stores 0003` → `migrate` | **Exit 0 (`No changes detected`; forward & rollback OK)** | **`VERIFIED`** *(Local SQLite; Supabase `NOT VERIFIED`)* |
| **Django Production Deploy Check (`qa-security`, `devops`)** | `DEBUG=False`, 58+ char dummy `SECRET_KEY`, `ALLOWED_HOSTS="api.azcloth.store"`, `manage.py check --deploy` | **Exit 0 (`0 issues (0 silenced)`)** | **`VERIFIED`** *(Dummy prod env)* |
| **`SECRET_KEY` Fail-Fast Guard (`devops`)** | `DEBUG=False`, `SECRET_KEY="django-insecure-test-key"`, `manage.py check` | **Exit 1 (`ImproperlyConfigured`)** | **`VERIFIED`** |
| **Staticfiles Collect Dry-Run (`devops`)** | `venv\Scripts\python.exe manage.py collectstatic --noinput --dry-run` | **Exit 0 (`164 static files`)** | **`VERIFIED`** |
| **Frontend TypeScript (`qa-security`)** | `npm --prefix frontend run typecheck` (`tsc -b --noEmit`) | **Exit 0 (`0 errors`)** | **`VERIFIED`** |
| **Frontend Linter (`qa-security`)** | `npm --prefix frontend run lint` (`oxlint`) | **Exit 0 (`0 warnings, 0 errors` across 44 files)** | **`VERIFIED`** |
| **Frontend Production Build (`qa-security`)** | `npm --prefix frontend run build` (`vite build`) | **Exit 0 (`1,925 modules`, `1.48s`)** | **`VERIFIED`** |
| **Git Secret & Ignore Hygiene (`devops`)** | `git check-ignore -v .env_prod`, `git check-ignore -v frontend/.env.local`, `Test-Path test_db.py` | `.env_prod` ignored (`.gitignore:46`), `frontend/.env.local` ignored, `test_db.py` deleted locally | **`VERIFIED`** *(Still in Git history commit `4d94f66`. These results reflect the original repo's uncommitted `.gitignore`; the committed `.gitignore` in the original and clean histories did **not** ignore `.env_prod`, `.worktrees/` or `.playwright-mcp/` — fixed by commit `90c51b8` on `phase2-restore`.)* |
| **Re-run on Clean History (`phase2-restore`, 2026-12-03)** | Fresh checkout of `AzCloth_2-clean` branch `phase2-restore`, no `.env`; `DATABASE_URL` local SQLite, `DEBUG=True`, throwaway `SECRET_KEY`; `npm ci` from lockfile | `manage.py test` **50/50 OK** (68s); `check` 1 warning (`W004`); `makemigrations --check` no changes; `collectstatic --dry-run` 164 files; `tsc` exit 0; `oxlint` exit 0; `vite build` exit 0 | **`VERIFIED`** *(Mocked externals; SQLite)* |

### 1.2 Verified Security, Infrastructure, Functional & SEO Fixes

| Category | Fix Implemented | Primary File Evidence | Automated / Code Verification | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Cookie-JWT CSRF & Stale Cookie Handling** | Unsafe cookie-auth requests enforce `CSRFCheck`; expired/invalid `access_token` cookies return `None` so `AllowAny` endpoints work while `Bearer <bad>` returns `401` | `apps/accounts/authentication.py:7-41` | `CookieJWTCSRFTests`, `Wave3AdversarialAndLifecycleTests` | **`VERIFIED`** |
| **Seller Suspension Enforcement** | `SUSPENDED`/`INVITED` stores blocked (`403`) on `SellerStoreView.patch` and product `create`/`patch`/`delete`/`bulk_import`; `Settings.tsx` displays `suspension_reason` | `api/seller_views.py:43-195,317-340`, `frontend/src/pages/seller/Settings.tsx:200-215` | `test_suspended_seller_cannot_self_reactivate`, `test_suspended_seller_blocked_from_product_mutations` | **`VERIFIED`** |
| **Google OAuth & Auth Validation** | `email_verified is True` & `is_active` enforced; `validate_password()` across register/store-register/profile/reset; `/forgot-password` OTP flow; domain-separated OTP hashes; `is_active` checked on OTP verify/reset | `api/auth_views.py:339-354,420-470,565-755`, `api/auth_serializers.py`, `frontend/src/pages/auth/ForgotPassword.tsx` | `AuthSecurityAndPasswordResetTests`, `Wave3AdversarialAndLifecycleTests` | **`VERIFIED`** |
| **Curated Onboarding (`INVITED -> ACTIVE`)** | `StoreRegisterView` uses `transaction.atomic()` + `select_for_update()`, keeps `Store.STATUS_INVITED` until `VerifyEmailView` confirms OTP, removes `STATUS_CLAIMED` from `Store.STATUS_CHOICES` | `api/auth_views.py:503-565,343-350`, `apps/stores/models.py:13-18`, `apps/stores/migrations/0004_*.py` | `StoreRegisterRollbackTests`, `test_store_register_rejects_javascript_url_and_prevents_reuse` | **`VERIFIED`** |
| **XSS & Safe URL Validation** | `validate_safe_url` (`http`/`https` only) on backend; `isSafeHttpUrl` in frontend; `StoreRegister.tsx` safe DRF error formatting | `api/validators.py:46-61`, `frontend/src/utils/url.ts:1-14`, `StoreFront.tsx:145-146`, `StoreRegister.tsx:193-210` | `test_seller_store_rejects_unsafe_urls`, `test_store_register_rejects_javascript_url_and_prevents_reuse` | **`VERIFIED`** |
| **Upload & Excel Hardening** | `validate_image_upload` checks 5 MB cap, ext, `img.format in {'JPEG','PNG','WEBP'}`, and `25_000_000` px cap across all 6 upload endpoints; `bulk_import` enforces 5 MB / 1,000 rows, positive price/stock, `36–48` numeric sizes, formula neutralization, generic 400 error; `partial_update` guards null/overlength fields | `api/validators.py:7-43`, `api/seller_views.py:118-299`, `api/views.py:175-245` | `UploadAndExcelSecurityTests`, `test_image_format_spoofing_and_null_partial_update_rejected` | **`VERIFIED`** |
| **Legacy Routes & Health / Proxy SSL** | Unmounted legacy `/`, `/accounts/`, `/seller/`, `/admin/`, `/reviews/`; added `GET /api/health/` (`SELECT 1`), `SECURE_PROXY_SSL_HEADER`, `USE_X_FORWARDED_HOST`, `SECRET_KEY` fail-fast, `LOGGING`, `CompressedStaticFilesStorage` | `config/urls.py:8-16`, `config/settings.py:17-35,143-204`, `api/views.py:46-58` | `HealthAndLegacyRouteTests`, `check --deploy`, `devops` fail-fast test | **`VERIFIED`** |
| **Discovery, WhatsApp CTA & Mobile Seller UI** | Guest **WhatsApp ilə Əlaqə** on `ProductDetail.tsx`, single-slug fetch (`404` vs `5xx`), `?store=` isolation on `StoreFront.tsx`, guest `Cart.tsx` + `variant.color`, `SellerLayout.tsx` mobile drawer, `NewProduct`/`EditProduct` fixes (status, custom/numeric sizes, `getImageUrl`, `res.ok`), `Dashboard.tsx` in-modal Excel error, `AdminDashboard`/`AdminReports`/`Invites` links + `StoreReport` workflow, `Contact.tsx` `?intent=seller` | `ProductDetail.tsx`, `StoreFront.tsx`, `Cart.tsx`, `SellerLayout.tsx`, `NewProduct.tsx`, `EditProduct.tsx`, `Dashboard.tsx`, `Contact.tsx`, `admin/*.tsx` | `typecheck` (0), `lint` (0), `build` (0), `E2E` API lifecycle tests | **`VERIFIED` locally** *(Live browser E2E `NOT VERIFIED`)* |
| **Technical SEO & Brand Assets** | `azcloth.store` → `www` `301`, `robots.txt`, `/category/:slug` + thin `noindex` + `/api/sitemap-data/` (`>=4` products), `Home.tsx` `?search=` support, `@graph` JSON-LD (`BreadcrumbList`, `Product`, `ClothingStore`, `CollectionPage`), `Stores.tsx` schema, `ProductCard` HTML5 fix, `logo-square.png` & `og-default.jpg` created, `favicon.svg` contrast backdrop, legal placeholders cleaned | `vercel.json`, `robots.txt`, `index.html`, `SEO.tsx`, `CategoryPage.tsx`, `Home.tsx`, `Stores.tsx`, `ProductCard.tsx`, `api/sitemap.js`, `frontend/public/{logo-square.png,og-default.jpg,favicon.svg}` | `seo-growth` & `smm-content` Wave 3 audits, `vite build` | **`VERIFIED` locally** *(Live GSC/Rich Results `NOT VERIFIED`)* |

---

## 2. Remaining Issues (P0 / P1 / P2)

### P0 — External / Pre-Release Release Blockers (Must Complete Before Go-Live)
1. **GitHub Remote History Still Contains Historical Commit `4d94f66` (`REQUIRES FOUNDER APPROVAL`):** PostgreSQL DB password rotation in Supabase, Render `DATABASE_URL` update (deploy succeeded), and local `.env` update are **reported complete by the Founder but `NOT VERIFIED`** (no dated evidence recorded); local clean history rewrite (`AzCloth_2-clean`) and zero-credential verification (**484 / 484** objects) are **`VERIFIED`**. `origin` on GitHub has **not** been force-pushed. The GitHub repository is **readable without credentials** (`VERIFIED` via anonymous `git ls-remote`) and exposes `refs/pull/1/head` and `refs/pull/2/head`, which contain `4d94f66` and **cannot be removed by force-push** — a GitHub Support request is required, and the old password must be treated as publicly disclosed.
2. **Unverified Live Production Environments & Unapplied Production Migration:** Live Render & Vercel environment variables (especially `SECRET_KEY`, `CLOUDINARY_*`, `RESEND_API_KEY`, `DEFAULT_FROM_EMAIL`, `GOOGLE_CLIENT_ID`, `VITE_API_URL`, `VITE_GOOGLE_CLIENT_ID`) remain **`NOT VERIFIED`** in the live dashboards (`DATABASE_URL` reported updated by Founder, `NOT VERIFIED`), and migration `stores/0004` has not yet been applied to production Supabase.

### P1 — Architectural / External Limits to Note
1. **Pure CSR SPA Social Previews (`P1` Architectural Limit):** While `/` now has `og-default.jpg`, per-product (`/product/:slug`) and per-store (`/store/:slug`) dynamic OG meta tags are hydrated client-side in `SEO.tsx`. Non-JS link unfurlers (WhatsApp, Telegram, Facebook) will see default site preview cards until a Phase 3 Vercel Edge Middleware / SSR meta-injector is added.
2. **Missing Official Social Handles & Google Analytics (`P1` External/Founder Input):** `siteConfig.links.{instagram,facebook,whatsapp}` and `contact.phone` are `""` in `frontend/src/config/site.ts:6-13`; no analytics script (GA4/Plausible/Vercel Analytics) is installed for tracking returning visitors (`MARKETING_STRATEGY.md`).

### P2 — Non-Blocking Technical & Polish Backlog
1. **`og-default.jpg` Rendered Text Diacritics (`P2`, `smm-content`):** `frontend/public/og-default.jpg` renders clean brand styling but uses ASCII text (`"Yerli Butiklar..."`) instead of Azerbaijani diacritics (`ə, ğ, ı, ç, ş`). Regenerate with a Unicode font before promotional social blasts.
2. **Unpinned `requirements.txt` Packages (`P2`, `devops`):** 13 of 17 Python packages lack upper/exact version pins (`requirements.txt:4,6-17`), risking unexpected upstream breaks on future Render rebuilds.
3. **JWT Revocation & Refresh Cookie Gap (`P2`, `VULN-05`, `qa-security`):** `token_blacklist` is disabled and stock `TokenRefreshView` does not read `refresh_token` cookies; `ACCESS_TOKEN_LIFETIME` is `12h`.
4. **Rate-Limit Cache & Account Hardening (`P2`, `qa-security`):** OTP throttling uses per-worker `LocMemCache` and leftmost `X-Forwarded-For`; `ResendOTPView` returns `404` vs `400` status distinction; `ProfileView.patch` updates `email` without requiring OTP re-verification; `GoogleLoginView` relies on `GOOGLE_CLIENT_ID` being non-empty in prod.
5. **Minor UX / Admin / Pagination Backlog (`P2`/`P3`):** No DRF `DEFAULT_PAGINATION_CLASS` yet (safe at launch catalog size, needed as SKUs grow); `AdminDashboard.tsx` lacks inline store suspend/activate controls; `StoreFront.tsx` store-level WhatsApp clicks aren't tracked in `Statistics.tsx`; `StoreRegister.tsx` does not mark `whatsapp_number` required; `Cart.tsx`/`Statistics.tsx` retain minor order wording (`"WhatsApp ilə Sifariş Et"`); `bulk_import` `ImageURL` fetching & sample `.xlsx` download remain P3.

---

## 3. Production Environment Checklist (Variable Names Only — Never Values)

### 3.1 Render Backend Web Service (`api.azcloth.store`)

| Variable Name | Expected Configuration / Rule | Code / Docs Verification | Live Dashboard Status |
| :--- | :--- | :--- | :--- |
| `SECRET_KEY` | 50+ char cryptographic random key (never `django-insecure-*`) | **`VERIFIED`** (`config/settings.py:17-21`) | **`NOT VERIFIED`** |
| `DEBUG` | `False` | **`VERIFIED`** (`config/settings.py:18`) | **`NOT VERIFIED`** |
| `ALLOWED_HOSTS` | `api.azcloth.store,azcloth.store,www.azcloth.store,<service>.onrender.com` | **`VERIFIED`** (`config/settings.py:23`) | **`NOT VERIFIED`** |
| `DATABASE_URL` | `postgres://postgres.<ref>:<NEW_ROTATED_PW>@aws-0-eu-west-1.pooler.supabase.com:6543/postgres?sslmode=require` | **`VERIFIED`** (`config/settings.py:100-106`) | **Founder-Reported Updated** *(Render deploy succeeded; `NOT VERIFIED`)* |
| `CORS_ALLOWED_ORIGINS` | `https://www.azcloth.store,https://azcloth.store` | **`VERIFIED`** (`config/settings.py:249`) | **`NOT VERIFIED`** |
| `CSRF_TRUSTED_ORIGINS` | `https://www.azcloth.store,https://azcloth.store` | **`VERIFIED`** (`config/settings.py:253`) | **`NOT VERIFIED`** |
| `SECURE_SSL_REDIRECT` | `True` (safe now that `SECURE_PROXY_SSL_HEADER` is set) | **`VERIFIED`** (`config/settings.py:27-30`) | **`NOT VERIFIED`** |
| `SECURE_HSTS_SECONDS` | `300` initially, then `31536000` | **`VERIFIED`** (`config/settings.py:31`) | **`NOT VERIFIED`** |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | `True` | **`VERIFIED`** (`config/settings.py:32`) | **`NOT VERIFIED`** |
| `SECURE_HSTS_PRELOAD` | `True` (or `False` until preload intended) | **`VERIFIED`** (`config/settings.py:33`) | **`NOT VERIFIED`** |
| `SESSION_COOKIE_SECURE` | `True` | **`VERIFIED`** (`config/settings.py:34`) | **`NOT VERIFIED`** |
| `CSRF_COOKIE_SECURE` | `True` | **`VERIFIED`** (`config/settings.py:35`) | **`NOT VERIFIED`** |
| `AUTH_COOKIE_SECURE` | `True` | **`VERIFIED`** (`config/settings.py:265`) | **`NOT VERIFIED`** |
| `CLOUDINARY_CLOUD_NAME` | Production Cloudinary cloud name (required for persistent media) | **`VERIFIED`** (`config/settings.py:139-156`) | **`NOT VERIFIED`** |
| `CLOUDINARY_API_KEY` | Production Cloudinary API key | **`VERIFIED`** (`config/settings.py:140-156`) | **`NOT VERIFIED`** |
| `CLOUDINARY_API_SECRET` | Production Cloudinary API secret | **`VERIFIED`** (`config/settings.py:141-156`) | **`NOT VERIFIED`** |
| `GOOGLE_CLIENT_ID` | Production Google OAuth Client ID (must match Vercel) | **`VERIFIED`** (`config/settings.py:271`) | **`NOT VERIFIED`** |
| `RESEND_API_KEY` | Resend "Sending access" key | **`VERIFIED`** (`config/settings.py:214-224`) | **`NOT VERIFIED`** |
| `DEFAULT_FROM_EMAIL` | Verified Resend sender (e.g., `noreply@mail.azcloth.store`) | **`VERIFIED`** (`config/settings.py:212`) | **`NOT VERIFIED`** |

*Render Runtime Settings (`DEPLOYMENT.md`):* Build `pip install -r requirements.txt && python manage.py collectstatic --noinput`; Start (512 MB RAM) `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60 --access-logfile - --error-logfile -`; Health Check Path `/api/health/`.

### 3.2 Vercel Frontend (`www.azcloth.store`)

| Variable Name | Expected Configuration / Rule | Code / Docs Verification | Live Dashboard Status |
| :--- | :--- | :--- | :--- |
| `VITE_API_URL` | `https://api.azcloth.store` (no trailing slash) | **`VERIFIED`** (`frontend/.env.example`) | **`NOT VERIFIED`** |
| `VITE_GOOGLE_CLIENT_ID` | Same OAuth Client ID as backend `GOOGLE_CLIENT_ID` | **`VERIFIED`** (`frontend/src/App.tsx:35`) | **`NOT VERIFIED`** |

---

## 4. PostgreSQL Credential Rotation & Git History Cleanup Procedure

### 4.1 Credential Scope Verification (`VERIFIED` in Repository)
- **PostgreSQL Database Password (`DATABASE_URL`):** **`VERIFIED USED & COMPROMISED`** — Django (`config/settings.py:100-106`, `psycopg2-binary`) connects directly to Supabase PostgreSQL via `DATABASE_URL`. This PostgreSQL password was historically committed in `test_db.py` (commit `4d94f66`) and **must be rotated (mandatory P0)**.
- **Supabase Project API Keys (`publishable` / `secret` / `service_role`):** **`VERIFIED NOT USED IN REPO`** — Codebase inspection across `config/*.py`, `api/*.py`, `apps/**/*.py`, `requirements.txt`, `.env.example`, `frontend/package.json`, `frontend/.env.example`, `frontend/src/**`, and `frontend/api/*.js` confirms **zero** Supabase SDKs or Supabase API keys are installed, configured, or referenced.
- **Separation Rule:** Do **not** assume Supabase `publishable` or `secret` API keys are compromised merely because the PostgreSQL database password was exposed in `test_db.py`. Only rotate a Supabase `secret` API key if there is **independent evidence** that specific key was exposed (for example, pasted into chat, logs, screenshots, or another untrusted channel).

### 4.2 Credential Rotation & Local Cleanup Status (`VERIFIED` Locally; Remote Push Pending Approval)
1. **PostgreSQL Database Password Rotation (Founder-Reported; `NOT VERIFIED`):**
   - Founder reported (not independently verified): Supabase PostgreSQL database password rotated, Render `DATABASE_URL` updated with URL-encoded new password, Render deployment succeeded, and local `.env` `DATABASE_URL` updated.
   - *(Conditional only:)* Do **not** assume Supabase `publishable` or `secret` API keys are compromised due to `test_db.py`; only rotate an API key if independently exposed.
2. **Local Repository Backup, Isolation & Rewrite (`VERIFIED` Across Swarm):**
   - **Original Working Tree (`c:\Users\Shocker\Projects\AzCloth_2`):** Untouched (`HEAD` = `e7b4edf6ce91747f03e2b0e38d4d4cf152bfca58` at audit time; **corrected:** commit `deb1377` (`.gitignore` `.worktrees/`) was added on top afterwards, so `HEAD` = `deb1377400feaad4eee1ccb298426fe091d3ee1f`, which neither the mirror nor the clean rewrite contains. **71** uncommitted/staged changes preserved, `test_db.py` deleted locally, `.env` / `.env_prod` / `frontend/.env.local` untouched and confirmed excluded by `git check-ignore -v`).
   - **Bare Mirror Backup (`c:\Users\Shocker\Projects\AzCloth_2-backup-2026-12-03.git`):** Created before rewrite; `git fsck --connectivity-only` exited `0`. Mirrors the local original (not GitHub) at `e7b4edf`; it still contains the leaked password — keep private/offline.
   - **Work-in-Progress Backup (`c:\Users\Shocker\Projects\AzCloth_2-wip-backup-2026-12-03`):** Patches, untracked-file archive and a `deb1377`-only bundle with `SHA256SUMS.txt`; excludes the `test_db.py` deletion diff (it would contain the password). Restore-tested byte-for-byte.
   - **Phase 2 Restored (`phase2-restore` in `AzCloth_2-clean`, `VERIFIED`):** `4698783` (deb1377 replay) → `90c51b8` (`.gitignore` hardening) → `4eac337` → `ec2e03b` (backend) → `9c12fd1` (frontend) → `4cbe418` (docs). 229/229 files match the original working tree; 0 leaked-password or `test_db.py` occurrences in any clean commit. Clean `main` (`fce41cf`) unchanged; no remote configured.
   - **Clean Rewritten Clone (`c:\Users\Shocker\Projects\AzCloth_2-clean`):** Rewrote all **40** commits across all **4** branches using `git-filter-repo --path test_db.py --invert-paths --force` in an isolated temporary venv (removed afterward), followed by `git reflog expire --expire=now --all` and `git gc --prune=now --aggressive`:
     - `main`: `e7b4edf6ce91747f03e2b0e38d4d4cf152bfca58` → `fce41cf85bd71e412fd188092518c9df253b253e`
     - `feat/seo-lite`: `74984a6b156fce8786c4df3132cfdcb8b3132456` → `0f0b7f80b15e8579c0cdb94aa42c505f033fba99`
     - `feat/whatsapp-contact`: `dcb600a8fee3be5447a6d02fea378e7f9dacbe89` → `c0132d9c375690391d5c86bf141e0f762f8fdf24`
     - `fix/email-delivery`: `224d57e80e39c9943c22a9c442968f1ea91ef931` → `dae85829ea97f3ec5cb876b00ee35797f04ad38d`
   - **Independent Zero-Credential & Tree Parity Verification (`qa-security` & `engineering` `VERIFIED`):**
     - `qa-security` scanned all **484 / 484** reachable objects (`40` commits, `196` trees, `248` blobs) in `AzCloth_2-clean`: **0** occurrences of `test_db.py`, **0** occurrences of the old password, **0** non-placeholder URIs, `git fsck --full` exited `0`, `0` dangling blobs, `0` reflog entries.
     - `engineering` verified bit-for-bit tree parity between original `HEAD` (`200` files) and rewritten `main` (`199` files): `ONLY_IN_ORIG=['test_db.py']`, `MISMATCHED_COUNT=0`.
   - **Branch Continuity (`product-architect` `VERIFIED`):** All 3 feature branches (`feat/seo-lite`, `feat/whatsapp-contact`, `fix/email-delivery`) are 100% merged into `main` (`git branch --no-merged main` is empty).
3. **Remaining Remote GitHub Cleanup Steps (`REQUIRES FOUNDER APPROVAL` — Not Executed):**
   - Phase 2 changes are already committed on `phase2-restore` (see above). With explicit Founder approval, run from `AzCloth_2-clean`. It has no remote and no remote-tracking refs, so a bare `--force-with-lease` has nothing to compare against; pin the expected remote SHA explicitly, and do **not** `git fetch` (that would pull the old history, including the leaked password, back into the clean repo):
     ```powershell
     git remote add origin https://github.com/asifpirimov/Azcloth.git
     # 1. Replace remote main with phase2-restore, only if remote main is still e7b4edf
     git push --force-with-lease=main:e7b4edf6ce91747f03e2b0e38d4d4cf152bfca58 origin phase2-restore:main
     # 2. Delete the 3 already-merged remote feature branches (so no old-SHA branch refs remain)
     git push origin --delete feat/seo-lite feat/whatsapp-contact fix/email-delivery
     ```
   - **Required (not optional):** request GitHub Support removal of `refs/pull/1/head` and `refs/pull/2/head` plus cached commit views. The repository is anonymously readable, so exposure is confirmed. Any other clones must be re-cloned, not pulled.

---

## 5. Production Migration & Rollback Plan

### 5.1 Audited Migration Scope (`apps/stores/migrations/0004_storereport_resolved_by_storereport_reviewed_at_and_more.py`)
- **Verified SQL (`sqlmigrate stores 0004`):**
  1. Adds nullable FK `resolved_by_id` to `stores_storereport` (`SET NULL` / `null=True`).
  2. Adds nullable datetime `reviewed_at` to `stores_storereport`.
  3. Adds `status` (`varchar(20)`, default `'OPEN'`) to `stores_storereport` (existing reports safely backfill to `'OPEN'`).
  4. Alters `Store.status` Django model choices (`STATUS_CLAIMED` removed from choices; no destructive column drop).
- **Pre-Check on Legacy Data:** Before running `migrate`, verify in Supabase SQL Editor whether any legacy `Store` rows have `status = 'CLAIMED'`:
  `SELECT id, name, slug, status FROM stores_store WHERE status = 'CLAIMED';` (if any exist from early testing, review/update intentionally before deploying).

### 5.2 Execution Steps (Requires Founder Approval)
1. **Backup First:** Trigger/verify a Supabase snapshot (`pg_dump` or Supabase Dashboard backup/PITR timestamp) before applying schema changes.
2. **Apply Migration via Port `5432` (Session Pooler / Direct Connection — NOT PgBouncer Transaction Port `6543`):**
   ```powershell
   $env:DATABASE_URL="postgres://postgres.<ref>:<NEW_PASSWORD>@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require"
   venv\Scripts\python.exe manage.py migrate --noinput
   ```
3. **Deploy Backend (Render) & Frontend (Vercel):** Merge/push verified branch → verify `GET https://api.azcloth.store/api/health/` returns `200 {"status": "ok", "database": "ok"}` → verify `https://www.azcloth.store/sitemap.xml` returns `200` XML.

### 5.3 Rollback Plan
1. **Application Rollback:**
   - **Render:** Click **Rollback** to the prior healthy deploy in the Render dashboard.
   - **Vercel:** Click **Instant Rollback** on the previous deployment in Vercel.
2. **Database Rollback (Verified Locally on Isolated SQLite):**
   - `stores/0004` is fully reversible without affecting existing `Store` rows:
     ```powershell
     $env:DATABASE_URL="postgres://postgres.<ref>:<NEW_PASSWORD>@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require"
     venv\Scripts\python.exe manage.py migrate stores 0003 --noinput
     ```
   - *(Note: rolling back drops `StoreReport.{status, reviewed_at, resolved_by}`; only run if rolling back application code to pre-Phase-2.)*

---

## 6. Manual End-to-End Test Cases (Post-Deploy Verification)

Run all 10 scenarios on staging or immediately after controlled production deploy (`NOT VERIFIED` live until executed):

### Customer E2E (`E2E-CUST-01` – `04`)
1. **`E2E-CUST-01` (Discovery, Search & Category):** Open `/` as guest → verify only `ACTIVE` stores' `PUBLISHED` products show; test `?search=don` URL and debounced search bar; click category pill → `/category/:slug` shows breadcrumbs and filtered products (`noindex` meta present if `<4` products).
2. **`E2E-CUST-02` (Product Detail & Direct Guest WhatsApp):** Open `/product/:slug` logged out → verify 0-review products show 0 filled stars; pick size & color → verify price & stock update; click **`WhatsApp ilə Əlaqə`** → confirm `track_whatsapp` increments and `wa.me` opens with product, size, color, price, and URL (no login, no checkout).
3. **`E2E-CUST-03` (Guest Cart & Storefront Isolation):** Hover product card → click **`Səbətə at`** (inline toast, no `alert()`); open `/cart` as guest → verify color shown and **`WhatsApp ilə Sifariş Et`** generates per-store `wa.me` text; open `/stores` → `/store/:slug` → verify only that store's products appear and report button does not overlap `FloatingWhatsApp`.
4. **`E2E-CUST-04` (Auth, OTP, Forgot Password, Reviews & Reports):** Register at `/register` → verify Resend OTP arrives (`OtpStep`) → logout → test `/forgot-password` → login with new password (and test Google Sign-In if `VITE_GOOGLE_CLIENT_ID` is set); submit/edit/delete a product review with image (Cloudinary URL persists across reload); submit product & store reports with evidence images.

### Seller E2E (`E2E-SELL-01` – `04`)
5. **`E2E-SELL-01` (Curated `INVITED -> ACTIVE` Onboarding):** Open `/store-register` without token → verify **`Etibarsız Link`**; open with admin invite token → verify store stays hidden (`INVITED`) before OTP confirmation → enter Resend OTP → store becomes `ACTIVE` and invite token cannot be reused.
6. **`E2E-SELL-02` (Mobile Panel, Create & Edit Product):** On `375px` mobile viewport, open `SellerLayout` drawer → `/seller/products/new` → publish with size/color + image → verify live on `/store/:slug`; edit on `/seller/products/:id/edit` with numeric size (`38`/`40`) and custom size input → verify Cloudinary image persists.
7. **`E2E-SELL-03` (Excel Bulk Import):** In `/seller/dashboard` → **`Excel İlə Yüklə`**, test intentional bad `.xlsx` (negative price) → verify error displays *inside* the modal; upload valid `.xlsx` (letter + numeric sizes `38`/`40`) → verify products created cleanly without full page reload.
8. **`E2E-SELL-04` (Settings, Deactivate & Stats):** Update WhatsApp, phone, address, Instagram, TikTok, theme, logo/cover → verify on `/store/:slug`; toggle `Deaktiv Et` (`INACTIVE`) → hidden publicly → `Aktiv Et` → restored; verify `/seller/statistics` counts match `views_count` & `whatsapp_clicks`.

### Admin E2E (`E2E-ADM-01` – `02`)
9. **`E2E-ADM-01` (Dashboard & Invite Generation):** Login as `ADMIN` → `/admin` → verify store badges (`Aktiv`, `Dondurulub`, `Dəvət edilib`, `Deaktiv`) and nav links to `/admin/invites` & `/admin/reports`; create invite → copy `/store-register?token=...`.
10. **`E2E-ADM-02` (Moderation & Suspension Enforcement):** On `/admin/reports`, verify evidence thumbnails & product links, transition store/product reports (`UNDER_REVIEW` → `RESOLVED`); click **`Dondur`** with reason → verify seller sees red suspension banner in `/seller/settings` and cannot reactivate or mutate products; reactivate store as admin; hide/delete a review on `/product/:slug` and verify `avg_rating`/`review_count` recalculate.

---

## 7. SEO, Brand & Seller Onboarding Readiness

| Domain | Verified Ready (`VERIFIED`) | Gaps / Blocked / Pending Approval |
| :--- | :--- | :--- |
| **Technical SEO** | `301` apex → `www`, `robots.txt`, `X-Robots-Tag`, `/api/sitemap-data/` (`>=4` categories + `<lastmod>` + `503`), `/category/:slug` w/ thin `noindex`, `?search=` support, `@graph` JSON-LD (`Organization`, `WebSite`, `Product`, `ClothingStore`, `BreadcrumbList`, `CollectionPage`), `logo-square.png` & `og-default.jpg` present, valid card `<Link>`s | **P1 Limit:** Pure CSR SPA serves static `/` OG tags to WhatsApp/non-JS bots for `/product/:slug` & `/store/:slug`. **Live Pending:** GSC/Bing submission, Rich Results validation, `siteConfig.links` social URLs. |
| **Brand & SMM** | Curated boutique positioning aligned across `Home`, `Footer`, `About`; `/contact?intent=seller` curated invite banner; `info@azcloth.store` & WhatsApp [AzCloth WhatsApp nömrəsi - hələ təyin edilməyib]; `favicon.svg` dark backdrop; legal `[...]` brackets cleaned; 30-day 2-person copy bank ready | **P2:** Regenerate `og-default.jpg` with full Azerbaijani diacritics (`ə, ğ, ı, ç, ş`). **Blocked/Approval:** Confirm official Instagram handle (`@azcloth.store` recommended to avoid **AZCloth Factory** `@azclothfactory` collision), supply `siteConfig.links`, legal counsel review, and approve SMM calendar before posting. |
| **Seller Onboarding (2-Person Ops)** | End-to-end `INVITED -> ACTIVE` invite/OTP flow, mobile `SellerLayout`, guest direct WhatsApp CTA on `ProductDetail`, numeric + letter sizes in `NewProduct`/`EditProduct`/`bulk_import`, in-modal Excel error feedback, `SELLER_ONBOARDING.md` lead tracker & QA checklist | **Not Verified Live:** Live Resend OTP inbox/spam placement & Cloudinary upload latency. **Approval Required:** Pricing model (`0 AZN` Founding Partner pilot → Hybrid Boost/Pro), pilot budget (`0–30` vs `120–200 AZN/mo`), Finance monthly infra cost baseline, and outreach approval before contacting any stores. |

---

## 8. Exact Founder Approvals Required Before Release

1. **Evidence Rotation, then Approve Remote GitHub Cleanup (`P0`):** Record dated evidence of the PostgreSQL password rotation (currently Founder-reported, `NOT VERIFIED`). Phase 2 changes are already committed on `phase2-restore` in `AzCloth_2-clean` (verified clean, 50/50 tests). Authorize the pinned-lease push of `phase2-restore` to remote `main`, deletion of the 3 merged remote feature branches, and the GitHub Support request for PR `#1`/`#2` refs (§4.2).
2. **Verify & Authorize Live Production Env Vars (`P0` Blocker):** Confirm remaining Render variables (`SECRET_KEY`, `CLOUDINARY_*`, `RESEND_API_KEY`, `DEFAULT_FROM_EMAIL`, `GOOGLE_CLIENT_ID`, etc. — `DATABASE_URL` reported updated by Founder) and 2 Vercel variables (`VITE_API_URL`, `VITE_GOOGLE_CLIENT_ID`), confirm Resend domain verification, and account for/remove local `.env_prod` once all settings are confirmed in Render/Vercel.
3. **Approve Production DB Backup, Migration `stores/0004` & Deploy (`P0` Blocker):** Authorize Supabase snapshot, running `migrate` on port `5432`, deploying Phase 2 backend (Render) + frontend (Vercel), and executing Section 6 live smoke tests.
4. **Optional Pre-Launch / Day-1 Decisions (`P1`/`P2`):**
   - Approve Sentry free-tier + UptimeRobot monitoring setup.
   - Confirm official Instagram handle (avoiding `@azclothfactory` collision) & legal entity wording (`Terms`/`Privacy`/`SellerTerms`).
   - Approve monetization tier, pilot budget gate, and outreach/SMM templates before any external business contact or social posting.

---

## 9. Final Release Verdict

### **Verdict: `NOT READY` *(for immediate unattended production deployment — Locally `QA_PASSED` on original and on clean `phase2-restore`, clean history verified locally, PostgreSQL password rotation Founder-reported but not evidenced; gated on rotation evidence, remote GitHub push + GitHub Support PR-ref removal, live Render/Vercel env audit, `stores/0004` migration, and live E2E smoke tests)***

**Evidence Basis:**
- **Codebase, Local QA & Clean Git History (`VERIFIED`):** Every discovered local P0/P1 code, security, API contract, seller workflow, and technical SEO defect is fixed and independently verified (**50/50** backend tests, `0` Django system/deploy/migration errors (`W004` warning in fresh checkouts only), `0` TypeScript errors, `0` oxlint warnings, clean `vite build`, reversible `stores/0004` migration tested on isolated SQLite; re-run on clean `phase2-restore` with the same results). Founder reported Supabase PostgreSQL password rotation + Render `DATABASE_URL` deploy + local `.env` update (`NOT VERIFIED`), and `AzCloth_2-clean` passed full 484-object zero-credential verification and bit-for-bit tree parity.
- **Why Not `READY` Today:** Production readiness for Phase 2 cannot be declared until (1) the remaining Render/Vercel env vars (`CLOUDINARY_*`, `RESEND_API_KEY`, `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `VITE_*`) are verified, (2) password rotation is evidenced and the Phase 2 code (already committed on clean `phase2-restore`) is approved for push/deploy, with the GitHub Support PR-ref request filed, (3) migration `stores/0004` is applied on Supabase (port `5432` after backup), and (4) live Resend/Cloudinary/Google OAuth/browser E2E smoke tests are executed against production/staging.
- **Path to `READY FOR CONTROLLED RELEASE`:** Completing **Founder Approvals 1 → 3** immediately clears all blockers for controlled beta onboarding.
