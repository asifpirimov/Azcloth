# Runbook — Encrypted production backup and local restore drill

**Founder approval (2026-12-04):** create an encrypted production backup stored outside the repo, then a local restore drill. **Production migrations are NOT approved by this runbook.**

## Why
Supabase Free has no automatic backups. A tested backup must exist before any production migration.

## What it does / does not do
- Dumps only the `public` schema (all Django tables) with pg_dump 17, the same major version as production (Postgres 17), over SSL (`PGSSLMODE=require`).
- **Read-only** on production: `pg_dump` and a `count(*)` per table. No writes.
- The connection string is typed into a hidden prompt. It is never printed, saved, or put on a command line (Docker receives it as an environment variable by name only).
- The dump is encrypted with GPG AES-256 and a passphrase you choose. The passphrase is **not cached** by gpg-agent (`--no-symkey-cache`), so the restore drill really proves the passphrase you saved.
- **The unencrypted `.dump` never survives the script.** Dump, row counts, archive check and encryption run inside one `try/finally`. The `finally` always deletes the plaintext dump. If anything failed (pg_dump, the row-count query, the archive check, gpg, a cancelled passphrase prompt, or Ctrl+C), it also deletes any half-written `.gpg`, `.sha256` and `.counts.csv`, and prints `BACKUP FAILED - partial files were removed.`
- Backups go to `%USERPROFILE%\AzCloth-backups\` (the script refuses any folder inside the repo).
- **Never** commit backups, upload them as CI artifacts, or share the passphrase in chat.

## Prerequisites (one time, then before each run)
1. Docker Desktop installed and **running** (`docker info` works).
2. Pull the image first so the first run doesn't stall on a download:
   ```powershell
   docker pull postgres:17
   ```
   Success: the command ends with `Status: ... postgres:17`.
3. `gpg` is available (bundled with Git for Windows: `C:\Program Files\Git\usr\bin\gpg.exe`).
4. In Supabase: **Project → Connect → Session pooler** connection string. The host must end in `.pooler.supabase.com` and the port must be **5432**. Don't use the direct `db.<ref>.supabase.co` host (IPv6 only) or the Transaction pooler (6543). The script rejects both.
5. Replace `[YOUR-PASSWORD]` **including the brackets** with the real database password. If the password contains special characters (`@ : / ? # % & +`, space and so on), **percent-encode** them (for example `@` → `%40`, `#` → `%23`, `%` → `%25`, `/` → `%2F`, `?` → `%3F`, `:` → `%3A`). The script rejects a URI that still contains the placeholder or any whitespace, and leading/trailing spaces are trimmed.

