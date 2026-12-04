# Week 1 Release Readiness Plan

**Date:** 2026-12-04
**Prepared by:** orchestrator, with `qa-test-engineer`, `database-engineer` and `devops-engineer`.
**Scope:** read-only investigation and planning. Nothing in production was changed while preparing this document.

> **Status update 2026-12-04 (evening).** Approval A-1 is complete and QA re-ran on the **combined** tree.
> - **Fixed on local branches:**
>   - B1 CSRF (`12f81d0`), B2 option A: keep the 7-day token (`51fae97`), B3 pinning (`0f3287e`), B4 backup scripts (`6caeec1`, `f132026`, `f706495`).
>   - F1 login-CSRF (`98069c2`).
>   - The X-Forwarded-For spoofing fix (`f5e1130`).
>   - **B7: stranger's number removed** from code and docs (`138e1c8`, `804c416`).
> - **Synthetic PG17 drill:** PASSED, and the 4 negative cases fail correctly (see `docs/runbooks/DB_BACKUP.md`).
> - **Independent QA of backend + frontend + ops merged:** **QA_PASSED**.
>   - Merges: 0 conflicts.
>   - Backend: 180 tests OK; `check` OK; no missing migrations.
>   - Frontend: `npm ci`, typecheck, lint and build all pass.
>   - The number appears 0 times in code or the bundle.
>   - Confirmed defects: none.
> - **New conditions before deploy:**
>   - **C1 `NUM_PROXIES`:** the fix assumes Render appends the client IP once. If that's wrong, all users share one OTP rate-limit bucket. Verify against production request logs; set the Render env var only if it isn't 1 (Founder approval).
>   - **C2:** password login has **no rate limit** (MVP A3.4, still open; not a regression).
>   - **C3:** npm audit shows 2 high advisories in react-router ≤7.18.4. They concern SSR and turbo-stream, so they're probably not exploitable in this SPA. Pre-existing; bump in a follow-up.
>   - **C4:** the Contact form now opens the phone's mail app (`mailto:`). Check it on a real phone at 375 px.
> - **Branch tips:** backend `f5e1130`, frontend `804c416`, ops `f706495`.
> - **A-2 done (Founder approved 2026-12-04):** local branch `release/week1` = `fix/week1-backend` + `fix/week1-frontend` + `ops/backup-and-api-domain` (merge commits, worktree `AzCloth_2-clean-release`). Its tree differs from the QA-tested merged tree only in this document, so the QA_PASSED result covers all code. Not pushed.
> - **Next approval:** A-3 (build the GitHub-compatible release branch on top of `origin/main` in the original repo, local only).

**Overall verdict (morning, superseded by the update above): NOT READY.**
- 4 release blockers must be fixed first; they are code and script changes.
- Then 3 infrastructure decisions are needed (deploy path, migration mechanism, Render plan).
- Every production step below needs its own Founder approval.

---

## 0. The most important facts

1. **The release is Phase 2 plus Week 1, not only Week 1.**
   - Production runs commit `e7b4edf`, the same commit on both Render and Vercel.
   - The Week 1 branches are built on `phase2-restore`. That branch contains the Phase 2 work, which was **never deployed**:
     - 92 files, about 9,100 lines added;
     - auth and cookie changes, `settings.py`, `vercel.json`;
     - legacy page routes removed;
     - migration `stores/0004`.
   - Week 1 adds another 15 commits on top.
2. **There is no deploy path from these branches yet.**
   - Render and Vercel both build from GitHub `asifpirimov/Azcloth` `main`.
   - The Week 1 branches live in `AzCloth_2-clean`. Its history was rewritten to remove the leaked password, and it **has no remote**.
   - Pushing its history would need a force-push, which is on hold.
   - **Safe route:** the clean repo's `main` has exactly the same files as production `e7b4edf`, except that `test_db.py` is deleted. The release can therefore be added as normal commits on top of GitHub `main`. No history rewrite and no force-push is needed.
