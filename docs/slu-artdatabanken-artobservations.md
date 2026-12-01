# SLU Artdatabanken – artobservationsdata och snapshotstrategi

**Bedömningsdatum:** 2026-12-01  
**Käll-ID:** `slu.species_observations`  
**Status:** Källinventerad på dokumentationsnivå; API-åtkomst, faktisk fältsammansättning, fullständighet och snapshotdrift är ännu inte liveverifierade.

## 1. Sammanfattning

SLU Artdatabankens rekommenderade API för att hämta Artportalens data är **Species Observations – multiple data resources** (Species Observation System, SOS). Det samlar observationer från flera svenska dataleverantörer i ett gemensamt format. Det är skilt från det äldre/särskilda Artportalen-API:t, som inte är öppet och kräver särskilt godkännande. SLU anger att SOS-API:t är det rekommenderade alternativet om dess funktionalitet täcker behovet.

Den 2026-12-01 mottogs ett skriftligt svar från SLU i ärendet `#SLU[1003]:32533`. Enligt den återgivna mejltexten krävs inget särskilt skriftligt godkännande utöver de ordinarie API-villkoren för den användning som beskrevs i förfrågan. SLU uppger samtidigt att personuppgifter fortfarande kan förekomma i API-svaren och att ansvaret för GDPR-hanteringen tills vidare ligger hos den som hämtar och behandlar uppgifterna. Detta besked ska sparas som rättighetsevidens; det ersätter inte API-villkoren, dataset-/postspecifika licenser eller GDPR-bedömningen.

## 2. Vad API:et innehåller

### 2.1 Observationer och metadata

SOS använder en gemensam observationsmodell. Dokumenterade fält omfattar bland annat:

- dataset-/leverantörsidentitet: `dataProviderId`, `datasetId`, `datasetName`, `collectionCode`;
- observationens beständiga ID: `occurrence.occurrenceId` och källans katalognummer;
- art/taxon: taxon-ID, vetenskapligt namn, svenskt namn och organismgrupp;
- observationens status, antal individer/mängd och enhet;
- händelsedatum och tid, eventuella start-/sluttider och inventeringsinformation;
- geografi: latitud/longitud, SWEREF99 TM-koordinater, koordinatosäkerhet, län och kommun;
- identifierings-/verifieringsuppgifter;
- habitat, biotop, substrat, aktivitet, beteende, livsstadium och reproduktionsstatus;
- projekt, projektmetadata, mätvärden, kommentarer, media-/bildreferenser och källhänvisningar;
- ändringstid `modified`, licens-/rättighetsmetadata och känslighetsindikatorn `sensitive`.

Fält varierar mellan dataleverantörer och dataset. Det gemensamma formatet är en minsta gemensam nämnare; frånvaro av ett fält betyder inte att informationen saknas i källdatabasen.

**Personuppgiftsrisk:** SOS:s dokumenterade standardfältset `Minimum` innehåller bland annat `occurrence.recordedBy` och `occurrence.reportedBy`. Utökat fältset kan dessutom innehålla namn på identifierare/verifierare, projektägare och fritextfält. Använd därför inte standardfältset blint. Implementationen ska begära en uttrycklig allowlist med endast nödvändiga fält och filtrera även nästlade objekt, fritext, projektdata och media-/länkreferenser. Pseudonymisering är inte automatiskt anonymisering.

### 2.2 Skyddade fynd

SLU anger att skyddsklassade fynd kan döljas helt eller få diffuserade koordinater. Det öppna API:et ger inte tillgång till skyddade fynd i diffuserad form; behöriga inloggade användare kan ha särskild åtkomst. Skog ska inte försöka återskapa dolda koordinater. Kundvisning och intern lagring ska följa SLU:s skyddsklassning och tillämpliga villkor.

## 2.3 Artinformation, taxonomi och naturvårdslistor – kompletterande API:er

SLU:s utvecklarportal listar fler API:er än observations-API:t. De fyller olika roller och ska inte slås ihop till en enda observationskälla.

