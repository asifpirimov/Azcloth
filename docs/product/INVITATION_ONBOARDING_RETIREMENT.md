# Invitation-link onboarding: future retirement, impact map

**Decision:** [DEC-P01](../DECISION_LOG.md) (Founder, 2026-12-04).
**Status:** `RECORDED — NOT APPROVED FOR IMPLEMENTATION`. This is an analysis only. Nothing has been removed or changed.

## Rules until a replacement workflow is approved
- Keep invitation registration endpoints, UI, database fields and related code.
- Keep the current onboarding behaviour unchanged.
- Admin-controlled store creation and activation stays the governing principle (DEC-B02). Self-service seller registration and a `CLAIMED` status stay out of bounds.
- The replacement workflow is **undecided**. This document does not propose one; it only lists what any replacement must account for.

## Current flow
1. **Admin creates the invite.** In the SPA, `/admin` (Dashboard) or `/admin/invites` calls `POST /api/admin/invites/`. This creates a `Store` with status `INVITED` and a one-to-one `StoreInvitation` holding a random token. The admin copies the link `/store-register?token=…` and sends it to the shop owner.
2. **Seller opens the link.** `/store-register` calls `GET /api/auth/store-token-verify/?token=…` to show the store name.
3. **Seller registers.** `POST /api/auth/store-register/` creates the seller user and fills in the store details. It revokes the invitation (single use) and emails an OTP. The store stays `INVITED`.
4. **Seller verifies.** `POST /api/auth/verify-email/` with the correct OTP switches the seller's `INVITED` store to `ACTIVE` and logs the seller in.

## Components a removal would touch
File paths and lines refer to release branch `fix/week1-backend` at `0f3287e`.

### Database and models
| Item | Where | Note |
| :--- | :--- | :--- |
| `StoreInvitation` model (`store` one-to-one, `token`, `is_revoked`, `created_at`) | `apps/stores/models.py:53-64`; created in migration `stores/0001_initial` | Dropping it needs a migration plus a production backup, both Founder-gated. Before deciding, export or archive the existing invitation rows. |
| `Store.STATUS_INVITED` and **`Store.status` default = `INVITED`** | `apps/stores/models.py:7,14,44` | The default matters: every store created by any path starts as `INVITED`. A replacement must decide the initial status explicitly. Migration `stores/0004` also references `INVITED` (line 34). |
| Production data (read-only count, 2026-12-04) | Supabase | 4 of 8 stores are `INVITED`. They need a migration path (activate, deactivate or keep) before the status can go. |

### Backend API
| Endpoint / code | Where | Role |
| :--- | :--- | :--- |
| `StoreInvitationView`: `GET`/`POST /api/admin/invites/` | `api/admin_views.py:14-55`, `api/urls.py:37,71` | Admin lists and creates invitations. **Today this is the only API path that creates a store.** |
| `StoreTokenVerifyView`: `GET /api/auth/store-token-verify/` | `api/auth_views.py:603-620`, `api/urls.py:26,69` | Validates the link. |
| `StoreRegisterView`: `POST /api/auth/store-register/` | `api/auth_views.py:503-600`, `api/urls.py:25,68` | Claims the invitation (row lock), creates the seller and sends the OTP. One of the B1 auth-free endpoints. |
| `StoreRegisterSerializer` | `api/auth_serializers.py:63-90` | Seller and store fields. |
| `VerifyEmailView`, the `INVITED → ACTIVE` switch | `api/auth_views.py:356-359` | **Shared** with buyer registration. Remove only the store-activation branch, never the view. |
| Seller write guard | `api/seller_views.py:394` | Blocks store edits while `INVITED`. Adjust if the status is removed. |
| `_send_otp_email` and rate limits | `api/auth_views.py` | Shared with buyer registration and password reset. Keep them. |

### Dead legacy code (not routed; DEC-T01 unmounted these URLs)
- `apps/administration/views.py` (`CreateInvitationView`), `apps/administration/urls.py`, `templates/administration/dashboard.html`
- `apps/seller/views.py:11-60` (`StoreClaimForm` claim flow)

None of these are reachable today: `config/urls.py` mounts only `django-admin/`, `api/` and the root. They can go in the same cleanup, but both apps are still in `INSTALLED_APPS`.

### Frontend (SPA)
| Item | Where |
| :--- | :--- |
| `/store-register` page (token check, form, OTP step) | `frontend/src/pages/auth/StoreRegister.tsx` (lines 129, 160, 184, 228); route `App.tsx:25,62` |
| SPA rewrite for `/store-register` | `frontend/vercel.json:51` |
| Admin invites page | `frontend/src/pages/admin/Invites.tsx`; route `App.tsx:22,74` |
| Invite form and list in the admin dashboard | `frontend/src/pages/admin/Dashboard.tsx:25-103` |
| Link to `/admin/invites` | `frontend/src/pages/admin/Reports.tsx:158` |
| `OtpStep` component | `frontend/src/components/OtpStep.tsx`, **shared** with buyer registration. Keep it. |

### User-facing copy and legal text
- Footer link "Mağaza Yarat (Dəvətlə)" → `/contact?intent=seller` (`frontend/src/components/Footer.tsx:36`)
- Contact page seller box, "kurasiya olunmuş dəvət linki (INVITED → ACTIVE)" (`frontend/src/pages/legal/Contact.tsx:54`)
- Seller Terms, "yalnız rəsmi dəvət (invitation) və ya admin təsdiqi ilə" (`frontend/src/pages/legal/SellerTerms.tsx:15`). This is a **legal text change** and needs Founder review.

### Tests (must be rewritten or retired along with the flow)
`api/tests/test_email_delivery.py` (15 references), `test_security_and_api.py` (19), `test_week1.py` (6), `test_week1_qa.py` (2), `test_csrf_cookie_auth.py` (5).

### Documentation and operations
- `docs/SELLER_ONBOARDING.md`: the whole SOP is built around the invite link (§3, outreach template 3, weekly checklist).
- `docs/DECISION_LOG.md`: DEC-B02, DEC-T05.
- `AGENTS.md` §1, "Curated Seller Onboarding": the agent governance rule.
- `docs/release/WEEK1_RELEASE_READINESS.md`: smoke checklist items for store registration.
- Marketing and outreach plans that promise "send you an invite link".

### Dependencies and risks to settle before removal
1. **No other store-creation path exists.** Removing the invite API without a replacement would leave the admin unable to add stores, except through `/django-admin/`.
2. **`INVITED` is the model default.** Removing the status changes how every new store starts.
3. **Existing `INVITED` stores and unused invitation links in production** need a data decision, which is a Founder-gated production write.
4. **Shared pieces must survive:** `VerifyEmailView`, `OtpStep`, the OTP email and rate-limit helpers.
5. **Already-sent links** in sellers' WhatsApp or email chats would stop working. Plan a message, or a redirect to `/contact?intent=seller`.
6. **Legal text** (Seller Terms) and the Contact page must change at the same time.
