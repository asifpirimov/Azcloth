# AzCloth — Project Overview

> **Audit Basis:** Direct inspection of repository state at commit `e7b4edf` (plus uncommitted changes in `frontend/src/config/site.ts` and `frontend/src/pages/legal/Contact.tsx`). All claims below distinguish **Confirmed Facts** (observed in files) from **Assumptions**.

## 1. Product Identity & Business Model

- **Product Name:** AzCloth (`https://www.azcloth.store`, API `https://api.azcloth.store`)
- **Core Proposition:** Azerbaijani fashion discovery marketplace connecting local boutiques/clothing stores with shoppers via direct **WhatsApp** inquiry/contact (`frontend/src/pages/legal/About.tsx:11-28`).
- **Non-Checkout Model (Confirmed):** AzCloth does **not** process payments, manage deliveries, take commissions, or execute internal checkout (`About.tsx:25-27`, `Terms.tsx:21-23`, `SellerTerms.tsx:34-36`). Instead, shoppers discover products and either message stores on WhatsApp or assemble a per-store inquiry list in `/cart` (`frontend/src/pages/Cart.tsx:83-99`) that opens `https://wa.me/...` with a pre-formatted message.
- **Curated Seller Onboarding (Confirmed):** Stores are created by Admins in `INVITED` status (`api/admin_views.py:42-51`) with a single-use `StoreInvitation` token, and sellers register via `/store-register?token=...` (`api/auth_views.py:416-503`), transitioning the store directly to `ACTIVE`.
- **Team Capacity Constraint:** Operating team consists of 2 active members (**Founder** and **Finance**); there is no dedicated sales outreach rep.

## 2. Repository Map

| Path | Purpose | Status |
| :--- | :--- | :--- |
| `config/` | Django 5 project settings, root URL routing, WSGI/ASGI entrypoints (`settings.py`, `urls.py`, `wsgi.py`, `asgi.py`) | Active |
| `api/` | Django REST Framework API powering the React SPA (`views.py`, `serializers.py`, `auth_views.py`, `auth_serializers.py`, `seller_views.py`, `admin_views.py`, `urls.py`, `tests/`) | Active |
| `apps/accounts/` | Custom `User` model (`GUEST`/`BUYER`/`SELLER`/`ADMIN`), `EmailVerification` OTP model, `CookieJWTAuthentication`, plus legacy template views | Models/Auth Active; `views.py` Legacy |
| `apps/stores/` | `Store`, `StoreInvitation`, `StoreReport`, `StoreReportImage` models | Models Active; `views.py` empty |
| `apps/products/` | `Category`, `Product`, `ProductVariant`, `ProductImage`, `ProductReview`, `ProductReviewImage`, `ProductReport`, `ProductReportImage` models | Models Active; `views.py` empty |
| `apps/common/` | `AuditLog` model | Active |
| `apps/reviews/`, `apps/reports/` | Legacy `Rating`, `Comment`, and generic `Report` models/views | Legacy / Dead (unused by DRF API) |
| `apps/marketplace/`, `apps/seller/`, `apps/administration/` | Legacy server-rendered Django template views and forms | Legacy (still mounted in `config/urls.py`) |
| `templates/` | 17 legacy Django HTML templates (`base.html`, `marketplace/*`, `seller/*`, `accounts/*`, `administration/*`) | Legacy |
| `static/` | Empty directory (`Get-ChildItem static -Recurse -File` returned no files) | Unused |
| `frontend/` | React 19 + TypeScript + Vite 8 + Tailwind CSS v4 SPA (`src/`, `api/sitemap.js`, `public/`, `vercel.json`) | Active |
| `DEPLOYMENT.md` | Render (backend) + Vercel (frontend) + Resend + DNS deployment instructions | Partially outdated vs `settings.py` |
| `bench.py`, `fix_urls.py`, `seed_db.py`, `test_db.py`, `update_titles.py`, `test_1000.xlsx` | Root ad-hoc utility/test/seed scripts and sample Excel file (`test_db.py` contains a hardcoded DB credential) | Tech debt / Security risk |
| `.playwright-mcp/` | 3 tracked Playwright snapshot artifacts from `2026-09-27` showing pre-refactor UI (`Pərakəndə`/`Topdan` toggle) | Stale tracked artifacts |
| `.agents/`, `AGENTS.md` | Multi-agent governance rules and agent charters | Governance |

## 3. Recent Evolution (Git History & Working Tree)

