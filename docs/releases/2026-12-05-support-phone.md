# Release notes: personal support phone (migration accounts.0003)

Status: prepared for Founder review. Nothing has been pushed, merged or deployed.

## What ships
- **Backend:**
  - an optional `User.support_phone` field;
  - a new permission `accounts.view_support_phone`;
  - the profile API can read and write the user's own number;
  - the admin application detail shows the owner's number to authorised admins only;
  - `User` is registered in Django admin, and the phone field is shown only with the permission.
- **Frontend:**
  - a "Telefon nömrəsi (istəyə bağlı)" card on the profile;
  - a "Şəxsi əlaqə nömrəsi" row on the admin application page, for authorised admins only;
  - privacy policy text.
- Store WhatsApp and contact numbers are untouched.

## The migration
`apps/accounts/migrations/0003_user_support_phone.py` (depends on `0002_user_is_email_verified`):

| Operation | Effect on Postgres |
|---|---|
| `AlterModelOptions` (permissions plus the existing verbose names) | No SQL. Django's post-migrate step inserts one row into `auth_permission` (`view_support_phone`). |
| `AddField support_phone varchar(20) NOT NULL`, with `db_default=''` | See the SQL below. |

Expected SQL on Postgres:
```sql
ALTER TABLE "accounts_user" ADD COLUMN "support_phone" varchar(20) DEFAULT '' NOT NULL;
```
- **The default stays in the database.** The field uses `db_default=''`, so Django does **not** drop the column default afterwards. This is deliberate: it keeps a backend rollback safe (see Rollback).
- **How the SQL was checked:** it comes from Django's documented `db_default` behaviour, not from a Postgres run. Local `sqlmigrate` runs on SQLite only, and there it shows the same `DEFAULT '' NOT NULL` column inside a table rebuild. Step 2 of "Deploy order" confirms the default on Supabase after the deploy.
- **Fast, no rewrite:** on Postgres 11 and later, adding a column with a constant default only changes metadata. There is no table rewrite and only a brief lock, which is negligible for our user count.
- **Existing users:** every existing user gets `''`, meaning no number.
- **Local SQLite differs:** `sqlmigrate` on local SQLite shows a table-rebuild instead. That is a SQLite limitation and does not apply to Supabase Postgres.
- **Additive only:** no existing column or row is changed or deleted.

**Reversibility:** `migrate accounts 0002` drops the column and any numbers users have entered. Only do this deliberately: it deletes user-entered data.

## Before deploy: requirements
1. **Fresh encrypted backup.** The Founder runs `scripts/ops/backup_db.ps1` in their own PowerShell, with the Session pooler URI and passphrase typed by the Founder. Record the file name and SHA-256.
2. **Read-only prechecks on Supabase** (aggregates only, inside `BEGIN READ ONLY`):
   - `SELECT max(name) FROM django_migrations WHERE app='accounts';` → expect `0002_user_is_email_verified`.
   - `SELECT count(*) FROM information_schema.columns WHERE table_name='accounts_user' AND column_name='support_phone';` → expect `0`.
   - `SELECT count(*) FROM accounts_user;` → record it, for comparison after deploy.
3. **Founder approvals, one at a time:** push and PR, merge, Render deploy (this runs `migrate`), Vercel promote.

## Deploy order
1. **Render first.** Trigger a manual deploy of the merged `main`. The build runs `python manage.py migrate`. The old frontend keeps working against the new backend, because the profile response only gains a key.
2. **Verify the backend:**
   - `/api/health/` returns 200 with the database ok;
   - `accounts.0003` is recorded in `django_migrations`;
   - the user count is unchanged;
   - the new column exists, and its default is `''`. Check with a read-only query: `SELECT column_default, is_nullable FROM information_schema.columns WHERE table_name='accounts_user' AND column_name='support_phone';` → expect `''::character varying`, `NO`;
   - one `auth_permission` row exists with codename `view_support_phone`.
3. **Then the Vercel promote** of the production build for the merge commit.
4. **Smoke test on a phone:**
   - Profile: add a number, change it, then clear it.
   - As a superuser: open a store application and see the owner's number.
   - As a non-superuser ADMIN without the permission: no number is shown.

## Rollback
- **Frontend:** promote the previous Vercel build. This is safe: the old frontend simply ignores the new key.
- **Backend code:** redeploy the previous commit (main `5bace9a`), and leave the column in place.
  - Old code doesn't know the column. When it creates users (sign-up, store registration, Google login), Postgres fills in `''` from the kept column default, so those inserts still work.
  - This is why the field uses `db_default`. Without it, Django would drop the default, and every sign-up after a rollback would fail with a NOT NULL error.
  - **Do not** reverse the migration unless the Founder decides to delete the stored numbers.

## Access control: who can see numbers
- **Superusers** see them automatically.
- **Any other admin** must be granted `accounts | user | Can view personal support phone` explicitly in Django admin (`/django-admin/`), on the user or through a group. The ADMIN role alone does not grant it.
- **Warning:** registering `User` in Django admin is new. Any staff member with Django's `change_user` permission can edit groups, permissions and superuser status through the standard user form. That includes granting themselves this permission. Give `change_user` only to fully trusted staff.
- **Before the deploy:** the Founder confirms who currently has `is_staff` or `is_superuser` in production. Superusers will be able to see every number as soon as this ships.
- **Django admin edits are validated:** a number typed in Django admin is normalised exactly like one entered on the profile, and an invalid number is rejected.
- **What admin history shows:** Django admin history records field names, not values. Staff with `view_user` can see that a phone was "changed", but not the number.

## Privacy policy
`/privacy` gains text explaining:
- the number is optional;
- it is used only by the AzCloth team to contact the user about problems;
- only authorised staff can see it;
- it is never shown to stores or other users;
- the user can change or delete it at any time.

The Founder should read the final wording before the promote.
