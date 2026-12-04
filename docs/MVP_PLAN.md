# AzCloth — MVP Plan

**Written:** 2026-12-04 by the Orchestrator, from five read-only specialist audits (frontend/UX, backend+database, security, DevOps, SEO+marketing) and a read-only Supabase review. Base branch: `phase2-restore`.
**Owner of acceptance criteria:** `product-architect`. **Status tracking:** [PROJECT_STATUS.md](PROJECT_STATUS.md).

## 0. What "MVP" means here (Founder-confirmed)

- A discovery marketplace for Azerbaijani clothing stores. Shoppers find a product and contact the store **on WhatsApp**, through a prefilled message that names the product.
- **No** payments, checkout, delivery settlement or order management.
- Curated sellers: `INVITED -> ACTIVE`, with no self-registration.
- Two panels: **admin** and **store owner**.
- **Mobile-first.** Most shop owners will run their store from a phone browser; there is no native app, so the website *is* the app. Every UI item is designed and tested at a 375px touch viewport first.

## 1. Where we are (facts, 2026-12-04)

| Area | State |
| :--- | :--- |
| Live catalog | **0 public products, 1 ACTIVE store** (DB: 8 stores, 31 products, 7 users, 0 reviews). Supply is the biggest gap. |
| Production build | The live frontend is **older** than `phase2-restore`; none of the Phase 2 work is deployed. |
| API | Live at `azcloth.onrender.com` (Render free plan, ~30 s cold start). `api.azcloth.store` is not in DNS. |
| Deploy safety | Render auto-deploy OFF; Vercel auto-promote OFF (2026-12-03). The Render build command still runs `migrate`. |
| DB | Supabase Postgres 17, free plan (**no backups**). RLS on, deny-all. Migration `stores/0004` not applied. 0 `CLAIMED` stores. |
| Tests | 50/50 backend tests and frontend typecheck/lint/build pass locally. No CI. |
| Analytics | None. Only server-side view/WhatsApp-click counters. |

## 2. Priorities

- **P0**: blocks launch. The product's core loop (find → WhatsApp the store; seller lists products from a phone) is broken, or the defect is a real security hole.
- **P1**: needed for a polished, trustworthy MVP.
- **P2**: after launch.

Effort: **S** < half a day, **M** 1–2 days, **L** 3+ days. 🔒 = needs explicit Founder approval before it touches production, money, DNS or policy.

Every code item follows: implement → `qa-test-engineer` verdict → `security-engineer` review (where relevant) → `DEPLOYMENT_READY`. Nothing ships without a Founder-approved deploy.

---

## Phase A — P0 code fixes (local, on feature branches)

### A1. The WhatsApp loop actually works
| ID | Item | Owner | Effort | Acceptance criteria |
| :--- | :--- | :--- | :--- | :--- |
| A1.1 | Validate and normalise store WhatsApp/phone numbers to `994XXXXXXXXX` on every write path (`seller_views.py:406`, `auth_views.py:509,533`); return a clear Azerbaijani error for invalid input. Add a management command that reports (dry-run) and fixes existing rows. | backend | S | `050 123 45 67`, `+994501234567` and `994501234567` all save as `994501234567`; `hello` → 400; the cleanup command prints a diff without writing unless `--apply`. |
| A1.2 | A sticky, thumb-reachable **"WhatsApp-da yaz"** CTA on product pages on mobile; the floating AzCloth-support WhatsApp button is hidden on product and store pages so it doesn't take the store's leads. | frontend | S | At 375px the CTA is always visible on a product page; the support bubble appears only on non-store pages. |
| A1.3 | The cart → WhatsApp message uses current prices (re-fetched), and the wording says "ask/contact", not "order". | frontend | S | Changing a price in the DB changes the next message; no "Sifariş Et" wording remains. |