### Last 20 Commits (`git log -n 20 --oneline`)
- **WhatsApp & Contact (`e7b4edf`, `dcb600a`, `85590e8`):** Added `site.ts`, `WhatsAppCard.tsx`, `FloatingWhatsApp.tsx`, and WhatsApp contact redirection on `/contact` and `OtpStep.tsx`.
- **SEO Lite (`387676c`, `74984a6`, `891c195`, `fe44e20`):** Added `SEO.tsx`, `frontend/api/sitemap.js`, `frontend/public/robots.txt`, `noindex` headers in `frontend/vercel.json`, and cleaned unused placeholders.
- **Email & OTP Hardening (`224d57e`):** Switched transactional email to `django-anymail[resend]`, added `api/tests/test_email_delivery.py`, OTP rate limiting, and invitation rollback on send failure.
- **Bulk Import & Variants (`55847e4`, `f972a82`, `9cac95d`, `d59b31b`, `e86e976`, `8bbb42a`):** Added `pandas`/`openpyxl`, Excel upload modal, auto-slugging, numeric-size rejection, and 2-step size+color selection in `ProductDetail.tsx`.
- **Seller UX & Store Visibility (`a30ef9b`, `e29abda`, `3f06ca9`, `1337f0b`, `de235ee`, `836ac75`):** Added Share button in `Dashboard.tsx`, `INACTIVE` store status toggle, removed `Topdan` toggle, added blurred unauth state to `Cart.tsx`, and configured Cloudinary storage for Django 5.

### Uncommitted Local Diff (`git diff`)
- `frontend/src/config/site.ts:12`: Sets `contact.email` from `""` to `"info@azcloth.store"`.
- `frontend/src/pages/legal/Contact.tsx:4,47`: Imports `siteConfig` and replaces hardcoded `azcloth65@gmail.com` with `siteConfig.contact.email`.

## 4. Readiness Summary (Confirmed Facts)

### Customer Readiness: **Moderate / Needs High-Impact UX & Reliability Fixes**
- **Working:** Public home discovery feed, category pills, keyword search, store directory (`/stores`), 4 themed store fronts (`/store/:slug`), image gallery + size/color variant selection, reviews with photo uploads, store/product reporting, Google OAuth + OTP signup, dynamic SEO tags + `sitemap.xml`.
- **Blocking Friction:**
  1. **No direct WhatsApp contact button on `ProductDetail.tsx`:** Shoppers must click *"Səbətə Əlavə Et"* -> log in -> open `/cart` -> click *"WhatsApp ilə Sifariş Et"*, adding 3+ unnecessary steps for a discovery marketplace (`ProductDetail.tsx:416-437`).
  2. **Catalog & Storefront data-fetching bugs:** `ProductDetail.tsx:54-57` downloads the entire `/api/products/` list and runs `.find()` instead of calling `/api/products/${slug}/`; `StoreFront.tsx:33` searches `/api/products/?search=${data.name}` instead of filtering by store, risking wrong or missing products.
  3. **Misleading ratings & cart gaps:** `ProductDetail.tsx:322` displays 5 stars when `avg_rating` is 0; `Cart.tsx:91` omits selected color in WhatsApp order text; `StoreFront.tsx:304` overlaps its fixed report button directly over `FloatingWhatsApp.tsx`.

### Seller Readiness: **Low-to-Moderate / Critical Bugs & Mobile Friction**
- **Working:** Curated invite flow (`AdminDashboard` / `Invites` -> `/store-register?token=...` -> OTP), product CRUD with variants and gallery images, Excel bulk import (`bulk_import`), store settings (logo, cover, 4 themes, WhatsApp, Instagram), basic statistics (`views_count`, `whatsapp_clicks`, reviews).
- **Blocking Friction:**
  1. **Security / Governance defect (`P0`):** `SellerStoreView.patch` (`api/seller_views.py:225-234`) lets a `SUSPENDED` seller reactivate their own store to `ACTIVE`.
  2. **Confusing publish & variant UX (`P1`):** `NewProduct.tsx:256` labels the submit button *"Yadda Saxla və Dərc Et"* ("Save and Publish"), while `SellerProductViewSet.perform_create` (`api/seller_views.py:33`) forces `status=DRAFT` — sellers think products are live when they are hidden. `NewProduct.tsx` also lacks size/color inputs, requiring a second edit pass.
  3. **Mobile unusable (`P1`):** All 5 seller pages hardcode a `w-64` desktop sidebar (`Settings.tsx:164` uses `fixed` + `ml-64`) with zero mobile menu/collapse.
  4. **Bulk import gaps (`P2`):** Rejects numeric sizes (e.g., `38`, `40`, `42` for shoes/trousers), ignores `ImageURL` despite the code comment, has no downloadable `.xlsx` template, and lacks row/file limits.
