# Open Store Registration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace invitation-link onboarding with a public shop application. An application stays hidden until an admin approves it, can be rejected with a reason, can be resubmitted, and keeps its full history.

**Architecture:** `Store` carries the application through new statuses (`PENDING_EMAIL → PENDING → ACTIVE | REJECTED`). A new `StoreApplication` table stores one snapshot of each submission together with the admin's decision on it. All application rules live in one service module, `apps/stores/applications.py`. The sign-up, OTP, seller and admin views stay thin and call that module.

**Tech Stack:** Django 5.2 / DRF, SimpleJWT cookie auth, PostgreSQL 17 (production) and SQLite (tests), React + Vite + TypeScript + Tailwind.

**Spec:** `docs/superpowers/specs/2026-12-05-open-store-registration-design.md`. It is Founder-approved; read it first.

## Global Constraints

- **Local DB safety.** Every Django command runs with `DATABASE_URL` set to a local SQLite file. Never touch Supabase. Test command:
  `DATABASE_URL="sqlite:///C:/Users/Shocker/AppData/Local/Temp/claude/s/967618367327/scratchpad/plan-test.sqlite3" python manage.py test api.tests -v 1`
- **No production changes from this plan.** No push, deploy, migration run or data change. The rollout needs separate Founder approval.
- **Status values (exact):**
  - `PENDING_EMAIL` ("Email təsdiqi gözlənilir")
  - `PENDING` ("Yoxlamada")
  - `REJECTED` ("Rədd edilib")
  - Existing, unchanged: `INVITED`, `ACTIVE`, `INACTIVE`, `SUSPENDED`
- **Store types (exact):** `ONLINE`, `PHYSICAL`. Blank is allowed only on legacy rows.
- **Public visibility.** Only `ACTIVE` stores and their data may be public. `admin_note` is never in any seller or public response.
- **Activation.** Only the new admin approve action activates a new shop. The existing admin `activate` must refuse `PENDING_EMAIL`, `PENDING`, `REJECTED` and `INVITED`.
- **Race safety.** Status transitions use a conditional `.update()` and return 409 on a stale status. This is the pattern already in `AdminStoreStatusToggleView`.
- **Validators.** Reuse `validate_az_phone` and `validate_safe_url` from `api/validators.py`.
- **Emails.** None in this release. `notify_admins_new_application()` exists and does nothing.
- **UI.** Mobile-first. Every new or changed screen must fit 375px without horizontal page scroll. All user-facing copy is in Azerbaijani.
- **Line endings.** Some frontend files are CRLF (e.g. `admin/Dashboard.tsx`). Keep each file's existing line endings.

## Review Focus

1. **A pending owner tries to sell anyway.** This includes product create, PATCH publish, bulk Excel import, and PATCH store with `status=ACTIVE`. Every route must refuse while `PENDING_EMAIL`, `PENDING` or `REJECTED`. Tests are in Task 5.
2. **Double-click or two admins acting at once.** Approve and reject on the same application at the same time: exactly one wins, the other gets 409, and there is exactly one decision row. Tests are in Task 6.
3. **A PHYSICAL application with whitespace-only address fields, or switched to ONLINE on resubmit.** Whitespace counts as missing, and switching to ONLINE clears city, district and address. Tests are in Task 2.
4. **A form post with the email in mixed case or with surrounding spaces, when that email already exists.** It is rejected as a duplicate, not a 500. Tests are in Task 3.
5. **An old invite link opened after the release.** `/store-register?token=…` shows the normal application form; nothing errors. `/api/auth/store-token-verify/` returns 404. Tests are in Tasks 3 and 9.

---

### Task 1: Data model, migrations, invite revocation

**Files:**
- Modify: `apps/stores/models.py`
- Create: `apps/stores/migrations/0005_store_application_fields.py`, `0006_storeapplication.py`, `0007_revoke_open_invitations.py` (use `makemigrations` for 0005 and 0006, then hand-write 0007)
- Test: `api/tests/test_store_applications_model.py`

