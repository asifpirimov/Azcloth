# Personal support phone number on the profile

Status: Founder-approved 2026-12-05, with adjustments (below).

## Why
- AzCloth needs a way to contact a user about problems or issues, for example a report, an order dispute over WhatsApp, or account trouble.
- Today user accounts store no phone number at all.
- Shop owners can edit only their store's public WhatsApp and contact numbers, under Satıcı Paneli → Ayarlar.

## Goals
1. **Optional field.** Every account type (buyer, seller, admin) has an optional personal **support phone**. The user can add, update and clear it on the profile page.
2. **Validation.** The number is validated and normalised with the existing Azerbaijani phone logic: `api/validators.py` `validate_az_phone(..., allow_blank=True, message=AZ_CONTACT_PHONE_ERROR)`. It is stored as `994XXXXXXXXX`, and clearing it stores `''`.
3. **Who can see it.** Only the user themselves, and **explicitly authorised** admins, may see it.
   - Authorisation is a dedicated Django permission, `accounts.view_support_phone`. Superusers have it implicitly. Other admins need it granted in Django admin, by user or group.
   - The ADMIN role alone is **not** enough.
   - Admins see it in two places:
     - Django admin (User change and list pages);
     - the store application detail API and page, as `owner_support_phone`.
   - In both places it appears only with the permission. Without it, the key or field is absent, not blank.
4. **Enforced on the backend.**
   - The number never appears in public API responses, storefronts, or store-facing data.
   - `UserSerializer` is unchanged, because it is nested in reviews and reports. A separate profile serializer is used only by `GET/PATCH /api/auth/profile/`.
5. **Separate from store numbers.** The store's `whatsapp_number` and `phone` stay completely separate, with no syncing or fallback.
6. **Privacy policy.** The policy explains what the number is collected for, that it is optional, who can access it, and that it can be removed at any time.

## Non-goals
- No SMS verification and no phone login.
- No phone field at sign-up.
- No showing the number to stores or other users.
- No admin user-list page in the custom panel.

## Anti-goals
- The number leaking through any serializer nested in public or store-facing data, such as reviews, reports, login responses or store detail.
- An ADMIN-role account without the permission seeing it.

## Design
- **Model:**
  - `User.support_phone = CharField(max_length=20, blank=True, default='', db_default='')` (the database default is kept so a backend rollback stays safe).
  - `User.Meta.permissions = [('view_support_phone', 'Can view personal support phone')]`.
  - Migration `accounts.0003` only adds the field and the permission, with no data changes.
- **API:**
  - `ProfileView` GET and PATCH return `ProfileSerializer` (UserSerializer fields plus `support_phone`).
  - PATCH accepts `support_phone`. An invalid value returns 400 with `{'error': AZ_CONTACT_PHONE_ERROR}`. An empty value or `null` clears it.
- **Admin application detail:** `owner_support_phone` is added to the response's `store` object only if `request.user.has_perm('accounts.view_support_phone')`. The application list never includes it.
- **Django admin:**
  - Register `User` with a ModelAdmin that shows `support_phone` (list and form) only when the requesting user has the permission.
  - Leave the rest of the user admin at sensible Django defaults (`UserAdmin` fieldsets plus `role`, `is_email_verified`).
- **Frontend:**
  - **Profile page:** a new card, "Telefon nömrəsi (istəyə bağlı)", with an input, a save button and a clear button. Under it, the note: "Yalnız AzCloth komandası problem olduqda sizinlə əlaqə saxlamaq üçün istifadə edir. Mağazalara və digər istifadəçilərə göstərilmir."
  - **Profile page, sellers only:** a line linking to Ayarlar for the store's WhatsApp and contact numbers.
  - **Admin `ApplicationDetail.tsx`:** shows "Şəxsi əlaqə nömrəsi" with a `tel:` link only when `owner_support_phone` is present.
  - **`Privacy.tsx`:** add a paragraph under "1. Toplanan Məlumatlar", and mention in "3. Satıcılarla Məlumat Mübadiləsi" that it is not shared with sellers.

## Tests (backend, Django test runner, local SQLite)
- **Validation:** valid formats normalise; invalid values return 400 and leave the stored value unchanged.
- **Clearing:** `''` and `null` both clear the number.
- **Permissions:**
  - The admin detail response includes `owner_support_phone` for a superuser and for an ADMIN-role user with the permission.
  - It is absent for an ADMIN-role user without the permission.
  - A seller or buyer gets 403.
  - In Django admin, the field is visible only with the permission.
- **Privacy leaks:** with a phone set, the value appears in none of these:
  - login and Google login user payloads, store-register and verify responses;
  - store list and detail, product list and detail, sitemap data;
  - reviews and the reports a store sees;
  - the admin application list, and the admin detail without the permission;
  - the seller store endpoint.

## Release
- Needs a backend deploy that includes a migration, plus a frontend promote.
- A fresh encrypted backup is required before the Render deploy.
- Explicit Founder approval is needed for push, merge, deploy and promote.
- The migration and backup requirements are written up in `docs/releases/2026-12-05-support-phone.md` for review first.
