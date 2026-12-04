# AzCloth Technical SEO Audit & Organic Growth Strategy

**Owner:** Agent 7 — Technical SEO & Organic Growth Engineer (`seo-growth`)  
**Status:** Phase 1 Strategy + Wave 1 Specs + Wave 3A Batch 2 Verification Complete (No app code edited by `seo-growth`)  
**Target Domain:** `https://www.azcloth.store` (API: `https://api.azcloth.store`)  
**Business Model Context:** Azerbaijani fashion discovery marketplace connecting local clothing stores/boutiques with shoppers via direct WhatsApp contact (`INVITED -> ACTIVE` curated store onboarding; no internal checkout/payment).

> **Evidence Standard:** All technical findings below are verified directly against repository source files (cited with exact paths and line numbers). Keyword demand tiers and SERP competitor notes distinguish verified public search observations from qualitative demand hypotheses requiring Google Search Console (GSC) and Google Keyword Planner validation after launch.

---

## 1. Executive Summary

AzCloth already has foundational SEO scaffolding (`frontend/src/components/SEO.tsx`, `frontend/api/sitemap.js`, `frontend/public/robots.txt`, `frontend/vercel.json` redirects/headers, and human-readable slugs on stores/products). However, **five `P0` blockers** currently prevent reliable search engine indexing, break WhatsApp/Instagram social link previews, and risk catastrophic product-page failures as the catalog scales:

1. **Pure Client-Side Rendering (CSR) SPA (`index.html` + `vercel.json` + `SEO.tsx`):** Every route serves a blank `#root` shell with static homepage Open Graph tags and **no `og:image`**. WhatsApp, Telegram, Facebook, and non-JS crawlers never see product/store titles, descriptions, images, or JSON-LD.
2. **Broken Product Fetch Pattern (`ProductDetail.tsx:54-58`):** Product detail pages download the *entire* `/api/products/` list and run `data.find(...)` client-side instead of calling `/api/products/:slug/`. Enabling DRF pagination will break every product page into a `noindex` "Məhsul tapılmadı" soft-404.
3. **Product Slug Collision Mismatch (`apps/products/models.py:42-43` vs `App.tsx:46` & `api/views.py:18-19`):** Product slugs are unique only *per store* (`unique_together = ('store', 'slug')`), but frontend routing (`/product/:slug`), sitemap generation, and `ProductViewSet` query globally by `slug` alone — causing cross-store URL collisions and duplicate sitemap entries.
4. **Soft-404s on Missing Routes/Entities (`vercel.json:50-53`, `NotFound.tsx`, `StoreFront.tsx`, `ProductDetail.tsx`):** Unknown URLs and invalid slugs return HTTP `200 OK`, relying on delayed JS `noindex` injection, and transient API errors falsely trigger `noindex`.
5. **Apex vs. `www` Canonical Split & Missing Static OG Image (`vercel.json:2-14`, `index.html:12-23`, `site.ts:5`):** `vercel.json` redirects `azcloth.vercel.app` to `www.azcloth.store`, but does not enforce a `301` redirect between `azcloth.store` and `www.azcloth.store`, and `index.html` lacks both `<link rel="canonical">` and `og:image`/`twitter:image`.

Fixing the `P0` and `P1` engineering items unlocks three compounding organic growth loops tailored to a **2-person team**:
1. **Rich WhatsApp & Social Previews** (every shared AzCloth product/store link becomes a branded visual card inside WhatsApp/Telegram/Instagram DMs).
2. **Indexable Category & Storefront Pages** targeting high-intent Azerbaijani searches (*"qadın donları"*, *"kişi kostyumları"*, *"Bakıda geyim mağazaları"*, *"yerli geyim brendləri"*).
3. **Product & Store Rich Results** via valid `Product` (`Offer`, real `AggregateRating`), `ClothingStore`, `BreadcrumbList`, and `WebSite` JSON-LD.

---

## 2. Technical SEO Audit (Verified Code Evidence)

### Severity Legend
- **P0 (Critical Blocker):** Prevents indexing, breaks pages/URLs, or breaks core WhatsApp/social sharing previews. Fix before scaling traffic.
- **P1 (High Impact):** Major ranking, crawlability, rich-snippet, or data-accuracy gap. Fix in Phase 2 sprint.
- **P2 (Medium Impact):** Internal linking, UX/E-E-A-T trust, HTML validity, and Core Web Vitals optimization.
- **P3 (Low / Hygiene):** Cleanup, locale polish, and incremental enhancements.

---

### 2.1 P0 — Critical Blockers

| ID | Area | Verified Evidence (`file:line`) | Technical Impact & Risk | Recommended Fix |
| :--- | :--- | :--- | :--- | :--- |
| **P0-1** | **CSR SPA Indexability & Social/WhatsApp Link Previews** | `frontend/index.html:12-24,38-49`; `frontend/vercel.json:50-53`; `frontend/src/components/SEO.tsx:41-138` | `index.html` ships an empty `<div id="root"></div>` and static homepage meta tags with `og:url="https://www.azcloth.store/"` and **no `og:image`**. `SEO.tsx` updates `<title>`, `<meta>`, `canonical`, and JSON-LD only inside `useEffect` *after* React hydration and API `fetch()`. Social/messaging crawlers (WhatsApp, Telegram, Facebook, X) do **not** execute JS, so every shared `/product/:slug` or `/store/:slug` link displays generic AzCloth text and no product/store photo. Search engines must wait for Wave 2 WRS rendering, which fails if API responses are slow. | Implement a **Vercel Edge Middleware / Serverless HTML Meta-Injector** (or pre-rendering proxy for crawler User-Agents + social bots, or migrate public catalog pages to SSR/RSC) that fetches lightweight metadata for `/product/:slug`, `/store/:slug`, and `/category/:slug` from Django and injects route-specific `<title>`, `<meta name="description">`, `<link rel="canonical">`, `og:*`, `twitter:*`, and JSON-LD into `index.html` before serving. Also add a default 1200x630 raster `og-default.jpg` in `frontend/public/` referenced by `index.html` and `site.ts:5`. |
| **P0-2** | **ProductDetail Fetches Full Catalog Instead of Single Slug** | `frontend/src/pages/ProductDetail.tsx:54-58` vs `api/views.py:10-24` | `ProductDetail.tsx:54` calls `fetch("${VITE_API_URL}/api/products/")` and runs `data.find((p) => p.slug === slug)` even though `ProductViewSet` (`api/views.py:13`) already supports `/api/products/{slug}/`. Downloading the entire catalog wastes bandwidth/WRS timeout budget, and **enabling DRF pagination (`results` wrapper) will throw `data.find is not a function`**, turning *every* product page into `<SEO title="Məhsul tapılmadı" noindex={true} />` (`ProductDetail.tsx:94-99`). | Change `ProductDetail.tsx:54` to fetch `${VITE_API_URL}/api/products/${slug}/` (or store-scoped endpoint once P0-3 is resolved), verify `res.ok`, and differentiate `404` (noindex) from `5xx`/network errors (do not emit `noindex` on transient API errors). |
| **P0-3** | **Product Slug Collision (`store+slug` vs global `/product/:slug`)** | `apps/products/models.py:42-43`; `api/serializers.py:126-134`; `api/views.py:18-19`; `frontend/src/App.tsx:46`; `frontend/api/sitemap.js:106` | `Product.Meta` enforces `unique_together = ('store', 'slug')`, meaning two different stores can both have `slug = "qara-koynek"`. Yet `App.tsx:46` routes `/product/:slug`, `api/sitemap.js:106` outputs `/product/${product.slug}`, and `ProductViewSet.get_object()` (`api/views.py:19`) runs `queryset.filter(slug=...).first()`. This causes duplicate URLs in `sitemap.xml`, silent wrong-product resolution, and canonical hijacking across stores. *(Note: legacy Django routes in `apps/marketplace/urls.py:11` used `/<store_slug>/<product_slug>/`.)* | **Option A (Recommended for clean SEO URLs):** Migrate to store-scoped product URLs `/store/:storeSlug/:productSlug` (or `/:storeSlug/:productSlug`) with `301` redirects or fallback resolution from legacy `/product/:slug`, **OR Option B:** enforce globally unique `Product.slug` (append short store/hash suffix on collision) and add a DB `UniqueConstraint` migration. Update `api/views.py`, `ProductCard.tsx`, `Cart.tsx`, and `api/sitemap.js` consistently. |
| **P0-4** | **Soft-404 HTTP `200` on Unknown Routes & Missing Entities** | `frontend/vercel.json:50-53`; `frontend/src/pages/NotFound.tsx:8`; `frontend/src/pages/StoreFront.tsx:27-59`; `frontend/src/pages/ProductDetail.tsx:94-99` | Vercel's catch-all rewrite serves `/index.html` with HTTP `200 OK` for every nonexistent URL. Google Search Console flags pages that return `200` with "404 / tapılmadı" content as **Soft 404s**, wasting crawl budget. Additionally, `StoreFront.tsx:27-30` does not check `res.ok` before `.json()`, and API downtime causes `ProductDetail.tsx:94` / `StoreFront.tsx:55` to inject `noindex`. | Return HTTP `404` status (or `<meta name="robots" content="noindex, nofollow">` injected at Edge before JS when API returns `404`) for invalid `/store/:slug`, `/product/:slug`, and unknown routes. Never inject `noindex` on `5xx`/network timeout errors — render a retry state instead. |
| **P0-5** | **Host Canonicalization Risk (`azcloth.store` vs `www.azcloth.store`) & Missing Static `og:image`** | `frontend/vercel.json:2-14`; `DEPLOYMENT.md:87-97`; `frontend/index.html:12-24`; `frontend/src/config/site.ts:4-5` | `vercel.json` redirects `azcloth.vercel.app` -> `https://www.azcloth.store/$1`, while `DEPLOYMENT.md:90` adds both `azcloth.store` and `www.azcloth.store` to Vercel. Without an explicit apex -> `www` `301` redirect in `vercel.json` (or Vercel primary domain redirect), both hosts can be indexed simultaneously, splitting link equity. Also `index.html` has no `<link rel="canonical">` and `site.ts:5` leaves `ogImage: ""`. | Enforce `301` redirect `azcloth.store/*` -> `https://www.azcloth.store/$1` in `vercel.json` (or Vercel Domains config), add `<link rel="canonical" href="https://www.azcloth.store/" />` to `index.html`, create a 1200x630 raster `og-default.jpg`, and wire it into `index.html` (`og:image`, `twitter:image`) and `siteConfig.ogImage`. |

