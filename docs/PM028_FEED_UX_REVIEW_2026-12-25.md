# PM-028-B – UX-granskning av dag-för-dag-flödet (PM-021-B)

2026-12-25 — avgränsad repo-baserad heuristisk granskning, P1. Robert vill använda den mergade miljömatrisen till en tidigare utvecklingsuppgift från mobil. [PM-028-B](PROJECT_BACKLOG.md) har status unknown i den strukturerade backloggen, [PM-021-B](PROJECT_BACKLOG.md) partial. Arbetsmiljön är mobil och granskningen utförs i separat AI-/repo-miljö, inte på ägarens dator. #2255 verifierat mergad, bas `5b4496ad43795e0c3b37cadd7aa7e514e600a24c`. PM-028-A:s mandat och tidigare PM-021-A återanvänds. Detta är inte ett nytt uppgifts-ID, visuell browser-/tillgänglighetsacceptans, verkligt användartest eller godkänd produktändring.

## Syfte och scope

Skogsägaren vill förstå vad som hänt en vald dag, om dataläget är komplett/jämförbart och om ett uteblivet resultat betyder inga verifierade händelser eller att data saknas. Önskad framtida väg till karta/historik bibehålls. Granskningen avser nuvarande frånkopplade flödessektion, inte kontoinloggning, karta, bevakningsdata, provider eller PM-035 visuell implementering. Befintligt appskal och domänkontrakt återanvänds; inga parallella komponenter eller källor.

Kontrollerad kod på basrevisionen:
- [Kundkällan](../skogskoll/index.html) blob `7fdecf6eeff4d2b0d10f0efd6d6675d95a2305ad`, [Pages-kopian](skogskoll/index.html) blob `5b1352228b57f032452bdbd9b0ec7d8435acc277`: exakt samma flödessektion och 838 tecken lång datumhanteringssekvens. Inte helfilsparitet.
- [CSS](../skogskoll/assets/css/app-shell.css) blob `2c1f2e50e85750ad6fd8b57829677260dae6a920`: under 760px staplas flödesrubrik/kontroller och statusrutorna blir en kolumn; ingen faktisk renderingsmätning.
- [Customer UI-test](../skogskoll/tests/customer-ui.test.mjs) blob `32c2bef58695c2cd4a66bc744c0ac9ec0980b70f`: statiskt test kräver frånkopplat budskap, datuminput och jämförbara snapshots. Testsviten ej körd här.
- [Webbarkitektur](SKOGSKOLL_WEB_ARCHITECTURE.md) och [PM-035:s valda fyrvy](PM_035_VISUAL_DIRECTION_20261223.md): framtida designriktning och separat syntetisk prototyp får inte förväxlas med den befintliga kundsidan. Ingen PM-035-fil ändras.

## Observationer

| ID | Källobservation | Heuristisk effekt / risk | Rekommendation |
|---|---|---|---|
| UX-01 | Initial HTML säger ”Inga verifierade snapshots är anslutna ännu”; vid initieringen skriver setFeedDay om rubriken till ”Inga verifierade snapshots för vald dag”, även utan datakälla. Övrig text anger frånkopplad prototyp. | Risk för sammanblandning av okänt/ej tillgängligt med verifierad tom dag; inte belagd faktisk användarförvirring. | Prioritera tydligt frånkopplat tillstånd oavsett datum. Visa aldrig ”inga händelser” utan komplett och rättighetsklar observation. |
| UX-02 | Statusrubriken ”Dagens snapshot” kvarstår när tidigare/nästa dag väljs. | Oklart vilket datum status gäller. | ”Vald dag” eller ”Snapshot för vald dag” och valt datum; ingen påstådd observationstid. |
| UX-03 | Rensad datuminput behandlas inte i change-handler; föregående/nästa delar tom sträng och konstruerar ogiltigt datum. | Möjlig återhämtningsfriktion på mobilens datumkontroll. | Sätt tydligt ogiltigt/tomt läge och återställ senast giltiga dag eller inaktivera pilar tills giltig dag valts. Separat beslut om exakt beteende. |
| UX-04 | Rubrik, datum, etiketter och tre statuskort finns; CSS innehåller mobilstapling; tomstatus aria-live=polite. | God grund, men storlek/omhullning, tangentbords-/skärmläsarflöde och zoom inte verifierade. | Återanvänd semantik, granska på verklig 360/390px och vid 200% zoom i separat klarerad förhandsvisning. |
| UX-05 | Ingen verifierad händelse renderas; historikpanelen skiljer syntetiska testposter och datumtyper. | Bevara viktig fail-closed-gräns; framtida kort behöver tydligt skilja observationens typ, källa, upptäcktsdatum och källans datum. | Lägg inte fiktiva kort i verkliga flödet. Framtida kort endast i uttryckligen markerad syntetisk testvy först. |

