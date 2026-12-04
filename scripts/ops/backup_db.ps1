<#
.SYNOPSIS
  Encrypted backup of the AzCloth production database (public schema) to a folder OUTSIDE the repo.

.DESCRIPTION
  Run this yourself in a normal PowerShell window (not PowerShell ISE). It never prints or saves
  the connection string.
  - Prompts (hidden input) for the Supabase *Session pooler* connection URI (port 5432) and checks
    its shape before connecting (no whitespace, no [YOUR-PASSWORD] placeholder,
    host *.pooler.supabase.com, port 5432).
  - Runs pg_dump 17 inside the official postgres:17 Docker image, with SSL required.
  - Writes per-table row counts (numbers only, no personal data).
  - Checks the dump is a readable archive (pg_restore --list) and prints its size.
  - Encrypts the dump with GPG (AES-256, passphrase you type; the passphrase is not cached).
  - Writes a SHA-256 checksum, which restore_drill.ps1 uses together with the row counts.

  Plaintext safety: everything from pg_dump to the end of encryption runs inside one try/finally.
  The finally block ALWAYS deletes the unencrypted .dump, and, unless the whole backup completed,
  also deletes a half-written .gpg, the .sha256 and the .counts.csv. That covers a pg_dump failure,
  a row-count failure, an invalid archive, a gpg failure or a cancelled passphrase prompt, and Ctrl+C.
  It cannot cover the window being closed or the PC losing power: see docs/runbooks/DB_BACKUP.md.

  Requirements: Docker Desktop running; postgres:17 image pulled; gpg (bundled with Git for Windows).
  Keep the passphrase in a password manager. Without it the backup cannot be restored.
#>
param(
  [string]$OutDir = (Join-Path $env:USERPROFILE 'AzCloth-backups')
)
$ErrorActionPreference = 'Stop'

function Find-Gpg {
  $cmd = Get-Command gpg -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  $git = 'C:\Program Files\Git\usr\bin\gpg.exe'
  if (Test-Path $git) { return $git }
  throw 'gpg not found. Install Git for Windows or Gpg4win.'
}

# Returns a problem description, or $null when the URI looks like a Session pooler URI.
# The messages never contain the URI itself.
function Test-PoolerUri([string]$Uri) {
  if ([string]::IsNullOrEmpty($Uri)) { return 'No URI was entered.' }
  if ($Uri -match '\s') { return 'The URI contains a space, tab or line break. Copy it again as one line.' }
  if ($Uri -notmatch '^postgres(ql)?://') { return 'That does not look like a postgresql:// URI.' }
  if ($Uri -match 'YOUR-PASSWORD') { return 'The URI still contains the [YOUR-PASSWORD] placeholder. Replace it (brackets included) with the real database password.' }
  # user:password@host:5432/db  - no raw @ / ? # in the user:password part (they must be percent-encoded).
  if ($Uri -notmatch '^postgres(ql)?://[^/?#@]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.pooler\.supabase\.com:5432(/[^?#]*)?(\?[^#]*)?$') {
    return ('Use the Supabase Session pooler URI: host must end in .pooler.supabase.com and the port must be 5432 ' +
            '(not the Transaction pooler 6543, not db.<ref>.supabase.co). Special characters in the password ' +
            '(for example @ : / ? # % and space) must be percent-encoded.')
  }
  return $null
}

# Deletes a file if present; never throws, but shouts if the file could not be deleted.
function Remove-IfPresent([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path)) { return }
  try { Remove-Item -LiteralPath $Path -Force -ErrorAction Stop } catch { }
  if (Test-Path -LiteralPath $Path) {
    Write-Warning "COULD NOT DELETE $Path - delete it by hand now."
  }
}

