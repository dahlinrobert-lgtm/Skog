# Sentinel V2 – lokal engångskörning av Ortofoto STAC capability 2026-12-17

**HISTORISKT KÖRPROTOKOLL – ENGÅNGSGODKÄNNANDET FÖRBRUKAT. Kör inte kommandot nedan igen.** Ägarens körning stoppade i collections; se resultat och nästa diagnostikgrind längst ned.

Status: **ägaren har uttryckligen godkänt en avgränsad autentiserad metadatakörning från privat Windowsdator med tidigare begränsningar, utan bildhämtning.** Inte utförd vid denna dokumentation. Befintliga produktvillkor och behandling/lagring av potentiella personuppgifter måste även respekteras; avstå om den privata lokala miljön eller villkoren inte är klarlagda. Ingen GitHub-livekörning eller Azure.

## Verifieringsgrund

PR [#1664](https://github.com/dahlinrobert-lgtm/Skog/pull/1664) mergad i `a46a4f039928b6a49c1dde2c822addad69cf6e30`. [Capability fixture CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50172789600), jobb 154724967797, logg verifierad 18/18 OK. Kund-UI och snapshot CI gröna. Föregående lokala Sentinel regression 161/161 godkänd, inte omkörd i detta dokumentationssteg. Scriptet från mergad commit matchar PR-head exakt, Git blob `fdce1a90cf0b79326f8b4d4c5267f8f30364311c`, SHA-256 `9a685ef6cff8e943430949a2d1e82bfab3f8e85ee1799aa177a7c8b5b9d4f725` lokalt verifierat. Standard-CLI lokalt omkörd utan bekräftelseflaggor, gav blockerad status/0 försök/exit 2. Ingen verklig autentiserad trafik ännu.

## Ägarens steg (endast en körning)

Använd vanlig interaktiv PowerShell eller Windows Terminal på privat betrodd Windowsdator i EU/EES, utan olämplig proxy/arbetsgivar-VPN, under förutsättning att den aktuella metadata-only behandlingen är tillåten enligt produktvillkor. Använd befintlig Python 3.12. Inga installationer eller ändringar av TLS-, PowerShell- eller säkerhetsinställningar. Logga inte in via chatten eller GitHub secrets; ange Lantmäteriets användarnamn och lösenord endast i scriptets lokala dolda konsolfrågor. Inget lösenord eller användarnamn i kommandot, historik eller rapport.

Följande skapar en ny lokal kodmapp, hämtar en exakt commitbunden Pythonfil från GitHub, verifierar SHA-256, kontrollerar inert standardkörning med noll Lantmäteriet-anrop och startar sedan den enda godkända livekörningen. GitHub-hämtning är separat från de högst tre Lantmäteriet-GET-anropen. Skriptet är inte en PowerShell-fil; ingen execution-policy-ändring behövs. Ingen automatisk upprepning. Kommando för ägaren, inte exekverat av assistenten:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Code = Join-Path $env:LOCALAPPDATA (
        'Skogssikt\Ortofoto-STAC-' + [guid]::NewGuid().ToString('N')
    )
    Get-Command py -ErrorAction Stop | Out-Null
    & py -3.12 -I -S -B -c "import sys; assert sys.version_info[:2] == (3, 12)"
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 required; stop' }
    New-Item -ItemType Directory -Path $Code | Out-Null
    $Script = Join-Path $Code 'orthophoto_stac_capability_probe.py'
    $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/a46a4f039928b6a49c1dde2c822addad69cf6e30/scripts/orthophoto_stac_capability_probe.py'
    $Pin = '9a685ef6cff8e943430949a2d1e82bfab3f8e85ee1799aa177a7c8b5b9d4f725'
    Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri $Uri -OutFile $Script
    if ((Get-FileHash -LiteralPath $Script -Algorithm SHA256).Hash -ne $Pin) {
        throw 'Code SHA-256 mismatch; stop'
    }
    $Preflight = & py -3.12 -I -S -B $Script
    $PreflightExit = $LASTEXITCODE
    $Check = $Preflight | ConvertFrom-Json
    if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
        $Check.reason -ne 'confirmation_required' -or $Check.attempted_requests -ne 0) {
        throw 'Unexpected offline preflight; stop'
    }
    Write-Host 'SHA-256 and inert preflight verified.'
    & py -3.12 -I -S -B $Script `
        --confirm-live-local-metadata-only `
        --confirm-local-environment-terms
    $ProbeExit = $LASTEXITCODE
    Write-Host "Probe exit code: $ProbeExit (0=complete; 2=blocked)"
}
```

Båda inmatningarna är avsiktligt dolda; inga tecken behöver visas när man skriver. Om terminalen saknar interaktiv konsol, avbryt. Vid exit 2, oväntad output, felaktig kodhash, autentiseringsfel, timeout eller annan avvikelse: stoppa och återrapportera endast den sanerade JSON-raden samt exit code (inga credentials eller råa svar). Upprepa inte innan vi bedömt resultatet.

## Tolkningsgräns

Max tre GET mot fasta HTTPS-adresser root/conformance/collections; max 1 MiB per svar, 15 s per subprocess och 60 s sekvensbudget, inga retries/redirects/pagination/asset/API-search. Slutförd sekvens är en observation av tjänstens capability-metadata, inte bevis att ortofoto-specifika assets är tillgängliga eller att lösenordet kontrollerats av servern (publika kataloger kan returnera samma innehåll). Inga bilder, råa katalogdata, AOI, collection-ID eller personuppgifter i rapport. Om lyckad: granska härledda capability-uppgifter och bedöm separat verifiering av exakt Ortofoto-kollektion med ny explicit avgränsning och ägargodkännande innan any item/search/asset/AOI-access. Om blockerad: analysera sanerad orsak; inga automatiska försök eller vidgade allowlists. Ingen faktisk körning eller utfall påstås här.

Referensinventarium fortfarande 0/0. Ingen verklig modellutvärdering eller ändring av F03/F04, Expat/native HOLD, Norrbotten-topologi, nationell land/vattenreferens eller 3 747 Satmosaik QA. Ingen Azure/produktion/kundpublicering.


### 2026-12-17 – Owner live capability run partially passed; collections schema stopped, narrow diagnostic staged

Owner-reported Windows console output from the one authorized run of pinned #1664 script: SHA-256 and inert preflight verified; `{"assets_requested":false,"attempted_requests":3,"completed_stages":["root","conformance"],"product_entitlement_verified":false,"reason":"invalid_schema","stage":"collections","status":"blocked"}`, exit 2. Treat permitted run as consumed; do not repeat original run or relax schema. Code path indicates root and conformance passed HTTP 200/TLS/response validation and strict fixture contract; collections passed HTTP 200/transport checks and reached schema rejection (no 401/403 reported). Raw body not retained or inspected; no definitive unsupported field or authentication correctness inferred (public endpoints can respond regardless), no source entitlement or asset access verified. The user's hidden password paste is not evidence of failure; no credential value in shared output. Original runbook retained as historical, not a second live authorization. Added separate `--collections-schema-diagnostic` mode to [probe](../scripts/orthophoto_stac_capability_probe.py) with strictly one fixed HTTPS GET /stac-bild/v1/collections and 15-second subprocess budget, original response/TLS/size/auth gates, no retries or root/conformance repeat. Both confirmations and local interactive input remain required. First rejected structural condition reported as fixed enum only (top-level object, missing/wrong type/oversize links or collections, malformed link, next/pagination, missing/wrong collection type/id, local ID policy or duplicate); no raw strings, ID, links, coordinates or payload. Original strict parser unchanged; diagnostic positive is also checked with original strict parser; successful diagnostic is not full capability/entitlement approval. Code and fixture tests only: 24/24 offline tests passed locally (18 existing + 6 new, including enumerated cases, strict parity, exact endpoint, sanitized output, one attempt, inert CLI); hosted PR CI pending. Diagnostic script SHA-256 `49a8d0cc9c49b475087494143fb9b79f4c2394902729090c6c1a0ad4215cc721`. Next after CI and merge: separately approve one collections-only local authenticated diagnostic run, then provide exact pinned runbook; no current retry permission, no item/search/asset/AOI or images. If diagnostic returns rejected schema, assess documented contract vs actual fixed reason without silently weakening prior check. If accepted, still not product entitlement. Reference inventory 0/0; F03/F04, Expat/native HOLD, Norrbotten topology, national land-water and 3,747 Satmosaik QA unchanged. No new source call by assistant, new packages, Azure, production or customer publication.
