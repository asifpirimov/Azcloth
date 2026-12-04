# AzCloth QA, Security & Reliability Strategy

**Owner:** Agent 3 — QA, Security & Reliability (`qa-security`)  
**Repository:** `c:\Users\Shocker\Projects\AzCloth_2`  
**Version:** Phase 1 Baseline (2026-12-03)

---

## 1. Purpose & Independence Principles

`qa-security` operates independently of `engineering` to protect AzCloth's core business boundaries (WhatsApp discovery marketplace without internal checkout, curated `INVITED -> ACTIVE` seller onboarding), user trust, and production reliability.

### Non-Negotiable Rules
1. **Never approve solely on compile/build:** Passing `vite build` or `oxlint` does not satisfy `QA_PASSED`. Behavioral, authorization, and regression checks must pass.
2. **Never alter implementation code to mask failing tests:** Defects discovered during QA must be reported to `@coordinator` and fixed by `engineering`, then re-verified by `qa-security`.
3. **Strict Local SQLite Isolation:** All Django tests MUST run with `DATABASE_URL` explicitly overridden to SQLite (`$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"`), ensuring Django's test runner uses isolated SQLite/in-memory DB and **never** touches live Supabase PostgreSQL. Any residual `.sqlite3` scratch file must be deleted after execution.
4. **Secret Hygiene:** QA runs and logs must never read, print, or expose `.env`, `.env_prod`, or `frontend/.env.local` values.
5. **Verified Evidence Only:** Every `QA_PASSED` or `QA_FAILED` verdict must cite exact commands run, test counts, exit codes, and any coverage boundaries/mocked dependencies.

---

## 2. Current Baseline & Structural Gaps (Observed)

| Layer | Current Tooling | Current Coverage | Blocking Gaps |
| :--- | :--- | :--- | :--- |
| **Backend Unit & API Tests** | Django `TestCase` + DRF `APIClient` | 19 tests in `api/tests/test_email_delivery.py` only; 0 tests in `apps/*/tests.py` | `api/tests.py` shadows `api/tests/`, causing `manage.py test` to abort with `ImportError` |
| **Backend Static / Config** | `manage.py check --deploy` | Runs cleanly under local SQLite | Needs CI execution with `DEBUG=False` + non-default `SECRET_KEY` check |
| **Frontend Lint / Typecheck** | `oxlint` (`npm run lint`) | 40 files scanned (`0` errors, `22` warnings) | No `tsc --noEmit` script in `package.json`; no Vitest/RTL or Playwright suite |
| **Security & Regression** | None automated | Manual static audit only (Phase 1) | Zero automated tests for IDOR, CSRF, suspension bypass, upload validation, Excel import, or Google OAuth |

---

## 3. Test Pyramid & Coverage Scope

To match a lean 2-person team (Founder + Finance), automation must maximize high-risk regression coverage per test line:

### Layer 1 — Backend Unit & Model Integrity Tests (Fast, In-Memory SQLite)
- **Scope:** Model constraints (`Store.slug`, `Product.unique_together`, `ProductReview.unique_together`), `EmailVerification.is_valid()`, `resize_image()` error handling, URL/scheme validators, Excel formula neutralization, and OTP CSPRNG / rate-limit helpers.
- **Target Runtime:** `< 5s`.

### Layer 2 — Backend API Contract, Auth & Security Integration Tests (DRF `APIClient`)
Every endpoint in `api/urls.py` must be covered across:
- **Authentication & JWT/Cookies:** Register, OTP verify, OTP resend cooldown/enumeration, Login, Google OAuth (`email_verified` & `is_active` enforcement), Logout cookie clearing & token revocation, Token refresh, Profile email/password validation.
- **Authorization & IDOR:** Role enforcement (`BUYER` vs `SELLER` vs `ADMIN` vs anonymous) on every endpoint; cross-seller product read/update/delete/image-delete isolation; preventing `SUSPENDED` seller self-reactivation.
- **CSRF & CORS:** Cookie-authenticated state-changing requests rejected without valid CSRF token when `SameSite=None` is active; `CORS_ALLOWED_ORIGINS` enforcement.
- **Upload & Excel Security:** Image MIME/Pillow verification, 5 MB size caps, multi-file limits, `.xlsx` size/row limits, negative price/stock rejection, malformed JSON handling, and safe 400 error messages without exception leakage.
- **Public Catalog & Analytics Integrity:** Active-only store/product filtering, hidden review exclusion from ratings/counts, atomic `track_view`/`track_whatsapp` increments, and pagination contracts.

