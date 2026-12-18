# Completed-harvest backup: bounded local attribute census (2026-12-18)

PR #1690 merged at `9ee18de01dcaf78a28d7073ac376a594f5bdb4e3`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50325713030), job 155239927192 verified 194/194 tests (11 new); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50325712893) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50325712646) succeeded. Exact eight Git blob identities and SHA-256 pins verified; inert preflight exercised locally with Python 3.12.16 on Linux, not Windows.

Use existing hydrated private local ZIP on a trusted fixed drive, not a synced folder or placeholder. Owner must approve temporary private extraction and read-only attribute scan and run command personally. At least 10 GiB free on archive volume. No new packages or source data downloads; eight small scripts from GitHub only. Exact original and GPKG member identities rechecked, one member temporary copy, read-only schema/attribute census and cleanup. Ordinary completion/failure cleans up; abrupt interruption can leave temporary directory. Scans Kommunnr nationally, Avvdatum only for exact codes 2580 and 2582; no geometry values, identifiers, date-source values or individual dates output. 600s query deadline and 50M VM step cap (not a whole-run deadline). Exact national denominator 1,385,498 expected from prior same-backup evidence. If blocked report fixed reason, do not bypass.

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

    $Code = Join-Path $env:LOCALAPPDATA ('Skogssikt\CompletedHarvest-census-code-' + [guid]::NewGuid().ToString('N'))
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/9ee18de01dcaf78a28d7073ac376a594f5bdb4e3/scripts/'
    $Pins = [ordered]@{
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
        $Runner = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_module('scripts.sentinel_reference_completed_backup_census',run_name='__main__')"
        $Preflight = & py -3.12 -I -S -B -c $Runner
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or $Check.reason -ne 'confirmation_required') {
            throw 'Unexpected offline preflight; stop'
        }
        Write-Host 'SHA-256 and inert preflight verified.'
        & py -3.12 -I -S -B -c $Runner --confirm-local-completed-backup-census $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Attribute census blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Expected final `completed_backup_attribute_census_complete` with `attribute_census_verified=true`, `national_rows_read=1385498`, `feature_rows_read=1385498`, `geometry_values_read=false`, `temporary_cleanup_complete=true`, source preserved and hashes matching. Reconcile sum of both municipality counts and other/missing/malformed municipality counts to national denominator, and per-target date-kind counts to municipality counts. Stored-year bins count only parseable ISO values; no timezone conversion, actual harvest truth, maturity or geographic containment implied. Share final JSON and any fixed failure reason only; no raw file, paths, credentials. Next review aggregate, then separately prepare date-source semantics review and frozen study/control frame. Existing native/runtime, imagery, Azure, model and publication holds unchanged.