**Interfaces:**
- Produces:
  - **New `Store` constants:** `STATUS_PENDING_EMAIL`, `STATUS_PENDING`, `STATUS_REJECTED`, `TYPE_ONLINE`, `TYPE_PHYSICAL`, `TYPE_CHOICES`.
  - **New `Store` fields:**
    - `store_type` (CharField 20, blank).
    - `city`, `district` (CharField 100, blank).
    - `other_url` (URLField, blank).
    - `terms_accepted_at` (DateTimeField, null).
    - `admin_note` (TextField, blank).
    - The default of `status` becomes `STATUS_PENDING_EMAIL`.
  - **New `StoreApplication` model:**
    - Fields: `store` (FK, PROTECT, related_name `applications`), `submitted_by` (FK User, SET_NULL, null), `submitted_at` (auto_now_add), `data` (JSONField).
    - `decision`: choices `PENDING`/`APPROVED`/`REJECTED`, default `PENDING`.
    - `decided_by` (FK User, SET_NULL, null), `decided_at` (null), `rejection_reason` (TextField, blank).
    - Meta: `ordering = ['submitted_at', 'id']`.

- [ ] **Step 1: Write the failing tests.**
  - `test_new_store_defaults_to_pending_email`: `Store.objects.create(name='X', slug='x').status == 'PENDING_EMAIL'`.
  - `test_legacy_statuses_still_valid`: one store of each of `ACTIVE`, `INACTIVE`, `SUSPENDED` and `INVITED` saves, and `full_clean()` passes.
  - `test_application_snapshot_row`: create a `StoreApplication` with `data={'name': 'X'}`. Its `decision == 'PENDING'` and `store.applications.count() == 1`.
  - `test_store_with_applications_cannot_be_deleted`: `store.delete()` raises `ProtectedError`.
  - `test_revoke_open_invitations_migration`: call the migration's `revoke(apps, schema_editor)` function with `django.apps.apps`. One open invitation and one already-revoked invitation both end up with `is_revoked=True`. Running it a second time is a no-op.
- [ ] **Step 2: Run the tests and confirm they fail.**
  Run `… manage.py test api.tests.test_store_applications_model`. Expected: errors, because the attributes and model don't exist yet.
- [ ] **Step 3: Implement the model fields and `StoreApplication`, and run `makemigrations stores`.** Name the migrations as listed above. Then write `0007` with `RunPython(revoke, migrations.RunPython.noop)`, where `revoke` runs `StoreInvitation.objects.filter(is_revoked=False).update(is_revoked=True)`.
- [ ] **Step 4: Run the tests and confirm they pass.** Then run `… manage.py makemigrations --check --dry-run`. Expected: "No changes detected".
- [ ] **Step 5: Commit** with message `feat(stores): application statuses, fields and history model`.

### Task 2: Application service module

**Files:**
- Create: `apps/stores/applications.py`
- Test: `api/tests/test_store_application_service.py`

**Interfaces:**
- Consumes: Task 1 model.
- Produces:
  - `clean_application_fields(data: Mapping, *, partial: bool = False) -> dict`
    - Returns cleaned store fields: `name`, `whatsapp_number`, `phone`, `store_type`, `city`, `district`, `address`, `instagram_url`, `tiktok_url`, `other_url`, `description`.
    - Raises DRF `ValidationError({field: [msg]})`.
    - Rules:
      - Required: `name`, `whatsapp_number` (via `validate_az_phone`) and `store_type` (must be ONLINE or PHYSICAL).
      - PHYSICAL: `city`, `district` and `address` are required after `.strip()`.
      - ONLINE: forces `city`, `district` and `address` to `''`.
      - The URL fields go through `validate_safe_url` and may be blank.
    - Error copy:
      - `'Bu sahə tələb olunur.'` for any required field.
      - `'Mağaza növü ONLINE və ya PHYSICAL olmalıdır.'` for an invalid store type.
  - `snapshot(store: Store) -> dict`
    - Every field from the list above, plus `owner_first_name`, `owner_last_name`, `owner_email`, `owner_username`.
    - Never includes `admin_note`.
  - `submit_application(store: Store, user: User) -> StoreApplication`
    - Creates the snapshot row, writes the audit entry and calls `notify_admins_new_application`.
    - The audit action is `store_application_submitted` for the first submission and `store_application_resubmitted` when earlier rows exist.
  - `notify_admins_new_application(application: StoreApplication) -> None`: a no-op placeholder with a docstring that points to the spec §7.

