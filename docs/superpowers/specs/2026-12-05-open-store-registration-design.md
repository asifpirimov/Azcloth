# Open store registration with admin approval

**Status:** DRAFT. Awaiting Founder approval. No code has been written.
**Date:** 2026-12-05
**Base:** `main` @ c8e7ad0, live in production.

## 1. Intent

AzCloth stops onboarding shops through admin-generated invitation links. Any clothing-shop owner can apply on the site. A new shop is **not** public until an AzCloth admin has reviewed the application and approved it.

**Why.** The team is two people and the sales/outreach role is vacant. Invite-only onboarding needs an admin to find each shop, create it and send a link, which does not scale. With open applications, shops come to us, and curation is kept through the admin review step.

**Founder decisions (2026-12-05):**
- Approach A: the shop record is the application, and a separate history table stores every submission and decision.
- The invitation-link feature is removed.
- The approval criteria and the fields to collect are listed in §4.
- The defaults in §3 apply.

## 2. Goals, non-goals, anti-goals

**Goals**
- A public "Mağaza yarat" application form, usable on a phone browser (sellers are mobile-first).
- The application form collects the Founder's required fields (§4).
- An admin review screen shows everything submitted and offers three actions:
  - **Approve & activate.**
  - **Reject**, with a mandatory reason.
  - **Keep pending**, with an optional internal note.
- A rejected owner can correct their information and resubmit.
- The full history of submissions and decisions is kept and shown to the admin. The owner sees their own submissions and the rejection reasons.

**Non-goals**
- No payments, checkout or commission. Unchanged.
- No automatic approval.
- No email notifications in this release, neither to the owner about decisions nor to admins about new applications. Admins rely on the dashboard badge. Admin email alerts wait for a dedicated mailbox (Founder, 2026-12-05). The owner sees the status when they log in. Notifications are a possible later addition and are not part of this work.
- No change to how buyers browse, or to existing ACTIVE/INACTIVE/SUSPENDED behaviour.
- No "Hybrid" store type.

**Anti-goals** (failure even if the code works)
- An unapproved shop or any of its data becomes visible to buyers: storefront, products, sitemap, search or API.
- An owner can activate their own shop by any route.
- A rejection or resubmission overwrites earlier history.
- The 4 existing shops with owners, or their products, change state.
- Social media is enforced as mandatory. A legitimate physical shop without Instagram must still be able to apply.

## 3. Defaults agreed with the Founder

1. **Pending owners:**
   - They can log in.
   - They can see the application status, the rejection reason and their submission history.
   - They can edit the application and resubmit after a rejection.
   - They **cannot** create, import or publish products until the shop is approved.
2. **Old invitations:**
   - The 4 unused production invitation links are revoked.
   - The admin Invites screen and the invite API/endpoints are removed.
   - The footer link "Mağaza Yarat (Dəvətlə)" is renamed and points to the new form.
   - The 4 ownerless `INVITED` shops stay hidden in the database. Deleting them is a separate Founder decision.
3. **Email confirmation (OTP)** is still required. An application reaches the admin queue only after the email is confirmed.
4. **Existing shops** keep their state. Their store type stays empty (Founder K3 decision): no backfill, and no requirement to fill it in.
5. **"Keep pending"** may carry an internal admin note that the owner never sees.
6. **Documents:** `AGENTS.md` (§1 "Curated Seller Onboarding") and the Seller Terms page are updated to describe applications plus admin approval instead of invitations.

## 4. What the application collects

| Field | Required | Notes / validation |
|---|---|---|
| Username, email, password | yes | Same rules as today's store registration: email uniqueness check, password validators. |
| Owner first and last name | yes | Owner contact. Stored on `User.first_name` / `last_name`, which already exist. |
| Store name | yes | Max 255. A slug is generated from it with the existing slugify-plus-counter logic. |
| Working phone / WhatsApp number | yes | `validate_az_phone`, the existing validator for Azerbaijani numbers. Stored in `whatsapp_number`. A separate `phone` field is optional. |
| Store type | yes | `ONLINE` or `PHYSICAL`. |
| City | if PHYSICAL | Free text, max 100. |
| District / area | if PHYSICAL | Free text, max 100. |
| Full address | if PHYSICAL | The existing `address` field. |
| Instagram URL | no | `validate_safe_url`. |
| TikTok URL | no | `validate_safe_url`. |
| Other link (website, Facebook, etc.) | no | New `other_url` field, `validate_safe_url`. |
| Short description | no | The existing `description` field. |
| Acceptance of Seller Terms | yes | A checkbox. The acceptance time is stored. |

