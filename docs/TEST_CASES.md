# AzCloth Test Cases & Security Verification Matrix

**Owner:** Agent 3 — QA, Security & Reliability (`qa-security`)  
**Repository:** `c:\Users\Shocker\Projects\AzCloth_2`  
**Version:** Phase 1 Baseline (2026-12-03)

> **Execution Rule:** All backend test cases must run against an isolated local SQLite DB (`$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"`). Never run against live Supabase.

---

## 1. Existing Automated Coverage Inventory

Currently implemented in `api/tests/test_email_delivery.py` (19 tests — **PASSING** when invoked explicitly via `api.tests.test_email_delivery`, **SHADOWED** during `manage.py test` by `api/tests.py`):
- `OtpGenerationTests` (2 tests): 6-digit format (`secrets`), non-constant output.
- `MaskEmailTests` (4 tests): local-part masking, short local-part, missing `@`, OTP exclusion.
- `ClientIpTests` (3 tests): `X-Forwarded-For` parsing, `REMOTE_ADDR` fallback, whitespace stripping. *(Note: tests current leftmost behavior; update when `VULN-11` trusted-hop fix lands.)*
- `RateLimitTests` (5 tests): initial allow, cooldown block, email case/whitespace normalization, 20/10-min IP cap, IP isolation.
- `RegisterViewTests` (2 tests): 503 rollback (user deleted, 0 OTP rows), 201 success.
- `ResendOTPViewTests` (2 tests): 429 + `Retry-After` header, 503 preserves DB state.
- `StoreRegisterRollbackTests` (1 test): 503 restores `STATUS_INVITED`, clears `owner`, keeps `is_revoked=False`, deletes user.

---

## 2. Authentication, OTP, Google OAuth & Profile Test Cases

| ID | Category | Scenario / Preconditions | Steps | Expected Result | Maps To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-AUTH-01** | Password Policy | Weak password on buyer registration | `POST /api/auth/register/` with `password="123"` or `"password"` | `400 Bad Request` enforcing `AUTH_PASSWORD_VALIDATORS`; no user created | `VULN-10` |
| **TC-AUTH-02** | Password Policy | Weak password on seller store registration & profile password change | `POST /api/auth/store-register/` and `PATCH /api/auth/profile/` with weak `new_password` | `400 Bad Request`; password unchanged | `VULN-10` |
| **TC-AUTH-03** | OTP Verify | Case-insensitive email matching & normalization | Register `User@Example.COM`, verify via `POST /api/auth/verify-email/` with `user@example.com` | Verification succeeds cleanly; email stored normalized lowercase | `VULN-11` |
| **TC-AUTH-04** | OTP Brute-Force | Repeated wrong OTP guesses across resends | Submit 3 wrong OTPs on `POST /api/auth/verify-email/`, resend, repeat | Rate-limited (`429`) on `verify-email`; invalidated after max attempts | `VULN-11` |
| **TC-AUTH-05** | Rate Limit | Spoofed `X-Forwarded-For` header on OTP resend/register | Send 25 requests varying leftmost `X-Forwarded-For` from same proxy IP | Trusted proxy IP still throttled at 429 | `VULN-11` |
| **TC-AUTH-06** | Enumeration | `POST /api/auth/resend-otp/` with unknown vs verified vs unverified email | Submit all 3 email states | Consistent non-enumerating status/message (or generic 200/400 without revealing account existence) | `VULN-11` |
| **TC-AUTH-07** | Google OAuth | ID token with `email_verified: false` for existing `ADMIN` or `SELLER` email | Mock `verify_oauth2_token` returning `{'email': admin.email, 'email_verified': False}` and `POST /api/auth/google/` | `400`/`403` rejected; no JWT issued | `VULN-03` |
| **TC-AUTH-08** | Google OAuth | Deactivated user (`is_active=False`) logging in via Google | Mock valid verified Google token for disabled user | Login rejected (`401`/`403`); no tokens issued | `VULN-03` |
| **TC-AUTH-09** | Profile Email | User updates email to another user's existing email or unverified email | `PATCH /api/auth/profile/` with duplicate email or new email | Duplicate returns `400` (not `500 IntegrityError`); new email requires verification before becoming active/verified | `VULN-10` |
| **TC-AUTH-10** | Store Invite Race | Two concurrent `POST /api/auth/store-register/` calls with same valid invite token | Execute parallel/sequential requests inside `TransactionTestCase` | Exactly one succeeds (`201`); second fails (`400`) without overwriting `store.owner` | `VULN-09` |
| **TC-AUTH-11** | Store Activation | Seller completes `store-register` but has not verified OTP yet | `POST /api/auth/store-register/` (do not call `verify-email`) | Store is NOT publicly active/searchable before seller verifies email, and invite can recover or stay consistent | `VULN-09` |

