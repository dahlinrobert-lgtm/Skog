# Completed-harvest backup: bounded local date-source census (2026-12-18)

PR #1697 merged at `14d342ce7dea36c305aad3cb7059bc2856991d99`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328865199), job 155250916940 log verified 203/203 tests (nine new); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328865251) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50328865276) success. All nine scripts fetched from exact merge, Git blob identities and SHA-256 verified; inert preflight in isolated Linux Python 3.12.16 returned confirmation_required, exit 2. Windows actual review not performed.

Reuse exact hydrated private ZIP on trusted fixed local drive, not synced or online placeholder. Owner must explicitly approve temporary private extraction and read-only attribute/source scan and run personally. At least 10 GiB available on archive volume. No new packages, source data downloads or credentials; only nine small GitHub scripts. Original/archive and temporary member hashes rechecked; one temporary member, read-only SQLite with 600s/50M VM step statement caps (not whole-run deadline). Cleanup on ordinary completion/failure; abrupt interruption can leave temp directory. Exact codes 2580 and 2582 only for date and source projection, no individual dates, unknown labels, geometry or identifiers output. Do not bypass a block.

**Copy only the PowerShell code inside the following code block (use its Copy button). Do not copy the Markdown fences or the explanatory text below into PowerShell.**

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

    $Code = Join-Path $env:LOCALAPPDATA ('Skogssikt\CompletedHarvest-date-source-code-' + [guid]::NewGuid().ToString('N'))
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/14d342ce7dea36c305aad3cb7059bc2856991d99/scripts/'
    $Pins = [ordered]@{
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
        $Runner = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_module('scripts.sentinel_reference_completed_backup_date_source',run_name='__main__')"
        $Preflight = & py -3.12 -I -S -B -c $Runner
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or $Check.reason -ne 'confirmation_required') {
            throw 'Unexpected offline preflight; stop'
        }
        Write-Host 'SHA-256 and inert preflight verified.'
        & py -3.12 -I -S -B -c $Runner --confirm-local-completed-backup-date-source $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Date-source census blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Expected final `completed_backup_date_source_census_complete` with `date_source_census_verified=true`, `attribute_census_reconciled=true`, `national_rows_read=1385498`, `feature_rows_read=1385498`, 6,535/10,200 target counts, `geometry_values_read=false`, `temporary_cleanup_complete=true` and matching hashes. Verify every fixed source category cross-tab sums to each prior written-year bucket and missing-date bucket (6/1); no raw strings for other_text. Counters do not decide actual change onset, source independence, timezone, maturity or geographic containment. Share only final sanitized JSON or fixed failure reason. Then separately review temporal interpretation/maturity, study mask/control frame and dependency groups before freezing real selection. No imagery, source API calls, native runtime changes, Azure or evaluation/customer approval. All other holds unchanged.
