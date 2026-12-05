# AzCloth — Central Project Status

**Last Updated:** 2026-12-04 (10-role team + MVP plan; earlier entries from 2026-12-03)  
**Current Program Phase:** Release Readiness Audit Complete — Locally `QA_PASSED` (**50/50** backend + all frontend gates); **Production Verdict: `NOT READY`** until mandatory pre-release security, env, and migration gates clear  
**Master Release Audit:** [FINAL_RELEASE_AUDIT.md](FINAL_RELEASE_AUDIT.md)

---

## 1. Agent Team (10 roles, from 2026-12-04)

The team is defined in [AGENTS.md](../AGENTS.md) §2 and [`.claude/agents/`](../.claude/agents/). The prioritised backlog is [MVP_PLAN.md](MVP_PLAN.md). The previous 7-agent charters (`.agents/agents/`) were retired; the history below this section was written under that older structure.

| # | Agent | Current assignment |
| :--- | :--- | :--- |
| 0 | Orchestrator (main session) | Wrote MVP_PLAN.md from the 2026-12-04 audits; coordinating Phase A |
| 1 | `product-architect` | Owns MVP_PLAN.md acceptance criteria |
| 2 | `frontend-engineer` | Audited UX/UI and the mobile seller panel (2026-12-04) |
| 3 | `backend-engineer` | Audited API correctness and performance (2026-12-04) |
| 4 | `database-engineer` | Schema, index and migration review (2026-12-04) |
| 5 | `qa-test-engineer` | Gates every MVP_PLAN item |
| 6 | `security-engineer` | Security audit (2026-12-04) |
| 7 | `devops-engineer` | Infra and reliability audit (2026-12-04) |
| 8 | `seo-growth-specialist` | SEO, link-preview and analytics audit (2026-12-04) |
| 9 | `marketing-smm-specialist` | Seller-acquisition and copy review (2026-12-04) |

---

## 1a. MVP Week 1 status (2026-12-04)

| Branch | Items (MVP_PLAN) | Status | Evidence |
| :--- | :--- | :--- | :--- |
| `fix/week1-backend` | A1.1, A2.4, A2.5, A2.6, A3.1, A3.2, A3.3 + QA hardening (price/stock validators, AZ slug transliteration, slug retry) | **QA_PASSED** | 130 tests OK (SQLite), independent QA re-verify at `943faac`; new migration `products/0009` (global slug unique) |
| `fix/week1-frontend` | A1.2, A1.3, A4.2, M1, M2, M3 + Founder "ödənişsiz" wording + QA fixes | **QA_PASSED** | typecheck/lint/build pass at `cdc9f99`; static QA review; real-device (iOS/Android) check still to do |
| `ops/backup-and-api-domain` | B1 scripts, DNS runbook, GSC | Ready for Founder | GSC verified via existing TXT; Render `api` DNS value not yet obtained |

**Release readiness review (2026-12-04): NOT READY. Combined release (Phase 2 + Week 1) is `QA_FAILED`** because of a confirmed CSRF defect. See [release/WEEK1_RELEASE_READINESS.md](release/WEEK1_RELEASE_READINESS.md) for evidence, blockers B1–B6, the release sequence and approvals A-1 to A-14. The `ops` row above is outdated: `api.azcloth.store` has been live since 2026-12-04.

Not yet `DEPLOYMENT_READY`. Remaining gates:
- encrypted backup and restore drill (Founder runs `scripts/ops/backup_db.ps1`);
- Founder approval for production migrations `stores/0004` and `products/0009`, preceded by a duplicate-slug pre-check;
- `normalize_store_phones` dry run, then `--apply` (Founder approval);
- a real-device check at 375px;
- merging the branches and a Founder-approved deploy.

## 1b. Open Store Registration (2026-12-05)

| Branch | Feature | Status | Evidence |
| :--- | :--- | :--- | :--- |
| `feat/open-store-registration` | Founder-approved (2026-12-05) replacement of invite-link onboarding with open applications: `/store-register` -> email confirmation (`PENDING_EMAIL`) -> admin review (`PENDING`, "Yoxlamada") -> approve/activate (`ACTIVE`) or reject with mandatory reason (`REJECTED`) -> owner corrects and resubmits; application and rejection history is preserved; a store is not public until approved. Seller terms, contact copy and AGENTS.md updated. | **REVIEW_REQUIRED** (`IMPLEMENTING` -> `REVIEW_REQUIRED`) | Tasks 1-11 implemented; independent QA not yet run. **Not deployed.** |

Release gates: encrypted backup first; Founder approval for production migrations `stores/0005`-`0007`; backend and frontend must ship together (the old frontend does not understand the new store statuses).

- **Read-only pre-deploy check:** `SELECT count(*) FROM stores_store WHERE status='INVITED' AND owner_id IS NOT NULL` must return `0`. An owned `INVITED` store can no longer be verified to `ACTIVE` by the new code; resolve any such row with the Founder before deploying.
- **Deploy order:** backend first (Render; its build runs `migrate`), then verify `/api/health/` and `/api/admin/applications/` (as admin), then promote the Vercel frontend immediately. Never frontend first.
- **Smoke steps (phone):** one real test application that is rejected and resubmitted; and "apply, close the tab before entering the code, use *forgot password* -> the application appears in the admin queue".
- **Rollback:** rollback to the previous release is read-only safe (browsing, existing sellers, admin moderation), but store creation/onboarding is broken until roll-forward; prefer roll-forward. After `0005` the new NOT NULL columns (`city`, `district`, `other_url`, `store_type`, `admin_note`) have no DB default, so old code that creates `Store` rows (old invite creation, Django admin add) fails. Applicants in `PENDING_EMAIL`/`PENDING` are not handled by old code.