---

## 3. Cookie JWT, CSRF, CORS & Session Lifecycle Test Cases

| ID | Category | Scenario / Preconditions | Steps | Expected Result | Maps To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-SEC-01** | CSRF | Cookie-authenticated `POST`/`PATCH`/`DELETE` without CSRF token when `SameSite=None` | Send `PATCH /api/seller/store/` with valid `access_token` cookie (no `Authorization` header, no `X-CSRFToken`) | `403 Forbidden` CSRF verification failed | `VULN-01` |
| **TC-SEC-02** | CSRF | Same request with valid CSRF cookie + `X-CSRFToken` header (or header-only auth if cookies retired) | Send `PATCH /api/seller/store/` with cookie + matching `X-CSRFToken` | `200 OK` | `VULN-01` |
| **TC-SEC-03** | Logout | User logs out via `POST /api/auth/logout/` | Call logout with cookies/credentials, then call `GET /api/auth/profile/` and `POST /api/auth/refresh/` with old tokens | Cookies cleared with matching `SameSite`/`Secure`; blacklisted refresh/access tokens rejected (`401`) | `VULN-05` |
| **TC-SEC-04** | Token Refresh | Refresh endpoint using `HttpOnly` `refresh_token` cookie | `POST /api/auth/refresh/` with cookie only (empty body) | `200 OK`, new `access_token` cookie issued (and refresh rotated if enabled) | `VULN-05` |
| **TC-SEC-05** | CORS | Request from untrusted origin `https://evil.example` | Send `OPTIONS` / `GET` with `Origin: https://evil.example` | No `Access-Control-Allow-Origin: https://evil.example` header returned | `settings.py` |
| **TC-SEC-06** | Secret Config | Production startup check (`DEBUG=False`) without `SECRET_KEY` env var | Import/check Django settings with `DEBUG=False` and empty `SECRET_KEY` | Fails fast (`ImproperlyConfigured`) instead of using `'django-insecure-development-key-only'` | `VULN-12` |

---

## 4. Authorization, Role Isolation & IDOR Test Cases

| ID | Category | Scenario / Preconditions | Steps | Expected Result | Maps To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-AUTHZ-01** | Role Matrix | Anonymous & `BUYER` access to `/api/seller/*` and `/api/admin/*` | Call all seller & admin endpoints as anon (`401`) and as `BUYER` (`403`) | Strict `401`/`403` on every endpoint | `seller_views.py`, `admin_views.py` |
| **TC-AUTHZ-02** | Role Matrix | `SELLER` access to `/api/admin/*` | Call `invites/`, `reports/`, `dashboard/`, `stores/<pk>/status/`, `reviews/<pk>/action/`, `product-reports/` as `SELLER` | `403 Forbidden` on every endpoint | `admin_views.py` |
| **TC-AUTHZ-03** | Seller IDOR | Seller A attempts to retrieve, update, or delete Seller B's product | `GET/PATCH/DELETE /api/seller/products/<seller_b_product_id>/` as Seller A | `404 Not Found`; Seller B's product untouched | `seller_views.py` |
| **TC-AUTHZ-04** | Seller IDOR | Seller A attempts to delete Seller B's `ProductImage` or modify Seller B's `ProductVariant` ID via `partial_update` | `PATCH /api/seller/products/<seller_a_prod>/` with `delete_images=[seller_b_img_id]` or `variants=[{id: seller_b_var_id, ...}]` | Seller B's `ProductImage` and `ProductVariant` remain completely unchanged | `seller_views.py:78-108` |
| **TC-AUTHZ-05** | Suspension Bypass | Admin suspends Store A (`SUSPENDED`); Seller A attempts self-reactivation | `PATCH /api/seller/store/` as Seller A with `{"status": "ACTIVE"}` | `403`/`400` rejected; `store.status` remains `SUSPENDED` and products remain hidden from `/api/products/` | `VULN-02` |
| **TC-AUTHZ-06** | Suspended Seller Write | Suspended seller creates or publishes a product | `POST /api/seller/products/` or `PATCH` `status=PUBLISHED` as owner of `SUSPENDED` store | Rejected (`403`), or products never appear in public endpoints | `seller_views.py` |
| **TC-AUTHZ-07** | Review IDOR | Buyer A attempts to edit or delete Buyer B's review | `PATCH/DELETE /api/reviews/<buyer_b_review_id>/` as Buyer A | `404 Not Found`; review unchanged | `api/views.py:100-106` |
| **TC-AUTHZ-08** | Review Status Lock | Buyer attempts to unhide their admin-hidden review or change review `product` | `PATCH /api/reviews/<id>/` with `{"status": "VISIBLE", "product": other_id}` | `status` remains `HIDDEN` and `product` remains unchanged | `serializers.py:56-59` |
| **TC-AUTHZ-09** | Legacy Routes | Access to legacy `/accounts/*`, `/seller/*`, `/admin/*`, `/reviews/*` | Request legacy routes as buyer / anonymous | Legacy routes unmounted (`404`) OR strictly role-checked with CSPRNG OTP & no `CLAIMED` transition | `VULN-08` |