---

### 2.2 P1 — High-Impact Technical SEO, Schema, Sitemap & Architecture Gaps

| ID | Area | Verified Evidence (`file:line`) | Technical Impact & Risk | Recommended Fix |
| :--- | :--- | :--- | :--- | :--- |
| **P1-1** | **StoreFront Fetches Products via Text Search (`?search=`)** | `frontend/src/pages/StoreFront.tsx:33`; `api/views.py:35-41` | `StoreFront.tsx:33` requests `/api/products/?search=${data.name}`. In `api/views.py:37-41`, `search` matches `name__icontains \| description__icontains \| store__name__icontains`. A store named `"Baku"` or `"Boutique"` will show **other stores' products** whose name/description contains that word! Unescaped special characters (`&`) in store names also break the query string. | Add an explicit `?store=<slug>` filter to `ProductViewSet.get_queryset()` (`api/views.py:26-44`) filtering `store__slug=store_slug`, and update `StoreFront.tsx:33` to call `/api/products/?store=${slug}`. |
| **P1-2** | **No Indexable Category Landing Pages (`/category/:slug`)** | `frontend/src/App.tsx:44-68`; `frontend/src/pages/Home.tsx:16,46,103-125` | Category selection on `Home.tsx` is ephemeral React state (`activeCategory`). Clicking *"Donlar"* or *"Kostyumlar"* does not change the URL, `<title>`, `H1`, or `<meta name="description">`. Google cannot index AzCloth for category-level Azerbaijani searches. | Create dedicated indexable `/category/:slug` routes (and `/categories` or header/category nav) with dynamic `SEO`, descriptive `H1`, short editorial intro copy, canonical URL, `BreadcrumbList` schema, and `ItemList` / category inclusion in `sitemap.xml` (only for categories meeting minimum active-product threshold; see Section 4). |
| **P1-3** | **`api/sitemap.js` Reliability, `lastmod`, Pagination & Scale Risks** | `frontend/api/sitemap.js:37-43,49,63-85,90-121`; `api/serializers.py:17,87`; `config/settings.py:186-193` | 1) `ProductSerializer` and `StoreSerializer` do not expose `updated_at` (`apps/products/models.py:40`, `apps/stores/models.py:49`), so `sitemap.js` emits zero `<lastmod>` timestamps.<br>2) `config/settings.py` has no DRF pagination, so `/api/products/` returns the entire DB table in one payload; as catalog grows, `sitemap.js`'s `8000ms` timeout (`line 49`) or `maxPages = 50` (`line 63`) will fail or truncate.<br>3) If API fetches fail (`!productsSuccess \|\| !storesSuccess`), `sitemap.js:114-121` still returns `200 OK` with only 7 static URLs, risking de-indexing signals.<br>4) Does not include future `/category/:slug` URLs. | Expose a lightweight backend sitemap feed (e.g., `/api/sitemap-urls/` returning only `slug` + `updated_at` for active stores, published products, and non-empty categories) OR add `updated_at` + pagination (`PAGE_SIZE=100` max or sitemap index `/sitemap-products.xml`, `/sitemap-stores.xml`). Return `503` (not `200` partial XML) if both dynamic fetches fail so crawlers retry without dropping URLs. |
| **P1-4** | **Incomplete / Unused JSON-LD Structured Data** | `frontend/index.html:26-35`; `frontend/src/components/SEO.tsx:15,28-38,89-130`; `frontend/src/pages/StoreFront.tsx:292-297`; `frontend/src/pages/ProductDetail.tsx:322` | 1) `SEOProps` declares `breadcrumbs?: Array<{ name: string; url: string }>` (`SEO.tsx:15`), **but never destructures or outputs `BreadcrumbList` schema**!<br>2) `Product` schema (`SEO.tsx:89-118`) omits `offers.availability` (`InStock`/`OutOfStock`), `offers.seller`, `offers.itemCondition`, `sku`, and real `aggregateRating`/`review` (even though real reviews exist on `ProductDetail.tsx`). *(Note: `ProductDetail.tsx:322` visually fills 5 stars when `avg_rating` is `0` — NEVER emit `aggregateRating` in JSON-LD when `review_count === 0`!)*<br>3) `Product.brand` (`apps/products/models.py:32`) is not exposed in `ProductSerializer` (`api/serializers.py:87`); `SEO.tsx:97` defaults `brand.name` to `product.store?.name`.<br>4) `StoreFront.tsx` emits **no `ClothingStore` / `LocalBusiness` schema**, and `StoreSerializer` (`api/serializers.py:17`) omits `address`, `phone`, and `tiktok_url` stored in `apps/stores/models.py:39-43`.<br>5) `index.html:26-35` has `Organization` with SVG logo (`logo.svg`) and `"sameAs": []`, and lacks `WebSite` + `SearchAction`. | Implement full JSON-LD support in `SEO.tsx` using `@graph`:<br>- **Homepage:** `Organization` (raster PNG/JPG logo, real `sameAs` social URLs, `contactPoint`) + `WebSite` (`SearchAction` targeting `/?search={search_term_string}`).<br>- **ProductDetail:** `Product` + `Offer` (`priceCurrency: "AZN"`, dynamic `availability`, `seller`, `url`) + `aggregateRating` (strictly gated on `review_count > 0`) + `BreadcrumbList`.<br>- **StoreFront:** `ClothingStore` (subtype of `LocalBusiness`/`Store` with `name`, `url`, `image`, `logo`, `address` if present, `sameAs: [instagram_url, tiktok_url]`, `aggregateRating` only if real reviews > 0) + `BreadcrumbList`.<br>- **Category Page:** `CollectionPage` / `ItemList` + `BreadcrumbList`. |
| **P1-5** | **Meta Title/Description Gaps & OG Image Choices** | `frontend/src/pages/Home.tsx:70`; `frontend/index.html:6-7`; `frontend/src/pages/StoreFront.tsx:293-295`; `frontend/src/pages/ProductDetail.tsx:255-257`; `frontend/src/components/SEO.tsx:46,51` | 1) Homepage title mismatch: `index.html:6` says `AzCloth \| Yeni tərzini kəşf et`, while `Home.tsx:70` sets `AzCloth \| Azərbaycanın yerli butikləri`. `Home.tsx:70` omits `description`, falling back to generic `siteConfig.description`.<br>2) `StoreFront.tsx:294` falls back to `"${store.name} mağazası."` (~20 chars, far below 120–155 char SERP snippet target) and sets `ogImage` to `store.logo` (often small/square) instead of `store.cover_image` (with `store.logo` fallback).<br>3) `ProductDetail.tsx:256` passes untruncated `product.description` straight into `<meta name="description">`, which can exceed 160 chars or be very short. | Unify homepage title/description between `index.html` and `Home.tsx`. Build smart meta description templates (130–155 chars) with truncation at word boundaries (`SEO.tsx`), e.g.:<br>- Store: `"{StoreName} — AzCloth-da {product_count} məhsul, ölçülər və qiymətlər. Birbaşa WhatsApp ilə əlaqə saxlayın."`<br>- Product: `"{ProductName} ({price} AZN) — {StoreName}. {truncated_description}"`<br>Prefer `store.cover_image` for `StoreFront` `ogImage` (falling back to `store.logo`, then `siteConfig.ogImage`). |
| **P1-6** | **`StoreFront.tsx` & `ProductDetail.tsx` Un-paginated / Un-filtered Product API Risk** | `config/settings.py:186-193`; `frontend/src/pages/Home.tsx:45-53`; `frontend/src/pages/Stores.tsx:11-15` | Currently DRF has no `DEFAULT_PAGINATION_CLASS`, so `/api/products/` and `/api/stores/` return unpaginated arrays. As stores/products grow to hundreds or thousands, unpaginated JSON responses will slow TTFB, bloat browser memory, and break Googlebot WRS rendering. Conversely, adding DRF pagination without updating `ProductDetail.tsx` (P0-2) and `Home.tsx`/`Stores.tsx` pagination UI will hide older products/stores from users and crawlers. | Coordinate DRF pagination rollout (`PageNumberPagination`, e.g., `page_size=24` or `36` with `?page=`) alongside UI pagination (`<Link to="?page=2">` crawlable pagination links + `rel="canonical"`/`prev`/`next` handling) and fix `ProductDetail.tsx` first. |

---

### 2.3 P2 — Internal Linking, HTML Validity, Image SEO, Trust & Core Web Vitals

