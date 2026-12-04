# AzCloth — Architecture, Security & Business Decision Log

**Document Owner:** Chief Orchestrator & Technical Program Director  
**Last Updated:** 2026-12-04 (added DEC-P01, future retirement of invitation-link onboarding); 2026-12-03 (Post-Independent Release Readiness Audit; corrected after independent repository verification — see DEC-T07, DEC-T08, DEC-01)

---

## 1. Confirmed Baseline Governance Decisions (`ENFORCED`)

| ID | Decision | Rationale & Evidence |
| :--- | :--- | :--- |
| **DEC-B01** | **Non-Checkout Discovery + Direct WhatsApp Model** | Zero internal checkout, payment, or delivery settlement. Guest direct WhatsApp CTA on `ProductDetail.tsx`, storefront WhatsApp links, and guest-accessible inquiry `Cart.tsx` verified. |
| **DEC-B02** | **Curated Seller Onboarding (`INVITED -> ACTIVE`)** | Self-service seller registration and `CLAIMED` flow are out of bounds. `Store.STATUS_CHOICES` removes `STATUS_CLAIMED`; `StoreRegisterView` keeps `INVITED` until OTP verification (`VerifyEmailView`), then transitions `INVITED -> ACTIVE`. |
| **DEC-B03** | **2-Person Operating Model (Founder + Finance)** | Outreach, SMM, and QA workflows are sized for 2 active members with zero fabricated revenue/metrics. |
| **DEC-B04** | **Independent QA & DevOps Gates** | `qa-security` verified **50/50** isolated SQLite tests + frontend checks (`QA_PASSED`); production deploy & DB mutations remain strictly Founder-gated. |

---

## 2. Technical & Architectural Decisions Executed Autonomously (Phase 2 + Release Audit)

| ID | Topic | Decision Taken | Reasoning & Backward Compatibility |
| :--- | :--- | :--- | :--- |
| **DEC-T01** | **Legacy Django HTML Routes (`config/urls.py`)** | **Unmounted** `/`, `/accounts/`, `/seller/`, `/admin/`, `/reviews/`, keeping `/django-admin/`, `/api/`, and JSON root `""`. | Eliminated `VULN-08`/`VULN-15` (`wholesale_tiers` crash, weak OTP, `STATUS_CLAIMED`, DOM XSS) without affecting React SPA or `/api/`. |
| **DEC-T02** | **Cookie-JWT CSRF & Stale Cookie Resilience** | Enforced `CSRFCheck` on unsafe cookie-authenticated methods; caught `InvalidToken`/`TokenError` on cookie lookup to return `None` (`apps/accounts/authentication.py`). | Prevents CSRF (`SameSite=None`) AND prevents expired/rotated cookies from breaking `AllowAny` endpoints (`401`), while invalid `Authorization: Bearer` headers still fail `401`. |
| **DEC-T03** | **Product Slug Collision Resolution** | Enforced globally unique product slugs on creation (`SellerProductCreateSerializer` + `Product.save()`) + added `?store=<slug>` exact filter. | Eliminates cross-store collisions with zero breaking URL changes. |
| **DEC-T04** | **Canonical Hostname (`www.azcloth.store`)** | Standardized on `https://www.azcloth.store` with apex `azcloth.store` → `www` `301` redirect (`vercel.json`). | Aligns `vercel.json`, `sitemap.js`, `robots.txt`, and `index.html`. |
| **DEC-T05** | **OTP-Gated Store Activation (`StoreRegisterView` -> `VerifyEmailView`)** | Keep `store.status = INVITED` during `StoreRegisterView` (with `invitation.is_revoked = True` after email send) and transition `INVITED -> ACTIVE` inside `VerifyEmailView`. | Prevents unverified/abandoned registrations from publishing empty `ACTIVE` stores while keeping invite-link single-use and email-failure rollback intact. |
| **DEC-T06** | **Render 512 MB Gunicorn Tuning (`DEPLOYMENT.md`)** | Documented `--workers 1 --threads 4 --timeout 60` for 512 MB Render instances (`--workers 2` only for `>=1 GB`). | Prevents `pandas`/`openpyxl` OOM during concurrent Excel bulk imports. |
| **DEC-T07** | **Final Release Verdict (`FINAL_RELEASE_AUDIT.md`)** | Declared **`NOT READY`** for unattended production release despite local **`QA_PASSED` (50/50)**. | Evidence-based rigor: the historical Supabase PostgreSQL password (`4d94f66`) was exposed on a publicly readable GitHub repository; its rotation is **Founder-reported but `NOT VERIFIED`** by independent evidence; live Render/Vercel env vars are `NOT VERIFIED`; and `stores/0004` is not yet applied on Supabase. *(Corrected: an earlier revision of this row said "unrotated", contradicting DEC-01.)* |
| **DEC-T08** | **Phase 2 Work Restored onto Clean History** | Phase 2 working-tree changes and commit `deb1377` were backed up to `AzCloth_2-wip-backup-2026-12-03` and restored onto branch **`phase2-restore`** in `AzCloth_2-clean` (6 commits on clean `main` `fce41cf`, ending `4cbe418`). `.gitignore` hardening (`.env_prod`, `*.sqlite3`, `.playwright-mcp/`) was committed first because the clean history's `.gitignore` did not ignore `.env_prod`. | `VERIFIED`: all 229 files match the original working tree; 0 occurrences of the leaked password or `test_db.py` in any clean commit; 50/50 backend tests, `check`, `makemigrations --check`, `tsc`, `oxlint` and `vite build` pass on `phase2-restore` (local SQLite, mocked externals). Clean `main` itself is unchanged; nothing pushed. |