3. **QA verdict for the combined release: QA_FAILED.** One confirmed functional defect (CSRF, §5 B1) and two release risks (12-hour token, unpinned dependencies). Each branch on its own still passes its tests, build and lint.

---

## 1. Current production state (verified 2026-12-04, read-only)

> **Update 2026-12-04 15:15, emergency hotfix on the Founder's instruction ("immediately delete it").**
> - The floating WhatsApp button opened a chat with a stranger's number (`9945070…57 (redacted: a private person's number)`).
> - Vercel production was rolled back to `dpl_Ao6Ef9RCar2rRBtZZMTpMYQ7FzuP` (commit `387676c`, from before the WhatsApp-support PR).
> - Verified: 0 occurrences of the number in the live bundle `index-CM2lyxqh.js`; no `wa.me` links on /contact or /stores; data loads.
> - Side effect: that build calls `https://azcloth.onrender.com`, not `api.azcloth.store`. Both work.
> - The rows below describe the state **before** the hotfix. The release must include fix B7.


| Area | Evidence | Result |
| :--- | :--- | :--- |
| API domain | `CN=api.azcloth.store`, Google Trust Services WE1, valid until 2027-03-04; HTTP redirects to HTTPS (301) | OK |
| API data | `GET /api/products/` 200 in 0.36 s; `/api/stores/` 200 | OK |
| Frontend | www and apex serve `index-CphYMGbF.js`; 58 references to `api.azcloth.store`, 0 to onrender; apex redirects to www (308) | OK |
| CORS | Preflights for `auth/login`, `auth/google` and `auth/refresh` allow `https://www.azcloth.store` and `https://azcloth.store` with credentials. `https://evil.example.com` gets no CORS header. | OK |
| Auth guards | Without login, `auth/profile`, `seller/store` and `admin/dashboard` return 401 | OK |
| Google login config | The live bundle contains a Google client ID. It comes from the code fallback in `App.tsx:34`, because Vercel has no `VITE_GOOGLE_CLIENT_ID`. | OK. This **corrects** my earlier report, which said the ID was missing. |
| Login and sign-in flows | Not exercised; they need the Founder's accounts | **Founder to test** |
| API security headers | HSTS (1 year, preload), `X-Frame-Options: DENY`, nosniff, `Referrer-Policy`, `COOP` | OK |
| `/django-admin/` | Login page is public (200). 0 users have `is_staff`, so nobody can log in there. | Low risk; already the case before the switch |
| Render | `Azcloth`, **Free** plan, Frankfurt, auto-deploy **OFF**, branch `main`, live deploy `dep-dc8lhqqjnfac73e832qg` = `e7b4edf`. Build command includes `migrate`. No health check path. No build cache. | As documented |
| Vercel | `VITE_API_URL` (sensitive, production+preview) = `https://api.azcloth.store`. Live: `dpl_7Q8MjHbLLPTDuaWm8BmNMiyRu6yg`. Auto-assign of production domains **OFF**. | OK |
| Frontend rollback | `dpl_AmECnUhaqi9PZhNNiEJkgAUoHfxP` (calls onrender) is READY and a rollback candidate. `azcloth.onrender.com` still works. | **Ready** |
| Env vars | Names unchanged between production and the release, on both backend and frontend. Values not inspected. | OK, but the SECRET_KEY must be checked (§5 B5) |
| Database | Postgres 17.6. Migrations applied: stores up to 0003, products up to 0008; common and reports already applied. | As expected |
| Database data | 7 users (1 ADMIN, 2 BUYER, 4 SELLER); 8 stores (1 ACTIVE, 3 INACTIVE, 4 INVITED; **0 CLAIMED**); 31 products (30 DRAFT, 1 PUBLISHED, but that one is in a non-active store), so **0 products are publicly visible**; 0 store reports; 4 open invitations; 0 duplicate slugs; 0 empty slugs; 0 variants priced ≤ 0 or below one qəpik; 2 stores have WhatsApp numbers, 0 in `994…` format | See §7 |
| Supabase advisors | RLS on with no policies on 27 tables (INFO, intended). **WARN:** `public.rls_auto_enable()` is SECURITY DEFINER and can be called by `anon` and `authenticated` users via `/rest/v1/rpc` | Should fix (§8 A-12) |
| Extensions | All are in `extensions`, `vault` or `pg_catalog`. None in `public`. | Backup is safe |

