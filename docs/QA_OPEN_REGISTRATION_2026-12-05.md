# QA report: open store registration (feat/open-store-registration)

- **Agent:** `qa-security` (independent of `engineering`)
- **Date:** 2026-12-05
- **Branch / HEAD under test:** `feat/open-store-registration` @ `bfff40c` (base: production `c8e7ad0`)
- **Binding spec:** `docs/superpowers/specs/2026-12-05-open-store-registration-design.md`
- **Environment:** isolated local SQLite only (`scratchpad/qa-test.sqlite3`, `qa-test2.sqlite3`, `qa-migrate.sqlite3`). No live service, no Supabase, no Render, no Vercel, no browser UI, no ports 8000/5173 used. No implementation code was modified.
- **New test file:** `api/tests/test_qa_open_registration.py` (76 tests, written from the code and spec; engineering reports and reviewer verdicts were not used as evidence).

## Verdict

**QA_PASSED**

Criterion: any confirmed defect of Critical or High severity means QA_FAILED. Two confirmed defects were found, both **Low** (unhandled input that produces HTTP 500, with no data exposure, no state change and no authorization bypass). They are documented as `@unittest.expectedFailure` tests and should be fixed before or soon after release. No path was found that lets an owner activate their own shop, that leaks a non-ACTIVE shop or its products publicly, or that exposes `admin_note` outside the admin detail endpoint.

## Commands and actual output

```
# Baseline, before adding QA tests (existing suite only)
DATABASE_URL="sqlite:///.../scratchpad/qa-test.sqlite3" SECRET_KEY=local-qa DEBUG=True PYTHONIOENCODING=utf-8 \
  venv/Scripts/python.exe manage.py test api --noinput
Found 324 test(s).
Ran 324 tests in 345.073s
OK

# Full suite including the new QA file
(same prefix) manage.py test api --noinput
Found 400 test(s).
Ran 400 tests in 655.314s
OK (expected failures=4)
# = 324 existing (all pass) + 76 new QA tests (72 pass, 4 expected failures documenting D1 x3 and D2 x1)

# Migration integrity (scratchpad/qa_migration_check.py, fresh scratch SQLite)
seeded {'inv-open-1': ('INVITED', None, 'A 1'), 'inv-open-2': ('INVITED', None, 'A 1'),
        'inv-revoked': ('INVITED', None, 'A 1'), 'act': ('ACTIVE', 1, 'A 1'),
        'inact': ('INACTIVE', 2, 'A 1'), 'susp': ('SUSPENDED', 3, 'A 1')}
forward OK: statuses unchanged {...identical...}
invitations revoked: [('tok-inv-open-1', True), ('tok-inv-open-2', True), ('tok-inv-revoked', True), ('tok-act', True)]
new row default status: PENDING_EMAIL
reverse to 0004 OK: rows unchanged, new columns/table dropped; invitations stay revoked: [...all True...]
re-forward OK
No changes detected          (makemigrations --check --dry-run)
ALL MIGRATION CHECKS PASSED
```

## Coverage by category

All test names below are in `api/tests/test_qa_open_registration.py`. Result: PASS unless marked XFAIL (expected failure that documents a confirmed defect).

