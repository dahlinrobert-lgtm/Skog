# PM-035 – symbolöversikt och källsemantik inför V1 (2026-12-26)

Work-ID PM-035-SYMBOL-SOURCE-ALIGNMENT-007. Ägaren pausar PM-036 efter #2399 och återupptar grafik/pixelart. Main `7494bd70b24b3462f11d5f225e38623c9b325990`: #2400 verifierat mergad, #2397 och #2399 tidigare mergade. [E Min bevakning/Utforska](PM_035_BRAND_WATCH_CANDIDATE_20261226.md) är separat syntetisk appkandidat; [D händelsekort](PM_035_BRAND_EVENT_CANDIDATE_20261226.md) visar first_seen/changed i testjämförelsen och testsnapshotdag (inte faktisk observation eller publicering). Ingen ändring av deras funktion, befintlig logotyp, pixelgeometri, rättigheter eller releasebeslut.

## 1. Samlad förgranskning av befintliga motiv

Den samlade visuella förgranskningen visar nio befintliga motiv från originalfilerna; inga nyritade motiv. Offline rasterisering av exakt återlästa SVG-element med Inkscape, förstorad översikt, inte riktig browser/mobilacceptans. Designförslag hålls åtskilda från produktstatus.

- Main [symbolbibliotek](../skogskoll/tests/fixtures/pm035-symbol-library-candidate.html) blob `d6ee7abb7c1f3b2121049ef0107e82e5564b2e7c`: preliminärt ägarval av de två avverkningsmotiven, plus björk, blandskog och samrådsförslag.
- Main [symbolförfining](../skogskoll/tests/fixtures/pm035-symbol-refinement-candidate.html) blob `87618d0e0fbcd22ecdfbb2d49ded5696c6ff7b86`: nya alternativ för satellit och bränning, äldre motiv bevarade; inget nytt ägarval.
- #2396 fortfarande öppet vid observation: skyddat område och myndighetsärende visas enbart som separata väntande kandidater, från head `1dcd5576394ec840a964b4e9dce2d2c58862a290`, HTML-blob `55bed7f579b59c5a2f6ac45b7fbacb6dfff627b4`. Dessa finns ännu inte på main vid den pinnade observationen; ingen dependency/import eller antagen merge. Samlad slutlig V1-symboltavla först efter granskad merge och ombindning till exakt main-blob.

## 2. Föreslagen legend och datakontrakt (ingen integration)

De följande nycklarna har återlästs ur main `data-platform/config/sources.yml` blob `0d9135d808f518a96d06c910eeae01b91a3beabb`. En existerande nyckel är **inte** ett kvalificerat produktlager, live-bevis eller kundvisningsrättighet. Eventtypen i D är inte en sådan källnyckel. Detta är en dokumentär mappning, inte ett nytt register, en produkt-allowlist eller en klassificerare.

| Motiv och designstatus | Villkorad visningsbetydelse | Källa / återstående kvalificering |
| --- | --- | --- |
| Avverkningsanmälan – preliminärt vald | Registrerad anmälan; inte plan bekräftad som utförd. | `skogsstyrelsen.harvest_notifications`: exakt register/worker-ID/produkt/lager/scope separat, [attempt evidence](SKOGSSIKT_HARVEST_ATTEMPT_EVIDENCE_2026-12-26.md). |
| Utförd avverkning – preliminärt vald | Utförande måste beläggas med särskild kvalificerad källa och semantik. | Ingen exakt utförandeprodukt kvalificeras här; anmälans ändring eller bortfall får aldrig bli utförd. |
| Satellitobservation – nytt alternativ | Möjlig observation; inte verifierad orsak/avverkning. | `copernicus.sentinel` finns i registret; exakt produkt, bilddatum, täckning, detektions-/klassificeringsevidens och kundvillkor återstår. |
| Björk – förslag | Trädslag endast om kvalificerad artinformation. | Ingen artklassificerare eller specifik produkt kvalificeras här. |
| Blandskog – förslag | Kvalificerad blandning av barr/löv; ingen antagen andel. | Ange mätbas, relevant tid och andelar endast när belagda; ingen automatisk omtolkning av marktäcke. |
| Samråd – förslag | Registrerat samråd, inte tillstånd eller utförande. | `skogsstyrelsen.samrad`: exakt ärendetyp, lag-/produkt-/källsemantik och användningsvillkor återstår. |
| Naturvårdsbränning – nytt alternativ | Källtyp naturvårdsåtgärd; inte aktiv brand, släckning eller verifierat utförande. | `skogsstyrelsen.burned_areas`, `lansstyrelsen.lifetaiga_actions`, `lansstyrelsen.life2taiga_burns` är skilda registerposter, inte utbytbara. Exakt produkt, åtgärdstyp, status och tid krävs. |
| Skyddat naturområde – väntande #2396 | Skyddsstatus, inte officiell symbol, faktisk gräns eller allmänt förbud. | `naturvardsverket.protected_areas`: exakt skyddstyp, geometri och föreskrift separat; provenance pending_dataset_review i PM025-pilot, inte displaybeslut. |
| Myndighetsärende – väntande #2396 | Registrerat ärende, inte beslut/tillstånd/godkännande. | `lansstyrelsen.public_diary` finns; exakt källtyp, behörighet, ärendetyp och visning av relevant eventuell persondata måste kvalificeras. |