### A2. The seller panel works on a phone
| ID | Item | Owner | Effort | Acceptance criteria |
| :--- | :--- | :--- | :--- | :--- |
| A2.1 | Session expiry: store the refresh token, refresh on 401 once, otherwise log out cleanly with a message. Never show an "empty shop" for an expired session. | frontend + backend | M | After the access token expires, the seller either stays logged in silently or lands on login with "Sessiyanın vaxtı bitdi"; covered by a test. |
| A2.2 | Mobile seller-panel pass (layout, navigation, forms, tap targets, sticky save). The detailed list comes from the mobile audit; see §A2-mobile. | frontend | M–L | Every seller route usable one-handed at 375px with no horizontal scroll; checked in the browser at mobile size. |
| A2.3 | Photos from the phone camera: fix EXIF rotation (`ImageOps.exif_transpose`), resize logo and cover too, compress client-side before upload, and show progress and retry. | backend + frontend | S–M | A portrait phone photo displays upright; a 6 MB photo uploads as < 1 MB with a progress bar. |
| A2.4 | Seller statistics are correct: fix the review-join multiplication in `seller_views.py:432-437`. | backend | S | Test: 100 true views with 3 reviews → API reports 100. |
| A2.5 | Store profile PATCH goes through a serializer with length/blank checks (`seller_views.py:400-409`). | backend | S | Empty name → 400; 300-char name → 400 (no Postgres 500). |
| A2.6 | Publishing rules: a product can be PUBLISHED only with a main image and at least one variant priced > 0; the same price rule on create, edit and import. | backend | S | Attempts to publish without an image or with a 0 price → 400 with a clear message. |

#### §A2-mobile — phone seller panel (from the 375px audit, 2026-12-04; `frontend/src` paths)
| ID | Item | Prio | Effort | Acceptance criteria |
| :--- | :--- | :--- | :--- | :--- |
| M1 | Photo delete buttons are hover-only/24px (`EditProduct.tsx:411,423`): always visible, ≥ 40px, with a confirm step. | P0 | S | A photo can be removed by touch at 375px. |
| M2 | Save feedback is off-screen (banner at the top, button at the bottom: `EditProduct.tsx:321/574`, `Settings.tsx:225/395`): a sticky bottom action bar with status + toast, `safe-area-inset` aware. | P0 | S | Tapping Save always shows a visible result. |
| M3 | Inputs: ≥ 16px (no iOS zoom), `inputMode` decimal/numeric, `type="tel"` for phone/WhatsApp, `autoComplete` on login/invite/settings, `htmlFor` labels; labels and placeholders on mobile variant rows (`EditProduct.tsx:454-559`). | P1 | S | No zoom on focus; correct keyboard per field; password manager fills login. |
| M4 | One layout per area: no public Navbar on `/seller/*`; a bottom tab bar (Məhsullar · Yeni · Statistika · Ayarlar) replaces the hamburger on mobile. | P1 | S–M | A single header; "add product" one tap away. |
| M5 | The product list becomes cards on mobile (thumbnail, price, stock, Azerbaijani status chip, Dərc/Qaralama filter) instead of the `min-w-[600px]` table. | P1 | M | No horizontal scroll on the dashboard. |
| M6 | **Quick add** for phones: pick several photos → short wizard (name, price, size chips → variants) → "Hamısını dərc et". The same size-chip multi-select on New Product (today: one variant only). Excel stays a desktop/admin-assisted path (hidden below `md`, with a template link). | P1 | M | A 4-size product can be created in one flow on a phone. |
| M7 | Draft autosave to localStorage + `useBlocker` on unsaved changes. | P1 | S | Switching to the camera/WhatsApp and back keeps the form. |
| M8 | Destructive actions (deactivate/delete) move to a collapsed "Təhlükəli zona", away from Save. | P1 | S | |
| M9 | Silent category-load failure blocks saving (`NewProduct.tsx:38`): error + retry (shared with A4.1). | P1 | S | |
| M10 | PWA: `manifest.webmanifest`, 192/512/maskable PNG icons, 180px `apple-touch-icon`, an "Ana ekrana əlavə et" hint in the seller panel; optional app-shell service worker. | P2→P1 | S | The panel installs to the home screen on Android and iOS. |
| M11 | Photo picker as large tiles with "set as main" and reordering (keep `accept="image/*"`, no `capture`). | P2 | M | |
| M12 | Invite flow on phone: `res.ok` + retry on the token check, a theme preview on mobile, an "open in browser" hint for Instagram/WhatsApp in-app webviews (Google sign-in is blocked there), honour `?next=` after login. | P2 | S | |
| M13 | Tap targets ≥ 44px across the panel (add photo, add variant, clear icons, menu). | P2 | S | |

