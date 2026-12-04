# AzCloth Security & Reliability Audit (Phase 1 Baseline)

**Auditor:** Agent 3 — QA, Security & Reliability (`qa-security`, independent from `engineering`)  
**Repository:** `c:\Users\Shocker\Projects\AzCloth_2`  
**Audit Date:** 2026-12-03  
**Phase:** Phase 1 (Read-Only Static Audit & Isolated Local Test Baseline)

---

## 1. Executive Summary

This audit evaluates the AzCloth backend (`config/`, `api/`, `apps/`, `templates/`) and frontend (`frontend/src/`, `frontend/api/sitemap.js`, `frontend/vercel.json`) against application security, authorization, data integrity, and reliability controls.

- **Confirmed Vulnerabilities:** 15 findings (3 Critical, 6 High, 5 Medium, 1 Low) backed by exact file paths and line numbers.
- **Confirmed Reliability & QA Defects:** 11 defects causing unhandled HTTP 500 crashes, broken/shadowed test discovery, or cross-store catalog pollution.
- **Theoretical Risks & Hardening Gaps:** 6 architectural/operational risks requiring environment verification or defense-in-depth hardening.
- **Baseline Test Suite Health:** `manage.py test` fails globally with `ImportError` due to `api/tests.py` shadowing `api/tests/`. All 7 `apps/*/tests.py` files are empty placeholders (0 tests). Running `api.tests.test_email_delivery` directly against isolated SQLite passes 19/19 mocked unit/integration tests.

---

## 2. Audit Coverage Boundaries & Constraints

To ensure strict evidentiary accuracy, the following boundaries apply to this report:

1. **Inspected:**
   - Backend config & routing: `config/settings.py`, `config/urls.py`, `.gitignore`, `requirements.txt`.
   - REST API: `api/urls.py`, `api/auth_views.py`, `api/auth_serializers.py`, `api/views.py`, `api/seller_views.py`, `api/admin_views.py`, `api/serializers.py`, `api/tests.py`, `api/tests/test_email_delivery.py`.
   - Django apps & models: `apps/accounts/{authentication.py,models.py,urls.py,views.py,forms.py,tests.py}`, `apps/stores/{models.py,tests.py}`, `apps/products/{models.py,tests.py}`, `apps/seller/{urls.py,views.py,forms.py,tests.py}`, `apps/administration/{urls.py,views.py,tests.py}`, `apps/reviews/{urls.py,views.py,models.py,tests.py}`, `apps/reports/{models.py,views.py,tests.py}`, `apps/marketplace/{urls.py,views.py,tests.py}`, `apps/common/{models.py,tests.py}`, `templates/marketplace/cart.html`.
   - Frontend: `frontend/package.json`, `frontend/vercel.json`, `frontend/index.html`, `frontend/api/sitemap.js`, `frontend/src/App.tsx`, `frontend/src/config/site.ts`, `frontend/src/context/{AuthContext.tsx,CartContext.tsx}`, `frontend/src/components/{Navbar.tsx,ProductCard.tsx,OtpStep.tsx,SEO.tsx}`, `frontend/src/pages/{Home.tsx,Stores.tsx,StoreFront.tsx,ProductDetail.tsx,Cart.tsx,Profile.tsx}`, `frontend/src/pages/auth/{Login.tsx,Register.tsx,StoreRegister.tsx}`, `frontend/src/pages/seller/{Dashboard.tsx,NewProduct.tsx,EditProduct.tsx,Settings.tsx,Statistics.tsx}`, `frontend/src/pages/admin/{Dashboard.tsx,Invites.tsx,Reports.tsx}`.
2. **Executed Locally (Isolated SQLite & Static Lint):**
   - `manage.py test --verbosity=2` (reproduced `ImportError` shadowing).
   - `manage.py test apps --verbosity=2` (0 tests).
   - `manage.py test api.tests.test_email_delivery --verbosity=2` (19/19 passed).
   - `manage.py check --deploy` (5 settings warnings under local `DEBUG=True`).
   - `frontend` `npm run lint` (`oxlint`: 0 errors, 22 warnings across 40 files).
3. **NOT Inspected / Out of Scope in Phase 1:**
   - Secret files (`.env`, `.env_prod`, `frontend/.env.local`) — strictly off-limits per governance rules.
   - Live production infrastructure: Render runtime env vars/headers, Vercel runtime env vars/headers, live Supabase PostgreSQL schema/RLS/pooler, live Resend/Cloudinary/Google OAuth integration tests, and dynamic browser DAST/Playwright execution.
   - Static legal/informational TSX pages (`About.tsx`, `Contact.tsx`, `Terms.tsx`, `Privacy.tsx`, `SellerTerms.tsx`, `NotFound.tsx`) and `templates/` HTML files other than `templates/marketplace/cart.html` (though a `Select-String` sink scan covered all `templates/` and `frontend/src/`).

---

## 3. Confirmed Vulnerabilities