---

## 2. Backup and restore readiness. Verdict: **READY WITH FIXES**

Review by `database-engineer` and `devops-engineer`, static plus gpg tests on fake data.

**What is sound:**
- pg_dump 17 runs in Docker, against Postgres 17.
- The URI is typed into a hidden prompt, passed to Docker by name only, and never put on a command line.
- Encryption is AES256. Confirmed with `gpg --list-packets`: cipher 9, with MDC.
- A SHA-256 file is written.
- Output goes outside the repo, and the restore drill runs in a local container.
- gpg 2.4.8 is found through the Git fallback path.

**Must-fix before the production backup:**

| # | Problem | Fix |
| :--- | :--- | :--- |
| M1 | After a pg_dump, row-count or gpg failure, or Ctrl+C, the **unencrypted dump stays in the backups folder** | One try/finally that always deletes the plaintext |
| M2 | gpg-agent caches the passphrase for 10 minutes, so a drill soon after the backup **never checks the saved passphrase** | `--no-symkey-cache` on both encrypt and decrypt |
| M3 | `docker rm -f` without `-v` leaves an anonymous volume holding **restored production data unencrypted** | `docker rm -f -v` |
| M4 | The drill drops and recreates `public` before restoring, so pg_restore almost certainly reports "schema public already exists" every time. The drill only warns, so missing constraints could still read as PASSED. | `--clean --if-exists --exit-on-error --single-transaction`; a non-zero exit means FAILED |
| M5 | psql runs without `ON_ERROR_STOP`, so a failed count query exits 0 | `-v ON_ERROR_STOP=1` plus an exit-code check |

**Should-fix** (cheap, folded into the same patch):
- `PGSSLMODE=require`.
- URI checks: no whitespace, no `[YOUR-PASSWORD]` placeholder, must be the session pooler on port 5432.
- `pg_restore --list` and a size line before encrypting.
- `pg_isready -h 127.0.0.1`.
- Print the `django_migrations` rows for stores and products in the drill.
- Runbook: pre-pull the image, don't use PowerShell ISE, percent-encode special characters in the password.

**Prerequisites:**
- Docker Desktop running. The `postgres:17` image is already pulled; it was pulled on 2026-12-04 for the local migration rehearsal.
- About 144 GB free on C:.
- Normal PowerShell 5.1, not ISE.
- Session pooler URI on port 5432 (not 6543), with the password percent-encoded.

**Restore check after the fixes:**
- checksum;
- pg_restore with no errors;
- per-table row counts;
- `django_migrations` shows stores 0003 and products 0008.

Nice-to-have: compare constraints, indexes and sequences, and per-table checksums.

---

## 3. Migration verdicts

Rehearsed on a **local Postgres 17** container. It was built with the production code (clean `main`) and has the same constraint and index names as production (`products_product_store_id_slug_3d1554e5_uniq`, `products_product_slug_70d3148d[_like]`). The SQL below is from `sqlmigrate` against that container.

### 3.1 `stores/0004_storereport_resolved_by_storereport_reviewed_at_and_more`. Verdict: **SAFE TO APPLY, BUT TIED TO THE CODE DEPLOY**

- **Origin:** Phase 2 (`ec2e03b`). Depends on `stores.0003` and the user model.
- **Forward SQL** (one transaction):
  - `ADD COLUMN resolved_by_id bigint NULL` with an FK to `accounts_user` and an index;
  - `ADD COLUMN reviewed_at timestamptz NULL`;
  - `ADD COLUMN status varchar(20) DEFAULT 'OPEN' NOT NULL`, then `ALTER COLUMN status DROP DEFAULT`;
  - the `Store.status` choices change (CLAIMED removed, INACTIVE added) produces no SQL.