- **ONLINE shops:** `city`, `district` and `address` are ignored and stored empty. An ONLINE shop never shows an address publicly (Founder K3).
- **The admin's check:** "Is this a real fashion business in our categories?" It is a human judgement; the system only presents the evidence.

## 5. Design (Approach A)

### 5.1 Data model

**`Store`** (existing model) gets:
- **New statuses:**
  - `PENDING` ("Yoxlamada"): submitted and email confirmed, waiting for the admin.
  - `REJECTED` ("Rədd edilib"): the admin rejected it; the owner can resubmit.
  - An unconfirmed email stays `PENDING_EMAIL` ("Email təsdiqi gözlənilir"): the account exists, but the OTP has not been entered yet, so the application is not in the admin queue.
- **New fields:**
  - `store_type`: `ONLINE`/`PHYSICAL`, blank allowed for legacy shops.
  - `city`, `district`, `other_url`.
  - `terms_accepted_at`.
  - `admin_note`: internal, never serialised to the owner or to the public.
- The default status of new rows becomes `PENDING_EMAIL`. Existing rows are untouched.
- `INVITED` and `StoreInvitation` stay in the schema for the 4 legacy rows, but no code path creates them any more.

**`StoreApplication`** (new model). Each row is one immutable snapshot of a submission, plus the decision made on it:

| Field | Purpose |
|---|---|
| `store` | FK to `Store` (PROTECT). |
| `submitted_by` | FK to the user. |
| `submitted_at` | When it was submitted. |
| `data` | JSON snapshot of every §4 store field, plus owner name and contact, exactly as submitted. |
| `decision` | `PENDING`, `APPROVED` or `REJECTED`. |
| `decided_by`, `decided_at` | Who decided, and when. |
| `rejection_reason` | Required when the decision is REJECTED. |

- A new row is created when the email is confirmed (the first submission) and on every resubmission.
- Rows are never edited after a decision, except to set the decision fields once. Rows are never deleted.
- "Keep pending" notes go into `Store.admin_note`, and each change of the note is also written to the audit log.

**`AuditLog`** (existing) also records these actions:
- `store_application_submitted`, `store_application_resubmitted`
- `approve_store`, `reject_store`
- `store_admin_note`

### 5.2 Status flow

```
apply (form) ──► PENDING_EMAIL ──OTP ok──► PENDING ──approve──► ACTIVE
                                             │  ▲
                                       reject│  │resubmit (owner edits)
                                             ▼  │
                                           REJECTED
ACTIVE ⇄ INACTIVE (seller hide / admin reactivate), SUSPENDED: unchanged.
```

**Rules:**
- **Approve:** only `PENDING → ACTIVE`, using a conditional update (`filter(status=PENDING).update(...)`) and returning 409 if the status changed underneath.
  - This is the same pattern as the existing admin activate.
  - Approving sets the open application's decision to APPROVED.
- **Reject:** only `PENDING → REJECTED`, with a mandatory non-blank string reason (the same guard as suspend). It returns 409 on a stale status.
- **Resubmit:** only `REJECTED → PENDING`, done by the owner. It writes a new `StoreApplication` row.
- **Keep pending:** does not change the status. It only saves `admin_note`.
- **The existing admin `activate` action** (INACTIVE/SUSPENDED → ACTIVE) must **not** accept PENDING, PENDING_EMAIL or REJECTED. Approval has its own action, so every activation of a new shop goes through review.
- **The OTP verification step** no longer activates any shop:
  - It moves `PENDING_EMAIL → PENDING` and creates the first `StoreApplication`.
  - The old `INVITED → ACTIVE` line is removed.

### 5.3 API