| ID | Area | Verified Evidence (`file:line`) | Technical Impact & Risk | Recommended Fix |
| :--- | :--- | :--- | :--- | :--- |
| **P2-1** | **Invalid Nested `<a>` / `<Link>` in `ProductCard.tsx`** | `frontend/src/components/ProductCard.tsx:50,74-78` | `<Link to={/product/${product.slug}}>` (`line 50`) wraps `<Link to={/store/${product.store?.slug}}>` (`line 75`). Nested `<a>` tags are **invalid HTML5**; browsers split/close the outer anchor unpredictably, breaking accessibility, click semantics, and Googlebot link extraction. | Make `<article>` or `<div>` the card wrapper, place `<Link to={/product/${product.slug}}>` on the image + product title heading (`h3`/`h2`), and place the store `<Link>` as a sibling element positioned with CSS (`relative` + `absolute` badge). |
| **P2-2** | **Broken Footer Link to `noindex` Token-Gated `/store-register`** | `frontend/src/components/Footer.tsx:37`; `frontend/public/robots.txt:6`; `frontend/vercel.json:30`; `frontend/src/pages/auth/StoreRegister.tsx:250-269` | Footer link *"Satıcılar Üçün -> Mağaza Yarat"* points to `/store-register`, which is disallowed in `robots.txt:6`, marked `noindex, nofollow` in `vercel.json:30`, and immediately renders **"Etibarsız Link"** without a `?token=` parameter (`INVITED -> ACTIVE` curated onboarding). This sends crawlers to a disallowed dead-end and confuses prospective sellers. | Replace `/store-register` in `Footer.tsx:37` with an indexable **Seller Landing Page** (`/satis-et` or `/magaza-ac`, or `/contact?intent=seller` until built) explaining how curated onboarding works with a direct WhatsApp/application CTA, respecting `INVITED -> ACTIVE` governance. |
| **P2-3** | **Missing Breadcrumbs, Category Links & Related Products** | `frontend/src/pages/ProductDetail.tsx:301-335`; `frontend/src/pages/StoreFront.tsx:103-280`; `frontend/src/pages/legal/About.tsx:32` | `ProductDetail.tsx` does not display or link to `product.category`, has no breadcrumbs (`Ana Səhifə > Kateqoriya > Mağaza > Məhsul`), and shows no related products ("Oxşar məhsullar" / "Mağazanın digər məhsulları"). `StoreFront.tsx` lacks breadcrumbs and in-store category filtering. `About.tsx:32` uses `<a href="/contact">` causing a full SPA reload instead of `<Link to="/contact">`. | Add visible, accessible breadcrumb navigation (`<nav aria-label="Breadcrumb">`) on Category, Store, and Product pages matching `BreadcrumbList` JSON-LD; render clickable category pill on `ProductDetail`; add 4–8 related products (same store / same category) to eliminate crawl dead-ends; replace `<a href="/contact">` in `About.tsx:32` with `<Link>`. |
| **P2-4** | **Generic / Missing Image `alt` Attributes & Aspect Ratio Mismatch** | `frontend/src/pages/StoreFront.tsx:107,112,150,155,193,197,241,246,387`; `frontend/src/pages/ProductDetail.tsx:629` | All 4 themes in `StoreFront.tsx` use hardcoded `alt="Cover"` and `alt="Logo"` instead of descriptive Azerbaijani store names (contrast with `Stores.tsx:64,80` which uses `${store.name} mağaza üzlüyü` / `loqosu`). Minimal theme (`StoreFront.tsx:150`) sets `width={1280} height={256}` inside an `aspect-[4/5]` box. `StoreFront.tsx:387` omits `alt` completely; `ProductDetail.tsx:629` uses English `alt="Review"`. | Standardize descriptive `alt` text (`${store.name} mağaza üzlüyü`, `${store.name} loqosu`, `${product.name} - ${product.store?.name}`, `${product.name} müştəri rəyi şəkli`), fix Minimal cover intrinsic dimensions, and add `alt=""` for purely decorative/preview thumbnails. |
| **P2-5** | **Image Optimization, Third-Party Fallbacks & Render Ephemeral Media Risk** | `apps/products/models.py:79-110`; `apps/stores/models.py:37-38`; `frontend/src/components/ProductCard.tsx:18`; `DEPLOYMENT.md:62-64` | 1) `resize_image()` converts product images to JPEG (`max_width=1200`), not WebP/AVIF, with no `srcset` responsive sizes (mobile product cards download 1200px images for 300px slots). `Store.logo` and `Store.cover_image` are not resized.<br>2) Missing product/store images fall back to external `images.unsplash.com` and `api.dicebear.com` without `<link rel="preconnect">`, hurting LCP.<br>3) Per `DEPLOYMENT.md:62-64`, if Cloudinary env vars are missing on Render, local `media/` files wipe on every deploy, turning indexed product images into 404s. | Verify Cloudinary storage is active in production (`config/settings.py:132-149`); leverage Cloudinary `f_auto,q_auto,w_<width>` URL transforms (or WebP generation + `srcset`) for responsive images; host lightweight local fallback images in `frontend/public/` instead of external Unsplash/Dicebear calls. |
| **P2-6** | **Unpublished Legal Placeholders Hurting E-E-A-T** | `frontend/src/pages/legal/Terms.tsx:10,15,43`; `Privacy.tsx:10,43`; `SellerTerms.tsx:10,49` | Indexed legal pages (`api/sitemap.js:16-18`) display literal bracketed placeholders: `[Effective Date]`, `[Şirkətin hüquqi adı]`, `[Əlaqə emaili]`, `[Privacy contact]`. This undermines user trust and Google E-E-A-T quality signals. | Replace all placeholders with verified legal entity/operator details, `info@azcloth.store` (`siteConfig.contact.email`), and real effective dates (Founder input required). |
| **P2-7** | **Core Web Vitals: Missing Font Loading, Unthrottled Search, Single JS Bundle** | `frontend/src/index.css:7-8`; `frontend/index.html`; `frontend/src/App.tsx:6-28`; `frontend/src/pages/Home.tsx:43-60,153` | 1) `index.css` declares `"Playfair Display"` and `"Inter"`, but `index.html` never loads them.<br>2) `App.tsx` eagerly imports all admin, seller, auth, and buyer pages into one bundle.<br>3) `Home.tsx:92` triggers a backend `fetch()` on every keystroke without debounce.<br>4) First LCP image lacks `fetchpriority="high"`, and offscreen images lack `decoding="async"`. | Load `Inter` & `Playfair Display` (with Azerbaijani `latin-ext` subset + `display=swap` + `preconnect`) or align CSS to system/self-hosted WOFF2; `React.lazy()` code-split `/admin/*`, `/seller/*`, `/profile`, `/cart`, and auth routes; debounce search input (`300ms`); add `fetchPriority="high"` to the first above-the-fold product/store image. |

---

### 2.4 P3 — Hygiene, Locale & Growth Enablers

| ID | Area | Verified Evidence (`file:line`) | Impact & Fix |
| :--- | :--- | :--- | :--- |
| **P3-1** | **Empty Social Links & `sameAs` Array** | `frontend/src/config/site.ts:7-9,13`; `frontend/index.html:33` | Populate `siteConfig.links` (`instagram`, `facebook`, `tiktok`) and `Organization.sameAs` once official social handles are confirmed by Founder. |
| **P3-2** | **Dead Code & Unused Boilerplate** | `frontend/src/hooks/usePageTitle.ts:1-12`; `frontend/src/assets/*`; `frontend/public/icons.svg` | Remove unused `usePageTitle.ts` (all routes use `SEO.tsx`) and audit/remove unused Vite template assets (`react.svg`, `vite.svg`, `hero.png` if unused). |
| **P3-3** | **`robots.txt` & Locale Meta Polish** | `frontend/public/robots.txt:1-12`; `frontend/index.html:1-24` | Add `Disallow: /seller` (alongside `/seller/`) in `robots.txt` so `/seller` itself isn't crawled if linked; add `<meta property="og:locale" content="az_AZ" />` to `index.html` and `SEO.tsx`. |
| **P3-4** | **`SEO.tsx` Unmount Cleanup & Store Rating UX Misalignment** | `frontend/src/components/SEO.tsx:135-137`; `frontend/src/pages/ProductDetail.tsx:322` | `SEO.tsx` restores `document.title` on unmount but leaves stale `og:*` tags until the next `<SEO>` mounts; ensure every public route renders `<SEO>`. Fix `ProductDetail.tsx:322` visual star default (`product.avg_rating \|\| 5`) so 0-review products show `0` empty stars rather than 5 filled orange stars next to `(0 rəy)`. |

---

## 3. Azerbaijani Keyword Research & Search Intent Map