A2.1 covers the session-expiry finding and A2.3 the photo compression/progress finding (target: longest side 1600px, ~0.8 quality, XHR progress, "Yenidən cəhd et").

### A3. Security holes (confirmed in code)
| ID | Item | Owner | Effort | Acceptance criteria |
| :--- | :--- | :--- | :--- | :--- |
| A3.1 | Google-login pre-hijack: when Google login matches an **unverified** local account, make the password unusable (or refuse). | backend → security | S | Test: register unverified with password → Google login → old password no longer works. |
| A3.2 | Stop leaking reviewer emails: a public reviewer serializer with a display name only. | backend | S | `GET /api/products/<slug>/reviews/` contains no `email`. |
| A3.3 | Close the seller `PUT` bypass: no `PUT`, `slug`/`status` read-only, suspension and image checks on every write; product slugs globally unique (after a data check). | backend + database | S | `PUT` → 405; a suspended seller cannot edit; duplicate slug across stores impossible. |
| A3.4 | Login/OTP/reset throttling (DRF scoped throttles) keyed on the real client IP (rightmost trusted `X-Forwarded-For` hop), plus a daily cap on outgoing emails. The same trusted-IP helper is used for view/click dedup (window 30 min). | backend → security | M | 6th login in a minute → 429; spoofed XFF does not reset the limit or inflate counters. |
| A3.5 | Email change requires an OTP to the new address. | backend | M | PATCH email → pending until the OTP is confirmed. |
| A3.6 | Pin Python dependencies (lockfile), upgrade to Django 5.2 LTS; upgrade `react-router` ≥ 7.18.5. | devops + backend | S | `pip install -r` is reproducible; 50+ tests pass on 5.2; `npm audit --omit=dev` shows no high. |

### A4. Reliability the shopper notices
| ID | Item | Owner | Effort | Acceptance criteria |
| :--- | :--- | :--- | :--- | :--- |
| A4.1 | API failure and cold start ≠ "Heç nə tapılmadı": loading skeletons, a "Server oyanır…" state after 3 s, timeout + one retry, a real error state with a retry button. | frontend | M | With the API stopped, pages show an error with retry, never an empty catalog. |
| A4.2 | Replace Unsplash stock fallback photos with a neutral AzCloth placeholder. | frontend | S | No `unsplash.com` URLs in `src/`. |
| A4.3 | Render config: health path `/api/health/`, tuned Gunicorn command, **remove `migrate` from the build**; migrations become a manual step after `pg_dump`. 🔒 (env/config change) | devops | S | Config documented in `DEPLOYMENT.md`; Founder applies or approves the change. |

---

## Phase B — Production and infrastructure (all 🔒 Founder-gated)

| ID | Item | Owner | Effort | Notes |
| :--- | :--- | :--- | :--- | :--- |
| B1 | **Backups first**: a weekly encrypted `pg_dump` (Session Pooler :5432) stored outside the public repo; one restore drill into a local DB. | devops + database | S | Required before any production migration. |
| B2 | Check production `showmigrations`, then apply `stores/0004` (safe, reversible). `common/0002` and `products/0005` drop data if not yet applied; confirm first. | database + devops | S | After B1. |
| B3 | `api.azcloth.store`: CNAME at Namecheap → Render; align `ALLOWED_HOSTS`, CORS, CSRF, `VITE_API_URL`; cookies become same-site. | devops | S | DNS change. |
| B4 | Cold starts: Render Starter (~$7/month) **or** a free keep-alive ping. Recommendation: Starter once stores are live; keep-alive until then. | devops | S | Billing decision. |
| B5 | CI on GitHub Actions: backend tests (SQLite) + frontend typecheck/lint/build on every PR; Dependabot + `pip-audit`. | devops | M | Needs the repo-history decision (push) first. |
| B6 | Sentry for Django + React (free tier), plus an uptime monitor on `/api/health/`. | devops | S | |
| B7 | Fix `public.rls_auto_enable()` (SECURITY DEFINER callable by `anon`): revoke EXECUTE from `anon`/`authenticated`. | database | S | Production DDL. |
| B8 | Deploy `phase2-restore` + Phase A through the normal gates: Vercel preview → QA → Founder promote; Render manual deploy. | devops | S | Every deploy. |

