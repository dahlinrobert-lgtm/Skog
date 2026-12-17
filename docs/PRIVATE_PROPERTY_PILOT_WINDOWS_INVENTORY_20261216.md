# Privat fastighetspilot – Windowsinventering (P0-förberedelse)

**Datum:** 2026-12-16. **Status:** ägarens val av kandidat för inventering, inte godkänd målmiljö eller realdatapilot. `pilot_ready=false`. PR #1591 mergad på `5376b0f028de6f4b3f0b02f0f5678bc5365f5a52`, [main UI #49910732819](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49910732819) success. [Tidigare pilotgrindar](PRIVATE_PROPERTY_PILOT_RESOURCE_AND_READINESS_20261216.md) oförändrade. Ägaren valde **privat Windowsdator, inventera möjligheten först**, och är **osäker om ett behörigt komplett Bodenpaket finns lokalt**. Ingen ny datahämtning eller molnresurs godkänd.

## Avgränsning

[scripts/private_property_pilot_windows_inventory.ps1](../scripts/private_property_pilot_windows_inventory.ps1) är en read-only lokal PowerShell-inventering, utan installation, elevation, filskrivning, öppning av datafil, hashning, unzip, rekursiv sökning eller nätverksanrop från skriptet. Lokala CIM-frågor ger enbart version, logisk CPU, total/ledig RAM och vald fast lokal volyms total/lediga bytes; inga datornamn, användarnamn, sökvägar, filnamn eller källinnehåll i JSON. Välj endast en fysiskt lokal, ej synkad, betrodd katalog; katalogen måste redan finnas. UNC/relativa sökvägar, icke-fast volym, reparse/offline/recall-attribut i katalogkedjan avvisas, motsvarande filattribut hoppas över; detta är en försiktighetsåtgärd, inte en attesterad OS-sandbox eller ett skydd mot samtidiga katalogbyten. Ingen realdatafil öppnas ens när namn/storlek stämmer. Ingen katalog söks automatiskt; valfri CandidateFolder begränsar till direktliggande filer, högst 5000 (överskriden gräns ger inget resultat). Endast antal filmetadata som passar namn 2582/Boden respektive de **historiskt** dokumenterade ZIP/GPKG-storlekarna 16967303 / 43380736 byte. Namn/storlek är aldrig identitets-, fullständighets-, aktualitets- eller rättighetsbevis. Äldre data endast märkt intern QA.

**Före personlig körning:** granska skriptet och verifiera grön Windows CI på exakt PR-/main-version. Använd redan tillgänglig lokal PowerShell, normal användare. Spara det granskade skriptet i din privata lokala mapp. Exempel när skriptet ligger i nuvarande lokala katalog (ingen policy-bypass):

```powershell
.\private_property_pilot_windows_inventory.ps1
```

Detta inventerar förvald befintlig LocalAppData-volym, inte någon datakatalog. För att frivilligt kontrollera en redan känd lokal icke-synkad katalog:

```powershell
.\private_property_pilot_windows_inventory.ps1 -CandidateFolder "C:\egen\lokal\mapp"
```

Ersätt exempelvägen med den verkliga, lokala, osynkade mappen; kör inte på nätverksdisk, OneDrive eller annan synkad mapp. Vid osäkerhet kör endast första kommandot. Ingen sökning över hela datorn. Om policy blockerar skriptet: stoppa och återkom, ingen ExecutionPolicy-ändring, kringgå inte F03 eller endpoint-policy. Kopiera endast JSON-resultatet om det är fri från egna identifierare. Inga skärmbilder med filnamn, fullständiga sökvägar, rådata eller tokens. GitHub CI använder separat Windows-host med uppfunna testfiler; inte användarens maskin.

## Tolkning / nästa verifiering