| API | Funktion i Skog/Skogssikt | Rekommenderad användning och kadens |
|---|---|---|
| Species Observation System API (Public) | Observationer från Artportalen och flera dataset | Primär observationskälla. Daglig delta endast för dataset där ändringstakt och API-stöd har verifierats. |
| Nature data – systematic species observations API | Dataset, inventeringstillfällen (events) och observationer (occurrences) från systematiska inventeringar genom nationella datavärdskap Naturdata | Separat observationsström. Hög potential för metodiskt dokumenterade inventeringar och trendanalys. Börja med dataset-/eventinventering och metadata-/ändringskontroll månadsvis; öka frekvens först efter verifierad publiceringskadens. |
| Artfakta – Species Information API | Artinformation, ekologi, utbredning, biotoper, substrat, artfaktatexter och bedömningar | Referensdata per taxon. Inte en daglig observationskälla. Versions-/metadata-snapshot månadsvis eller vid publicerad förändring, med särskild hantering av avvecklade fält/endpoints. |
| Dyntaxa Taxon Service API | Taxon-ID, klassificering, rekommenderade namn, synonymer och taxonomiska relationer | Gemensam taxonomisk referens för observationer. Spara version/metadata; kontrollera nya taxa och taxonomiska ändringar dagligen endast om det behövs för referenssynk. SLU anger att Dyntaxa-export i Darwin Core Archive uppdateras dagligen. |
| Taxon List Service API v2 | Medlemskap i naturvårdslistor, exempelvis rödlistning, fridlysning och habitatdirektivsarter | Kritisk referens för klassning och filtrering av observationer. Spara listornas metadata och taxa som separata versionerade snapshots; kontrollera dagligen eller veckovis metadata, men hämta fullständiga listor när publicering/versionsmetadata ändras. |
| Metodkatalog API | Utvärderade metoder för bekämpning av invasiva arter | Inte central för första naturvärdesmodulen. Möjlig framtida kunskapsreferens om invasiva arter; avvakta tills konkret produktbehov finns. |

**Viktigt om Artfakta-avveckling:** SLU meddelade 2026-10-12 att följande avvecklas i januari 2027: `GET speciesdata/assessments`, `GET speciesdata/natureconservation` samt delarna `conservationAssessments` och `natureConservation` i svaret från `GET speciesdata`. För aktuella naturvårdslistor hänvisar SLU till Taxon List Service API v2. Det betyder inte att hela Artfakta Species Information API avvecklas. Undvik att implementera beroende av de aviserade fälten/endpoints; använd v2 för liststatus och verifiera aktuell API-definition före implementation.

**API-prenumeration:** SLU:s utvecklarportal anger att konto och prenumeration på rätt produkt krävs. SLU:s informationssida anger att SOS-produkten *Species Observations – multiple data resources* även inkluderar Artfakta, Dyntaxa och Taxon List Service. Portalens separata API-produktposter ska ändå kontrolleras i inloggat läge innan vi antar att varje enskild prenumeration ger exakt samma kvoter eller produktåtkomst.

### Roller i datamodellen

- **Observation** är en tids- och platsbunden rapport eller inventeringshändelse.
- **Taxon** är den stabiliserande art-/organismreferensen. Dyntaxa behövs för ID, namn, synonymi och klassificering.
- **Naturvårdslistemedlemskap** är en daterad/versionerad bedömning, inte ett oföränderligt attribut på observationen.
- **Artinformation** är referensmaterial kopplat till taxon, såsom biotop, substrat och ekologisk information. Det kan förändras utan att en observation ändras.
- **Systematiska inventeringar** har dessutom dataset-, event- och metodkontext. Bevara dessa relationer i stället för att platta ut dem till vanliga spontana fynd.

Följaktligen behöver Skog kunna följa både observationens ändringstid och versions-/publiceringsdatum för taxonomiska referenser, artinformation och naturvårdslistor. En omklassning av ett taxon eller en ändrad rödlistestatus kan påverka tidigare analyser även om observationsposten är oförändrad.



## 2.4 Nature data – systematiska artobservationer

### Vad API:t är

SLU beskriver **Nature data – systematic species observations API** som ett öppet REST-API för systematiska artobservationer som samlas in inom Nationella datavärdskapet Naturdata. API:t låter användaren söka efter tre huvudobjekt:

1. **Datasets** – datamängder/delprogram och deras metadata.
2. **Events** – inventeringstillfällen.
3. **Occurrences** – artobservationer kopplade till inventeringarna.

API:t följer dataproduktspecifikationen **DPS Naturdata – Systematiska artobservationer**. SLU anger att samma produktprenumeration, *Species Observations – multiple data resources*, används för både SOS och Nature data-API:t. API-portalen visar Nature data som en separat API-produktpost, men SLU:s informationssida anger att produkten för åtkomst är densamma. Exakt prenumerationsstatus och operationer måste fortfarande verifieras i inloggat läge.

### Skillnad mot SOS / Artportalen

| Egenskap | SOS / Artportalen | Nature data |
|---|---|---|
| Huvudsyfte | Sökning i flera observationsdataset, inklusive spontant rapporterade fynd från Artportalen | Systematiska inventeringar inom nationella datavärdskap |
| Primär struktur | Observationer med taxon, tid, plats och datasetidentitet | Datasetmetadata → inventeringstillfälle (event) → artobservation (occurrence) |
| Typiskt analysvärde | Upptäcka rapporterade artfynd nära fastigheter | Analysera observationer i relation till standardiserade inventeringsprogram, lokaler och tillfällen |
| Viktig jämförbarhet | Observationens källa, datum, position, validering och rapporteringsvillkor | Inventeringsmetod, program, lokal, eventtid, ansträngning/omständigheter och antal |
| Föreslagen användning | Fyndkarta och bevakning av nya/ändrade fynd | Kompletterande trend- och miljöövervakningsunderlag |