---

## 5. File Upload & Excel Bulk Import Security Test Cases

| ID | Category | Scenario / Preconditions | Steps | Expected Result | Maps To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-UPL-01** | Arbitrary File Upload | Buyer uploads `.html` or `.svg` or `.txt` file to `POST /api/products/<slug>/reviews/`, `POST /api/products/<slug>/report/`, `POST /api/stores/<id>/report/` | Attach non-image file in `images` | `400 Bad Request`; no file saved to storage/DB | `VULN-06` |
| **TC-UPL-02** | Oversized Upload | Buyer/Seller uploads `> 5MB` image or `> 10` images in one request (`reviews`, `report`, `seller/store/`, `seller/products/`) | `POST`/`PATCH` with oversized file | `400 Bad Request` with clear size/count limit message | `VULN-06` |
| **TC-UPL-03** | Corrupt Image | Seller uploads corrupt/non-image bytes named `fake.jpg` to `PATCH /api/seller/products/<id>/` or `PATCH /api/seller/store/` | Send multipart `main_image`, `new_images`, `logo`, or `cover_image` with invalid image bytes | `400 Bad Request` (NOT `500 UnidentifiedImageError`) | `VULN-06`, `models.py:83` |
| **TC-XLS-01** | Excel Size/Rows | Seller uploads `.xlsx` exceeding max file size or max row count | `POST /api/seller/products/bulk_import/` with oversized workbook | `400`/`413` rejected before full DataFrame expansion | `VULN-07` |
| **TC-XLS-02** | Excel Bad Values | Seller uploads `.xlsx` with negative `Price` (`-10`), negative `Stock` (`-5`), `NaN`, or numeric `Size` (`42`) | `POST /api/seller/products/bulk_import/` | `400 Bad Request` with row-level error; atomic rollback (0 products/variants created) | `VULN-07` |
| **TC-XLS-03** | Formula Injection | Seller uploads `.xlsx` with `Name="=cmd|' /C calc'!A0"` or `Description="+SUM(1,1)"` | `POST /api/seller/products/bulk_import/` | Formula prefix sanitized/rejected | `VULN-07` |
| **TC-XLS-04** | Error Leakage | Malformed/corrupt `.xlsx` uploaded to `bulk_import` | Upload truncated zip/xlsx bytes | `400 Bad Request` with generic localized message; NO raw Python/pandas exception string (`str(e)`) leaked | `VULN-13` |

---

## 6. Public Catalog, XSS, Input Validation & Reliability Test Cases