- [ ] **Step 1: Write the failing tests.**
  - `test_online_clears_address_fields`
  - `test_physical_requires_city_district_address`: the error keys are exactly `{'city', 'district', 'address'}`.
  - `test_physical_whitespace_counts_as_missing`
  - `test_socials_optional`
  - `test_bad_url_rejected`
  - `test_invalid_store_type`
  - `test_whatsapp_required_and_validated`
  - `test_snapshot_has_owner_contact_and_no_admin_note`
  - `test_submit_creates_row_and_audit`: the first submission audits `store_application_submitted`; the second audits `..._resubmitted`; `applications.count() == 2`; and row 1's `data` is unchanged after the store is edited.
- [ ] **Step 2: Run the tests and confirm they fail** with an ImportError.
- [ ] **Step 3: Implement the four functions.** Reuse `log_audit` from `api/admin_views.py`; import it inside the function to avoid a circular import.
- [ ] **Step 4: Run the tests and confirm they pass.**
- [ ] **Step 5: Commit** with message `feat(stores): application validation, snapshot and submit service`.

### Task 3: Public store registration (no token)

**Files:**
- Modify: `api/auth_serializers.py` (`StoreRegisterSerializer`), `api/auth_views.py` (`StoreRegisterView`; delete `StoreTokenVerifyView`), `api/urls.py` (remove the `store-token-verify/` route)
- Test: `api/tests/test_open_store_registration.py`

**Interfaces:**
- Consumes: `clean_application_fields` (Task 2).
- Produces: `POST /api/auth/store-register/`.
  - Request fields: `username`, `email`, `password`, `first_name`, `last_name`, `terms_accepted` (must be `true`), plus the §4 store fields.
  - Creates the User (role SELLER, first and last name set) and a Store (`PENDING_EMAIL`, `owner=user`, `terms_accepted_at=now`, slug from the name using the existing slugify-plus-counter loop moved into a helper `unique_store_slug(name) -> str` in `apps/stores/applications.py`).
  - Sends the OTP. Response: 201 `{message, email}`.
  - Keeps the existing rate limit, the 503 rollback on email failure, and `authentication_classes = []`.

- [ ] **Step 1: Write the failing tests.**
  - `test_register_online_store_creates_pending_email_store`: 201; the store status is `PENDING_EMAIL`, its owner is the new SELLER user, and there are 0 `StoreApplication` rows.
  - `test_register_physical_requires_address`: 400 with the `city`, `district` and `address` keys.
  - `test_terms_required`: 400 with the `terms_accepted` key and `'Satıcı qaydalarını qəbul etməlisiniz.'`.
  - `test_first_last_name_required`.
  - `test_no_token_needed_and_token_ignored`.
  - `test_duplicate_email_case_insensitive_rejected`: an existing `a@x.com` and a post with `' A@X.com '` give 400, not 500.
  - `test_email_send_failure_rolls_back`: patch `_send_otp_email` to raise. Expect 503, and no User or Store rows created.
  - `test_slug_unique_suffix`.
  - `test_store_token_verify_removed`: `GET /api/auth/store-token-verify/?token=x` returns 404.
- [ ] **Step 2: Run the tests and confirm they fail.**
- [ ] **Step 3: Implement.** Do all of the following in one `transaction.atomic()`: create the user (existing serializer pattern), create the store from `clean_application_fields(request.data)`, send the OTP, and create the `EmailVerification`. Remove `token` from the serializer.
- [ ] **Step 4: Run the tests and confirm they pass.** Also run `api.tests.test_week1 api.tests.test_week1_qa`, and update any test that posted a `token` to the new contract. Rename or retarget those tests; don't delete coverage.
- [ ] **Step 5: Commit** with message `feat(auth): open store registration without invitation`.

### Task 4: OTP verification submits the application

**Files:**
- Modify: `api/auth_views.py` (`VerifyEmailView`, the seller branch)
- Test: `api/tests/test_open_store_registration.py` (append)