- **Production data:** 0 store reports and 0 CLAIMED stores. Runtime is instant.
- **Rehearsal:** forward OK, reverse OK, re-apply OK.
- **Compatibility (confirmed in the rehearsal):**
  - **The current production code, run against the migrated schema, fails to create a store report:** `IntegrityError: null value in column "status" … violates not-null constraint`.
  - **New code before the migration:** every store-report query fails because the columns are missing.
  - So migration and code must go out together, with the migration immediately before the new code takes traffic.
  - Only store reports are affected; there are 0 rows today and they are rarely created.
- **Reverse:** `migrate stores 0003` drops the 3 columns. That loses only report-workflow data written after the release. Run it with the release code, because the old code doesn't have the 0004 file.

### 3.2 `products/0009_product_slug_globally_unique`. Verdict: **SAFE TO APPLY**, after a fresh duplicate check

- **Origin:** Week 1 (`a06d92d`). Depends on `products.0008`.
- **Forward SQL** (one transaction):
  - `DROP CONSTRAINT products_product_store_id_slug_3d1554e5_uniq`;
  - `DROP INDEX IF EXISTS products_product_slug_70d3148d` and `…_like`;
  - `ADD CONSTRAINT products_product_slug_70d3148d_uniq UNIQUE (slug)`;
  - `CREATE INDEX products_product_slug_70d3148d_like … varchar_pattern_ops`.
- **Production data:** 0 duplicate slugs across stores, 31 rows. The exclusive lock lasts milliseconds.
- **Rehearsal:**
  - Forward, reverse and re-apply all OK.
  - **Duplicate guard tested:** with two stores sharing one slug, 0009 fails with `could not create unique index … Key (slug)=(same-slug) is duplicated`. Postgres rolls everything back: the old constraint stays, and the migration is not recorded.
  - After the duplicate was removed, it applied cleanly. A failed attempt cannot damage production.
- **Compatibility:** old code against the new constraint keeps working. Old slugs are `slugify(name)-<6 hex>`, so a collision is very unlikely, and if one happened it would be a single 500 error, not data loss.
- **Reverse:** `migrate products 0008` restores the per-store unique constraint and the plain index, with **no data loss**. It always succeeds, because globally unique slugs are also unique per store.

### 3.3 No other pending migrations

`makemigrations --check` reports "No changes detected". The release adds only these two migration files.

---

## 4. Render build command and migration mechanism (draft, NOT applied)

| Setting | Current | Proposed |
| :--- | :--- | :--- |
| Build Command | `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` | `pip install -r requirements.txt && python manage.py collectstatic --noinput` |
| Pre-Deploy Command | *(only on paid instances)* | `python manage.py migrate --noinput` |
| Health Check Path | *(empty)* | `/api/health/` (exists only in the release code; set it **after** the release is live) |
| Plan | Free | Starter (Founder already decided to pay; this is a billing action) |

**Why Pre-Deploy:**
- Render runs it after the build and before the new instance takes traffic.
- If it fails, the deploy stops and the old version keeps serving.
- That fits the "migration immediately before code" requirement in §3.1.
- The Free plan has **no Pre-Deploy command and no Shell**.

**If the plan is not upgraded:**
- Keep `migrate` in the build command **for this one release**, after a fresh backup and a duplicate check.
- It runs at the end of the build. If it fails, the build fails, the old code stays live, and each migration rolls back cleanly.
- The cost: between migrate and instance switch-over (about 1 minute), old code serves against the new schema, and store-report creation fails during that window.
- Remove `migrate` from the build command right after the release.

**Today's change, if approved separately:** removing `migrate` from the build command is just a dashboard edit. It doesn't redeploy unless *Save and deploy* is chosen. It prevents an accidental manual deploy from migrating production.

---

## 5. Release blockers (must be fixed before any production step)