### [VULN-01] Critical — Cross-Site Request Forgery (CSRF) Across All Cookie-Authenticated API Endpoints
- **Location:** `config/settings.py:186-193, 211-213`; `apps/accounts/authentication.py:4-19`
- **Mechanism:**
  - `CookieJWTAuthentication.authenticate()` (`apps/accounts/authentication.py:14-17`) authenticates requests using the `access_token` cookie (`AUTH_COOKIE`).
  - `config/settings.py:213` sets `AUTH_COOKIE_SAMESITE = 'None'` whenever `DEBUG` is `False` (production), causing browsers to attach `access_token` automatically on cross-site requests.
  - DRF wraps `APIView.dispatch()` with `@csrf_exempt`, and `CookieJWTAuthentication` inherits from `JWTAuthentication` (not `SessionAuthentication`), so `CsrfViewMiddleware` never enforces CSRF tokens on `/api/*` endpoints.
  - `REST_FRAMEWORK` (`config/settings.py:186-193`) leaves `DEFAULT_PARSER_CLASSES` at DRF's default (`JSONParser`, `FormParser`, `MultiPartParser`), allowing cross-origin HTML `<form method="POST" enctype="multipart/form-data">` or `application/x-www-form-urlencoded` submissions without CORS preflight.
- **Impact:** An attacker's webpage can silently trigger authenticated state-changing actions (admin store suspension/invite creation, seller product creation/modification, profile/password changes, review deletion) on behalf of any logged-in buyer, seller, or admin.
- **Remediation:** Enforce double-submit or DRF `SessionAuthentication`-style CSRF checks whenever authentication comes from cookies rather than the `Authorization` header, OR stop using cookie-carried JWTs if `Authorization: Bearer` is used (prefer HttpOnly cookie + CSRF token header and remove `localStorage` JWTs).

### [VULN-02] Critical — Seller Self-Reactivation Bypass of Admin Store Suspension
- **Location:** `api/seller_views.py:219-235` (`SellerStoreView.patch`)
- **Mechanism:**
  ```python
  status_update = request.data.get('status')
  if status_update:
      if status_update in ['INACTIVE', 'SUSPENDED']:
          store.status = 'INACTIVE'
          store.save()
          ...
      elif status_update == 'ACTIVE':
          store.status = 'ACTIVE'
          store.save()
  ```
  There is no check verifying that `store.status != Store.STATUS_SUSPENDED` before allowing `ACTIVE`.
- **Impact:** A seller suspended by an admin for fraud/policy violation (`AdminStoreStatusToggleView` in `api/admin_views.py:79-87`) can call `PATCH /api/seller/store/` with `{"status": "ACTIVE"}` and immediately restore their store and all published products to the public marketplace.
- **Remediation:** Block status changes in `SellerStoreView.patch` whenever `store.status in [Store.STATUS_SUSPENDED, Store.STATUS_INVITED, Store.STATUS_CLAIMED]`; only allow sellers to toggle between `ACTIVE` and `INACTIVE`.

### [VULN-03] Critical — Google OAuth Account Takeover Risk via Unchecked `email_verified` Claim
- **Location:** `api/auth_views.py:372-410` (`GoogleLoginView.post`)
- **Mechanism:**
  - Lines `382-385` verify the Google ID token (`id_token.verify_oauth2_token`) and immediately resolve `User.objects.filter(email=email).first()` without verifying `idinfo.get('email_verified') is True` or checking `user.is_active`.
  - If an existing AzCloth user (including `SELLER` or `ADMIN`) has an email hosted on a domain/workspace where Google allows unverified ID tokens or unverified email claims, or an account was deactivated (`is_active=False`), `GoogleLoginView` issues valid access/refresh JWTs for that account.
- **Impact:** Potential authentication bypass / account takeover of existing buyer, seller, or admin accounts if `email_verified` is `False` in the Google token payload.
- **Remediation:** Require `if not idinfo.get('email_verified'): return Response({'error': '...'}, status=400)`, check `user.is_active`, normalize email lookup (`iexact`), and restrict/require explicit linking before auto-logging into privileged (`ADMIN`/`SELLER`) accounts.

### [VULN-04] High — Stored XSS via Unvalidated `instagram_url` in Store Registration & Settings
- **Location:** `api/seller_views.py:243-244, 253`; `api/auth_views.py:452, 457, 460`; `frontend/src/pages/StoreFront.tsx:122, 169, 219, 270`
- **Mechanism:**
  - `Store.instagram_url` (`apps/stores/models.py:42`) is a `URLField`, whose `URLValidator` only runs on `ModelForm`/`ModelSerializer`/`full_clean()`, **not** on `Model.save()`.
  - Both `StoreRegisterView.create` (`api/auth_views.py:452-460`) and `SellerStoreView.patch` (`api/seller_views.py:243-253`) assign `request.data['instagram_url']` directly onto `store.instagram_url` and call `store.save()`.
  - `StoreFront.tsx` renders `<a href={store.instagram_url} target="_blank" rel="noreferrer">` directly in all 4 themes without checking the URL scheme.
- **Impact:** A malicious seller can store `javascript:...` in `instagram_url`; any shopper clicking the Instagram link on the public storefront executes arbitrary JavaScript in the `www.azcloth.store` origin (giving access to `localStorage.getItem('azcloth_token')`!).
- **Remediation:** Validate `instagram_url` (and `tiktok_url`) on backend serializers/views to allow only `https://` / `http://` schemes (ideally `instagram.com` domain check), and sanitize `href` on the frontend to reject non-`http(s)` protocols.