**Interfaces:**
- Consumes: `submit_application` (Task 2).
- Produces:
  - On a valid OTP, a SELLER's store goes `PENDING_EMAIL → PENDING` through a conditional update, and exactly one `StoreApplication` is created.
  - The `INVITED → ACTIVE` line is deleted.

- [ ] **Step 1: Write the failing tests.**
  - `test_otp_moves_to_pending_and_creates_one_application`
  - `test_otp_never_activates_store`: after verifying, the status is `PENDING`, and `/api/stores/` doesn't list the store.
  - `test_second_otp_verify_does_not_duplicate_application`: verify, then resend and verify again. There is still one application.
  - `test_legacy_invited_store_not_activated_by_otp`
- [ ] **Step 2: Run the tests and confirm they fail.**
- [ ] **Step 3: Implement.** Run `Store.objects.filter(owner=user, status=PENDING_EMAIL).update(status=PENDING)`. Only if that returns 1, call `submit_application(store, user)`.
- [ ] **Step 4: Run the tests and confirm they pass.**
- [ ] **Step 5: Commit** with message `feat(auth): email confirmation submits store application`.

### Task 5: Seller side — status view, corrections, resubmit, selling gate

**Files:**
- Modify: `api/seller_views.py` (`SellerStoreView`, `SellerProductViewSet`, the bulk import view at line ~280), `api/serializers.py` (`StoreSerializer`, `SellerStoreUpdateSerializer`), `api/urls.py` (add `seller/store/resubmit/`)
- Test: `api/tests/test_seller_application_flow.py`

**Interfaces:**
- Consumes: `clean_application_fields`, `submit_application`.
- Produces:
  - **`GET /api/seller/store/`** adds `store_type`, `city`, `district`, `other_url`, and `application`, which is a list of `{submitted_at, decision, decided_at, rejection_reason}` for the owner's own rows, oldest first. Add `store_type`, `city`, `district` and `other_url` to `StoreSerializer.Meta.fields`. Public responses must still blank `address`, `city` and `district` when `store_type == 'ONLINE'`.
  - **`PATCH /api/seller/store/`:**
    - 403 `'Müraciətiniz yoxlanılır. Bu müddətdə dəyişiklik etmək olmaz.'` while `PENDING_EMAIL` or `PENDING`.
    - Allowed while `REJECTED`, validated through `clean_application_fields(partial=True)`.
    - `SellerStoreUpdateSerializer` gains `store_type`, `city`, `district` and `other_url`.
  - **`POST /api/seller/store/resubmit/`:**
    - Only from `REJECTED`. Re-validate with `clean_application_fields(snapshot(store))`, which returns 400 with field errors if anything is missing.
    - Then run a conditional update to `PENDING` and call `submit_application`. Response: 200 `{status: 'PENDING'}`.
    - A stale status returns 409. Any other status returns 400 `'Yalnız rədd edilmiş müraciət yenidən göndərilə bilər.'`.
  - **`_ensure_store_can_sell(store)`** replaces `_ensure_store_not_suspended` at every call site (create, perform_create, update paths, bulk import):
    - It allows only `ACTIVE` and `INACTIVE`.
    - `SUSPENDED` keeps its existing message.
    - `PENDING_EMAIL`, `PENDING`, `REJECTED` and `INVITED` raise `PermissionDenied('Mağazanız təsdiqləndikdən sonra məhsul əlavə edə bilərsiniz.')`.

- [ ] **Step 1: Write the failing tests.**
  - `test_pending_owner_sees_status_and_history_without_admin_note`
  - `test_patch_blocked_while_pending` and `test_patch_blocked_while_pending_email`
  - `test_rejected_owner_can_correct_fields`
  - `test_resubmit_from_rejected_creates_new_snapshot_and_keeps_old`
  - `test_resubmit_rejects_when_physical_address_cleared`
  - `test_resubmit_only_from_rejected`
  - `test_owner_cannot_self_activate_any_route`: try PATCH `status=ACTIVE` and resubmit while `PENDING`. The status stays `PENDING`.
  - `test_product_create_blocked_for_pending`, `test_bulk_import_blocked_for_pending`, `test_product_publish_blocked_for_rejected`
  - `test_active_and_inactive_can_still_sell`
  - `test_online_store_address_hidden_publicly`
