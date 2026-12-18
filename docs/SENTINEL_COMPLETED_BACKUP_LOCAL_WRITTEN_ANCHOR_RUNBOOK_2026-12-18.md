# Completed-harvest backup: bounded local written-calendar window census (2026-12-18)

PR #1702 merged at `1a92c547b23da956cdef1f20cd6e675ff8a83dce`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331687491), job 155260716391 log verified 211/211 tests (eight new); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331687505) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50331687513) succeeded. All twelve exact merged files fetched, Git blob identities and SHA-256 verified, inert preflight in isolated Linux Python 3.12.16 returned confirmation_required, exit 2. Windows actual review not performed.

Reuse exact hydrated private ZIP on trusted fixed local drive, not synced or online placeholder. Owner must explicitly approve temporary private extraction and read-only written-calendar aggregate scan and run personally. At least 10 GiB available on archive volume. No new packages, source data downloads or credentials, only twelve small GitHub scripts. Original/archive and temporary member hashes rechecked; one temporary member, read-only SQLite with 600s/50M VM statement caps (not whole-run deadline). Cleanup on ordinary completion/failure; abrupt interruption can leave temp directory. Exact codes 2580 and 2582 only for date/source projection; no row identifiers, individual dates, unknown labels or geometry output. Do not bypass a block.

**Use the code block's Copy button; only copy the lines from & { through the final } into PowerShell. Do not paste the Markdown fences or prose after the block.**

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Zip = Join-Path $env:LOCALAPPDATA 'Skogssikt\CompletedHarvest-LuleaBoden\sksUtfordAvverk_gpkg.zip'
    $File = Get-Item -LiteralPath $Zip
    if ($File.PSIsContainer -or $File.Length -ne 2690834814) {
        throw 'Candidate size mismatch; stop'
    }
    $Drive = [System.IO.DriveInfo]::new($File.Directory.Root.FullName)
    if ($Drive.DriveType -ne [System.IO.DriveType]::Fixed -or $Drive.AvailableFreeSpace -lt 10GB) {
        throw 'Fixed local drive with at least 10 GiB available required; stop'
    }
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3, 12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }

    $Code = Join-Path $env:LOCALAPPDATA ('Skogssikt\CompletedHarvest-written-anchor-code-' + [guid]::NewGuid().ToString('N'))
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/1a92c547b23da956cdef1f20cd6e675ff8a83dce/scripts/'
    $Pins = [ordered]@{
        'sentinel_reference_completed_backup_written_anchor.py' = '1965e39279fa300986263f461b3c2c8ff7e188b87633810e5a52a774c19ca756'
        'sentinel_reference_coastal_pilot_scope.py' = '4404f6519fbae95f9daeb9cfc9d4669e478e05716a60d2a54ae55ff54b3f03b1'
        'sentinel_window_plan.py' = '5ba525308e535eb1ba7f75194a41d0272576f4a68eb81efb7b2d8a509728579e'
        'sentinel_reference_completed_backup_date_source.py' = '440632baf75784e087f8136fe41bfb38fef6702e149a6b12176745abb4727790'
        'sentinel_reference_completed_backup_census.py' = '502b18147a44a048f6eb1f3f0578c466e264123529a93bae9443df4b70af0918'
        'sentinel_reference_completed_backup_schema.py' = 'c17bc330836d4f348f1ca142e2f4b98efacef93629d4c3a3205b55996f23e580'
        'sentinel_reference_completed_backup_identity.py' = 'f563ba8fcb2f561fe33a99c65d85fe256aa183ecf35e9c815574206c95a2c60e'
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
        'topografi50_local_mark_schema.py' = '5e4269e0d0414cd8cd6eb9c28da948a8d3625e7f9f094ae8011ce9f79a239d74'
        'topografi50_local_mark_crc.py' = 'c89d769ae143458456bcf7ce7029b4a8fbc84cf866e65985d71c7087bac4e379'
    }
    foreach ($Name in $Pins.Keys) {
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri ($Base + $Name) -OutFile $Dest
        if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash -ne $Pins[$Name]) {
            throw "Code SHA-256 mismatch: $Name"
        }
    }

    Push-Location -LiteralPath $Code
    try {
        $Runner = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_module('scripts.sentinel_reference_completed_backup_written_anchor',run_name='__main__')"
        $Preflight = & py -3.12 -I -S -B -c $Runner
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or $Check.reason -ne 'confirmation_required') {
            throw 'Unexpected offline preflight; stop'
        }
        Write-Host 'SHA-256 and inert preflight verified.'
        & py -3.12 -I -S -B -c $Runner --confirm-local-completed-backup-written-anchor $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Written-anchor census blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Expected final `completed_backup_written_anchor_census_complete` with `written_anchor_census_verified=true`, `date_source_census_reconciled=true`, `national_rows_read=1385498`, `feature_rows_read=1385498`, 6,535/10,200 target counts, `geometry_values_read=false`, `temporary_cleanup_complete=true` and matching hashes. Check fixed year/source/status sums against previous date-source bins. Fixed as-of 2026-12-18, 60/360 day window end strictly before cutoff; 2025-12-22 latest written anchor, 2025-12-23 not mature. This is arithmetic on naive stored calendar values only, not UTC conversion, actual event date or event maturity, geographic coverage, source independence or eligibility. Share final JSON or fixed failure reason only. Then review temporal interpretation, coastal study mask/control forest frame and dependencies before freezing actual selection. No imagery, supplier calls, native runtime changes, Azure, evaluation or publication. All other holds unchanged.
