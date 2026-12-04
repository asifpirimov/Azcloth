<#
.SYNOPSIS
  Restore drill: proves an encrypted AzCloth backup can be restored, into a throwaway LOCAL
  Postgres 17 container. It never touches production.

.DESCRIPTION
  1. Checks the SHA-256 of the .gpg file against the .sha256 file written by backup_db.ps1,
     and that the .counts.csv file written by backup_db.ps1 is present and well-formed.
  2. Decrypts to a temp folder (asks for the passphrase; gpg's passphrase cache is not used,
     so this really proves the saved passphrase works).
  3. Starts postgres:17 on 127.0.0.1:<Port> and restores with a strict pg_restore
     (--clean --if-exists --exit-on-error --single-transaction): the first error aborts the whole
     restore and the drill ends with RESTORE DRILL: FAILED.
  4. Prints the django_migrations rows for stores and products.
  5. Compares per-table row counts with the counts recorded at backup time.
  6. Deletes the decrypted dump. Removes the container AND its data volume (docker rm -f -v)
     unless -KeepRunning is given and the drill did not fail.
     -KeepRunning lets you rehearse Django migrations against this local copy, for example:
       $env:DATABASE_URL = '<printed local URL>'; python manage.py migrate --plan

  Exit: throws (non-zero exit) whenever the result is FAILED.
  Requirements: Docker Desktop running; postgres:17 image pulled; gpg (bundled with Git for Windows).
#>
param(
  [Parameter(Mandatory = $true)][string]$Backup,
  [int]$Port = 55432,
  [switch]$KeepRunning,
  # Latest migration expected in the backup (production state when this drill was written).
  [string]$ExpectStores = '0003',
  [string]$ExpectProducts = '0008'
)
$ErrorActionPreference = 'Stop'
$container = 'azcloth-restore-drill'

$gpg = (Get-Command gpg -ErrorAction SilentlyContinue).Source
if (-not $gpg) { $gpg = 'C:\Program Files\Git\usr\bin\gpg.exe' }
if (-not (Test-Path $gpg)) { throw 'gpg not found.' }

$Backup = (Resolve-Path $Backup).Path
$dir = Split-Path $Backup
$base = [IO.Path]::GetFileName($Backup) -replace '\.dump\.gpg$', ''
$shaFile = Join-Path $dir "$base.sha256"
$countsFile = Join-Path $dir "$base.counts.csv"

# The checksum is mandatory: a missing, empty or malformed .sha256 file is a hard failure,
# never a warning (otherwise a corrupted or substituted backup could still end in PASSED).
if (-not (Test-Path -LiteralPath $shaFile -PathType Leaf)) {
  throw "RESTORE DRILL: FAILED - checksum file not found: $shaFile (backup_db.ps1 writes it next to the .gpg; keep them together)."
}
$shaRaw = Get-Content -LiteralPath $shaFile -Raw
$expected = ''
if ($shaRaw) { $expected = ($shaRaw.Trim() -split '\s+')[0] }
if ($expected -notmatch '^[0-9A-Fa-f]{64}$') {
  throw "RESTORE DRILL: FAILED - checksum file is empty or malformed: $shaFile"
}
$actual = (Get-FileHash -LiteralPath $Backup -Algorithm SHA256).Hash
if ($expected.ToUpperInvariant() -ne $actual.ToUpperInvariant()) {
  throw "RESTORE DRILL: FAILED - checksum mismatch: expected $expected, got $actual"
}
Write-Host 'Checksum OK.'

# The row-count file is mandatory too: a missing, empty or malformed .counts.csv is a hard failure,
# never a warning (otherwise a drill could end without proving the restored data is complete).
# Checked here, before decryption or any container is started.
if (-not (Test-Path -LiteralPath $countsFile -PathType Leaf)) {
  throw "RESTORE DRILL: FAILED - counts file not found: $countsFile (backup_db.ps1 writes .dump.gpg, .sha256 and .counts.csv together; keep all three files together)."
}
$orig = @(Get-Content -LiteralPath $countsFile | Where-Object { $_ -ne '' })
if ($orig.Count -eq 0) {
  throw "RESTORE DRILL: FAILED - counts file is empty: $countsFile (keep backup_db.ps1's .dump.gpg, .sha256 and .counts.csv together)."
}
$badLines = @($orig | Where-Object { $_ -notmatch '^[^,]+,\d+$' })
if ($badLines.Count -gt 0) {
  throw "RESTORE DRILL: FAILED - counts file is malformed ($($badLines.Count) line(s) not 'table,count'): $countsFile (keep backup_db.ps1's .dump.gpg, .sha256 and .counts.csv together)."
}
Write-Host "Counts file OK ($($orig.Count) tables)."

$work = Join-Path $env:TEMP ("azcloth-drill-" + (Get-Date -Format 'yyyyMMddHHmmss'))
New-Item -ItemType Directory -Force -Path $work | Out-Null
$dump = Join-Path $work 'restore.dump'
$pw = [guid]::NewGuid().ToString('N')
$keep = $false