### Status och tid är separata från symbolen

Återanvänd [PM025 källinformationsprov](SKOGSSIKT_SOURCE_INFORMATION_REHEARSAL_2026-12-26.md) och [försök/komplett](SKOGSSIKT_HARVEST_ATTEMPT_EVIDENCE_2026-12-26.md); behåll exakt dataset/lageridentitet, avgränsning, rättigheter, attribution och källstatus. Föreslagna textetiketter i en framtida legend, inte ny statusmodell:
- **Registrerad uppgift**: endast källans exakta registreringsbetydelse; inte utförd åtgärd.
- **Möjlig observation**: separat osäkerhetstext; ingen övergång till bekräftat utförande utan evidens.
- **Senaste kompletta observation**: endast kvalificerat jämförbart immutable scope/commit; skilj senaste försök, observationstid, källa/publicering och rättighetsgranskningsdatum.
- **Okänd / ofullständig**: neutral, explicita ord; visa aldrig färskhet, noll förändringar, borttagning eller falskt larm. Tidigare kvalificerad complete behålls vid failed/partial. Första baseline genererar inte historiska larm. Senaste complete är inte bevis på hela dagens täckning.
- **Ingen kundvisningsrättighet verifierad**: ingen publicering; ikon, legend, färg eller tillåten teknisk läsning kan inte ge ny rättighet. Inga interna bevis-/credentialreferenser i kundkort.

Kartlegend bör skilja händelse, observation, områdes-/ärendetyp och status med text, inte enbart färg. Avgränsningsikonen är inte en geometri. D och E:s nuvarande syntetiska copy och status lämnas oförändrade. Min bevakning-statusen Aktiv/Pausad/Status okänd avser bevakningen, inte evidensstatus för en händelse. Ingen automatisk sökning, skrivning eller behörighetsändring.

## 3. Kontroll och fortsatt ordning

Dokumentär kontroll på exakt main; nio befintliga SVG-motiv återlästa och rasteriserade för visuell sammanställning, ingen ändring av artwork. Register-ID:n ovan kontrollerade som befintliga strängar i den pinnade registry-blobben, inte realdata. Tidigare #2400 serial 52/52 PASS och #2396 rapporterade 22/22 lokala strukturella testmetoder är historiska; inga nya kodtester i detta steg. PD05–PD07, BV01–BV08, faktisk visuell browser-/tillgänglighetsgranskning och kundintegration NOT_RUN. En preliminär intern särprägelbedömning är inte juridisk clearance.

Nästa: ägargranska nio-motivsöversikten, merga #2396 efter granskning och bind de två väntande motiven till aktuell main. Separat samlad V1-symboltavla med källstatus och kartlegend, oförändrade preliminära val, dokumenterade PD01–PD07 per exakt revision. Därefter kvalificerad mänsklig visuell/semantisk granskning och separat PM025 evidence/rights gate före integration i D/E/övriga vyer. Ingen ny V1-scope, data, faktisk käll-/provideråtkomst, workflow, kostnad eller produktändring.

Reconciliation: main advanced to `b142ba2cede643ded2f3a211cbee7b12aaf93349` solely through two disjoint Skogsstyrelsen local-access probe/document paths; no symbol, source registry, evidence or handover changes. Original candidate branch preserved. No new runtime or test activity.
