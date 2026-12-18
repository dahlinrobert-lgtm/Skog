# Completed-harvest backup: bounded local candidate root-type census (2026-12-18)

PR #1717 merged at `62e7cf0276d09ae25b1c455bba268b885c8aca17`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338427548), job 155284268456 log verified 229/229 tests (nine new); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338427681) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50338427509) succeeded. All fourteen exact merged scripts fetched, Git blob identities and SHA-256 verified; inert preflight in isolated Linux Python 3.12.16 returned confirmation_required, exit 2. Windows actual review not performed.

Reuse exact hydrated private ZIP on trusted fixed local drive, not synced or online placeholder. Owner must explicitly approve temporary private extraction and read-only root-type census and run personally. At least 10 GiB available on archive volume. No new packages, source data downloads or credentials, only fourteen small GitHub scripts. Original/archive and temporary member hashes rechecked; one temporary member, read-only SQLite with 600s/50M VM statement caps (not whole-run deadline). Cleanup on ordinary completion/failure; abrupt interruption can leave temp directory. Project at most 49 bytes plus type/length for only exact 2,677 written-window candidates; no full geometry output and no coordinates/IDs/individual dates/unknown root codes output. 64 MiB declared blob cap. Do not bypass a block.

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

    $Code = Join-Path $env:LOCALAPPDATA ('Skogssikt\CompletedHarvest-root-types-code-' + [guid]::NewGuid().ToString('N'))
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/62e7cf0276d09ae25b1c455bba268b885c8aca17/scripts/'
    $Pins = [ordered]@{
        'sentinel_reference_completed_backup_candidate_root_types.py' = 'e7991f322b756bfc61469b94ac5e53521e6ac24f883cde5912949513cdac1a4f'
        'sentinel_reference_completed_backup_candidate_geometry_prefix.py' = '7c8b1650e43d106e4fe243ad2164dae2cfe54adefe1a05de9219b12c53884d29'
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
        $Runner = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_module('scripts.sentinel_reference_completed_backup_candidate_root_types',run_name='__main__')"
        $Preflight = & py -3.12 -I -S -B -c $Runner
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or $Check.reason -ne 'confirmation_required') {
            throw 'Unexpected offline preflight; stop'
        }
        Write-Host 'SHA-256 and inert preflight verified.'
        & py -3.12 -I -S -B -c $Runner --confirm-local-completed-backup-candidate-root-types $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Candidate root-type census blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Expected final `completed_backup_candidate_root_type_census_complete` with `root_type_census_verified=true`, `prior_geometry_prefix_census_reconciled=true`, `written_anchor_census_reconciled=true`, `national_rows_read=1385498`, `candidate_rows_read=2677`, `geometry_header_issue_rows=1027`, exact prior per-municipality counts and max blob sizes, `geometry_values_read="prefix_only"`, `full_wkb_decoded=false`, `geometry_verified=false`, `schema_conformance_verified=false`, `topology_verified=false`, `temporary_cleanup_complete=true` and matching pins. Inspect fixed `root_type_categories_by_municipality` counts: 635/1015 prior_polygon_prefix_pass, 393/634 remaining split by actual root types; other_prefix_issue zero. MultiPolygon is a hypothesis, not a result. Classification of any type never authorizes repair, exclusion, selection or schema acceptance. Share only final aggregate JSON or fixed failure reason. Then review supported polygon/multipolygon full WKB structure path, separately scoped geographic inputs, control frame and topology under existing holds. F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and Satmosaik QA unchanged. No supplier requests, imagery, Azure, evaluation, publication or actual selection.
