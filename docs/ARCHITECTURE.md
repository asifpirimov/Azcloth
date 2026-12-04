# AzCloth — System Architecture

> **Audit Basis:** Verified against the Phase 2 `QA_PASSED` codebase (`config/`, `apps/`, `api/`, `frontend/`, `DEPLOYMENT.md`, `requirements.txt`).

## 1. High-Level System Topology

AzCloth uses a decoupled **SPA + REST API** architecture. Legacy Django template routes (`accounts/`, `seller/`, `admin/`, `reviews/`, `/`) have been unmounted from `config/urls.py:12-16` in favor of a pure API root + React SPA.

```
[Shopper / Seller / Admin Browser]
   │
   ├──► Vercel Edge & Static Hosting (https://www.azcloth.store)
   │      ├── React 19 + Vite 8 + Tailwind CSS v4 SPA (frontend/dist)
   │      ├── Vercel Serverless Function: /sitemap.xml -> frontend/api/sitemap.js
   │      └── Security/SEO headers & host redirects (frontend/vercel.json)
   │
   └──► Render Web Service / Gunicorn (https://api.azcloth.store)
          ├── Django 5 + Django REST Framework (config/wsgi.py)
          ├── WhiteNoise static file serving (whitenoise.middleware.WhiteNoiseMiddleware)
          ├── PostgreSQL via Supabase Transaction Pooler :6543 (DISABLE_SERVER_SIDE_CURSORS=True)
          ├── Media Storage: Cloudinary (when CLOUDINARY_* env vars set) OR local media/
          ├── Email: Resend HTTPS API via django-anymail[resend] (port 443)
          └── Identity: Google OAuth2 ID token verification (google-auth) + SimpleJWT
```

## 2. Backend Architecture (`config/`, `apps/`, `api/`)