## Kontrollerad offline-repetition

Exakt JS-sekvens från båda HTML-filerna jämförd (identisk). Kördes i Node med `node:vm` och minimal syntetisk DOM-shim (ingen nätverkstrafik, ingen produktionskod eller extern provider). Shim efterliknar att ogiltig datumsträng rensas, inte full browsermodell. Reproducerad faktisk skrivsträng `NaN-NaN-NaN` vid tomt datum och vardera pilen. Fem kontroller (initierad rubrik, giltig föregående, giltig nästa, ogiltig skrivsträng via föregående, ogiltig via nästa), plus tomvärdeskontroll efter föregående, PASS som karakterisering av nuläget. Det är **defektbevis i avgränsad JS-shim**, inte PASS för UX eller verklig browseracceptans. Inget värde om faktisk browserlayout, touch eller skärmläsare hävdas.

## Rekommenderad liten iteration

Föreslagen text (ej implementerad):
- Rubrik: ”Flödet är inte anslutet ännu”.
- Förklaring: ”Vi kan inte avgöra vad som har hänt den valda dagen. Verifierade förändringar visas när datakällorna är anslutna och jämförbara.”
- Statusetikett: ”Vald dag”; snapshot ”Inte ansluten”; jämförelse ”Ej tillgänglig”; verifierade händelser ”Okänt – data saknas”.
- Alternativ A (rekommenderat): behåll datumkontroller som orienteringshjälp men återställ senast giltiga datum vid tomt värde, visa tydligt att ingen inhämtning görs. Alternativ B: inaktivera datumkontroller tills flödet är anslutet; mindre falsk affordans men mindre möjlighet att prova planerat flöde. Båda bevarar frånkopplad status. Inga verkliga händelser, ingen ny data eller kundvisningsrätt, ingen ändring av källa/snapshot/rättighetskontrakt/säkerhet.

### Acceptans efter separat ägarval

1. Vid första visning, vald annan dag och datumbyte: frånkopplad status kvarstår; inte liktydigt med noll händelser.
2. Tom/ogiltig datuminput kan inte orsaka ogiltigt datum, och användaren kan återgå till giltigt värde utan omladdning.
3. Giltiga datumgränser (månadsskifte, årsskifte, skottdag) hanteras och etikett visar vald dag.
4. Mobilgranskning med syntetisk förhandsvisning: 360/390px, 200% zoom, fokus/etiketter och live-status, ingen autentisering, karta eller nätverksprovider. Ägarens observation är inte oberoende användartest.
5. Bevara käll-/Pages-paritet för flödessektion, befintliga regressioner, frånkopplad data och tyst baslinje. Faktisk produktkod, ändrat appskal och browserkörning kräver separat klarerad iteration. PM-028-B:s backloggstatus och PM-021-B oförändrade i denna gransknings-PR.

## Publiceringsgräns

Tre obligatoriska main-filer lästa via GitHub-integration, liksom miljömatris, backlogg, regler, arkitektur, designriktning och aktuell kod. 23 observerade öppna PR med observerade fillistor, nio äldre handover-only overlap, inga nya observerade overlap med dessa två dokument. REVIEW, census ej atomisk. AI-inkorg observerad (inga matchande öppna AI-REVIEW-titlar i Skog-listningen, fem isolerade inlämnings-PR och README i incoming); ingen ändring eller dispositionsauktoritet. Ingen produktionskod, data, kostnad, behörighet, schema, publicering av kundvy eller privat åtkomst. Nästa: Robert väljer A/B och godkänner avgränsad test-/UI-kandidat, därefter separat offline syntetisk regression och verifierad preview inom befintligt PM-021-B/PM-028-C.


## 2026-12-25 – Ägaren väljer alternativ A; avgränsad UI-kandidat efter #2256

Robert godkänner uttryckligen A inklusive implementation och syntetiska regressionstester i separat PR. #2256 verifierat mergad `e076b9974605fb9befe72b8072fb9bdfc23859ee`. Exakt två befintliga HTML-filer (kundkälla och Pages-kopia) ändras endast i flödessektionen och inline datumhantering; befintlig testfil utökas. Datumkontroller och senast giltiga dag behålls, tomt/ogiltigt värde återställs. Pil vid tömd input utgår från senast giltiga dag. Strikt YYYY-MM-DD med explicit 0001–9999, ingen kalendernormalisering av ogiltiga datum, UTC-baserad civil datumstegring (lokalt datum vid initiering), pilar inaktiveras vid respektive yttergräns. Status och förklarande text förblir frånkopplade oavsett datum: ”Flödet är inte anslutet ännu”, ”Okänt – data saknas”; datumval gör ingen inhämtning. Vald dag visas i separat artig live-region. Ingen ändring av andra funktioner, designarkitektur, källa, behörighet, schema, auth, kartflöde, kunddata eller drift.

