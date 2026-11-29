# Nationellt avverkningsarkiv – lagringsdesign och alternativ

**Datum:** 2026-11-28  
**Status:** Designgranskning – ingen lagrings- eller insamlingsändring aktiverad  
**Branch:** `docs/national-harvest-delta-storage-design`

## 1. Beslutspunkt och nuläge

PR #733 publicerade den första verifierade nationella baslinjen efter den stabila insamlingen i Actions #10. PR #734 dokumenterade storleksrisken. Nuvarande `data/national/` omfattar cirka 387 MiB i aktuell trädyta. `latest.json.gz` och senaste fullständiga snapshot är vardera cirka 99,76 MiB, nära GitHubs hårda gräns på 100 MiB.

Koden i `scripts/monitor_national.py` har redan ett feature-baserat historikformat:

- `create_delta()` jämför stabila feature-ID:n och registrerar `added`, `updated` och `removed`.
- Om en ändrad feature har oförändrad geometri utelämnas geometrin från delta-payloaden.
- `apply_delta()` kan rekonstruera ett komplett tillstånd.
- `read_archive_rows()` spelar upp fullständiga snapshots och deltan.
- Fullständiga kontrollpunkter skapas när senaste fulla snapshot är minst 30 dagar gammal.
- `latest.json.gz` skrivs alltid som en komplett aktuell kopia.

Det finns också ett återanvändbart Azure-mönster i `scripts/viltdata_azure_archive.py` och `.github/workflows/viltdata-azure-archive.yml`: create-only upload, manifest med kontrollsummor, djup audit och restore. Det verktyget är dock källspecifikt och ska inte kopieras blint. Azure-identiteten som det använder har bred Storage Account-scope och delas med andra flöden.

**Arkitekturklassning:** återanvänd befintligt nationellt delta-/checkpoint-format och återanvänd principerna/testmönstren från Viltdata-arkivet. Utöka med ett källspecifikt Azure-arkiv. Skapa inte en parallell snapshotmotor.

## 2. Alternativ

### A. Full snapshot vid varje körning

Varje körning sparar en komplett gzip-komprimerad kopia.

**Fördelar**
- Enkel återställning och felsökning.
- Varje datum är fristående.
- Låg risk för trasiga delta-kedjor.

**Nackdelar**
- Hög lagrings- och överföringskostnad.
- Många nästan identiska kopior.
- Git-historik växer snabbt när stora filer uppdateras.

**Bedömning:** behåll endast som kontrollpunkt/baslinje, inte som enda format.

### B. Full baslinje + förändringsdelta + periodiska kontrollpunkter

En fullständig baslinje följs av förändringsfiler. Varje delta innehåller tillagda, ändrade och borttagna käll-ID:n samt nödvändiga attribut/geometrier. En full kontrollpunkt skapas periodiskt eller när delta blir oproportionerligt stort.

**Fördelar**
- Bygger vidare på befintlig implementation och tester.
- Historiken visar exakt vad som ändrades mellan två kompletta observationer.
- Betydligt mindre lagring när få poster ändras.
- Återställning kan göras från närmaste kontrollpunkt och framåt.

**Nackdelar**
- Återställning kräver korrekt kedjeordning och verifiering av varje länk.
- En saknad eller korrupt deltafil kan bryta rekonstruktionen.
- Borttagningar måste bara accepteras från en fullständig, stabil källinventering.

**Bedömning:** rekommenderat grundformat. Behåll 30 dagar som initial kontrollpunktsregel, men mät faktiska delta-storlekar och lägg till en storleks-/kedjelängdsgrind innan frekvensen ändras.

### C. Innehållsadresserade objekt / deduplicering

Spara varje feature-version som ett separat objekt identifierat av SHA-256. Snapshotmanifest pekar på hashade objekt. Oförändrade features delas mellan snapshots och lagras bara en gång.

**Fördelar**
- Kan minska lagringen ytterligare när samma objekt återkommer i många snapshots.
- Immutable objekt och tydlig integritetskontroll.
- Snapshotmanifest kan vara mycket små.

**Nackdelar**
- Betydligt mer komplex indexering och återställning.
- Kräver referenshantering, orphan-detektering och kontrollerad garbage collection.
- Feature-filer kan bli många små blobbar; transaktions-/listkostnader och driftkomplexitet kan överstiga besparingen.
- Geometri/attribut måste kanoniseras stabilt för att hashning ska bli deterministisk.

**Bedömning:** intressant optimering först när mätningar visar att B inte räcker. Bör inte införas som första migrering.

### D. Databas som enda historikarkiv