### 3.1 Observed Search Landscape (Verified via Public Search)
Public search results for Azerbaijani fashion queries show a fragmented market split across:
- **Large multi-category marketplaces:** Birmarket / Umico (`birmarket.az`), Alinino (`alinino.az`), Megamart (`megamart.az`) — strong domain authority for generic product keywords, but weak boutique discovery.
- **Specialized / multi-brand fashion sites:** `lili.az`, `destim.az` (women/kids), `richmen.az` (men), `emporium.az` (luxury), plus global brand local portals (`stradivarius.com`, `massimodutti.com`, `next.com.az`).
- **Instagram boutiques & ateliers (AzCloth's core supply):** Hundreds of Baku/Azerbaijan clothing boutiques sell primarily on Instagram (`@baku_shopping`, `@women_fashion_baku`, `@boutique_baku`, `@baku_dress`, etc.), which have **poor Google search discoverability**, no structured size/price filtering, and fragmented DM catalogs.

**AzCloth's SEO Wedge:** Google does *not* index Instagram posts well for structured queries like price + size + category + Baku boutique discovery. AzCloth can win search intent where shoppers want to **compare real local stores and browse filtered collections in one place** before messaging on WhatsApp.

> **Important Caveat:** Exact monthly search volumes are **unverified** (no GSC / Google Keyword Planner export exists yet). Demand tiers below (`High`, `Medium`, `Niche/Long-Tail`) are qualitative hypotheses to validate via Google Search Console impressions within 60–90 days of launch.

### 3.2 Keyword & Search Intent Map (Azerbaijani + Common Bilingual Variants)

*Note on Azerbaijani search behavior:* Users search both with proper diacritics (`ə, ö, ü, ğ, ş, ç, ı`) and ASCII transliteration (`e, o, u, g, s, c, i`), and frequently mix Russian/Turkish fashion loanwords (`abiye`, `kurtka`, `kombinezon`, `sviter`, `bazar/mağaza`). **Do NOT stuff ASCII variants or Russian words awkwardly into visible H1s/titles** — use natural Azerbaijani (`az`) in headings/copy, and rely on Google's diacritic folding plus natural product descriptions/tags.

| Cluster | Representative Queries (AZ / Translit) | Intent | Qualitative Demand Tier (Hypothesis) | Target AzCloth Page Type |
| :--- | :--- | :--- | :--- | :--- |
| **1. Marketplace & Store Discovery (Core Head)** | `onlayn geyim mağazaları`, `bakıda geyim mağazaları`, `azərbaycan geyim saytları`, `bakı butikləri`, `geyim sifarişi bakı`, `onlayn butik` | Commercial / Navigational Discovery | **High** | Homepage (`/`), Stores Directory (`/stores`) |
| **2. Local Brands & Boutiques (Differentiation Wedge)** | `yerli geyim brendləri`, `azərbaycan geyim brendləri`, `bakıda yerli dizaynerlər`, `butik geyimlər bakı`, `atelie bakı geyim` | Commercial Investigation | **Medium** | Homepage, `/stores`, Editorial Collection / Brand Spotlights |
| **3. Women's Clothing Categories** | `qadın geyimləri`, `qadın geyim mağazaları`, `qadın donları qiymətləri`, `ziyafət donları bakı`, `gündəlik donlar`, `qadın kostyumları`, `ipək don`, `kətan köynək qadın` | Transactional / Category Browse | **High** | `/category/qadin-geyimleri`, `/category/donlar`, `/category/ziyafet-donlari`, `/category/kostyumlar` |
| **4. Men's Clothing Categories** | `kişi geyimləri bakı`, `kişi geyim mağazaları`, `kişi kostyumları qiymətləri`, `kişi köynəkləri`, `kişi üst geyimləri`, `klassik kişi geyimləri` | Transactional / Category Browse | **High** | `/category/kisi-geyimleri`, `/category/kisi-kostyumlari`, `/category/koynekler` |
| **5. Fabric / Seasonal / Style Long-Tail** | `təbii kətan geyimlər`, `payız trençkotu bakı`, `yun kostyum`, `ofis tərzində qadın geyimləri`, `yay donları bakı`, `qış paltosu qadın` | High-Intent Product / Sub-Category | **Medium – Niche** | Sub-categories or curated Collection pages (only when >=6 products exist) + Product pages |
| **6. Specific Store / Brand Queries** | `[Mağaza Adı] bakı`, `[Mağaza Adı] geyim`, `[Mağaza Adı] whatsapp`, `[Mağaza Adı] instagram qiymət` | Branded Navigational (Easy Early Wins!) | **Low – Medium (High CVR)** | Storefront pages (`/store/:slug`) |
| **7. B2B Seller Acquisition** | `onlayn geyim satışı platforması`, `butik üçün sayt`, `instagram mağaza kataloqu`, `azərbaycanda geyim satmaq` | B2B Informational / Lead | **Niche (High LTV)** | Seller Info Landing Page (`/magaza-ac` / `/satis-et`) |

---

## 4. Site Architecture, Category & Store Landing-Page Strategy

### 4.1 Anti-Spam & Thin-Page Guardrails
Per AzCloth governance and Google helpful-content rules:
- **Zero programmatic doorway pages** (e.g., do NOT auto-generate `/bakida-qirmizi-s-olculu-don` or empty city+color combinations).
- **Minimum Indexability Thresholds:**
  - **Category pages (`/category/:slug`):** `index, follow` ONLY if `published_product_count >= 4` (target `>= 8` long-term). Categories with `0–3` products should either remain hidden from nav/sitemap or carry `<meta name="robots" content="noindex, follow">`.
  - **Storefront pages (`/store/:slug`):** `index, follow` ONLY if `store.status === 'ACTIVE'` AND `published_product_count >= 3` AND store has a description or logo. Newly onboarded stores with `0–2` products should temporarily output `noindex, follow` until catalog activation is complete.
  - **Faceted filter/search URLs (`?search=`, `?sort=`, `?size=`, `?color=`, `?min_price=`):** Always `noindex, follow` (or canonicalized back to the base category/home/store URL) so crawl budget isn't wasted on infinite filter permutations.

### 4.2 Target Page Hierarchy (ASCII Tree)

```text
AzCloth Homepage (/)                                      [L0 - Hub, Search, Featured Categories & New Arrivals]
├── Kateqoriyalar / Kəşf et
│   ├── Qadın Geyimləri (/category/qadin-geyimleri)       [L1 - Primary Gender/Collection Hub]
│   │   ├── Donlar (/category/donlar)                     [L2 - Leaf Category]
│   │   ├── Ziyafət Donları (/category/ziyafet-donlari)   [L2 - Leaf Category]
│   │   ├── Kostyumlar (/category/kostyumlar)             [L2 - Leaf Category]
│   │   ├── Köynəklər (/category/koynekler)               [L2 - Leaf Category]
│   │   └── Üst Geyimləri (/category/ust-geyimleri)       [L2 - Leaf Category]
│   ├── Kişi Geyimləri (/category/kisi-geyimleri)         [L1 - Primary Gender/Collection Hub]
│   └── Təbii Parçalar / Kətan (/category/tebii-ketan)    [L1/L2 - Material/Niche Category]
├── Mağazalar (/stores)                                   [L1 - Store Directory Hub]
│   └── [Mağaza Adı] (/store/:storeSlug)                  [L2 - Individual Storefront]
│       └── [Məhsul Adı] (/store/:storeSlug/:productSlug) [L3 - Product Detail (resolves slug collision)]
├── Haqqımızda (/about)                                   [L1 - Trust / Discovery Model Explainer]
├── Əlaqə (/contact)                                      [L1 - Support & WhatsApp]
├── Mağaza Aç / Satıcılar Üçün (/magaza-ac)               [L1 - Curated Onboarding Info & CTA (replaces /store-register link in footer)]
├── Hüquqi (/terms, /privacy, /seller-terms)              [L1 - Footer Legal Pages]
└── Private / Noindex Routes                              [robots.txt Disallow + X-Robots-Tag: noindex]
    └── /cart, /login, /register, /store-register?token=..., /profile, /seller/*, /admin/*
```

### 4.3 Visual Sitemap & Navigation Zones (Mermaid)

```mermaid
graph TD
    subgraph Header Nav
        HOME["Ana Səhifə (/)"]
        STORES["Mağazalar (/stores)"]
        CAT_W["Qadın (/category/qadin-geyimleri)"]
        CAT_M["Kişi (/category/kisi-geyimleri)"]
    end

    subgraph Footer Nav
        ABOUT["Haqqımızda (/about)"]
        CONTACT["Əlaqə (/contact)"]
        SELL["Mağaza Aç (/magaza-ac)"]
        LEGAL["Qaydalar (/terms, /privacy, /seller-terms)"]
    end

    HOME --> STORES
    HOME --> CAT_W
    HOME --> CAT_M
    HOME --> ABOUT
    HOME --> CONTACT
    HOME --> SELL

    CAT_W --> CAT_D["Donlar (/category/donlar)"]
    CAT_W --> CAT_Z["Ziyafət Donları (/category/ziyafet-donlari)"]
    CAT_M --> CAT_K["Kostyumlar (/category/kostyumlar)"]

    STORES --> STORE["Mağaza (/store/:storeSlug)"]
    STORE --> PROD["Məhsul (/store/:storeSlug/:productSlug)"]
    CAT_D --> PROD
    PROD -->|Breadcrumb + Link| STORE
    PROD -->|Breadcrumb + Link| CAT_D
```

### 4.4 URL Map & On-Page Template Specification

| Page Type | URL Pattern | Canonical Rule | Title Template | H1 & Content Structure |
| :--- | :--- | :--- | :--- | :--- |
| **Homepage** | `/` | `https://www.azcloth.store/` | `AzCloth \| Azərbaycanın yerli geyim mağazaları və butikləri` | `H1`: Hero headline; below-fold crawlable category cards + featured active stores + latest products + 1 short FAQ/discovery explainer block. |
| **Category** | `/category/:slug` (or `/kateqoriya/:slug` — keep `/category/:slug` for consistency with existing English route nouns `/stores`, `/product`) | `https://www.azcloth.store/category/:slug` (strip `?search=`, `?sort=`; `?page=N` self-canonicalizes if paginated) | `{CategoryName} — Qiymətlər və Yerli Mağazalar \| AzCloth` | Breadcrumb (`Ana Səhifə > {CategoryName}`) + `H1: {CategoryName}` + concise 2-3 sentence Azerbaijani intro describing variety across local stores + product grid + links to sibling categories. |
| **Stores Directory** | `/stores` | `https://www.azcloth.store/stores` | `Bakı və Azərbaycan Geyim Mağazaları \| AzCloth` | `H1: Bütün Mağazalar` + brief intro + store cards (with real product count, rating only if >0, and city/district badge when `address` is populated). |
| **Storefront** | `/store/:storeSlug` | `https://www.azcloth.store/store/:storeSlug` | `{StoreName} — Məhsullar və WhatsApp Əlaqə \| AzCloth` | Breadcrumb (`Ana Səhifə > Mağazalar > {StoreName}`) + `H1: {StoreName}` + store bio, location (`address`), Instagram/TikTok/WhatsApp links + in-store category filter + store products. |
| **Product Detail** | `/store/:storeSlug/:productSlug` *(301/fallback from legacy `/product/:slug`)* | `https://www.azcloth.store/store/:storeSlug/:productSlug` | `{ProductName} — {Price} AZN \| {StoreName} \| AzCloth` | Breadcrumb (`Ana Səhifə > {Category} > {StoreName} > {ProductName}`) + `H1: {ProductName}` + clickable category & store links + variant sizes/colors + WhatsApp/Cart CTA + real reviews + 4–8 related products. |
| **Seller Info** | `/magaza-ac` (or `/for-sellers`) | `https://www.azcloth.store/magaza-ac` | `AzCloth-da Mağaza Açın — Yerli Butiklər Üçün Kataloq \| AzCloth` | Explains discovery + WhatsApp model (0% komissiya), curated `INVITED -> ACTIVE` onboarding process, and direct WhatsApp inquiry button. Replaces `/store-register` in `Footer.tsx`. |

### 4.5 Recommended Category Taxonomy Adjustment
Looking at `seed_db.py:26-28`, current categories are flat (`Təbii Kətan`, `Kostyumlar`, `Donlar`), and `seller_views.py:169` references a `Digər` fallback. Flat material+garment categories cause overlap (`Təbii Kətan` vs `Köynəklər`).
- **Recommendation (Coordinator / Product Decision):** Add an optional `parent` self-FK (or `gender` tag: `qadin`, `kisi`, `unisex`) to `Category` (`apps/products/models.py:6-14`) and standardize 8–12 clean Azerbaijani garment categories (e.g., *Donlar, Ziyafət donları, Kostyumlar, Köynəklər və bluzlar, Şalvar və cinslər, Üst geyimləri, İdman və gündəlik, Ayaqqabı və çantalar, Aksesuarlar*), keeping `Təbii kətan` as a curated collection or attribute rather than conflicting with garment types.

---

## 5. Prioritized Organic Growth & Technical Implementation Roadmap

### Phase 2 — Technical Foundation & Indexability Sprint (Engineering + QA)

1. **Ticket SEO-1 (P0): Fix `ProductDetail.tsx` Single-Item Fetch & Error Handling**
   - *Scope:* Replace `/api/products/` + `.find()` with `/api/products/${slug}/` (or store+product endpoint); handle HTTP `404` vs `5xx` distinctly so transient failures never inject `noindex`.
   - *Acceptance Criteria:* Opening any product makes 1 targeted detail request; `404` shows not-found with `noindex`; network/5xx shows retry UI without `noindex`.
2. **Ticket SEO-2 (P0): Resolve Product Slug Uniqueness Collision**
   - *Scope:* Choose between `/store/:storeSlug/:productSlug` routing (recommended; preserves per-store uniqueness and strengthens semantic URL hierarchy) OR globally unique `Product.slug`. Update `App.tsx`, `ProductCard.tsx`, `Cart.tsx`, `api/views.py`, `api/sitemap.js`, and redirect legacy `/product/:slug`.
   - *Acceptance Criteria:* Two stores can publish products with the same name without URL collision or cross-store resolution bugs; `sitemap.xml` has zero duplicate `<loc>` entries.
3. **Ticket SEO-3 (P0): Edge Meta Injection / Pre-rendering for Bots & WhatsApp Previews**
   - *Scope:* Implement Vercel Edge Middleware (or Serverless HTML rewriter) that intercepts `/`, `/stores`, `/category/:slug`, `/store/:slug`, and product pages, fetches lightweight metadata from Django (`GET /api/seo-meta/?path=...` with short edge cache), and injects accurate `<title>`, `<meta name="description">`, `<link rel="canonical">`, `og:*` (with real `og:image`), `twitter:*`, and JSON-LD into the HTML response before serving.
   - *Acceptance Criteria:* `curl -A "WhatsApp/2.23"` and `curl -A "Googlebot"` on a product URL and store URL receive full `<title>`, `og:title`, `og:description`, `og:image`, `canonical`, and JSON-LD in raw HTTP `200` HTML without executing JS. Unknown/missing slugs return HTTP `404`.
4. **Ticket SEO-4 (P0/P1): Host Canonicalization (`vercel.json`) & Default 1200x630 `og:image`**
   - *Scope:* Add `azcloth.store` -> `www.azcloth.store` `301` redirect in `vercel.json`; create `frontend/public/og-default.jpg` (1200x630) and PNG `logo-square.png` for `Organization` schema; wire into `index.html` and `siteConfig.ogImage`.
5. **Ticket SEO-5 (P1): Fix `StoreFront` Product Query (`?store=<slug>`) & Add Category Pages (`/category/:slug`)**
   - *Scope:* Add `?store=<slug>` filter to `ProductViewSet` (`api/views.py`); update `StoreFront.tsx` to use `?store=${slug}`; add `/category/:slug` route, category navigation links on `Home.tsx`/`Navbar.tsx`, and URL-synced filtering.
6. **Ticket SEO-6 (P1): Upgrade `SEO.tsx` JSON-LD (`BreadcrumbList`, `Product`, `ClothingStore`, `WebSite`)**
   - *Scope:* Implement `BreadcrumbList` rendering in `SEO.tsx`; add `offers.availability`, `offers.seller`, `brand`, and conditional `aggregateRating` (`review_count > 0` only) to `Product` schema; expose `address`, `phone`, `tiktok_url`, `updated_at` in `StoreSerializer` and emit `ClothingStore` schema on `StoreFront.tsx`; fix visual 5-star zero-review bug in `ProductDetail.tsx:322`.
7. **Ticket SEO-7 (P1): Harden `api/sitemap.js` & Expose `updated_at` + Category URLs**
   - *Scope:* Add backend lightweight sitemap endpoint (or `updated_at` + pagination) covering active stores (`>=3` products), published products, non-empty categories (`>=4` products), and static pages; return `503` if API fails completely.
8. **Ticket SEO-8 (P2): HTML/UX/CWV Cleanup**
   - *Scope:* Fix nested `<Link>` in `ProductCard.tsx`; fix `Footer.tsx` `/store-register` link -> `/magaza-ac`; add breadcrumbs + related products on `ProductDetail.tsx`; fix `StoreFront.tsx` `alt` attributes; remove `[Effective Date]` legal placeholders (pending Founder details); route-level `React.lazy` splitting; debounce search; load fonts properly; self-host fallback images; verify Cloudinary image transforms (`f_auto,q_auto`).

---

### Phase 3 — Post-Launch Organic Growth & 2-Person Operations (Months 1–6)

1. **Measurement & Indexing Setup (Week 1 post-Phase 2 deploy — Founder 30 min):**
   - Verify `https://www.azcloth.store` (Domain property) in **Google Search Console (GSC)** and submit `https://www.azcloth.store/sitemap.xml`.
   - Verify **Bing Webmaster Tools** (imports from GSC in 2 clicks; feeds DuckDuckGo/AI search indexes).
   - Connect GA4 / analytics events on WhatsApp clicks (`track_whatsapp`), product views, and category clicks so organic traffic can be traced directly to WhatsApp leads.
2. **Curated Store Activation Quality Gate (Ongoing — Founder + Finance):**
   - Before marking an invited store `ACTIVE` and indexable, enforce a 5-point SEO checklist during catalog Excel import / review:
     1. Natural Azerbaijani product title (`"[Rəng/Material] [Məhsul Növü]"` — e.g. *"Qara İpək Ziyafət Donu"*, not *"Don 123"*).
     2. Correct category assigned (avoid dumping items into `Digər`).
     3. 2–3 sentences of honest product details (fabric, fit, occasion) in `description`.
     4. Store `description`, `logo`, `cover_image`, and `address` (city/district, e.g. *"Bakı, Nərimanov r."* or *"28 May"*) filled out.
     5. Real clear photos (stored persistently in Cloudinary).
3. **High-Leverage Editorial / Collection Hub Strategy (Months 2–4, Low Bandwidth for 2-Person Team):**
   - Instead of maintaining a high-frequency fashion blog, publish **1–2 evergreen, high-intent Azerbaijani guide/collection pages per month** once 10+ active stores exist (e.g., `/category/ziyafet-donlari` guide, *"Bakıda yerli geyim brendləri və butiklər"* directory hub) that link directly to real, in-stock AzCloth stores and products.
4. **Local Store Backlink & Cross-Discovery Flywheel (Zero Ad Spend):**
   - Give every onboarded boutique a clean shareable link (`azcloth.store/store/<slug>`) to place in their Instagram bio / Linktree / TikTok bio / WhatsApp Business catalog description. Every store bio link drives both referral shoppers and branded search signals.

### 5.1 Measurable SEO KPIs (Tracked Post-Launch)

| Metric | Baseline (Current) | 90-Day Target (Post-Phase 2) | Source |
| :--- | :--- | :--- | :--- |
| Indexed Valid Pages (`/` + `/stores` + stores + products + categories) | Unverified (CSR risks soft-404s) | 100% of active stores (`>=3` products) & published products indexed; 0 soft-404s | Google Search Console |
| Rich Result Eligibility (`Product`, `BreadcrumbList`, `Store`) | Partial `Product` only (no availability/breadcrumbs) | 0 critical structured-data errors across Product & Store URLs | GSC Enhancements / Rich Results Test |
| WhatsApp / Social Link Preview Accuracy | Broken (static title, no `og:image`) | 100% of shared store/product URLs show unique title, price/store info & photo | Manual WhatsApp / Meta Sharing Debugger |
| Organic Search Clicks & Impressions | Unknown / Unconfigured | Track weekly baseline; target >=25% MoM impression growth in Months 2–4 | Google Search Console |
| Organic-Attributed WhatsApp Clicks | Not segmented | Track `utm`/landing-page organic sessions -> `track_whatsapp` conversion rate | Analytics + Backend Stats |


---

## 6. Azerbaijani Category Landing Page Meta & Intro Copy Templates (Batch 2 Spec)

> **Engineering Usage:** Map `category.slug` in a frontend config dictionary (e.g. `frontend/src/config/categoryMeta.ts`) with a clean dynamic fallback for any new category added in Django Admin. Apply the indexability guard: emit `noindex={products.length < 4}` (when unfiltered on page 1) so empty or near-empty categories do not trigger thin-content flags.

### 6.1 Dynamic Fallback Template (Any `category.slug`)
- **Meta Title (`<title>` via `SEO` `title` prop):** `{category.name} — Yerli Mağazalar və Qiymətlər` *(renders as `{category.name} — Yerli Mağazalar və Qiymətlər | AzCloth`)*
- **Meta Description (130–155 chars):** `AzCloth-da yerli butik və mağazaların {category.name.toLowerCase()} kolleksiyası. Ölçü, rəng və qiymətlərə baxın, satıcı ilə birbaşa WhatsApp-da əlaqə saxlayın.`
- **H1:** `{category.name}`
- **Intro Copy (2 sentences):** `Azərbaycandakı seçilmiş geyim mağazalarının {category.name.toLowerCase()} modellərini bir səhifədə kəşf edin. Bəyəndiyiniz məhsulun ölçü və qiymətini yoxlayıb birbaşa mağaza ilə WhatsApp üzərindən əlaqə saxlaya bilərsiniz.`

### 6.2 Core Category Copy Dictionary (`frontend/src/config/categoryMeta.ts`)

| Category Slug | H1 | Meta Title (`SEO.title`) | Meta Description (<=158 chars) | On-Page Intro Copy (2–3 natural sentences) |
| :--- | :--- | :--- | :--- | :--- |
| `qadin-geyimleri` | Qadın Geyimləri | Qadın Geyimləri — Bakı Butikləri və Qiymətlər | Bakı və Azərbaycanın yerli butiklərindən qadın geyimləri. Gündəlik, ofis və ziyafət modellərini müqayisə edin, satıcıya birbaşa WhatsApp-da yazın. | Yerli butiklərin və müstəqil geyim mağazalarının təqdim etdiyi qadın geyim kolleksiyalarını kəşf edin. Gündəlik tərzdən klassik ofis və ziyafət geyimlərinə qədər müxtəlif ölçüləri bir yerdə incələyin və satıcı ilə birbaşa WhatsApp-da dəqiqləşdirin. |
| `kisi-geyimleri` | Kişi Geyimləri | Kişi Geyimləri — Mağazalar və Qiymətlər | AzCloth-da kişi geyimləri: kostyumlar, köynəklər və gündəlik modellər. Yerli mağazaların qiymətlərinə baxın və WhatsApp ilə sifariş edin. | Azərbaycandakı seçilmiş mağazaların kişi geyim modelləri bir kataloqda toplanıb. Klassik kostyum, köynək və gündəlik geyim variantlarını ölçü və qiymətə görə nəzərdən keçirib mağaza ilə birbaşa əlaqə saxlayın. |
| `donlar` | Donlar | Qadın Donları — Modellər və Qiymətlər | Yerli butiklərdən gündəlik, kətan, ipək və klassik qadın donları. Qiymət və ölçüləri incələyin, mağazaya WhatsApp-da yazın. | Gündəlik rahatlıqdan xüsusi görüşlərə qədər fərqli kəsim və parçalarda qadın donlarını kəşf edin. Hər modelin mövcud ölçülərini və qiymətini görüb birbaşa satıcı mağaza ilə WhatsApp-da danışa bilərsiniz. |
| `ziyafet-donlari` | Ziyafət Donları | Ziyafət Donları — Bakı Butikləri və Qiymətlər | Toy, nişan və xüsusi tədbirlər üçün yerli butiklərin ziyafət donları. Kolleksiyaya baxın və satıcı ilə WhatsApp-da əlaqə saxlayın. | Xüsusi tədbirlər, nişan və axşam mərasimləri üçün yerli butik və atelyelərin təqdim etdiyi ziyafət donlarını incələyin. Ölçü uyğunluğu və əlavə detallar üçün birbaşa mağaza ilə WhatsApp üzərindən əlaqə qurun. |
| `kostyumlar` | Kostyumlar | Kostyumlar — Klassik və Gündəlik Modellər | Yerli geyim mağazalarından qadın və kişi kostyumları. Parça, ölçü və qiymətlərə baxın, birbaşa satıcıya WhatsApp-da yazın. | İş mühiti və rəsmi görüşlər üçün klassik kəsimli, eləcə də gündəlik tərzə uyğun kostyum kolleksiyalarını bir arada görün. Mövcud ölçüləri yoxladıqdan sonra mağaza ilə birbaşa əlaqə saxlaya bilərsiniz. |
| `koynekler` | Köynəklər | Köynəklər — Kətan, Pambıq və Klassik Modellər | Yerli mağazalardan kişi və qadın köynəkləri. Kətan, pambıq və klassik modellərin qiymətlərini incələyin, WhatsApp ilə əlaqə saxlayın. | Gündəlik və ofis üslubuna uyğun kətan, pambıq və klassik köynəkləri yerli mağazaların kataloqundan seçin. Bəyəndiyiniz məhsulun rəng və ölçüsünü seçib satıcıya birbaşa mesaj göndərin. |
| `tebii-ketan` | Təbii Kətan Geyimlər | Təbii Kətan Geyimlər — Yerli Butiklər | Nəfəsalan təbii kətan köynək, don və şalvar modelləri yerli butiklərdə. Qiymət və ölçüləri görüb WhatsApp-da sifariş edin. | Təbii kətan parçasından hazırlanmış köynək, don və yay dəstlərini AzCloth mağazalarında kəşf edin. Mövcud stok və ölçü məlumatını yoxlayıb satıcı ilə birbaşa WhatsApp-da əlaqə saxlayın. |
| `ust-geyimleri` | Üst Geyimləri | Üst Geyimləri — Trençkot, Palto və Gödəkçələr | Payız və qış mövsümü üçün trençkot, palto və gödəkçə modelləri. Yerli mağazaların qiymətlərinə baxın, WhatsApp-da yazın. | Mövsümə uyğun trençkot, palto, pencək və gödəkçə modellərini seçilmiş mağazalardan bir səhifədə incələyin. Material və ölçü suallarınız üçün satıcı ilə birbaşa WhatsApp-da əlaqə saxlayın. |
| `salvar-ve-cinsler` | Şalvar və Cinslər | Şalvar və Cinslər — Modellər və Qiymətlər | Yerli mağazalardan klassik şalvar və gündəlik cins modelləri. Ölçü və qiymətləri müqayisə edin, WhatsApp ilə əlaqə saxlayın. | Klassik ofis şalvarlarından gündəlik cinslərə qədər fərqli kəsimləri bir kataloqda nəzərdən keçirin. Uyğun ölçünü seçərək mağaza ilə birbaşa WhatsApp-da dəqiqləşdirə bilərsiniz. |
| `idman-ve-gundelik` | İdman və Gündəlik Geyimlər | İdman və Gündəlik Geyimlər — Yerli Mağazalar | Rahat gündəlik və idman tərzində geyim dəstləri yerli mağazalarda. Modellərə baxın və WhatsApp-da satıcıya yazın. | Hərəkət rahatlığı verən gündəlik dəstlər, svitşotlar və idman tərzində geyimləri yerli mağazaların kolleksiyasından seçin. Qiymət və ölçü məlumatı üçün birbaşa satıcıya yazın. |
| `ayaqqabi-ve-cantalar` | Ayaqqabı və Çantalar | Ayaqqabı və Çantalar — Mağazalar və Qiymətlər | Yerli mağaza və butiklərdən ayaqqabı və çanta modelləri. Şəkillərə və qiymətlərə baxın, WhatsApp-da əlaqə saxlayın. | Geyim tərzinizi tamamlayacaq ayaqqabı və çanta seçimlərini AzCloth mağazalarında araşdırın. Məhsul detallarını görüb birbaşa satıcı ilə WhatsApp üzərindən əlaqə saxlaya bilərsiniz. |
| `aksesuarlar` | Aksesuarlar | Geyim Aksesuarları — Şərf, Kəmər və Detallar | Yerli butiklərin təqdim etdiyi şərf, kəmər və moda aksesuarları. Qiymətləri yoxlayın, WhatsApp ilə sifariş edin. | Gündəlik və ziyafət geyimlərini tamamlayan aksessuar modellərini yerli mağazalardan kəşf edin. Stok və çatdırılma şərtlərini satıcı ilə birbaşa WhatsApp-da dəqiqləşdirin. |

### 6.3 Supporting Route Meta & Seller Info Page Copy (`/magaza-ac`)
- **Product Meta Description Builder (`ProductDetail.tsx`):**
  - If `product.description` is non-empty: truncate cleanly at ~115 chars on word boundary, formatted as `"{product.name} ({displayPrice} ₼) — {storeName}. {shortDesc}"` (capped at 158 chars).
  - If empty: `"{product.name} ({displayPrice} ₼) — {storeName} mağazasında. Ölçü və rəng seçimlərinə baxın, birbaşa WhatsApp ilə əlaqə saxlayın."`
- **Storefront Meta Description Builder (`StoreFront.tsx`):**
  - If `store.description` is non-empty (`>= 30` chars): `"{store.name}: {shortDesc} ({productCount} məhsul)"` (capped at 158 chars).
  - If empty/short: `"{store.name} mağazasının AzCloth kataloqu: {productCount} aktiv məhsul, ölçülər və qiymətlər. Birbaşa WhatsApp-da yazın."`
- **Seller Info Page (`/magaza-ac`, replaces broken `/store-register` footer link):**
  - `SEO.title`: `"AzCloth-da Mağaza Açın — Yerli Butiklər Üçün Kataloq"`
  - `SEO.description`: `"Geyim mağazanızın məhsullarını AzCloth-da təqdim edin. 0% komissiya və birbaşa WhatsApp sifarişləri ilə yeni alıcılara çatın."`
  - `H1`: `"Mağazanızı AzCloth-da Təqdim Edin"`
  - *Note on governance:* Page copy must explicitly state that stores join via curated invitation (`dəvət və təsdiq əsasında`) and direct inquiries go to AzCloth's WhatsApp (`whatsappLink(...)`) — zero self-service registration form.

---

## 7. JSON-LD Schema Blueprints (`SEO.tsx` & `index.html` Batch 2 Spec)

> **Strict Integrity Rules for `@engineering`:**
> 1. **Use `@graph` in `#route-schema`:** Output a single JSON-LD object `{ "@context": "https://schema.org", "@graph": [...] }` on dynamic routes so `Product` / `ClothingStore` / `CollectionPage` combine cleanly with `BreadcrumbList`.
> 2. **Never emit `aggregateRating` with 0 reviews:** Only attach `aggregateRating` when `reviewCount > 0` AND `avgRating > 0` (rounded to 1 decimal). Fix `ProductDetail.tsx:322` so 0-review UI stars do not default to `5`.
> 3. **Never pass `undefined`, `null`, or empty strings** into schema properties — omit optional keys if empty.
> 4. **All URLs must be absolute** (`https://www.azcloth.store/...`) and all social links (`sameAs`) must be validated as `https://` URLs.

### 7.1 `index.html` Static `Organization` + `WebSite` (`@graph`)
Replace the single `Organization` block in `frontend/index.html:26-35` with a combined `@graph` (populate `sameAs` once official social URLs are configured in `siteConfig.links`, and replace `/logo.svg` with a raster PNG `https://www.azcloth.store/logo-square.png` once created):

```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": "https://www.azcloth.store/#organization",
      "name": "AzCloth",
      "url": "https://www.azcloth.store",
      "logo": {
        "@type": "ImageObject",
        "url": "https://www.azcloth.store/logo-square.png"
      },
      "email": "info@azcloth.store",
      "contactPoint": {
        "@type": "ContactPoint",
        "contactType": "customer service",
        "email": "info@azcloth.store",
        "availableLanguage": ["az"]
      }
    },
    {
      "@type": "WebSite",
      "@id": "https://www.azcloth.store/#website",
      "name": "AzCloth",
      "url": "https://www.azcloth.store",
      "inLanguage": "az",
      "publisher": {
        "@id": "https://www.azcloth.store/#organization"
      },
      "potentialAction": {
        "@type": "SearchAction",
        "target": {
          "@type": "EntryPoint",
          "urlTemplate": "https://www.azcloth.store/?search={search_term_string}"
        },
        "query-input": "required name=search_term_string"
      }
    }
  ]
}
```
*(Add `"sameAs": ["https://instagram.com/..."]` to `Organization` only after Founder confirms non-empty URLs; never emit `"sameAs": []` if avoidable, or omit until populated.)*

### 7.2 `BreadcrumbList` Builder (Implemented inside `SEO.tsx`)
Destructure `breadcrumbs` in `SEO.tsx:28-38` and build:

```ts
// Input: breadcrumbs?: Array<{ name: string; url: string }>
// Always pass absolute URLs or prefix with siteConfig.url
const buildBreadcrumbSchema = (breadcrumbs: Array<{ name: string; url: string }>) => ({
  "@type": "BreadcrumbList",
  "itemListElement": breadcrumbs.map((crumb, index) => ({
    "@type": "ListItem",
    "position": index + 1,
    "name": crumb.name,
    "item": crumb.url.startsWith('http')
      ? crumb.url
      : `${siteConfig.url}${crumb.url.startsWith('/') ? '' : '/'}${crumb.url}`
  }))
});
```

Example usage on `ProductDetail.tsx`:
```ts
[
  { name: 'Ana Səhifə', url: '/' },
  ...(product.category ? [{ name: product.category.name, url: `/category/${product.category.slug}` }] : []),
  ...(product.store ? [{ name: product.store.name, url: `/store/${product.store.slug}` }] : []),
  { name: product.name, url: canonicalPath }
]
```

### 7.3 `Product` Schema Blueprint (`SEO.tsx` for `ProductDetail.tsx`)
Update `SEO.tsx:89-118` to construct:

```ts
// Stock calculation across selectedVariant or all product variants
const hasStock = selectedVariant
  ? selectedVariant.stock > 0
  : Array.isArray(product.variants) && product.variants.some((v: any) => v.stock > 0);

const productSchema: Record<string, any> = {
  "@type": "Product",
  "@id": `${baseCanonical}#product`,
  "name": product.name,
  "url": baseCanonical,
  "brand": {
    "@type": "Brand",
    "name": (product.brand && product.brand.trim()) || product.store?.name || siteConfig.name
  },
  ...(ogImage ? { "image": [ogImage] } : {}),
  ...(product.description ? { "description": product.description } : {}),
  ...(product.category?.name ? { "category": product.category.name } : {}),
  ...(selectedVariant?.sku ? { "sku": selectedVariant.sku } : { "sku": `AZC-${product.id}` }),
};

