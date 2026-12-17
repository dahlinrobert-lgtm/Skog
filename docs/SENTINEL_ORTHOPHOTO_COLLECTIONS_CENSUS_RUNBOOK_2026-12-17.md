# Ortofoto STAC – bounded collections census, one-request local owner run

### 2026-12-17 – Bounded collections census CI verified and local one-request run prepared

PR [#1668](https://github.com/dahlinrobert-lgtm/Skog/pull/1668) merged at `6f3bcdddfa9f76ff018e9c557151565e821c5114`. [Orthophoto offline fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50177367368), job 154740913456 log verified 30/30 OK; customer UI and snapshot checks also succeeded. Exact merged script and tests match PR head; SHA-256 `fee73b321bafa8f16018754d9fdaba1ad13aa360b7f91976448b1ce676855114`, independent local repeat 30/30 and actual inert census CLI (exit 2, confirmation_required, zero attempts). Owner responded “ok fortsätt med Nästa konkreta arbetssteg” to the specific separate one-request authenticated census proposal; treated as approval for exactly that local run and nothing broader. [Pinned census runbook](SENTINEL_ORTHOPHOTO_COLLECTIONS_CENSUS_RUNBOOK_2026-12-17.md) permits one fixed HTTPS GET /stac-bild/v1/collections on private Windows, 4096 collections only, 1 MiB body, 15 s worker, no retries, redirects, pagination, root/conformance repeat, query/search/items/assets/AOI, no raw strings/IDs. Original strict 256 ceiling unchanged. Hidden local credentials only; confirm suitable private EU/EEA environment and applicable terms. Previous two permissions consumed; new run is one-use and no repeat without review. Await sanitized JSON and exit code; no actual census result yet. Count reflects observed page, not entitlement or strict capability verification; if accepted, separately review product-specific mapping; if blocked, inspect fixed reason, do not widen automatically. Reference inventory 0/0 and all F03/F04, Expat/native, Norrbotten topology, national land-water and 3,747 Satmosaik QA holds unchanged. No source request by assistant, new packages, Azure, production or customer publication.

## Run once only

Prior [diagnostic runbook](SENTINEL_ORTHOPHOTO_COLLECTIONS_DIAGNOSTIC_RUNBOOK_2026-12-17.md) and original three-request sequence are historical and consumed. Use private Windows PC in suitable EU/EEA environment with applicable terms, no employer VPN/proxy. Credentials only in hidden local console; never share credentials, raw response, IDs or links. If interactive console unavailable, stop. Code download from GitHub is separate from the single authorized Lantmäteriet request. No new packages or execution-policy changes.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Code = Join-Path $env:LOCALAPPDATA (
        'Skogssikt\Ortofoto-STAC-Census-' + [guid]::NewGuid().ToString('N')
    )
    Get-Command py -ErrorAction Stop | Out-Null
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3, 12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }
    New-Item -ItemType Directory -Path $Code | Out-Null
    $Script = Join-Path $Code 'orthophoto_stac_capability_probe.py'
    $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/6f3bcdddfa9f76ff018e9c557151565e821c5114/scripts/orthophoto_stac_capability_probe.py'
    $Pin = 'fee73b321bafa8f16018754d9fdaba1ad13aa360b7f91976448b1ce676855114'
    Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri $Uri -OutFile $Script
    if ((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash -ne $Pin) {
        throw 'Code SHA-256 mismatch; stop'
    }
    $Preflight = & py -3.12 -I -S -B $Script --collections-bounded-census
    $PreflightExit = $LASTEXITCODE
    $Check = $Preflight | ConvertFrom-Json
    if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
        $Check.reason -ne 'confirmation_required' -or $Check.attempted_requests -ne 0) {
        throw 'Unexpected offline preflight; stop'
    }
    Write-Host 'SHA-256 and inert preflight verified.'
    & py -3.12 -I -S -B $Script `
        --collections-bounded-census `
        --confirm-live-local-metadata-only `
        --confirm-local-environment-terms
    $ProbeExit = $LASTEXITCODE
    Write-Host "Census exit code: $ProbeExit (0=bounded structure accepted; 2=blocked or rejected)"
}
```

Return only sanitized JSON and exit code. Exit 0 = bounded structure accepted, not strict capability or product entitlement; exit 2 = blocked or rejected. Count may be null if not admitted; never infer total catalogue coverage from a single response. Stop on any unexpected output, hash mismatch or rejection; no retry without review. No source requests executed by assistant.


### 2026-12-18 – Real bounded collections census accepted; archive catalogue-field crosswalk not established

PR [#1670](https://github.com/dahlinrobert-lgtm/Skog/pull/1670) merged at `6855e66d50f06a795c96c1eb6e7c04d817962946`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50178255495) succeeded. Owner reports SHA-256/inert preflight verified, single authorized request and exit 0: `{"actual_reference_verified":false,"assets_requested":false,"attempted_requests":1,"collection_count":750,"model_evaluation_authorized":false,"product_entitlement_verified":false,"schema_accepted":true,"schema_reason":"schema_accepted","stage":"collections_census","status":"collections_bounded_census_complete","strict_capability_verified":false}`. Exact pinned code establishes successful bounded transport/JSON/links/no-next/type/ID/unique-ID checks for 750 records in the observed page; no proof of catalogue completeness, product-specific entitlement, account credential enforcement, actual image coverage or reference eligibility. All three live permissions consumed; no repeat authorized. [Mapping and scoped feasibility plan](SENTINEL_ORTHOPHOTO_CATALOGUE_MAPPING_2026-12-18.md): public Geotorget product version 2025.02 confirms STAC/COG endpoint and independent change-observation use, not a normative collection-ID grammar or actual acquisition-date/area coverage. Public product overview and indexed older versions still conflict on legal review; retain documented terms and all rights holds. Existing owner annual coverage ZIP (SHA-256 `0419efc0781642586369d6f02be0969c26df66bf3d4474831beded1c896dce44`) rechecked offline, CRC OK, 806 nondeleted DBF rows across 2006–2026; all 806 nonempty katalog, 553 distinct values; 748 records fail local STAC identifier syntax (58 pass syntax only); none starts orto- or ends hyphen + corresponding year. Therefore do not treat katalog as STAC ID or invent a transformation; no raw values, coordinates, imagery or credentials copied to repo. Next concrete step: owner approve preparation of small Luleå/Boden coastal feasibility scope (up to 5 potential positives + 5 potential controls, selection and time windows frozen independently of model output), then design a catalogue-level candidate shortlist based on explicit product evidence plus valid temporal/spatial extent and separately approved bounded local metadata query. No actual AOI selected, new source call, item/search/asset request or imagery authorization. Reference inventory remains 0/0; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No code change, packages, Azure, production or customer publication.