### [VULN-05] High — JWT Access Token Stored in `localStorage` + Long-Lived Unrevocable 7-Day Tokens
- **Location:** `frontend/src/context/AuthContext.tsx:21, 34`; `config/settings.py:207-214`; `api/auth_views.py:199-206, 303-305, 404-406`
- **Mechanism:**
  - Backend returns raw `access` and `refresh` tokens in JSON responses (`VerifyEmailView`, `GoogleLoginView`, `CustomTokenObtainPairView`), and `AuthContext.login()` stores `data.access` in `localStorage` (`azcloth_token`).
  - `ACCESS_TOKEN_LIFETIME` is `timedelta(days=7)` (`config/settings.py:207`) and `ROTATE_REFRESH_TOKENS` is `False` (`config/settings.py:214`), with no `rest_framework_simplejwt.token_blacklist` configured.
  - `LogoutView` (`api/auth_views.py:199-206`) does not revoke tokens and calls `delete_cookie(...)` without `samesite`/`secure` flags; frontend `logout()` (`AuthContext.tsx:26-28`) omits `credentials: 'include'`, leaving cookies intact in the browser.
- **Impact:** Any XSS (such as VULN-04 or VULN-15) allows theft of a 7-day unrevocable token; logging out does not invalidate stolen tokens or reliably clear cookies.
- **Remediation:** Shorten `ACCESS_TOKEN_LIFETIME` (e.g., 15–30 min), enable `token_blacklist` + `ROTATE_REFRESH_TOKENS=True`, implement `/api/auth/refresh/` cookie support + frontend silent refresh, remove tokens from `localStorage` (relying on HttpOnly cookies + CSRF token), and pass matching `samesite`/`secure` to `delete_cookie` with `credentials: 'include'`.

### [VULN-06] High — Unbounded & Unvalidated File Uploads on Public-Facing Review & Report Endpoints (and Store Logo/Cover)
- **Location:** `api/views.py:96-98` (`ProductReviewListCreateAPIView`), `119-121` (`StoreReportCreateAPIView`), `139-141` (`ProductReportCreateAPIView`); `api/seller_views.py:248-252` (`SellerStoreView.patch`)
- **Mechanism:**
  - All three buyer endpoints iterate `self.request.FILES.getlist('images')` and pass raw uploaded files straight to `Model.objects.create(..., image=img)` without using a DRF `ImageField` serializer, `full_clean()`, file size limits, file count limits, extension allowlists, or Pillow verification.
  - `SellerStoreView.patch` (`api/seller_views.py:248-252`) likewise assigns `request.FILES['logo']` and `request.FILES['cover_image']` directly to `store` without size or Pillow validation.
  - (By contrast, `SellerProductViewSet` checks `> 5MB`, though `partial_update` lines `57-61, 111-115` and `perform_create` lines `36-40` also bypass serializer `ImageField` validation, relying on `resize_image` throwing an unhandled exception.)
- **Impact:** Authenticated buyers/sellers can upload arbitrarily large files (storage/bandwidth/memory DoS) or non-image files (`.html`, `.svg`, `.js`, executables) to media/Cloudinary storage.
- **Remediation:** Route all image uploads through a shared validator enforcing max file size (e.g., 5 MB), max image count per request (e.g., 5), allowed MIME/extensions (`JPEG`, `PNG`, `WEBP`), and `PIL.Image.open().verify()`.