Detta är två separata API:er även om de delar produktprenumeration och delvis kan omfatta samma övergripande datavärdskapsmiljö. Vi ska inte slå ihop poster eller anta att identiteter och fält är direkt utbytbara mellan API:erna.

### Datamängder och ämnesmässig relevans

SLU:s information om datavärdskapet beskriver artdata som underlag för att följa förändringar i populationers storlek och arters utbredning. Det kan röra nationell/regional miljöövervakning och biogeografisk uppföljning. Datavärdskapet omfattar flera datavärdar och program. SLU anger att datamängderna inom artdelen återfinns i Artportalen; Naturdata: Fåglar och fjärilar beskriver bland annat följande program/datatyper i sin publicerade API-information:

- Svensk Fågeltaxering: Standardrutter.
- Svensk Dagfjärilsövervakning.
- GDP Häckande kustfåglar i Bottniska viken.
- Svensk Fågeltaxering: sommar- och vinterpunktrutter.
- Kustfågelrutor / kustfågelövervakning.
- Svensk sjöfågelinventering (september).

Listan är exempel från datavärdarnas publicerade information, inte en verifierad komplett lista över vad Nature data API:t returnerar just nu. Exakt datasetkatalog, aktiva dataset, event- och occurrence-antal samt täckning ska hämtas ur API:t vid en read-only probe.

**Relevans för Skogssikt:**
- Fågel- och fjärilsövervakning kan ge ekologisk kontext kring skogslandskap och närliggande miljöer.
- Standardiserade återkommande inventeringar kan vara bättre lämpade för jämförelser över tid än enbart spontana rapporter.
- Dataset som är stickprovsbaserade eller knutna till särskilda lokaler får inte presenteras som heltäckande inventering av en enskild skogsfastighet.
- Resultat från en inventeringslokal kan ligga utanför fastigheten eller representera ett större område; geografisk närhet är inte bevis för förekomst på kundens mark.

### Fält- och metodmodell

DPS:en beskriver en tredelad informationsmodell med metadata, inventeringstillfällen och artobservationer. Datavärdarna anger att huvudmodellen harmoniserar gemensamma attribut, men att enskilda datavärdar kan ha ytterligare datasetunika variabler. I praktiken ska vi därför bevara:
- dataset-/programidentitet och metadata,
- stabil identitet för event och occurrence,
- eventets datum/tid och lokal/geografi,
- taxonidentitet och rapporterat antal,
- eventuella ålders-, köns- och beteendeuppgifter när de faktiskt finns,
- metod-, kvalitets- och insatsuppgifter från DPS och datasetets kompletterande metadata,
- källans publicerings-/ändringstid och vår egen hämtningstid.

**Viktig analysregel:** antal från olika inventeringsprogram, metoder, lokaler eller ansträngningsnivåer får inte summeras eller jämföras rakt av utan att metodiken har bedömts. Bevara event och dataset som separata analysenheter. Dokumentera om en serie är jämförbar innan förändring i antal tolkas som populationsförändring.

### Rättigheter, skydd och begränsningar

SLU:s datavärdskapssida anger att publicerade data inom datavärdskapet får vidareutnyttjas enligt **CC0**. Den anger samtidigt att Naturvårdsverket, Länsstyrelserna och andra aktörer vanligtvis står som dataägare eftersom de finansierar övervakningen. För API-användning ska vi ändå spara datasetets egna rättighets-/källmetadata och kontrollera att den hämtade datamängden omfattas av den publicerade CC0-uppgiften. Detta är inte ett generellt tillstånd för andra SLU-API:er eller dataset utanför datavärdskapet.

- Arter i skyddsklass 4 eller högre publiceras inte i det öppna fågel-/fjärilsdatavärdskapets API enligt datavärdskapets information.
- Vissa skyddade lokaler redovisas med diffuserade koordinater.
- SLU beskriver att fynd kan vara validerade eller underkända; underkända fynd tas inte bort men exponeras inte publikt på samma sätt.
- Datavärdskapet framhåller att användaren måste förstå hur data samlats in och vilken typ av analys de lämpar sig för.
- Metadata och metodbeskrivningar är därför en nödvändig del av dataleveransen, inte valfri bakgrundsinformation.

### Snapshotstrategi

Nature data bör inte få samma dagliga kadens som Artportalens ändringsdelta utan mätning. Systematiska inventeringar publiceras ofta efter programmens fältperioder, validering och dataleverans. Rekommenderat upplägg:

