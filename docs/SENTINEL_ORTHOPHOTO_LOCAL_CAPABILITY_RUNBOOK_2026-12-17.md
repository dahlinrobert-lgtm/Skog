# Sentinel V2 – lokal engångskörning av Ortofoto STAC capability 2026-12-17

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