---

## Phase C — P1: polished MVP

### Shopper experience
| ID | Item | Owner | Effort |
| :--- | :--- | :--- | :--- |
| C1 | Discovery: sort (new, price ↑/↓, popular), price range, size filter; filters synced to the URL; API pagination (24/page) with infinite scroll or "load more". Backend and frontend change together. | backend + frontend | M |
| C2 | `base_price` = lowest variant price (null if none); price display via one `formatPrice`. | backend + frontend | S |
| C3 | Variant UX: sold-out sizes disabled, quantity selector, the selected size included in the WhatsApp message. | frontend | S |
| C4 | Images: Cloudinary transforms + `srcset`, `loading="lazy"` below the fold, `fetchpriority="high"` on the main product image. | frontend | S |
| C5 | Code splitting: `React.lazy` for the seller, admin and auth routes; trim Google Fonts. | frontend | S |
| C6 | Accessibility: form labels, dialog focus, contrast of orange-500 text. | frontend | S |
| C7 | Home value proposition: "Bakı butikləri • real qiymət • WhatsApp-da birbaşa yaz", a 3-step "how it works" strip; no invented social proof. | marketing + frontend | S |

### Link previews and SEO (WhatsApp/Instagram sharing is the main channel)
| ID | Item | Owner | Effort |
| :--- | :--- | :--- | :--- |
| C8 | Edge/serverless meta injection for `/product/:slug`, `/store/:slug`, `/category/:slug`: title, description, canonical, `og:image` = product photo, JSON-LD; the same HTML for all user agents; cached. | seo + frontend | M |
| C9 | Real 404s for unknown slugs (from C8). | seo | S |
| C10 | Sitemap: backend `/api/sitemap-data/` with `updated_at`; skip noindexed categories and empty stores; consistent home URL. | seo + backend | S |
| C11 | Analytics: a cookieless tool (choice and cost 🔒), Google Search Console via a DNS TXT record 🔒, a UTM convention, `?ref=wa` on in-message links. | seo | S |
| C12 | Share button on product and store pages (Web Share API, copy-link fallback with UTM). | frontend | S |

### Seller and admin tools
| ID | Item | Owner | Effort |
| :--- | :--- | :--- | :--- |
| C13 | Bulk import: per-row error report, no duplicates on re-upload (optional SKU upsert), uuid slug suffix, zip-bomb guard (uncompressed-size check). Desktop-oriented; the phone path is fast single-product entry (A2.2). | backend + frontend | M |
| C14 | Store-level WhatsApp-click tracking in seller stats. | backend + frontend | S |
| C15 | Admin: hide/unhide individual products (audit-logged), revoke invitations, invitation `expires_at`. | backend + frontend | M |
| C16 | Admin dashboard: drop the meaningless "total value"; show products, stores, WhatsApp clicks. Fix N+1s (reviews, admin reports, dashboard owners). | backend | S |
| C17 | One error shape (`{error, fields?}`) via a DRF exception handler; the frontend shows field errors inline. | backend + frontend | S |
| C18 | Seller pitch page `/magaza-ac`: benefits, 3-step invite flow, a dashboard screenshot, FAQ, a prefilled WhatsApp CTA; linked from the Navbar and Home. | marketing + frontend | S |
| C19 | CSP + `frame-ancestors 'none'` in `vercel.json`; scope the global `fetch` credentials patch to the API origin only. | security + frontend | S–M |
| C20 | Token model: short access token + refresh, `token_blacklist`, revoke on logout and password change. Finalise after B3 (same-site cookies). 🔒 (auth policy) | backend + security | M–L |