1. **Första inventering (read-only):** hämta datasetkatalog och metadata, identifiera aktiva program, dataset-ID:n, datavärdar, tidsperioder, geografisk täckning och publicerings-/ändringsmetadata.
2. **Baslinje per dataset:** hämta dataset-/event-/occurrence-antal och en begränsad representativ provmängd. Spara separata manifest och scope för varje dataset.
3. **Metadataövervakning:** börja månadsvis för att upptäcka nya dataset, uppdaterad metadata och nya publiceringsversioner.
4. **Innehållsövervakning:** börja kvartalsvis eller efter publicerad dataleverans för batchbaserade inventeringsprogram. Tätare kontroll endast om API-data visar faktisk återkommande publicering.
5. **Historik:** bevara råa, oförändrade uttag och versioner. Deduplikera inte enbart på taxon + datum + lokal; använd API:ets stabila objektidentiteter och behåll event-relationen.
6. **Fullständighet:** ett misslyckat eller ofullständigt dataset/event/occurrence-uttag får inte markera tidigare poster som borttagna. Frånvaro får bara klassificeras efter komplett, jämförbart scope och dokumenterad källsemantik.
7. **Jämförbarhet:** spara metod- och metadatarevisioner så att en ändrad metod, lokal eller datadefinition inte felaktigt tolkas som biologisk förändring.

### Vad som ännu inte är verifierat

- Den fullständiga aktuella datasetkatalogen via API.
- API:ets exakta operation paths, query-parametrar, paginering, sortering och eventuella delta-/modified-fält.
- Stabilitet och semantik för dataset-, event- och occurrence-ID:n.
- Faktiska fält, obligatoriska attribut och datasetunika tillägg enligt aktuell DPS-version.
- Aktuella antal, geografisk täckning och senaste publiceringsdatum per dataset.
- API-prenumeration, nyckel, kvoter och eventuella rate limits i användarens portalprofil.
- Att varje dataset i den faktiska API-responsen omfattas av datavärdskapets CC0-villkor.

**Ingen teknisk åtkomst eller snapshot är verifierad i detta dokumentationssteg.** Nästa steg är en liten read-only API-probe efter att prenumerationen/nyckeln bekräftats. Använd inte antagna endpoint paths eller fältnamn från sammanfattande webbsidor.


## 3. Datasetinventering

SLU:s informationssida listar följande dataset/datakällor för observations-API:t. SLU påpekar att källor kan tillkomma eller tas bort och att den uppräknade webblistan inte garanteras vara komplett. Namn och gruppering nedan återger SLU:s publicerade lista; faktisk aktualitet, leveransfrekvens, fält och licens måste verifieras per dataset.

| Dataset enligt SLU | Preliminär relevans för Skogssikt | Snapshotbedömning |
|---|---|---|
| Artportalen | Mycket hög – fynd av arter i/kring skogsfastigheter | **Daglig ändringsdelta – förstahandsval** |
| Databasen för provfiske vid kusten (KUL) | Låg för skogsfastighetsbevakning; möjlig vatten-/kustkontext | Månadsvis/kvartalsvis först efter ändringsmätning |
| Nationellt Register över Sjöprovfisken (NORS) | Låg–medel, främst sjö-/vattenmiljö | Månadsvis/kvartalsvis |
| Svenskt Elfiskeregister (SERS) | Medel nära vattendrag; fiskförekomst | Månadsvis/kvartalsvis |
| Databasen för fiske i havet (Fiskdata2) | Låg för första skogsägarprodukten | Månadsvis/kvartalsvis |
| Miljödata MVM (inkl. tidigare Musselportalen) | Medel i vattenmiljöer; datasetinnehåll behöver delas upp | Veckovis eller månadsvis efter mätning |
| SHARK – Svenskt HavsARKiv | Låg för landbaserad skogsbevakning | Månadsvis/kvartalsvis |
| Virtuella herbariet | Medel–hög för botanisk historik; samlingsdata kan vara äldre | Veckovis/månadsvis, inte automatiskt daglig |
| Ringmärkningscentralen via GBIF | Låg–medel; fågeldata, men ofta annan geografisk/temporal karaktär | Veckovis/månadsvis efter leverantörskontroll |
| Entomologiska samlingarna (NHRS) via GBIF | Medel som historiskt artunderlag; samlingsposter kan ändras i batch | Veckovis/månadsvis |
| Svenska Malaisefälleprojektet (SMTP) via GBIF | Medel för insektsförekomst; inventerings-/projektbaserat | Veckovis/månadsvis |
| Tumlare Observationsdatabasen (NRM) via GBIF | Låg för skogsfastigheter | Månadsvis/kvartalsvis |
| Riksskogstaxeringen: vegetationsförekomst | **Hög ämnesrelevans** för skog, men inventeringsdata är inte ett dagligt händelseflöde | Månadsvis/kvartalsvis eller vid publicerad batch |
| Observationsdatabasen | Oklar tills datasetets innehåll och ägare verifierats | Avvakta inventering |
| Svensk Dagfjärilsövervakning via GBIF | Medel–hög naturvärdesrelevans; övervaknings-/säsongsdata | Veckovis under säsong, annars månadsvis |
| Svensk Fågeltaxering: Standardrutter via GBIF | Hög naturvärdesrelevans men systematisk inventering | Månadsvis/kvartalsvis |
| Svensk Fågeltaxering: Sommarpunktrutter via GBIF | Hög naturvärdesrelevans men systematisk inventering | Månadsvis/kvartalsvis |
| Svensk Fågeltaxering: Nationell kustfågelövervakning via GBIF | Låg–medel för skogsfastigheter; främst kustmiljö | Månadsvis/kvartalsvis |
| GDP Häckande Kustfåglar i Bottniska Viken via GBIF | Låg för generell skogsfastighetsbevakning; regional kustkontext | Månadsvis/kvartalsvis |
| Nationell ängs- och betesmarksinventering (TUVA) via GBIF | Hög kompletterande naturvärdeskontext nära skog/öppna marker | Månadsvis/kvartalsvis eller vid ny batch |
| Nationella inventeringar av landskapet i Sverige (NILS) | Hög ämnesrelevans, men stickprovs-/inventeringsbaserat | Vid publicerad batch, inte daglig |
| iNaturalist Sverige | Hög potentiell observationsrelevans; användargenererat innehåll | Daglig/veckovis delta först efter verifierad ändringsfunktion och villkor |
| Samlingar från Göteborgs naturhistoriska museum (GNM) via GBIF | Medel för historiska fynd; samlingsuppdateringar ofta batchvisa | Månadsvis/kvartalsvis |
| Lunds universitets biologiska museum – faunistiska samlingar | Medel för historiska fynd; samlingsuppdateringar ofta batchvisa | Månadsvis/kvartalsvis |
| Riksskogstaxeringen: vegetationsförekomst, upphört stickprov | Historisk referens; uttryckligen upphört stickprov | Endast baslinje/historiskt arkiv, ingen daglig polling |
| Biologg | Potentiellt relevant men innehåll, täckning och uppdateringsmönster behöver verifieras | Avvakta inventering |