| ID | Category | Scenario / Preconditions | Steps | Expected Result | Maps To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-CAT-01** | Visibility | Suspended/Invited/Inactive store & Draft/Hidden products | Query `GET /api/products/`, `GET /api/products/<slug>/`, `GET /api/stores/`, `GET /api/stores/<slug>/` | Only `ACTIVE` stores and `PUBLISHED` products returned | `api/views.py` |
| **TC-CAT-02** | Hidden Reviews | Product has one 5-star `VISIBLE` review and one 1-star `HIDDEN` review | Query `GET /api/products/<slug>/`, `GET /api/stores/<slug>/`, `GET /api/products/<slug>/reviews/` | `reviews` list excludes hidden; `avg_rating` = `5.0` and `review_count` = `1` (not `3.0` / `2`) | `serializers.py:24,92` |
| **TC-CAT-03** | Duplicate Review | Buyer posts a second review on the same product | `POST /api/products/<slug>/reviews/` twice | Second request returns `400` validation error (NOT `500 IntegrityError`) | `api/views.py:93` |
| **TC-CAT-04** | Draft Review | Buyer posts review on `DRAFT` or `HIDDEN` product | `POST /api/products/<draft_slug>/reviews/` | `404 Not Found` | `api/views.py:89` |
| **TC-CAT-05** | Missing Store Report | Buyer reports nonexistent store ID `999999` | `POST /api/stores/999999/report/` | `404 Not Found` (NOT `500 DoesNotExist`) | `api/views.py:115` |
| **TC-CAT-06** | Malformed PATCH | Seller sends invalid JSON in `variants` or `delete_images`, or invalid `status` | `PATCH /api/seller/products/<id>/` with `variants="{bad"` or `status="BOGUS"` | `400 Bad Request` (NOT `500 JSONDecodeError` or invalid status saved) | `seller_views.py:52,69,105` |
| **TC-CAT-07** | Negative Price/Stock | Seller creates product with `price=-5` or `stock=-1` | `POST /api/seller/products/` | `400 Bad Request` (NOT `500 IntegrityError` or saved negative price) | `serializers.py:103-104` |
| **TC-CAT-08** | Stored XSS | Seller sets `instagram_url="javascript:alert(1)"` via `store-register` or `PATCH /api/seller/store/` | Submit payload to backend and render `StoreFront.tsx` | Backend rejects non-`http(s)` URL (`400`); frontend never renders non-`http(s)` `href` | `VULN-04` |
| **TC-CAT-09** | Analytics | Concurrent `track_view` / `track_whatsapp` calls + burst spam | Send 10 concurrent POSTs and 100 rapid burst POSTs | Atomic `F()` increment preserves all counted hits without lost updates; burst throttled (`429`) | `VULN-14` |
| **TC-CAT-10** | Storefront Isolation | Two active stores `"Baku"` and `"Baku Style"` with distinct products | Open `StoreFront` for `"Baku"` (`GET /store/baku`) | Displays ONLY `"Baku"`'s products, never `"Baku Style"`'s products | `StoreFront.tsx:33` |
| **TC-CAT-11** | Admin Slug Edge Case | Admin invites store named `"!!!"` or duplicate `"Zara Baku"` | `POST /api/admin/invites/` | Empty slug handled gracefully (fallback/400); duplicate store name generates unique slug | `admin_views.py:35-40` |
| **TC-UI-01** | WhatsApp Discovery | Buyer adds product to Cart and clicks WhatsApp order CTA | Verify `Cart.tsx` links & network calls | Generates `https://wa.me/<digits>?text=...`, fires `track_whatsapp`, zero internal payment/checkout steps | Business boundary |
| **TC-UI-02** | Responsive & SEO | Check `Home`, `Stores`, `StoreFront`, `ProductDetail`, `Seller Dashboard` at `1280x800` and `390x844` | Inspect layout overflow and `SEO` `<meta name="robots">` | No horizontal overflow; `/admin`, `/seller/*`, `/profile`, `/cart`, `/login`, `/register` emit `noindex, nofollow` | `vercel.json`, `SEO.tsx` |


---

## 7. Wave 2 Automated Coverage Summary (`api/tests/test_security_and_api.py`)

Added **25 automated tests** in `api/tests/test_security_and_api.py` (bringing total automated backend suite to **44 tests**, 44/44 passing against isolated SQLite):