| # | Blocker | Evidence | Proposed fix (needs approval to implement) |
| :--- | :--- | :--- | :--- |
| **B1** | **CSRF defect (confirmed).** `CookieJWTAuthentication` now enforces CSRF on unsafe requests authenticated by cookie (`apps/accounts/authentication.py:36-38`). The frontend sends every fetch with cookies (`main.tsx:9`) and has no CSRF token. `track_view` and `track_whatsapp` (`ProductDetail.tsx:98,193`, `Cart.tsx:324`) and `auth/google`, `auth/register`, `auth/store-register`, `auth/verify-email` send no Bearer header. | QA probe: `403 CSRF Failed: CSRF cookie not set` when a valid access cookie is present. Now that the API is same-site with www, browsers send that cookie. | Use **no authentication** on the tracking and anonymous auth endpoints (`authentication_classes = []`), and add tests that run with `enforce_csrf_checks=True`. Small backend-only change. |
| **B2** | **Access token cut from 7 days to 12 hours, with refresh-token rotation, but the frontend never refreshes and has no 401 handling.** | `settings.py:261,268` against production `:207,214`. No `auth/refresh` or 401 handling in `frontend/src`. | Option A (recommended for this release): keep the 7-day access token and no rotation (config only). Option B: add 401 handling that refreshes or logs out (frontend; a Week 2 item, A2.1). **Founder decision.** |
| **B3** | **Unpinned dependencies plus a no-cache build.** Each Render build installs whatever versions are newest that day. QA tested Django 5.2.17, DRF 3.18.1, simplejwt 5.5.1, pandas 3.0.6, Pillow 12.3.0 and so on, on local Python 3.14.2; Render's Python version is not pinned. | `requirements.txt` has 12 unpinned packages; there is no `.python-version`. | Pin the exact tested versions and add `.python-version`, after checking which Python Render currently uses. Small change; pulls MVP item A3.6 forward. |
| **B4** | **Backup script must-fixes M1–M5** | §2 | Patch the scripts as proposed by `database-engineer`. |
| **B5** | **SECRET_KEY startup guard.** The release refuses to start if `SECRET_KEY` is empty or starts with `django-insecure-`. | QA reproduced the `ImproperlyConfigured` error. | **Founder checks** in Render (I must not read the value): the key is long, random and not `django-insecure-…`. No change if it's fine. |
| **B6** | **No deploy path** (§0.2) | The clean repo has no remote; Render and Vercel build from GitHub `main` | Build a `release/…` branch from `origin/main` (`e7b4edf`) whose files equal the release tree, with `test_db.py` deleted. Push it, open a PR, merge normally. |
| **B7** | **Wrong WhatsApp number (Founder-reported 2026-12-04).** `frontend/src/config/site.ts` hardcodes `9945070…57 (redacted: a private person's number)`. It is not AzCloth's number: it opens a chat with a stranger. It is used by the floating button, WhatsAppCard, the OTP help link, the store-register help link and the Contact form. It is present on every release branch. | `git grep for the number` on fix/week1-frontend, fix/week1-backend and phase2-restore | Port the hotfix (empty number, `hasSupportWhatsApp()` guard, floating button removed, Contact form switched to email) into the release. Add a verified AzCloth number only when the Founder provides one. |

**Not blockers, but known:**
- **Reviewer names during the deploy gap.** The old frontend against the new backend shows blank reviewer names until the frontend ships.
- **Stricter validation.** Seller settings now validate WhatsApp numbers, so a seller with an invalid stored number gets a 400 when saving. Run `normalize_store_phones` as a dry run first.
- **Legacy page routes removed.** The Django page routes (`/accounts/`, `/seller/`, `/admin/`, `/` marketplace) no longer exist; `/` returns JSON. Neither SPA uses them.
- **No frontend tests.** There is no frontend test runner, so Week 1 UI work is covered only by typecheck, lint, build and a static review. Real-device checks are essential.
- **Bundle size.** The main JS chunk is 505 kB (135 kB gzip), over Vite's 500 kB warning.

---