---

## 3. Actions & Business Decisions Requiring Explicit Founder Authorization

| ID | Topic | Required Founder Action |
| :--- | :--- | :--- |
| **DEC-01** | **Compromised PostgreSQL DB Password (`DATABASE_URL`) & Git History Cleanup** *(Rotated; Remote Purge Pending Approval)* | **Credential Scope (`VERIFIED`):** Django uses `DATABASE_URL` (`psycopg2-binary`) exclusively (`config/settings.py:100-106`); zero Supabase API keys (`publishable` / `secret` / `service_role`) or SDKs are installed or used in the repo. Do **not** assume Supabase API keys are compromised due to `test_db.py`; only rotate an API key if independently exposed.<br>**Founder-Reported (`NOT VERIFIED` — no dated evidence recorded):** Founder rotated Supabase PostgreSQL password, updated Render `DATABASE_URL` (Render deploy succeeded), and updated local `.env`. Record evidence (e.g., Supabase dashboard password-change timestamp) before treating this as verified.<br>**Exposure (`VERIFIED` 2026-12-03 via anonymous `git ls-remote`):** the GitHub repository is readable without credentials and exposes `refs/pull/1/head` (`74984a6`) and `refs/pull/2/head` (`dcb600a`), both descending from `4d94f66`. These PR refs cannot be removed by force-push; treat the old password as publicly disclosed regardless of history cleanup.<br>**Local Work (`VERIFIED`):** Locally, `devops` created bare mirror backup `c:\Users\Shocker\Projects\AzCloth_2-backup-2026-12-03.git` (`fsck` exit 0) and rewrote all 4 branches / 40 commits in `c:\Users\Shocker\Projects\AzCloth_2-clean` (`git-filter-repo --path test_db.py --invert-paths`, `reflog expire`, `gc --prune=now --aggressive`). `qa-security` verified **0** occurrences of `test_db.py` or old password across all **484 / 484** objects; `engineering` verified bit-for-bit tree parity (`0` mismatches, all 71 working-tree entries in `AzCloth_2` preserved untouched). Independently re-verified 2026-12-03: 40/40 rewritten commits have identical trees (minus `test_db.py`) and metadata. Note: the mirror backup and clean rewrite predate commit `deb1377` (original `HEAD`); it was carried over via DEC-T08. The mirror still contains the leaked password — keep it private/offline.<br>**Remaining Founder-Gated Action:** Approve remote GitHub cleanup from `AzCloth_2-clean` (which has no remote configured; do not `fetch` the old history into it): add `origin`, push `phase2-restore` as `main` with an explicit lease (`git push --force-with-lease=main:e7b4edf6ce91747f03e2b0e38d4d4cf152bfca58 origin phase2-restore:main`), delete merged remote branches `feat/seo-lite`, `feat/whatsapp-contact`, `fix/email-delivery`, and request **GitHub Support** removal of PR `#1`/`#2` refs and cached views (required, not optional). |
| **DEC-02** | **Verify Live Render/Vercel Env Vars & Remove `.env_prod`** *(P0)* | Verify all 19 Render + 2 Vercel env vars (including `CLOUDINARY_*`, `RESEND_API_KEY`, `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `VITE_*`), confirm Resend domain verification, and delete local `.env_prod`. |
| **DEC-03** | **Approve Supabase Migration (`stores/0004`) & Production Deploy** *(P0)* | Authorize Supabase backup, port `5432` `migrate`, Render/Vercel deploy, and manual E2E smoke test (`FINAL_RELEASE_AUDIT.md` §§5–6). |
| **DEC-04** | **Monitoring Tooling (Sentry + Uptime)** | Approve Sentry free tier + external uptime monitoring on `/api/health/` and `www.azcloth.store`. |
| **DEC-05** | **Official Social Handles, Legal Review & Growth Launch** | Confirm `@azcloth.store` handle (avoiding `@azclothfactory` collision), supply `siteConfig.links`, approve `og-default.jpg` diacritic regeneration, review legal entity wording, select monetization/pilot budget tier, and approve outreach/SMM launch. |

---

## 4. Recorded Future Product Decisions (direction set, not scheduled)

| ID | Decision | Status & Constraints |
| :--- | :--- | :--- |
| **DEC-P01** | **Invitation-link store onboarding will be discontinued in a future phase** (Founder, 2026-12-04). Today a store can only be created by an admin-generated invitation link (`/store-register?token=…`). | **`RECORDED — NOT APPROVED FOR IMPLEMENTATION`.** The replacement onboarding workflow is **not yet decided**. Until a replacement is approved: do **not** remove or change invitation endpoints, UI, database fields or related code; current onboarding behaviour stays exactly as it is; **admin-controlled store creation and activation remains the governing principle** (DEC-B02 stays `ENFORCED`, and self-service registration / `CLAIMED` remain out of bounds). Impact map of everything a future removal would touch: [product/INVITATION_ONBOARDING_RETIREMENT.md](product/INVITATION_ONBOARDING_RETIREMENT.md). |