## Step 1 — Backup (run it yourself)
Use a **normal PowerShell window (Windows PowerShell 5.1 or PowerShell 7), not PowerShell ISE** (ISE can't do the hidden prompt or the gpg passphrase prompt reliably). Don't redirect or pipe the script's output (`> file`, `| Tee-Object`). Let it write to the console.
```powershell
cd C:\Users\Shocker\Projects\AzCloth_2-clean-ops
powershell -ExecutionPolicy Bypass -File scripts\ops\backup_db.ps1
```
Paste the Session pooler URI when asked (nothing is shown), then choose a strong passphrase twice and **save it in your password manager**.

**Success criteria (all must hold):**
- A line `Dump size: N bytes (… MB); archive lists X table-data entries; Y tables counted.` with N > 0, and X and Y roughly equal (one per table).
- Final lines `Backup done: …\azcloth-public-<stamp>.dump.gpg`, `Row counts: …`, `SHA-256: …`.
- `%USERPROFILE%\AzCloth-backups\` contains exactly `azcloth-public-<stamp>.dump.gpg`, `.counts.csv` and `.sha256` for that stamp, and **no `.dump` file**.

**If it fails:** the script prints the reason and `BACKUP FAILED - partial files were removed.` It exits non-zero. Fix the cause (usually the URI) and rerun. A `COULD NOT DELETE <path>` warning means you must delete that file by hand at once.

## Step 2 — Restore drill (local only, throwaway container)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\ops\restore_drill.ps1 -Backup "$env:USERPROFILE\AzCloth-backups\azcloth-public-<stamp>.dump.gpg"
```
Enter the passphrase **from your password manager** (it is not cached, so this tests it).

The restore is strict: `pg_restore --clean --if-exists --exit-on-error --single-transaction --no-owner --no-privileges` into a fresh local postgres:17 on `127.0.0.1:55432`. The first error rolls back the whole restore and the drill ends with `RESTORE DRILL: FAILED - <reason>` (non-zero exit). It never ends with only a warning.

**Success criteria (all must hold):**
- `Checksum OK.`
- The `django_migrations` rows for `stores` and `products` are printed, with `stores latest: 0003_… (expected 0003 - OK)` and `products latest: 0008_… (expected 0008 - OK)` (the production state when this runbook was written; if production has legitimately moved on, pass `-ExpectStores` / `-ExpectProducts`). A warning here doesn't fail the drill but must be explained before any production migration.
- `All N tables match the row counts recorded at backup time.`
- Final line **`RESTORE DRILL: PASSED`**.

There is no other outcome: the drill ends with either `PASSED` or `FAILED`.

`RESTORE DRILL: FAILED - …` covers: a missing, empty or malformed `.sha256` file (keep it next to the `.dump.gpg`; the checksum is mandatory and is checked before decryption), a missing, empty or malformed `.counts.csv` file (also mandatory and checked before decryption; keep all three files that `backup_db.ps1` writes — `.dump.gpg`, `.sha256`, `.counts.csv` — together), checksum mismatch, wrong or cancelled passphrase, pg_restore error, row-count or `django_migrations` query error, empty restored table list, or differing row counts. Don't treat that backup as valid. Take a new backup and investigate. Note that the strict restore also fails if the dump contains a Supabase-specific object that a plain Postgres 17 can't create. That is intended: report it to the orchestrator rather than relaxing the flags.

To rehearse migrations against the restored copy (still local), add `-KeepRunning`. The container is kept **only if the drill did not fail**. The script prints a **local** URL; use it only for `manage.py migrate --plan` / `migrate` / tests.

## Cleanup after the drill
- Normal runs (no `-KeepRunning`): the script removes the decrypted dump, the temp folder and the container **with its data volume** (`docker rm -f -v`). Nothing to do.
- After `-KeepRunning`: run the two commands it printed:
  ```powershell
  docker rm -f -v azcloth-restore-drill
  Remove-Item -Recurse -Force "<printed temp folder>"
  ```
  Always use `-v`: without it Docker keeps an anonymous volume holding the restored production data.

## Cleanup after an interrupted run (window closed, PC crash, power loss)
`finally` blocks don't run when the window is closed or the machine stops, so check by hand:
1. Backup folder: delete any `azcloth-public-*.dump` (plaintext!) and any `.dump.gpg` that has no matching `.sha256`:
   ```powershell
   Get-ChildItem "$env:USERPROFILE\AzCloth-backups"
   ```
2. Drill temp folders (may contain a decrypted `restore.dump`):
   ```powershell
   Get-ChildItem $env:TEMP -Directory -Filter 'azcloth-drill-*' | Remove-Item -Recurse -Force
   ```
3. Drill container and leftover volumes:
   ```powershell
   docker rm -f -v azcloth-restore-drill
   docker volume ls -f dangling=true
   ```
   Remove a dangling volume only if you are sure it came from the drill (`docker volume rm <name>`).

## Genuine PostgreSQL 17 drill: status and plan (A-1 follow-up, 2026-12-04)
**Status: stage 1 (synthetic) PASSED on 2026-12-04; stage 2 (real backup) NOT YET RUN.**

Stage 1 ran with the Founder's permission to start Docker Desktop. It used synthetic data only, with no production system or Supabase involved:
- Source: a throwaway `postgres:17` (17.12) container. `manage.py migrate` ran against it, and the latest `products` and `stores` migrations were rolled back to match production (both reversals worked on real PG17). Seed: 14 users, 5 stores, 2 invitations, 18 products and 18 variants.
- Backup: a copy of `backup_db.ps1` with only the URI prompt, the pooler check and `PGSSLMODE` changed for a local container. It produced a 91,878-byte dump covering 27 tables, AES256-encrypted. The URI never appeared in the output.
- Restore: the unmodified `restore_drill.ps1` (commit f132026). Checksum OK, decrypt OK, strict single-transaction restore, migration rows match (stores 0003, products 0008), all 27 table counts match. Result: `RESTORE DRILL: PASSED` in 5 s.
- Negative cases, each with exit code 1 and no leftover containers or work dirs: missing `.sha256` → FAILED; tampered `.gpg` → FAILED (checksum mismatch); wrong passphrase → FAILED; altered counts → FAILED.
- Not covered: `backup_db.ps1` against the real Supabase pooler with SSL, Supabase-specific objects in `public`, and the interactive pinentry prompt. Stage 2 covers these.

The drill runs in two stages, each needing a Founder go-ahead:
1. **Synthetic rehearsal (no production data).** Needs Docker Desktop started by, or with explicit permission from, the Founder. Start a throwaway local `postgres:17` container and load the Django schema into it with `manage.py migrate` against that container (local only). Add a few synthetic rows, `pg_dump` it the way `backup_db.ps1` does, encrypt it, then run `restore_drill.ps1` on it. This proves the real Postgres path: `pg_restore --clean --if-exists --single-transaction`, the `TABLE DATA` check, `pg_isready` timing, and that counts match. It touches no production system.
2. **Real backup and drill.** The Founder runs `backup_db.ps1`, typing the pooler URI into the hidden prompt, then `restore_drill.ps1`, as described above. Expected risk: a Supabase-specific object in `public` that vanilla PG17 cannot create. That would show as `RESTORE DRILL: FAILED` and must be investigated, never bypassed.

**Approved test environment options** (the Founder chooses one):
- (a) Docker Desktop on this PC, started by the Founder;
- (b) a Supabase **branch** or a separate free project used only as a restore target. This needs a script variant, and the Founder approves any cost;
- (c) a local PostgreSQL 17 install without Docker. This needs a script variant.

Option (a) is the smallest step: the scripts already target it.

**Facts checked 2026-12-04 (read-only, via the Supabase connector and a local check):**
- Docker Desktop is installed (`%LOCALAPPDATA%\Programs\DockerDesktop`) but not running. A `docker-desktop` WSL distro exists. No local PostgreSQL client or server is installed.
- The Supabase org "AzCloth" is on the **free** plan.
  - Branching: the connector quotes **$0.01344 per hour per branch**. That is a billing change, and branching is normally a paid-plan feature.
  - A new project: **$0 per month**.
  - The org already has a second, **paused (INACTIVE) PG 17 project**, `sumzsaermwpvfnobfjok`. Restoring it as a throwaway restore target would cost nothing, but it is an account action that needs Founder approval. It would also put a copy of production data in a second cloud project, which must be wiped afterwards.

## Schedule
Weekly, and always immediately before any approved production migration. Keep the last 4 backups and a copy on a second disk or a private cloud drive (they are encrypted).

## Restoring to production (emergency only — Founder decision)
Not scripted on purpose. It overwrites live data and needs a separate Founder approval and a written plan.