Lagra varje feature-version och tidsintervall i en relations-/geodatabas.

**Fördelar**
- Effektiva frågor efter ID, geografi och giltighetstid.
- Bra för kundnära API och analys.

**Nackdelar**
- Databasbackup är inte samma sak som oföränderligt råarkiv.
- Kräver schema-/migrationsförvaltning och drift.
- Kan blanda ihop källans originalobservationer med härledda produktdata.

**Bedömning:** databasen kan senare vara en läsoptimerad/curated vy. Den ska inte ersätta oföränderliga källsnapshots eller manifest.

## 3. Rekommenderad målmodell

**Azure Blob som arkiv för råa nationella observationer; GitHub för kod, tester, dokumentation och små manifest/pekare.**

Föreslagen struktur (namn är designförslag, inte skapade resurser):

```text
skogsstyrelsen-harvest/
  manifests/
    latest.json
    <snapshot-id>.json
  checkpoints/
    <snapshot-id>.json.gz
  deltas/
    <snapshot-id>.json.gz
```

Manifest för varje observation bör innehålla minst:

- `source_id`, produkt/lager och schema-/formatversion
- `snapshot_id`, `run_id`, `checked_at`, källa och exakt scope
- `status=complete` samt evidens för två identiska ID-inventeringar
- antal förväntade/hämtade objekt och diagnostik
- typ: `baseline`, `checkpoint` eller `delta`
- föregående snapshot-ID och bas-/parent-ID
- filnamn, komprimerat byteantal och SHA-256
- resultatets kanoniska tillståndshash efter rekonstruktion
- antal tillagda, ändrade och borttagna poster

`latest.json` är en liten pekare till senaste kompletta snapshot/manifest, inte en ny 100 MiB fullständig kopia. Den ska publiceras atomiskt efter att payload och manifest har skrivits och lästs tillbaka. Historiska payloads ska vara create-only/immutable. Om pekaren versionshanteras ska tidigare pekarversioner kunna granskas.

## 4. Regler för säker delta-historik

1. Ett delta får bara skapas från föregående **kompletta** tillstånd med samma källprodukt, schema och scope.
2. `removed` får endast beräknas efter komplett hämtning, noll saknade/duplicerade/oväntade ID:n och identiska före-/efterinventeringar.
3. `partial`, `failed`, ändrad inventering eller schema-/scopebyte publicerar inget nytt latest-manifest och skapar inget delta.
4. Varje delta anger exakt parent-/base-ID, parent-hash och förväntad resultat-hash.
5. Rekonstruktion validerar att varje parent finns, att ordningen är entydig och att antal/hash efter varje steg stämmer.
6. Saknad eller korrupt länk gör rekonstruktionen till `failed`; systemet får inte hoppa över filen eller tolka den som tom.
7. Kontrollpunkt skapas minst var 30:e dag som initial regel, och tidigare om kedjan når en beslutad maxlängd eller deltafilen blir större än en konfigurerad andel av full snapshot.
8. Första baslinjen är tyst: inga historiska larm genereras.
9. Originaldata och befintliga Git-snapshots/historik bevaras. Ingen Git-historikomskrivning eller radering ingår.

## 5. Lagrings- och kostnadsoptimeringar i rätt ordning

1. **Ta bort den stora redundanta latest-kopian ur framtida Git-publicering** genom att ersätta den med en liten manifestpekare först när alla konsumenter och återställningsvägar verifierats. Befintliga Git-filer lämnas orörda.
2. **Använd befintligt deltaformat** och mät full-/delta-byte per körning. Nuvarande kods format är redan komprimerat gzip; byt inte komprimeringsformat utan benchmark.
3. **Mät ändringsgrad och delta/full-kvot** över flera kompletta körningar. Välj kontrollpunktsintervall från verkliga data, inte antaganden.
4. **Överväg innehållsadresserad feature-lagring** endast om mätning visar betydande återkommande duplicering efter deltaformatet.
5. **Håll råarkiv och sök-/kundvy separata.** GeoParquet eller databas kan användas för analyser och frågor, men inte som ersättning för originalarkivet.

## 6. Föreslagen genomförandeordning och grindar

### Fas 1 – read-only benchmark och rekonstruktionsgranskning

- Granska nuvarande arkivkedja från verkliga gzip-filer, inte bara enhetstester.
- Mät fullstorlek, delta-storlek, ändringsgrad, kompressionsgrad och rekonstruktionstid.
- Testa saknad, korrupt, duplicerad och felordnad delta; verifiera att inget latest-tillstånd publiceras vid fel.
- Kontrollera om `latest.json.gz` har externa konsumenter.
- Dokumentera byte-exakt eller kanonisk hash-jämförelse mellan återställt tillstånd och ursprungligt fullständigt uttag.

