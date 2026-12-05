# Support Phone Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** add an optional personal support phone to every account. Users can edit it on their profile, and only admins holding `accounts.view_support_phone` can see it. It never leaks into public or store-facing data.

**Architecture:**
- A new `User.support_phone` field plus a custom model permission, in migration `accounts.0003`.
- A dedicated `ProfileSerializer` used only by `ProfileView`. `UserSerializer` is untouched, because it is nested in reviews and reports.
- A permission-gated key in the admin application detail.
- A permission-gated field in Django admin.
- Frontend: a profile card, an admin detail row and privacy text.

**Tech Stack:** Django 5.2 / DRF; React 19 / TS / Tailwind 4.

**Spec:** `docs/superpowers/specs/2026-12-05-support-phone-design.md`

## Global Constraints
- **Local DB safety:** every Django command runs with `DATABASE_URL=sqlite:///C:/Users/Shocker/AppData/Local/Temp/claude/s/967618367327/scratchpad/local/phone-test.sqlite3`. Never use the real `.env` database, and never read `.env*` files.
- **Python:** `C:/Users/Shocker/Projects/AzCloth_2/venv/Scripts/python.exe`, run from the repo root `C:/Users/Shocker/Projects/AzCloth_2-phone`.
- **Field:** `support_phone = models.CharField(max_length=20, blank=True, default='')`.
- **Permission codename:** `view_support_phone`, name "Can view personal support phone". Check it as `user.has_perm('accounts.view_support_phone')`.
- **Validation:** reuse `api.validators.validate_az_phone(value, allow_blank=True, message=AZ_CONTACT_PHONE_ERROR)`. It returns `994XXXXXXXXX` or `''`, and raises a DRF `ValidationError` when the value is invalid.
- **API key names:**
  - `support_phone` in profile GET and PATCH.
  - `owner_support_phone` inside the `store` object of `GET /api/admin/applications/<id>/`, present only with the permission.
- **UI copy (Azerbaijani, exact):**
  - Card title: "Telefon nömrəsi (istəyə bağlı)"
  - Note: "Yalnız AzCloth komandası problem olduqda sizinlə əlaqə saxlamaq üçün istifadə edir. Mağazalara və digər istifadəçilərə göstərilmir."
  - Buttons: "Yadda saxla" and "Nömrəni sil"
  - Admin label: "Şəxsi əlaqə nömrəsi"
  - Seller line: "Mağazanın WhatsApp və əlaqə nömrələri" with link text "Ayarlar"
- **Store numbers:** store `whatsapp_number` and `phone` are never read or written by this work.

## Review Focus
1. **Nested `UserSerializer` leaks.** Reviews (`ProductReviewSerializer.user`), reports (`reporter`) and login payloads must not carry `support_phone`. Owning test: `test_no_leak_*` in Task 1.
2. **ADMIN role without the permission.** Not a superuser and no permission granted: the key must be absent, not `null`. Owning test: `test_admin_detail_hides_phone_without_perm`.
3. **Invalid PATCH alongside other fields.** An invalid phone sent together with a valid `first_name` must return 400 and save nothing: the old phone and the old name are kept. Owning test: `test_invalid_phone_rejected_and_nothing_saved`.
4. **Django admin for a staff user without the permission.** The change form and the change list must not render the phone. Owning test: `test_django_admin_hides_phone_without_perm`.
5. **Clearing with `null` vs `''`.** Both clear the number. Owning test: `test_clear_phone_with_empty_and_null`.

---

### Task 1: Backend: field, permission, profile API, admin detail, Django admin, tests

**Files:**
- Modify: `apps/accounts/models.py` (field and `Meta.permissions`)
- Create: `apps/accounts/migrations/0003_user_support_phone.py`, via `makemigrations accounts`. Review the generated file: it must only add the field and alter the options.
- Modify: `api/auth_serializers.py`: add `ProfileSerializer(UserSerializer)`, whose fields are UserSerializer's fields plus `support_phone`.
- Modify: `api/auth_views.py`: in `ProfileView`, GET and PATCH use `ProfileSerializer`. PATCH handles `support_phone` and validates it before anything is saved.
- Modify: `api/admin_application_views.py`: in `AdminApplicationDetailView`, add the permission-gated `owner_support_phone`.
- Modify: `apps/accounts/admin.py`: register `User` with a `UserAdmin` subclass. Include `role`, `is_email_verified` and `support_phone`. Remove `support_phone` from the fields, fieldsets, list_display and readonly fields unless the request user has the permission.
- Create: `api/tests/test_support_phone.py`

**Interfaces — Produces:**
- `GET /api/auth/profile/` returns `{..., "support_phone": "994501234567" | ""}`.
- `PATCH /api/auth/profile/` accepts `support_phone`:
  - a valid value returns 200 with the profile, normalised;
  - an invalid value returns 400 `{"error": AZ_CONTACT_PHONE_ERROR}`;
  - `""` or `null` clears it.