if (productPrice !== undefined && productPrice !== null && Number(productPrice) > 0) {
  productSchema.offers = {
    "@type": "Offer",
    "url": baseCanonical,
    "priceCurrency": "AZN",
    "price": Number(productPrice).toFixed(2),
    "availability": hasStock ? "https://schema.org/InStock" : "https://schema.org/OutOfStock",
    "itemCondition": "https://schema.org/NewCondition",
    ...(product.store?.name ? {
      "seller": {
        "@type": "ClothingStore",
        "name": product.store.name,
        ...(product.store.slug ? { "url": `${siteConfig.url}/store/${product.store.slug}` } : {})
      }
    } : {})
  };
}

if (Number(product.review_count) > 0 && Number(product.avg_rating) > 0) {
  productSchema.aggregateRating = {
    "@type": "AggregateRating",
    "ratingValue": Number(product.avg_rating).toFixed(1),
    "reviewCount": Number(product.review_count),
    "bestRating": 5,
    "worstRating": 1
  };
}
```

### 7.4 `ClothingStore` Schema Blueprint (`SEO.tsx` for `StoreFront.tsx`)
Add optional `store?: any` prop to `SEOProps` in `SEO.tsx` and emit when `store` is passed:

```ts
const safeHttpUrl = (url?: string) =>
  url && /^https?:\/\//i.test(url.trim()) ? url.trim() : null;