| Category | Tests | Result |
|---|---|---|
| Registration: functional | `RegistrationQATests.test_no_token_needed_and_privileged_fields_ignored`, `test_online_store_address_is_discarded`, `test_scheme_less_urls_normalised_to_https`, `test_social_links_optional`, `test_same_store_name_gets_distinct_slug`, `test_unicode_and_emoji_names_get_valid_unique_slugs`, `test_form_encoded_registration_works` | PASS |
| Removed invite flow / legacy tokens | `test_legacy_invitation_token_cannot_claim_invited_store`, `AdminAuthorizationQATests.test_removed_invite_endpoints_404` | PASS |
| Input validation | `test_terms_must_be_explicitly_true`, `test_required_fields_missing_each`, `test_whitespace_only_values_rejected`, `test_store_type_strict_values`, `test_length_limits`, `test_dangerous_url_schemes_rejected` (javascript:, mixed case, leading space, data:, vbscript:, file:, ftp:, mailto:, `javascript://`, empty host, spaces), `test_very_long_url_rejected_not_truncated`, `test_duplicate_email_case_insensitive_and_username`, `SellerPatchValidationQATests.test_patch_rejects_dangerous_urls`, `test_patch_city_district_length`, `test_patch_cannot_set_admin_note_or_terms` | PASS |
| Input validation (defect) | `SellerPatchValidationQATests.test_patch_scheme_less_url_over_200_after_normalisation_is_400` | XFAIL (D2) |
| Error handling | `test_email_send_failure_rolls_back_everything`, `test_malformed_json_returns_400`, `test_wrong_types_never_500`, `DecisionQATests.test_invalid_action_and_malformed_bodies`, `test_nonexistent_store_404_and_no_application_404` | PASS |
| Error handling (defect) | `RegistrationQATests.test_non_string_email_is_400_not_500`, `test_json_array_body_is_400_not_500`, `DecisionQATests.test_decision_json_array_body_is_400_not_500` | XFAIL (D1) |
| Rate limiting | `RateLimitQATests.test_per_email_cooldown_on_register`, `test_per_ip_cap_on_register` (20 then 429), `test_resend_otp_cooldown_and_ip_cap`, `test_otp_verify_bruteforce_limited` (10 wrong then 429, even for the right code) | PASS |
| Authentication | `AuthenticationQATests.test_otp_moves_to_pending_once_and_never_activates` (incl. OTP replay), `test_wrong_otp_keeps_pending_email`, `test_unverified_seller_cannot_login_verified_pending_can`, `test_password_reset_submits_application_not_activation`, `test_password_reset_does_not_touch_rejected_or_active`, `test_google_login_for_unverified_seller_never_activates`, `test_google_new_account_is_buyer_without_store`, `RateLimitQATests.test_resend_for_unverified_seller_then_verify_reaches_pending` | PASS |
| Authorization (admin endpoints) | `AdminAuthorizationQATests.test_anonymous_buyer_and_seller_denied` (list, filtered list, detail, approve, reject, note, dashboard, admin activate; anon, buyer, owning seller), `test_superuser_without_admin_role_is_admin`, `AuthenticationQATests.test_profile_patch_cannot_escalate_role` | PASS |
| Owner can never reach ACTIVE | `OwnerCannotActivateQATests.test_pending_owner`, `test_pending_email_owner`, `test_rejected_owner_and_resubmit_only_to_pending` (PATCH status ACTIVE/active/" ACTIVE "/list/APPROVED, multipart status list, resubmit with status, admin activate, admin decision), `test_admin_suspend_then_activate_cannot_bypass_review`, `test_admin_activate_refuses_invited` | PASS |
| IDOR / seller isolation | `IDORQATests.test_seller_get_ignores_foreign_ids`, `test_seller_patch_and_resubmit_cannot_touch_foreign_store`, `test_product_create_with_foreign_store_id_binds_to_own_store`, `test_seller_cannot_read_foreign_products` | PASS |
| Data isolation: non-ACTIVE never public | `DataIsolationQATests.test_public_lists_search_sitemap_exclude_non_active` (stores, products, search, category filter, store filter, sitemap-data, categories; PENDING_EMAIL, PENDING, REJECTED, INVITED, INACTIVE, SUSPENDED), `test_public_details_and_side_endpoints_404` (store and product detail, review create, store report, product report, track_view, track_whatsapp), `test_authenticated_non_admin_also_sees_nothing_hidden`, `test_online_store_address_never_public_after_approval` | PASS |
| Data isolation: admin_note | `test_admin_note_never_in_seller_or_public_responses` (seller GET/PATCH/resubmit, profile, statistics, seller products, public detail; 6 statuses), `test_admin_note_only_via_admin_detail` (also not in admin list, dashboard, or any snapshot) | PASS |
| Status machine and history | `DecisionQATests.test_reject_reason_validation` (missing, empty, whitespace, null, int, list, dict, bool), `test_reject_stores_stripped_reason_and_audits`, `test_double_approve_and_cross_decisions_409`, `test_reject_then_approve_409`, `test_decision_on_pending_email_409`, `test_note_validation_and_no_status_change`, `test_full_cycle_history_immutable` (reject, edit, resubmit twice, reject, resubmit, approve; 3 rows, first snapshot unchanged), `test_resubmit_revalidates_required_fields`, `test_approve_fails_closed_without_pending_application_row`, `test_queue_filters_and_dashboard_count`, `test_admin_detail_shows_all_submitted_info` | PASS |
| Races (simulated by injecting the competing write mid-request) | `test_resubmit_race_with_concurrent_resubmit_is_409`, `test_seller_patch_never_overwrites_concurrent_admin_suspend` | PASS |
| Product gates | `ProductGateQATests.test_pending`, `test_pending_email`, `test_rejected` (create, publish PATCH, bulk import with a valid .xlsx, delete: all 403, nothing written), `test_after_approval_create_allowed` | PASS |
| Migration integrity | `scratchpad/qa_migration_check.py` (output above): 0005 to 0007 forward on seeded legacy rows, statuses and data unchanged, new fields blank, no application rows, open invitations revoked, new default `PENDING_EMAIL`, reverse to 0004 drops the new columns and table with rows unchanged, re-forward, `makemigrations --check` clean | PASS |