- `GET /api/admin/applications/<id>/` returns `store.owner_support_phone`, but only for users with the permission.

- [ ] **Step 1: Write the failing tests** in `api/tests/test_support_phone.py`. Use DRF `APIClient` with `force_authenticate`, and fixtures built with the project's models. Copy the setup patterns from `api/tests/test_admin_application_review.py`.
  - `test_profile_get_includes_own_phone`
  - `test_set_phone_normalises`: `"050 123 45 67"` → `"994501234567"`; `"+994 55 765 43 21"` → `"994557654321"`.
  - `test_invalid_phone_rejected_and_nothing_saved`: phone `"12345"` with first_name `"Yeni"` → 400. The DB keeps the old phone and the old first_name.
  - `test_clear_phone_with_empty_and_null`
  - `test_admin_detail_shows_phone_for_superuser`
  - `test_admin_detail_shows_phone_for_admin_with_perm`: an ADMIN-role user with the permission granted.
  - `test_admin_detail_hides_phone_without_perm`: an ADMIN-role user without it; `'owner_support_phone' not in store`.
  - `test_admin_detail_forbidden_for_seller_and_buyer`
  - `test_admin_list_never_includes_phone`
  - `test_no_leak_public_endpoints`: set a distinctive phone, then assert its digits are absent from the response bodies of:
    - `/api/stores/`
    - `/api/stores/<slug>/`
    - `/api/products/`
    - `/api/products/<slug>/`
    - `/api/sitemap-data/`
    - product reviews (create one by that user)
  - `test_no_leak_auth_and_store_facing`: the phone is absent from:
    - the login response (password login);
    - the seller store endpoint;
    - the store-facing report payloads (create a store report and a product report by that user, then fetch as the store owner or through whatever store-facing endpoint exists).
    If no store-facing report endpoint exists, assert on the serializers directly.
  - `test_django_admin_shows_phone_with_perm`: a superuser opens the change page and the changelist; the phone is shown.
  - `test_django_admin_hides_phone_without_perm`: a staff user with `view_user` and `change_user` but not `view_support_phone`; the phone's digits are absent from the change page and the changelist.
- [ ] **Step 2:** Run the tests with `python manage.py test api.tests.test_support_phone` and the DATABASE_URL override. Expected: FAIL (no field).
- [ ] **Step 3:** Implement per Files and Interfaces. Then run `python manage.py makemigrations accounts --name user_support_phone` and `python manage.py makemigrations --check --dry-run`; the second should report no further changes.
- [ ] **Step 4:** Run the new tests until they pass, then run the full suite with `python manage.py test` and the same override. Expected: everything passes, including the existing ~406 tests.
- [ ] **Step 5:** Commit: `feat(accounts): optional personal support phone with permission-gated admin access`.

### Task 2: Frontend: profile card, admin detail row, privacy text

**Files:**
- Modify: `frontend/src/pages/Profile.tsx`
  - Add a card after "E-poçt ünvanı", using the copy from Global Constraints.
  - Save sends `PATCH {support_phone}`. "Nömrəni sil" sends `PATCH {support_phone: ""}`. A 400 shows the `error` text.
  - Show the saved value as returned: the normalised digits, formatted for display as `+994 XX XXX XX XX`.
  - Sellers (`user.role === 'SELLER'`) also get the line linking to `/seller/settings`; check the real route in `App.tsx`.
  - Use `inputMode="tel"`, `autoComplete="tel"` and 44px tap targets.
- Modify: `frontend/src/pages/admin/ApplicationDetail.tsx`: when `data.owner_support_phone` is present, show a "Şəxsi əlaqə nömrəsi" row with a `tel:+…` link. Otherwise show nothing, not even a placeholder.
- Modify: `frontend/src/pages/legal/Privacy.tsx`
  - In section 1, add an Azerbaijani paragraph. It should say:
    - an optional personal phone number may be added in the profile;
    - its only purpose is for the AzCloth team to contact the user about problems or issues;
    - only authorised AzCloth staff can see it;
    - it is not shown to stores or other users;
    - the user can change or delete it at any time in the profile.
  - In section 3, add a sentence saying this number is not shared with sellers.
- [ ] **Step 1:** Implement.
- [ ] **Step 2:** Run `npm run typecheck && npm run lint && npm run build && npm test` in `frontend/`. Expected: all pass.
- [ ] **Step 3:** Commit: `feat(frontend): support phone on profile, admin view and privacy policy`.

### Task 3: Release notes for review (controller)

**Files:** Create `docs/releases/2026-12-05-support-phone.md`. It covers:
- the migration, with its exact SQL from `sqlmigrate accounts 0003` on local SQLite, plus the Postgres equivalent;
- reversibility;
- backup requirement and precheck queries (aggregates only);
- deploy order: backend before frontend;
- rollback;
- post-deploy checks;
- granting the permission to non-superuser admins.

Commit: `docs: release notes for support phone migration`.