## 6. Branches, tests and deployment order

| Check | Result |
| :--- | :--- |
| Backend `fix/week1-backend` @ `943faac` | 130 tests OK (128.7 s, SQLite); `check` OK (only W004); `makemigrations --check`: no changes; `collectstatic` (DEBUG=False): 164 files; `check --deploy`: only the test-key warning |
| Frontend `fix/week1-frontend` @ `cdc9f99` | `npm ci`, typecheck, lint and build all pass |
| Merge | `merge-tree` is clean for backend+frontend and for each branch onto `mvp/agent-team-plan`. No file overlap (backend 11 files, frontend 22). |
| Django version | Local venv is 5.2.17, the same as production. This **corrects** earlier notes that said 5.0.1. |
| New env var names | None |

**Deployment order: backend (with migrations) first, then the frontend right after.**
- Old frontend against new backend: works; reviewer names are blank (cosmetic).
- New frontend against old backend: broken. Password reset returns 404, store-report actions return 404, new seller settings fields are lost, and publishing on create is ignored.

---

## 7. Discrepancies between documentation and production

1. **PROJECT_STATUS §1a** says "Render `api` DNS value not yet obtained". In reality `api.azcloth.store` has been live since 2026-12-04 and the frontend uses it. The `devops-engineer` charter ("frontend calls onrender; api doesn't exist") and the memory notes were also stale; the memory has been updated.
2. **PROJECT_STATUS** marks the Week 1 branches `QA_PASSED`. That holds for each branch alone; the **combined release is QA_FAILED** (B1).
3. **PROJECT_STATUS §2** says migration rollback was verified on SQLite only. It has now been rehearsed on Postgres 17 (§3).
4. **PROJECT_STATUS §4** asks for a "Supabase snapshot". The Free plan has no managed backups, so the backup script is the only backup.
5. **The documents treat Phase 2 as release-audited, but it was never deployed.** Production is `e7b4edf`. The Week 1 status reads as if only Week 1 would ship.
6. **The documents assume the branches can be deployed.** They can't until B6 is done.
7. **PROJECT_STATUS §4.1** still lists the password rotation as open. The Founder reported it done on 2026-12-03, and the Render redeploy timing is consistent with that. I cannot verify it without the secret.
8. **PROJECT_STATUS §4.2** says "remove local `.env_prod`". It is **still present** in `AzCloth_2`; it's gitignored and I didn't open it.
9. **My earlier reports said** "Vercel lacks `VITE_GOOGLE_CLIENT_ID`, so Google sign-in may be broken". **Wrong:** the code has a fallback ID and the live bundle contains it.
10. **The public site shows 0 products.** The only PUBLISHED product belongs to a non-active store, and the single ACTIVE store has 0 products. Nothing in the docs mentions this. It is a launch blocker on the business side, not the technical side.
11. **WhatsApp numbers:** 2 stores have one, and neither is in `994…` format.

---

## 8. Exact release sequence

**Every step marked (A) needs its own Founder approval at the time it is executed.** An approval for one step does not cover the next.

### Phase 1: fix the blockers (local, no production impact)
1. **(A-1)** Implement B1 (CSRF), B3 (pinning) and B4 (backup script fixes) on their branches. For B2, the Founder chooses Option A or B.
2. Independent QA re-runs on the **merged** release tree: backend tests including new CSRF tests, frontend checks, a local Postgres migration rehearsal, and a browser end-to-end pass at 375 px against a local backend. The target is `QA_PASSED` for the release candidate.
3. **(A-2)** Merge `fix/week1-backend` and `fix/week1-frontend` (plus the fixes) into a local release branch in the clean repo. Local only, no push.
4. **(A-3)** Build the GitHub-compatible release branch in the original repo, starting from `origin/main` (`e7b4edf`). Apply the release tree as normal commits and delete `test_db.py`. Check that `git diff` against the clean release tree is empty. Local only.

