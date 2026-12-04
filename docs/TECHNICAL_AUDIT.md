# AzCloth — Technical Audit & Readiness Evaluation

> **Audit Basis:** Reflects the verified Phase 2 `QA_PASSED` repository state (`44/44` backend tests passing on isolated SQLite; `tsc --noEmit`, `oxlint` 0 warnings/0 errors, `vite build`, `manage.py check --deploy`, and `makemigrations --check --dry-run` all passing). External production actions requiring Founder execution/approval are explicitly marked.

---

## 1. Severity Classification

- **P0 (Critical):** Security vulnerabilities, data integrity risks, secret leaks, or production-breaking bugs.
- **P1 (Major):** Functional defects or UX gaps preventing reliable customer discovery/WhatsApp conversion or seller onboarding/management.
- **P2 (Important):** UX polish, performance, reliability, observability, and maintainability issues.
- **P3 (Enhancement):** Future product/engineering improvements.

---

## 2. P0 — Critical Findings & Resolution Status

| ID | Finding | Phase 2 Status | Evidence / Notes |
| :--- | :--- | :--- | :--- |
| **P0-1** | Hardcoded Supabase PostgreSQL credentials in tracked `test_db.py` | **Resolved Locally (External Action Required)** | `test_db.py` deleted from working tree. **Founder Gate:** Rotate Supabase DB password and optionally scrub git history. |
| **P0-2** | `.env_prod` not excluded by `.gitignore` | **Resolved Locally** | `.env_prod` added to `.gitignore` (`frontend/` & root hygiene verified). Ensure `.env_prod` is removed from local disk once mirrored in Render/Vercel. |
| **P0-3** | `SellerStoreView.patch` allowed `SUSPENDED` sellers to self-reactivate (`ACTIVE`) | **Resolved Locally (`QA_PASSED`)** | `api/seller_views.py:326-338` blocks `SUSPENDED`/`INVITED` stores (`403`) and restricts seller transitions to `ACTIVE`/`INACTIVE`; `Settings.tsx:200-215,388,403` displays suspension banner and hides toggle. Covered by `api/tests/test_security_and_api.py`. |
| **P0-4** | Missing `SECURE_PROXY_SSL_HEADER` with `SECURE_SSL_REDIRECT=True` behind Render proxy | **Resolved Locally (`QA_PASSED`)** | `config/settings.py:27-30` sets `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `USE_X_FORWARDED_HOST = True`, and `SECURE_REDIRECT_EXEMPT = [r'^api/health/?$', r'^$']`. |
| **P0-5** | Missing Django migration for `Store.STATUS_INACTIVE` | **Resolved Locally (`QA_PASSED`)** | Created `apps/stores/migrations/0004_storereport_resolved_by_storereport_reviewed_at_and_more.py`; `makemigrations --check --dry-run` passes. **Founder Gate:** Apply migration `0004` to Supabase (port `5432`) before/with deploy. |
| **P0-6** | Insecure default `SECRET_KEY` fallback when `DEBUG=False` | **Resolved Locally (`QA_PASSED`)** | `config/settings.py:20-21` raises `ImproperlyConfigured` if `DEBUG=False` and `SECRET_KEY` is empty or starts with `'django-insecure-'`. |
| **P0-7** | Test package collision (`api/tests.py` vs `api/tests/`) | **Resolved Locally (`QA_PASSED`)** | Deleted `api/tests.py`; `manage.py test --verbosity=2` discovers and runs all 44 tests. |
| **P0-8** | Cookie-JWT CSRF vulnerability (`SameSite='None'` + cookie auth without CSRF check) | **Resolved Locally (`QA_PASSED`)** | `apps/accounts/authentication.py:7-34` enforces Django `CSRFCheck` (`_enforce_csrf`) on unsafe requests authenticated via `access_token` cookie; `Bearer` header auth remains stateless. |
| **P0-9** | `GoogleLoginView` did not verify `email_verified` or `user.is_active` | **Resolved Locally (`QA_PASSED`)** | `api/auth_views.py:431-445` checks `idinfo.get('email_verified') is True`, enforces `user.is_active`, and marks `is_email_verified = True`. |
| **P0-10** | Stored XSS risk via `instagram_url` / `tiktok_url` | **Resolved Locally (`QA_PASSED`)** | `api/validators.py:38-53` (`validate_safe_url`), `api/seller_views.py:344-347`, `api/auth_views.py:499-500`, and `frontend/src/utils/url.ts:1-14` (`isSafeHttpUrl`) restrict URLs to `http://` / `https://`. |
| **P0-11** | `StoreRegisterView` invite race condition & non-atomic rollback | **Resolved Locally (`QA_PASSED`)** | `api/auth_views.py:503-560` uses `transaction.atomic()` + `StoreInvitation.objects.select_for_update()`. |

---