### [VULN-07] High — Excel Bulk Import DoS, Formula Injection & Missing Numeric Bounds
- **Location:** `api/seller_views.py:121-205` (`SellerProductViewSet.bulk_import`)
- **Mechanism:**
  - Line `127` checks only `file.name.endswith('.xlsx')`. There is **no** file size cap, **no** row count limit, and **no** ZIP/XML bomb protection before calling `pd.read_excel(file)` (`line 137`).
  - String fields (`Name`, `Description`, `Size`, `Color`) are stored raw without neutralizing spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`), creating CSV/Excel formula injection risk if ever exported or opened in admin spreadsheets.
  - Numeric fields (`Price`, `Stock`) lack bounds validation (negative prices, `NaN`/`Inf`, or negative stock triggering `IntegrityError`).
- **Impact:** A malicious seller can cause worker OOM/CPU exhaustion via a large or crafted `.xlsx` file, inject negative prices, or plant formula payloads.
- **Remediation:** Enforce max upload size (e.g., 2–5 MB) and max row count (e.g., 500–1000 rows), validate `Price > 0` and `Stock >= 0` with `Decimal`/finite checks, sanitize formula-leading characters, and wrap in explicit structured validation errors.

### [VULN-08] High — Legacy Django Template Routes Exposed in Production (`config/urls.py`) with Weak OTP, Missing Role Checks & `CLAIMED` Drift
- **Location:** `config/urls.py:7-13`; `apps/accounts/views.py:19-55`; `apps/seller/views.py:45-232`; `apps/administration/views.py:18-37`
- **Mechanism:**
  - `config/urls.py` still exposes `/accounts/`, `/seller/`, `/admin/`, `/reviews/`, and `/` to Django HTML views alongside `/api/`.
  - `apps/accounts/views.py:19-20` uses predictable `random.choices(string.digits, k=6)` (non-cryptographic Mersenne Twister) for OTPs and has **zero** rate limiting on `/accounts/register/`.
  - `apps/seller/views.py:68` imports that same weak `generate_otp()`, sets `store.status = Store.STATUS_CLAIMED` (`line 129`, violating the `INVITED -> ACTIVE` business rule), and crashes with `NameError` at `line 95` (`OTPVerificationForm` not imported).
  - `apps/seller/views.py:151-232` (`dashboard`, `ProductCreateView`, `ProductEditView`) use `@login_required` without checking `user.role == 'SELLER'`, allowing any buyer to invoke seller HTML endpoints.
- **Impact:** Attackers can bypass API OTP rate limits and `secrets` CSPRNG via `/accounts/register/`, trigger server crashes, or access seller HTML forms as a buyer.
- **Remediation:** Remove/unmount unused legacy HTML routes (`accounts/`, `seller/`, `admin/`, `reviews/`, `apps.marketplace.urls`) from `config/urls.py` if the React SPA is the sole frontend, or bring them into full parity with API security controls.

### [VULN-09] High — Store Invitation Race Condition & Premature Store Activation Before Email Verification
- **Location:** `api/auth_views.py:420-503` (`StoreRegisterView.create`)
- **Mechanism:**
  - Lines `426-428` query `StoreInvitation.objects.filter(token=token, is_revoked=False, store__status=Store.STATUS_INVITED).first()` without `transaction.atomic()` or `select_for_update()`. Two concurrent requests with the same invitation token can both pass the check and overwrite `store.owner`.
  - Lines `448-460` set `store.owner = user` and `store.status = Store.STATUS_ACTIVE`, and lines `485-486` revoke the invitation **before** the user verifies their OTP (`is_email_verified=False`).
- **Impact:** Concurrent race can create orphaned/hijacked seller accounts; an attacker who guesses/intercepts or abandons registration with someone else's email leaves the store `ACTIVE` and the invitation permanently burned while unable to log in.
- **Remediation:** Wrap `StoreRegisterView.create` in `transaction.atomic()` with `select_for_select`/`select_for_update()`, and activate the store / revoke the invitation atomically upon OTP verification (or handle pending state cleanly).

### [VULN-10] Medium — Unverified Email Mutation & Unvalidated Password Changes in `ProfileView` and Registration
- **Location:** `api/auth_views.py:530-551` (`ProfileView.patch`); `api/auth_serializers.py:19-51` (`RegisterSerializer`, `StoreRegisterSerializer`)
- **Mechanism:**
  - `ProfileView.patch` (`lines 539-540`) allows any authenticated user to overwrite `user.email` directly without sending a verification OTP, without resetting `is_email_verified = False`, and without checking uniqueness (causing `IntegrityError` 500 on duplicate emails).
  - `RegisterSerializer`, `StoreRegisterSerializer`, and `ProfileView.patch` (`line 548`) never call Django's `django.contrib.auth.password_validation.validate_password()`, completely bypassing `AUTH_PASSWORD_VALIDATORS` configured in `config/settings.py:101-114` (e.g., 1-character passwords are accepted).
- **Impact:** Weak passwords (`"1"`) allowed on all API registrations/password changes; unverified email spoofing or 500 crashes on profile email change.
- **Remediation:** Run `validate_password()` on all password creation/change paths; require email uniqueness + re-verification before committing email changes on `ProfileView`.

### [VULN-11] Medium — OTP Brute-Force / Rate-Limit Bypass via `X-Forwarded-For` Spoofing, Per-Worker Cache, and Missing Verify Throttling
- **Location:** `api/auth_views.py:38-95, 270-307, 310-365`
- **Mechanism:**
  - `_get_client_ip()` (`lines 49-52`) trusts the leftmost `X-Forwarded-For` header value, which any client can spoof (`X-Forwarded-For: 1.2.3.4`) to evade the 20/10-min per-IP limit.
  - `_rate_limit_check` (`lines 67-81`) uses Django's default in-process `LocMemCache` (not shared across Gunicorn workers) and non-atomic `get` + `set`.
  - `VerifyEmailView` (`lines 270-307`) has **no** endpoint-level rate limit, and while each `EmailVerification` row caps `attempts < 3`, `ResendOTPView` (`lines 357-362`) creates a new row with `attempts = 0` every 60 seconds, allowing 3 guesses/minute indefinitely.
  - Additionally, `ResendOTPView` (`lines 328-333`) leaks account existence and verification status (`404 İstifadəçi tapılmadı` vs `400 Bu email artıq təsdiqlənib`), and `VerifyEmailView` (`line 281`) performs case-sensitive email matching.
- **Impact:** IP rate-limit bypass, account/email enumeration, and weakened OTP brute-force resistance.
- **Remediation:** Add DRF `ScopedRateThrottle` backed by shared cache (Redis/DB) on login, OTP verify, OTP resend, and registration; parse `X-Forwarded-For` from the trusted proxy hop (rightmost untrusted IP); normalize emails (`strip().lower()`); return generic responses on `ResendOTPView`.

### [VULN-12] Medium — Secret Hygiene & Insecure `SECRET_KEY` Fallback
- **Location:** `.gitignore:41-44`; `config/settings.py:16`
- **Mechanism:**
  - `.gitignore` ignores `.env` and `.env.*`, which does **not** match `.env_prod` (underscore instead of dot).
  - `config/settings.py:16` sets `SECRET_KEY = env('SECRET_KEY', default='django-insecure-development-key-only')` unconditionally, even when `DEBUG=False`.
- **Impact:** Risk of accidentally committing `.env_prod` secrets to Git; if `SECRET_KEY` is omitted in production, attackers knowing the public fallback key can forge Django session cookies/CSRF/password-reset tokens.
- **Remediation:** Add `.env_prod` and `.env_*` to `.gitignore` (and verify Git history if `.env_prod` was ever committed); fail fast (`raise ImproperlyConfigured`) if `SECRET_KEY` is unset or uses the insecure default when `DEBUG=False`.

### [VULN-13] Medium — Internal Exception & Data Leakage in API Responses
- **Location:** `api/seller_views.py:204-205`; `api/serializers.py:17` (`StoreSerializer`)
- **Mechanism:**
  - `SellerProductViewSet.bulk_import` (`line 205`) returns `Response({"error": str(e)}, status=400)` for any uncaught exception, exposing internal Python, pandas, or database exception messages to the client.
  - `StoreSerializer` (`api/serializers.py:17`) includes `suspension_reason` in public fields (serialized via `StoreReportSerializer` or any `StoreSerializer` usage).
- **Impact:** Information disclosure of stack/SQL/library internals and internal moderation notes.
- **Remediation:** Log `exc` server-side and return a generic user-facing error in `bulk_import`; split `PublicStoreSerializer` from `AdminStoreSerializer`/`SellerStoreSerializer` so `suspension_reason` is not exposed publicly.

### [VULN-14] Medium — Unauthenticated Counter Manipulation & Race Condition on `track_view` / `track_whatsapp`
- **Location:** `api/views.py:48-60`
- **Mechanism:**
  - Both `POST /api/products/<slug>/track_view/` and `POST /api/products/<slug>/track_whatsapp/` inherit `permission_classes = [AllowAny]`, have no throttling, and perform non-atomic read-modify-write (`product.views_count += 1; product.save(...)`).
- **Impact:** Anyone can inflate or skew seller analytics (`views_count`, `whatsapp_clicks`) with automated requests, and concurrent requests lose increments.
- **Remediation:** Use atomic `F('views_count') + 1` / `F('whatsapp_clicks') + 1` updates and apply per-IP/session throttling.

### [VULN-15] Low / Legacy — DOM-Based XSS in Legacy Template Cart (`templates/marketplace/cart.html`)
- **Location:** `templates/marketplace/cart.html:23, 47, 62-71, 94` (routed at `/cart/` via `config/urls.py:13`)
- **Mechanism:** Reads `localStorage.getItem('azcloth_cart')` and interpolates `storeName`, `productName`, `variant`, `productUrl`, and `image` directly into `cartContainer.innerHTML`.
- **Impact:** DOM XSS on `/cart/` if `azcloth_cart` contains crafted HTML/JS (limited to legacy Django template route, though still active in `config/urls.py`).
- **Remediation:** Unmount legacy `apps.marketplace.urls` or escape/use DOM `textContent` nodes instead of `innerHTML`.

---

## 4. Confirmed Reliability, Logic & Data Integrity Defects

1. **Test Discovery Shadowing (`api/tests.py` vs `api/tests/`):**
   - `api/tests.py` (3-line placeholder) shadows `api/tests/test_email_delivery.py`. Running `venv\Scripts\python.exe manage.py test --verbosity=2` aborts immediately with `ImportError: 'tests' module incorrectly imported from '...\api\tests'`.
2. **Unhandled HTTP 500 Crashes in API Views:**
   - `StoreReportCreateAPIView.perform_create` (`api/views.py:115`): `Store.objects.get(id=store_id)` raises unhandled `Store.DoesNotExist` (500) on invalid ID.
   - `ProductReviewListCreateAPIView.perform_create` (`api/views.py:93`): No pre-check for `(product, user)` uniqueness (`ProductReview.Meta.unique_together` at `apps/products/models.py:158`) -> `IntegrityError` (500) on duplicate review. Also allows reviewing `DRAFT`/`HIDDEN` products or `SUSPENDED` stores (`api/views.py:89`).
   - `SellerProductViewSet.partial_update` (`api/seller_views.py:68-71, 80, 104-108`): Unhandled `json.JSONDecodeError`, `ValueError`, `ProductVariant.DoesNotExist`, or `UnidentifiedImageError` in `resize_image()` (`apps/products/models.py:83`) when uploading invalid images or malformed JSON.
   - `SellerProductViewSet.partial_update` (`api/seller_views.py:52`): Does not validate `status` against `Product.STATUS_CHOICES` and allows `SUSPENDED`/`INACTIVE` store owners to publish products.
   - `SellerProductViewSet.perform_create` (`api/seller_views.py:32`): `store = self.request.user.stores.first()` crashes with `IntegrityError` if a `SELLER` user has no store, and `.first()` is unordered.
   - `SellerProductCreateSerializer` (`api/serializers.py:103-104`): Missing `min_value=0` on `price` and `stock` (negative stock triggers DB `IntegrityError` 500 on `PositiveIntegerField`; negative price is accepted).
   - `apps/administration/views.py:29`: Legacy `CreateInvitationView` lacks slug uniqueness loop (`IntegrityError` 500 on duplicate store name).
3. **Hidden Reviews Pollute Public Ratings:**
   - `StoreSerializer.get_avg_rating` (`api/serializers.py:24`), `StoreViewSet.get_queryset` (`api/views.py:76`), and `ProductSerializer.get_avg_rating` / `get_review_count` (`api/serializers.py:92-100`) include `ProductReview` rows with `status='HIDDEN'` in ratings and counts!
4. **Cross-Store Product Pollution on `StoreFront.tsx`:**
   - `frontend/src/pages/StoreFront.tsx:33` calls `/api/products/?search=${data.name}` instead of filtering by store slug (`ProductViewSet` has no `?store=` filter). Products from other stores containing the store's name appear on that store's page.
5. **Unscalable Full-Catalog Fetch in `ProductDetail.tsx` & Missing API Pagination:**
   - `frontend/src/pages/ProductDetail.tsx:54-57` fetches `/api/products/` (all products) and searches client-side via `.find()`, instead of `/api/products/${slug}/`. Meanwhile `REST_FRAMEWORK` (`config/settings.py:186-193`) has no pagination configured, creating payload/DB DoS risk as catalog grows.
6. **Frontend Refresh Token Gap:**
   - `AuthContext.tsx` stores `azcloth_token` (`access`) but never stores/uses `refresh` or calls `/api/auth/refresh/`, and backend `/api/auth/refresh/` (`api/urls.py:33`) uses stock `TokenRefreshView` incompatible with cookie-only refresh.
7. **Missing Password Reset Flow:**
   - Neither `api/urls.py` nor `frontend/src/App.tsx` implements password reset (`forgot-password` / `reset-password`).

---

## 5. Theoretical Risks & Defense-in-Depth Gaps

1. **Multi-Worker Rate-Limit Fragmentation:** Even after fixing `X-Forwarded-For` parsing, `LocMemCache` per Gunicorn worker on Render allows `N * limit` bypass across `N` workers until replaced by a shared cache (Redis or DB-backed cache).
2. **Database Integrity Constraints on `Store.owner` & `ProductVariant.price`:** `Store.owner` is `ForeignKey` (1-to-many) while all seller endpoints assume 1-to-1 via `.stores.first()`, creating theoretical ambiguity if an admin ever assigns two stores to one user. `ProductVariant.price` lacks a DB `CheckConstraint(price__gte=0)`.
3. **HTTP Security Headers (CSP, Referrer-Policy, Permissions-Policy):** `frontend/vercel.json` sets `X-Robots-Tag` headers only; Content-Security-Policy (CSP), `X-Content-Type-Options`, and `Referrer-Policy` headers were not configured in `vercel.json` (runtime Render/Vercel headers not inspected in Phase 1).
4. **Google Client ID Hardcoding in Frontend:** `frontend/src/App.tsx:34` falls back to a hardcoded `GOOGLE_CLIENT_ID` string if `VITE_GOOGLE_CLIENT_ID` is unset (Client IDs are public, but environment mismatch could cause silent OAuth failures).
5. **Unbounded Admin List Endpoints:** `AdminDashboardView`, `AdminReportListView`, and `AdminProductReportActionView` (`api/admin_views.py`) return unpaginated `.all()` querysets.
6. **Dependency Pinning (`requirements.txt`):** Core security packages (`djangorestframework`, `djangorestframework-simplejwt`, `google-auth`, `Pillow`, `pandas`, `openpyxl`, `django-anymail`) are unpinned (`requirements.txt:4-17`), risking unexpected breaking or vulnerable upgrades on rebuild.

---

## 6. Baseline Execution Evidence (Phase 1)

| Check | Command (Isolated SQLite) | Outcome | Notes |
| :--- | :--- | :--- | :--- |
| Full Django test discovery | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test --verbosity=2` | **FAILED (Exit 1)** | `ImportError` due to `api/tests.py` shadowing `api/tests/` |
| Apps test discovery | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test apps --verbosity=2` | **0 tests (Exit 0)** | All `apps/*/tests.py` are empty 3-line stubs |
| Email delivery suite | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test api.tests.test_email_delivery --verbosity=2` | **19/19 PASSED (Exit 0)** | Mocked `_send_otp_email`, in-memory SQLite (`4.500s`) |
| Django deploy check | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py check --deploy` | **5 warnings (Exit 0)** | Ran under local `DEBUG=True` (`W004, W008, W012, W016, W018`) |
| Frontend lint | `Push-Location frontend; npm run lint; Pop-Location` | **0 errors, 22 warnings** | `oxlint` across 40 files (`99ms`) |


---

## 7. Wave 2 Verification & Remediation Status (Post-Batch 1 Backend)

**Verification Date:** 2026-12-03  
**Scope:** Independent static inspection of Batch 1 backend changes (`config/`, `apps/`, `api/`) + automated execution of 44 Django/DRF tests in `api/tests/` (`test_email_delivery.py` + `test_security_and_api.py`).  
**Verdict (Backend Batch 1):** **QA_PASSED** (all Critical/High security fixes verified; zero test failures; zero pending migrations).

### 7.1 Vulnerability Remediation Matrix

| ID | Severity | Wave 2 Status | Verification Evidence |
| :--- | :--- | :--- | :--- |
| **VULN-01** | Critical | **FIXED** | `apps/accounts/authentication.py:7-32` enforces DRF `CSRFCheck` on unsafe cookie-authenticated requests; verified by `CookieJWTCSRFTests` (3 tests). |
| **VULN-02** | Critical | **FIXED** | `api/seller_views.py:317-333` blocks `SUSPENDED`/`INVITED` sellers (`403`) and restricts toggles to `ACTIVE`/`INACTIVE`; verified by `test_suspended_seller_cannot_self_reactivate`. |
| **VULN-03** | Critical | **FIXED** | `api/auth_views.py:431-445` requires `email_verified is True` and `user.is_active`; verified by `AuthSecurityAndPasswordResetTests`. |
| **VULN-04** | High | **FIXED (Backend)** | `api/validators.py:38-53`, `api/auth_views.py:500`, `api/seller_views.py:336-338` enforce `http`/`https`; frontend `StoreFront.tsx` sanitization tracked in Batch 2. |
| **VULN-05** | High | **PARTIALLY MITIGATED** | Access lifetime shortened to 12h (`config/settings.py:261`), `ROTATE_REFRESH_TOKENS=True`, `delete_cookie` passes `path='/'` & `samesite` (`api/auth_views.py:232-242`). Residual: `token_blacklist` not enabled, stock `TokenRefreshView` does not read cookies, frontend `localStorage` awaits Batch 2/follow-up. |
| **VULN-06** | High | **FIXED** | `api/validators.py:10-35`, `api/views.py:38-43`, `api/seller_views.py:48-52,98-105,340-345` enforce `<=5MB`, allowed image extensions, Pillow `.verify()`, and image count caps; verified by `UploadAndExcelSecurityTests`. |
| **VULN-07** | High | **FIXED** | `api/seller_views.py:173-299`, `api/validators.py:56-63` enforce 5MB/1000-row limits, positive price/non-negative stock, numeric EU sizes `36–48`, and formula prefix neutralization (`'`); verified by `test_bulk_import_security_and_numeric_sizes`. |
| **VULN-08** | High | **FIXED** | `config/urls.py:12-16` unmounts legacy HTML routes (`/accounts/`, `/seller/`, `/admin/`, `/reviews/`, `apps.marketplace.urls`); verified `404`. |
| **VULN-09** | High | **MITIGATED** | `api/auth_views.py:503-561` wraps `StoreRegisterView` in `transaction.atomic()` + `select_for_update()` with rollback on OTP failure. Store still transitions to `ACTIVE` on send success prior to OTP confirmation (login remains gated on `is_email_verified`). |
| **VULN-10** | Medium | **PARTIALLY FIXED** | `validate_password()` enforced across register, store-register, profile, and new password-reset endpoints (`api/auth_views.py:631-743`). `ProfileView.patch` validates email format & uniqueness (`400`, not `500`), though changing email still does not require OTP re-verification. |
| **VULN-11** | Medium | **PARTIALLY FIXED** | Added `_verify_rate_limit_check` (`10/10m`) on `VerifyEmailView` & `PasswordResetConfirmView` and `email__iexact` normalization. Residual: leftmost `X-Forwarded-For`, per-worker `LocMemCache`, and `ResendOTPView` 404/400 status difference. |
| **VULN-12** | Medium | **FIXED** | `config/settings.py:20-21` raises `ImproperlyConfigured` when `DEBUG=False` with missing/insecure `SECRET_KEY`; DevOps Wave 1 fixed `.gitignore` & deleted `test_db.py`. |
| **VULN-13** | Medium | **FIXED** | `api/seller_views.py:294-298` logs exceptions server-side and returns generic `400`; `api/serializers.py:24-32` masks `suspension_reason` for non-owners/non-admins. |
| **VULN-14** | Medium | **FIXED** | `api/views.py:128-145` uses atomic `F()` increments + 10s per-IP+product cache cooldown. |
| **VULN-15** | Low | **FIXED** | Legacy `/cart/` template route unmounted in `config/urls.py`. |

### 7.2 Wave 2 Verification Command Outputs (Isolated SQLite)

| Check | Command | Outcome |
| :--- | :--- | :--- |
| Full Django test suite | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test --verbosity=2` | **PASSED — 44/44 tests OK (`60.649s`, Exit 0)** |
| Pending migrations check | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | **PASSED — `No changes detected` (Exit 0)** |
| Production settings check | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; $env:DEBUG="False"; $env:SECRET_KEY="<dummy-58+>"; $env:ALLOWED_HOSTS="api.azcloth.store"; venv\Scripts\python.exe manage.py check --deploy` | **PASSED — `0 issues (0 silenced)` (Exit 0)** |

### 7.3 Residual Non-Blocking Observations (P2/P3)
1. `SellerProductViewSet.partial_update` (`api/seller_views.py:114-116`): passing a non-integer `category_id` string raises `ValueError` (`500`).
2. `SellerProductViewSet` does not block `SUSPENDED` sellers from creating/editing products in their private dashboard (though public visibility remains blocked via `store__status=Store.STATUS_ACTIVE`).
3. `ProfileView.patch` (`api/auth_views.py:605-614`) updates `user.email` without requiring OTP re-verification of the new address.
4. `GoogleLoginView` (`api/auth_views.py:429-430`) does not explicitly fail closed if `settings.GOOGLE_CLIENT_ID` is empty `''`.

---

## 8. Release Readiness Wave 3 Verification & Remediation Status

**Verification Date:** 2026-12-03  
**Scope:** Independent adversarial code verification of Wave 2 backend/frontend remediations, expansion of `api/tests/test_security_and_api.py` (`Wave3AdversarialAndLifecycleTests`, 6 new tests), and full backend + frontend build verification.  
**Verdict:** **QA_PASSED** (**50/50** backend tests passing against isolated SQLite, `check=0`, `makemigrations=0`, `check --deploy=0`; frontend `typecheck=0`, `lint=0`, `build=0`).

### 8.1 Wave 1–3 Release Readiness Findings Resolution Matrix

| Wave 1 Finding | Area | Wave 3 Status | Verification Evidence |
| :--- | :--- | :--- | :--- |
| Stale/invalid `access_token` cookie causing `401` on `AllowAny` endpoints | `apps/accounts/authentication.py:17-41` | **FIXED** | `CookieJWTAuthentication.authenticate` catches `(InvalidToken, TokenError, exceptions.AuthenticationFailed)` on cookie auth and returns `None`, while preserving `401` on invalid `Authorization: Bearer` headers and `_enforce_csrf` on unsafe cookie requests. Verified by `test_stale_invalid_cookie_does_not_break_allowany_views`. |
| Image upload validation lacking strict format allowlist and pixel-bomb cap | `api/validators.py:7-43` | **FIXED** | `validate_image_upload` restricts `img.format` to `ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG', 'WEBP'}`, rejects dimensions exceeding `MAX_IMAGE_PIXELS = 25_000_000`, and catches `Image.DecompressionBombError`. Verified by `test_validate_image_upload_rejects_spoofed_gif_and_pixel_bomb`. |
| `StoreRegisterView` activating `Store` before email OTP verification & missing `is_active` guard on OTP confirm | `api/auth_views.py:339-354, 529-538, 725-755` | **FIXED** | `StoreRegisterView` keeps `store.status = Store.STATUS_INVITED` until `VerifyEmailView` completes OTP verification (`STATUS_INVITED -> STATUS_ACTIVE`); both `VerifyEmailView` and `PasswordResetConfirmView` reject inactive users (`403`). Verified by `test_store_register_rejects_javascript_url_and_prevents_reuse` and `test_inactive_user_rejected_on_verify_email_and_password_reset_confirm`. |
| `SUSPENDED` seller product mutations & `partial_update` null/overlength `500` risks | `api/seller_views.py:43-195` | **FIXED** | `_ensure_store_not_suspended` raises `PermissionDenied` (`403`) across `perform_create`, `perform_destroy`, `partial_update`, and `bulk_import`; `partial_update` validates `name` (`str`, non-empty, `<=255`), `description` (`None -> ''`), and variant `size`/`color` (`None -> ''`, `<=50`). Verified by `test_suspended_seller_blocked_from_all_product_mutations_and_null_overlength_400`. |
| Self-reviews and reporting on `DRAFT`/non-`ACTIVE` targets | `api/views.py:195-245` | **FIXED** | `ProductReviewListCreateAPIView` rejects `product.store.owner_id == self.request.user.id` (`400`); `StoreReportCreateAPIView` filters `status=Store.STATUS_ACTIVE`; `ProductReportCreateAPIView` filters `status=Product.STATUS_PUBLISHED, store__status=Store.STATUS_ACTIVE`. Verified by `test_review_and_report_visibility_and_self_review_rules`. |
| Wave 2 frontend UI & onboarding/edit regressions | `frontend/src/pages/*` | **FIXED** | Inspected `StoreRegister.tsx:193-211`, `EditProduct.tsx:64-108,192-201,462-508`, `Dashboard.tsx:214-279`, `Settings.tsx:36-70`, `Profile.tsx:33-54`, `AdminReports.tsx:45-69`, `AdminDashboard.tsx:123-136`, `Contact.tsx:8-149` (`info@azcloth.store` preserved), `Home.tsx:11-20`. Full `tsc -b --noEmit`, `oxlint`, and `vite build` pass with exit `0`. |

### 8.2 Wave 3 Final Verification Matrix

| Check | Command | Outcome |
| :--- | :--- | :--- |
| Full Django test suite | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test --verbosity=2` | **PASSED — 50/50 tests OK (`89.383s`, Exit 0)** |
| Django system check | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py check` | **PASSED — `System check identified no issues (0 silenced).` (Exit 0)** |
| Pending migrations check | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py makemigrations --check --dry-run` | **PASSED — `No changes detected` (Exit 0)** |
| Production deploy check | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; $env:DEBUG="False"; $env:SECRET_KEY="<dummy-58+>"; $env:ALLOWED_HOSTS="api.azcloth.store"; venv\Scripts\python.exe manage.py check --deploy` | **PASSED — `System check identified no issues (0 silenced).` (Exit 0)** |
| Frontend TypeScript check | `npm --prefix frontend run typecheck` | **PASSED — `tsc -b --noEmit` (Exit 0)** |
| Frontend Lint | `npm --prefix frontend run lint` | **PASSED — `oxlint`: 0 warnings, 0 errors across 44 files (Exit 0)** |
| Frontend Production Build | `npm --prefix frontend run build` | **PASSED — `vite build`: 1925 modules, `dist/` built in `1.48s` (Exit 0)** |

### 8.3 Audit & Test Coverage Boundaries (Wave 3)
- Backend tests ran against an isolated SQLite database (`sqlite:///test_qa_local.sqlite3`, file cleaned up after verification), not against live Supabase PostgreSQL or live Resend/Cloudinary/Google OAuth endpoints (all external services mocked in unit/API tests).
- Frontend verification in Wave 3 covers static inspection + `tsc` + `oxlint` + `vite build`; live browser E2E rendering against a running Vite + Django server was not executed in this turn.
- Non-blocking residual risks carried as accepted/deferred by prior governance: `token_blacklist` not enabled (`VULN-05`), `ProfileView.patch` email change without OTP re-verification, `GoogleLoginView` missing explicit empty-`GOOGLE_CLIENT_ID` guard, and visual ASCII fallback diacritics inside raster `frontend/public/og-default.jpg` flagged by `smm-content`.