Frekvensförslagen är en **prioriteringshypotes**, inte verifierade publiceringsscheman. Förutom Artportalens centrala användarflöde ska daglig kadens inte aktiveras förrän verkliga ändringar har mätts per dataset.

## 4. Rekommenderad snapshotstrategi

### Prioritet 1 – Artportalen: daglig ändringsdelta

Artportalen är den tydligaste kandidaten eftersom den innehåller stora mängder löpande rapporterade artfynd och har direkt geografisk/taxonomisk relevans för Skogssikts bevakningsområden.

Rekommenderat upplägg:
1. Skapa en fullständig baslinje för valt scope (nationellt om teknisk kapacitet/rättigheter medger det, annars avgränsat geografiskt scope).
2. Använd `POST /Observations/SearchByCursor` med stabil sortering `sortBy=modified`, `sortOrder=Asc` och cursor-paginering för större uttag.
3. Använd `modifiedDate`-filter för att hämta ändrade poster sedan senaste säkra vattenstämpel, med överlapp (lookback) för att fånga sena uppdateringar.
4. Deduplikera på `occurrence.occurrenceId`; bevara varje rå observation och varje ändringsversion som separat historik.
5. Spara hämtningstid, källans `modified`, dataset/provider, körnings-ID, filter/scope, antal, cursor-slutstatus och kontrollsummor.
6. Kör en återkommande avstämning av ett bredare tidsfönster/fullt scope. En deltafråga ensam upptäcker inte säkert raderingar eller poster som försvinner ur källan.
7. Om sökningen överstiger cursor-endpointens gräns på två miljoner träffar ska scope delas upp deterministiskt (t.ex. geografi/tidsintervall) och varje del få separat manifest.

SOS-dokumentationen varnar för att cursor-hämtning är en livevy: poster kan läggas till, ändras eller tas bort medan en paginering pågår. Dubbletter och missade poster kan därför uppstå. Använd överlapp, deduplicering och efterföljande avstämning; markera aldrig frånvaro som radering efter en ofullständig körning.

### Prioritet 2 – iNaturalist Sverige och Biologg: kandidat för tät uppdatering

Dessa är användar-/observationsorienterade källor och kan potentiellt förändras oftare än fasta inventeringsdataset. Men SLU:s publicerade översikt visar inte deras faktiska ändringstakt eller om ändringar exponeras tillförlitligt via `modified`. Börja med en 30-dagars read-only mätperiod: dagligt antal nya/ändrade poster, ändringsfördröjning, rättelser och återtagna fynd. Välj därefter daglig eller veckovis delta.

### Prioritet 3 – övriga levande övervaknings- och vattenmiljödataset

MVM, SERS, NORS, KUL, Fiskdata2, SHARK och övervakningsprogrammen för fjärilar/fåglar kan få nya data, men deras insamlings- och publiceringscykler kan vara säsongs- eller batchbaserade. Starta med veckovis eller månadsvis metadata-/ändringskontroll. Höj till daglig endast om mätdata visar återkommande dagliga förändringar som har produktvärde.

### Prioritet 4 – samlings-, stickprovs- och inventeringsdataset

