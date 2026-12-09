# Privat topologisk fastighetsgranskning – Luleå och Boden

**Status 2026-12-09:** Merged to `main` in PR #1197, merge commit
`64ea49b62f39bb006c7fc1422d53119aa49a7fa2`. The manual `workflow_dispatch`
run [48391939683](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48391939683)
completed successfully from `main`. Spatial matching reported `complete` for
1,631 events and selected 37 diffuse events for private topology review. The
private CSV and manifest were published to Azure container
`lantmateriet-fastighetsdata` using delivery ID
`cadastre-review-run-48391939683`. CSV size: 35,964 bytes; SHA-256:
`eb108a5d2372c9a9e430507fcd3bcafcaead21cd6f687f72217afd4650f06e9b`.
The workflow reported no list, overwrite, or delete operations and removed its
local private output directory. No GitHub Actions artifact was created. The
CSV has not yet been manually reviewed in Lantmäteriet Min karta; its source
attributes are not legally verified property designations.

## Syfte och avgränsning

Skapa en privat CSV för manuell kontroll i Lantmäteriets Min karta av de 37
diffusa händelser där ingen av de flera fastighetskandidaternas summerade
featurevisa eventandel når 75 procent. Urvalet räknas om från den fasta,
kompletta 1 631-händelsebaslinjen och de färska, validerade kommunpaketen för
Luleå (2580) och Boden (2582). Exporten är inte en automatisk fastighetsbestämning.

## Källfält och semantik

Läsaren behåller följande källfält när de finns i GeoPackage-lagret
`registerenhetsomradesyta`:

- `kommunkod`, `kommunnamn`, `trakt`, `block`, `enhet`
- `etikett`, `omradesnummer`, `samjelittera`

Exporten innehåller också källans `registerenhetsreferens`, `objektidentitet`,
`objekttyp`, paketkommun, lager och FID samt händelsens käll-ID, datum och
kommunuppgifter. Referensen är en registerenhetsnyckel, inte en
fastighetsbeteckning. `etikett` och komponenterna återges exakt från källan;
ingen parser, normalisering eller juridisk tolkning görs. Fält som saknas i ett
källpaket lämnas tomma och måste kontrolleras manuellt.

CSV:n har en kontrollkolumn `manual_min_karta_check=NOT_CHECKED`. Användaren
bekräftar själv vilka beteckningar som går att slå upp och vilken topologisk
relation som faktiskt gäller.

## Privat leverans

Det manuella workflowet kräver tre separata bekräftelser:
- spatial analys av den fasta baslinjen,
- färsk temporär Lantmäteriet-download för 2580 och 2582,
- skapande och privat publicering av den råa granskningsfilen.

Filen skrivs endast till arbetsrunnerns tillfälliga katalog och skickas därefter
till privat Azure Blob-container `lantmateriet-fastighetsdata` med den separata
Lantmäteriet-identiteten. Den befintliga create-only-adaptern används för
create-only-upload och readback av innehåll/hash. CSV och manifest får unika
run-ID-prefix. Workflowet publicerar ingen GitHub artifact, skriver inga råa
identifierare till loggen och tar bort den lokala exportkatalogen efter
publiceringssteget. Vid fel avslutas körningen fail-closed; runnern är
kortlivad.

Detta förutsätter att den befintliga identitetens aktuella secret,
federerade credential och container-scope-behörighet fortfarande fungerar.
Ingen behörighet eller Azure-resurs ändras av denna implementation.

## Test och verifiering

Nytt test täcker 37 diffusa händelser, råa källfält, tröskelgränsen och
fail-closed vid ofullständigt matchningsresultat. Läsarens tidigare tester ska
fortsatt verifiera att befintliga GeoPackage-fixtures utan de nya valfria
attributkolumnerna kan läsas.

**Återstår före körning:**
1. CI ska passera på PR:en.
2. Granska workflowdiff och bekräfta att ingen artifact eller känslig loggning
   finns kvar.
3. Efter merge: starta manuellt workflow med samtliga tre bekräftelser.
4. Kontrollera endast säkra aggregerade Actions-resultat och Azure-publiceringens
   SHA-256/byteantal.
5. Hämta den privata CSV:n från Azure via behörig väg och gör manuell kontroll i
   Min karta.

Ingen fastighetslista är ännu skapad eller uppladdad. Ingen ny datanedladdning
har genomförts i denna implementation.


## 2026-12-09 – Cadastre private review export: identifier propagation correction under review

- Inspection of the downloaded private delivery confirmed 37 events and 155 candidate-feature rows, but the source designation columns (trakt, block, enhet, etikett, etc.) and event date were empty in all rows. The Azure object itself passed SHA-256 verification; this was an export-pipeline data propagation defect, not a transfer issue.
- Root cause identified in code: read_parcels_from_geopackage selected the source attributes, but match_event_features omitted source_attributes when constructing its matches records. The private export therefore received empty attribute dictionaries. Separately, prepare_national_harvest_event_pilot.PROPERTY_ALLOWLIST omitted Avvdatum, so the event date was discarded before export.
- Corrective branch fix/cadastre-review-designation-fields carries source attributes through each match, retains Avvdatum, and adds a clearly labelled non-authoritative fastighetsbeteckning_candidate formatted as trakt block:enhet (example format: Gräsmyr 3:22) only when all three components exist. Exact source fields remain separately preserved; no legal designation is asserted.
- Added regression assertions for source attribute propagation, event-date retention in the prepared allowlist, and candidate formatting. CI/live package verification remains pending; no new private Azure delivery has been created. The previous delivery is preserved unchanged.
- Next step: run PR checks, then a manually confirmed fresh spatial pilot after merge to verify non-empty source fields and date coverage before publishing a new private delivery under a new run ID. Do not reuse or overwrite the prior blob.


## 2026-12-09 – PR #1202 mergad: korrigerad privat fastighetsgranskning

- PR #1202 är mergad i main med merge-commit `51d9a534da7f50aebd23cd1e73dc7cec9b20243e`.
- Spatial matchningens matchposter bevarar nu `source_attributes` från GeoPackage-läsningen. Den nationella händelse-pilotens allowlist inkluderar `Avvdatum`.
- Privat gransknings-CSV får ett separat fält `fastighetsbeteckning_candidate`, formaterat `trakt block:enhet` endast när alla tre komponenter finns. Exempel på format: `Gräsmyr 3:22`. Detta är en sökkandidat, inte en juridiskt verifierad fastighetsbeteckning; ursprungliga källfält bevaras separat.
- Regressionstester omfattar attributpropagering, datumfält och formattering. Main-pushens fem kontroller (build, prepare, två testjobb och customer-ui-tests) var fortfarande `in_progress` vid dokumentationsuppdateringen; resultat får inte betraktas som godkända förrän GitHub rapporterar success.
- Den tidigare privata Azure-leveransen `cadastre-review-run-48391939683` är oförändrad och innehåller de konstaterat tomma fälten. Ingen ny Azure-leverans har ännu skapats.
- Nästa steg efter gröna kontroller: starta en ny manuellt bekräftad Luleå/Boden-pilot med färska Lantmäteriet-paket, kontrollera att `trakt`, `block`, `enhet`, `fastighetsbeteckning_candidate` och `Avvdatum` faktiskt är ifyllda, och publicera endast en ny create-only-leverans med nytt run-ID. Därefter kan Min karta-granskningen börja.
