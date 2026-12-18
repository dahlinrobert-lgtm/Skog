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

    function Assert-DirectoryChain([string]$Path) {
        for ($Depth = 0; $Depth -lt 24; $Depth++) {
            $Dir = Get-Item -LiteralPath $Path -Force
            if ($Dir -isnot [System.IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw 'Unexpected staging ancestor; stop'
            }
            if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -ne [System.IO.DriveType]::Fixed) {
                throw 'Non-fixed staging ancestor; stop'
            }
            $Ancestor = $Dir.Parent
            if ($null -eq $Ancestor) { return }
            $Path = $Ancestor.FullName
        }
        throw 'Staging directory depth limit; stop'
    }
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    Assert-DirectoryChain $Parent
    $Code = Join-Path $Parent ('LaserReport-code-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Code | Out-Null
    Assert-DirectoryChain $Code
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


## 2026-12-18 – Owner run stopped at staging ancestor guard; narrow provider re-read correction

PR [#1762](https://github.com/dahlinrobert-lgtm/Skog/pull/1762) merged at `47e5e8b8de2c8c7ec1941d965a53d3199069c2ba`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50391375364) success. Owner PowerShell transcript reports `Unexpected staging ancestor; stop` before unique Code directory creation, Invoke-WebRequest, script SHA check, inert script preflight or report content read. Earlier report length/type, offline/recall and fixed-drive gates and basic Python 3.12 version preflight reached without a reported failure. No sanitized report JSON or new source evidence; precise failing level and native attributes not observed in this run.

Relevant cross-track evidence from [F1R A4 staging correction](SKOGSSIKT_F1R_A4_OWNER_SOURCE_STAGING_20261218.md) / [#1758](https://github.com/dahlinrobert-lgtm/Skog/pull/1758): prior owner metadata census of three directory chains, including staging parent, recorded 17/17 provider_container, DirectoryInfo and fixed-drive true, reparse false, with 14/14 non-null raw DirectoryInfo.Parent objects missing PSIsContainer. The old satellite block likewise assigned raw Parent to Dir and tested the provider-specific property at the next iteration. This is strong evidence for the same false stop, not proof of the exact ancestor or current path state; true reparse/type/drive failures must still stop. Correct [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) to re-fetch each ancestor with Get-Item -LiteralPath using Parent.FullName only as next path, check DirectoryInfo + PSIsContainer + fixed drive + no reparse each level, cap 24 levels fail closed. Recheck new staging directory chain before downloading. Original merged reader commit, SHA, report filename/size, offline attribute mask, private personal OneDrive path, isolation and no-redirection download restrictions retained. No bypass or weakening. Prior failed block retained in Git history, corrected executable block is current. No PowerShell runtime in assistant environment; narrow syntax/control-flow comparison to prior documented correction only, not Windows execution verification. No change to reader or tests (309/309 prior CI). New documentation PR CI pending.

Next after green CI and owner confirmation: use corrected full runbook once on private Windows; continue only if all actual guards pass. Return final sanitized JSON or fixed stop reason without paths. If true path failure, HOLD and inspect target metadata, not bypass. No new inventory scan, report hydration, data download, original byte read, supplier API, package install, native/XML, Azure, real selection, imagery or evaluation in this turn. Existing scope and all F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent labels.


## 2026-12-18 – Owner-reported successful census and candidate-only follow-up

Owner transcript: SHA-256 and inert preflight verified, status laser_inventory_report_census_complete, complete/discovery_complete=true, 14,548 rows; laser_general=5, scan_date=3, tree_height=0, volume=87; referenced_files_opened=0, network_requests=0 and all actual-source/historical/reference/evaluation flags false. This is owner-reported execution evidence, not independently captured report bytes or current source presence.

New optional candidate-metadata mode (script commit `c4803044c9e5f9e9bb339c6cdea6256b9396a43f`, Git blob `87a8ed57ea4e22d5c04898bdbd75b0163eb22099`, SHA-256 `6a8e91e61d92a44edd00e107676c468ddff8d830c3ab51fe1003169973be8990`) uses the same fixed report length/name and bounded reader. Requires previous complete counts to reconcile exactly; counts unique matching report rows (not distinct physical files), filename vs path-only matches, and fixed suffix groups; per-category suffix totals may overlap. No names, paths, source bytes or timestamps printed; suffix is only a lexical hint, not content, provenance or coverage. This does not establish exact report byte continuity (no prior report digest). 13/13 targeted Python 3.12.16 tests passed locally, 6 new; full hosted suite pending, minimum 315. Existing confirmation flag behavior retained.

**Do not run before PR merge and successful reference CI (315+ tests).** Once verified, owner may separately execute the following exact pinned block on the private Windows PC, only if the same report is already locally available. Same personal OneDrive/staging checks, no new inventory, no source path access or provider requests; one code download. Stop on any failure.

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

    function Assert-DirectoryChain([string]$Path) {
        for ($Depth = 0; $Depth -lt 24; $Depth++) {
            $Dir = Get-Item -LiteralPath $Path -Force
            if ($Dir -isnot [System.IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw 'Unexpected staging ancestor; stop'
            }
            if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -ne [System.IO.DriveType]::Fixed) {
                throw 'Non-fixed staging ancestor; stop'
            }
            $Ancestor = $Dir.Parent
            if ($null -eq $Ancestor) { return }
            $Path = $Ancestor.FullName
        }
        throw 'Staging directory depth limit; stop'
    }
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    Assert-DirectoryChain $Parent
    $Code = Join-Path $Parent ('LaserReport-code-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Code | Out-Null
    Assert-DirectoryChain $Code
    $Script = Join-Path $Code 'sentinel_reference_laser_inventory_report.py'
    $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/c4803044c9e5f9e9bb339c6cdea6256b9396a43f/scripts/sentinel_reference_laser_inventory_report.py'
    $Pin = '6a8e91e61d92a44edd00e107676c468ddff8d830c3ab51fe1003169973be8990'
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
    & py -3.12 -I -S -B $Script --confirm-local-laser-candidate-metadata-only $Report
    if ($LASTEXITCODE -ne 0) { throw 'Inventory report review blocked; do not bypass' }
}
```

Return only the final aggregate JSON or fixed stop reason without paths. Expected status laser_inventory_candidate_metadata_census_complete. Review fixed suffix and category counts to decide whether a private, bounded filename/record metadata check is useful. If only report/document/path-only hints or otherwise inconclusive, seek separate approval for preparing the two-root supplier metadata probe, not running it. No actual original byte read, hydration, imagery, AOI, packages, Azure, real selection or evaluation authorized. All prior holds and fixed dates/5+5 unchanged.


## 2026-12-18 – Candidate metadata review CI verified; owner-local execution ready

PR [#1775](https://github.com/dahlinrobert-lgtm/Skog/pull/1775) merged at `9a96db8fc9a1c3f1f86e324d52d3d8929565d14a`, exact PR head `39d48a871817989baf215579b8e6c005734dc061`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398418331), job 155494263474: successful exact PR merge checkout guard; log reports 315/315 OK, including all six new candidate tests. [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398418334) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398418335) successful. Main reader and the immutable script commit specified in the [runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) re-read via GitHub: identical text and Git blob `87a8ed57ea4e22d5c04898bdbd75b0163eb22099`; previously verified SHA-256 pin unchanged. No new code change or full local rerun this turn.

Next: owner may execute the **candidate-only follow-up PowerShell block** in the runbook on private Windows, with explicit confirmation flag and guards, only if the existing personal OneDrive report remains locally available. Return aggregate JSON only or fixed stop reason without paths. Do not use the older census-only block. No need for a new scan or supplier request. Actual candidate run not yet performed; original data presence, fitness, historical coverage and real independent labels remain unverified (0/0). If plausible suffix hints, privately review selected recorded metadata; if inconclusive separately seek approval for preparing the two-root metadata probe (not live execution). No actual source read, hydration, imagery, package install, native/XML, Azure, real selection or evaluation authorized. Existing fixed 5+5, 2022–2025, 60/360 and all F03/F04/Norrbotten/Satmosaik holds unchanged. Documentation-only update.


## 2026-12-18 – Owner candidate classification completed; private five-record review staged

PR [#1777](https://github.com/dahlinrobert-lgtm/Skog/pull/1777) merged at `11f114bc8c3ef0a6ab0eae0c80100877a4e2a896`. Owner transcript confirms SHA-256/inert preflight and `laser_inventory_candidate_metadata_census_complete`: complete discovery, 14,548 rows, prior lexical counts 5 laser/3 scan-date/0 tree-height/87 volume reconciled. Exactly five distinct matching report rows (not physical files): one archive path-only, one structured/text path-only, three other suffix filename matches. Scan-date overlaps archive, text and one other row; laser_general matches all five. No raster/point-cloud, vector/database or image/document suffix hits. Zero reader network calls and referenced file opens; actual source presence, coverage, reference eligibility and evaluation authorization false. This is owner-reported aggregate evidence, not independent report byte identity or source fitness evidence.

Next narrow step: private owner-only review of the five existing recorded relative paths and sizes, not their source files. New explicit `--confirm-private-laser-record-review-only` mode revalidates exact prior complete census and both suffix matrices before displaying C1–C5 in report order; rejects rooted/traversal/control-character relative paths and invalid recorded sizes. No filesystem resolution of those paths, original opens, source hashes, extraction or network. Output contains private relative paths and recorded sizes; **never paste or upload that JSON**, only return C1–C5 classifications (possible tree-height backup / possible scan-date metadata / unrelated / unsure). IDs are report-order labels, not durable source identities. Name/size hints only, no byte continuity proof or actual availability. Existing aggregate modes unchanged. 19/19 targeted Python 3.12.16 tests pass (6 new); full hosted CI pending, minimum 321. New script commit `a28ae27a12b07fcb8983fdecbb071a538fb03220`, blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, SHA-256 `4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b`.

After merge and green reference CI, use the new private-only block in the [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) on personal Windows with the same locally available report. If no plausible candidates remain, seek separate approval for preparing two-root supplier metadata probe, not running it. No original data byte access, hydration, new scan, provider requests, AOI, packages, native/XML, imagery, Azure, real selection or evaluation authorized. Fixed 5+5, 2022–2025, 60/360 and all F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent labels.


**PRIVATE LOCAL ONLY — run only after merge and green reference CI. Do not copy the resulting JSON, paths, screen capture or recorded sizes into any chat or GitHub.** Review the five entries on your own screen without opening any source file. Return only C1–C5 classifications using the four choices above, or a fixed stop reason without paths. Do not retry with a different report or bypass a guard. No new approval for source-file access.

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

    function Assert-DirectoryChain([string]$Path) {
        for ($Depth = 0; $Depth -lt 24; $Depth++) {
            $Dir = Get-Item -LiteralPath $Path -Force
            if ($Dir -isnot [System.IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw 'Unexpected staging ancestor; stop'
            }
            if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -ne [System.IO.DriveType]::Fixed) {
                throw 'Non-fixed staging ancestor; stop'
            }
            $Ancestor = $Dir.Parent
            if ($null -eq $Ancestor) { return }
            $Path = $Ancestor.FullName
        }
        throw 'Staging directory depth limit; stop'
    }
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    Assert-DirectoryChain $Parent
    $Code = Join-Path $Parent ('LaserReport-code-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $Code | Out-Null
    Assert-DirectoryChain $Code
    $Script = Join-Path $Code 'sentinel_reference_laser_inventory_report.py'
    $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/a28ae27a12b07fcb8983fdecbb071a538fb03220/scripts/sentinel_reference_laser_inventory_report.py'
    $Pin = '4f67525ffe9553108f3bdc6b2946c7e7049fba28bb8b'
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
    Write-Host 'PRIVATE OUTPUT: do not copy, paste, screenshot or upload the JSON.'
    & py -3.12 -I -S -B $Script --confirm-private-laser-record-review-only $Report
    if ($LASTEXITCODE -ne 0) { throw 'Inventory report review blocked; do not bypass' }
}
```


## 2026-12-18 – Private five-record review CI verified; owner classification ready

PR [#1779](https://github.com/dahlinrobert-lgtm/Skog/pull/1779) merged at `15927f69ea6fda4159403460b403ffc3ce196edd`, exact head `91a559cb98e8cc22798117656c9ff34b4c6eda99`. [Reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400687420), job 155502064785, exact PR merge checkout guard passed, log confirms 321/321 OK including all six private-review cases. [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400687374) and [snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400687351) successful. Main reader and pinned script commit `a28ae27a12b07fcb8983fdecbb071a538fb03220` re-read: identical text, blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, prior SHA-256 pin unchanged. No new code or local test rerun this turn.

Next: owner may execute the last **PRIVATE LOCAL ONLY** PowerShell block in [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md), private Windows only, existing locally available report only. Review recorded hints for C1–C5 privately and return only IDs and classifications (possible tree-height backup / possible scan-date metadata / unrelated / unsure); do not paste raw JSON, paths, sizes or screenshots. Actual private review not yet performed; no source files opened or verified, no new supplier requests or hydration and no authority change. If no plausible candidates remain, seek separate approval to prepare exact two-root service metadata probe, not run it. Fixed 5+5, 2022–2025, 60/360 and all source rights, custody, native/XML, F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible actual independent labels. Documentation-only update.


## 2026-12-18 – Private review halted at code SHA-256 guard

PR [#1782](https://github.com/dahlinrobert-lgtm/Skog/pull/1782) merged at `2201178a3fcd60a7608dd1d7383849c145750b02`. Owner transcript reports `Code SHA-256 mismatch; stop` after code fetch, before inert preflight or private report review. No C1–C5 output or classification received; no reported original-source read. Owner needs clearer instructions: review only the five recorded path/size hints on private screen, classify possible tree-height / possible scan-date metadata / unrelated / unsure; no source opens or private raw JSON sharing.

Independently fetched exact immutable script bytes using GitHub contents base64, decoded locally and recalculated SHA-256 and Git blob (not text-normalized): 9,493 bytes, 193 LF and zero CRLF, SHA-256 `4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b`, blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, same main blob. Pin is correct for GitHub blob. Actual downloaded bytes/digest/transport discrepancy unknown; do not change the pin or execute the failed file.

Next: if last LaserReport-code staging folder is the failed run on private Windows, run bounded local code-only diagnostic in [owner runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) to return only byte length, SHA-256 and expected-match boolean. No report access, code execution, download, source access, hydration or new provider requests. If uncertain about newest folder, stop. Diagnose before any retry; private review remains pending. Documentation only, no code or test changes; prior 321/321 CI unchanged. All rights, custody, F03/F04, native/XML, Norrbotten/Satmosaik and real selection/evaluation holds unchanged.

**Code-only diagnostic.** Only if newest matching staging directory belongs to the failed download; otherwise stop. Does not read the inventory or execute the script. Return only final JSON containing code hash and size or fixed stop reason.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    function Assert-DirectoryChain([string]$Path) {
        for ($Depth = 0; $Depth -lt 24; $Depth++) {
            $Dir = Get-Item -LiteralPath $Path -Force
            if ($Dir -isnot [System.IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw 'Unexpected staging ancestor; stop'
            }
            if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed staging ancestor; stop' }
            if ($null -eq $Dir.Parent) { return }
            $Path = $Dir.Parent.FullName
        }
        throw 'Staging directory depth limit; stop'
    }
    Assert-DirectoryChain $Parent
    $Dirs = @(Get-ChildItem -LiteralPath $Parent -Directory -Filter 'LaserReport-code-*' |
        Where-Object { $_.Name -match '^LaserReport-code-[0-9a-f]{32}$' } |
        Sort-Object CreationTimeUtc -Descending | Select-Object -First 2)
    if ($Dirs.Count -eq 0 -or ($Dirs.Count -gt 1 -and $Dirs[0].CreationTimeUtc -eq $Dirs[1].CreationTimeUtc)) {
        throw 'Staging folder unavailable or ambiguous; stop'
    }
    Assert-DirectoryChain $Dirs[0].FullName
    $Script = Join-Path $Dirs[0].FullName 'sentinel_reference_laser_inventory_report.py'
    $File = Get-Item -LiteralPath $Script -Force
    if ($File -isnot [System.IO.FileInfo] -or $File.Length -gt 65536 -or
        ($File.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        ([long]$File.Attributes -band 0x441000) -ne 0) {
        throw 'Unexpected script metadata; stop'
    }
    $Hash = (Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash.ToLowerInvariant()
    [ordered]@{
        code_bytes = $File.Length
        code_sha256 = $Hash
        matches_expected = ($Hash -eq '4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b')
    } | ConvertTo-Json -Compress
}
```


## 2026-12-18 – Local staged reader digest matches; private no-download retry prepared

PR [#1786](https://github.com/dahlinrobert-lgtm/Skog/pull/1786) merged at `10dd782630d5a8fc7003e6161848b5638ccc379d`. Owner's local diagnostic completed: code_bytes=9493, SHA-256 `4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b`, matches_expected=true. These match independently verified GitHub blob `bf1608fe06c4fbd251cdf213825e50a354f81aba`, still on main. The selected local staged file is reported matching; original stop's cause remains unknown, and identity of failed download over time is not proven. Do not weaken pins or infer a cause.

Next: reuse the existing latest matching private staging directory only if owner confirms it is the one just diagnosed; recheck fixed-drive/no-reparse staging chain, exact 9493 bytes, SHA-256, local report availability/size, isolated Python 3.12 and inert preflight, then re-hash before explicit private review. No new download. [Updated runbook](SENTINEL_LOCAL_LASER_INVENTORY_REPORT_RUNBOOK_2026-12-18.md) formats five private entries as a local list instead of raw JSON; return only C1–C5 classification (possible tree-height backup / possible scan-date metadata / unrelated / unsure) or fixed stop reason without paths. Do not copy paths, recorded sizes, JSON or screenshots. No actual private review yet; diagnostic read code only, no report or original data access. PowerShell retry has not been run on Windows. Prior 321/321 CI unchanged; no implementation change. No source requests, hydration, package install, native/XML, AOI, Azure, real evaluation or publication authorized; all F03/F04/Norrbotten/Satmosaik, rights and custody holds unchanged.

**Private Windows, no-download retry.** Run only if newest matching staging directory is the one just diagnosed and report already locally available. Read the five entries on your screen only. Return only C1–C5 classifications, or fixed stop reason without paths. No source-file opening.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    function Assert-DirectoryChain([string]$Path) {
        for ($Depth = 0; $Depth -lt 24; $Depth++) {
            $Dir = Get-Item -LiteralPath $Path -Force
            if ($Dir -isnot [System.IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw 'Unexpected staging ancestor; stop'
            }
            if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed staging ancestor; stop' }
            if ($null -eq $Dir.Parent) { return }
            $Path = $Dir.Parent.FullName
        }
        throw 'Staging directory depth limit; stop'
    }
    Assert-DirectoryChain $Parent
    $Dirs = @(Get-ChildItem -LiteralPath $Parent -Directory -Filter 'LaserReport-code-*' |
        Where-Object { $_.Name -match '^LaserReport-code-[0-9a-f]{32}$' } |
        Sort-Object CreationTimeUtc -Descending | Select-Object -First 2)
    if ($Dirs.Count -eq 0 -or ($Dirs.Count -gt 1 -and $Dirs[0].CreationTimeUtc -eq $Dirs[1].CreationTimeUtc)) {
        throw 'Staging folder unavailable or ambiguous; stop'
    }
    Assert-DirectoryChain $Dirs[0].FullName
    $Script = Join-Path $Dirs[0].FullName 'sentinel_reference_laser_inventory_report.py'
    $File = Get-Item -LiteralPath $Script -Force
    if ($File -isnot [System.IO.FileInfo] -or $File.Length -gt 65536 -or
        ($File.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        ([long]$File.Attributes -band 0x441000) -ne 0) {
        throw 'Unexpected script metadata; stop'
    }
    $Hash = (Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($File.Length -ne 9493 -or $Hash -ne '4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b') { throw 'Code SHA-256 or length mismatch; stop' }

    $OneDrive = $env:OneDriveConsumer
    if ([string]::IsNullOrWhiteSpace($OneDrive)) { $OneDrive = Join-Path $env:USERPROFILE 'OneDrive' }
    $Report = Join-Path $OneDrive 'Skogskoll\_inventory\local-storage-inventory-20261218T200002Z.json'
    $ReportFile = Get-Item -LiteralPath $Report -Force
    if ($ReportFile -isnot [System.IO.FileInfo] -or $ReportFile.Length -ne 7759816 -or
        ([long]$ReportFile.Attributes -band 0x441000) -ne 0) { throw 'Report unavailable locally or length/type mismatch; stop' }
    if ([System.IO.DriveInfo]::new($ReportFile.Directory.Root.FullName).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Report not on fixed local drive; stop' }
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3,12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }
    $Preflight = & py -3.12 -I -S -B $Script
    $PreflightExit = $LASTEXITCODE
    $Check = $Preflight | ConvertFrom-Json
    if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
        $Check.reason -ne 'confirmation_required') { throw 'Unexpected inert preflight; stop' }
    if ((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash -ne '4f67525ffe9553108f3bdc6b2946c7d3e758fff028f1a5f9c7e7049fba28bb8b') { throw 'Code SHA-256 mismatch; stop' }

    $PrivateJson = & py -3.12 -I -S -B $Script --confirm-private-laser-record-review-only $Report
    if ($LASTEXITCODE -ne 0) { throw 'Private inventory review blocked; do not bypass' }
    try { $Result = $PrivateJson | ConvertFrom-Json } catch { throw 'Private result invalid; stop' }
    if ($Result.status -ne 'laser_private_record_review_complete' -or
        $Result.referenced_files_opened -ne 0 -or $Result.network_requests -ne 0 -or
        @($Result.private_local_only_do_not_share).Count -ne 5) { throw 'Unexpected private result; stop' }
    Write-Host 'PRIVATE: read only on your screen. Do not copy paths, sizes, or screenshots.'
    $Result.private_local_only_do_not_share | Format-List candidate,recorded_relative_path,recorded_size_bytes,lexical_categories
}
```


## 2026-12-18 – Owner private review completed; existing laser scan metadata baseline identified

PR [#1788](https://github.com/dahlinrobert-lgtm/Skog/pull/1788) encountered an AI_HANDOVER merge conflict when unrelated project-management documentation was appended to main. Replacement branch from current main preserves all existing main text plus the exact four append-only changes from #1788 and this evidence; no force-update, no deletion of previous branch. Owner reported successful no-download retry after hash/preflight/result guards; five private report entries displayed. Classification: C1–C3 unrelated Git reflog records, C4 pointer to possible scan-date metadata, C5 archived scan metadata candidate. No confirmed historical tree-height raster. No private local paths, private recorded sizes or raw local output carried into repository.

Independently read existing public repo [laser metadata pointer](../data/skogsstyrelsen/laser_scan_metadata/latest.json) on main, blob `bd597a19de01c93c1bd5dc2bd2c37f8bbedc3ef7`. Matches the recorded C4/C5 filenames and established metadata baseline in [#673](https://github.com/dahlinrobert-lgtm/Skog/pull/673): 146,637 features, checked 2026-11-26, canonical content SHA-256 `53946c72a00f21ed7e638203e07898c41622478a00dc55e43eea4481146f95b9`, initial_baseline, no earlier snapshot. This is scan-area metadata, not tree-height raster or independent label. Filename match does not prove local file byte identity, physical presence, AOI acquisition dates or time coverage. No gzip contents fetched/opened this turn; no new source requests, local original bytes, imagery, actual selection or evaluation. Prior 321/321 reference CI, fixed 5+5, 2022–2025, 60/360 and all rights/custody/native/XML/F03/F04/Norrbotten/Satmosaik holds unchanged. 0/0 eligible real independent labels.

Next: inventory-report/private review branch complete; avoid redundant downloading of already documented metadata. Identify historic tree-height/scan-date feasibility using separate approval to prepare the previously scoped exact two-root service metadata probe (not live execution), since no suitable tree-height archive was identified. Existing scan-area snapshot may be considered later for separately authorized bounded schema/date review; do not infer historical availability from the baseline. No further local candidate review required at present. Documentation-only; no new code/tests.