Host floor: rapporterad minst 4 logiska CPU, minst 8 GiB totalt RAM och 8 GiB ledig yta på kontrollerad fast volym; aktuell ledig RAM redovisas också för bedömning, inte gräns. CIM-fel, okänd volym eller otillräcklig host floor => stoppa/review. Även true är **endast kandidatinventering**: ingen verkställd 4 GiB arbetslastgräns, ingen dedikerad 8 GiB-kvot, ingen offline-isolering, ingen proveniens eller rättighetsattest, och inte Linux-cgroup-ekvivalens. Rapporten returnerar alltid false för dessa grindar och pilot_ready. Windows-native processdomän (t.ex. tidigare syntetiskt granskade Job Object-mekanismer i F03, ej provade här) skulle kräva separat validering av inkluderade barnprocesser, minnescharge inklusive relevant cache, hårt tak, privat volym/kvot, nätverksavskärmning samt stop/cleanup/recovery i faktisk miljö. Alternativet betrodd privat Linuxmiljö/VM kräver egen uttrycklig tillåtelse och styrkt trust/custody; installera/aktivera inte WSL/VM eller annan komponent här. Google Cloud Shell är inte vald datamiljö.

Vid kandidat hittad: först separat ägarbesked om att filen redan har behörig lokal förvaring och är av rätt produkt/leverans; därefter begränsad lokal kontroll av byteantal/hash mot historisk [Bodenrapport](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md) eller godkänd manifestversion och senare schema/CRS/paritet. Ingen nya datahämtning eller innehållsanvändning innan tillämpliga G2–G4/G6-grindar. Vid ingen kandidat: undersök nästa uttryckligen vald redan lokal mapp eller pausa för separat käll-/leveransbeslut. Ingen automatisk hämtning.

**Verifiering staged:** ett dedikerat Windows GitHub CI-jobb med parser och påhittade metadatafixtures, positiva och negativa scopes, ingen implicit sökning, ingen utmatning av namn/sökvägar, alltid NO-GO. Den lokala agentmiljön saknar PowerShell; Windows-körverifiering återstår för denna PR och exakt main. GitHub testhosten är inte en attest av ägarens host. P0/P1 förblir NO-GO; nästa konkreta steg efter grön main är ägarens read-only inventeringsrapport och separat val av hur faktisk resursisolering och datacustody kan styrkas.

### Property P0: ägarens Windows hårdvaruinventering uppfyller host floor (2026-12-16)

