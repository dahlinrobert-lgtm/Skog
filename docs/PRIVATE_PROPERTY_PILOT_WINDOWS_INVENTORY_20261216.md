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