## 3. P1 — Major Functional & Conversion Findings (All Core Items Resolved Locally)

| ID | Finding | Phase 2 Status | Evidence |
| :--- | :--- | :--- | :--- |
| **P1-1** | Missing direct WhatsApp CTA on `ProductDetail.tsx` | **Resolved Locally (`QA_PASSED`)** | `SimpleStoreSerializer` (`api/serializers.py:9`) exposes `whatsapp_number`; `ProductDetail.tsx:164-189,599-617` renders a guest-accessible **WhatsApp ilə Əlaqə** button firing `track_whatsapp`. |
| **P1-2** | `ProductDetail` full-catalog fetch & `StoreFront` broken `?search=` filter | **Resolved Locally (`QA_PASSED`)** | `ProductDetail.tsx:59` fetches `/api/products/${slug}/`; `ProductViewSet` (`api/views.py:127-129`) supports `?store=`; `StoreFront.tsx:52-54` queries `/api/products/?store=${slug}`; both distinguish `404` vs `5xx`. |
| **P1-3** | `NewProduct.tsx` silent `DRAFT` trap & missing initial size/color | **Resolved Locally (`QA_PASSED`)** | `SellerProductCreateSerializer` (`api/serializers.py:131-145`) and `NewProduct.tsx:13-22,174-236,305` support `PUBLISHED`/`DRAFT` choice and initial `size`/`color` with price/stock validation. |
| **P1-4** | Non-responsive Seller Dashboard & Admin tables on mobile | **Resolved Locally (`QA_PASSED`)** | `SellerLayout.tsx` provides mobile drawer + desktop sidebar across all 5 seller pages; `admin/Dashboard.tsx:174` & `admin/Reports.tsx:164` wrap tables in `overflow-x-auto`; `ProductDetail`/`Cart` use responsive padding. |
| **P1-5** | Broken legacy Django template routes still mounted (`config/urls.py`) | **Resolved Locally (`QA_PASSED`)** | `config/urls.py:12-16` unmounts legacy routes and exposes `api_root_view` at `/`. |
| **P1-6** | `ProfileView` validation gaps & missing Forgot Password flow | **Partially Resolved (`QA_PASSED`)** | `api/auth_views.py:605-626` validates email format, uniqueness (`400`), and `validate_password`; `PasswordResetRequestView`/`ConfirmView` (`api/auth_views.py:631-743`) + `ForgotPassword.tsx` added. *(Remaining P2: changing email in `ProfileView` still skips OTP re-verification.)* |
| **P1-7** | Hidden reviews counted in ratings; 0-review products showed 5 stars | **Resolved Locally (`QA_PASSED`)** | `api/views.py:174`, `api/serializers.py:39-43,112-126`, and `api/seller_views.py:391-392` filter `STATUS_VISIBLE`; `ProductDetail.tsx:366` sets `filledStars = 0` when `review_count === 0`. |
| **P1-8** | `StoreReportCreateAPIView` 500 on missing store & incomplete admin moderation | **Resolved Locally (`QA_PASSED`)** | `api/views.py:223` uses `get_object_or_404`; `StoreReport` adds `status`/`reviewed_at`/`resolved_by` + `AdminStoreReportActionView` (`api/admin_views.py:205-228`); `ProductReportSerializer` exposes product/store names; `AdminReports.tsx` displays images & actions. |
| **P1-9** | Cart guest login wall, missing color in WhatsApp message, mobile Navbar role leak | **Resolved Locally (`QA_PASSED`)** | `Cart.tsx` allows guest carts and includes `variant.color` (`line 48`); `Navbar.tsx:13,72` gates Cart by `showCart`. |

---

## 4. P2 — Important Remaining Backlog & Resolved Hardening

### Resolved Locally in Phase 2
- **Upload & Import Hardening (`api/validators.py`, `api/views.py`, `api/seller_views.py`):** 5MB + JPG/PNG/WEBP + Pillow `verify()` validation on all image endpoints; Excel `bulk_import` adds 5MB / 1000-row limits, numeric sizes `36–48`, formula-prefix sanitization, NaN/negative checks, and safe generic error response.
- **UI & Bug Fixes:** `EditProduct.tsx:429` custom size `<select>` fixed and `getImageUrl()` applied; `AdminDashboard.tsx:206-209` `INACTIVE` badge fixed; `StoreFront.tsx:555` report CTA moved to `bottom-6 left-6`; `Home.tsx:44-83` 300ms search debounce + `AbortController`; `api/views.py:141-157` atomic `F()` analytics + 10s dedup; `config/settings.py:154,163` `CompressedStaticFilesStorage` + `LOGGING` + `/api/health/`; `App.tsx:35` removed hardcoded Google Client ID fallback; `Terms`/`Privacy`/`SellerTerms`/`Footer`/`About` placeholders and positioning fixed; `usePageTitle.ts` and `.playwright-mcp/` deleted.