[#1594](https://github.com/dahlinrobert-lgtm/Skog/pull/1594) mergad `d8928fbc1eb65026670e43f41b139cdfcdbde05d`. Exakt main [Windows CI #49912610789](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49912610789) job 153829612948, PASS local metadata/scope/redaction/no automatic approval; [snapshot #49912610729](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49912610729) job 153829613278, 1834/1834 OK; [UI #49912610888](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49912610888) success. Ägaren recheckade skriptets SHA256 enligt instruktion (ingen hashavvikelse rapporterad); lokal PowerShell blockerade .ps1 med UnauthorizedAccess, ExecutionPolicy scopes alla Undefined. Ingen policyändring, Unblock/Bypass eller skriptkörning. Separata ordinarie read-only CIM-kommandon gav ägarrapporterat 16 logiska CPU, 34072793088 B total RAM (31.73 GiB), 16489940 KiB ledigt (15.73 GiB), Windows 10.0.26300, C:-volym DriveType 3, 1021821579264 B total (951.65 GiB) och 519958261760 B ledig (484.25 GiB). **Grundläggande host floor PASS på ägarrapporterade metadata**, inte full verktygsrapport, betrodd runtime, dedikerade kvoter, process-/cacheattribution eller offline-isolering. Ingen faktisk datafil inventerad/öppnad; Bodenpaketets tillgänglighet, identitet och custody fortfarande okända. G1 PARTIAL/BLOCK; P0/P1 NO-GO. Nästa: ägaren söker manuellt endast i en känd privat fysiskt lokal osynkad mapp efter 2582/Boden ZIP/GPKG-namn och storlek; rapportera enbart kandidatstatus, inget namn/path/innehåll. Separat beslut om tillåten custody före hash/manifest; därefter design och verifiering av betrodd Windows-resursdomän (alternativt separat godkänd miljö), hårda 4 GiB/8 GiB kvoter, process-/cacheattribution, isolering och cancellation/recovery på syntetiskt underlag. Varken G1, G2, G3, G4, G5 eller G6 blir uppfyllda genom denna host floor; inga nya hämtningar, data-/Azure-/F03-/kundändringar. Se [Windowsinventeringsprotokoll](PRIVATE_PROPERTY_PILOT_WINDOWS_INVENTORY_20261216.md).

#### Avstämning av miniminivå

| Mätning (ägarrapporterad, via separata CIM-kommandon) | Observerat | Planeringskrav | Utfall |
| --- | ---: | ---: | --- |
| Logiska CPU | 16 | minst 4 | PASS |
| RAM totalt | 34072793088 B = 31.733 GiB | minst 8 GiB | PASS |
| RAM ledigt vid prov | 16489940 KiB = 16885698560 B = 15.726 GiB | kontext, ingen fast gräns | observerat |
| Fast C:-volym | DriveType 3; 1021821579264 B = 951.646 GiB | fast volym | PASS |
| C: ledigt vid prov | 519958261760 B = 484.249 GiB | minst 8 GiB | PASS |

Råa kommandoresultat är ägarens redovisning och inte en attesterad mätning. Exakt lokalt workspace, ACL, filsystem, processdomän, minnesgräns, disk quota, hela CPU-/mem-/cache-scope och nätverksisolering kvarstår. Lediga resurser kan ändras, ingen garanti. Skriptets körning får fortsatt inte kringgås; ingen exekveringspolicyändring. Native Windows är endast en kandidat. Att testad Windowskod fungerar på GitHub-runner är inte bevis för detta privata system. Ingen faktiskt installerad runtime, Job Object, hård resursgräns, offline säkerhetsgräns, filinnehåll eller godkänd pilot. Endast lokala manuella metadatafrågor härifrån. Ägaren behöver inte inkludera dator-/användarnamn, sökväg eller datafil i chat eller GitHub.


### Uppföljning: återanvändning av befintlig lagringsinventering (2026-12-16)

Ägaren föreslog återanvändning av den dagliga Windowsinventeringen (se [lagringsinventering](STORAGE_INVENTORY.md)). OneDrive-katalogmetadata visar en rapport från 20:00:02 UTC (21:00:02 svensk tid), 7 759 323 byte. Läsning av rapporttext nekades med 403; inget påstående om dess innehåll, täckning eller färdigstatus. Separat read-only kataloglistning visar ett befintligt Boden 2582 ZIP-kandidatobjekt med exakt historisk ZIP-storlek 16 967 303 B samt Luleå 2580 med 28 033 470 B. Resultatet visar var kandidaten finns i redan befintlig ägarförvaring, inte att den är fysiskt lokal, osynkad, komplett eller godkänd för pilot. Ingen råfil öppnad, hämtad, hashad eller kopierad; privata sökvägar och inventeringsinnehåll lämnas utanför repot. Före byteåtkomst: ägarbekräftelse av produkt/leverans och custody i tillåten fysisk osynkad testyta; om en sådan kopia saknas krävs separat beslut om säker lokal överföring. P0/P1 fortsatt NO-GO.


### Ägargodkännande: förbered en privat lokal Boden-testkopia (2026-12-16)

Efter mergad #1598 godkände ägaren att återanvända det tidigare behörigt erhållna Bodenpaketet från befintlig privat OneDrive-förvaring i en separat lokal osynkad testkatalog. Detta är ett avgränsat beslut om **testkopians förvaring och integritetskontroll**, inte om P0/P1-start, nya Lantmäteriet-hämtningar, datautlämnande, rättighetsattest, Azure, regeländring eller realdatabearbetning.

Ägaren måste genomföra åtgärden på sin privata Windowsdator (agent-/GitHub-runner får inte hämta eller läsa den verkliga filen). Protokoll:

1. I Utforskaren: bekräfta att den tidigare behörigt erhållna 2582-ZIP-kandidaten i befintlig privat förvaring är den avsedda produkten/leveransen. Kontrollera att den lokala profilens valda föräldrakatalog finns på fast lokal volym, inte är synkad, omdirigerad, nätverksdelad eller reparse-länkad, och att åtkomsten är begränsad till ägaren och normala betrodda system-/administratörsidentiteter. Vid osäkerhet pausa, ingen ACL-/policyändring.
2. Förbered en ny separat lokal katalog under den kontrollerade privata profilen. Använd inte befintlig F03-katalog, repo, OneDrive, Downloads för arkivkopian, USB eller delad yta. Kopiera endast den exakt valda Boden-ZIP-filen; ingen flytt, extraktion eller överskrivning. Om den befintliga OneDrive-filen endast är online kommer den godkända överföringen att läsa/hämta den befintliga OneDrive-kopian till datorn; det är inte en ny providerhämtning. Vid stopp lämna eventuell ofullständig kopia avskild och rapportera status; återkör inte över befintlig fil.
3. Kontrollera exakt kopians byteantal 16 967 303 och SHA-256 `bbd90f391e31e240c86dfc0ee0ac6717e0dc83daf90d44317e5559c5f2a90693` från [historisk pilot](LANTMATERIET_FASTIGHETSINDELNING_PILOT.md). Vanliga interaktiva PowerShell-kommandon `Get-Item -LiteralPath`, `Get-FileHash -LiteralPath -Algorithm SHA256` kan ge lokal verifiering; ingen skriptpolicyändring eller ny kodinstallation. Ingen unzip/SQLite eller indexbyggnad. Om byteantal/hash avviker: STOPP, ingen användning, ingen automatisk korrektion/hämtning.
4. Rapportera endast sanerad status: owner-confirmed private unsynced location, copy-created, size-match och hash-match (true/false; eller ej utfört). Inga fullständiga sökvägar, namn, rådata eller felutskrifter med privata identifierare i GitHub/chat. Kontrollera att OneDrive-originalet lämnats kvar.
5. Även vid byte-/hashmatchning måste G1–G6 bedömas separat innan pilot. Integritetsmatch bekräftar historisk ZIP-byteidentitet, inte rättslig grund, ny aktuell release, operativ isolering, 4 GiB/8 GiB verkställda kvoter, betrodd runtime eller G2/G4/G6. Nästa tekniska implementation/verifiering: syntetisk lokal miljö-/resursisolering och explicit data-/runtimegrind, inte verklig indexkörning.

**Status vid dokumentation:** Ägargodkännande mottaget. Ingen lokal kopia, aktuell hash, lokal ACL-/syncstatus eller Windowsmiljö attesterad. P0/P1 NO-GO. Ingen verklig fil har hämtats till agentmiljö, öppnats, kopierats eller ändrats av GitHub-integrationen.


### Ägarrapporterad lokal ZIP-integritetskontroll (2026-12-16)

[#1600](https://github.com/dahlinrobert-lgtm/Skog/pull/1600) mergad. Ägaren rapporterade lokalt `SizeBytes=16967303`, `SizeMatch=True`, `HashMatch=True`, `Verified=True` från `Get-Item` och `Get-FileHash -Algorithm SHA256` mot den historiska förväntade SHA-256 `bbd90f391e31e240c86dfc0ee0ac6717e0dc83daf90d44317e5559c5f2a90693`. Matchande byteantal och digest är stark evidens för historisk ZIP-byteidentitet och lokal kopia vid mättillfället, men rapporten är ägarens, inte en oberoende attest. Inget aktuellt GPKG/schema, CRC, feature-/paritetsprov eller färskhetsprov. Ingen verklig fil mottagen eller öppnad i agent/runner.

**Nästa avgränsade read-only miljökontroll** (inga datahashar igen, ingen unzip eller filskrivning):
- Inventera den exakta befintliga katalogens volymtyp, filsystem och nuvarande fria utrymme. Kandidat fast lokal NTFS med minst 8 GiB fri fysisk yta; detta är inte kvot.
- Läs filens och katalogkedjans metadata: reparse/offline-flaggor och om sökvägen ligger under någon av användarens kända OneDrive-miljörötter. Frånvaro av sådana varningsindikatorer är inte bevis att alla synk-/backup-/delningsmekanismer saknas.
- Inventera ägare och tillåtande ACL-poster för endast katalogen och ZIP-filen; redovisa bool för nuvarande ägare/system/administratör och antal övriga tillåtande poster, inga konton/SID/sökvägar. Konservativ flaggning för granskning, inte effektiv åtkomstanalys, fullständig ACL-, integritets- eller krypteringsattest. Ingen ändring av ACL, ägare, policy, Defender, sync eller F03. Stopp vid osäkert resultat.
- Ägaren bekräftar att mappen inte synkas/är delad och originalet är kvar. Om osäkerhet kvarstår: kvarhållen custody-grind.
- Efter detta separat syntetisk design och verifiering av Windows-native hård process-/minnesbudget, dedikerad diskbudget/reserv, nätverksfri runtime och stop/recovery; inte bevis genom ledig RAM/disk eller enbart Job Object-design. Ingen faktisk datakörning innan samtliga grindar och uttryckligt pilotmandat.

P0/P1 fortsatt NO-GO. G3 delbevis historisk ZIP-byteidentitet, G2/G4 återstår bland annat custody, G1–G6 ingen ny full PASS.


### Lokal custody-metadata: ägarrapporterat preliminärt PASS (2026-12-16)

[#1601](https://github.com/dahlinrobert-lgtm/Skog/pull/1601) mergad. Ägaren körde de avgränsade interaktiva read-only metadatakommandona och rapporterade:

| Kontroll | Ägarrapporterat lokalt resultat |
|---|---|
| FixedDrive | True |
| NTFS | True |
| FreeGiB | 484.16 |
| PathWarning (reparse/offline) | False |
| InsideKnownOneDrive | False |
| OtherAllowRules (katalog och ZIP) | 0 |

Samtliga förväntade indikatorer matchar. Detta bevisar inte effektiv åtkomst, fullständig ACL/ägare, frånvaro av samtliga synk-/backup-/delningsprogram, kryptering, fullständig säkerhet eller hårt begränsad arbetsvolym. Föregående kommando rapporterade inte faktiskt ACL-ägarskap. Separat ägarbekräftelse om icke-delad/icke-synkad katalog samt att originalet ligger kvar behövs. Ingen ny råfilsimport, unzip, läsning av fastighetsinnehåll eller ändring av lokal säkerhetskonfiguration.

### Nästa beslut: välj verifierbar offline-resursdomän före syntetiskt målmiljötest

- Föredra en redan etablerad betrodd isolerad offline-testmiljö om den kan verifieras och ägaren godkänner den. Inventera i första hand befintlig Windowsutgåva/arkitektur, hypervisor- och virtualiseringsindikatorer, redan tillgängliga virtualiseringsverktyg och om en betrodd befintlig offline VM finns. Ingen installation, start av VM, WSL-aktivering, ny cloud-resurs, policy-/ACL-/brandväggsändring eller adminbehörighet begärs i inventeringen.
- Microsoft [Job Object extended limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information) ger gränser för commit-minne i process/jobb; detta är inte automatiskt full målmiljöminnesattribution inklusive cache/observer, diskbudget eller nätverksgräns. Befintlig [F03 syntetisk Windows-fixture](https://github.com/dahlinrobert-lgtm/skog-infrastructure-control/blob/main/scripts/f03_windows_job_offline.py) använder suspended create/assign/kill-on-close som relevant föregångare, inte aktuell målmiljöattest eller tillstånd att använda F03-runtime.
- Microsoft [NTFS diskquotas](https://learn.microsoft.com/en-us/windows/win32/fileio/disk-quota-limits) är användar-/volymbaserade, inte isolerad workload-katalogkvot, och inkluderar inte all filsystemmetadata. Ändra inte kvoter för ägarens befintliga C:-volym. Separat fast begränsad arbetsvolym är kandidat efter uttryckligt beslut.
- Microsoft [Windows Sandbox edition requirements](https://learn.microsoft.com/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview) anger att Windows Home inte stöds; ingen utgåva eller installerad/konfigurerad Sandbox antas från OS-build. Sandbox eller en VM måste fortfarande bevisa offline nätverksgräns, resursbudget inklusive overhead, custody och kontrollerad avveckling. Enbart installerat verktyg eller aktiverad virtualisering ger ingen full PASS.
- Nästa tekniska implementation efter inventering och miljöval: säker syntetisk verifiering av den valda process-/minnes-/diskdomänen inklusive negativa gränsfall, nätverksfrihet och stop/recovery. Första verifiering av små syntetiska arbetslaster före högre säkerhetsmarginaltest; ingen verklig ZIP/fastighetsdata. Ingen policy-bypass eller olämplig anpassning i stället för verifierbar isolering.

P0/P1 NO-GO. Uppfyllt preliminärt host-/custody-metadata och historisk ZIP-byteidentitet, men inga nya fulla G1–G6-grindar.


### Godkänd read-only Windows capability-inventering (2026-12-17)

Efter mergad #1602 godkände ägaren nästa inventeringssteg, inte nya installationer/VM, verklig pilot eller ändrade krav. [Capability-inventering](../scripts/private_property_pilot_windows_isolation_capability.ps1) är en separat Windows-referens för read-only insamling med normal användare:
- Allowlistad `EditionID` (ingen full registry dump), arkitekturkategori och explicita CIM-flaggor för hypervisor/virtualiseringsfirmware/SLAT/monitor mode; flera CPU-poster måste vara entydiga.
- Filtrerat `Win32_OptionalFeature` för Hyper-V, Sandbox, Virtual Machine Platform och WSL. Aktiverad, inaktiverad, frånvarande, okänd och ej rapporterad skiljs. Se [Microsoft OptionalFeature](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature) och [Win32_Processor](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-processor). Negativa flaggor är en observation, inte utslag om firmware/hårdvarans hela kapacitet.
- Två bool/null standardinstallationsmarkörer för VirtualBox och VMware; saknad markör utesluter inte annan installation. Ingen programstart, WSL-distributionsenumerering, hypervisorstart, datakatalogsökning, filinnehåll, namn/sökvägar/undantagsutskrifter, admin eller nätverk från verktyget. Alla resurs-, isolerings- och pilotflaggor alltid false.
- [Windows CI](../.github/workflows/private-property-pilot-windows-inventory-ci.yml) testar syntetiskt observerade, motsägande, saknade och nekade metadata, redaction och no-go i PowerShell 7/5.1. Agentmiljön saknar PowerShell; parser/test på Windows och PR/main CI återstår vid staging. Ingen installerad hypervisor eller VM används av testerna.

**Ägarens nästa steg:** använd vanliga read-only kommandon direkt i redan tillgänglig PowerShell (inte policy-bypass eller körning av blockerad .ps1). Rapportera bara edition, arkitektur, CIM-indikatorer, utvalda featuretillstånd, och om etablerad betrodd offline VM/virtualiseringsmiljö redan finns. Ägarbekräftelse om privat osynkad/icke-delad katalog och original kvar efterfrågas fortfarande. Ingen ny installation eller konfigurationsändring.

**Beslutsgrind:** befintlig betrodd isolerad miljö kan bli kandidat för en samlad liten syntetisk körning med faktisk 4 GiB minnesdomän, 8 GiB dedikerad diskbudget, minimala rättigheter/ingen nätverksåtkomst och avbrott/recovery. Om befintlig kandidat saknas, dokumentera blockeraren och be om separat beslut om alternativ; ingen automatisk resolution/aktivering eller ändring av F03/pilotkrav. P0/P1 NO-GO.


### Ägarrapporterad capability och miljöbeslut (2026-12-17)

[#1603](https://github.com/dahlinrobert-lgtm/Skog/pull/1603) mergad `82c553e1e072892ff51658786d0ea9e0c7149f23`. [Main Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50099529230), job 154467128982 success, rålogg kontrollerad: exakt checkout samt PASS för metadata/scope/redaction och observerade/mixed/missing/error capability scenarios i både PowerShell 7 och 5.1. CI på GitHub är inte attest av den privata värden.

Ägaren rapporterade följande avgränsade lokala metadata:
| Indikator | Observerat |
|---|---|
| EditionID | Core (Home) |
| Architecture | 9 (x64) |
| HypervisorPresent | True |
| VirtualizationFirmwareEnabled / SLAT / VMMonitorModeExtensions | False / False / False |
| VirtualMachinePlatform InstallState | 1 (enabled) |
| Microsoft-Windows-Subsystem-Linux InstallState | 2 (disabled) |
| Hyper-V-All / Windows Sandbox | Inte rapporterade av filtrerad CIM |

Aktiv hypervisor är observerad; de negativa CPU-flaggorna är inte ensamt tillräckligt bevis att fysisk virtualisering saknas. Microsofts [Hyper-V system requirements](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/system-requirements-for-hyper-v-on-windows) beskriver att hypervisoraktivitet kan påverka rapporterade kravindikatorer. [Windows Sandbox edition requirements](https://learn.microsoft.com/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview) utesluter Home. WSL-komponentstatus är inte fullständig inventering av installerade appar/distributioner, och WSL2:s [host integration and networking](https://learn.microsoft.com/en-us/windows/wsl/faq) måste särskilt bedömas; varken aktivering eller användning är godkänd.

**Beslutsgrind, inte ännu löst:** 
1. Om ägaren har en befintlig betrodd lokal VM/virtualiseringslösning: inventera exakt installerad version/proveniens och VM-konfiguration read-only. Välj endast en isolerad offline testdomän med separerad resursbudget, verifierbar lagring, inga delade kataloger/clipboard/host integration för fastighetsdata och säker avveckling. Först syntetisk test efter separat godkännande.
2. Om ingen befintlig VM finns: identifiera blockerare och föreslå ny betrodd lokal miljö eller separat redan tillgänglig fysisk miljö, med konsekvens-, kostnads-, trust- och installationsbeslut innan åtgärd. Windows Home är inte i sig ett krav på Windowsuppgradering; ingen sådan åtgärd beställd. Ingen ny cloud-resurs, WSL-aktivering, BIOS-/säkerhets-/ExecutionPolicy-ändring eller F03-bypass. Inga säkerhetsfunktioner stängs av för att få kompatibilitet.
3. Ägaren tillfrågad om befintlig VM och bekräftelse av original kvar samt privat icke-delad/icke-synkad katalog; ännu inget sådant svar vid dokumentation. Befintliga 4 GiB/8 GiB-gränser, offline-isolering och G2–G6 bedöms separat. Inga fler identiska syntetiska 200k-prov. P0/P1 NO-GO. Ingen verklig fil öppnad.


### Uppföljning: ingen befintlig lokal VM (2026-12-17)

Efter mergad #1605 bekräftar ägaren att lokal VM saknas och frågar om Google eller Azure. Ingen Windowsuppgradering/installation beslutad. [Readiness-jämförelsen](PRIVATE_PROPERTY_PILOT_RESOURCE_AND_READINESS_20261216.md) föreslår Azure Sweden Central som read-only utredningskandidat med befintligt dokumenterat infrastrukturspår och separat privat/offline workload-design; Google Compute Engine som alternativ, Cloud Shell inte pilotmiljö. Inget molnval, ny kostnad, provisioning, eller molnöverföring av fastighetsdata godkänd ännu. Lokala ZIP och tidigare kontroller bevaras; ägarbekräftelse av osynkad förvaring/originalretention kvar. Alla G1–G6/F03-grindar och P0/P1 NO-GO kvar.
