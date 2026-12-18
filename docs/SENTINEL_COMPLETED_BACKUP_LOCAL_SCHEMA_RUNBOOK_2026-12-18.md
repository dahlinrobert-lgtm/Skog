# Completed-harvest backup: bounded local GeoPackage schema census (2026-12-18)

PR #1685 merged at `487c6b7f8b0e307499976406ab780e69aae2b06c`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252475778), job 154990956929 verified 183/183 tests (8 new); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252475652) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50252475533) succeeded. Exact seven Git blob identities and SHA-256 pins verified; inert preflight exercised locally with Python 3.12.16 on Linux, not Windows.

Use the existing hydrated local original ZIP in the private trusted fixed-drive folder, not a synced folder or placeholder. No new source download. The owner must approve the temporary private extraction and run the command personally; verify at least 10 GiB free on the archive volume. The code bounds declared aggregate expansion to 8 GiB and requires an additional 2 GiB free above actual declared GPKG member size. It rechecks the exact archived SHA-256 before and after the single member copy, CRC and copy digest, then uses read-only SQLite metadata authorizer, no feature rows/geometry/date values read, no new packages. It removes the temporary copy on ordinary completion/failure; abrupt interruption may leave the private temporary directory. If anything blocks, report fixed reason, do not bypass.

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

    $Code = Join-Path $env:LOCALAPPDATA ('Skogssikt\CompletedHarvest-schema-code-' + [guid]::NewGuid().ToString('N'))
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/487c6b7f8b0e307499976406ab780e69aae2b06c/scripts/'
    $Pins = [ordered]@{
        'sentinel_reference_completed_backup_schema.py' = '22390d6dfee44addd92309835128e98b5013ce7127690f2f8a26963716306f33'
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
        $Runner = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_module('scripts.sentinel_reference_completed_backup_schema',run_name='__main__')"
        $Preflight = & py -3.12 -I -S -B -c $Runner
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or $Check.reason -ne 'confirmation_required') {
            throw 'Unexpected offline preflight; stop'
        }
        Write-Host 'SHA-256 and inert preflight verified.'
        & py -3.12 -I -S -B -c $Runner --confirm-local-completed-backup-schema $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Schema review blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Expected final `completed_backup_schema_census_complete` with `schema_census_verified=true`, `feature_rows_read=0`, `gpkg_member_crc_verified=true`, `temporary_cleanup_complete=true`, both archive reads matching and source preserved. The whole ZIP's CRC is NOT checked; the GeoPackage member is checked. No full integrity test, coverage, date semantics, geometry or reference eligibility established. Share final JSON and any fixed failure reason only. No raw file, paths, credentials. Next stage after reviewing the genuine schema: bounded aggregate municipality/date-type census with separately approved local execution, then reviewed spatial mask and independent control frame. All other holds unchanged.