| Endpoint | Who | Change |
|---|---|---|
| `POST /api/auth/store-register/` | anonymous | **Replaced:** no token. Takes the §4 fields; creates the user (SELLER) and the store in `PENDING_EMAIL` in one transaction; sends the OTP. Keeps the existing rate limit and the rollback-on-email-failure behaviour. |
| `GET /api/auth/store-token-verify/` | anonymous | **Removed.** |
| `POST /api/auth/verify-email/` | anonymous | Seller branch: `PENDING_EMAIL → PENDING` plus the first application snapshot. No activation. |
| `GET /api/seller/store/` | seller | Adds `status`, `store_type`, the new fields, and an `application` block: the owner's own submissions with decision, date and rejection reason. `admin_note` is never included. |
| `PATCH /api/seller/store/` | seller | Allowed while `REJECTED` (to correct fields) and on ACTIVE/INACTIVE as today. Blocked (403) while `PENDING_EMAIL` or `PENDING`, so a reviewed application can't change under the admin. Never changes status. |
| `POST /api/seller/store/resubmit/` | seller | New. `REJECTED → PENDING`; validates the §4 required fields again; writes the snapshot. |
| Seller product create, bulk import, publish | seller | Return 403 unless the store is `ACTIVE` or `INACTIVE`. Today only SUSPENDED is blocked. |
| `GET /api/admin/applications/?status=PENDING\|REJECTED\|APPROVED` | admin | New. The review queue, oldest first. |
| `GET /api/admin/applications/<store_id>/` | admin | New. The current store data, owner contact, `admin_note`, and the full submission and decision history. |
| `POST /api/admin/applications/<store_id>/decision/` | admin | New. `{action: approve \| reject \| note, reason?, note?}`. |
| `GET/POST /api/admin/invites/` | admin | **Removed.** |
| `GET /api/admin/dashboard/` | admin | Also returns `pending_applications` (a count) for a badge. |

- **Public endpoints** (store list and detail, products, sitemap, search) already filter to `ACTIVE`. They must be re-verified by tests so PENDING, REJECTED and PENDING_EMAIL never leak.

### 5.4 Frontend (mobile-first, 375px)

- **`/store-register`:** the new application form, replacing the token page.
  - Choosing a store type shows or hides the address block.
  - The social links are clearly labelled as optional, with a hint that they speed up review.
  - Then the existing OTP step.
  - On success the owner lands on the seller dashboard and sees "Müraciətiniz yoxlanılır".
- **Seller dashboard and settings by status:**
  - **PENDING:** a status card ("Yoxlamada"). Settings are read-only, and product actions are hidden.
  - **REJECTED:** the rejection reason is shown prominently, followed by an editable form and a "Yenidən göndər" button.
  - **ACTIVE / INACTIVE / SUSPENDED:** unchanged.
- **Admin:**
  - **`/admin/applications`:** a queue list. On a phone it is a card layout, not a wide table.
  - **Detail page:** every submitted field (contact links are tappable: `tel:`, `wa.me`, social URLs), the history timeline, and the three actions. Reject opens a required-reason field. Each action asks for confirmation.
  - The dashboard shows a "Yeni müraciətlər (N)" link.
  - `/admin/invites` and its link are removed.
- **Footer:** "Mağaza Yarat (Dəvətlə)" becomes "Mağaza yarat" and links to `/store-register`.
- **Seller Terms page:** the invitation wording is replaced.

### 5.5 Production data and rollout

- **Migrations:**
  - `stores.0005`: new fields, status choices and the new default.
  - `stores.0006`: the `StoreApplication` table.
  - Both are additive; no existing row changes.
- **Revoking the 4 open invitations:**
  - A data migration sets `is_revoked=True` on unused invitations. It is idempotent and touches only `StoreInvitation`.
  - With the invite endpoints removed, the links are dead even without this step. The migration makes it explicit.
- **Rollout order** (each step needs separate Founder approval):
  1. Backup.
  2. Merge.
  3. Manual Render deploy (the build command runs `migrate`).
  4. API checks.
  5. Promote Vercel.
  6. Phone smoke test, including one real test application that is then rejected and resubmitted.
