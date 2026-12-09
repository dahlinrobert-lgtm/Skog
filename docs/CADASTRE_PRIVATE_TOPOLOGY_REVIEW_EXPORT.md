# Privat topologisk fastighetsgranskning – Luleå och Boden

**Status 2026-12-09:** Merged to `main` in PR #1197, merge commit
`64ea49b62f39bb006c7fc1422d53119aa49a7fa2`. The PR GeoPackage validation CI
passed, including the new private-export tests. The post-merge main-push CI runs
were still in progress at the time of this update. No manual Lantmäteriet
download or Azure delivery has been run.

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