- [ ] **Step 2: Run the tests and confirm they fail.**
- [ ] **Step 3: Implement** the endpoints and the gate as described above.
- [ ] **Step 4: Run the tests and confirm they pass.** Also run `api.tests.test_store_status_authorization` and `api.tests.test_security_and_api`; all of those 38+ tests must still pass.
- [ ] **Step 5: Commit** with message `feat(seller): application status, corrections, resubmit and selling gate`.

### Task 6: Admin review API, and the invite API removed

**Files:**
- Create: `api/admin_application_views.py`
- Modify: `api/admin_views.py` (delete `StoreInvitationView`; tighten `activate`; add `pending_applications` to the dashboard), `api/urls.py`
- Test: `api/tests/test_admin_application_review.py`

**Interfaces:**
- Consumes: Task 1 models, `snapshot`, `log_audit`, `IsAdmin`.
- Produces:
  - **`GET /api/admin/applications/?status=PENDING|REJECTED|APPROVED`** (default `PENDING`). Items are `{store_id, name, store_type, city, owner_name, submitted_at, resubmission_count}`, oldest first, paginated with DRF `PageNumberPagination` (page_size 20).
    - `PENDING` and `REJECTED` filter on the store status.
    - `APPROVED` lists stores whose latest application was approved.
  - **`GET /api/admin/applications/<store_id>/`** returns `{store: snapshot(store) + status + slug + admin_note, history: [every StoreApplication row with data, decision, decided_by username, decided_at, rejection_reason]}`.
  - **`POST /api/admin/applications/<store_id>/decision/`** with body `{action: 'approve'|'reject'|'note', reason?, note?}`:
    - **approve:** conditional `PENDING → ACTIVE`. Set the latest PENDING application row to `APPROVED` with `decided_by` and `decided_at`. Audit `approve_store`.
    - **reject:** `reason` must be a non-blank string, otherwise 400 `'Rədd etmək üçün səbəb qeyd edilməlidir.'`. Conditional `PENDING → REJECTED`. Set the latest PENDING row to `REJECTED` with the reason. Audit `reject_store` with `{reason}`.
    - **note:** `note` must be a string, at most 2000 characters. Save `admin_note`. Audit `store_admin_note`. The status doesn't change.
    - A stale status returns 409 `'Müraciətin statusu dəyişib. Səhifəni yeniləyin.'`. An unknown action returns 400.
    - The status update and the application row update happen in one `transaction.atomic()`.
  - **`AdminStoreStatusToggleView` `activate`** refuses `PENDING_EMAIL`, `PENDING` and `REJECTED` with 409 `'Yeni mağaza yalnız müraciət təsdiqlənərək aktivləşdirilir.'`. The existing INVITED message stays.
  - **`/api/admin/invites/`** returns 404.
  - **`AdminDashboardView`** adds `pending_applications: int`.

- [ ] **Step 1: Write the failing tests.**
  - `test_non_admin_forbidden` (seller → 403, anonymous → 401)
  - `test_queue_lists_pending_oldest_first`
  - `test_detail_shows_all_fields_and_history`
  - `test_approve_activates_and_records_decision`
  - `test_reject_requires_reason`: an empty reason, `'   '`, `123` and a list all return 400.
  - `test_reject_records_reason_and_history`
  - `test_note_keeps_pending_and_is_admin_only`
  - `test_concurrent_approve_and_reject_one_wins`: patch `QuerySet.first` to return a stale object, as `HideRaceWithAdminSuspendTests` does. Expect one 200 and one 409, and exactly one decided row.
  - `test_cannot_approve_rejected_or_active`
  - `test_old_activate_refuses_new_statuses`
  - `test_invites_endpoint_removed`
  - `test_dashboard_pending_count`
  - `test_history_rows_immutable`: after reject, resubmit and approve there are 2 rows; row 1 is still REJECTED with its reason, and row 2 is APPROVED.