const sameAsLinks = [
  safeHttpUrl(store.instagram_url),
  safeHttpUrl(store.tiktok_url),
].filter(Boolean) as string[];

const storeImages = [
  store.cover_image ? getAbsoluteMediaUrl(store.cover_image) : null,
  store.logo ? getAbsoluteMediaUrl(store.logo) : null,
].filter(Boolean) as string[];

const storeSchema: Record<string, any> = {
  "@type": "ClothingStore",
  "@id": `${baseCanonical}#store`,
  "name": store.name,
  "url": baseCanonical,
  ...(store.description ? { "description": store.description } : {}),
  ...(storeImages.length > 0 ? { "image": storeImages } : {}),
  ...(store.logo ? { "logo": getAbsoluteMediaUrl(store.logo) } : {}),
  ...(store.phone ? { "telephone": store.phone } : {}),
  ...(store.address ? {
    "address": {
      "@type": "PostalAddress",
      "streetAddress": store.address,
      "addressCountry": "AZ"
    }
  } : {}),
  ...(sameAsLinks.length > 0 ? { "sameAs": sameAsLinks } : {}),
};
```
*(Note: Do NOT emit `aggregateRating` on `ClothingStore` unless the backend exposes an explicit `review_count` for the store alongside `avg_rating` and `review_count > 0` — Google requires `reviewCount` or `ratingCount` on `AggregateRating`.)*

### 7.5 `CollectionPage` + `ItemList` Blueprint (Optional for `/category/:slug` and `/stores`)
Add optional `collectionItems?: Array<{ name: string; url: string }>` prop to `SEO.tsx` (capped at first 12–24 items rendered on page):

```ts
const collectionSchema = {
  "@type": "CollectionPage",
  "@id": `${baseCanonical}#collection`,
  "name": title || siteConfig.name,
  "description": truncatedDescription,
  "url": baseCanonical,
  ...(collectionItems?.length ? {
    "mainEntity": {
      "@type": "ItemList",
      "numberOfItems": collectionItems.length,
      "itemListElement": collectionItems.slice(0, 24).map((item, idx) => ({
        "@type": "ListItem",
        "position": idx + 1,
        "name": item.name,
        "url": item.url.startsWith('http') ? item.url : `${siteConfig.url}${item.url}`
      }))
    }
  } : {})
};
```

### 7.6 Verification Checklist for Batch 2 QA (`qa-security` / `seo-growth`)
- [ ] Single `#route-schema` script element outputs valid JSON (`{ "@context": "https://schema.org", "@graph": [...] }`) with no duplicate schemas or stale tags across SPA navigation.
- [ ] `Product` JSON-LD includes `offers.availability` (`InStock`/`OutOfStock`), `offers.priceCurrency: "AZN"`, `offers.seller`, and omits `aggregateRating` when `review_count === 0`.
- [ ] `ClothingStore` JSON-LD filters `sameAs` to valid `https://` URLs only and includes `address` when set.
- [ ] `BreadcrumbList` renders on `/category/:slug`, `/store/:slug`, and product detail pages with sequential `position` (`1..N`) matching visible breadcrumbs.
- [ ] Passes Google Rich Results Test (`https://search.google.com/test/rich-results`) and Schema.org Validator (`https://validator.schema.org/`) with 0 errors.