### Layer 3 — Frontend Component, Lint & Build Gates
- **Static Checks:** `oxlint` (0 errors) + `tsc --noEmit` (strict type checking) + `vite build`.
- **Component & Routing Tests (Recommended Phase 2 addition — Vitest + React Testing Library):**
  - Role-based route guards (`AdminDashboard`, `Invites`, `AdminReports`, `SellerDashboard`, `Settings`, `Profile`).
  - `StoreFront.tsx` URL protocol sanitization (`javascript:` blocked) and store-scoped product fetching.
  - `Cart.tsx` WhatsApp checkout link formatting (no internal payment/checkout flows).
  - `StoreRegister.tsx` (`INVITED -> ACTIVE` flow) and `OtpStep.tsx` 429 cooldown handling.

### Layer 4 — End-to-End Smoke & Responsive UI Verification (Playwright / Staging)
- Critical user journeys verified across desktop (`1280x800`) and mobile (`390x844`):
  1. Shopper browses Home -> filters category/search -> opens ProductDetail -> adds to Cart -> generates `wa.me` WhatsApp order link.
  2. Shopper views Stores -> opens StoreFront -> sees only that store's products.
  3. Admin creates store invite -> Seller opens `/store-register?token=...` -> completes registration & OTP -> adds product -> publishes.
  4. Admin suspends store -> store and products disappear from public API/UI -> seller cannot reactivate via API or UI.

---

## 4. Quality Gates & Release Lifecycle Mapping

Aligned with `AGENTS.md` and `docs/PROJECT_STATUS.md`:

