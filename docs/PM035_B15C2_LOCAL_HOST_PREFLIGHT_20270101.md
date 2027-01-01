# PM-035 B15c.2a – privat Windows-värd, förslag till avgränsad read-only förkontroll

Bas `f66a9996ef77414f5df0d0a67deca226eedf65ba`. [#2838](https://github.com/dahlinrobert-lgtm/Skog/pull/2838) verifierad mergad, customer UI tests och source probe success. 22 tidigare lokala plan-/test-/assetblobbar matchade aktuell main; 50/50 tidigare offlinemetoder återkörda PASS. Ägaren uppger tillgång till privat dator med PowerShell. Detta är inte bevis för installerad Linuxmiljö, aktuell runtime eller oberoende gräns. Tidigare [B2b.2b.5d](PM_035_GITHUB_HOST_CAPABILITY_REVIEW_B2B2B5D_20261230.md) actual-host HOLD kvar, 12/12 R01–R09/N01–N03 ej kvalificerade. Inga nya hostobservationer här; tidigare A-route documentary HOLD kvar, ingen ny GitHub runner eller Azure-resurs.

## Föreslagen exakt lokal observation (B15c.2a.1), ej körd

Ägaren kan efter separat godkännande köra exakt nedan en gång i redan öppen vanlig PowerShell på privat Windows-dator, utan administratör, max två minuter och 0 SEK extra kostnad. Kontrollera endast Windows-indikation, existens av systemets WSL-programfil (ingen start eller sökning i PATH), och om aktuell användares WSL-registergren har minst en GUID-formad registreringsundergren. Inga namn, sökvägar, GUID, versions-/konto-/maskinuppgifter eller råa felmeddelanden får lämnas tillbaka: endast JSON med tre enumvärden. Ingen lista över filer, nätverk, kommando-/distrostart, installation, konfiguration, inloggning, browser, provider, GitHub Actions-dispatch eller automatisk återkörning. Vid utebliven utdata, fel eller tidsgräns: avbryt, rapportera UNKNOWN och ingen återkörning. Kör aldrig på jobbdator.

```powershell
& {
    $result = [ordered]@{
        platform = 'UNKNOWN'
        wsl_system32_file = 'UNKNOWN'
        wsl_user_registration = 'UNKNOWN'
    }
    if ($env:OS -eq 'Windows_NT') {
        $result.platform = 'WINDOWS_REPORTED'
        try {
            if ($env:SystemRoot -and
                (-not [Environment]::Is64BitOperatingSystem -or [Environment]::Is64BitProcess)) {
                $p = Join-Path $env:SystemRoot 'System32\wsl.exe'
                if (Test-Path -LiteralPath $p -PathType Leaf -ErrorAction Stop) {
                    $result.wsl_system32_file = 'PRESENT'
                } else { $result.wsl_system32_file = 'NOT_OBSERVED' }
            }
        } catch { $result.wsl_system32_file = 'UNKNOWN' }
        try {
            $k = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss'
            if (Test-Path -LiteralPath $k -ErrorAction Stop) {
                $hasRegistration = @(Get-ChildItem -LiteralPath $k -ErrorAction Stop |
                    Where-Object { $_.PSChildName -match '^\{[0-9A-Fa-f-]{36}\}$' }).Count -gt 0
                if ($hasRegistration) { $result.wsl_user_registration = 'PRESENT' }
                else { $result.wsl_user_registration = 'NOT_OBSERVED' }
            } else { $result.wsl_user_registration = 'NOT_OBSERVED' }
        } catch { $result.wsl_user_registration = 'UNKNOWN' }
    }
    $result | ConvertTo-Json -Compress
}
```

- PRESENT för filen är enbart en lokal filindikator. En registreringsindikator är inte att distributionen fungerar, är betrodd eller ens körbar. Frånvaro av indikator är inte uttömmande bevis för avsaknad av Linux, VM eller andra användares distributioner. UNKNOWN är inte negativt resultat.
- Inga kontroller av hypervisor/WSL-version, distributionens innehåll eller faktisk E/W/S/A-interaktion. Eventuella registreringsundergrenar läses enbart för boolean; aldrig GUID eller distributionens namn/egenskaper i utdata.
- Om en trovärdig befintlig Linux-miljö rapporteras, nominera endast typ (WSL/privat befintlig VM/annan) och kontrollscope, separat beslut om vidare read-only dokumentär granskning av oberoende E, W samt R01–R09/N01–N03. Ingen faktisk runtime, start, install eller networkprobe genom 2a.1. WSL i sig är inte kvalificering.
- Om ingen lämplig redan befintlig miljö finns, välj separat D-design eller pausa actual-host; ingen ny installation/resurs på grund av denna plan. E måste vara separat skyddad från W, alla kontroller/relevant teardown/isolering och kostnad/behörighet måste faktiskt verifieras. Inga tidigare gränser ersätts.

## Utvecklingsordning

B15c.2a.1 owner-approved local indicator -> B15c.2a.2 explicit nomination and documentary boundary comparison (only if credible existing host) -> independently qualified actual host/runtime/provenance/no-egress, separately authorized -> [B15c.2 30 actual browser cases](PM035_B15C1_SYMBOL_ACCEPTANCE_20270101.md) (static fixture only, NOT_RUN) -> B15c.3b separate user protocol/consent -> B15c.4 and B15c.4-M exact new renderings only after actual qualified presentation -> B15d owner decision -> separate B16 mandate. Actual original B2b.2/B2b.3/B3/C/D/E and B15 actual gates HOLD. No real user/browser tests, no model call, no beta or production change. Status of proposed command: source review only; not run in PowerShell, not an attestation; user approves exact scope before executing. No new code/fixtures/workflows. Prior intake #2825 unchanged.


## B15c.2a.1 – ägarens returnerade indikatorsvar, 2027-01-01

Bas `35a5089c6ae495eb3f409cc9cb0160130a8b6be7`. [#2839](https://github.com/dahlinrobert-lgtm/Skog/pull/2839) verifierad mergad och båda ändrade dokumentblobbar matchar PR-head på main. Ägaren rapporterade en faktisk lokal PowerShell-retur från den föreslagna begränsade observationen. Endast de tre sanerade kategorierna dispositioneras:

| Indikator | Ägarens rapporterade utfall | Betydelse |
|---|---|---|
| Windows | WINDOWS_REPORTED | Stöd för uppgiven Windows-miljö, inte runtimeattest. |
| WSL-systemfil | PRESENT | Programfil observerad, inte funktion, installerad distribution eller körbarhet. |
| WSL-användarregistrering | NOT_OBSERVED | Ingen GUID-formad registreringsundergren observerad i den avgränsade kontrollen. Inte uttömmande bevis för ingen Linuxmiljö, VM eller annan användares distribution. |

B15c.2a.1 OWNER_REPORTED_COMPLETE (3/3 förväntade enumfält); ingen oberoende host-/tids-/kostnadsattest. Ingen rå terminaltext, konto-/maskinuppgift, GUID eller privat sökväg i dispositionen. Ingen ny körning, WSL-start, installation, settings, networkprobe eller extra resurs initierades av huvud-AI. R01–R09/N01–N03 12/12 actual HOLD; B15c.2 0/30 actual, ursprungliga B2b.2/B2b.3/B3/C/D/E gates unchanged. WSL-installation ensam skulle inte lösa oberoende E/W/S/A, runtimeproveniens eller no-egress; ingen installation instrueras. Ändra inte tidigare dokumenterade grindar.

### Ägarval före nästa steg

- **D – rekommenderat:** separat dokumentär designreview av minsta avgränsade väg för redan godkänd statisk, publik symbolfixture och en eventuellt redan befintlig verifierbar browser/runtime; jämför med tidigare acquisition/proveniensgrindar och full oberoende exekveringsgräns, inklusive exakta ingångar/utgångar, extern no-egress, resurser/deadline/teardown, privat capture och kostnad. Detta är en föreslagen designbedömning, inte ett beslut att återanvända installerad browser, försvaga kontroller eller separera bort tidigare grindar. Repo-only, max 20 minuter, 0 SEK extra, ingen live observation, host/runtime/start, installation, nedladdning, workflow eller ny molnresurs. Ny konkret route/implementation kräver egen granskning och ägarbeslut; ingen faktisk browseracceptans som följd av designreview.
- **B/C befintlig miljö:** om ägaren redan har tillgång till en självständigt kontrollerad Linux-miljö, nominera endast typ (befintlig privat VM/annan) och kontrollscope, inga identiteter eller sökvägar. Ny avgränsad dokumentär jämförelse först; ingen hostaccess eller konfiguration automatiskt.
- **Paus:** actual-host och browserprov pausas; fortsätt annat avgränsat PM-arbete efter ägarval.

Val D/B/C/paus inte fattat i detta steg. Uppdaterad ordning: 2a.1 rapporterad klar -> separat ägarval -> trovärdig kandidatscope och faktisk kvalificering -> 30 browserfall -> separat B15c.3b användarprotokoll/studie -> B15c.4/-M efter kvalificerade syntetiska renderingar och separat klarering -> B15d ägarbeslut -> B16 separat. Ingen ny konsultation, publicering av privat underlag, PM-036 activation, beta eller produktion. Docs-only; inga nya kodtester, tidigare 50/50 historiska från #2839. [Tidigare intake #2825](https://github.com/dahlinrobert-lgtm/Skog/issues/2825) oförändrat.
