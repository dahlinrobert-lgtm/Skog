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