- [ ] **Step 2: Run the tests and confirm they fail.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the tests and confirm they pass.** Update the existing tests that used `/api/admin/invites/` or expected invite-based activation: retarget them to the new flow, and remove only tests of the deleted invite endpoints.
- [ ] **Step 5: Commit** with message `feat(admin): store application review API; remove invitations`.

### Task 7: No-leak guarantees and dead legacy code

**Files:**
- Test: `api/tests/test_application_visibility.py`
- Delete: `apps/seller/views.py`, `apps/seller/forms.py`, `apps/seller/urls.py`, `apps/administration/views.py`, `apps/administration/urls.py`. These are unrouted and still reference invitations. Keep the app packages, models and migrations, so `INSTALLED_APPS` is unchanged.

- [ ] **Step 1: Write the failing or guarding tests.** Use one store in each of `PENDING_EMAIL`, `PENDING` and `REJECTED`, each with a PUBLISHED product, and one `ACTIVE` control store.
  - The following must expose only the ACTIVE store and its products: `/api/stores/`, `/api/stores/<slug>/`, `/api/products/`, `/api/products/<slug>/`, `/api/products/?search=<name>`, `/api/sitemap-data/`, and the store report and product report endpoints.
  - `admin_note` appears in no response of any public or seller endpoint. Search each JSON response for a sentinel note string.
- [ ] **Step 2: Run the tests.** Expected: pass, since the existing ACTIVE filters already hold. If any fail, fix the leak in `api/views.py`.
- [ ] **Step 3: Delete the legacy files.** Then run `grep -rn "StoreInvitation\|store-token-verify\|STATUS_INVITED" api apps frontend/src --include=*.py --include=*.tsx`. The only remaining hits should be the model, migrations, the admin `activate` guard and the tests.
- [ ] **Step 4: Run the full backend suite:** `… manage.py test api.tests` and `… manage.py check`. Expected: all OK. The count should be 215 baseline, minus deleted invite-endpoint tests, plus the new tests. Record the number.
- [ ] **Step 5: Commit** with message `test: unapproved stores never public; remove dead invite code`.

### Task 8: Frontend — application form

**Files:**
- Modify: `frontend/src/pages/auth/StoreRegister.tsx` (rewrite the register step and keep the OTP step), `frontend/src/components/Footer.tsx` (change "Mağaza Yarat (Dəvətlə)" to "Mağaza yarat")

**Interfaces:**
- Consumes: `POST /api/auth/store-register/` (Task 3), `POST /api/auth/verify-email/`.
- Produces: `/store-register` works with no token. A `?token=` query string is ignored.

- [ ] **Step 1: Implement the form.**
  - **Account fields:** Ad, Soyad, İstifadəçi adı, Email, Şifrə.
  - **Store fields:** Mağaza adı, WhatsApp nömrəsi, and the Mağaza növü radio cards Onlayn / Fiziki mağaza.
  - **Address block** (Şəhər, Rayon/ərazi, Tam ünvan) appears only when Fiziki is selected.
  - **Social links:** Instagram, TikTok and Digər link, with the hint "İstəyə bağlıdır — yoxlamanı sürətləndirir".
  - **Other fields:** a Qısa təsvir textarea, and a terms checkbox linking to `/seller-terms`.
  - Show field errors from the API through the existing `fieldErrors` pattern.
  - On OTP success, navigate to `/seller/dashboard`.
- [ ] **Step 2:** Run `npm run typecheck` and `npm run build` in `frontend/`. Both must exit 0.
- [ ] **Step 3: Commit** with message `feat(frontend): public store application form`.

### Task 9: Frontend — seller status screens

**Files:**
- Modify: `frontend/src/pages/seller/Dashboard.tsx`, `frontend/src/pages/seller/Settings.tsx`
- Create: `frontend/src/components/seller/ApplicationStatusCard.tsx`

**Interfaces:**
- Consumes: `GET /api/seller/store/` (with `status` and `application`), `PATCH /api/seller/store/`, `POST /api/seller/store/resubmit/`.
- Produces: `ApplicationStatusCard({status, application, onResubmitted})`.