### 2.1 Entrypoints, Proxy & URL Routing (`config/settings.py`, `config/urls.py`)
- **Fail-Fast Secret Guard (`config/settings.py:17-21`):** Raises `ImproperlyConfigured` if `DEBUG=False` and `SECRET_KEY` is missing or starts with `'django-insecure-'`.
- **Reverse-Proxy TLS (`config/settings.py:26-35`):** When `DEBUG=False`, sets `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `USE_X_FORWARDED_HOST = True`, `SECURE_SSL_REDIRECT = True`, `SECURE_REDIRECT_EXEMPT = [r'^api/health/?$', r'^$']`, HSTS (1 year), and secure session/CSRF cookies.
- **Structured Logging (`config/settings.py:168-204`):** Console `StreamHandler` configured for `root`, `django`, `django.request`, and `api`.
- **URL Routing (`config/urls.py:12-16`):**
  - `django-admin/` -> Django built-in admin.
  - `api/` -> `api/urls.py` (active DRF endpoints).
  - `""` -> `api_root_view` returning `{'service': 'AzCloth API', 'status': 'ok'}`.
  - Legacy Django template URLs (`apps.accounts.urls`, `apps.seller.urls`, `apps.administration.urls`, `apps.reviews.urls`, `apps.marketplace.urls`) are unmounted.

### 2.2 Domain Models & Database Schema

| App | Model | Key Fields & Relationships | Notes |
| :--- | :--- | :--- | :--- |
| `apps.accounts` | `User` (`AbstractUser`) | `role` (`GUEST`, `BUYER`, `SELLER`, `ADMIN`; default `BUYER`), `is_email_verified` | `AUTH_USER_MODEL = 'accounts.User'` (`settings.py:124`). `is_admin_role()` checks `role == 'ADMIN' or is_superuser`. |
| `apps.accounts` | `EmailVerification` | `user` (FK nullable), `email`, `otp_hash`, `attempts`, `expires_at`, `is_verified` | `is_valid()` requires `not is_verified`, `expires_at > now()`, `attempts < 3`. Also backs password-reset OTPs (`pwreset:{otp}` prefix). |
| `apps.stores` | `Store` | `owner` (FK `User`, nullable), `name`, `slug` (unique), `description`, `logo`, `cover_image`, `phone`, `whatsapp_number`, `address`, `instagram_url`, `tiktok_url`, `theme` (`modern`, `minimal`, `boutique`, `classic`), `status` (`INVITED`, `ACTIVE`, `INACTIVE`, `SUSPENDED`), `suspension_reason` | `STATUS_CLAIMED` removed from `STATUS_CHOICES` (`apps/stores/models.py:13-18`). Migration `0004_storereport_resolved_by_storereport_reviewed_at_and_more.py` captures `Store.status` + `StoreReport` moderation fields. |
| `apps.stores` | `StoreInvitation` | `store` (OneToOne `Store`), `token` (unique), `is_revoked`, `created_at` | Generated via `secrets.token_urlsafe(32)`; claimed atomically via `select_for_update()` in `StoreRegisterView`. |
| `apps.stores` | `StoreReport` / `StoreReportImage` | `store` (FK), `user` (FK), `reason`, `description`, `status` (`OPEN`, `UNDER_REVIEW`, `RESOLVED`), `reviewed_at`, `resolved_by`; images `reports/images/` | Moderation workflow added in migration `0004`. |
| `apps.products` | `Category` | `name`, `slug` (unique) | |
| `apps.products` | `Product` | `store` (FK), `category` (FK nullable), `name`, `slug`, `description`, `brand`, `main_image`, `status` (`DRAFT`, `PUBLISHED`, `HIDDEN`), `views_count`, `whatsapp_clicks` | `unique_together = ('store', 'slug')`; auto-slug checks global uniqueness (`models.py:49-56`). `save()` skips `old_obj` DB query when `update_fields` excludes `main_image`, and converts/resizes via Pillow (`max_width=1200`, JPEG q=85). |
| `apps.products` | `ProductVariant` | `product` (FK `variants`), `sku`, `size`, `color`, `price` (Decimal 10,2), `stock` (PositiveInt) | Pricing & stock live on variants. |
| `apps.products` | `ProductImage` | `product` (FK `images`), `image`, `order` | Resizes on creation (`pk is None`). |
| `apps.products` | `ProductReview` / `ProductReviewImage` | `product` (FK), `user` (FK), `rating` (1–5), `comment`, `status` (`VISIBLE`, `HIDDEN`); images `reviews/images/` | `unique_together = ('product', 'user')`. |
| `apps.products` | `ProductReport` / `ProductReportImage` | `reporter` (FK), `product` (FK), `reason`, `description`, `status` (`OPEN`, `UNDER_REVIEW`, `RESOLVED`), `reviewed_at`, `resolved_by` | |
| `apps.common` | `AuditLog` | `actor` (FK nullable), `action`, `target_type`, `target_id`, `timestamp`, `metadata` (JSONField) | Written by `api/admin_views.py:log_audit`. |
| `apps.reviews`, `apps.reports` | `Rating`, `Comment`, `Report` | Legacy models | Unused by active DRF API (kept only for migration history compatibility). |

### 2.3 API Endpoints (`api/urls.py`)

- **Infra & SEO (`api/views.py`):**
  - `GET /api/health/` (`HealthCheckView`, `AllowAny`, `authentication_classes=[]`) — executes `SELECT 1` against DB.
  - `GET /api/sitemap-data/` (`SitemapDataView`, `AllowAny`, `authentication_classes=[]`) — returns active store slugs/updated_at, published product slugs/updated_at, and categories with `published_count >= 4`.
- **Public Catalog & Engagement (`api/views.py`):**
  - `GET /api/products/`, `GET /api/products/{slug}/` (`ProductViewSet`, `AllowAny`) — filters `status=PUBLISHED` & `store__status=ACTIVE`, supports `?category=`, `?store=`, and `?search=`.
  - `POST /api/products/{slug}/track_view/` & `POST /api/products/{slug}/track_whatsapp/` (`AllowAny`) — atomic `F()` increments deduplicated per `(product.pk, client_ip)` with 10s cache lock (`_increment_metric`).
  - `GET /api/categories/`, `GET /api/categories/{id}/` (`CategoryViewSet`, `AllowAny`).
  - `GET /api/stores/`, `GET /api/stores/{slug}/` (`StoreViewSet`, `AllowAny`) — filters `status=ACTIVE`, annotates `annotated_product_count` and `annotated_avg_rating` (filtering `ProductReview.STATUS_VISIBLE`).
  - `GET/POST /api/products/{slug}/reviews/` (`IsAuthenticatedOrReadOnly`), `GET/PATCH/DELETE /api/reviews/{pk}/` (`IsAuthenticated`, `user=request.user`).
  - `POST /api/products/{slug}/report/`, `POST /api/stores/{pk}/report/` (`IsAuthenticated`, `get_object_or_404`, max 5 images <= 5MB validated via `api/validators.py`).
- **Authentication (`api/auth_views.py`):**
  - `POST /api/auth/register/`, `POST /api/auth/verify-email/`, `POST /api/auth/resend-otp/`
  - `POST /api/auth/login/` (`CustomTokenObtainPairView`), `POST /api/auth/logout/`, `POST /api/auth/refresh/` (`TokenRefreshView`), `POST /api/auth/google/`
  - `POST /api/auth/password-reset/request/`, `POST /api/auth/password-reset/confirm/`
  - `GET /api/auth/store-token-verify/`, `POST /api/auth/store-register/`
  - `GET/PATCH /api/auth/profile/` (`IsAuthenticated`)
- **Seller Portal (`api/seller_views.py`, `IsSeller`):**
  - `GET/POST /api/seller/products/`, `GET/PATCH/DELETE /api/seller/products/{id}/`, `POST /api/seller/products/bulk_import/`
  - `GET/PATCH /api/seller/store/`
  - `GET /api/seller/statistics/`
- **Admin Portal (`api/admin_views.py`, `IsAdmin`):**
  - `GET/POST /api/admin/invites/`
  - `GET /api/admin/dashboard/`
  - `GET /api/admin/reports/`, `POST /api/admin/reports/{pk}/action/` (`review` / `resolve`)
  - `POST /api/admin/stores/{pk}/status/` (`suspend` / `activate`)
  - `POST /api/admin/reviews/{pk}/action/` (`hide` / `delete`)
  - `GET /api/admin/product-reports/`, `POST /api/admin/product-reports/{pk}/action/` (`review` / `resolve`)

### 2.4 Authentication, Validation & Security Mechanics
- **Cookie & Bearer JWT (`config/settings.py:260-269`, `apps/accounts/authentication.py:16-34`, `api/auth_views.py:173-243`):**
  - `ACCESS_TOKEN_LIFETIME`: 12 hours; `REFRESH_TOKEN_LIFETIME`: 14 days; `ROTATE_REFRESH_TOKENS = True`; `SameSite='Lax'` if `DEBUG` else `'None'`; cookies set with `path='/'`.
  - `CookieJWTAuthentication` accepts `Authorization: Bearer ...` headers statelessly, and enforces Django `CSRFCheck` (`_enforce_csrf`) on unsafe HTTP methods (`POST`/`PATCH`/`PUT`/`DELETE`) when authenticating via the `access_token` cookie.
  - `LogoutView.post` deletes both cookies with matching `path='/'` and `samesite`.
- **OTP, Password Reset & Rate Limiting (`api/auth_views.py:25-167,631-743`):**
  - Uses `secrets.randbelow(1_000_000)`, hashed with `make_password`, 10m expiry, 3 attempts per OTP, plus 60s per-email cooldown, 20/10m per-IP send limit, and 10/10m per-(email+IP) verification attempt limit in `LocMemCache`.
  - `PasswordResetRequestView` / `PasswordResetConfirmView` use `"pwreset:{otp}"` hashes and non-enumerating success responses.
  - `GoogleLoginView` requires `idinfo.get('email_verified') is True`, checks `user.is_active`, and marks `is_email_verified = True` on matching accounts.
- **Upload & Input Validation (`api/validators.py`):**
  - `validate_image_upload` checks <= 5MB, extension in `{jpg, jpeg, png, webp}`, and Pillow `Image.verify()`.
  - `validate_safe_url` enforces `http://` or `https://` scheme via Django `URLValidator`.
  - `sanitize_spreadsheet_text` neutralizes leading `=`, `+`, `-`, `@`, `\t`, `\r` formula prefixes during Excel import.