| Transition | Mandatory QA / Security Gate |
| :--- | :--- |
| `PLANNED -> APPROVED` | Acceptance criteria include security/edge-case requirements from `SECURITY_AUDIT.md` and `TEST_CASES.md`. |
| `IMPLEMENTING -> REVIEW_REQUIRED` | `engineering` runs `manage.py test` (SQLite) and `frontend` lint/build with zero failures. |
| `REVIEW_REQUIRED -> QA_PASSED` | `qa-security` independently runs full backend test suite + targeted security regression tests for the change + frontend checks; all P0/P1 findings resolved or explicitly risk-accepted by Founder. |
| `REVIEW_REQUIRED -> QA_FAILED` | Any failing test, reproducible security bypass, unhandled 500 error, or untested auth/IDOR surface blocks progression. |
| `QA_PASSED -> DEPLOYMENT_READY` | `manage.py check --deploy` reviewed against production env checklist (`DEBUG=False`, non-default `SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `RESEND_API_KEY`, `GOOGLE_CLIENT_ID`). |
| `DEPLOYMENT_READY -> DEPLOYED` | Explicit **Founder Approval** obtained before `devops` deploys or runs production DB migrations. |

---

## 5. Remediation & Automation Roadmap (Phase 2+)

1. **Immediate Unblock (P0):**
   - Remove empty `api/tests.py` placeholder so `manage.py test` discovers `api/tests/` cleanly.
   - Fix Critical vulnerabilities (`VULN-01` CSRF, `VULN-02` suspension bypass, `VULN-03` Google `email_verified`) alongside automated regression tests.
2. **High-Priority Hardening & Test Expansion (P1):**
   - Fix `VULN-04`..`VULN-09` (stored XSS `instagram_url`, JWT storage/rotation/logout, image & Excel upload validation, legacy route removal/parity, invite race condition).
   - Implement security/IDOR/upload/auth test suites in `api/tests/` (`test_auth_security.py`, `test_seller_isolation.py`, `test_uploads_and_excel.py`, `test_public_catalog.py`, `test_admin_moderation.py`).
3. **Reliability & Frontend Hygiene (P2):**
   - Resolve unhandled 500s, hidden review rating leakage, `StoreFront` product query bug, `ProductDetail` single-item fetch, API pagination, and `tsc --noEmit` + Vitest smoke suite.
4. **Continuous Verification (P3):**
   - Add GitHub Actions CI running SQLite Django tests, `oxlint`, `tsc`, and `vite build` on every PR before merge.


---

## 6. Wave 3A Frontend Verification Results (Batch 2)

**Verification Date:** 2026-12-03  
**Scope:** Independent static inspection of Batch 2 frontend changes (`frontend/**`) + `typecheck`, `oxlint`, and `vite build`.  
**Verdict (Frontend Batch 2):** **QA_FAILED** (1 reproducible runtime crash defect found in `Register.tsx:165-173`; all static build/lint/typecheck gates and all other inspected Batch 2 security/UX fixes passed).

### 6.1 Build & Static Gate Outputs
- `npm --prefix frontend run typecheck` (`tsc -b --noEmit`): **PASSED (Exit 0)**
- `npm --prefix frontend run lint` (`oxlint`): **PASSED (Exit 0, `Found 0 warnings and 0 errors.` across 44 files)**
- `npm --prefix frontend run build` (`vite build`): **PASSED (Exit 0, `1.44s`, 1925 modules)**

### 6.2 Defect Blocking `QA_PASSED`
- **[DEFECT-FE-01] Unconditional `<GoogleLogin>` outside `<GoogleOAuthProvider>` on `/register` (`frontend/src/pages/auth/Register.tsx:165-173`):**
  - `App.tsx:35-42` omits `<GoogleOAuthProvider>` when `import.meta.env.VITE_GOOGLE_CLIENT_ID` is empty (`''`).
  - `Login.tsx:8,119` guards `<GoogleLogin>` with `hasGoogleClient = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID)`.
  - `Register.tsx:165-173` renders `<GoogleLogin>` unconditionally, which crashes `/register` at runtime (`Google OAuth components must be used within GoogleOAuthProvider`) in any environment where `VITE_GOOGLE_CLIENT_ID` is unset.
  - **Required Fix:** Gate `<GoogleLogin>` (and the divider) in `Register.tsx` on `Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID)` matching `Login.tsx`.

### 6.3 Verified Batch 2 Fixes (Passing Inspection)
- **XSS & URL Safety:** `frontend/src/utils/url.ts:1-14` (`isSafeHttpUrl` restricts to `http:`/`https:`) applied in `StoreFront.tsx:145-146`.
- **Guest WhatsApp & Catalog Accuracy:** `ProductDetail.tsx:59,135-182,366,599-610` uses `/api/products/${slug}/`, separates `404` vs `5xx` error states, guards 0-review stars (`review_count > 0`), and provides a guest-friendly **WhatsApp ilə Əlaqə** button firing `track_whatsapp`. `StoreFront.tsx:52-54,552-559` uses `?store=${slug}` and moves the report button to `bottom-6 left-6`.
- **Cart & Navbar:** `Cart.tsx` removes the guest login wall and includes `variant.color` in WhatsApp text; `Navbar.tsx:13,72` hides Cart for `SELLER`/`ADMIN` on mobile and desktop.
- **Seller & Admin Responsive UI:** `SellerLayout.tsx` mobile drawer + desktop sidebar integrated across all 5 seller pages; `NewProduct.tsx` exposes `status`, `size`, `color`; `EditProduct.tsx` fixes custom size `<select>` and uses `getImageUrl()`; `Settings.tsx:200-215,388,403` displays `SUSPENDED` banner and hides/disables reactivation; `admin/Dashboard.tsx` and `admin/Reports.tsx` use `overflow-x-auto` and handle `INACTIVE`, evidence images, and `StoreReport` actions.
- **Auth & Config Hygiene:** `AuthContext.tsx` guards `JSON.parse` and sets `credentials: 'include'` on `logout()`; `ForgotPassword.tsx` wired to `/api/auth/password-reset/{request,confirm}/`; `App.tsx:35` removes hardcoded Google Client ID fallback; `site.ts` and `Contact.tsx` preserve `info@azcloth.store`.

### 6.4 Post-Remediation Re-Verification (Final Gate — **QA_PASSED**)
- **Fix Verified (`DEFECT-FE-01`):** `frontend/src/pages/auth/Register.tsx:9,165-186` now guards `<GoogleLogin>` and its divider with `hasGoogleClient = Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID)`, matching `Login.tsx`.
- **Backend Polish Verified:**
  - `api/seller_views.py:107-116` catches non-integer `category_id` (`ValueError`/`TypeError`) and returns `400` (`Yanlış kateqoriya ID-si.`).
  - `api/views.py:79-92` (`SitemapDataView`) filters categories with `published_count__gte=4` (`PUBLISHED` products in `ACTIVE` stores), aligning with `CategoryPage.tsx`'s `products.length < 4` `noindex` guard.
- **Final Full-Stack Verification Outputs (2026-12-03):**
  - `npm --prefix frontend run typecheck` (`tsc -b --noEmit`): **PASSED (Exit 0)**
  - `npm --prefix frontend run lint` (`oxlint`): **PASSED (Exit 0, `Found 0 warnings and 0 errors.` across 44 files)**
  - `npm --prefix frontend run build` (`vite build`): **PASSED (Exit 0, `1.50s`, 1925 modules)**
  - `manage.py check` (`sqlite:///test_qa_local.sqlite3`): **PASSED (`0` issues, Exit 0)**
  - `manage.py makemigrations --check --dry-run`: **PASSED (`No changes detected`, Exit 0)**
  - `manage.py test --verbosity=2`: **PASSED (`Ran 44 tests in 66.136s`, `OK`, Exit 0)**
  - `manage.py check --deploy` (`DEBUG=False`, dummy 58+ char `SECRET_KEY`, `ALLOWED_HOSTS="api.azcloth.store"`): **PASSED (`0 issues (0 silenced)`, Exit 0)**
- **Final Verdict:** **QA_PASSED** (all Batch 1 backend + Batch 2 frontend automated and static checks green; live Supabase/Render/Vercel runtime checks remain gated on Founder deployment approval).