---

## 8. Wave 3A — Batch 2 SEO Verification Report & Status Checklist

**Verified Against Repo State (Read-Only Inspection):** `frontend/index.html`, `frontend/src/components/SEO.tsx`, `frontend/src/pages/CategoryPage.tsx`, `frontend/src/config/categoryMeta.ts`, `frontend/src/components/ProductCard.tsx`, `frontend/src/pages/ProductDetail.tsx`, `frontend/src/pages/StoreFront.tsx`, `frontend/src/pages/Stores.tsx`, `frontend/src/pages/Home.tsx`, `frontend/src/components/Footer.tsx`, `frontend/src/pages/legal/About.tsx`, `frontend/src/utils/url.ts`, `frontend/src/App.tsx`, `frontend/api/sitemap.js`, `frontend/vercel.json`, `frontend/public/robots.txt`, `frontend/public/`, and `api/views.py`.

### 8.1 Implementation Status Checklist

| Audit Item / Requirement | Status | Code Evidence | Verification Notes |
| :--- | :--- | :--- | :--- |
| **Apex -> `www` 301 Redirect & Security Headers** | **DONE** | `frontend/vercel.json:1-33,47-49` | `azcloth.store` and `azcloth.vercel.app` permanently `301` redirect to `https://www.azcloth.store/$1`. Added `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `/forgot-password` `X-Robots-Tag: noindex, nofollow`. |
| **`robots.txt` Private Route Blocks** | **DONE** | `frontend/public/robots.txt:1-14` | Disallows `/cart`, `/login`, `/register`, `/forgot-password`, `/store-register`, `/profile`, `/seller`, `/seller/`, `/admin`, `/admin/`; declares `Sitemap: https://www.azcloth.store/sitemap.xml`. |
| **Static `index.html` Canonical, Fonts, Locale & `@graph`** | **DONE** | `frontend/index.html:9-77` | Canonical link, `og:locale: az_AZ`, Google Fonts (`Inter`, `Playfair Display` + `display=swap`), unified title with `Home.tsx:92`, and `Organization` + `WebSite` (`SearchAction`) `@graph`. *(See §8.2 for missing `logo-square.png` & `og-default.jpg` assets.)* |
| **Global Product Slug Uniqueness & Detail Fetch** | **DONE** | `apps/products/models.py:48-63`; `api/serializers.py`; `ProductDetail.tsx:59-64,135-161` | Backend generates globally unique product slugs (`Product.objects.filter(slug=slug).exists()`). `ProductDetail.tsx` fetches `/api/products/${encodeURIComponent(slug)}/` and separates `404` (`noindex={true}`) from `fetchError` (retry UI, no `noindex`). |
| **Storefront `?store=<slug>` Isolation** | **DONE** | `api/views.py:114-116`; `StoreFront.tsx:38-55` | `ProductViewSet` filters `store__slug=store_slug`; `StoreFront.tsx` fetches `/api/products/?store=${encodeURIComponent(slug)}` and handles `404` vs `fetchError` cleanly. |
| **Indexable Category Pages (`/category/:slug`)** | **DONE** | `App.tsx:54`; `CategoryPage.tsx:1-149`; `categoryMeta.ts:1-95`; `Home.tsx:135-143` | Implemented `/category/:slug` with 12-category AZ copy dictionary + fallback, crawlable `<Link>` pills on `Home.tsx`, category links on `ProductCard.tsx:102` and `ProductDetail.tsx:474`, and thin-page guard `noindex={!loading && !fetchError && products.length < 4}` (`CategoryPage.tsx:71`). |
| **JSON-LD (`BreadcrumbList`, `Product`, `ClothingStore`, `CollectionPage`)** | **DONE** | `SEO.tsx:113-268`; `ProductDetail.tsx:355-379`; `StoreFront.tsx:534-549`; `CategoryPage.tsx:57-74` | Outputs valid `@graph` JSON-LD. `Product` includes `Offer` (`AZN`, `InStock`/`OutOfStock`, `NewCondition`, `seller`), `brand`, `sku`, and conditional `aggregateRating` strictly when `reviewCount > 0 && avgRating > 0` (`SEO.tsx:185`). `ProductDetail.tsx:366` fixes 0-review star display. `ClothingStore` sanitizes `sameAs` via `isSafeHttpUrl` and includes `address`/`telephone`. |
| **`api/sitemap.js` & `/api/sitemap-data/`** | **DONE** | `api/views.py:61-97`; `frontend/api/sitemap.js:1-161` | Uses lightweight `/api/sitemap-data/` (filtering categories to `published_count__gte=4` aligned with `CategoryPage.tsx:71`), emits ISO `<lastmod>` timestamps, includes `/category/:slug`, falls back to paginated endpoints, and returns `503` (not `200`) if upstream API is unreachable. |
| **HTML Validity, `alt` Tags & Footer/About Fixes** | **DONE** | `ProductCard.tsx:44-114`; `StoreFront.tsx:204,218,282-296,358,372,440,456`; `ProductDetail.tsx:430,450,866`; `Footer.tsx:36`; `About.tsx:19,33` | Fixed nested `<Link>` in `ProductCard.tsx` (`<article>` + sibling `<Link>`s). All 4 `StoreFront` themes + `ProductDetail` review images use descriptive AZ `alt`s; Minimal cover uses `600x750`. `Footer.tsx:36` links to `/contact?intent=seller`; `About.tsx` uses `<Link to="/contact">` and accurate copy; unused `usePageTitle.ts` deleted. |
| **CSR / Non-JS Bot & WhatsApp Link Previews** | **PENDING (Future Phase)** | `frontend/index.html`; `frontend/vercel.json:73-75` | Vite SPA still serves static homepage HTML before JS hydration. Non-JS unfurlers (WhatsApp, Telegram, Facebook) do not receive per-product/per-store OG tags yet. |
| **Static Raster Brand Assets (`logo-square.png`, `og-default.jpg`)** | **PENDING (Founder/Design)** | `frontend/public/` (`favicon.svg`, `icons.svg`, `logo.svg`, `robots.txt` only); `index.html:47`; `site.ts:5` | `index.html:47` references `https://www.azcloth.store/logo-square.png` and `site.ts:5` has `ogImage: ""` — neither raster image exists in `frontend/public/` yet. |
| **External Search Console & Live Validation** | **PENDING (Post-Deploy)** | — | Requires production deployment + Founder access: GSC verification, `sitemap.xml` submission, Bing Webmaster import, Rich Results Test on live URLs, and `siteConfig.links` / `Organization.sameAs` social handles. |