Lokal Node v24.24.0: befintlig exakt testfil 9/9, kandidat 18/18 i vardera Europe/Stockholm, America/Los_Angeles och Pacific/Auckland; 9 nya testmetoder inkluderar explicit käll-/Pages-paritet samt körning av exakt inline datumsekvens i minimal DOM-shim för båda HTML-filerna. Tomt, felaktigt/omöjligt datum (inkl newline), skottdag, sekel, månad/år, DST-dagar, år 0001/9999 och återhämtning. Hela inline-modulerna syntaxkontrollerade i Node på båda HTML-filer: PASS. Tre temporära mutationer (skippa giltighetsgrind, falsk tomstatus, dubbelt steg) avvisades, originalkandidat återställd 18/18. Testning av datumlogiken och statisk markup är inte browser-/touch-/skärmläsaracceptans eller full ordinarie CI; HTML inputens native beteende och verklig layout återstår.

Publiceringspreflight med befintligt offlineverktyg: 23 observerade öppna PR, nio äldre handover-only overlap, inga nya observerade overlap, exit 2 REVIEW (census inte auktoritativt komplett). Unik append, ingen auto-merge. Efter PR/main UI-CI: verifiera exakt revision/testbevis och förbered separat godkänd nätverksfri syntetisk mobilpreview för granskning av frånkopplad status, datumval/återhämtning, 360/390px och zoom/fokus. Ingen ny browserkörning, extern provider, ny kostnad eller privat data. PM-021-B/PM-028-B/C och releasegrindar inte färdigförklarade.


## 2026-12-25 – PM-028-C-FEED-PREVIEW-001: ägargodkänd isolerad mobiltestvy

#2257 verifierad mergad till `303dcdbc83a5b52d9eaa1039a23c574ec99144f1`. Ordinarie UI-CI PR/main körningar 51770508750/51770849314 (job 160046506025/160047608427): rå logg visar 227/227 och nio nya fall 59–67 PASS, alla jobbsteg success; source probe båda success. Robert godkänner därefter skapandet av en separat nätverksfri syntetisk testvy, ej ny browserkörning eller release.

`skogskoll/tests/fixtures/pm028-feed-mobile-preview.html` är en fristående HTML för nedladdning/lokal öppning, utanför Pages. Exakt flödesmarkup och datumhanterare från main, originalets inline CSS, tokens och app-shell CSS i samma ordning, ingen extern Leaflet, auth, karttjänst, nätverk eller verkliga händelser. CSP default/connect/form/base/object none och endast SHA-256-pinnad inline CSS/JS; statiskt kontrollerat, ej browserverifierat. En separat testknapp simulerar tom date-input genom change-event, ingen ändring av kundvyn. Ingen ny produktionskod. Native datumfältets faktiska beteende, layout, touch, zoom, fokus och skärmläsare återstår.

Verifiering: Node 24, `node --test skogskoll/tests/customer-ui.test.mjs`: 22/22 i Europe/Stockholm, America/Los_Angeles, Pacific/Auckland; fyra nya tester för exakt markup/handler/CSS, hash/CSP och externa referenser, ogiltigt datum/civil stegring, samt körning av hela testvyns skript i DOM-shim inklusive testknappen. Två temporära mutationer (externt script src, borttagen connect-src-policy) avvisade; återställt 22/22. Ingen browser eller extern provider anropad. Ingen auktoritativ backlogg-, status- eller rättighetsändring. Preflight REVIEW, 23 observerade öppna PR, nio äldre handover-only overlap, ingen ny observerad överlapp; census ej komplett verifierad. Unik append, ingen auto-merge.

Ägarprov: efter nedladdning av HTML, öppna lokalt i webbläsare (om enhetens filhantering stödjer det), gärna flygplansläge. Välj dag, föregående/nästa över månadsskifte, simulera tomt datum och se att vald dag återställs; status ska vara frånkopplad/okänd, inte noll. Granska läsbarhet/knappar och rapportera enhet, webbläsare, resultat och ev. skärmbild utan privata data. Separat 360/390px, 200% zoom och fokus/läsordning när lämplig browser-testmiljö godkänts. Om filen inte kan öppnas är det ett distributionshinder, inte UX-resultat. Nästa: verifiera PR/main CI och invänta ägarprov eller separat godkänd browseracceptans. Ingen testdata får tolkas som verkliga händelser.