### Phase 2: backup and pre-checks
5. **(A-4)** Founder runs the patched `backup_db.ps1`, then `restore_drill.ps1`. Required result: `RESTORE DRILL: PASSED`, with `django_migrations` at stores 0003 / products 0008. Then copy the backup to a second location.
6. Read-only pre-checks immediately before deploy: duplicate slugs = 0, CLAIMED stores = 0, and confirm migration state. (These are aggregate SELECTs, which my standing rules already allow.)
7. Founder checks SECRET_KEY in the Render dashboard (B5).

### Phase 3: Render configuration
8. **(A-5)** Upgrade Render to a paid instance (billing; Founder does it in the dashboard).
9. **(A-6)** Change the Render Build Command to remove `migrate`, and set the Pre-Deploy Command to `python manage.py migrate --noinput`. Save **without** deploying.
   - If A-5 is declined: keep `migrate` in the build command for this release only, and accept the 1-minute store-report gap.

### Phase 4: code to GitHub
10. **(A-7)** Push the `release/…` branch to GitHub. This is a normal push of a new branch: no force-push, and no history change on `main`.
11. **(A-8)** Open a PR into `main`, review it, and merge (normal merge).
    - Auto-deploy is OFF on Render and auto-assign is OFF on Vercel, so **nothing goes live at merge**.
    - Vercel builds a production candidate that stays unassigned.

### Phase 5: deploy (inside one agreed time window)
12. **(A-9)** Render: *Manual Deploy → latest commit* on `main`. Pre-Deploy runs the migrations (`stores.0004` and `products.0009`), then the new code starts.
    - Check `GET /api/health/` = `{"status":"ok","database":"ok"}`.
    - Check `django_migrations` (read-only) shows stores 0004 and products 0009.
    - Check `/api/products/` and `/api/stores/` return 200.
13. **(A-10)** Vercel: check the candidate's bundle points at `api.azcloth.store`, then **Promote**. Do this immediately after step 12.
14. Founder runs the smoke test (§10) on a phone.
15. **(A-11)** Set the Render Health Check Path to `/api/health/`.

### Phase 6: after release
16. **(A-12)** Revoke `EXECUTE` on `public.rls_auto_enable()` from `anon` and `authenticated` (database change).
17. **(A-13)** Run `normalize_store_phones` as a dry run against production (read-only, but it touches production), then **(A-14)** with `--apply`.
18. Monitor for 24 hours: Render logs, the Vercel runtime, and a sign-in by each role.

---

## 9. Rollback plan

| Situation | Action | Data impact |
| :--- | :--- | :--- |
| Frontend problem only | Vercel: promote `dpl_Ao6Ef9RCar2rRBtZZMTpMYQ7FzuP` (the post-hotfix live build). **Never** promote `dpl_7Q8MjHbL…` or `dpl_AmECnUha…`, which contain the wrong WhatsApp number | None. The old frontend works against the new backend, except reviewer names. |
| Pre-Deploy migration fails | Nothing to do. Render stops the deploy, the old code keeps serving, and Postgres rolls back the failed migration. If 0004 succeeded and 0009 failed, the schema is at 0004 with old code, so store-report creation is broken until fixed (0 rows today). | None |
| Backend problem, schema fine | Fix forward, or roll back the code **and** the schema (next row). Rolling back the code alone leaves the 0004 schema, where old code can't create store reports. Acceptable for a short time. | None |
| Full rollback | 1. Promote the previous Vercel deployment. 2. With the **release** code (it has the migration files): `migrate products 0008`, then `migrate stores 0003`, via the Render Shell (paid) or locally against the session pooler. 3. Render: roll back to deploy `dep-dc8lhqqjnfac73e832qg` (`e7b4edf`). 4. Check health, products, stores and login. | 0009 reverse: none. 0004 reverse: report-status data since the release. |
| Data corrupted (last resort) | Restore the pre-release backup: maintenance mode, fresh backup of the broken state, rehearse locally, table-level `pg_restore --clean --if-exists --single-transaction`, then verify. Needs a separate written plan. | **Loses every write made after the backup** |

