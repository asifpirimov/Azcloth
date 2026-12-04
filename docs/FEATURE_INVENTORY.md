# AzCloth — Feature Inventory

> **Audit Basis:** Updated against the verified Phase 2 `QA_PASSED` codebase (`api/`, `apps/`, `config/`, `frontend/src/`).

**Status Legend:** `Implemented` | `Partially Implemented` | `Broken / Buggy` | `Legacy / Dead` | `Missing`

---

## 1. Storefronts & Discovery

| Feature | Status | Evidence (Files / Symbols / Lines) | Notes |
| :--- | :--- | :--- | :--- |
| Public product catalog feed | Implemented | `api/views.py:100-140` (`ProductViewSet`), `frontend/src/pages/Home.tsx:52-83` | Filters `status=PUBLISHED` and `store__status=ACTIVE`, ordered by `-created_at`. No pagination configured yet. |
| Category pills, filtering & dedicated `/category/:slug` landing pages | Implemented | `api/views.py:123-125,160-163`, `Home.tsx`, `CategoryPage.tsx`, `categoryMeta.ts` | Category landing pages include breadcrumbs, `CollectionPage` JSON-LD, and automatic `noindex` when `< 4` products. |
| Debounced keyword search | Implemented | `api/views.py:131-137`, `Home.tsx:44-83` | 300ms debounce + `AbortController` across `name`, `description`, `store__name`. |
| Advanced catalog filters (price, size, color, sort) | Missing | `api/views.py:115-139`, `Home.tsx` | No price range, size, color, or sort query parameters exist. |
| Public stores directory (`/stores`) | Implemented | `api/views.py:166-175` (`StoreViewSet`), `frontend/src/pages/Stores.tsx` | Lists `ACTIVE` stores with `product_count` and `avg_rating` (visible reviews only). |
| Storefront 4 themes (`modern`, `minimal`, `boutique`, `classic`) | Implemented | `apps/stores/models.py:20-30`, `frontend/src/pages/StoreFront.tsx` | Live theme preview also available during onboarding (`StoreRegister.tsx`). |
| Storefront product listing (`/store/:slug`) | Implemented | `api/views.py:127-129`, `StoreFront.tsx:52-58` | Fixed in Phase 2: queries `/api/products/?store=${slug}` with clean `404` vs `5xx` retry UI. |
| Store extra fields (`phone`, `address`, `tiktok_url`) | Implemented | `apps/stores/models.py:38-42`, `api/serializers.py:17-22`, `api/seller_views.py:346-365`, `Settings.tsx:336-383` | Exposed in `StoreSerializer`, editable in `Settings.tsx`, and URL-validated (`tiktok_url`). |

## 2. Product Catalog, Variants & Media

| Feature | Status | Evidence (Files / Symbols / Lines) | Notes |
| :--- | :--- | :--- | :--- |
| Product detail page (`/product/:slug`) | Implemented | `ProductDetail.tsx:52-108`, `api/views.py:100-113` | Fixed in Phase 2: fetches `GET /api/products/${slug}/` directly with `404`/`5xx` error states and breadcrumbs. |
| Variant model (size, color, price, stock, SKU) | Implemented | `apps/products/models.py:118-127`, `api/serializers.py:55-58` | `sku` is omitted from public `ProductVariantSerializer`. |
| Two-step size -> color selection | Implemented | `ProductDetail.tsx:550-595` | Auto-selects first size and available color; displays per-variant stock and price. |
| Stock visibility (read-only discovery) | Implemented | `ProductDetail.tsx:586-594`, `apps/products/models.py:76-78` | Shows `"Anbarda X ədəd qalıb"` or `"Bu variant tükənib"`. |
| Product multi-image gallery | Implemented | `apps/products/models.py:129-145` (`ProductImage`), `ProductDetail.tsx:406-459` | `main_image` + ordered `ProductImage` thumbnails. |
| Automatic JPEG resize/optimization & upload validation | Implemented | `apps/products/models.py:58-68,85-116`, `api/validators.py:10-35` | `validate_image_upload` (5MB, extension, Pillow `verify()`) on product, store, review, and report uploads; `resize_image` on `Product`/`ProductImage`. |
| `Product.brand` field | Partially Implemented | `apps/products/models.py:32`, `api/serializers.py:107` | Serialized in `ProductSerializer`, not yet editable in `NewProduct.tsx`/`EditProduct.tsx`. |
| Product statuses (`DRAFT`, `PUBLISHED`, `HIDDEN`) | Implemented | `apps/products/models.py:16-25`, `NewProduct.tsx:174-185`, `EditProduct.tsx:323-333`, `api/seller_views.py:93-96` | Sellers can choose `PUBLISHED`/`DRAFT` at creation and update to `DRAFT`/`PUBLISHED`/`HIDDEN` in `EditProduct.tsx`. |
| Wholesale pricing (`WholesaleTier` / Topdan) | Legacy / Dead | `apps/products/migrations/0005_alter_product_status_delete_wholesaletier.py` | Removed in migration `0005` and React UI; broken legacy template route unmounted in Phase 2. |