try {
  Write-Host 'Decrypting (enter the backup passphrase) ...'
  # gpg writes status lines to stderr; under Windows PowerShell 5.1 with redirected output those would
  # become terminating errors, so success is judged only by the exit code and the output file.
  $ErrorActionPreference = 'Continue'
  try { & $gpg --decrypt --no-symkey-cache --output $dump $Backup } finally { $ErrorActionPreference = 'Stop' }
  if ($LASTEXITCODE -ne 0 -or -not (Test-Path $dump)) { throw 'Decryption failed (wrong passphrase, cancelled prompt or damaged file).' }
  Copy-Item (Join-Path $PSScriptRoot 'table_counts.sql') (Join-Path $work 'table_counts.sql')

  cmd /c "docker rm -f -v $container >nul 2>&1" | Out-Null
  docker run -d --name $container -e POSTGRES_PASSWORD=$pw -p "127.0.0.1:${Port}:5432" -v "${work}:/backup" postgres:17 | Out-Null
  if ($LASTEXITCODE -ne 0) { throw 'Could not start the local postgres:17 container.' }

  # -h 127.0.0.1: the image's first-start init server listens on the socket only; wait for the real server.
  $ready = $false
  for ($i = 0; $i -lt 60; $i++) {
    docker exec $container pg_isready -h 127.0.0.1 -U postgres -q
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 1
  }
  if (-not $ready) { throw 'Local postgres did not become ready.' }

  Write-Host 'Restoring (strict: the first error aborts the whole restore) ...'
  docker exec $container pg_restore -U postgres -d postgres --clean --if-exists --exit-on-error --single-transaction --no-owner --no-privileges /backup/restore.dump
  if ($LASTEXITCODE -ne 0) { throw "pg_restore failed (exit $LASTEXITCODE); nothing was restored. See the error above." }

  docker exec $container psql -X -v ON_ERROR_STOP=1 -U postgres -d postgres -At -f /backup/table_counts.sql -o /backup/restored.counts.csv
  if ($LASTEXITCODE -ne 0) { throw 'Row-count query on the restored copy failed.' }
  $restoredFile = Join-Path $work 'restored.counts.csv'
  $restored = @()
  if (Test-Path $restoredFile) { $restored = @(Get-Content $restoredFile | Where-Object { $_ -ne '' }) }
  if ($restored.Count -eq 0) { throw 'The restored copy has no tables (empty row-count list).' }

  # Migration state of the restored copy (app and migration names only; no row data).
  $migs = @(docker exec $container psql -X -v ON_ERROR_STOP=1 -U postgres -d postgres -At -c "select app, name from django_migrations where app in ('stores','products') order by app, name")
  if ($LASTEXITCODE -ne 0) { throw 'Could not read django_migrations from the restored copy.' }
  Write-Host 'django_migrations in the restored copy (stores, products):'
  $migs | ForEach-Object { Write-Host "  $_" }
  foreach ($pair in @(@('stores', $ExpectStores), @('products', $ExpectProducts))) {
    $app = $pair[0]; $want = $pair[1]
    $names = @($migs | Where-Object { $_ -like "$app|*" } | ForEach-Object { ($_ -split '\|', 2)[1] } | Sort-Object)
    $latest = '(none)'
    if ($names.Count -gt 0) { $latest = $names[-1] }
    if ($latest.StartsWith($want)) { Write-Host "  $app latest: $latest (expected $want - OK)" }
    else { Write-Warning "$app latest migration is $latest, expected $want. Check before any production migration." }
  }

  # $orig was read and validated before decryption (missing/empty/malformed counts file = FAILED).
  $diff = Compare-Object $orig $restored
  if ($diff) {
    Write-Warning 'Row counts DIFFER between backup time and restore:'
    $diff | Format-Table -AutoSize | Out-String | Write-Host
    throw 'Row counts differ between backup time and the restored copy.'
  }
  $result = 'PASSED'
  Write-Host "All $($restored.Count) tables match the row counts recorded at backup time."
  Write-Host ''
  Write-Host "RESTORE DRILL: $result"
  if ($KeepRunning) {
    $keep = $true
    Write-Host "Local copy kept running. Throwaway local URL (local container only, not production):"
    Write-Host "  postgres://postgres:$pw@127.0.0.1:$Port/postgres"
    Write-Host "Remove it afterwards (container AND its data volume) with:"
    Write-Host "  docker rm -f -v $container"
    Write-Host "  Remove-Item -Recurse -Force '$work'"
  }
}
catch {
  Write-Host ''
  Write-Host "RESTORE DRILL: FAILED - $($_.Exception.Message)" -ForegroundColor Red
  throw
}
finally {
  if (Test-Path $dump) {
    try { Remove-Item $dump -Force -ErrorAction Stop } catch { }
    if (Test-Path $dump) { Write-Warning "COULD NOT DELETE the decrypted dump $dump - delete it by hand now." }
  }
  if (-not $keep) {
    # -v also removes the container's anonymous data volume, which holds the restored production data.
    cmd /c "docker rm -f -v $container >nul 2>&1" | Out-Null
    Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue
  }
}