### Fas 2 – Azure-förberedelse utan källdata

- Bestäm separat container och separat least-privilege-identitet eller containeravgränsad RBAC. Återanvänd inte den gemensamma Storage Account-scope-identiteten utan ny konsekvensanalys.
- Kör endast syntetiskt write/readback/audit/restore-test.
- Verifiera region, nätverks-/åtkomstpolicy, versionering/soft delete, kostnadsnivå och behörighet.
- Inga riktiga källdata laddas upp innan rättighetsbedömningen för historisk lagring är dokumenterad.

### Fas 3 – parallell pilot

- Låt Git-publiceringen fortsätta oförändrad.
- Arkivera en eller flera kompletta observationer parallellt i Azure först efter rättighets- och behörighetsgrind.
- Kör djup audit och återställ minst en kontrollpunkt samt alla efterföljande deltan.
- Jämför återställt innehåll mot originalets SHA-256/kanoniska tillståndshash.

### Fas 4 – kontrollerad övergång

- Efter godkänd pilot: GitHub behåller liten pekare/manifest och koden; Azure blir auktoritativt råarkiv.
- Stäng inte av Git-publiceringen förrän återställning, audit, konsumenter och drift är verifierade.
- Behåll tidigare Git-snapshots och historik.

## 7. Öppna frågor / ej verifierat

- Storleken på verkliga deltafiler och andelen objekt som ändras per körning är inte mätt här.
- Det är inte verifierat att senaste arkivkedjan går att återställa byte-/hash-exakt från GitHub-binära filer.
- Gzip-binärernas interna innehåll har inte oberoende granskats efter PR #733.
- Azure-container, separat identitet/RBAC, källspecifik upload/readback/restore är inte etablerade.
- Rätt till permanent historisk lagring av exakt Skogsstyrelsen-produkt är inte dokumenterad i denna designgranskning.
- Externa konsumenter av `data/national/latest.json.gz` har ännu inte verifierats fullständigt.

**Nästa konkreta steg:** genomför Fas 1 som en read-only granskning/benchmark av befintliga filer och deltafunktioner. Ändra inte insamlingsschema, publicering, Azure-resurser eller källrättighetsstatus innan resultatet är dokumenterat och granskat.


## 8. Verifierad read-only-granskning och återspelningsskydd (2026-11-28)

