# Ortofoto STAC – one-request collections schema diagnostic

### 2026-12-17 – Collections-only diagnostic CI verified and one local run approved

PR [#1665](https://github.com/dahlinrobert-lgtm/Skog/pull/1665) merged at `db07c3c3365fbc73d4025d157e0f53015debfb59`. [Orthophoto offline fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50175323579), job 154733810774, log verified 24/24 OK; customer UI and snapshot checks also succeeded. Exact merged script and test contents match PR head; SHA-256 `49a8d0cc9c49b475087494143fb9b79f4c2394902729090c6c1a0ad4215cc721` and local repeat of 24/24 tests verified, diagnostic inert CLI exit 2 with zero attempts and confirmation_required. Owner expressly approves one separate authenticated collections-only metadata diagnostic from private Windows, no image retrieval. [Pinned diagnostic runbook](SENTINEL_ORTHOPHOTO_COLLECTIONS_DIAGNOSTIC_RUNBOOK_2026-12-17.md) permits one fixed GET /stac-bild/v1/collections only, no root/conformance repeat, retries, pagination, item/search/asset/AOI or raw response disclosure; 1 MiB and 15 s subprocess limit. Local hidden credentials only, confirm private suitable EU/EEA environment and applicable terms. Await sanitized JSON and exit code; no live diagnostic result yet; original three-request authorization consumed, diagnostic permission single-use and no repeat without review. If schema rejected, use fixed reason to review contract without weakening gate; if accepted, still no product entitlement proof. Reference inventory remains 0/0; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No source call by assistant, new packages, Azure, production or customer publication.

## Local owner run, once only

The prior three-request sequence in [historical runbook](SENTINEL_ORTHOPHOTO_LOCAL_CAPABILITY_RUNBOOK_2026-12-17.md) is consumed; do not repeat it. Use private Windows PC in suitable EU/EEA environment with applicable terms, no employer VPN/proxy. Enter credentials only in hidden local console. Never share credentials, raw response, IDs or links. If interactive console unavailable, stop. The GitHub code download is separate from the single authorized Lantmäteriet request. No additional installations or execution-policy changes.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Code = Join-Path $env:LOCALAPPDATA (
        'Skogssikt\Ortofoto-STAC-Diagnostic-' + [guid]::NewGuid().ToString('N')
    )
    Get-Command py -ErrorAction Stop | Out-Null
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3, 12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }
    New-Item -ItemType Directory -Path $Code | Out-Null
    $Script = Join-Path $Code 'orthophoto_stac_capability_probe.py'
    $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/db07c3c3365fbc73d4025d157e0f53015debfb59/scripts/orthophoto_stac_capability_probe.py'
    $Pin = '49a8d0cc9c49b475087494143fb9b79f4c2394902729090c6c1a0ad4215cc721'
    Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri $Uri -OutFile $Script
    if ((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash -ne $Pin) {
        throw 'Code SHA-256 mismatch; stop'
    }
    $Preflight = & py -3.12 -I -S -B $Script --collections-schema-diagnostic
    $PreflightExit = $LASTEXITCODE
    $Check = $Preflight | ConvertFrom-Json
    if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
        $Check.reason -ne 'confirmation_required' -or $Check.attempted_requests -ne 0) {
        throw 'Unexpected offline preflight; stop'
    }
    Write-Host 'SHA-256 and inert preflight verified.'
    & py -3.12 -I -S -B $Script `
        --collections-schema-diagnostic `
        --confirm-live-local-metadata-only `
        --confirm-local-environment-terms
    $ProbeExit = $LASTEXITCODE
    Write-Host "Diagnostic exit code: $ProbeExit (0=schema accepted; 2=blocked or schema rejected)"
}
```

Return only sanitized JSON and diagnostic exit code after execution. Exit 0 = schema accepted (not product entitlement); exit 2 = schema rejected or other stop, inspect fixed schema_reason or reason. No auto retry; stop on any unexpected output, hash mismatch or other failure. This runbook is not evidence that the actual diagnostic ran or that any reference was accepted.


### 2026-12-17 – Owner collections diagnostic identifies local count ceiling; separate bounded census staged

PR [#1667](https://github.com/dahlinrobert-lgtm/Skog/pull/1667) merged at `6aac8f3469b98c7ed16688d009cb398e6a9e607e`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50176249401) succeeded. Owner reports SHA-256/inert preflight verified, one authorized live collections request, exit 2: `{"actual_reference_verified":false,"assets_requested":false,"attempted_requests":1,"model_evaluation_authorized":false,"product_entitlement_verified":false,"schema_accepted":false,"schema_reason":"collections_limit","stage":"collections_diagnostic","status":"collections_schema_diagnostic_complete"}`. Exact pinned source shows this reason iff parsed collections array length exceeds local MAX_LIST=256 after fixed transport, JSON, link and no-next checks; exact count and later per-record validity unknown. No reported 401/403; no proof of credential enforcement or product entitlement. Both previous live permissions are consumed; do not repeat either runbook. Separate `--collections-bounded-census` mode staged in existing script, one fixed HTTPS GET /stac-bild/v1/collections, same 1 MiB body, 15 s worker, TLS, no redirects, pagination, retries, search/items/assets/AOI, no raw strings/IDs. New local chosen finite ceiling 4096 for collections only (not supplier-confirmed); original strict parser and original diagnostic 256 ceiling, link/conformance ceilings unchanged. Census reports exact count only after bounded list structure checks (null if count not admitted), validates type/id/duplicate through all admitted records, fixed first reason, explicit strict_capability_verified=false and entitlement/reference/evaluation flags false. Count is page observation, not proof of completeness or supplier rights. 30/30 local offline tests passed (24 prior + 6 new, including 256/257 and 4096/4097, late errors, unchanged strict gate, one GET, no promotion, sanitized worker counts). Inert actual census CLI exit 2 zero attempts; script SHA-256 `fee73b321bafa8f16018754d9fdaba1ad13aa360b7f91976448b1ce676855114`. Hosted CI pending. Next after green CI and merge: separately approve one authenticated local bounded census, then pin exact merged code in a new runbook; no current live permission. If census succeeds, evaluate documented product-specific collection mapping separately; no asset/imagery authorization. Reference inventory 0/0 and all F03/F04, Expat/native, Norrbotten topology, national land-water and 3,747 Satmosaik QA holds unchanged. No source request by assistant, new packages, Azure, production or customer publication.