$gpg = Find-Gpg
docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Docker is not running. Start Docker Desktop first.' }

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$OutDir = (Resolve-Path $OutDir).Path
if ($OutDir.StartsWith($repoRoot, [StringComparison]::OrdinalIgnoreCase)) {
  throw "OutDir must be outside the repository ($repoRoot)."
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$base = "azcloth-public-$stamp"
$dumpName = "$base.dump"
$dumpPath = Join-Path $OutDir $dumpName          # plaintext: must never survive this script
$gpgPath = "$dumpPath.gpg"
$countsPath = Join-Path $OutDir "$base.counts.csv"
$shaPath = Join-Path $OutDir "$base.sha256"
$sqlCopy = Join-Path $OutDir 'table_counts.sql'
$completed = $false
$bstr = [IntPtr]::Zero

try {
  $secure = Read-Host 'Paste the Supabase Session pooler connection URI (input hidden)' -AsSecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
  try {
    $env:PGURI = ([Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)).Trim()
    $problem = Test-PoolerUri $env:PGURI
    if ($problem) { throw $problem }

    Write-Host 'Dumping public schema with pg_dump 17 (SSL required) ...'
    # -e PGURI (no value) passes the variable from this process; it never appears on a command line.
    # No embedded double quotes (Windows PowerShell 5.1 mangles them for native commands).
    # 'set -f' disables globbing so characters such as ? in the URI are safe unquoted (URIs have no spaces).
    docker run --rm -e PGURI -e PGSSLMODE=require -v "${OutDir}:/backup" postgres:17 `
      sh -c "set -f; pg_dump `$PGURI --schema=public --no-owner --no-privileges -Fc -f /backup/$dumpName"
    if ($LASTEXITCODE -ne 0) { throw 'pg_dump failed. Check the URI uses the Session pooler on port 5432. Nothing was kept.' }

    # Row counts per table (numbers only) for restore verification.
    Copy-Item (Join-Path $PSScriptRoot 'table_counts.sql') $sqlCopy -Force
    docker run --rm -e PGURI -e PGSSLMODE=require -v "${OutDir}:/backup" postgres:17 `
      sh -c "set -f; psql `$PGURI -X -v ON_ERROR_STOP=1 -At -f /backup/table_counts.sql -o /backup/$base.counts.csv"
    if ($LASTEXITCODE -ne 0) { throw 'Row-count query failed. Nothing was kept.' }
  }
  finally {
    Remove-Item Env:\PGURI -ErrorAction SilentlyContinue
    if ($bstr -ne [IntPtr]::Zero) {
      [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
      $bstr = [IntPtr]::Zero
    }
  }

  $counts = @()
  if (Test-Path -LiteralPath $countsPath) { $counts = @(Get-Content -LiteralPath $countsPath | Where-Object { $_ -ne '' }) }
  if ($counts.Count -eq 0) { throw 'The row-count file is empty. Nothing was kept.' }

  # The dump must be a readable custom-format archive with table data in it (local check, no URI needed).
  $tableData = docker run --rm -v "${OutDir}:/backup" postgres:17 `
    sh -c "pg_restore --list /backup/$dumpName > /tmp/toc.txt && grep -c ' TABLE DATA ' /tmp/toc.txt"
  if ($LASTEXITCODE -ne 0) { throw 'The dump is not a valid archive (pg_restore --list failed or listed no table data). Nothing was kept.' }
  $size = (Get-Item -LiteralPath $dumpPath).Length
  if ($size -le 0) { throw 'The dump file is empty. Nothing was kept.' }
  Write-Host ('Dump size: {0:N0} bytes ({1:N2} MB); archive lists {2} table-data entries; {3} tables counted.' -f `
    $size, ($size / 1MB), (($tableData | Select-Object -Last 1) -as [string]).Trim(), $counts.Count)

  Write-Host 'Encrypting (you will be asked for a passphrase twice) ...'
  # --no-symkey-cache: the passphrase is not kept in gpg-agent, so the restore drill really tests it.
  # --set-filename: store a neutral name in the .gpg instead of this Windows path.
  # gpg status lines go to stderr; success is judged only by exit code and output file (PS 5.1 safe).
  $ErrorActionPreference = 'Continue'
  try { & $gpg --symmetric --cipher-algo AES256 --no-symkey-cache --set-filename restore.dump --output $gpgPath $dumpPath }
  finally { $ErrorActionPreference = 'Stop' }
  if ($LASTEXITCODE -ne 0) { throw 'Encryption failed or was cancelled. Nothing was kept.' }
  if (-not (Test-Path -LiteralPath $gpgPath) -or (Get-Item -LiteralPath $gpgPath).Length -le 0) {
    throw 'Encryption produced no output. Nothing was kept.'
  }

  $hash = (Get-FileHash -LiteralPath $gpgPath -Algorithm SHA256).Hash
  "$hash  $dumpName.gpg" | Set-Content -Encoding ascii -LiteralPath $shaPath
  $completed = $true
}
finally {
  # Runs on success, on every throw above and on Ctrl+C.
  Remove-IfPresent $dumpPath                  # the plaintext dump, always
  Remove-IfPresent $sqlCopy
  if (-not $completed) {
    Remove-IfPresent $gpgPath                 # half-written or unverified encryption output
    Remove-IfPresent $shaPath
    Remove-IfPresent $countsPath
    Write-Host 'BACKUP FAILED - partial files were removed.' -ForegroundColor Red
  }
}

Write-Host ''
Write-Host "Backup done: $gpgPath"
Write-Host "Row counts:  $countsPath"
Write-Host "SHA-256:     $hash"
Write-Host 'Next: run scripts\ops\restore_drill.ps1 -Backup "<path to .gpg>" to prove it restores.'