## Confirmed defects

### D1: non-dict JSON body or non-string email causes HTTP 500 (Low)

- **Where:**
  - `api/auth_views.py:557-558` (`StoreRegisterView.create`): `email = request.data.get('email', '')` then `_rate_limit_check(email, ...)`, which calls `email.strip()` (`api/auth_views.py:93`).
  - `api/admin_application_views.py:101` (`AdminApplicationDecisionView.post`): `request.data.get('action')`.
- **Reproduction:**
  - `POST /api/auth/store-register/` with JSON `{"email": 12345, ...}` (or `["a@b.az"]`, `{}`, `true`) leads to `AttributeError: 'int' object has no attribute 'strip'`, HTTP 500.
  - `POST /api/auth/store-register/` with a JSON array body `[{...}]` leads to `AttributeError: 'list' object has no attribute 'get'`, HTTP 500.
  - Admin `POST /api/admin/applications/<id>/decision/` with body `[1,2]` gives the same `AttributeError`, HTTP 500 (log captured in the test run: `admin_application_views.py, line 101 ... AttributeError: 'list' object has no attribute 'get'`).
- **Evidence:** `test_non_string_email_is_400_not_500`, `test_json_array_body_is_400_not_500`, `test_decision_json_array_body_is_400_not_500` (all XFAIL).
- **Impact:** an unhandled exception only. Nothing is written (the exception occurs before any DB write), and nothing leaks if production runs with `DEBUG=False`. However, the store-register endpoint is now anonymous with no token gate (in `c8e7ad0` the token check ran first), so anyone can trigger it to create error-log noise. The same `(x or '').strip()` pattern exists in `VerifyEmailView`, `ResendOTPView` and the password-reset views; that part is **pre-existing** and was not introduced by this branch.
- **Suggested fix (for engineering):** reject a non-dict `request.data` and a non-string `email` with 400 before the rate-limit check.

### D2: a scheme-less social URL can exceed the 200-char column after https:// is added (Low)

- **Where:** `api/serializers.py:76-77` (`instagram_url` / `tiktok_url` `CharField(max_length=200)`, checked on the raw value) together with `api/serializers.py:102-108` (`validate_safe_url(..., assume_https=True)` prepends `https://`). The model field is `URLField(max_length=200)` (`apps/stores/models.py`). This was introduced on this branch (commit `bfff40c` added `assume_https` to the PATCH serializer).
- **Reproduction:** as a seller (REJECTED, ACTIVE or INACTIVE), send `PATCH /api/seller/store/ {"instagram_url": "instagram.com/" + "x"*186}` (exactly 200 characters). The value passes `max_length`, becomes 208 characters, and is saved. SQLite stores it silently (the test observes 208 characters). On PostgreSQL `varchar(200)` raises `DataError`, which becomes HTTP 500.
- **Evidence:** `test_patch_scheme_less_url_over_200_after_normalisation_is_400` (XFAIL). The registration path is **not** affected, because `clean_application_fields` checks the length after normalisation (`test_very_long_url_rejected_not_truncated` passes). `other_url` on PATCH is also safe.
- **Impact:** the user sees a 500 instead of a validation message. No data corruption on PostgreSQL, because the write fails.
- **Suggested fix:** check the length after normalisation in `validate_instagram_url` / `validate_tiktok_url`, as `clean_application_fields` does.

## Theoretical risks (not confirmed defects)

