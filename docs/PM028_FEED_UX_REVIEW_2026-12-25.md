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