- `HealthAndLegacyRouteTests` (3 tests): `/api/health/`, `/` JSON root, legacy HTML routes (`/accounts/*`, `/seller/*`, `/cart/`, `/reviews/*`) returning `404`.
- `CookieJWTCSRFTests` (3 tests): `CookieJWTAuthentication` rejects unsafe cookie requests without CSRF token (`403`), accepts valid `X-CSRFToken` (`200`), keeps `Authorization: Bearer` stateless (`200`).
- `AuthSecurityAndPasswordResetTests` (6 tests): weak password rejection on register (`400`), duplicate email on `ProfileView.patch` (`400`), weak password on `ProfileView.patch` (`400`), Google OAuth rejecting `email_verified=False` (`400`) & `is_active=False` (`403`), verified Google OAuth login (`200`), end-to-end password reset request/confirm + OTP domain separation (`pwreset:` cannot replay on `verify-email`), and `StoreRegisterView` `javascript:` URL rejection + invite reuse prevention.
- `SellerIsolationAndStoreSecurityTests` (5 tests): `SUSPENDED` seller self-reactivation blocked (`403`), `ACTIVE`/`INACTIVE` toggle (`200`), `javascript:`/`data:`/`ftp:` URL rejection (`400`), cross-seller IDOR isolation (`404`), and `BUYER` access denial on `/api/seller/*` & `/api/admin/*` (`403`).
- `UploadAndExcelSecurityTests` (2 tests): non-image & `>5MB` file rejection (`400`) across all 6 upload surfaces (`seller/products/`, `seller/products/<id>/`, `seller/store/`, `reviews/`, `stores/<pk>/report/`, `products/<slug>/report/`); `bulk_import` atomic negative-price rollback, generic `400` without raw `BadZipFile` exception leakage, numeric EU size `38` support + out-of-range size `99` rejection, and `=CMD`/`=SUM` formula-prefix neutralization (`'=`).
- `PublicCatalogRatingsAndModerationTests` (6 tests): `?store=<slug>` exact isolation, `HIDDEN` review exclusion from `avg_rating`/`review_count` & `suspension_reason` masking, duplicate review (`400`) & missing store report (`404`), `AdminStoreReportActionView` (`review`/`resolve` + `AuditLog`), `/api/sitemap-data/` filtering, and `track_view`/`track_whatsapp` increments.


---

## 8. Wave 3A Frontend Verification Checklist (Batch 2)

| Check ID | Area | Verification Method | Status | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **FE-CHK-01** | TypeScript & Lint | `npm --prefix frontend run typecheck` + `lint` + `build` | **PASSED** | `tsc -b --noEmit` (0), `oxlint` (0 errors, 0 warnings, 44 files), `vite build` (`1.44s`) |
| **FE-CHK-02** | URL / XSS Sanitization | Inspection of `utils/url.ts`, `StoreFront.tsx:145-146` | **PASSED** | `isSafeHttpUrl` blocks `javascript:` / `data:` / non-`http(s)` |
| **FE-CHK-03** | ProductDetail & WhatsApp | Inspection of `ProductDetail.tsx:59,135-182,366,599-610` | **PASSED** | Single-slug fetch, `404` vs `5xx`, guest WhatsApp CTA + `track_whatsapp`, `review_count > 0` star guard |
| **FE-CHK-04** | StoreFront Isolation & UI | Inspection of `StoreFront.tsx:52-54,552-559` | **PASSED** | `?store=${slug}` filter, report CTA at `bottom-6 left-6` |
| **FE-CHK-05** | Cart & Role Navbar | Inspection of `Cart.tsx`, `Navbar.tsx:13,72` | **PASSED** | Guest cart enabled, `variant.color` in WA text, mobile Cart hidden for `SELLER`/`ADMIN` |
| **FE-CHK-06** | Seller & Admin Responsive | Inspection of `SellerLayout.tsx`, `seller/*`, `admin/*` | **PASSED** | Mobile drawer, `NewProduct` fields, `EditProduct` custom size & `getImageUrl`, `Settings` `SUSPENDED` banner |
| **FE-CHK-07** | Auth, Reset & Preserved Edits | Inspection of `AuthContext.tsx`, `ForgotPassword.tsx`, `site.ts`, `Contact.tsx` | **PASSED** | `JSON.parse` guard, `credentials: 'include'`, `info@azcloth.store` preserved |
| **FE-CHK-08** | Conditional Google OAuth | Inspection of `App.tsx:35-42`, `Login.tsx:8,119`, `Register.tsx:165-173` | **FAILED** | `Register.tsx:165-173` renders `<GoogleLogin>` unconditionally without `Boolean(import.meta.env.VITE_GOOGLE_CLIENT_ID)` guard (crashes `/register` if env var unset) |