Virtuella herbariet, museisamlingar via GBIF, Riksskogstaxeringen, NILS och TUVA är viktiga för naturvärdeskontext men är inte självklart dagligt föränderliga. Använd månadsvis/kvartalsvis kontroll eller kontroll vid publicerad ny version/batch. Det upphörda stickprovet från Riksskogstaxeringen ska arkiveras som historiskt underlag, inte pollas dagligen.

## 5. Viktiga API-gränser och tekniska förutsättningar

- Vanlig observationssökning returnerar högst 10 000 poster.
- `SearchByCursor` kan hämta upp till 2 miljoner observationer per sökning; max 2 500 poster per sida.
- Om en cursor-hämtning överstiger 2 miljoner träffar måste sökningen delas upp.
- Cursor-flödet är inte en transaktionell snapshot av databasen. `totalCount` kan ändras under körning.
- SLU dokumenterar `modified` som ändringstid och cursor-hämtning sorterad på `modified` som stöd för senare ändringshämtning.
- API:et stödjer geografiska filter (polygoner, multipolygoner och områden), datumfilter, taxonfilter, listfilter och aggregering till grid.
- Naturvårdslistor kan användas för att identifiera exempelvis rödlistade, fridlysta, habitatdirektivs- och invasiva arter. Taxonlistornas version/datum ska sparas separat; ändrad liststatus kan ändra en arts betydelse även om själva observationen inte ändras.
- För fullständiga uttag av alla öppna observationer finns ett Darwin Core Archive på cirka 20 GB enligt SOS-dokumentationen; detta är en alternativ baslinjeväg, inte ett dagligt uttag.

## 6. GDPR, skydd och rättigheter – obligatoriska grindar

1. **Minimera data före beständig lagring.** Hämta endast fält som behövs. Bygg en explicit allowlist; använd inte `Minimum` eller `Extended` utan fältgranskning eftersom dokumenterade fältset innehåller observatörs-/rapportörsnamn.
2. **Personuppgifter och fritext.** Ta bort eller isolera `recordedBy`, `reportedBy`, identifierar-/verifierarnamn, projektägare, kommentarer, fältanteckningar, fria beskrivningar och andra identifierande uppgifter. Granska även media, URL:er och projektmetadata. Fritext kan innehålla personuppgifter även när fältnamnet inte antyder det.
3. **Rättslig grund och ansvar.** Dokumentera ändamål, rättslig grund, lagringstid, åtkomst, information/säkerhet och eventuell konsekvensbedömning innan personuppgifter behandlas. Pseudonymiserade data är fortfarande personuppgifter om återidentifiering är möjlig.
4. **Skyddsklassade arter.** Respektera SLU:s skyddade/diffuserade fynd. Försök inte återskapa exakta koordinater; tillämpa separat publiceringsregel för art och koordinatprecision.
5. **Licens per dataset/post.** Observationens dataset kan ha egen `license`, `rightsHolder` och `accessRights`. SLU:s generella besked om användningen ersätter inte kontroll av licensmetadata, tredjepartsrättigheter eller de ordinarie API-villkoren.
6. **Kundvisning.** Visa endast godkända, minimerade och lämpligt generaliserade uppgifter. Visa källa, observationsdatum, hämtningstid och osäkerhet. Observation är ett rapporterat fynd, inte automatiskt ett verifierat naturvärde eller bevis på aktuell förekomst.

## 7. Rekommenderad första leverans

- Registrera SOS som en egen källa men håll den operativa statusen som ej verifierad tills API-nyckel, testanrop och fältprofil har kontrollerats.
- Hämta och arkivera ordinarie API-villkor samt SLU:s skriftliga svar.
- Genomför en read-only teknisk probe med ett litet geografiskt område och ett dataset i taget.
- Inspektera alla returnerade fält mot GDPR-allowlist och datasetens licensmetadata.
- Mät ändringstakt i 30 dagar för Artportalen, iNaturalist Sverige och Biologg innan produktionskadens bestäms.
- Först efter komplett baslinje och verifierad cursor-/deltahantering: aktivera dagliga Artportalen-deltor. Ingen kundavisering innan fullständighet, rättigheter och GDPR-grindar är godkända.

## 8. Källor och evidens

