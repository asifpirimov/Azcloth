# AzCloth — Unified Product & Engineering Roadmap

**Document Owner:** Chief Orchestrator & Technical Program Director  
**Last Updated:** 2026-12-03 (Post-Independent Release Readiness Audit)  
**Master Release Gate:** [FINAL_RELEASE_AUDIT.md](FINAL_RELEASE_AUDIT.md) (`NOT READY` until external Founder gates clear; local codebase `QA_PASSED`)

> **Lifecycle Statuses:** `DISCOVERED` → `PLANNED` → `APPROVED` → `IMPLEMENTING` → `REVIEW_REQUIRED` → `QA_FAILED` / `QA_PASSED` → `DEPLOYMENT_READY` → `DEPLOYED`

---

## 1. Completed & Verified Work (Phase 2 + Release Audit Wave 2–3 — `QA_PASSED`)

| ID | Task | Status | Owner | QA Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **RM-001..007** | P0 Secrets (`test_db.py` deleted locally, `.gitignore`, `.playwright-mcp/` untracked), Proxy SSL + `SECRET_KEY` guard + `LOGGING` + `/api/health/`, `stores/0004` migration (forward/rollback verified), `CookieJWTAuthentication` CSRF + stale-cookie handling, `SUSPENDED` self-reactivation + product write blocks, Google OAuth `email_verified`/`is_active`, upload format/pixel-bomb + Excel hardening, `api/tests.py` collision fixed | `QA_PASSED` / `DEPLOYMENT_READY` *(External DB rotation & prod migrate Founder-gated)* | `engineering`, `devops`, `qa-security` | **`QA_PASSED`** (50/50 tests) |
| **RM-008..016** | Guest direct WhatsApp CTA (`ProductDetail.tsx`), single-slug fetch (`404`/`5xx`), `?store=` storefront isolation, guest `Cart.tsx` + `variant.color`, mobile `SellerLayout.tsx`, `NewProduct`/`EditProduct` fixes (status, numeric/custom sizes, `res.ok`, `getImageUrl`), in-modal Excel error (`Dashboard.tsx`), `StoreRegister.tsx` OTP-gated `INVITED -> ACTIVE` + safe error parser, `/forgot-password`, `Contact.tsx` `?intent=seller`, admin cross-links & `StoreReport` moderation, `Home.tsx` `?search=`, `Stores.tsx` schema, `sitemap.js` fallback fix, `logo-square.png` & `og-default.jpg` + `favicon.svg` contrast, `tsc -b` (0 errors) & `oxlint` (0 warnings) | `QA_PASSED` | `engineering`, `seo-growth`, `smm-content`, `business-marketing` | **`QA_PASSED`** (typecheck/lint/build + security/API suite) |

---

## 2. Controlled Release Gates (Immediate Pre-Deploy Sequence)

| ID | Gate | Status | Owner | Blocking Condition |
| :--- | :--- | :--- | :--- | :--- |
| **RM-017** | **Rotate Compromised Supabase DB Password & Purge Git History (`4d94f66`)** | `BLOCKED` *(Requires Founder)* | Founder + `devops` | Must complete in Supabase Dashboard + Render `DATABASE_URL` before production launch. |
| **RM-018** | **Verify Render/Vercel Production Env Vars & Delete `.env_prod`** | `BLOCKED` *(Requires Founder)* | Founder + `devops` | Confirm `CLOUDINARY_*`, `RESEND_API_KEY`, `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `VITE_*` in live dashboards. |
| **RM-019** | **Backup Supabase, Apply `stores/0004` (Port `5432`), Deploy & Run Manual E2E Smoke** | `DEPLOYMENT_READY` *(Approval-Gated)* | `devops` + Founder | Requires explicit Founder authorization + Section 6 E2E verification on staging/production. |

---

## 3. Post-Release Backlog (P2 / P3 & Growth)

| ID | Task / Initiative | Status | Owner | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **RM-020** | **Brand & UX Quick Polish (`P2`)** | `PLANNED` | `engineering` + `smm-content` | Regenerate `og-default.jpg` with full Azerbaijani diacritics (`ə, ğ, ı, ç, ş`), install GA4/privacy-friendly analytics, add `StoreFront` WhatsApp click tracking, make `whatsapp_number` required on `StoreRegister`, add inline store suspend/activate in `AdminDashboard.tsx`, soften remaining `"Sifariş Et"` wording in `Cart.tsx`/`Statistics.tsx`. |
| **RM-021** | **Edge/SSR Social Meta-Injector (`P1`/`P2`)** | `PLANNED` | `engineering` + `seo-growth` | Vercel Edge Middleware / SSR meta-injector so `/product/:slug` and `/store/:slug` render entity-specific OG images/titles to non-JS WhatsApp/Telegram bots. |
| **RM-022** | **Scale, Dependency Pinning & Auth Defense-in-Depth (`P2`)** | `PLANNED` | `engineering` + `devops` + `qa-security` | Pin `requirements.txt` versions, enable `DEFAULT_PAGINATION_CLASS` + UI pagination, add `token_blacklist` + cookie refresh endpoint, require OTP re-verification on `ProfileView` email change, move rate-limiting to shared Redis when multi-worker, add Sentry monitoring. |
| **RM-023** | **Phase 5 & 6 Growth Launch (`INVITED -> ACTIVE`, SMM & SEO)** | `PLANNED` *(Approval-Gated)* | `business-marketing`, `smm-content`, `seo-growth`, Founder, Finance | Gated on `RM-017`–`RM-019` and Founder sign-offs (`DEC-05`). |
| **RM-024** | **P3 Marketplace Enhancements** | `DISCOVERED` | `product-architect` + `engineering` | Multi-store seller switcher, per-product analytics table in `Statistics.tsx`, price/size/color filters & sorting, `AuditLog` admin viewer, `bulk_import` `ImageURL` fetching & `.xlsx` template download. |