### 8.1 Post-Remediation Final Verification
- **FE-CHK-08 (`Register.tsx:9,165-186`):** **PASSED** — `hasGoogleClient` guard added matching `Login.tsx`.
- **BE-CHK-09 (`SellerProductViewSet.partial_update` `category_id`):** **PASSED** — non-integer `category_id="invalid"` verified returning `400` in `api/tests/test_security_and_api.py`.
- **BE-CHK-10 (`SitemapDataView` thin category filter):** **PASSED** — categories with `< 4` published active-store products excluded and `>= 4` included, verified in `api/tests/test_security_and_api.py`.
- **Full Suite Final Run (Wave 3A):** **44/44 PASSED (`66.136s`, Exit 0)**; Frontend `typecheck` / `lint` / `build` all **Exit 0**.

---

## 9. Release Readiness Wave 3 Regression & E2E Coverage

Expanded `api/tests/test_security_and_api.py` with `Wave3AdversarialAndLifecycleTests` (**+6 tests**, bringing the automated backend suite from 44 to **50 tests**: 19 in `api/tests/test_email_delivery.py` + 31 in `api/tests/test_security_and_api.py`).

### 9.1 Wave 3 New Automated Test Cases

| Test Method (`Wave3AdversarialAndLifecycleTests`) | Focus & Assertions | Status |
| :--- | :--- | :--- |
| `test_stale_invalid_cookie_does_not_break_allowany_views` | Stale/invalid `access_token` cookie on `AllowAny` catalog `/api/products/` returns `200`, while `IsAuthenticated` `/api/auth/profile/` returns `401` and invalid `Authorization: Bearer` header still returns `401` across both. | **PASSED** |
| `test_validate_image_upload_rejects_spoofed_gif_and_pixel_bomb` | Spoofed `.jpg` upload containing GIF bytes and an oversized-dimension PNG exceeding `25_000_000` pixels are both rejected with `400` on `/api/seller/store/`. | **PASSED** |
| `test_inactive_user_rejected_on_verify_email_and_password_reset_confirm` | Deactivated (`is_active=False`) accounts receive `403` on both `/api/auth/verify-email/` and `/api/auth/password-reset/confirm/`, and stored OTP/reset records remain unconsumed/unchanged. | **PASSED** |
| `test_suspended_seller_blocked_from_all_product_mutations_and_null_overlength_400` | On active store: `partial_update` rejects null `name`, empty/non-string/overlength `name`, and overlength variant `size`/`color` with `400` (while cleanly accepting null `description` / variant `size`/`color` as `''`). Once suspended: `create`, `partial_update`, `destroy`, and `bulk_import` all return `403`. | **PASSED** |
| `test_review_and_report_visibility_and_self_review_rules` | Store owner attempting to review own product receives `400`; buyers cannot report `DRAFT` products or non-`ACTIVE` stores (`404`). | **PASSED** |
| `test_full_buyer_seller_admin_e2e_api_lifecycles` | End-to-end multi-actor lifecycle: Admin generates invite -> Seller registers (`Store` stays `INVITED`, hidden publicly `404`) -> OTP verifies (`Store` transitions `INVITED -> ACTIVE`) -> Seller creates/edits/publishes product -> Buyer views, tracks WhatsApp click, submits review + report -> Seller checks stats -> Admin suspends store (public catalog/store hidden `404`, seller mutations blocked `403`, `AuditLog` recorded) -> Admin reactivates store & resolves report. | **PASSED** |

*Plus updated assertion in `AuthSecurityAndPasswordResetTests.test_store_register_rejects_javascript_url_and_prevents_reuse` verifying `Store.STATUS_INVITED` before OTP verification and `Store.STATUS_ACTIVE` after `VerifyEmailView`.*

### 9.2 Wave 3 Execution Summary
- **Backend Test Suite:** **50/50 PASSED (`89.383s`, Exit 0)** via `$env:DATABASE_URL="sqlite:///test_qa_local.sqlite3"; venv\Scripts\python.exe manage.py test --verbosity=2` (test SQLite cleaned up after checks).
- **Django Checks:** `manage.py check` (`0 issues`), `manage.py makemigrations --check --dry-run` (`No changes detected`), `manage.py check --deploy` (`0 issues` with `DEBUG=False`, dummy `SECRET_KEY`, `ALLOWED_HOSTS="api.azcloth.store"`) — all **Exit 0**.
- **Frontend Checks:** `npm --prefix frontend run typecheck` (`0`), `npm --prefix frontend run lint` (`0 warnings, 0 errors`, 44 files), `npm --prefix frontend run build` (`1.48s`, 1925 modules) — all **Exit 0**.