## 3. Frontend Architecture (`frontend/`)

- **Stack (`frontend/package.json`):** React `19.2.8`, TypeScript `~6.0.2`, Vite `8.3.0`, React Router `7.18.4`, Tailwind CSS `4.3.3` (`@tailwindcss/vite`), `lucide-react`, `@react-oauth/google`, `oxlint`.
- **State & Utilities:**
  - `AuthContext.tsx`: Safely parses `azcloth_user` from `localStorage` (`try/catch`), sends `credentials: 'include'` on `logout()`.
  - `CartContext.tsx`: Persists `azcloth_cart` in `localStorage` (accessible to guests and buyers).
  - `frontend/src/utils/url.ts`: `isSafeHttpUrl`, `getImageUrl`, `cleanWhatsAppPhone`, `truncateMeta`.
  - `frontend/src/components/SellerLayout.tsx`: Responsive mobile topbar + drawer and desktop `w-64` sidebar shared across all 5 seller pages.
- **Routing (`frontend/src/App.tsx:44-87`):**
  - Public: `/`, `/category/:slug`, `/stores`, `/store/:slug`, `/product/:slug`, `/cart`, `/about`, `/contact`, `/terms`, `/privacy`, `/seller-terms`.
  - Auth: `/login`, `/register`, `/forgot-password`, `/store-register`, `/profile` (Google OAuth provider conditionally mounted when `VITE_GOOGLE_CLIENT_ID` is set).
  - Seller: `/seller/dashboard`, `/seller/statistics`, `/seller/settings`, `/seller/products/new`, `/seller/products/:id/edit`.
  - Admin: `/admin`, `/admin/invites`, `/admin/reports`.
