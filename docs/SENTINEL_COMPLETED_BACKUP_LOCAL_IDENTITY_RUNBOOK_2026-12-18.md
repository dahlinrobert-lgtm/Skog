# Completed-harvest backup: local exact-byte verification (2026-12-18)
 
PR #1678 merged at `673281879cfa0f233156a6b4b2a0a69852237285`. Reference synthetic CI [50181757944](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181757944), job 154756195068, verified 175/175 tests (8 new); [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181758015) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50181757975) success. Owner confirmed continuation. No actual archive inspected here.

Use only a private trusted Windows fixed local drive, not a synced folder or placeholder. Locate the previously downloaded completed-harvest ZIP. If needed, copy it manually from the existing backup to the folder below, preserve original, do not overwrite existing files, check sufficient free disk. Do not fetch Skogsstyrelsen data again. Do not substitute the planned-notification ZIP. The operator decides whether the copy is necessary.

```powershell
$Data = Join-Path $env:LOCALAPPDATA 'Skogssikt\CompletedHarvest-LuleaBoden'
New-Item -ItemType Directory -Path $Data -Force | Out-Null
explorer.exe $Data
```

Place the exact `sksUtfordAvverk_gpkg.zip` here. Once present, run the following in PowerShell. It downloads four small reviewed scripts only from GitHub at the merged commit; no geodata calls or downloads. All four hashes independently computed from exact Git blobs and verified against their Git object IDs; inert preflight exercised locally with Python 3.12 (Linux, not Windows). No new packages, extraction or database access. Reads the full local archive twice; no writes to the archive. Keep the script folder for possible review.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Zip = Join-Path $env:LOCALAPPDATA 'Skogssikt\CompletedHarvest-LuleaBoden\sksUtfordAvverk_gpkg.zip'
    $File = Get-Item -LiteralPath $Zip
    if ($File.PSIsContainer -or $File.Length -ne 2690834814) {
        throw 'Candidate size mismatch; stop'
    }
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3, 12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }

    $Code = Join-Path $env:LOCALAPPDATA ('Skogssikt\CompletedHarvest-code-' + [guid]::NewGuid().ToString('N'))
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/673281879cfa0f233156a6b4b2a0a69852237285/scripts/'
    $Pins = [ordered]@{
        'sentinel_reference_completed_backup_identity.py' = 'f563ba8fcb2f561fe33a99c65d85fe256aa183ecf35e9c815574206c95a2c60e'
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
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
        $Runner = "import sys,runpy; sys.path.insert(0,'.'); runpy.run_module('scripts.sentinel_reference_completed_backup_identity',run_name='__main__')"
        $Preflight = & py -3.12 -I -S -B -c $Runner
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or $Check.reason -ne 'confirmation_required') {
            throw 'Unexpected offline preflight; stop'
        }
        Write-Host 'SHA-256 and inert preflight verified.'
        & py -3.12 -I -S -B -c $Runner --confirm-local-completed-backup-identity $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Local identity check blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Expected final status `completed_backup_byte_identity_complete`; two reads equal, observed file identity stable, Windows deny write/delete sharing true. Share final JSON and any fixed failure reason only; do not publish paths, file contents or credentials. Failure remains blocked. This confirms equality with the previously observed backup bytes, not independent supplier authenticity, actual municipality coverage, reference eligibility or model readiness. Actual file availability and Windows execution remain unverified. Next only after the actual result: design separately bounded GPKG schema/date/municipality census with disk budget and environment approval. No native dependency changes, imagery, Azure, customer publication or model evaluation.
