# Bounded local daily inventory report runbook (2026-12-18)

Approved scope to be confirmed by owner at execution: private personal Windows PC, inspect only the already locally available report local-storage-inventory-20261218T200002Z.json (7,759,816 bytes). Do not trigger a new scan, hydrate the report from OneDrive, open referenced files or download source data. If not already available locally, stop; no fallback to another report or drive. The report's observed catalogue length is not supplier attestation. User may choose to confirm by running the exact command below; no assistant execution or authorization of other data operations.

Reader from merged commit 536fc56db124d9134db30cfb18a27ab870625a78, Git blob f7d873657e5f48823aec5e707f4aa26fca8b9122, SHA-256 f365977ab8e0f436dba4eb68cf3c8e150acb88d479e5313d7cb2a53da2872d91. Hosted 309/309 tests green; exact fetched source matches local file by Git blob and SHA, inert preflight exit 2 with confirmation_required in isolated Python 3.12.16 on Linux. Actual Windows run and report contents not verified. Local availability checks are conservative best effort, not an adversarial filesystem or OS network isolation guarantee. Confirm the report is marked available locally in the personal OneDrive Explorer before executing; if cloud-only or uncertain, stop rather than forcing hydration. No employer/organizational OneDrive fallback. If local personal root differs, confirm the exact existing report location privately before changing the path.

Only the single pinned public repository script is downloaded, not a supplier dataset. No package install. Use existing Python 3.12, isolated mode and no site packages or bytecode writes. Staging parent and ancestors must be fixed drive directories without reparse points; if unsuitable stop. The script remains in the unique private local staging folder for review. Do not copy raw reports or private paths to GitHub or chat.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $OneDrive = $env:OneDriveConsumer
    if ([string]::IsNullOrWhiteSpace($OneDrive)) {
        $OneDrive = Join-Path $env:USERPROFILE 'OneDrive'
    }
    $Report = Join-Path $OneDrive 'Skogskoll\_inventory\local-storage-inventory-20261218T200002Z.json'
    $File = Get-Item -LiteralPath $Report -Force
    if ($File.PSIsContainer -or $File.Length -ne 7759816) {
        throw 'Report size/type mismatch; stop'
    }
    if (([long]$File.Attributes -band 0x441000) -ne 0) {
        throw 'Report offline or recall-required; stop, do not hydrate'
    }
    if ([System.IO.DriveInfo]::new($File.Directory.Root.FullName).DriveType -ne [System.IO.DriveType]::Fixed) {
        throw 'Report not on fixed local drive; stop'
    }
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3,12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }

    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    $Dir = Get-Item -LiteralPath $Parent -Force
    if ([System.IO.DriveInfo]::new($Dir.Root.FullName).DriveType -ne [System.IO.DriveType]::Fixed) {
        throw 'Staging parent not on fixed local drive; stop'
    }
    while ($null -ne $Dir) {
        if (-not $Dir.PSIsContainer -or ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Unexpected staging ancestor; stop'
        }
        $Dir = $Dir.Parent
    }
    $Code = Join-Path $Parent ('LaserReport-code-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Code | Out-Null
    $Script = Join-Path $Code 'sentinel_reference_laser_inventory_report.py'
    $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/536fc56db124d9134db30cfb18a27ab870625a78/scripts/sentinel_reference_laser_inventory_report.py'
    $Pin = 'f365977ab8e0f436dba4eb68cf3c8e150acb88d479e5313d7cb2a53da2872d91'
    Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri $Uri -OutFile $Script
    if ((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash -ne $Pin) {
        throw 'Code SHA-256 mismatch; stop'
    }
    $Preflight = & py -3.12 -I -S -B $Script
    $PreflightExit = $LASTEXITCODE
    $Check = $Preflight | ConvertFrom-Json
    if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
        $Check.reason -ne 'confirmation_required') {
        throw 'Unexpected inert preflight; stop'
    }
    Write-Host 'SHA-256 and inert preflight verified.'
    & py -3.12 -I -S -B $Script --confirm-local-inventory-report-only $Report
    if ($LASTEXITCODE -ne 0) { throw 'Inventory report review blocked; do not bypass' }
}
```

Return only the final JSON line (or fixed stop reason without paths). Expected status laser_inventory_report_census_complete; actual_source_presence_verified, actual_historical_coverage_verified, actual_reference_verified and model_evaluation_authorized remain false. lexical_match_rows may overlap and may include false positives. A zero count is not evidence that local geodata do not exist; a complete report describes only its recorded scan scope and past time. If plausible candidates are reported, next privately inspect only bounded matching filenames/metadata and separately authorize any original byte read. If missing or inconclusive, consider separate approval of metadata-only service probe preparation; no actual supplier service request yet. Fixed 5+5, 2022–2025, 60/360 and all native/XML/F03/F04/Norrbotten/Satmosaik holds remain unchanged.