- [ ] **Step 1: Implement.**
  - **`PENDING_EMAIL` or `PENDING`:** the card shows "Müraciətiniz yoxlanılır" with the submission date. Product actions (new product, bulk import) are hidden in the dashboard, and the Settings form is read-only.
  - **`REJECTED`:** the card shows the latest `rejection_reason` prominently and the earlier submissions as a short list. Settings is editable, including store type and the address block, with a "Yenidən göndər" button that PATCHes and then POSTs resubmit. Errors go through `parseApiError`.
  - **`ACTIVE`, `INACTIVE`, `SUSPENDED`:** unchanged.
- [ ] **Step 2:** Run `npm run typecheck` and `npm run build`. Both must exit 0.
- [ ] **Step 3: Commit** with message `feat(frontend): seller application status and resubmit`.

### Task 10: Frontend — admin review screens; invites removed

**Files:**
- Create: `frontend/src/pages/admin/Applications.tsx` (queue), `frontend/src/pages/admin/ApplicationDetail.tsx`
- Modify: `frontend/src/App.tsx` (add `/admin/applications` and `/admin/applications/:storeId`; remove `/admin/invites`), `frontend/src/pages/admin/Dashboard.tsx` (replace the "Dəvətlər" link with "Yeni müraciətlər (N)" using `pending_applications`)
- Delete: `frontend/src/pages/admin/Invites.tsx`

**Interfaces:**
- Consumes: the Task 6 admin endpoints, authenticated with a Bearer token from `localStorage.azcloth_token`, as `Dashboard.tsx` does.

- [ ] **Step 1: Implement.**
  - **Queue:** tabs Gözləyən / Rədd edilmiş / Təsdiqlənmiş, shown as one card per application, not a table.
  - **Detail page:**
    - Every submitted field, with tappable `tel:`, `https://wa.me/<digits>`, social and other links (`target="_blank" rel="noopener noreferrer"`).
    - A history timeline.
    - Actions:
      - **Təsdiqlə və aktivləşdir**, with a confirm dialog.
      - **Rədd et**, which opens a required reason textarea.
      - **Gözlətməyə saxla**, which opens a note textarea showing the current `admin_note`.
    - Each action reloads the page data afterwards.
    - 409 and other errors are shown via `parseApiError`.
- [ ] **Step 2:** Run `npm run typecheck` and `npm run build`. Both must exit 0.
- [ ] **Step 3: Commit** with message `feat(frontend): admin application review; remove invites screen`.

### Task 11: Copy and governance documents

**Files:**
- Modify: `frontend/src/pages/legal/SellerTerms.tsx` (replace the invitation wording with application plus admin approval), `AGENTS.md` §1 (replace "Curated Seller Onboarding … INVITED -> ACTIVE" with the application model and its statuses), `docs/PROJECT_STATUS.md` (add this feature as `IMPLEMENTING` → `REVIEW_REQUIRED`)

- [ ] **Step 1: Edit the text.** Run `grep -rniE "dəvət|invit" frontend/src AGENTS.md`. The only remaining hits should be intentional historical references.
- [ ] **Step 2:** Run `npm run build`. It must exit 0.
- [ ] **Step 3: Commit** with message `docs: seller terms and governance describe open applications`.

### Task 12: Whole-flow verification (local only)

- [ ] **Step 1:** Run the full backend suite and `check` (the command from the Global Constraints). Expected: all OK. Record the count.
- [ ] **Step 2: Start the local stack and walk the flow in the browser pane.**
  - Start the backend on SQLite with the console email backend, using `azcloth_local_settings.py` in the scratchpad `local/` folder, and the frontend on `localhost:5173`.
  - At **375px**, walk the whole flow:
    1. Apply as a PHYSICAL store; the OTP comes from the server log.
    2. See the pending card.
    3. Log in as a local admin and reject with a reason.
    4. As the owner, see the reason, fix the details and resubmit.
    5. As the admin, approve.
    6. Confirm the store is public and the owner can add a product.
  - Check that `document.documentElement.scrollWidth === 375` on every new screen.
- [ ] **Step 3:** Confirm `git status` is clean and that the branch has not been pushed. Hand over to independent QA (the `qa-security` charter) before any push.