---

## Phase D — P2 (after launch)

- Indexes: `Product(status, -created_at)`, `Store(status)`; short caching on categories/stores/sitemap-data.
- Soft-delete products (keep reviews and reports as moderation evidence).
- Account-enumeration-safe responses on resend-OTP and register.
- Reports: per-user throttle, one open report per user per target.
- Restrict `/django-admin/` (env flag or django-axes).
- Remove dead legacy `apps/seller/views.py` (`CLAIMED`).
- Search: `pg_trgm`/`unaccent` for Azerbaijani letters when the catalog grows.
- PWA polish (installable icon, offline shell), if not already done in A2.2.
- Story-image generator (`@vercel/og`) for sellers; related products; refactor `ProductDetail.tsx` (1,012 lines) and the ~55 inline fetches into one API client.
- Remove the tracked `test_1000.xlsx`; pin `.python-version` / `.nvmrc`.

---

## 3. Founder decisions (answered 2026-12-04)

| # | Topic | Decision | Follow-up |
| :--- | :--- | :--- | :--- |
| 1 | Pricing wording | **"ödənişsiz"**; remove the "0% komissiya" / "komissiya götürmürük" promises. | Done on `fix/week1-frontend`. |
| 2 | Render plan | **Pay** for a paid instance (removes cold starts). | Founder upgrades in the Render dashboard (billing). Then B4 is done; A4.1 stays useful for slow networks. |
| 3 | Analytics tool | **Deferred** ("we'll decide"). | C11 analytics part on hold; GSC proceeds. |
| 4 | DNS | **Approved in principle**: the `api` CNAME + one GSC TXT, exact provider-supplied values only, no unrelated changes. | [runbooks/API_DOMAIN_CUTOVER.md](runbooks/API_DOMAIN_CUTOVER.md). The env and deploy steps still need a go-ahead when executed. |
| 5 | Database | **Approved:** encrypted backup outside the repo + local restore drill. **Not approved:** production migrations (separate approval after review). | [runbooks/DB_BACKUP.md](runbooks/DB_BACKUP.md), `scripts/ops/`. |
| 6 | GitHub | History cleanup **on hold**: no force push, no branch deletion, no remote history changes. | B5 (CI) waits. |

Still open: the auth model (C20), after B3.

### Production migration state (read-only check, 2026-12-04)
Applied on production: everything up to `products/0008`, `stores/0003`, `common/0002`, `accounts/0002`, `reports/0001`, `reviews/0001` (production migration files were generated by Django 5.2.17). Pending: `stores/0004` and the Week 1 product-slug uniqueness migration (production has 0 duplicate slugs). The two data-dropping migrations flagged earlier (`common/0002`, `products/0005`) were **already applied** in September, so no new data loss is involved.

## 4. Non-code work that matters most right now

**Supply before marketing.** With 0 public products, SEO and social posts have nothing to show. Target: **5–10 stores with ≥ 15 products each** before any shopper-facing promotion. Marketing work for a 2-person team should start with seller recruitment (pitch page C18, a one-page pitch, 2 recruitment posts a week). Unsourced figures in `MARKETING_STRATEGY.md` (competitor commission %, user counts) and the "buyer reviews" claim must not be used in pitches until verified.

## 5. Suggested order

1. **Week 1 (code, local):** A1 + A3.1–A3.3 + A2.4–A2.6 + A4.2 + M1–M3 (all S); one branch per group.
2. **Week 1 (Founder):** decisions 1–5; B1 backup.
3. **Week 2:** A2.1 + A2.3 (sessions, photo compression), M4–M9, A3.4, A4.1, A3.6.
4. **Week 2 end:** first gated deploy (B2, B3, A4.3, B8), then onboard stores.
5. **Weeks 3–4:** Phase C, starting with C1, C8–C9, C18, C11.