### 8.2 Follow-Up Items Noted During Verification (Non-Blocking for Wave 3)
1. **Sitemap Thin-Category Parity — RESOLVED (`api/views.py:79-92`):** `SitemapDataView` now annotates categories with `published_count=Count('products', filter=Q(products__status=Product.STATUS_PUBLISHED, products__store__status=Store.STATUS_ACTIVE))` and filters `.filter(published_count__gte=4)` (verified by `test_admin_store_report_action_and_sitemap_data`), aligning `sitemap.xml` with `CategoryPage.tsx:71`'s `noindex` guard. *(Future note: if a store-level thin-page `noindex` guard is added later, apply the matching `published_count >= 3` filter to `stores` in `SitemapDataView` as well.)*
2. **Missing Raster Assets Referenced in Head (`index.html:47`, `site.ts:5`):** Create `frontend/public/logo-square.png` (at least `112x112`–`512x512` PNG) and `frontend/public/og-default.jpg` (`1200x630`), then wire `og-default.jpg` into `index.html` and `siteConfig.ogImage`.
3. **Future UX/SEO Enhancements (P2/P3 Backlog):** Add `breadcrumbs` + `collectionItems` to `Stores.tsx`, add a 4–8 item related-products section to `ProductDetail.tsx`, replace external Unsplash/Dicebear fallbacks with self-hosted assets, and implement Vercel Edge Middleware / serverless HTML meta-injection for non-JS crawlers and WhatsApp previews.