## 2. Final Verified Check Matrix (Post-Wave 2 Remediation, Observed)

| Check | Command | Outcome | Notes |
| :--- | :--- | :--- | :--- |
| **Backend Test Suite (`qa-security`)** | `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test --verbosity=2` | **PASS (Exit 0)** | **50/50 tests OK (`89.383s`)** (`19` email + `31` security/API/lifecycle tests); scratch SQLite deleted |
| **Django System Check** | `$env:DATABASE_URL="sqlite:///db.sqlite3"; venv\Scripts\python.exe manage.py check` | **PASS (Exit 0)** | `0 issues` |
| **Migration Parity & Rollback (`devops`)** | `makemigrations --check --dry-run` + isolated temp SQLite `migrate` / `migrate stores 0003` / `migrate` | **PASS (Exit 0)** | `No changes detected`; forward & reverse `stores/0004` verified cleanly |
| **Django Deploy Check (`qa-security`)** | `DEBUG=False`, dummy `SECRET_KEY`, `ALLOWED_HOSTS="api.azcloth.store"`, `manage.py check --deploy` | **PASS (Exit 0)** | `0 issues (0 silenced)` |
| **SECRET_KEY Fail-Safe (`devops`)** | `DEBUG=False`, `SECRET_KEY="django-insecure-test-key"`, `manage.py check` | **PASS (Exit 1)** | Raises `ImproperlyConfigured` |
| **Collectstatic Dry-Run (`devops`)** | `venv\Scripts\python.exe manage.py collectstatic --noinput --dry-run` | **PASS (Exit 0)** | `164 static files` |
| **Frontend TypeScript (`qa-security`)** | `npm --prefix frontend run typecheck` (`tsc -b --noEmit`) | **PASS (Exit 0)** | `0 errors` |
| **Frontend Linter (`qa-security`)** | `npm --prefix frontend run lint` (`oxlint`) | **PASS (Exit 0)** | `0 warnings, 0 errors` across 44 files |
| **Frontend Production Build (`qa-security`)** | `npm --prefix frontend run build` (`vite build`) | **PASS (Exit 0)** | `1,925 modules` built in `1.48s` |

---

## 3. Release Audit Additional Fixes Completed & Verified (Wave 2–3)

- **Stale Cookie `AllowAny` Fix (`apps/accounts/authentication.py`):** Expired/invalid `access_token` cookies no longer return `401` on public/auth endpoints.
- **Image Spoofing & Pixel-Bomb Guard (`api/validators.py`):** Restricted decoded `img.format` to `JPEG`/`PNG`/`WEBP` and capped pixels at `25_000_000`.
- **OTP-Gated Store Activation (`api/auth_views.py`):** `StoreRegisterView` keeps `Store.STATUS_INVITED` until `VerifyEmailView` confirms OTP, then transitions `INVITED -> ACTIVE`; `is_active` enforced on `VerifyEmailView` & `PasswordResetConfirmView`. *(Superseded 2026-12-05 by §1b: OTP confirmation now moves `PENDING_EMAIL -> PENDING`; `ACTIVE` requires admin approval.)*
- **Suspended Seller Product Mutation Block & Null/Length Guards (`api/seller_views.py`):** `SUSPENDED` sellers get `403` on product writes; null/overlength `name`/`size`/`color` return `400` instead of `500`.
- **Review/Report Integrity (`api/views.py`):** Self-reviews blocked (`400`); reports restricted to active stores & published active-store products (`404`).
- **Frontend & Brand Assets (`frontend/`):** Added `logo-square.png` & `og-default.jpg` + dark `favicon.svg` backdrop; wired `Home.tsx` `?search=`; fixed `StoreRegister.tsx` error parser; added `res.ok` guards across `EditProduct.tsx` (plus numeric/custom sizes), `Profile.tsx`, `Settings.tsx`, `AdminReports.tsx`; moved Excel import error into `Dashboard.tsx` modal; added `?intent=seller` curated onboarding guidance to `Contact.tsx`; *(superseded 2026-12-05 by open applications: the guidance now points to `/store-register` with admin review)*; added admin cross-links; cleaned `sitemap.js` fallback & `Stores.tsx` schema.

---

## 4. Remaining Blockers & Founder Gates

- **Production Verdict:** **`NOT READY`** until Founder completes:
  1. Rotate compromised Supabase PostgreSQL password (`4d94f66` `test_db.py`) + optional Git history purge.
  2. Verify/set live Render & Vercel env vars (`CLOUDINARY_*`, `RESEND_API_KEY`, `SECRET_KEY`, `GOOGLE_CLIENT_ID`, `VITE_*`) and remove local `.env_prod`.
  3. Approve Supabase snapshot + migration `stores/0004` via port `5432` + Render/Vercel deployment + manual E2E smoke test (`FINAL_RELEASE_AUDIT.md` §6).
  4. Approve growth gates (Instagram handle `@azcloth.store`, `og-default.jpg` diacritic polish, legal review, pricing/budget, outreach start).