- SLU: [API för artobservationer från flera dataset](https://www.slu.se/artdatabanken/rapportering-och-fynd/oppna-data-och-apier/om-slu-artdatabankens-apier/api-for-artobservationer-fran-flera-dataset/)
- SLU: [Om SLU Artdatabankens API:er](https://www.slu.se/artdatabanken/rapportering-och-fynd/oppna-data-och-apier/om-slu-artdatabankens-apier/)
- SLU: [FAQ om API:erna](https://www.slu.se/artdatabanken/rapportering-och-fynd/oppna-data-och-apier/faq-om-vara-apier/)
- SLU utvecklarportal: [API portal](https://api-portal.artdatabanken.se/)
- SOS teknisk dokumentation: [ObservationsByCursor](https://github.com/biodiversitydata-se/SOS/blob/master/Docs/ObservationsByCursor.md), [SearchFilter](https://github.com/biodiversitydata-se/SOS/blob/master/Docs/SearchFilter.md), [Observation fields](https://github.com/biodiversitydata-se/SOS/blob/master/Docs/Observation.md), [Field sets](https://github.com/biodiversitydata-se/SOS/blob/master/Docs/FieldSets.md), [Endpoints](https://github.com/biodiversitydata-se/SOS/blob/master/Docs/Endpoints.md)
- Skriftligt SLU-svar: ärende `#SLU[1003]:32533`, mottaget 2026-12-01; användarens återgivna mejltext. Spara originalmejlet i projektets rättighetsunderlag innan produktionsbeslut.


## 2026-12-01 – SLU Nature data: första autentiserade datasetkatalog-proben

Användaren genomförde en manuell, read-only begäran i SLU:s API-portal mot `POST https://api.artdatabanken.se/data-stewardship-api/v1/datasets` med `skip=0`, `take=5`, tomt `exportMode` och JSON-body `{}`. API:t svarade `HTTP 200 OK` med `count=5` och `totalCount=31`. Detta verifierar att den valda prenumerationsnyckeln fungerar för denna endpoint och att datasetkatalogen innehåller 31 poster vid testtillfället.

De fem returnerade exemplen omfattade bland annat Barrskogslandskapets gröna infrastruktur, Buskmus, Fladdermöss, Gaddsteklar i jordbrukslandskapet och GDP Fladdermöss. Fälten i svaret inkluderade bland annat `identifier`, `title`, `project`, `programmeArea`, `assigner`, `creator`, `ownerinstitutionCode`, `publisher`, `dataStewardship`, `purpose`, `methodology`, `startDate`, `endDate`, `spatial`, `accessRights` och `eventIds`. I dessa fem poster var `license` null och `eventIds` tomma; detta får inte generaliseras till övriga 26 dataset.

**Verifierat:** autentiserad läsning av dataset-endpointen, HTTP 200, sidparametrarna och katalogens rapporterade totalantal 31.

**Inte verifierat:** fullständig paginering av alla 31 poster, om katalogens totalantal är stabilt, rättighets-/licensstatus för samtliga poster, event-endpointens sökformat, occurrence-endpointens sökformat, stabil ID-semantik, fullständighet, snapshotdrift eller kommersiell/kundrätt. Ingen data har importerats eller sparats i Skogs arkiv. API-nyckeln ska inte dokumenteras; GitHub Secret `SLU_API_KEY` är ännu inte etablerad eller använd av någon workflow.

**Nästa steg:** genomför en andra manuell read-only kataloghämtning med `skip=5`, `take=5` och body `{}` för att verifiera paginering och att resultatmängden fortsätter utan överlapp. Därefter hämta återstående sidor (utan att lagra dem i produktionsarkiv), sammanställ metadata-/rättighetsfält per dataset och undersök API-definitionens events-operation. Först därefter byggs en minimal GitHub Actions-probe med ett fastställt secret-namn och begränsad artifact; ingen schemaläggning eller kundvisning.

## 2026-12-01 – SLU Nature data: andra katalogsidan verifierad

Användaren genomförde nästa manuella, read-only begäran mot POST /data-stewardship-api/v1/datasets med skip=5, take=5, tomt exportMode och JSON-body {}. API:t svarade HTTP 200 OK, count=5 och totalCount=31. Sidan innehöll fem poster: GDP Kryptogamer i ädellövskog, GDP Skyddsvärda träd, GDP Utter barmarksinventering, Grod- och kräldjur samt Hasselmus. Dessa är andra sidans poster och skiljer sig från de fem exempel som dokumenterades från första sidan.

Samtliga fem poster på denna sida hade accessRights: Publik, license: null och eventIds: [] i de återgivna svaren. Tidsomfattningarna varierade: bland annat start 1919 för Skyddsvärda träd, 2001 för Grod- och kräldjur, 2007 för Kryptogamer i ädellövskog, 2009 för Utter barmarksinventering och 2016–2017 för Hasselmus. Dessa värden gäller enbart de fem returnerade posterna och är inte en fullständig rättighets- eller innehållsbedömning.

**Verifierat:** två på varandra följande sidor (skip=0 och skip=5, båda take=5) gav vardera HTTP 200 och fem poster; API:t rapporterade fortsatt totalCount=31. Pagineringens grundläggande offsetbeteende fungerar för dessa två sidor. Inget bevis finns ännu för alla 31 poster eller för katalogens stabilitet över tid.

**Inte verifierat:** återstående sidor, full kataloginventering, unika/stabila datasetidentifierare, datasetvisa licens-/accessvillkor, events-/occurrences-anrop, GDPR-fält, fullständighet eller rätt till kommersiell användning/kundvisning. accessRights: Publik ska inte tolkas som kommersiell licens; license: null betyder att licens inte framgår i dessa poster. Ingen data har importerats, arkiverats eller publicerats.

**Nästa steg:** hämta tredje sidan med skip=10, take=5, tomt exportMode och body {}. Fortsätt därefter med offset 15, 20, 25 och 30 (sista sidan bör ge en post om totalantalet fortfarande är 31). Sammanställ först alla datasetmetadata och rättighetsfält; därefter undersöks ett representativt dataset med eventrelationer. Ingen schemaläggning, produktionsimport eller kundvisning.
## 2026-12-01 – SLU Nature data: tredje katalogsidan verifierad

Användaren genomförde en manuell, read-only begäran mot POST /data-stewardship-api/v1/datasets med skip=10, take=5, tomt exportMode och JSON-body {}. API:t svarade HTTP 200 OK, count=5 och totalCount=31. De fem posterna var Klarälvens strandarter, Kärlväxter, Landsnäckor, Mossor och lavar Eftersök i lämpliga miljöer samt Mossor och lavar Fynd utanför UE.

De fem posterna hade accessRights: Publik, license: null och eventIds: [] i det återgivna svaret. Fyra poster har purpose BiogeografiskUppföljning och Klarälvens strandarter har purpose RegionalMiljöövervakning. Kärlväxter omfattar flera namngivna uppföljningsprojekt, bland annat blockdraba, brudkulla, grusnarv och ishavshästsvans. Landsnäckor omfattar uppföljning av arter inom släktet Vertigo samt andra namngivna snäckprojekt. De två moss-/lavposterna beskriver eftersök inom biogeografisk uppföljning, varav den ena avser fynd utanför uppföljningsenhet (UE) och har endDate 2021-12-31. Startdatum i posterna sträcker sig från 2012 till 2021.

**Verifierat:** tre på varandra följande sidor (skip=0, 5 och 10; take=5) har returnerat HTTP 200, fem poster per sida och totalCount=31. Offsetpaginering fungerar för dessa tre provsidor. Det finns nu 15 återgivna datasetposter, men ännu ingen fullständig kataloginventering.

**Inte verifierat:** återstående sidor (skip=15, 20, 25, 30), katalogens stabilitet, datasetunika ID:n, fullständighet, rättighets-/licensstatus utanför de 15 posterna, events-/occurrences-anrop, GDPR-fält eller kommersiell användning/kundvisning. accessRights: Publik är inte i sig en kommersiell licens; license: null betyder att licens inte framgår i de fem posterna. Ingen data har importerats, arkiverats eller publicerats.

**Nästa steg:** hämta fjärde sidan med skip=15, take=5, tomt exportMode och body {}. Fortsätt därefter med skip=20, 25 och 30. När samtliga 31 poster är inventerade, välj ett dataset med tillgängliga eventIds eller identifiera ett giltigt sökfilter för att undersöka GetEventsBySearch och därefter occurrences. Ingen schemaläggning, produktionsimport eller kundvisning.


## 2026-12-01 – SLU Nature data: fjärde katalogsidan verifierad

Manuell read-only `POST /data-stewardship-api/v1/datasets` med `skip=15`, `take=5`, tomt `exportMode` och body `{}` returnerade HTTP 200, fem poster och `totalCount=31`. Poster: Mossor och lavar Uppföljning av kända populationer, Skogliga indikatorarter, Slåtterängar, Spillningslevande bladhorningar och Toppkonsumenter.

Fyra poster hade `accessRights: Publik`; Toppkonsumenter hade `accessRights: Begränsad`. Samtliga fem hade `license: null` och `eventIds: []`. Datumen omfattade startår 1999–2018; Slåtterängar och Spillningslevande bladhorningar hade slutdatum 2021-12-31. Skogliga indikatorarter beskriver regional övervakning av raggbock och långskägglav.

**Verifierat:** fyra på varandra följande sidor (`skip=0, 5, 10, 15`; `take=5`) har returnerat HTTP 200, fem poster per sida och `totalCount=31`. 20 av 31 katalogposter har nu granskats. Den fjärde sidan visar minst en post med begränsade access rights.

**Inte verifierat:** återstående sidor (`skip=20, 25, 30`), katalogens stabilitet, datasetunika ID:n, fullständighet, rättighets-/licensstatus utanför de 20 granskade posterna, events-/occurrences-anrop, GDPR-fält eller kommersiell användning/kundvisning. `accessRights: Publik` är inte i sig en kommersiell licens; `license: null` betyder att licens inte framgår. `eventIds: []` i datasetmetadata bevisar inte att events-API saknar poster. Ingen data har importerats, arkiverats eller publicerats.

**Nästa steg:** hämta femte sidan med `skip=20`, `take=5`, tomt `exportMode` och body `{}`. Fortsätt därefter med `skip=25` och `skip=30`. När samtliga 31 poster är inventerade, undersök GetEventsBySearch och därefter occurrences med ett avgränsat dataset/filter. Ingen schemaläggning, produktionsimport eller kundvisning.