- **SEO & Hosting (`frontend/vercel.json`, `frontend/api/sitemap.js`, `frontend/src/components/SEO.tsx`, `frontend/src/config/categoryMeta.ts`):**
  - `frontend/api/sitemap.js` queries `/api/sitemap-data/` first (falling back to paginated `/api/categories/`, `/api/stores/`, `/api/products/`, returning `503` if upstream is down).
  - `SEO.tsx` renders canonical URLs, `az_AZ` OG locale, `noindex` for thin/private views (e.g. `CategoryPage` with `< 4` products), and `@graph` JSON-LD (`BreadcrumbList`, `Product`, `Store`/`ClothingStore`, `CollectionPage`).

## 4. Media & Static Storage Architecture

- **Settings (`config/settings.py:131-165`):**
  - Always configures `STORAGES["staticfiles"] = "whitenoise.storage.CompressedStaticFilesStorage"`.
  - Configures `STORAGES["default"] = "cloudinary_storage.storage.MediaCloudinaryStorage"` when all three `CLOUDINARY_*` env vars are set; otherwise falls back to `FileSystemStorage` (`media/`).
- **Documentation Sync:** `.env.example` and `DEPLOYMENT.md` are now aligned on `CLOUDINARY_*` variables, `VITE_GOOGLE_CLIENT_ID`, Supabase pooler SSL (`?sslmode=require`), and migration/start command separation.