- **Rollback (prefer roll-forward):**
  - Rollback to the previous release is read-only safe (browsing, existing sellers, admin moderation), but store creation and onboarding are broken until roll-forward. Prefer a roll-forward fix.
  - Why: after `0005` on Postgres the new NOT NULL columns (`city`, `district`, `other_url`, `store_type`, `admin_note`) have no database default, so old code that creates `Store` rows (the old invite creation, Django admin "add store") fails. The old `VerifyEmailView` only moves `INVITED` stores, so applicants in `PENDING_EMAIL` or `PENDING` are not handled by old code and stay stranded until roll-forward.
  - Frontend: re-promote the previous Vercel build only together with the backend rollback (the old frontend does not understand the new store statuses).
  - Backend: redeploy the previous commit only if roll-forward is impossible; the database stays at the new schema.

### 5.6 Tests (TDD, local SQLite only)

- **Registration:**
  - The required fields.
  - The PHYSICAL address rule; ONLINE ignores the address.
  - The optional social links.
  - Terms required.
  - The rate limit.
  - Rollback when the email send fails.
  - No token accepted or needed.
- **OTP:** moves to PENDING, creates exactly one application, and never activates.
- **Approve / reject / note:**
  - The status guards and 409 on a stale status.
  - The mandatory, non-blank string reason.
  - Admin-only access.
  - Audit rows written.
  - History is immutable.
- **Resubmit:**
  - Only from REJECTED; it adds a new snapshot and the old ones are unchanged.
  - PATCH is blocked while PENDING.
- **Owner restrictions:** cannot self-activate by any route (PATCH status, resubmit, the activate endpoint). No product create, import or publish while PENDING, PENDING_EMAIL or REJECTED.
- **No leaks:** PENDING, PENDING_EMAIL and REJECTED shops and their data never appear in any public endpoint or the sitemap. `admin_note` never appears in any seller or public response.
- **Existing behaviour:**
  - The legacy ACTIVE/INACTIVE/SUSPENDED behaviour and the existing 215 tests still pass.
  - The admin `activate` still refuses INVITED and now also refuses the new statuses.
- **Removed endpoints:** the invite endpoints return 404.

## 6. Approaches considered

| | Approach | Trade-off | Decision |
|---|---|---|---|
| **A** | The shop record is the application, plus a `StoreApplication` history table. | Reuses statuses, the activate pattern and the audit log. History is first-class and easy to show. The owner has a shop to log into while waiting. | **Chosen** by the Founder. |
| B | A separate application model; the shop is created only on approval. | Clean shop table, but every field is duplicated and copying them on approval is a new failure point. The owner has no shop while waiting. | Rejected. |
| C | Status on the shop only; history in the generic audit log. | Smallest change, but the audit log is not designed to show submissions and reasons side by side. It would meet the history requirement only on paper. | Rejected. |

## 7. Calls made by the orchestrator (Founder may override)

- **The admin cannot edit application data.** They approve, reject with a reason, or keep pending with a note. Corrections always come from the owner, so the history shows who changed what.
- **No limit on resubmissions.** Every one is kept in history.
- **One shop per owner account** (the code already assumes `stores.first()`). An existing buyer account cannot be converted into a seller; the shop applies with a new account and email, as store registration does today.
- **The owner cannot withdraw or delete an application.** It stays as history; the admin can reject it.
- **Admin awareness of new applications (Founder decision, 2026-12-05):** only the dashboard badge and the queue for now.
  - Email alerts are deferred until the Founder creates a dedicated mailbox for this kind of notification.
  - Do not build email alerts in this release.
  - Keep the "send notification" step easy to add later: one function called after a submission or resubmission, a no-op for now.

## 8. Left to the builder

- Exact Azerbaijani UI copy, beyond the labels named here.
- Card and list layout details within the mobile-first constraint.
- Whether `PENDING_EMAIL` accounts that never confirm are cleaned up. Default: leave them, with no automatic deletion. They are invisible, and the owner can finish later through the existing "resend code" endpoint. Re-registering with the same email is blocked by the uniqueness check, so the form's error message should point to "resend code".
- Pagination of the admin queue. Expected volume is low; simple pagination is enough.
- Removal of the dead legacy apps `apps/seller` and `apps/administration`. They are not routed but still reference invitations. Recommended in the same change, since they are dead code tied to the removed feature.