## 3. WhatsApp Contact & Inquiry Cart

| Feature | Status | Evidence (Files / Symbols / Lines) | Notes |
| :--- | :--- | :--- | :--- |
| Platform support WhatsApp (`site.ts`, card, help links) | Disabled (no number configured) | `frontend/src/config/site.ts` (`hasSupportWhatsApp()`), `WhatsAppCard.tsx`, `SupportHelpLink.tsx`, `Contact.tsx`, `OtpStep.tsx` | No official AzCloth support WhatsApp number is configured; the previously hardcoded number was not AzCloth's and was removed (release blocker B7). Support wa.me links render only when a valid `994…` number is set; until then help links fall back to the support email and the Contact form opens an email. Floating support WhatsApp button removed. Store/seller WhatsApp is unaffected. |
| Direct WhatsApp CTA on `ProductDetail.tsx` | Implemented | `ProductDetail.tsx:164-189,599-617`, `api/serializers.py:9` (`SimpleStoreSerializer.whatsapp_number`) | Fixed in Phase 2: primary guest-accessible **WhatsApp ilə Əlaqə** button with size/color/price/URL message + `track_whatsapp`. |
| Direct WhatsApp contact on `StoreFront.tsx` | Implemented | `StoreFront.tsx` (`cleanWhatsAppPhone`), `StoreFront.tsx:552-559` | Links to `https://wa.me/{phone}`; report CTA moved to `bottom-6 left-6` so it no longer collides with `FloatingWhatsApp`. Storefront WhatsApp clicks are not tracked in `whatsapp_clicks`. |
| Inquiry Cart (`/cart`, per-store WhatsApp message) | Implemented | `CartContext.tsx`, `Cart.tsx:11-179`, `ProductCard.tsx`, `Navbar.tsx:13,72-76` | Fixed in Phase 2: guest-accessible (no login wall), includes `variant.color` in WhatsApp text, role-gated in mobile & desktop Navbar. Keeps `"Səbət"` naming alongside WhatsApp inquiry messaging. |

## 4. Seller Onboarding (`INVITED -> ACTIVE`) & Seller Dashboard