1. **Open-registration abuse (Medium).** Registration is public with no CAPTCHA. The per-IP cap of 20 sends per 10 minutes lives in per-worker `LocMemCache`, and failed validations are not counted. An actor who rotates IPs can create unlimited `PENDING_EMAIL` users and stores, and can make AzCloth send OTP emails to arbitrary addresses (sender-reputation and email-bombing risk). Mitigation ideas: a shared cache or throttle, CAPTCHA/BotID, and periodic cleanup of old `PENDING_EMAIL` rows.
2. **Slug squatting by unverified applications (Low/Medium).** A `PENDING_EMAIL` store reserves its slug immediately, so a squatter can take `zara` and push the real shop to `zara-1`. The admin cannot change slugs through the API.
3. **Post-approval bait-and-switch (Medium, by design).** After approval an ACTIVE owner can change name, links, WhatsApp and address without re-review (spec: "PATCH ... on ACTIVE/INACTIVE as today"). A related TOCTOU: an owner's own PATCH (read as REJECTED) can race their own resubmit and land after the snapshot, so the live data under review differs from the reviewed snapshot. The admin detail shows both the current data and the snapshot, which partly mitigates this.
4. **Email squatting and inherited application (Low; known deferred minor).** If an attacker registers a victim's email, the victim cannot register a store with it. If the victim later uses Google login or password reset, the attacker-written application is submitted under the victim's verified account. The admin gate still holds. I **agree** with deferral, but recommend adding the submission route (OTP, Google or reset) to the application audit metadata so the admin can spot it.
5. **Enumeration (Low, pre-existing pattern).** "Email already registered" (register, store-register) and the 404 from resend-OTP are not rate-limited on failure, so they can be used to enumerate accounts.
6. **Concurrent registration with the same slug or username gives IntegrityError and 500 (Low; known deferred).** Not reproducible on SQLite in a single process; I agree with deferral.
7. **Public review list of hidden products (Low, pre-existing; code-read only, not tested).** `ProductReviewListCreateAPIView.get_queryset` (`api/views.py` ~line 188) filters reviews only by product slug, not by store status. New PENDING/REJECTED stores cannot have reviews, because review creation requires an ACTIVE store, so the new feature adds no exposure.
8. **Migration 0007 revokes used invitations too.** The spec says "unused"; the migration revokes all, including the invitation of an already ACTIVE store (`tok-act` in the run above). This is harmless because the invite endpoints are gone, and the reverse migration is a no-op, so invitations stay revoked after a rollback. Informational.
9. **`terms_accepted_at` is not shown to the admin.** It is stored but is not in the snapshot or the admin detail, which is a small gap against "show all submitted info". Informational.

## Known deferred minors: classification

| Deferred item (progress.md) | QA position |
|---|---|
| Bulk-import gate after file checks (400 not 403 when no/invalid file) | Confirm; harmless. With a valid .xlsx the gate returns 403 and writes nothing (tested). |
| Approve proceeds without a PENDING application row | Fixed in `bfff40c`; verified fail-closed (`test_approve_fails_closed_without_pending_application_row`). |
| Note allowed on stores without applications; note audit omits text | Confirm (admin-only); agree with deferral. |
| `rejection_reason` has no max length | Confirm (admin-only); agree with deferral. |
| Concurrent same-slug/username registration gives 500 | Agree with deferral (theoretical risk 6). |
| Partial PATCH ignores current ONLINE type (stray city/address in the next snapshot) | Confirm by code reading; public output still blanks the address for ONLINE stores (tested). Agree it is minor. |
| Google login submits an attacker-squatted application | Agree, with the recommendation in theoretical risk 4. |
| `validators.py:80` message wording; frontend date/placeholder items | Not verified (UI and copy are outside this QA scope). |

## Coverage boundaries (what was NOT tested)

- Browser UI, frontend logic and responsive layout. The 375px walk-through was done earlier and was skipped here as instructed. The frontend↔backend contract was checked only at the API level (field names and response shapes the tests read: `application`, `status`, `results`, `store`/`history`, `pending_applications`).
- PostgreSQL-specific behaviour: varchar enforcement (D2 is inferred for Postgres from the SQLite evidence and the schema), `select_for_update`, and real concurrent transactions. Races were simulated sequentially by injecting the competing write mid-request, not run truly in parallel.
- Multi-worker rate-limit behaviour (LocMemCache per process).
- Real SMTP delivery, Google token verification (mocked), and JWT cookie/CSRF flows beyond what the existing suite already covers.
- Django admin (`/django-admin/`), where staff can still set any status directly. That is admin-only and was not reviewed.
- Rollback on the real production database and the production data pre-checks in DEPLOYMENT.md. Migrations were only exercised on scratch SQLite.
- Load and performance testing.

## Engineering response

D1 and D2 are fixed in the commit that follows 856617a on feat/open-store-registration (see `git log`).

- D1: `StoreRegisterView` and `AdminApplicationDecisionView` return 400 (`{'error': ...}`) for a non-object body; a non-string `email` on registration returns 400 with a field error. No more 500.
- D2: `SellerStoreUpdateSerializer` re-checks `max_length` after the `https://` prefix is added and returns 'Maksimum 200 simvol ola bilər.'. Registration/resubmit (`clean_application_fields`) already checked length after normalisation, so it was verified safe and is covered by a new test. The stale validator copy now says the link must be a valid http(s) address.
- Tests: the four `@unittest.expectedFailure` markers were removed with no assertion changes. New regression tests in `api/tests/test_final_review_fixes.py` (8 subtests/tests) failed before the fix and pass after. Full `manage.py test api.tests apps` on isolated SQLite: 406 tests, OK, 0 expected failures. `manage.py check` and `makemigrations --check --dry-run` clean.
