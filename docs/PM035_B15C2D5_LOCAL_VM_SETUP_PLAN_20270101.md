# PM-035 B15c.2a-D5 – versionskandidater, installations- och säkerhetsplan (inte utförande)

Bas `c0543402bfbd5fc8ef2a9023248cc22b4968bf2c`; [#2846](https://github.com/dahlinrobert-lgtm/Skog/pull/2846) verifierad mergad. Ägaren bekräftar möjlighet till privat lokal osynkad och icke-delad mapp och godkänner D5 dokumentär planering, utan installation eller tillkommande kostnad. **D4.1 OWNER_REPORTED_COMPLETE / D5 DOCUMENTARY_PLAN / ACTUAL_HOLD / NOT_RUN**. Ingen mapp skapas eller inventeras. Inga nedladdningar (binärer, ISO, paket), installations-/konfigurationsåtgärder, extra licenser, molnresurser, programstarter, faktisk hoståtkomst, säkerhetsändringar eller extern AI-överföring. Offentlig dokumentation och repo lästa, ingen faktisk billing mätt.

## 1. D4.1 disposition (bevara tidigare observation)

[D4.1](PM035_B15C2D4_LOCAL_VM_FEASIBILITY_20270101.md#6-d41--ägarens-returnerade-screening-2027-01-01) tidigare 7/8 kända. Ny sista kategori: avsedd privat osynkad/icke-delad lagring YES, baserad på ägarens uttryckliga nominering, inte fysisk eller effektiv ACL-/sync-/backup-/custodyattest. Övriga sju kategorier oförändrade; 8/8 ägarrapporterade. Home/x64, virtualisering ENABLED, aktiv hypervisor PRESENT, rapporterad VBS aktiv, tillräcklig RAM-/disk-screening, ingen befintlig lokal VM enligt egen kännedom. Inga privata identifierare, screenshots, paths eller nya råvärden publiceras. Windows-värden kan förändras; aktuell slutlig kapacitet och kompatibilitet inte attesterad. Inget behov att stänga av VBS, Secure Boot, integritetskontroller, brandvägg eller host paging; förbjud sådan workaround.

## 2. Versionskandidater och anskaffningsgrind (offentliga källor 2027-01-01)

| Lager | Observerad kandidat | Disposition |
|---|---|---|
| Host-hypervisor | Oracle VirtualBox **7.2.24 rev 175303**, dokumenterat 2026-12-15. [Utgåvans katalog](https://download.virtualbox.org/virtualbox/7.2.24/) listar `VirtualBox-7.2.24-175303-Win.exe` (~170 M enligt index) och SHA256SUMS; [versionsmanual](https://download.virtualbox.org/virtualbox/7.2.24/UserManual.pdf). | Versionskandidat, inte signerad bytepin eller val för installation. [December CPU](https://www.oracle.com/security-alerts/cspudec2026.html) listar problem för 7.2.22; nyare version är inte garanti om samtliga brister åtgärdade. Full aktuell patch-/signaturreview, värdkompatibilitet, drivrutiner och support krävs före beslut. |
| Gäst | Debian **13.8.0 amd64** (stable trixie, [release](https://www.debian.org/releases/), [installationsmedia](https://www.debian.org/CD/)). | Version och arkitektur nominellt; föredra komplett offline-media framför netinst som kräver separat nät för full paketuppsättning. Exakt ISO-variant och closure inte vald; ingen ISO hämtad. [Signerade checksummor](https://www.debian.org/CD/verify). |
| Browser | Debian Chromium, [paketmetadata](https://packages.debian.org/trixie/chromium) redovisar 156.0.8078.159-1~deb13u1 (security); [security tracker](https://security-tracker.debian.org/tracker/source-package/chromium) måste bedömas separat, aktuell lista inkluderar fortfarande ej avklarade frågor. | **Ingen godkänd browserpin**: ett security-paket eller versionsnummer är inte bevis om komplett sårbarhets-/beroendeclosure. Inga nya runtimebyten mot tidigare projektgrindar. Exakt browser, kontrolladapter, font, systembibliotek, licenser, SBOM och kompatibilitet kräver eget beslut. |
| Reserv | VMware Workstation Pro enligt D4. | Ingen automatisk fallback eller anskaffning. |

[Oracle hostkrav](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/installation.html) anger Windows x86_64-familj, [Hyper-V-samverkan](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/AdvancedTopics.html) kräver aktiv Windows Hypervisor Platform (WHP) tillsammans med hypervisorstöd; prestandaförlust möjlig. Home/build/WHP och VBS-samverkan för just aktuella maskinen inte bevisade. Förbered endast baspaket, GPLv3 enligt [Oracle downloads](https://www.oracle.com/virtualization/technologies/vm/downloads/virtualbox-downloads.html); inte Extension Pack, supportavtal, extra Windowslicens eller moln. [Installationsmanualen](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/installation.html) skiljer VBoxApplication, USB, nätverks- och Python-komponenter. Föreslå minsta nödvändiga basinstallation utan valfria nätverks-, USB- och Python-integrationer; exakt installerarbeteende och faktisk feature-/drivrutinsreadback kräver separat granskning. Att välja bort komponenter är inte bevis på frånvaro av NAT eller mediatörer.

Ingen extra utgift godkänd; kostnadsfri licens är inte 0 kr totalgaranti. Lokal el, tid, lagring och eventuell separat anskaffningskostnad måste bedömas innan setup; vid ny kostnad STOP och nytt mandat. Ingen ny kostnad initierad.

## 3. D5.1 – föreslagen nästa separat ägargodkända enstaka läsning

WHP är första återstående kompatibilitetsindikatorn. [Microsoft Win32_OptionalFeature](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature) definierar read-only InstallState 1/2/3/4. Föreslagen exakt lokal PowerShell-fråga filtrerar endast feature-alias HypervisorPlatform (kan saknas eller vara otillgängligt, aldrig antag att alias ger uttömmande bevis). Ingen annan WMI-inventering, featureändring, admin, nätverk, nedladdning, filskrivning eller programstart. **Ej godkänd att köra i D5-planeringen.** Efter separat ägargodkännande: en körning i ordinarie redan tillgänglig PowerShell utan elevation, högst två minuter och inget tillkommande utlägg. Stoppa om prompt för admin, fel eller timeout; ingen retry/elevation; rapportera endast enum. Skriptförslag ej PowerShell-testat.

```powershell
& {
    $outcome = 'UNKNOWN'
    try {
        $items = @(Get-CimInstance -ClassName Win32_OptionalFeature -Filter "Name='HypervisorPlatform'" -Property Name,InstallState -ErrorAction Stop)
        if ($items.Count -eq 1 -and $items[0].Name -eq 'HypervisorPlatform') {
            switch ($items[0].InstallState) {
                1 { $outcome = 'ENABLED' }
                2 { $outcome = 'DISABLED' }
                3 { $outcome = 'ABSENT_REPORTED' }
                default { $outcome = 'UNKNOWN' }
            }
        }
        elseif ($items.Count -eq 0) { $outcome = 'NOT_OBSERVED' }
    } catch { $outcome = 'UNKNOWN' }
    $outcome
}
```

Även ENABLED är endast OS-indikator. DISABLED/ABSENT_REPORTED/NOT_OBSERVED/UNKNOWN => HOLD, ingen automatisk featureaktivering, installation eller ny probe. Vid ENABLED fortsatt review av exakt host-build-/drivrutinsstöd, signaturer och risker; inte startbeslut. Högst två minuter är ägarstyrd tidsram, inte oberoende hard timeout-attest.

## 4. Föreslagen sekvens – separera förberedelse från isolerat prov

| Fas | Avgränsning och exit |
|---|---|
| D5.1 | Separat godkänd exakt read-only WHP-kategori; ingen ny resurs. |
| D5.2 | Dokumentärt versions-/säkerhetsbeslut för värd, installatör, offline ISO, alla paket/beroenden, browser, kontrollprogram och licenser; signerad checksum/key trust, SHA-256/SHA-512 och signerad Windows-installatör med korrekt signerarkedja. Exakta artefaktnamn, bytegränser, destinationslista, tids-/kostnadsbudget, påverkade drivare, restart och säker rollback beslutas *före* hämtning. Inget godkännande av okända filer, verktyg eller uppdateringar. |
| D5.3 (separata framtida beslut) | Hämtning i separat godkänd staging utan test-W/privata data, endast exact allowlist; verifiera bytes och signatur före install. Debian paketclosure från verifierat medium/arkivmetadata enligt [apt-secure](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html), exporterad exakt manifestlista; ingen nätuppdatering i testgästen. Om betrodd verifierare saknas krävs separat scope, ingen automatisk installation av den. Aldrig okända signerare, metadata-/signaturbypass eller flytande paket. Hash ensam bevisar ej ursprung. |
| D5.4 (separat setupbeslut) | Ägare godkänner exakt installationspåverkan, eventuella nödvändiga adminmoment, avinstallationsplan och begränsad gästkonfiguration, först när D5.2/3 klara. Förseglad base image; disposable separat guest, inga NIC/NAT/bridge/host-only, ingen USB passthrough/clipboard/drag-drop/shares/guest integrations/remote management, ingen nested virt/3D om ej separat motiverat; inga ändringar i värdens säkerhetsfunktioner. Effektiv readback krävs. |
| D5.5 (separat inert prov) | Oberoende E-outer/E-inner, W/S/A, exakta finita budgetar, no-egress och teardown, first-unknown STOP. Inert syntetisk arbetslast, ej browser. Vid saknad verifierbar mekanism HOLD; inga retries/säkerhetssänkningar. |
| B15c.2 | Först efter kvalificering, separat B15-mätadapter, exact source/runtime pins + godkänd scope; 30 faktiska fall. Äldre B2b.2/B2b.3/B3/C/D/E och 0/45 actual kvar oförändrade, ingen trust-substitution. |

Förslag på planeringsram kvar 4 vCPU, 6 GiB guest RAM, max 32 GiB virtuell disk endast som illustration; inte verkställda W/S/A cap. Kräver separat hostreserv, image, staging/cache/overlay/hostpaging och export samt faktiskt hårda minnes-, task-, CPU-, scratch-, handle-, tids- och artefakttak. Allt endast i dedikerad, privat tilldelad lagring; inga automatiska snapshots/backup/sync, inga realdata eller privat browserprofil. Föreslagen cleanup: bevara godkänd verifierad bas under separat retention, stoppa exakt disposable guest med oberoende lifecycle-kontroll, avveckla bara dess exakta tilldelade resurser efter receipt, kontrollera kvarvarande handles/routes/profiler/drivrutins- och hostpåverkan, avinstallera endast separat godkänt och säkert. Ingen generell rensning, återställning av hela värddatorn eller borttagning av källdata.

## 5. Kvarstående kontrollmål – ingen gate godkänd

| Gate | Förslag och kritisk blockerare |
|---|---|
| R01 | E-outer värd med separat identitet/behörighet, E-inner skyddad från W; exakta betrodda host/guest/adapter-identiteter krävs. |
| R02 | Complete W admission före bootstrap i skyddad cgroup v2; ingen delegation/migration/escape; hela descendants. |
| R03 | Hårt aggregerat memory.max inklusive cache, relevant host charge; faktisk independent readback/overlimit. |
| R04 | Guest memory.swap.max och eventuell zswap-kontroll; **host paging är olöst**. Guestgräns räcker inte. Ingen avstängning av värdens växlingsfil/säkerhet; om safety-preserving bevis ej möjligt, HOLD. |
| R05 | pids.max för tasks/trådar; komplett scope, migration blockerad, avvisa övergräns. |
| R06 | cpu.max + E-outer monotont hard deadline, cleanupreserv och oberoende kill; faktiska cap ej valda. |
| R07 | Hård samlad S inklusive guest/hoststaging, overlay, cache/deleted-open/FD/inode/metadata; virtuell diskstorlek inte ensam kvot. |
| R08 | Separata E/A-kvoter, begränsad privat output först efter W-stop; föreslagen enkel dataonly överlämning, ej automatisk mount eller shares; robust validerad minimal transport ännu olöst. |
| R09 | Exakt guest stop/reap, scoped resursrelease, privat cleanupbevis, inga påverkan på andra workloads. |
| N01 | Ingen verklig nätväg för W/mediatörer, E-outer oberoende default-deny; inget verkligt DNS/peer, inga fallback; virtuella route allowlist. |
| N02 | Signerat runtime/image/closure och provenance/rights/custody + separat trust-/transportdisposition; inga tidigare B3-grindar ersatta. |
| N03 | Oberoende attribuerbara scoped egress counters och cutoff även hostmediatörer/latent teardown, separat A-budget. **Avsaknad av NIC eller logg från browser räcker inte**; faktisk all-path verifieringsmetod olöst. |

[Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) är mekanismkandidat, inte pass; Windows-VM:ns hårda hostpaging-, egress- och exportkontroller måste styrkas utan försvagat skydd. 12/12 ACTUAL HOLD. Ingen budget eller kvot från acquisition-mocks återanvänd. [D1](PM035_B15C2D_STATIC_BROWSER_DESIGN_20270101.md) tio renderingsfiler (160083 byte, ej total runtime), 16 placeringar; [B15c.1](PM035_B15C1_SYMBOL_ACCEPTANCE_20270101.md) 30 fall NOT_RUN. Adapter behöver separat exact plan för virtual route, verklig textskala/DPR, källstatus och oberoende receipts. Ingen faktisk browser eller värdtest.

## 6. Kritisk väg mot beta

D4.1 8/8 owner-reported, D5 plan; D5.1 explicit separat ägarbeslut enligt avsnitt 3. Efter D5.1: D5.2 exakta pinnar, kontroll- och kostnadsplan; D5.3/4/5 separat scope före varje steg. B15c.3b protokoll kan förberedas parallellt men ingen deltagare/insamling/presentation utan mandat; Mistral 004 endast efter kvalificerade faktiska captures och exakt separat PNG-/modell-/kostnadsklarering. B15d ägarbeslut före B16. Rights/font/accessibility, PM-036 activation, beta/produktion och intake #2825 kvar. 0/30 actual, tidigare 0/45 actual, 0 deltagare. 50/50 tidigare offlinehistoriska (ej återkörda). Dokumentär jämförelse mot main D3/D4 och offentliga källor; gate-roster 12/12 bevarad. Inga nya kod-, PowerShell-, runtime- eller hosttester.


## 7. D5.1 – returnerad ägarobservation och kompatibilitets-HOLD (2027-01-02)

Bas `cefe17656520ccea13ed2d7c503ca0951a9764cc`; [#2847](https://github.com/dahlinrobert-lgtm/Skog/pull/2847) verifierad mergad. Ägaren bad fortsätta och returnerade det föreslagna PowerShell-blockets resultat. Endast minimerad enum dokumenteras: **DISABLED**. Matchar kodens InstallState 2-gren och förväntad svarsform, ingen annan resultatkategori påstås observerad. Ägarreturnerad text, inte självständigt autentiserad hostattest. Ingen oberoende mätning av faktisk körtid, privilege state eller kostnad. Ingen rå terminalutskrift, sökväg eller andra privata metadata publiceras. Ingen agentinitierad omkörning, featureaktivering, installation, elevation, host-/cloud-operation eller ändring av säkerhetsinställningar.

**D5.1 OWNER_REPORTED_COMPLETE / COMPATIBILITY_HOLD.** Enligt avsnitt 3 är DISABLED en blockerare för den nominerade VirtualBox-vägen med tidigare rapporterad aktiv hypervisor och VBS. WHP är en separat Windows-komponent; detta motbevisar inte tidigare aktiv virtualisering/hypervisor eller hårdvaruscreening (D4.1 8/8). Svar bevisar inte fullständig feature-/licensinventering, faktiskt kompatibel Windows-build/driver, eller att en framtida ändring skulle lösa oberoende E/W/S/A, hostpaging, egress eller export. Inget byte till äldre version, annan hypervisor, Windowsuppgradering eller avstängning av värdskydd som workaround. D5.2–5.5 och faktisk B15c.2 får inte exekveras under detta beslut.

### Ägarval – ny avgränsning före fortsatt hostspår

- **A – dokumentär WHP-konsekvensbedömning (rekommenderad om lokal VM prioriteras):** granska aktuella Microsoft/Oracle primärkällor för Windows Home/x64, WHP-stöd, förutsättningar, påverkan på befintlig VBS/Hyper-V, eventuella drivrutiner, omstart, licens/kostnad, avgränsad rollback samt kvarvarande 12 kontrollmål. Högst 15 minuter, inga tillkommande utlägg, ingen aktivering/install/download/admin, ingen ny hostprobe eller molnresurs. Om kompatibilitet/säkerhet inte kan styrkas kvarstår HOLD; ett senare eventuellt featurebeslut kräver separat exakt godkännande.
- **B – dokumentär alternativbedömning:** om WHP-förändring inte önskas, granska endast redan nominerad VMware-reserv eller befintlig separat betrodd maskin om en sådan finns. Ingen automatisk fallback; annan desktop-hypervisor kan ha liknande krav och måste kvalificeras självständigt. 15 minuter/0 kr tillkommande, samma oförändrade säkerhetsgränser.
- **C – pausa lokala VM-spåret:** gå vidare med separat godkända betaoberoende delar, exempelvis B15c.3b:s protokoll-/consent-/custodybeslut utan rekrytering eller faktisk presentation. Ingen vanlig browser/Cloud Shell/WSL/GitHub-runner som workaround för held verklig browseracceptans.

Inga val innebär featureaktivering, ny licens eller installation. WHP-aktivering kan inte antas lösa R04/N03/R08 eller andra grindar. Alla 12/12 actual HOLD, 0/30 B15c.2 och 0/45 tidigare actual, 0 deltagare. B15c.4-M först efter kvalificerade faktiska captures och separat klarering; B15d före B16. Rights/font/accessibility, tidigare B2b.2/B2b.3/B3/C/D/E, PM-036 activation, beta/produktion och intake #2825 kvar. 50/50 tidigare offlinehistoriska inte återkörda. Endast dokumentär kategorikontroll och ändring av denna doc och design-handover.