| Feature | Status | Evidence (Files / Symbols / Lines) | Notes |
| :--- | :--- | :--- | :--- |
| Curated invite creation (`INVITED`) | Implemented | `api/admin_views.py:14-60` (`StoreInvitationView`), `Invites.tsx`, `admin/Dashboard.tsx` | Generates unique slug and 32-byte URL-safe token; copies `/store-register?token=...`. |
| Invite token verification & atomic seller registration | Implemented | `api/auth_views.py:475-582` (`StoreRegisterView`, `StoreTokenVerifyView`), `StoreRegister.tsx` | Uses `transaction.atomic()` + `select_for_update()`, validates `instagram_url` scheme, sends OTP with rollback on failure. Transitions `INVITED -> ACTIVE`. |
| Seller Dashboard (`/seller/dashboard`) & mobile `SellerLayout` | Implemented | `api/seller_views.py:28-57`, `frontend/src/pages/seller/Dashboard.tsx`, `SellerLayout.tsx` | Mobile topbar + drawer across all 5 seller pages, React Router `<Link>` navigation, Share button, in-page success/error banners. |
| Create product (`/seller/products/new`) | Implemented | `NewProduct.tsx:13-307`, `api/seller_views.py:43-57`, `api/serializers.py:128-189` | Fixed in Phase 2: supports `status` (`PUBLISHED`/`DRAFT`), initial `size` & `color`, price > 0 & stock >= 0 validation, unique global slug. |
| Edit product (`/seller/products/:id/edit`) | Implemented | `EditProduct.tsx`, `api/seller_views.py:59-179` | Fixed in Phase 2: custom size `<select>` displays correctly (`variant.size || ''`), uses `getImageUrl()`, handles non-integer `category_id` (`400`), validates variant JSON/price/stock atomically. |
| Excel bulk import (`bulk_import`) | Partially Implemented | `api/seller_views.py:181-307`, `Dashboard.tsx` | Hardened in Phase 2: 5MB file cap, 1000-row limit, numeric sizes `36–48` allowed, formula injection neutralized (`sanitize_spreadsheet_text`), NaN/negative price/stock rejected. Still creates `DRAFT` without `ImageURL` fetching or downloadable `.xlsx` template. |
| Store settings & self-deactivation (`INACTIVE`) | Implemented | `api/seller_views.py:310-373`, `Settings.tsx:190-420` | Fixed in Phase 2: `SUSPENDED`/`INVITED` stores blocked (`403`) from `SellerStoreView.patch`; `Settings.tsx` shows suspension banner with `suspension_reason`; supports `phone`, `address`, `tiktok_url`, `instagram_url` validation, and image checks. |
| Multi-store support per seller | Missing | `apps/stores/models.py:32`, `api/seller_views.py:38-44,315,380` | `Store.owner` is a `ForeignKey`, but seller views use `.stores.first()`. |

## 5. Analytics, Reviews, Moderation & Audit Logs

| Feature | Status | Evidence (Files / Symbols / Lines) | Notes |
| :--- | :--- | :--- | :--- |
| Product view & WhatsApp click tracking | Implemented | `api/views.py:141-157` (`_increment_metric`) | Fixed in Phase 2: atomic `F()` updates with 10s per-IP+product cache dedup (`LocMemCache`). |
| Seller statistics page (`/seller/statistics`) | Partially Implemented | `api/seller_views.py:376-402`, `Statistics.tsx` | Filters reviews by `STATUS_VISIBLE`. Returns store-wide totals; no per-product breakdown or date filtering. |
| Product reviews + image uploads | Implemented | `api/views.py:178-214`, `api/serializers.py:112-126`, `ProductDetail.tsx:366` | Fixed in Phase 2: `avg_rating` and `review_count` count `STATUS_VISIBLE` reviews only; 0-review products show 0 filled stars; duplicate review returns `400` cleanly; max 5 images <= 5MB validated. |
| Store & Product reporting + Admin panel | Implemented | `api/views.py:217-244`, `api/admin_views.py:62-228`, `admin/Dashboard.tsx`, `admin/Reports.tsx` | Fixed in Phase 2: `StoreReport` has `OPEN`/`UNDER_REVIEW`/`RESOLVED` workflow + `AdminStoreReportActionView`; `ProductReportSerializer` includes `product_name`/`product_slug`/`store_name`; `AdminReports` displays evidence images & `overflow-x-auto`; `AdminDashboard` displays `INACTIVE` badge accurately. |
| Audit logging (`AuditLog`) | Partially Implemented | `apps/common/models.py:4-13`, `api/admin_views.py:141-148,219,225` | Records 9 admin actions (now including `review_store_report`, `resolve_store_report`). No UI/API viewer; seller/auth actions not logged. |

## 6. Auth, Email, SEO, Legal & Responsive UI