The API domain stays in place throughout. To roll back the domain itself, set `VITE_API_URL` to `https://azcloth.onrender.com` and rebuild.

---

## 10. Production smoke-test checklist (phone first, 375 px)

**Shopper, not signed in**
- [ ] Home page loads with categories; search works.
- [ ] `/stores`, a store page, and a product page (once a product is public).
- [ ] Product images load from Cloudinary. A broken image shows the AzCloth placeholder, not Unsplash.
- [ ] "WhatsApp-da yaz" stays fixed at the bottom on the product page and opens `wa.me/994…` with a prefilled message.
- [ ] Cart → "Mağazaya WhatsApp-da yaz" message shows current prices.
- [ ] Floating WhatsApp button is hidden on product, store, seller, admin and cart pages.
- [ ] No CORS or console errors.

**Email login**
- [ ] Register, receive the OTP email, verify, log in, log out, log in again.
- [ ] Forgot password: email arrives, reset works (new endpoint).
- [ ] While signed in: open a product page and click WhatsApp. The view and click counters must increase (checks the CSRF fix).

**Google login**
- [ ] Sign in with Google on www.azcloth.store, both new and existing account.
- [ ] Sign in with Google again while a previous session cookie exists (checks the CSRF fix).

**Seller (invite flow, on a phone)**
- [ ] Open an invite link → register → OTP → store becomes ACTIVE.
- [ ] Create a product with a photo and a variant priced > 0, then publish. Publishing without a photo or without a price above 0 must show a clear error.
- [ ] Edit the product: delete a photo by touch, the sticky Save button works, and the slug is unchanged.
- [ ] Settings: save a WhatsApp number in each format (`050…`, `+994…`, `994…`). It is stored as `994…`.
- [ ] Statistics page loads with correct numbers.
- [ ] Excel import (if used).

**Admin**
- [ ] Log in as the ADMIN user → dashboard, invites (create, revoke), reports (store-report action, the new endpoint), store status toggle, review action.

**Platform**
- [ ] `GET https://api.azcloth.store/api/health/` returns 200 `{"status":"ok","database":"ok"}`.
- [ ] `https://www.azcloth.store/sitemap.xml` returns 200; `robots.txt` is OK.
- [ ] Preflight from an unknown origin gets no CORS header.
- [ ] Real iPhone (Safari) and Android (Chrome): login persists after closing and reopening the browser.

---

## 11. Remaining launch blockers (beyond this release)

- **No visible products:** 0 public products, and only 1 active store with 0 products. Onboarding sellers is the gating launch task.
- **Real-device test** of the seller panel on iOS and Android.
- **Monitoring:** Sentry is connected but has no project; there is no uptime monitor.
- **GitHub history:** the leaked password is still in public history (cleanup on hold; rotation reported done).

---

## 12. Founder approvals needed (one at a time, in order)

| ID | Action | Type |
| :--- | :--- | :--- |
| A-1 | Implement fixes B1 (CSRF), B3 (dependency pinning) and B4 (backup scripts) on local branches, plus the B2 choice | Code (local) |
| A-2 | Merge the Week 1 branches into a local release branch | Git (local) |
| A-3 | Create the GitHub-compatible release branch from `origin/main` | Git (local) |
| A-4 | Run the production backup and restore drill (Founder runs it) | Production read |
| A-5 | Upgrade the Render plan | Billing |
| A-6 | Change the Render build command and pre-deploy command | Production config |
| A-7 | Push the release branch to GitHub | Remote |
| A-8 | Open and merge the PR into `main` | Remote |
| A-9 | Render manual deploy, which runs the production migrations | Production deploy and DB migration |
| A-10 | Promote the Vercel production deployment | Production deploy |
| A-11 | Set the Render health check path | Production config |
| A-12 | Revoke `EXECUTE` on `rls_auto_enable()` | Production DB change |
| A-13 | `normalize_store_phones` dry run on production | Production read |
| A-14 | `normalize_store_phones --apply` | Production DB write |