PR [#739](https://github.com/dahlinrobert-lgtm/Skog/pull/739) införde ett read-only-verktyg för att läsa de faktiska gzip-filerna, återspela full-/delta-kedjan och jämföra resultatet med `latest.json.gz`. PR [#740](https://github.com/dahlinrobert-lgtm/Skog/pull/740) gjorde den ordinarie återspelningsfunktionen fail-closed. Båda är mergade till `main`.

Read-only-audit [run #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46162316748) avslutades `success` och rapporterade:
- 3/3 daterade snapshots giltiga; 2 fulla och 1 delta.
- 133 468 features i senaste tillståndet.
- Samtliga kedjelänkar kunde återspelas och `latest.json.gz` matchade det sista daterade tillståndet.
- Kanonisk SHA-256 för senaste rekonstruerade tillståndet: `af8d363731b38cdc82286cda6a5b2547b0871546ef08583f9938c1dfe199e60a`.
- 0 auditfel.

Storleksmätningen visar att deltafilen från 2026-11-01 är 96 754 321 byte (92,27 MiB), medan fullsnapshoten 2026-10-24 är 99 824 572 byte (95,20 MiB): endast cirka 3,1 % mindre. Deltat omfattar 105 234 tillagda, 16 199 ändrade och 104 738 borttagna objekt, vilket visar hög omsättning mellan de två observationerna. Fullsnapshoten 2026-11-28 är 104 609 996 byte (99,76 MiB). De tre daterade filerna omfattar tillsammans 301 188 889 byte komprimerat. Detta är ett litet observerat urval och räcker inte för att välja ett nytt checkpoint-intervall.

Auditens rekonstruktion är en kanonisk tillståndsrekonstruktion, inte en byte-för-byte-jämförelse av ursprunglig gzip-payload. Ingen separat oberoende restore av råpayload till annat lagringssystem har genomförts.

### Fail-closed-skydd

PR #740 ändrade `read_archive_rows()` så att den avbryter om en daterad gzip/JSON-fil är oläsbar, saknar `checked_at`, har duplicerad tidsstämpel, saknar fullständig feature-lista, refererar till saknad/ogiltig delta-bas eller har felaktigt feature-antal före/efter återspelning. Regressionstester täcker korrupt fil, saknad bas och felaktig efterräkning.

PR-körningarna för #740:
- [Nationwide planned harvest archive #11](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46162316787): testjobbet `success`; arkivjobbet `skipped` eftersom PR-event inte ska köra insamling.
- [Snapshot storage tests #618](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46162316724): `success`.
- [Read-only archive audit #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46162316748): `success`.

Skyddet är verifierat i CI, men en schemalagd insamling från uppdaterad `main` efter merge har ännu inte observerats. Ingen produktionssnapshot eller historik ändrades av PR #739 eller #740.

### Uppdaterad fasbedömning

Fas 1 read-only benchmark och rekonstruktionsgranskning är genomförd för nuvarande tre daterade snapshots. Den visar att deltaformatet hittills ger begränsad komprimerad besparing. Behåll befintligt format och 30-dagars checkpoint tills fler kompletta observationer finns; optimera inte enbart på detta lilla urval.

Nästa steg är att inventera alla läsare av `data/national/latest.json.gz` och `data/national/snapshots/`, därefter utreda separat least-privilege Azure-behörighet och endast syntetiskt write/readback/audit/restore-test. Ingen riktig källdata flyttas innan rättigheten till permanent historisk lagring är dokumenterad. Befintlig Git-publicering och historik ska fortsätta oförändrat.


## 10. Konsumentinventering och påverkan på latest-pekare (2026-11-28)

Kodsökning på aktuell main identifierade endast producenten scripts/monitor_national.py, dess workflow .github/workflows/national-monitor.yml, read-only-audit scripts/audit_national_archive.py och motsvarande tester som direkta beroenden av data/national/latest.json.gz / data/national/snapshots/. Ingen intern runtime-konsument i webb- eller kundgränssnitt hittades.

De befintliga lokala pilotflödena använder i stället data/latest.json/data/latest_web.json; AFO-dashboarden använder data/national_afo_dashboard.json från alg-grasmyr. Dessa är separata produkter och får inte påverkas av migreringen.

Detta är endast en inventering av indexerad kod i detta repo. Externa konsumenter och andra repos är inte täckta. Slutsatsen är därför att en liten manifestpekare kan utredas, inte att latest-payloaden kan tas bort redan nu. Producent, audit, workflow och tester måste migreras tillsammans med versionssatt manifestformat och verifierad restore. Befintlig Git-publicering ska fortsätta oförändrad tills Azure-pilotens write/readback/audit/restore är godkänd.


## 11. Separat Azure-identitet och container-RBAC – designförslag (2026-11-28)

Efter konsumentinventeringen i avsnitt 10 finns ett separat designförslag i [NATIONAL_HARVEST_AZURE_IDENTITY_DESIGN.md](NATIONAL_HARVEST_AZURE_IDENTITY_DESIGN.md). Förslaget använder separata OIDC-identiteter för skrivning respektive audit/restore och begränsar behörigheten till en dedikerad container. Writer-rollen ska sakna delete-behörighet; exakta Azure `dataActions` måste verifieras med negativa tester innan tilldelning. Resource Group, container, identiteter, RBAC och GitHub environment är ännu inte skapade eller live-verifierade. Befintlig gemensam identitet och nuvarande Git-publicering lämnas oförändrade. Nästa steg är Azure-inventering och uttryckligt godkännande före någon resursändring.


## 12. Första nationella körning efter fail-closed-merge och identitetsdesign (2026-11-28)

[Actions #12](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46164053008) kördes på `main`-commit `fc939ecad5cf6f90e87f87e22ea1efcd517e730d` efter merge av PR #740 och avslutades `completed/success`. `test`- och `archive`-jobben passerade, inklusive safeguards-testet, nationell hämtning och skapande/uppdatering av data-PR. Denna körning ger första verifieringen av den nya fail-closed-återspelningskoden i en riktig nationell insamlingskörning. Jobbsammanfattningen som granskats innehåller inte objektantal eller data-PR-nummer; dessa är inte fastställda i denna dokumentationsnotering.

PR #743 är mergad och dokumenterar separat OIDC writer/reader med containeravgränsad behörighet. Ingen Azure-resurs eller identitet har ännu skapats. Nästa steg är read-only-verifiering i Azure Portal/CLI av Resource Group och befintlig container, följt av separat godkännande innan resurser eller RBAC ändras. Nuvarande Git-publicering och historik lämnas orörda.


## 13. Azure-pilot: läsaridentitet live-verifierad (2026-11-28)

Den separata läsaridentiteten är nu live-verifierad från GitHub Actions. [Reader OIDC smoke test, run #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175296730) avslutades `success` (job `reader-smoke-test`, job-id `141072512996`).

Verifierade steg och loggevidens:
- GitHub OIDC-token hade issuer `https://token.actions.githubusercontent.com`, avsett immutable subject för miljön `national-harvest-archive` och audience `api://AzureADTokenExchange`.
- Azure CLI-inloggning lyckades med den dedikerade reader-klientidentiteten `6348d03f-5b10-45b8-8e50-40022b901b49`.
- Läsaren kunde lista containern `skogsstyrelsen-national-harvest`; listningen returnerade 0 blobbar vid kontrolltillfället.
- Försök att ladda upp ett syntetiskt testobjekt nekades och klassificerades som behörighetsavslag. Loggen avslutades med `PASS: container listing succeeded and blob upload was denied.`

Detta verifierar OIDC-inloggning, containerlistning och negativ skrivbehörighet för läsaren. Det verifierar inte writer-identiteten, fullständig audit/restore, eller att containerinnehåll kan användas för produktionsarkivering. Writer-testet har ett separat workflow och måste köras separat.

### Aktuell Azure-pilotstatus

- Dedikerad reader: containeravgränsad `Storage Blob Data Reader`; OIDC smoke test godkänt i run #3.
- Dedikerad writer: separat OIDC-identitet med egen containeravgränsad anpassad roll som medger listning/läsning/skrivning men inte delete; rolltilldelningen har verifierats via Azure CLI. **Live OIDC write/readback/deny-delete-test godkänt i run #1; se avsnitt 14.**
- Den anpassade writer-rollens `blobs/write` tillåter även overwrite på behörighetsnivå. Workflowets `--overwrite false` är klientbeteende, inte en RBAC-garanti om create-only. Detta måste hanteras i separat design/test, exempelvis med versions-/immutability-kontroller, innan arkivet betraktas som skyddat mot överskrivning.
- Inga riktiga Skogsstyrelsen-data har laddats upp. Rätt till permanent historisk lagring, kommersiell användning och kundvisning är fortfarande separata, ej godkända grindar.
- Git-publicering, befintliga snapshots och produktionsinsamling är oförändrade.

**Nästa steg:** utred overwrite-/immutability-skydd och genomför samlat syntetiskt audit/restore-test. Rör inte verkliga källdata innan permanent historisk lagringsrätt har dokumenterats.


## 14. Azure-pilot: writer OIDC live-verifierad (2026-11-28)

[Writer OIDC smoke test run #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46175605189) avslutades `success` den 2026-11-28 (job `writer-smoke-test`, job-id `141073450305`). Loggen verifierar:
- Azure OIDC-inloggning lyckades med den dedikerade writer-klientidentiteten `67c08a68-0d58-4968-bb70-e3ed81b2c036`; issuer, subject för `national-harvest-archive` och audience stämde.
- En syntetisk blob laddades upp till den privata containern `skogsstyrelsen-national-harvest` via Entra/OIDC.
- Blobben lästes tillbaka. SHA-256 var identisk: `e5fc972d727a52b6d2119f99d563377b3b381ba7e2725651603f4b2c7e42cf41`.
- Försök att radera samma blob nekades och klassificerades som behörighetsavslag.
- Testblobben lämnades kvar för audit: `synthetic/writer-oidc-smoke-46175605189.txt`.

Därmed är writer-identitetens OIDC-login, upload, readback-integritet och negativa delete-test live-verifierade. Tillsammans med reader run #3 är separationen reader-read-only respektive writer-write-without-delete verifierad med syntetiska tester.

### Kvarstående säkerhetsgrindar

- **Overwrite:** writer-rollens `blobs/write` omfattar fortfarande möjligheten att skriva över existerande blobbar. `--overwrite false` i testworkflowet förhindrar endast oavsiktlig overwrite i klientkommandot; det är inte en RBAC-begränsning. Testa och besluta om versionshantering, immutability/WORM eller annan server-side kontroll innan arkivet används för historiskt originalmaterial.
- **Audit/restore:** writer-smoketestet bevisar readback av ett enskilt syntetiskt objekt, inte full arkivmanifest-audit, återställning av snapshot/delta-kedja eller oberoende restore.
- **Rättigheter:** ingen riktig Skogsstyrelsen-data har laddats upp. Permanent historisk lagring, kommersiell användning och kundvisning kräver separata dokumenterade bedömningar.
- Befintlig Git-publicering, nationell insamling och snapshots är oförändrade.

**Nästa konkreta steg:** utred server-side overwrite-/immutability-skydd med kostnads- och återställningskonsekvenser; därefter bygg och kör ett syntetiskt end-to-end audit/restore-test med manifest och kontrollsummor. Först därefter kan en separat rättighetsgrind tas upp. Ingen produktionsdata får flyttas dessförinnan.

## 15. Syntetisk Azure-kedja och oberoende reader-inventering verifierade (2026-11-28)

Den korrigerade workflow-versionen efter PR [#756](https://github.com/dahlinrobert-lgtm/Skog/pull/756) har nu genomfört det syntetiska end-to-end-testet.

- [National harvest archive Azure synthetic WORM chain test #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181104835) avslutades `completed/success` på `main`-commit `4ba4f18eb013373e3f97ed0881ee5871140d5b4d`.
- Lokal fixture byggdes med manifest `synthetic_only=true` och `source_data_used=false`. Arkiv-auditen rapporterade `status=ok`, tre giltiga snapshots (en full och två deltas), inga auditfel och att `latest` motsvarar sista daterade snapshoten.
- Dedikerad writer-OIDC `67c08a68-0d58-4968-bb70-e3ed81b2c036` loggade in. Fem objekt laddades upp under `synthetic/worm-chain-46181104835/`: fyra dataobjekt (latest, fullsnapshot och två deltafiler) samt manifest.
- Samtliga fem objekt lästes tillbaka. Manifestet jämfördes byte-för-byte med `cmp`; fixture-verifieringen rapporterade `status=ok`, `objects_verified=4`, tre giltiga snapshots, en full och två deltas, inga auditfel och samma rekonstruerade latest-tillstånd.
- Oberoende [reader read-only inventory #4](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181295124) avslutades `completed/success`. Dedikerad reader-OIDC `6348d03f-5b10-45b8-8e50-40022b901b49` kunde lista containern utan skriv-/policy-/rolloperationer.
- Inventeringen visade exakt sex objekt i containern: de fem objekten under `synthetic/worm-chain-46181104835/` samt den tidigare `synthetic/writer-oidc-smoke-46175605189.txt` (69 byte). Inga andra objekt redovisades.

### Vad testet bevisar – och inte bevisar

Detta verifierar syntetisk uppladdning, OIDC-separation, byte-for-byte-readback av manifest, kontrollsumme-/manifestbaserad fixture-audit och att reader-identiteten kan inventera alla befintliga objekt. Det visar **inte** server-side WORM-skydd: ingen immutability-policy var aktiverad eller ändrad, inget overwrite-försök mot en aktiv policy gjordes och inget WORM-delete-skydd testades. Writer-rollens delete-denial är fortfarande RBAC, inte belägg för WORM. 

Ingen riktig Skogsstyrelsen-data har använts eller laddats upp. Ingen Azure-policy, RBAC, Storage Account-inställning eller produktionsinsamling har ändrats. Git-publicering och befintliga snapshots är oförändrade.

## 14. Azure WORM read-only-förkontroll verifierad (2026-11-28)

Cloud Shell-förkontrollen och reader-inventering #5 har verifierat aktuellt Azure-läge. Se detaljerad evidens och exakt objektlista i `docs/AI_HANDOVER.md`, avsnittet ”Azure WORM read-only-förkontroll verifierad”. Sammanfattning:
- Rätt konto/container; ingen aktiv container immutability policy eller legal hold; containern privat och lease unlocked.
- Blobversionering och 14 dagars blob-/container-soft-delete är aktiverade. Accountens public network access är Enabled/default network action Allow; ingen nätverksändring gjordes.
- Reader har container-scope Storage Blob Data Reader. Writer har container-scope custom role med container read och blob read/write, utan delete-action. Blob write kan fortfarande overwrite på RBAC-nivå; WORM server-side overwrite-skydd är ännu inte testat.
- Shared `skogskoll-github-actions` har Storage Blob Data Contributor på Storage Account-scope och ska lämnas orörd.
- [Reader inventory #5](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46181738249) lyckades och visade exakt samma sex dokumenterade syntetiska BlockBlob-objekt som run #4.

**Nästa beslutspunkt:** separat uttryckligt godkännande av eventuell kort olåst container-level WORM-policy. Den gäller hela containern, inklusive de sex befintliga objekten. Presentera retention, testfönster, overwrite-negativtest, hash- och restore-kontroller samt eftertestets policyhantering innan godkännande. Ingen låsning, radering/cleanup, RBAC-/kontoändring eller uppladdning av riktiga källdata.

---

**Nästa konkreta steg:** presentera en separat beslutspunkt för kort olåst container-level WORM-policy med retention, påverkan på alla sex blobbar, testfönster, overwrite-negativtest och restore-plan. Kräv uttryckligt godkännande innan policy skapas. Ingen låst policy ingår.


## 16. Olåst container-level WORM-policy aktiverad – overwrite-test återstår (2026-11-28)

Efter separat godkännande skapades en container-level time-based immutability policy för stskogkolldata/skogsstyrelsen-national-harvest.

- Förkontroll omedelbart före aktivering: rätt subscription/account/container; hasImmutabilityPolicy=false, hasLegalHold=false, container privat och lease Available/Unlocked.
- Azure CLI create och efterföljande read-back bekräftade retention 1 dag, state=Unlocked, append-write flags null. Policy ETag: 8df4d86f534b96a.
- Policyn omfattar hela containern och därmed även de sex befintliga syntetiska blobbarna. Ingen riktig källdata fanns i den dokumenterade reader-inventeringen.
- Ingen låsning, blob-delete, cleanup, RBAC-/konto-/nätverksändring eller produktionsmigrering har genomförts.

**Teknisk status:** policykonfiguration verifierad; server-side overwrite-skydd ännu ej verifierat. Olåst container-WORM ger inte delete-skydd. Delete denial från writer-identitet ska fortsatt klassas som RBAC.

**Nästa steg:** workflowet ska efter uppladdning av en ny syntetisk kedja vänta minst 40 sekunder, försöka skriva ändrade bytes till samma latest.json.gz-blob med overwrite aktiverat, kräva felkod BlobImmutableDueToPolicy, och läsa tillbaka originalet för cmp-verifiering. Därefter full manifest/SHA-256/restore-audit med reader. Policyn ska inte låsas eller tas bort som del av detta test.


## 17. Azure server-side WORM overwrite verifierat – syntetiskt test #3 (2026-11-28)

[Nationellt avverkningsarkivets syntetiska Azure WORM-kedjetest #3](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46182519266) avslutades `completed/success` efter merge av PR #759.

Verifierade resultat från jobbloggen:
- Lokal fixture-audit: `status=ok`, exakt en full snapshot och två deltas.
- Dedikerad writer-OIDC loggade in och laddade upp fem syntetiska objekt under `synthetic/worm-chain-46182519266/`.
- Efter 40 sekunder nekade Azure overwrite av samma `latest.json.gz` med exakt `BlobImmutableDueToPolicy`.
- Originalblobben lästes tillbaka och `cmp` bekräftade oförändrade bytes.
- Manifestet jämfördes byte-för-byte efter restore.
- Fixture-verifiering: `status=ok`, `objects_verified=4`, en full snapshot, två deltas och inga auditfel. Hela kedjan återställdes byte-för-byte.

**Slutsats:** server-side overwrite-skyddet är verifierat för den olåsta container-level WORM-policyn. Detta bevisar inte delete-skydd; olåst container-WORM ger inte sådant skydd. Ingen delete, cleanup, policyändring/låsning, RBAC-/konto-/nätverksändring, källdatauppladdning eller produktionsmigrering skedde.

**Nästa steg:** separat read-only reader-inventering efter test #3, dokumentera exakt containertillstånd och besluta separat om fortsatt hantering av den olåsta policyn. Ingen automatisk låsning, policyborttagning eller cleanup.


## 18. Post-test reader-inventering #6 verifierad (2026-11-28)

[Azure reader read-only inventory #6](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/46183045642) lyckades med dedikerad reader-OIDC.

- Exakt 11 BlockBlob-objekt listades: sex tidigare dokumenterade objekt samt fem nya från WORM chain run #3 under `synthetic/worm-chain-46182519266/`.
- Inga andra objekt redovisades.
- ARM container-read returnerade `hasImmutabilityPolicy=true`, retention en dag, `state=Unlocked`, `hasLegalHold=false`, lease `Available` och `publicAccess=None`.
- Policy ETag var fortsatt `8df4d86f534b96a`.

Detta verifierar post-run-3 inventering och att reader-identiteten kan läsa policy-/legal-hold-status med sin container-read-behörighet utan skrivoperationer.

**Samlad teststatus:** syntetisk upload, server-side overwrite denial med `BlobImmutableDueToPolicy`, byte-for-byte-readback av original, manifest/SHA-256-audit, full-/deltakedje-restore och oberoende reader-inventering är verifierade. Testet omfattar inte WORM-delete-skydd; policyn är olåst.

**Nästa beslut:** separat hantering av aktiv olåst policy. Ingen låsning, policyborttagning, cleanup eller produktionsmigrering sker utan nytt uttryckligt beslut. Rättighetsbedömning för permanent historisk lagring och kundvisning är fortsatt separat.


## 19. PM-027 inventory #64 – payloadintegritet och lämplig verifieringskadens (2026-11-29)

[PM-027 inventory #64](https://github.com/dahlinrobert-lgtm/skogskoll-project-manager-history/actions/runs/46300873854) bekräftar live att freshness-separationen fungerar. Den visar samtidigt varför payload-readback inte ska läggas i den vanliga PM-inventoryn:

- `data/national/latest.json.gz`: 104 600 699 byte = 99,755 MiB. GitHubs dokumenterade hårda filgräns är 100 MiB (104 857 600 byte); marginalen är endast 256 901 byte, cirka 0,245 MiB.
- Senaste manifestpekade snapshot är ett delta på 46 183 byte. `data/national/` omfattar enligt aktuell storage-inventering cirka 387 MiB totalt.
- PM-029 kör inventory var femte minut i aktiva fönster (vardagar 16:00–01:00, helger 10:00–01:00) och varje timme utanför. Det motsvarar cirka 993 schemalagda insamlingskörningar per vecka eller cirka 4 315 per genomsnittsmånad.
- Om varje PM-inventory skulle läsa tillbaka endast `latest.json.gz` blir överföringen cirka 451 GB per månad med nuvarande filstorlek. Det är inte en rimlig placering för payloadkontrollen.
- En separat kontroll efter de två nationella publiceringarna per månad skulle läsa cirka 209 MB/månad för latest-state. Därtill kommer arkivsnapshoten: ett fullständigt checkpoint är i storleksordningen 100 MiB, medan ett delta i inventory #64 var 46 KB. Grov planeringsnivå blir cirka 314 MB/månad vid en full checkpoint och en delta-publicering; faktisk volym ska mätas.

### Befintlig audit och saknad kontroll

`scripts/audit_national_archive.py` gör redan en read-only fullständig gzip-/JSON-läsning av daterade snapshots och `latest.json.gz`, återspelar full-/delta-kedjan, jämför rekonstruerat senaste tillstånd med latest och rapporterar lagringsstorlekar. Den jämför däremot inte de komprimerade filernas faktiska byteantal och SHA-256 med `data/national/latest-manifest.json`.

`.github/workflows/national-archive-readonly-audit.yml` körs vid relevanta PR:er och manuellt (`workflow_dispatch`), men har ingen `push`-trigger för publicerade data på `main`.

### Implementationsstatus – push-trigger (2026-11-29)

En avgränsad implementation pågår i branch `feat/national-archive-push-audit`: workflowet behåller PR- och manuell trigger och kompletteras med `push` på `main` filtrerad till `data/national/**`. Behörigheten förblir `contents: read`. PM-027 fortsätter vara metadata-only. PR-kontroller och en första push-utlöst livekörning efter merge återstår.

### Rekommenderad lösning

1. Behåll PM-027 inventory metadata-only. Lägg inte payload-readback i PM-collectorn eller dashboardens vanliga 5-minuterskadens.
2. Utöka befintliga `scripts/audit_national_archive.py` med kontroll av manifestets `latest_complete_state` och `archive_snapshot`: säker sökväg, faktisk filstorlek och SHA-256 över de komprimerade byten. Kontrollera även gzip-integritet och behåll befintlig full-/delta-/latest-rekonstruktion.
3. Lägg till en read-only `push`-trigger i `national-archive-readonly-audit.yml` för `data/national/**`, så att auditen körs efter publicering på `main`. Behåll `workflow_dispatch` för kontrollerad manuell körning och PR-trigger för tester.
4. Rapportera hash-/storleksresultat separat från completeness, freshness och rättighetsstatus. Fel ska ge failed audit och artifactevidens; får inte skriva, reparera eller ersätta källdata.
5. Mät faktisk runtime och överföring. Full auditens nuvarande checkout omfattar hela nationella arkivträdet (cirka 387 MiB), så förväntad publiceringskadens är viktig. Optimera checkout först om benchmark visar behov.

**Grindar:** detta är en designrekommendation, inte implementerad kod. Ingen ändring har gjorts i insamling, snapshots, Git-historik, PM-adaptern, Azure eller kundvisning. Riktiga avverkningsdata ska inte flyttas till Azure förrän rättighetsbedömningen för permanent historisk lagring och kopiering är separat godkänd. Den befintliga Azure WORM-piloten är syntetisk.

**Nästa konkreta steg:** implementera och testa manifestbaserad byte-/SHA-256-verifiering i den befintliga read-only-auditen och kör den manuellt mot `main` innan push-triggern aktiveras.