| Feature | Status | Evidence (Files / Symbols / Lines) | Notes |
| :--- | :--- | :--- | :--- |
| Email/password login, JWT cookies + Bearer | Implemented | `api/auth_views.py:202-243`, `apps/accounts/authentication.py:7-34`, `config/settings.py:260-269` | CSRF enforced on cookie-authenticated unsafe requests; 12h access / 14d rotating refresh tokens; logout clears cookies with `path='/'` + `samesite` + `credentials: 'include'`. No frontend refresh-token interceptor or `token_blacklist` app yet. |
| Buyer registration & Resend OTP email | Implemented | `api/auth_views.py:246-413`, `api/auth_serializers.py:30-60`, `OtpStep.tsx` | Enforces `AUTH_PASSWORD_VALIDATORS`, case-insensitive email uniqueness, verification attempt throttling (`10/10m`), and `LocMemCache` send throttling. |
| Google OAuth2 login/signup | Implemented | `api/auth_views.py:420-469`, `App.tsx:35-42`, `Login.tsx`, `Register.tsx` | Verifies `email_verified is True`, checks `is_active`, removes hardcoded client ID fallback from `App.tsx`, and guards `<GoogleLogin>` in both `Login.tsx` and `Register.tsx`. |
| Forgot / Reset Password | Implemented | `api/auth_views.py:631-743`, `frontend/src/pages/auth/ForgotPassword.tsx`, `Login.tsx` | OTP-based request/confirm flow with `validate_password`, rate limiting, and non-enumerating request response. |
| Profile edit & password change | Partially Implemented | `api/auth_views.py:586-628`, `Profile.tsx` | Fixed in Phase 2: validates email format, uniqueness, and `validate_password`. Changing email still does not trigger OTP re-verification. |
| SEO (`SEO.tsx`, `sitemap.xml`, `robots.txt`, `vercel.json`) | Implemented | `SEO.tsx`, `frontend/api/sitemap.js`, `api/views.py:61-97`, `robots.txt`, `vercel.json`, `index.html` | Dynamic `/api/sitemap-data/` (with `< 4` product thin-category exclusion), `503` upstream failure handling, `@graph` JSON-LD, `noindex` headers. Needs raster `og-default.jpg`/`logo-square.png` and SSR/Edge meta injection for non-JS social scrapers. |
| Legal & info pages (`/about`, `/contact`, `/terms`, `/privacy`, `/seller-terms`) | Implemented | `frontend/src/pages/legal/*.tsx`, `Footer.tsx:36` | Fixed in Phase 2: all `[Effective Date]` / `[Şirkətin hüquqi adı]` / `[Privacy contact]` placeholders replaced with `2026` and `info@azcloth.store`; `Footer` links `"Mağaza Yarat (Dəvətlə)"` to `/contact?intent=seller`; `About`/`Footer` positioning unified. |
| Responsive mobile UI | Implemented | `SellerLayout.tsx`, `admin/Dashboard.tsx`, `admin/Reports.tsx`, `ProductDetail.tsx`, `Cart.tsx` | All seller pages use mobile drawer + desktop sidebar; admin tables have `overflow-x-auto`; customer pages use responsive padding. |

## 7. Legacy Cleanup & Test Suite

| Item | Status | Location | Notes |
| :--- | :--- | :--- | :--- |
| Legacy Django HTML routes | Legacy / Dead (Unmounted) | `config/urls.py:12-16` | Unmounted from root URLs (legacy files remain in `apps/*/views.py` and `templates/` but are unreachable via HTTP). |
| Hardcoded credential script (`test_db.py`) & `.playwright-mcp/` & `usePageTitle.ts` | Removed | Deleted in working tree (`git status`: `D test_db.py`, `D .playwright-mcp/*`, `D frontend/src/hooks/usePageTitle.ts`) | Secret rotation on Supabase still required externally by Founder. |
| API & Security Test Suite | Implemented | `api/tests/test_email_delivery.py`, `api/tests/test_security_and_api.py` | Stub `api/tests.py` deleted; 44 automated Django tests passing under isolated SQLite (`manage.py test`). |