### Remaining P2 Backlog (Confirmed Open)
1. **API Pagination:** `REST_FRAMEWORK` (`config/settings.py:240-247`) still has no `DEFAULT_PAGINATION_CLASS` / `PAGE_SIZE`. Safe while catalog is small, but must be added before scaling beyond ~100–200 products (requires updating `ProductDetail`/`CategoryPage`/`Home`/`Stores`/`Dashboard`, which already support `.results`).
2. **JWT Refresh & Blacklist Mechanics:** `config/settings.py:268` enables `ROTATE_REFRESH_TOKENS = True`, but `rest_framework_simplejwt.token_blacklist` is not installed, `api/urls.py:64` stock `TokenRefreshView` reads JSON body rather than the HttpOnly `refresh_token` cookie, and the frontend has no automatic 401 refresh interceptor.
3. **Profile Email Re-Verification:** `ProfileView.patch` (`api/auth_views.py:605-614`) validates uniqueness/format but does not trigger OTP re-verification when a user changes their email address.
4. **Cross-Worker Rate Limiting & `X-Forwarded-For` Trust:** OTP and analytics rate limiters (`api/auth_views.py`, `api/views.py`) use per-worker `LocMemCache` and read the leftmost `X-Forwarded-For` IP (acceptable for single-worker MVP, upgrade to Redis + trusted-hop proxy count when scaling Gunicorn workers).
5. **Bulk Import UX Gaps:** `bulk_import` (`api/seller_views.py:181-307`) still leaves imported products as `DRAFT` without images (ignoring `ImageURL`), and `Dashboard.tsx` has no downloadable sample `.xlsx` template.
6. **SEO & Social Preview Assets (`docs/SEO_STRATEGY.md`):** Client-rendered SPA tags are invisible to non-JS social link scrapers (WhatsApp/Telegram/Facebook) without Edge/SSR meta injection; `siteConfig.ogImage` (`site.ts:5`) is empty pending raster `og-default.jpg` (`1200x630`) and `logo-square.png` assets, and `siteConfig.links.instagram`/social handles remain blank pending Founder input.
7. **Observability & Dead Files:** No Sentry/APM error tracking wired yet; unused legacy files (`apps/reviews/`, `apps/reports/`, `apps/*/views.py`, `templates/`, `static/`, `bench.py`, `fix_urls.py`, `seed_db.py`, `update_titles.py`, `test_1000.xlsx`) remain in repo for optional cleanup.

---

## 5. P3 — Future Enhancements

1. **Multi-Store Switcher:** Expose a store selector in Seller Dashboard (`Store.owner` is already a `ForeignKey`, currently `.stores.first()`).
2. **Per-Product Analytics & Storefront WhatsApp Tracking:** Break down `views_count`, `whatsapp_clicks`, and CTR per product in `Statistics.tsx`, and track `StoreFront.tsx` direct WhatsApp link clicks.
3. **Catalog Filtering & Sorting:** Add price range, size, color, and sort order (`Ən yeni`, `Qiymət`) to `ProductViewSet` and `Home.tsx`/`CategoryPage.tsx`.
4. **Admin AuditLog Viewer & `Product.brand` UI:** Add `/admin/audit-logs` UI and expose `brand` editing in `NewProduct.tsx`/`EditProduct.tsx`.
5. **Bulk Import `ImageURL` Fetch / ZIP Media Support:** Allow optional safe `http/https` image ingestion during `bulk_import` with SSRF/size guards.

---

## 6. Readiness Evaluation (Post-Phase 2)

| Dimension | Phase 1 | Phase 2 (Local) | Summary |
| :--- | :--- | :--- | :--- |
| **Customer Discovery & Conversion** | `C+` | **A-** | Direct guest WhatsApp CTA on `ProductDetail`, guest `Cart` with colors, single-slug fetch, `?store=` isolation, `CategoryPage` landing pages, accurate visible-only ratings, debounced search, and mobile responsiveness. |
| **Seller Onboarding (`INVITED -> ACTIVE`) & Operations** | `C-` | **B+** | Atomic invite claim, suspension self-reactivation closed, `NewProduct` publish/variant support, mobile `SellerLayout`, hardened Excel bulk import (sizes `36–48`, formula sanitization), and full store profile fields. |
| **Production & Security Posture** | `D+` | **B** (`DEPLOYMENT_READY` locally; gated on Founder prod steps) | All P0 code blockers resolved (`QA_PASSED`), `44/44` tests passing. Blocked from live rollout only by **Founder-gated external tasks**: rotate Supabase DB password (`test_db.py` leak), verify/set Render & Vercel env vars (`SECRET_KEY`, `CLOUDINARY_*`, `RESEND_API_KEY`, `GOOGLE_CLIENT_ID`), run `stores` migration `0004` on Supabase (`5432`), and approve deployment. |
